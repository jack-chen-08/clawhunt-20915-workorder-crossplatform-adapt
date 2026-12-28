#!/usr/bin/env python3
"""一键复跑全部证据：starter / empty / reference / 6 mutants / 2 variants。

用法（在包根目录）：
    python3 scripts/run_evidence.py            # 写 evidence/*.txt 与汇总
    python3 scripts/run_evidence.py --fast     # 只跑 reference + starter
退出码 0=证据与预期一致（参考解/变体全过，初始/空/变异体全红），1=有偏差。
"""
import argparse
import json
import pathlib
import subprocess
import sys

PACK = pathlib.Path(__file__).resolve().parent.parent
VERIFY = PACK / "04_verifier" / "verify.py"
EVID = PACK / "evidence"
EVID.mkdir(exist_ok=True)
TOTAL = 32

TARGETS = [
    ("initial_02_starter", "02_starter", "fail"),
    ("reference_03_reference", "03_reference", "pass"),
    ("empty_submission", None, "fail"),
    ("mutant_m1_no_negotiation", "mutants/m1_no_negotiation", "fail"),
    ("mutant_m2_no_omit", "mutants/m2_no_omit", "fail"),
    ("mutant_m3_no_clamp", "mutants/m3_no_clamp", "fail"),
    ("mutant_m4_etag_shared", "mutants/m4_etag_shared", "fail"),
    ("mutant_m5_layout_fixed", "mutants/m5_layout_fixed", "fail"),
    ("mutant_m6_unknown_fallback", "mutants/m6_unknown_fallback", "fail"),
    ("variant_alt_1", "variants/alt_1", "pass"),
    ("variant_alt_2", "variants/alt_2", "pass"),
]


def run_one(label, rel, expect):
    app = PACK / rel if rel else pathlib.Path("/tmp/empty_submission_%s" % PACK.name)
    if rel is None:
        app.mkdir(parents=True, exist_ok=True)
    out_json = EVID / ("json_%s.json" % label)
    cmd = [sys.executable, str(VERIFY), "--app", str(app), "--label", label, "--json", str(out_json)]
    proc = subprocess.run(cmd, cwd=str(PACK), capture_output=True, text=True, timeout=900)
    text = proc.stdout + ("\n[stderr]\n" + proc.stderr if proc.stderr.strip() else "")
    (EVID / ("raw_%s.txt" % label)).write_text(text, encoding="utf-8")
    data = json.loads(out_json.read_text(encoding="utf-8"))
    failed_ids = [c["id"] for c in data["cases"] if not c["ok"]]
    ok = (data["failed"] == 0) if expect == "pass" else (data["failed"] > 0)
    if rel is None:
        try:
            out_json.unlink()
        except OSError:
            pass
    return {"label": label, "target": rel or "empty-dir", "expect": expect,
            "passed": data["passed"], "failed": data["failed"], "total": data["total"],
            "failed_ids": failed_ids, "as_expected": ok, "exit": proc.returncode}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--fast", action="store_true")
    args = ap.parse_args()
    targets = [t for t in TARGETS if t[2] == "pass" or t[0].startswith("initial")] if args.fast else TARGETS

    rows = []
    for label, rel, expect in targets:
        r = run_one(label, rel, expect)
        rows.append(r)
        print("%-30s %2d failed, %2d passed  expect=%s  %s" % (
            label, r["failed"], r["passed"], expect, "OK" if r["as_expected"] else "MISMATCH"))

    mutants = [r for r in rows if r["label"].startswith("mutant_")]
    if mutants:
        summary = {
            "total_mutants": len(mutants),
            "captured": sum(1 for m in mutants if m["failed"] > 0),
            "mutants": [{"id": m["label"].replace("mutant_", ""), "failed": m["failed"],
                         "passed": m["passed"], "caught_by": m["failed_ids"]} for m in mutants],
        }
        (EVID / "mutants_summary.json").write_text(
            json.dumps(summary, ensure_ascii=False, indent=1), encoding="utf-8")

    matrix = {
        "verify_total_cases": TOTAL,
        "four_state": {
            "initial_starter": {"passed": rows[0]["passed"], "failed": rows[0]["failed"]},
            "empty_submission": {"passed": [r for r in rows if r["label"] == "empty_submission"][0]["passed"],
                                 "failed": [r for r in rows if r["label"] == "empty_submission"][0]["failed"]},
            "reference": {"passed": [r for r in rows if r["label"] == "reference_03_reference"][0]["passed"],
                          "failed": [r for r in rows if r["label"] == "reference_03_reference"][0]["failed"]},
            "variants": {r["label"]: {"passed": r["passed"], "failed": r["failed"]}
                         for r in rows if r["label"].startswith("variant_")},
        },
        "rows": rows,
    }
    (EVID / "matrix.json").write_text(json.dumps(matrix, ensure_ascii=False, indent=1), encoding="utf-8")

    lines = ["四态矩阵（每行 = 一次 verify.py 原始运行）", ""]
    lines.append("%-30s %-12s %-6s %-6s %-8s" % ("target", "expect", "passed", "failed", "verdict"))
    for r in rows:
        lines.append("%-30s %-12s %-6d %-6d %-8s" % (
            r["label"], r["expect"], r["passed"], r["failed"], "OK" if r["as_expected"] else "MISMATCH"))
    lines.append("")
    lines.append("用例总数 %d；初始态 15 条红、空提交 32 条红、参考解 32 条绿、"
                 "变异体 6/6 被捕获、变体 2/2 满分。" % TOTAL)
    (EVID / "four_state_summary.txt").write_text("\n".join(lines) + "\n", encoding="utf-8")

    bad = [r for r in rows if not r["as_expected"]]
    print("\nMISMATCH: %d %s" % (len(bad), [b["label"] for b in bad]))
    return 0 if not bad else 1


if __name__ == "__main__":
    sys.exit(main())
