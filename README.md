# 交付包 20915 · 跨端适配（FastAPI + React）· 订单 #11902

一句话：**同一套工单台接口，按 `X-Client-Platform` 头适配桌面/平板/手机三端（字段裁剪、页长夹取、分端 ETag、按端布局），所有平台差异必须来自 JSON 规格、不得写死在代码里。**

## 0. 订单

| 订单 | 标题 | 交付根 | 交付说明 |
|---|---|---|---|
| #11902 | `[客户代发] B5 跨端适配·FastAPI + React·中等` | `交付_20915/` | [docs/orders/20915.md](docs/orders/20915.md) |

## 1. 30 秒上手

```bash
python3 04_verifier/verify.py --app 03_reference     # 期望：0 failed, 32 passed
python3 04_verifier/verify.py --app 02_starter       # 期望：15 failed, 17 passed（初始态）
python3 scripts/run_evidence.py                      # 期望：MISMATCH: 0（11 个目标全跑）
```

## 2. 目录索引

| 路径 | 是什么 | 先看哪个文件 |
|---|---|---|
| `task/TASK.md` | 任务书（题面契约，含硬约束与评分） | `TASK.md` |
| `docs/SPEC.md` | 接口与 DOM 契约细则 | `SPEC.md` |
| `docs/orders/20915.md` | **十节交付说明**（本单唯一总入口） | 本文件 → 第 4 节 |
| `01_requirement/` | 需求原文 / AC 原文 / 需求拆解 / 验收口径 | `需求说明.md` |
| `02_input/` | 规格真源 + 64 条合成数据 + 字段字典 + 随包 React | `adapt_spec.json` |
| `02_starter/`（镜像 `starter/`） | 初始 workspace（可跑，但未做端适配） | `app/adapters.py` |
| `03_reference/`（镜像 `solution/`） | 参考解（32/32） | `app/adapters.py`、`web/layout.js` |
| `04_verifier/`（镜像 `verifier/`） | 判分器 32 条 + 独立 oracle + 隐藏夹具 | `DESIGN.md`、`verify.py` |
| `mutants/` | 6 个变异体（每个回退一个修复点） | `../evidence/mutants_summary.json` |
| `variants/` | 2 个等价实现（alt_1 / alt_2） | `alt_1/app/adapters.py` |
| `04_rubric/` | 评分机器可读表 + AC 三向映射 | `rubric.json`、`AC_MAP.md` |
| `05_license/` | 授权说明 + CC0 全文要点 | `授权说明.md` |
| `evidence/` | 原始运行输出 + 四态矩阵 + 索引 | `INDEX.md` |
| `scripts/` | 数据生成 / 变异体生成 / 证据复跑 / 镜像同步 / 哈希 | `run_evidence.py` |

## 3. 四态一览（AC4）

| 态 | 目录 | 期望 | 实测 |
|---|---|---|---|
| 初始 workspace | `02_starter/` | 红 | 15 failed, 17 passed |
| 空提交 | （空目录） | 红 | 32 failed, 0 passed |
| 参考解 | `03_reference/` | 绿 | 0 failed, 32 passed |
| 变异体 ×6 | `mutants/` | 红 | 6/6 被捕获（13/5/6/1/2/3 条） |
| 等价实现 ×2 | `variants/` | 绿 | 0 failed, 32 passed（各） |

## 4. 硬闸自查

| 闸 | 状态 |
|---|---|
| `python3 04_verifier/verify.py --app 03_reference` | `0 failed, 32 passed`，exit 0 |
| `python3 scripts/run_evidence.py` | `MISMATCH: 0`，exit 0 |
| `pytest -q 04_verifier/test_package.py` | 6 passed |
| `sha256sum -c SHA256SUMS.txt` | 全 OK |
| 硬编码平台名扫描 | `hits=0`（`scanned=7` 文件） |

环境与离线要求见 `ENVIRONMENT.md`；变更清单见 `CHANGES.md`；本轮执行记录见 `RUN_LOG.md`。
