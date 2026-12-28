# AC_MAP：AC ↔ 用例 ↔ 文件 三向映射

| AC | 要求摘 | 用例 | 判分文件 | 期望（参考解实测） |
|---|---|---|---|---|
| AC1 | 任务说明 + 初始 workspace + 参考解 + verifier 齐全 | 全部 32 条 | `task/TASK.md`、`docs/SPEC.md`、`02_starter/`、`03_reference/`、`04_verifier/` | `0 failed, 32 passed` |
| AC2 | 环境独立启动、稳定复现 | R1、G1–G3 | `ENVIRONMENT.md`、`02_input/vendor/`、`harness.py` | 起服务即用；两次运行逐行一致 |
| AC3 | verifier 独立设计复核，覆盖功能与回归，含正确性（及交互）检查 | R1–R8（回归）、G4–G11（功能）、N1–N4、H1–H3、X1–X5（交互）、G8（预算） | `oracle.py`、`cases_api.py`、`cases_ui.py`、`DESIGN.md` | oracle 不 import 候选；6 变异体 6 捕获 |
| AC4 | 不完整实现与规避测试不通过；不同正确实现均通过 | starter / empty / mutants / variants 四态 | `scripts/run_evidence.py`、`mutants/`、`variants/` | starter 17/32、empty 0/32、mutants 6/6 红、variants 2/2 绿 |
| AC5 | 来源与授权说明 | 不适用（人工核） | `docs/SOURCES_AND_LICENSES.md`、`05_license/` | CC0-1.0 + React MIT，无真实数据 |

## 用例 → 判据（关键阈值）

| 用例 | 判据 | 阈值 |
|---|---|---|
| G5 | item 键集 == 全字段 − 该端 `omit_fields` | 3 端全部相等 |
| G6 | `page_size=200` 夹取后 == `page_size_max` | 50 / 25 / 10 |
| G8 | 最轻端字节 ÷ 最重端字节 ≤ `payload_ratio_max` | ≤ 0.60（实测 0.077 = 2664/34492） |
| G9 | 三端 ETag 两两不同且同端重复请求稳定 | 3/3 distinct，stable=True |
| G11 | 同端 `If-None-Match` → 304 且 body 空；跨端 → 200 | 304 / 200 |
| H2 | `page_size=999999` → 200 且 == 上限 | 50 |
| H4 | 平台名字面量静态扫描命中数 | 0（scanned=7 files） |
| N4 | spec 新增端（kiosk，不改代码）→ 200 且 page_size 夹到 7 | 7 |
| X1/X2/X3 | 布局 + 列数 + 条数 + 角标 + 抽屉 | desktop 3 列/50 条；tablet 2 列/25 条/无 audit；mobile 1 列/10 条/有抽屉/无 notes |
| X4 | 未知端 → 可见错误码 `E_UNKNOWN_PLATFORM` 且无列 | 1 个 error 条、0 列 |
| X5 | 状态下拉 + 关键词搜索后条数 == oracle | 16/16、4/4 |
