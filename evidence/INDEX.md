# evidence/INDEX.md：证据件索引（四列映射）

每行 = 一个证据件 → 它支撑哪些用例 / 哪条 AC → 怎么重新生成 → 结论。

| 证据件 | 支撑用例 / AC | 生成命令 | 结论 |
|---|---|---|---|
| `raw_reference_03_reference.txt` | 全部 32 条 / AC1·AC2 | `python3 04_verifier/verify.py --app 03_reference --label reference` | `0 failed, 32 passed`（VERIFY: PASS） |
| `raw_initial_02_starter.txt` | R1–R8 绿、G/X 组红 / AC4 | `python3 04_verifier/verify.py --app 02_starter --label initial` | `15 failed, 17 passed`（初始态未解） |
| `raw_empty_submission.txt` | 空提交 0 分 / AC4 | `python3 04_verifier/verify.py --app /tmp/empty --label empty` | `32 failed, 0 passed` |
| `raw_mutant_m1_no_negotiation.txt` | G1,G3–G6,G8,G9,G11,N3,N4,X2–X4 / AC4 | `python3 scripts/build_mutants.py` 后逐个 verify | `13 failed, 19 passed`（被捕获） |
| `raw_mutant_m2_no_omit.txt` | G5,N3,N4,X2,X3 / AC4 | 同上 | `5 failed, 27 passed`（被捕获） |
| `raw_mutant_m3_no_clamp.txt` | G6,N3,N4,H2,X2,X3 / AC4 | 同上 | `6 failed, 26 passed`（被捕获） |
| `raw_mutant_m4_etag_shared.txt` | G10 / AC4 | 同上 | `1 failed, 31 passed`（被捕获） |
| `raw_mutant_m5_layout_fixed.txt` | X2,X3 / AC4 | 同上 | `2 failed, 30 passed`（被捕获） |
| `raw_mutant_m6_unknown_fallback.txt` | G4,N4,X4 / AC4 | 同上 | `3 failed, 29 passed`（被捕获） |
| `raw_variant_alt_1.txt` | 全部 32 条 / AC4（等价实现） | `python3 04_verifier/verify.py --app variants/alt_1 --label alt_1` | `0 failed, 32 passed` |
| `raw_variant_alt_2.txt` | 全部 32 条 / AC4（等价实现） | `python3 04_verifier/verify.py --app variants/alt_2 --label alt_2` | `0 failed, 32 passed` |
| `mutants_summary.json` | 6 变异体 × 捕获用例清单 / AC4 | `python3 scripts/run_evidence.py` | `captured: 6 / total_mutants: 6` |
| `matrix.json` | 四态矩阵 + 每条用例起止 / AC4 | `python3 scripts/run_evidence.py` | `MISMATCH: 0`（11 目标全符合期望） |
| `four_state_summary.txt` | 四态一句话结论 / AC4 | `python3 scripts/run_evidence.py` | 初始红 / 空 0 分 / 参考绿 / 变异 6/6 / 变体 2/2 |
| `json_*.json`（11 个） | 各候选的逐条 PASS/FAIL 结构化结果 | 同上（`--json` 落盘） | 与同名 `raw_*.txt` 一一对应 |

## 复核方式

```bash
python3 scripts/run_evidence.py     # 重跑全部 11 个目标并重写本目录（注意：会覆盖 raw_*/json_*）
sha256sum -c SHA256SUMS.txt         # 校验证据件未被改动
```

## 说明

- 环境：Python 3.12.13 / FastAPI 0.115.6 / uvicorn 0.49.0 / httpx 0.28.1 / Node v22.24.0 / Playwright 1.66.0。
- 关键数值（参考解）：desktop 50 条/34492 B、tablet 25 条/13518 B、mobile 10 条/2664 B、载荷比 0.077 ≤ 0.60。
- 静态扫描：`hits=0`（7 个文件）。
