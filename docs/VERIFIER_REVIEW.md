# VERIFIER_REVIEW：判分器独立复核记录

- 复核角色：交付方判分器设计者（对 verifier 逐条走查），复核日期 2026-12-28。
- 复核对象：`04_verifier/verify.py`（32 条用例）+ `oracle.py` + `cases_api.py` + `cases_ui.py`。
- 复核方式：静态走查 × 动态对照（oracle 手算 3 组样例、变异体反证、变体正证）。

## 1. 判定链路复核

| 检查 | 做法 | 结果 |
|---|---|---|
| oracle 是否真独立 | `oracle.py` 只 import `json/os/pathlib`，不 import 候选模块；grep `import app` 0 命中 | 通过 |
| 期望值是否手算可复现 | 任取 `page_size=200` 的 mobile 页：`min(200, 10)=10`，`total_pages=ceil(64/10)=7`，`items[0]` 键集 = 全字段 − {audit,notes,attachments} | 与响应一致 |
| 是否依赖候选内部结构 | 变体 `alt_2` 删掉 `adapters.py`、把逻辑内联进 `api.py`，仍 32/32 | 通过 |
| 是否绑死 ETag 算法 | `alt_1` 改 md5、`alt_2` 改 sha256 截断，G9–G11 仍绿 | 通过 |
| 负例是否真能抓到 | 6 个变异体逐个单独验证，全部 exit 1（见第 3 节） | 通过 |
| 空提交是否 0 分 | 空目录 → 32 failed, 0 passed | 通过 |
| 是否有随机/时间依赖 | grep `random\|datetime` 于 `04_verifier/*.py` 0 命中；`time.time` 仅用于等待上限与耗时打印 | 通过 |
| 是否改动了真源 | `02_input/**` 与 `04_verifier/**` 均在 `SHA256SUMS.txt` 内，交付前复核 | 通过 |

## 2. 覆盖矩阵（功能 × 层）

| 层 | 覆盖用例 | 说明 |
|---|---|---|
| 后端协议 | G1–G7、H1–H3、R2–R4 | 头协商、裁剪、夹取、过滤、分页 |
| 缓存层 | G9–G11、B6 | ETag 按端隔离 + Vary + 304 语义 |
| 配置驱动 | N1–N4、H4 | 快速失败、改 spec 生效、新增端零代码、静态扫描 |
| 界面呈现 | X1–X4 | 布局/列数/角标/抽屉/错误可见 |
| 交互 | X5 | 状态下拉 + 关键词搜索后条数与 oracle 一致 |
| 回归 | R1–R8 | 既有功能不得被端适配改坏 |

判分器自身不写死端名：平台键来自 `spec.platforms`，新增端自动纳入（N4 验证）。

## 3. 变异体反证（逐个单独抓）

| 变异体 | 回退的修复点 | 被捕获用例（实测） | 该变异体 failed 数 |
|---|---|---|---:|
| m1_no_negotiation | 头协商整层（永远按默认端回答） | G1、G3–G6、G8、G9、G11、N3、N4、X2、X3、X4 | 13 |
| m2_no_omit | 载荷字段裁剪 | G5、N3、N4、X2、X3 | 5 |
| m3_no_clamp | 页长夹取 | G6、N3、N4、H2、X2、X3 | 6 |
| m4_etag_shared | `Vary` 头 | G10 | 1 |
| m5_layout_fixed | 前端按端布局 | X2、X3 | 2 |
| m6_unknown_fallback | 未知端显式报错 | G4、N4、X4 | 3 |

（完整逐条明细见 `evidence/mutants_summary.json` 与 `evidence/raw_mutant_*.txt`。）

## 4. 复核结论

- 32 条用例：无空断言、无不稳定等待（DOM 断言统一用 `wait_for_selector`/`wait_for_function` 轮询）、
  无对候选实现细节的绑定（仅绑协议行为 + 契约内 DOM 属性，后者已在 `task/TASK.md` 第 2.5 节公开）。
- `R` 组与 `H4` 设为硬门槛：改坏既有功能、或硬编码平台名，一律判 0 分而非扣分。
- 遗留风险（如实记录）：X4/X5 依赖浏览器；无浏览器时降级为 `--skip-ui`，此时这两条**如实报 FAIL**
  （参考解得 30 passed / 2 failed，见 `evidence/` 与 `docs/orders/20915.md` 第 9 节），不冒充通过。
- 判分器一处已知边界：ETag 只做行为断言，若候选把 ETag 设成常量（所有端同值）会被 G9 抓到；
  但若候选把 ETag 设为对「body+时间戳」的哈希，G9（同端重复请求）也会红——这是合理的严格化，非缺陷。
