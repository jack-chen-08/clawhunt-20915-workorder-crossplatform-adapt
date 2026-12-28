# ENVIRONMENT：运行环境与离线要求

## 1. 版本（本包实测环境，2026-12-28）

| 项 | 版本 | 获取路径 | 备选 |
|---|---|---|---|
| Python | 3.12.13 | 系统 python3 | 3.10+ 均可（未用 3.12 独有语法） |
| FastAPI | 0.115.6 | pip（环境已有） | 0.110+ |
| Starlette | 0.41.3 | 随 FastAPI | — |
| uvicorn | 0.49.0 | pip（环境已有） | 0.30+ |
| httpx | 0.28.1 | pip（判分器 TestClient 依赖） | 0.27+ |
| Node.js | v22.24.0 | 系统 node（仅降级路径 `--skip-ui` 用） | 18+ |
| Playwright | 1.66.0 | pip（仅判分器 UI 组） | 可省，见第 3 节 |
| Chromium | chromium-1148（`~/.cache/ms-playwright/chromium-1148/chrome-linux/chrome`） | `python3 -m playwright install chromium` | 省掉即走降级路径 |
| React UMD | 18.3.1 | **随包** `02_input/vendor/`，不联网 | — |

## 2. 起服务（不需要联网，不需要装新依赖）

```bash
cd 02_starter            # 或 03_reference
DESK_SPEC=../02_input/adapt_spec.json DESK_VENDOR=../02_input/vendor \
  python3 -m uvicorn app.api:create_app --factory --host 127.0.0.1 --port 8000
# 浏览器打开 http://127.0.0.1:8000/          桌面端
#       http://127.0.0.1:8000/?platform=tablet  平板端
#       http://127.0.0.1:8000/?platform=mobile  手机端
```

环境变量（都可省略，省略时自动按包结构定位）：

| 变量 | 作用 |
|---|---|
| `DESK_SPEC` | 规格文件路径（缺省：包根 `02_input/adapt_spec.json`） |
| `DESK_DATA` | 数据文件路径（缺省：`<实现目录>/data/tickets.json`） |
| `DESK_VENDOR` | React UMD 目录（缺省：包根 `02_input/vendor`） |

## 3. 判分与降级

```bash
python3 04_verifier/verify.py --app 03_reference            # 全量（含浏览器）：32/32
python3 04_verifier/verify.py --app 03_reference --skip-ui  # 无浏览器降级：30/32（X4/X5 如实 FAIL）
```

- 无 Playwright/Chromium 时：X1–X3 走 Node 探针（`tools/layout_probe.js`，`mode=static_precheck`），
  X4–X5 无降级路径、**如实报 FAIL**，不冒充通过。
- 无 Node 时：X1–X3 同样报 FAIL 并在 detail 写明原因。
- 判分不联网；只用本机回环端口（`127.0.0.1` 临时空闲端口）。

## 4. 离线与体量

- 无网络请求（`fetch` 只打本机 `/api/*`）；无 CDN；React 随包。
- 包体：见 `SHA256SUMS.txt` 行数（逐文件 sha256）；数据 64 行 ≈ 55 KB。
- 不需要数据库、不需要 `npm install`（前端无打包步骤，纯 UMD + 原生 `fetch`）。

## 5. 依赖许可

FastAPI(MIT)、uvicorn(BSD-3)、httpx(BSD-3)、Playwright(Apache-2.0)、React(MIT)——详见
`docs/SOURCES_AND_LICENSES.md`。
