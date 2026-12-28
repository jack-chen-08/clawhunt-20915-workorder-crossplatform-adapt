#!/usr/bin/env python3
"""生成 SHA256SUMS.txt（逐文件哈希，排除 SHA256SUMS.txt 自身与缓存目录）。

用法（包根）：python3 scripts/make_sha256sums.py
校验：sha256sum -c SHA256SUMS.txt
"""
import hashlib
import pathlib

PACK = pathlib.Path(__file__).resolve().parent.parent
SKIP_DIRS = {".git", "__pycache__", ".pytest_cache", "node_modules", ".venv"}
SKIP_FILES = {"SHA256SUMS.txt"}


def sha256_of(path):
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def main():
    rows = []
    for p in sorted(PACK.rglob("*")):
        if not p.is_file():
            continue
        rel = p.relative_to(PACK).as_posix()
        if p.name in SKIP_FILES or any(part in SKIP_DIRS for part in p.parts):
            continue
        rows.append("%s  %s" % (sha256_of(p), rel))
    (PACK / "SHA256SUMS.txt").write_text("\n".join(rows) + "\n", encoding="utf-8")
    total_files = sum(1 for p in PACK.rglob("*") if p.is_file()
                      and not any(part in SKIP_DIRS for part in p.parts))
    print("SHA256SUMS.txt lines=%d, pack files=%d, coverage=%.0f%%" % (
        len(rows), total_files, 100.0 * len(rows) / max(1, total_files)))


if __name__ == "__main__":
    main()
