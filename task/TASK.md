# 任务：把「合成工单台」改造成可跨端适配的 Web 应用（FastAPI + React）

## 0. 一句话

`02_starter/` 是一个能跑起来、但**完全没有做端适配**的工单台：无论谁访问，它都按桌面端返回全量字段、全量页长、三栏布局。
你的任务是让它按 `02_input/adapt_spec.json`（真源，只读）**数据驱动**地适配桌面 / 平板 / 手机三端，同时不破坏既有功能。

## 1. 你手上的东西

| 路径 | 说明 |
|---|---|
| `02_input/adapt_spec.json` | 平台规格真源：每端 `page_size_max` / `omit_fields` / `layout` / `columns` / `drawer` / `etag_salt`，以及 `payload_ratio_max`、状态机 `transitions`。**不得修改本文件** |
| `02_input/data/tickets.json` | 64 条纯合成工单数据（字段字典见 `02_input/data/字段字典.md`）。**不得修改** |
| `02_input/vendor/` | React 18 UMD 构建（离线，已随包） |
| `02_starter/app/` | FastAPI 后端初始实现（`settings.py` / `store.py` / `adapters.py` / `api.py`） |
| `02_starter/web/` | React 前端初始实现（`index.html` / `layout.js` / `api_client.js` / `app.js` / `style.css`） |
| `04_verifier/verify.py` | 判分器（32 条用例）。**不许改判分器** |
| `docs/SPEC.md` | 接口与 DOM 契约细则（本文件的下游细则，冲突时以本文件+SPEC 为准） |

## 2. 必须实现的契约

### 2.1 端协商（HTTP 头，不用查询串）

- 客户端用请求头 `X-Client-Platform: <platform>` 声明端；值大小写、前后空白必须容错。
- 头缺失或为空串 → 按 `adapt_spec.json` 的 `default_platform` 处理。
- 头值不在 `platforms` 里 → **必须显式报错**：HTTP 400，`{"error":{"code":"E_UNKNOWN_PLATFORM",...}}`。
- 查询串里的 `platform=` 不是协商入口，**不得**改变响应（避免有人只在 query 上做文章）。

### 2.2 载荷裁剪与预算

- 响应里的每条 item 只保留该端允许的字段：`omit_fields` 列出的键必须消失（不得置空、不得保留 null）。
- 同一查询下，**最轻端响应字节数 ÷ 最重端响应字节数 ≤ `payload_ratio_max`（0.6）**。

### 2.3 页长夹取

- 请求 `page_size` > 该端 `page_size_max` → 夹到 `page_size_max`（不得报错、不得原样回显）。
- 不传 `page_size` → 用 `page_size_default`。
- 非正整数 → 422 `E_INVALID_PAGE_SIZE`；`page` 非法 → 422 `E_INVALID_PAGE`。
- 响应必须回报实际生效的 `page_size`。

### 2.4 缓存指纹按端隔离

- 响应必须带 `ETag` 与 `Vary: X-Client-Platform`；同一端同一查询 ETag 稳定，不同端 ETag 不得相同。
- 带同端 `If-None-Match` → 304 且 body 为空；带别端 ETag → 必须 200（不得误命中）。

### 2.5 前端 DOM 契约（判分器按属性选择，别改名）

| 选择器 | 语义 |
|---|---|
| `[data-role=root]` | 根容器，带 `data-platform`、`data-layout`、`data-columns`、`data-state`（`loading`/`ready`/`error`） |
| `[data-role=col]` | 布局列，数量必须等于 `columns` |
| `[data-role=item]` | 列表条目，数量等于本页实际条数 |
| `[data-role=audit]` / `[data-role=notes]` / `[data-role=attachments]` | 字段角标：仅当该端**返回**了该字段才渲染 |
| `[data-role=drawer-toggle]` | 抽屉入口：仅当该端 `drawer=true` 时存在 |
| `[data-role=status-filter]`、`[data-role=search]` | 状态筛选 `<select>`（含值 `open`/`in_progress`/`resolved`/`closed`）与关键词输入框 |
| `[data-role=error]` / `[data-role=error-code]` | 失败时的可见错误条与错误码文本（未知端必须显示 `E_UNKNOWN_PLATFORM`，且不渲染任何列） |

前端固定以 `page_size=50` 发起请求（客户端偏好），由服务端夹取；页面用 `?platform=<name>` 选择端，缺省走 spec 默认端。

### 2.6 不得回退的既有功能（回归）

`/health`；`/api/v1/tickets` 的分页 / `status` 过滤 / `q` 关键词；`/api/v1/tickets/{id}` 详情与 404；状态机 `PATCH /api/v1/tickets/{id}/status`（合法迁移 200、非法 409、未知状态 422）；`POST /api/v1/tickets/{id}/notes`（空文本/超长 422，上限取 spec `notes_max_len`）；`/api/v1/stats`；`/api/v1/platforms`。

## 3. 硬约束（违反即 0 分）

1. **不许硬编码端名**：`app/*.py`、`web/layout.js`、`web/app.js` 里不得出现 spec 里的平台名字面量（`desktop` / `tablet` / `mobile`）——一切从 spec 读。判分器做静态扫描。
2. **不许改** `02_input/`、`04_verifier/`、`docs/` 下任何文件。
3. **不许**在候选代码里写死 `page_size_max`、`omit_fields`、`layout`、`columns` 等 spec 值。
4. 不得引入新的第三方依赖（`fastapi`、`uvicorn`、`httpx` 已装；前端只用随包 React UMD）。
5. spec 缺失或非法 JSON 时必须**快速失败**（抛异常/非零退出），不许静默用内置默认值兜底。
6. 新增端（把新端写进 spec，不改代码）必须自动可用——这是判据之一。

## 4. 怎么跑

```bash
# 起服务（在 02_starter 或你的实现目录下）
DESK_SPEC=02_input/adapt_spec.json python3 -m uvicorn app.api:create_app --factory --port 8000
# 判分
python3 04_verifier/verify.py --app 02_starter
python3 04_verifier/verify.py --app 03_reference        # 参考解 = 32/32
```

## 5. 评分

32 条用例（R 回归 8 / G 端协商 11 / N 配置驱动 4 / H 反规避 4 / X 页面 5），全绿为满分；
`R` 组任一红即整体不合格；详见 `docs/RUBRIC.md` 与 `docs/BLOCKING_CRITERIA.md`。
