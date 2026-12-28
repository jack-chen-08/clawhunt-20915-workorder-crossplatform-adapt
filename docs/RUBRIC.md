# RUBRIC：评分细则（20915 跨端适配·FastAPI + React）

判分器：`04_verifier/verify.py`（32 条用例，逐条 1 分，满分 32）。

| 组 | 条数 | 用例号 | 权重 | 说明 |
|---|---:|---|---:|---|
| R 回归 | 8 | R1–R8 | 25% | 既有功能不被改坏；**任一条红 = 整单不合格**（见 BLOCKING_CRITERIA） |
| G 端协商 | 11 | G1–G11 | 34% | 头协商、字段裁剪、页长夹取、ETag/Vary 隔离、载荷比预算 |
| N 配置驱动 | 4 | N1–N4 | 13% | 快速失败 + 改 spec 即改行为 + 新增端零代码 |
| H 反规避 | 4 | H1–H4 | 13% | 查询串旁路、超大页长、空头、静态扫描无端名硬编码 |
| X 页面 | 5 | X1–X5 | 15% | 布局/列数/角标/抽屉/错误可见 + 筛选搜索交互 |

## 计分

- `score = passed / 32`；`score = 1.0` 当且仅当 32/32。
- 硬门槛：R 组必须 8/8；H4（无硬编码静态扫描）必须通过；否则即使其它组全绿，也判 **FAIL**。
- 判定看 `verify.py` 最后一行的 `RESULT <label> <f> failed, <p> passed` 与退出码（0=全绿）。

## 与 AC 的对应

| AC | 落点 |
|---|---|
| AC1 完整任务（任务书 + 初始 workspace + 参考解 + verifier） | `task/TASK.md`、`02_starter/`、`03_reference/`、`04_verifier/` |
| AC2 环境独立启动、稳定复现 | `ENVIRONMENT.md`、`evidence/raw_reference_03_reference.txt`（重复运行一致） |
| AC3 verifier 独立设计 + 覆盖功能与回归 + 正确性检查 | `04_verifier/DESIGN.md`（oracle 独立性、反规避用例）；R 组 = 回归，G/N/H/X = 功能与界面 |
| AC4 不完整实现与规避测试不通过；不同正确实现均通过 | 第 8 节四态矩阵：starter 17/32、empty 0/32、mutants 6/6 捕获、variants 2/2 满分 |
| AC5 来源与授权说明 | `docs/SOURCES_AND_LICENSES.md`、`05_license/` |

## 部分分说明（交付方内部参考，客户面不展开）

- 15–17/32：只有初始态水平（未做端适配）。
- 20–28/32：协商或裁剪做对了一半，通常缺 Vary/ETag 隔离或前端。
- 29–31/32：近乎完成，多半差 X4（错误可见）或 N4（新增端零代码）。
- 32/32：可交付。
