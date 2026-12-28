# SPEC：接口与前端契约细则

本文是 `task/TASK.md` 的细则，判分器 `04_verifier/verify.py` 的全部断言都能在本文找到依据。

## 1. 配置载体（真源）

`02_input/adapt_spec.json`：

```json
{
  "schema_version": "1.0",
  "default_platform": "desktop",
  "payload_ratio_max": 0.6,
  "page_size_default": 20,
  "max_page_size": 200,
  "notes_max_len": 280,
  "statuses": ["open", "in_progress", "resolved", "closed"],
  "transitions": {"open": ["in_progress", "closed"], "...": []},
  "platforms": {
    "desktop": {"page_size_max": 50, "omit_fields": [], "layout": "desktop-3col", "columns": 3, "drawer": false, "etag_salt": "salt-desktop-v1"},
    "tablet":  {"page_size_max": 25, "omit_fields": ["audit"], "layout": "tablet-2col", "columns": 2, "drawer": false, "etag_salt": "salt-tablet-v1"},
    "mobile":  {"page_size_max": 10, "omit_fields": ["audit", "notes", "attachments"], "layout": "mobile-1col", "columns": 1, "drawer": true, "etag_salt": "salt-mobile-v1"}
  }
}
```

判分器另有 `04_verifier/hidden/tickets_ref.json`（与 `02_input/data/tickets.json` 同内容的隐藏副本），
期望值一律由「spec + hidden 数据」独立重算，不读候选代码的任何中间结果。

## 2. 端协商

| 请求头 `X-Client-Platform` | 期望 |
|---|---|
| 合法端名（大小写/空白容错） | 200，响应 `platform` == 规范化后的端名 |
| 缺失 / 空串 / 纯空白 | 200，走 `default_platform` |
| 非法值（如 `watch-9`） | 400 `E_UNKNOWN_PLATFORM` |

查询串 `platform=` 必须被忽略（判分器 H1 用例）。

## 3. `GET /api/v1/tickets`

查询参数：`status`、`q`、`page`（默认 1）、`page_size`（默认 `page_size_default`）。

响应体：

```json
{"platform":"mobile","page":1,"page_size":10,"total":64,"total_pages":7,
 "items":[{"id":"T-1001","title":"...","status":"open","priority":"高","assignee":"...","tags":[],"summary":"..."}]}
```

- `items` 按 `id` 升序；`total` 为过滤后的总条数（不是本页条数）。
- `page_size` 为**实际生效值**（夹取之后）。
- 每个 item 的键集 == 全字段集 − 该端 `omit_fields`。
- `q` 为**大小写不敏感的子串**匹配（`id` / `title` / `summary` / `tags` 任一命中）。
- 响应头：`ETag`（强/弱均可）、`Vary: X-Client-Platform`。同端同查询 ETag 稳定；不同端 ETag 不得相同；
  带同端 `If-None-Match` 返回 304 且 body 为空；带别端 ETag 必须 200。

## 4. 其它接口

| 接口 | 说明 |
|---|---|
| `GET /health` | `{"ok":true,"platforms":[...],"default":"..."}` |
| `GET /api/v1/platforms` | 公共视图：`{"default","payload_ratio_max","platforms":{name:{label,page_size_max,omit_fields,layout,columns,drawer}}}`，前端只用它 |
| `GET /api/v1/tickets/{id}` | `{"platform","item"}`；不存在 404 `E_TICKET_NOT_FOUND` |
| `PATCH /api/v1/tickets/{id}/status` | body `{"status":"..."}`；合法迁移 200 返回 `{"platform","item"}`；非法迁移 409 `E_INVALID_TRANSITION`；未知状态 422 `E_UNKNOWN_STATUS` |
| `POST /api/v1/tickets/{id}/notes` | body `{"text":"..."}`；成功 `{"platform","ticket","notes_count":N}`；空文本或超过 `notes_max_len` → 422 `E_NOTE_REJECTED` |
| `GET /api/v1/stats` | `{"total":64,"by_status":{...},"by_priority":{...}}` |

错误体统一：`{"error":{"code":"E_XXX","message":"..."}}`。

## 5. 配置来源与快速失败

| 环境变量 | 缺省 | 说明 |
|---|---|---|
| `DESK_SPEC` | 自动向上找到包根的 `02_input/adapt_spec.json` | 规格文件路径 |
| `DESK_DATA` | `<实现目录>/data/tickets.json` | 工单数据路径 |
| `DESK_VENDOR` | 包根 `02_input/vendor` | React UMD 目录 |

`DESK_SPEC` 指向不存在或非法 JSON 的文件时，`create_app()` 必须抛异常（快速失败），不得静默兜底。

## 6. 前端渲染规则

1. 取 `/api/v1/platforms` 拿到公共视图；`?platform=` 为空则用 `default`；值不在 `platforms` 里则把请求发送出去并显示服务端错误。
2. 用返回的 spec 决定 `data-layout` / 列数 / 是否渲染抽屉按钮；**不得**在 JS 里写死端名。
3. 列数 == `columns`，列顺序 `list → detail → activity`（按列数截断）。
4. 角标 `audit` / `notes` / `attachments` 只在该端 item 里**存在**该键时渲染。
5. 请求头带 `X-Client-Platform`；`page_size` 固定传 50，由服务端夹取。
6. 失败时渲染 `[data-role=error]`，其中 `[data-role=error-code]` 文本等于服务端错误码，且不渲染任何 `[data-role=col]`。

## 7. 可复现性

- 数据纯合成（`scripts/gen_seed.py`，固定种子 20261228），无真实业务数据、无凭证、无个人信息。
- 判分器随机性为零；同一候选重复跑结果一致（`evidence/` 内两次运行逐行相同）。
