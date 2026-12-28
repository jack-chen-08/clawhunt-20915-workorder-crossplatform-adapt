#!/usr/bin/env python3
"""客户验收自检（pytest）：在包根目录跑 `pytest -q 04_verifier/test_package.py`。

只做黑盒断言：调 verify.py 看退出码与汇总行，不复用候选代码。
"""
import json
import pathlib
import subprocess
import sys

PACK = pathlib.Path(__file__).resolve().parent.parent
VERIFY = PACK / "04_verifier" / "verify.py"


def run(app_rel, timeout=600):
    cmd = [sys.executable, str(VERIFY), "--app", str(PACK / app_rel), "--label", app_rel]
    proc = subprocess.run(cmd, cwd=str(PACK), capture_output=True, text=True, timeout=timeout)
    return proc.returncode, proc.stdout + proc.stderr


def test_reference_is_full_score():
    rc, out = run("03_reference")
    assert rc == 0, out[-2000:]
    assert "0 failed, 32 passed" in out, out[-2000:]


def test_initial_workspace_is_not_resolved():
    rc, out = run("02_starter")
    assert rc != 0, out[-2000:]
    assert "0 failed, 32 passed" not in out


def test_mutant_is_caught():
    rc, out = run("mutants/m1_no_negotiation")
    assert rc != 0, out[-2000:]
    assert "G4" in out and "FAIL G4" in out, out[-2000:]


def test_variants_are_full_score():
    for rel in ("variants/alt_1", "variants/alt_2"):
        rc, out = run(rel)
        assert rc == 0, out[-2000:]
        assert "0 failed, 32 passed" in out, out[-2000:]


def test_case_count_is_stable():
    rc, out = run("03_reference")
    assert "n=32" in out, out[-500:]


def test_shipped_matrix_is_consistent():
    matrix = json.loads((PACK / "evidence" / "matrix.json").read_text(encoding="utf-8"))
    assert matrix["verify_total_cases"] == 32
    assert all(row["as_expected"] for row in matrix["rows"]), matrix["rows"]
    four = matrix["four_state"]
    assert four["reference"]["failed"] == 0
    assert four["empty_submission"]["passed"] == 0
    assert four["initial_starter"]["failed"] > 0
    summary = json.loads((PACK / "evidence" / "mutants_summary.json").read_text(encoding="utf-8"))
    assert summary["total_mutants"] == 6 and summary["captured"] == 6
