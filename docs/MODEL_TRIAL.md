# MODEL_TRIAL：试做记录与已知边界

## 1. 试做方式（如实说明）

- 本包交付环境无第三方模型 API 可调，故**未做外部模型盲测**；本文记录的是**作者自试**：
  从 `task/TASK.md` + `docs/SPEC.md` 出发，把 `02_starter/` 改到满分所需的改动量、易错点与判分表现。
- 若客户需要「第三方模型盲测」（给模型 TASK.md 让它改，再判分），本包可直接用：
  `python3 04_verifier/verify.py --app <模型改后的目录>`，无需额外准备。

## 2. 试做结果（自试）

| 项 | 实测 |
|---|---|
| 初始态得分 | 17/32（`R1–R8`、`G2`、`G7`、`N1`、`N2`、`H1`、`H3`、`H4`、`X1`、`X5` 绿） |
| 达到 32/32 所需改动 | 2 个文件：`app/adapters.py`（+22/−9 行）、`web/layout.js`（+21/−8 行） |
| 是否需新增文件 | 不需要；不需要改 `api.py`/`store.py`/`app.js`（初始实现已有错误处理与渲染骨架） |
| 参考解 | `03_reference/`，32/32（`evidence/raw_reference_03_reference.txt`） |
| 等价实现 | `variants/alt_1`（md5 指纹 + casefold 索引）、`variants/alt_2`（内联 adapter、无 adapters 模块）各 32/32 |

**难度定位（内部校准）**：单点知识不难（读 spec、按端裁剪、夹取、分端 ETag），难点在**同时**满足
「不得硬编码端名」「改 spec 即改行为」「新增端零代码」三条——最容易翻车的是把 `desktop/tablet/mobile`
写成 `if platform == "mobile"`，这会直接命中 H4（静态扫描）判定不合格。

## 3. 已知边界（判分器不覆盖或覆盖较弱的地方）

| # | 边界 | 说明 |
|---|---|---|
| 1 | 真机/真浏览器 | 只在 Chromium 上做过无头渲染，未跑 Firefox/Safari，也不做像素级版式比对 |
| 2 | 网络与性能 | 不测真实带宽、不做节流；载荷比只按**响应字节数**比（`payload_ratio_max=0.6`） |
| 3 | 并发 | 内存 store 单进程，不做并发写竞态测试 |
| 4 | CDN / 中间缓存 | ETag/Vary 只做行为断言（304/200、头存在），不实测代理缓存命中率 |
| 5 | 无浏览器环境 | `--skip-ui` 时 X4/X5 无降级路径，**如实报 FAIL**（参考解 30 passed / 2 failed） |
| 6 | 未校验可访问性 | 不检查 aria 标签、对比度、键盘可达性 |
| 7 | 未校验响应耗时 | 只判正确性，不设 P95 门槛（B5 本单非性能题） |

## 4. 复现试做的命令

```bash
python3 04_verifier/verify.py --app 02_starter   --label initial      # 15 failed, 17 passed
python3 04_verifier/verify.py --app 03_reference --label reference    # 0 failed, 32 passed
diff -u 02_starter/app/adapters.py 03_reference/app/adapters.py       # 22 增 / 9 删
diff -u 02_starter/web/layout.js   03_reference/web/layout.js         # 21 增 / 8 删
```
