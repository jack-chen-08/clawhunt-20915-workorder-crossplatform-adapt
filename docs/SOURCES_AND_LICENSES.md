# SOURCES_AND_LICENSES：来源与授权说明

## 1. 数据

| 件 | 来源 | 授权 |
|---|---|---|
| `02_input/data/tickets.json`（64 条） | 本包内 `scripts/gen_seed.py` 以固定种子 20261228 生成的**合成数据**（虚构工单编号 T-1001…T-1064、虚构标题/摘要/经办人姓名/标签） | CC0-1.0（本包原创，可自由使用、改写、商用、用于模型训练与评测） |
| `04_verifier/hidden/tickets_ref.json` | 同上生成器的同内容副本 | CC0-1.0 |
| `02_input/adapt_spec.json` | 本包原创规格（三端参数由作者设定） | CC0-1.0 |

**不含真实业务数据**：无真实客户名、无真实工单号、无手机号/邮箱/身份证、无生产环境地址或凭证。
所有「人」的名字均为随机拼接的虚构姓名。

## 2. 代码

| 件 | 来源 | 授权 |
|---|---|---|
| `02_starter/`、`03_reference/`、`variants/`、`mutants/`、`04_verifier/`、`scripts/` | 本包原创（作者：本交付方），无第三方代码复制 | CC0-1.0（可自由使用/改写/再分发/用于训练与评测） |

## 3. 第三方运行时（未随包分发二进制，仅外部依赖）

| 件 | 版本 | 许可 | 来源 |
|---|---|---|---|
| React / ReactDOM UMD | 18.3.1 | MIT | `02_input/vendor/`（随包的官方 UMD 构建，许可证随附 `02_input/vendor/LICENSE.react.txt`） |
| FastAPI | 0.115.x | MIT | PyPI（由环境中已有安装提供，不随包分发） |
| uvicorn | 0.32.x | BSD-3-Clause | PyPI |
| httpx（TestClient 依赖） | 0.28.x | BSD-3-Clause | PyPI |
| Playwright（仅判分器 UI 组使用） | 1.4x | Apache-2.0 | PyPI + 本机缓存 Chromium |

## 4. 授权范围声明

- 本包**全部原创内容**（数据、规格、starter/reference/verifier 代码、文档）以 **CC0-1.0** 释出：
  允许任何目的使用，包括商业使用、修改、再分发，**包括用于 AI 模型的训练、微调与评测**。
- 随包的 React UMD 构建遵循其 MIT 许可（保留版权声明与许可文本即可，不限制训练/评测用途）。
- 无「仅限非商业」「禁止衍生」「禁止用于训练」类限制的第三方素材。

## 5. 可追溯性

- 合成数据可由 `python3 scripts/gen_seed.py` 逐字节复现（固定种子）。
- 所有文件哈希见包根 `SHA256SUMS.txt`（逐文件 sha256，可 `sha256sum -c` 复核）。
- 生成时间戳不写入数据文件，故复现有唯一确定结果。
