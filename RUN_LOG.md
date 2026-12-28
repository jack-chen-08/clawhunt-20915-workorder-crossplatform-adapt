# RUN_LOG：本轮实测原始记录（2026-12-28，不做转述）

## 1. 参考解全量判分

```text
$ python3 04_verifier/verify.py --app 03_reference --label reference
（完整 32 行见 evidence/raw_reference_03_reference.txt，末 4 行如下）
PASS X3 layout=mobile-1col cols=1 items=10/10 drawer=1 notes=0 att=0
PASS X4 error_code=E_UNKNOWN_PLATFORM cols=0
PASS X5 status_open=16/16 with_q=4/4
VERIFY: PASS n=32 fail=0 elapsed=5.9s
RESULT reference_03_reference 0 failed, 32 passed
```

## 2. 初始 workspace（应有红）

```text
$ python3 04_verifier/verify.py --app 02_starter --label initial
VERIFY: FAIL n=32 fail=15 elapsed=14.9s
RESULT initial_02_starter 15 failed, 17 passed
```

## 3. 全量证据复跑（四态 + 变异体 + 变体）

```text
$ python3 scripts/run_evidence.py
initial_02_starter             15 failed, 17 passed  expect=fail  OK
reference_03_reference          0 failed, 32 passed  expect=pass  OK
empty_submission               32 failed,  0 passed  expect=fail  OK
mutant_m1_no_negotiation       13 failed, 19 passed  expect=fail  OK
mutant_m2_no_omit               5 failed, 27 passed  expect=fail  OK
mutant_m3_no_clamp              6 failed, 26 passed  expect=fail  OK
mutant_m4_etag_shared           1 failed, 31 passed  expect=fail  OK
mutant_m5_layout_fixed          2 failed, 30 passed  expect=fail  OK
mutant_m6_unknown_fallback      3 failed, 29 passed  expect=fail  OK
variant_alt_1                   0 failed, 32 passed  expect=pass  OK
variant_alt_2                   0 failed, 32 passed  expect=pass  OK

MISMATCH: 0 []
```

## 4. 关键数值（参考解，同一进程内实测）

```text
$ python3 measure20915.py   （包外临时测量脚本；等价值均为 verify.py 的 G6/G7/G8 断言）
spec platforms: ['desktop', 'tablet', 'mobile']
desktop  page_size=50 items=50 bytes= 34492 extra_fields=['attachments', 'audit', 'notes'] etag=W/"e963c533f8c vary=X-Client-Platform
tablet   page_size=25 items=25 bytes= 13518 extra_fields=['attachments', 'notes'] etag=W/"f8c57113299 vary=X-Client-Platform
mobile   page_size=10 items=10 bytes=  2664 extra_fields=[] etag=W/"a2b3f05bd76 vary=X-Client-Platform
payload ratio mobile/desktop = 2664/34492 = 0.077 (max 0.60)
304 same-platform: 304
200 cross-platform: 200
unknown -> 400 E_UNKNOWN_PLATFORM
query-param ignored -> desktop
no header -> desktop
filter open total: 16
stats total: 64
```

## 5. 无硬编码证明（静态扫描）

```text
$ grep -rniE "\b(desktop|tablet|mobile)\b" 03_reference/app/*.py 03_reference/web/layout.js 03_reference/web/app.js | wc -l
0
```

判分器内同款扫描：`PASS H4 scanned=7 hits=0 []`（扫 7 个文件，0 命中）。

## 6. 降级路径（无浏览器）

```text
$ python3 04_verifier/verify.py --app 03_reference --label reference --skip-ui
FAIL X5 ui-unavailable: no browser
VERIFY: FAIL n=32 fail=2 elapsed=2.8s
RESULT reference 2 failed, 30 passed
```

（X1–X3 走 `tools/layout_probe.js`，标 `mode=static_precheck`；X4、X5 需真实渲染，不假装通过。）

## 7. 客户侧自检

```text
$ python3 -m pytest -q 04_verifier/test_package.py
......                                                                   [100%]
6 passed in 54.54s
```

## 8. 时间与资源

- 参考解判分 ≈ 5.9s；初始态 ≈ 14.9s（失败用例含等待）；全量证据 ≈ 100s。
- 峰值内存 < 300 MB（单进程 TestClient + 无头 Chromium）。
- 无网络出口请求（loopback only）。
