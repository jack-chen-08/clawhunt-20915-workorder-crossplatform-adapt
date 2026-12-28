#!/usr/bin/env python3
"""20915 跨端适配题包 verifier。

用法：
  python3 04_verifier/verify.py --app 03_reference [--label reference] [--skip-ui] [--json out.json]

输出：每个用例一行 PASS/FAIL + 末尾两行汇总
  VERIFY: PASS n=32 fail=0
  RESULT reference 0 failed, 32 passed
退出码 0=全过，1=有失败，2=参数/环境错误。
"""
import argparse
import json
import pathlib
import sys
import time

HERE = pathlib.Path(__file__).resolve().parent
PACK_ROOT = HERE.parent
sys.path.insert(0, str(HERE))

import cases_api  # noqa: E402
import cases_ui  # noqa: E402
import harness  # noqa: E402
import oracle as oracle_mod  # noqa: E402


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--app", required=True, help="候选实现目录（含 app/ 与 web/）")
    ap.add_argument("--label", default=None)
    ap.add_argument("--skip-ui", action="store_true", help="跳过浏览器，X 组退化为 Node 布局探针")
    ap.add_argument("--only", default="", help="只跑指定组，如 R,G")
    ap.add_argument("--json", dest="json_out", default="")
    args = ap.parse_args()

    app_dir = pathlib.Path(args.app)
    if not app_dir.is_absolute():
        app_dir = (pathlib.Path.cwd() / app_dir).resolve()
    label = args.label or app_dir.name

    o = oracle_mod.Oracle(PACK_ROOT)
    h = harness.Harness(PACK_ROOT, app_dir, skip_ui=args.skip_ui)

    cases = list(cases_api.CASES) + list(cases_ui.CASES)
    only = {g.strip().upper() for g in args.only.split(",") if g.strip()}
    if only:
        cases = [c for c in cases if c[0][0] in only]

    # 候选缺失（空提交）时也要给出完整计数：直接判全部失败
    missing = not (app_dir / "app" / "api.py").is_file()
    results = []
    t0 = time.time()
    for cid, desc, fn in cases:
        if missing:
            ok, detail = False, "candidate missing: %s" % (app_dir / "app" / "api.py")
        else:
            try:
                ok, detail = fn(h, o)
            except Exception as exc:  # noqa: BLE001
                ok, detail = False, "%s: %s" % (type(exc).__name__, str(exc)[:160])
        results.append({"id": cid, "desc": desc, "ok": bool(ok), "detail": str(detail)})
        print("%s %s %s" % ("PASS" if ok else "FAIL", cid, detail))

    h.close()
    fail = sum(1 for r in results if not r["ok"])
    n = len(results)
    print("VERIFY: %s n=%d fail=%d elapsed=%.1fs" % ("PASS" if fail == 0 else "FAIL", n, fail, time.time() - t0))
    print("RESULT %s %d failed, %d passed" % (label, fail, n - fail))

    if args.json_out:
        path = pathlib.Path(args.json_out)
        path.write_text(json.dumps({"label": label, "app": str(app_dir), "total": n,
                                    "failed": fail, "passed": n - fail, "cases": results},
                                   ensure_ascii=False, indent=1), encoding="utf-8")
    # 清理 UI 服务日志，避免污染包体
    log = HERE / "_ui_server.log"
    if log.is_file():
        try:
            log.unlink()
        except OSError:
            pass
    return 0 if fail == 0 else 1


if __name__ == "__main__":
    try:
        sys.exit(main())
    except SystemExit:
        raise
    except Exception as exc:  # noqa: BLE001
        print("VERIFY: ERROR %s: %s" % (type(exc).__name__, exc))
        sys.exit(2)
