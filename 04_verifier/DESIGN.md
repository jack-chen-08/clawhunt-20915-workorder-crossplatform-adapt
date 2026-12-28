# 判分器设计（verifier/DESIGN.md）

## 1. 结构

| 文件 | 职责 |
|---|---|
| `verify.py` | 入口。装载候选 → 跑 5 组 32 条用例 → 打印逐条 PASS/FAIL 与 `RESULT <label> <f> failed, <p> passed`；`exit 0` 当且仅当全绿 |
| `oracle.py` | 独立 oracle。只读 `02_input/adapt_spec.json` 与 `hidden/tickets_ref.json`，用**自己的**过滤/切片/裁剪实现重算期望（不复用候选任何函数） |
| `harness.py` | 候选装载（TestClient，逐用例重建实例以免状态串扰）、uvicorn 子进程、Playwright 浏览器、Node 布局探针（降级路径） |
| `cases_api.py` | R（回归 8）/ G（端协商 11）/ N（配置驱动 4）/ H（反规避 4） |
| `cases_ui.py` | X（页面 5）。有浏览器走 DOM 断言，无浏览器退化为 Node 探针（X1–X3），X4–X5 如实报 FAIL |
| `hidden/tickets_ref.json` | 隐藏夹具：判分用数据副本，与 `02_input/data/tickets.json` 同内容但独立存放 |
| `mutants/`（包根，由 `scripts/build_mutants.py` 生成） | 6 个变异体，每个只回退一个修复点 |
| `test_package.py` | 客户侧黑盒自检（pytest，6 条） |

## 2. oracle 独立性（怎么保证不「自证」）

1. 期望值全部由 `oracle.py` 从 **spec + hidden 数据** 重算：可见字段集、页长上限、分页切片、`total`、
   载荷字节数、载荷比阈值、合法/非法状态迁移边、备注上限。
2. oracle 不用候选的 `Adapter`/`Store`，也不 import 候选任何模块；候选换内部结构不影响判定。
3. ETag 只做**行为**断言（同端稳定、跨端不同、304/200 语义、Vary 头），不比对指纹算法——变体 `alt_1`
   改成 md5、`alt_2` 改成 sha256 截断，仍然 32/32（见 `evidence/raw_variant_alt_1.txt`）。
4. 平台名一律从 spec 键里取（`o.platforms()`），判分器自身不写死端名；新增端也能被自动纳入。

## 3. 反规避设计

| 规避手法 | 对应用例 |
|---|---|
| 只在查询串认端（`?platform=`），不看头 | H1（头=重端 + query=轻端 → 必须按重端答） |
| 页长超大值直接报错或原样回显 | H2（`page_size=999999` → 必须 200 且夹到上限） |
| 空头/纯空白头当作未知端 | H3（三种空态都必须走默认端 200） |
| 把 spec 值抄进代码（半硬编码） | N3/N4（改 spec 值、新增端，行为必须跟着变）+ H4（静态扫描 0 命中） |
| 用 try/except 吃掉未知端错误 | G4 + X4（必须 400/可见错误码） |
| 只改后端不改前端（或反之） | G 组（后端）+ X 组（页面）；m5 变异体专测前端 |
| 只让首屏对，交互坏 | X5（状态筛选 + 关键词搜索后条数与 oracle 一致） |

## 4. 降级路径

- `python3 04_verifier/verify.py --app <dir> --skip-ui`：不给浏览器。
  X1–X3 走 `tools/layout_probe.js`（Node 沙箱加载候选 `web/layout.js`，按 spec 逐端核对
  `layoutFor`/`pickPlatform` 返回值），标 `mode=static_precheck`；
  X4–X5 需要真实渲染，**如实报 FAIL**（不假装通过）。实测参考解得 `30 passed, 2 failed`。
- 缺 Node 时（`shutil.which("node")` 为空）X1–X3 同样报 FAIL 并在详情里写明原因。
- 浏览器查找顺序：`PLAYWRIGHT_CHROMIUM` → `~/.cache/ms-playwright/chromium-*/chrome-linux/chrome`
  → `chromium_headless_shell` → Playwright 默认解析。

## 5. 用法与耗时

```bash
python3 04_verifier/verify.py --app 03_reference --label reference      # ≈7s
python3 04_verifier/verify.py --app 02_starter   --label initial        # ≈16s（失败用例含 9s 等待）
python3 04_verifier/verify.py --app /tmp/empty --label empty            # 0/32
python3 scripts/run_evidence.py                                          # 全部 11 个目标，≈100s
```

无随机数、无时间依赖、无网络依赖（除本机回环）；同一候选重复运行结果一致。
