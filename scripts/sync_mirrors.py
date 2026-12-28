#!/usr/bin/env python3
"""把主目录同步成门禁口径的镜像目录：02_starter→starter/、03_reference→solution/、04_verifier→verifier/。

用法（包根）：python3 scripts/sync_mirrors.py
注意：镜像目录是**只读副本**，任何修改请改主目录后重跑本脚本 + make_sha256sums.py。
"""
import pathlib
import shutil

PACK = pathlib.Path(__file__).resolve().parent.parent
PAIRS = [("02_starter", "starter"), ("03_reference", "solution"), ("04_verifier", "verifier")]
IGNORE = shutil.ignore_patterns("__pycache__", "*.pyc", ".pytest_cache", "_ui_server.log")


def main():
    for src_name, dst_name in PAIRS:
        src, dst = PACK / src_name, PACK / dst_name
        if not src.is_dir():
            raise SystemExit("missing source dir: %s" % src)
        if dst.exists():
            shutil.rmtree(dst)
        shutil.copytree(src, dst, ignore=IGNORE)
        n = sum(1 for p in dst.rglob("*") if p.is_file())
        print("mirrored %s -> %s (%d files)" % (src_name, dst_name, n))


if __name__ == "__main__":
    main()
