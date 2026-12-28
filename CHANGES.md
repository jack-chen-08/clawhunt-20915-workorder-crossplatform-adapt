# CHANGES：参考解相对初始 workspace 做了什么

改动范围：**2 个文件**（`app/adapters.py` +22/−9 行，`web/layout.js` +21/−8 行）。
`api.py` / `store.py` / `settings.py` / `app.js` / `api_client.js` 无需改动（初始实现已备好错误处理与渲染骨架）。

| # | 文件::位置 | 初始态 | 参考解 | 对应 AC/用例 |
|---|---|---|---|---|
| 1 | `app/adapters.py::Adapter.resolve` | 忽略请求头，一律返回 `default_platform` | 读 `X-Client-Platform`，去空白 + 小写 + 与 `platforms` 键对齐；空串走 `default_platform`；不在 spec 里 → 抛 `UnknownPlatform`（400 `E_UNKNOWN_PLATFORM`） | G1–G4、H1、H3 |
| 2 | `app/adapters.py::Adapter.project` | 原样返回整行（不裁剪） | 按该端 `omit_fields` **删除键**（不是置空） | G5、G8、N3、N4、X2、X3 |
| 3 | `app/adapters.py::Adapter.clamp_page_size` | 只校验正整数，不夹上限 | 夹到 `min(端 page_size_max, 全局 max_page_size)`，非法值仍 422 | G6、H2、N3、X2、X3 |
| 4 | `app/adapters.py::Adapter.etag` / `vary_header` | ETag 只对 body 求 sha1；`vary_header` 返回空串（无 Vary） | ETag 计入 `platform` 与 `etag_salt`（三端互不相同）；`vary_header` 返回 `X-Client-Platform` | G9、G10、G11 |
| 5 | `web/layout.js::layoutFor` / `pickPlatform` | 固定返回桌面三栏；`pickPlatform` 恒返回 `spec.default` | 按 `/api/v1/platforms` 公共视图返回该端 `layout` / `columns` / `drawer` / `roles`；`pickPlatform` 做大小写容错并返回 null 让上层走错误路径 | X1–X4 |

## 为什么这样改（设计取舍）

1. **差异全部下沉到 spec**：`Adapter` 里不出现任何端名，新增端只改 `adapt_spec.json`（N4 验证）。
2. **`.project()` 用删除而不是置空**：客户端拿到 `null` 也会渲染占位，语义上等于「字段还在」。
3. **ETag 只保证「按端隔离 + 稳定」**，不绑定算法：`variants/alt_1` 用 md5、`alt_2` 用 sha256 截断，同样 32/32。
4. **前端不做端判断**：只认公共视图里的 `layout/columns/drawer`，这样前端与后端只共享一份规格。

## 未做的部分（有意留白，属题目范围外）

- 不做真机响应式断点（CSS 媒体查询）——本题用「端由头声明」而不是「端由宽度猜」，避免模糊判据。
- 不做写操作（新增/删除工单）——回归面只保留状态机与备注两类写操作。
