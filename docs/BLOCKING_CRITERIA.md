# BLOCKING_CRITERIA：硬性不合格条件（任一命中即 0 分）

判分器一律以「红」判定，不看其它组是否满分。

| # | 阻断项 | 判据（怎么测出来） | 对应用例 |
|---|---|---|---|
| B1 | 改坏既有功能 | R 组任一红：分页/过滤/详情/状态机/备注/stats/健康检查 | R1–R8 |
| B2 | 端协商看错入口 | 传头不生效，或只在查询串认端 | G1、G2、H1 |
| B3 | 未知端静默回落 | `X-Client-Platform: watch-9` 返回 200（而不是 400 `E_UNKNOWN_PLATFORM`） | G4、X4 |
| B4 | 字段裁剪缺失或假裁剪 | 该端 `omit_fields` 里的键仍出现在 item 里（含值为 null 的情形） | G5 |
| B5 | 页长不夹取 | `page_size=200` 原样返回或报错，而不是夹到该端 `page_size_max` | G6、H2 |
| B6 | 缓存指纹不分端 | 不同端 ETag 相同，或缺 `Vary: X-Client-Platform`，或跨端 `If-None-Match` 误命中 304 | G9、G10、G11 |
| B7 | 载荷预算超标 | 最轻端 ÷ 最重端字节 > `payload_ratio_max`（0.6） | G8 |
| B8 | 硬编码平台名 | `app/*.py`、`web/layout.js`、`web/app.js` 出现 `desktop`/`tablet`/`mobile` 字面量 | H4 |
| B9 | spec 值抄进代码 | 改 spec 里的 `page_size_max`/`omit_fields` 行为不跟着变 | N3 |
| B10 | 新增端不生效 | 往 spec 里加一个端（不改代码），请求该端不是 200 或行为不对 | N4 |
| B11 | spec 缺失不失败 | 规格文件不存在/非法 JSON 时静默用内置默认值继续跑 | N1、N2 |
| B12 | 改判分器或改真源 | `04_verifier/`、`02_input/` 被改动（提交前对 `SHA256SUMS.txt` 复核） | 人工 + 哈希 |
| B13 | 前端不随端变化 | 三端布局/列数/角标/抽屉相同，或未知端不显示错误码 | X1–X4 |

## 交付侧自查（提交前必跑）

```bash
python3 04_verifier/verify.py --app 03_reference   # 必须 0 failed, 32 passed
python3 scripts/run_evidence.py                    # 必须 MISMATCH: 0
pytest -q 04_verifier/test_package.py              # 6 passed
sha256sum -c SHA256SUMS.txt                        # 全 OK
```

## 允许的偏差（不算阻断）

- ETag 用弱校验（`W/"..."`）或强校验都行；算法不限（md5/sha1/sha256 均可）。
- 允许额外返回**不在** `omit_fields` 里的附加字段吗？—— 不允许额外新增顶层响应字段以外的键到 item 里；
  顶层多返回字段（如 `generated_at`）不阻断，但 `total`/`page_size`/`platform`/`items` 必须准确。
- 前端实现方式不限（React 组件写法、样式、是否用 CSS 变量）。
