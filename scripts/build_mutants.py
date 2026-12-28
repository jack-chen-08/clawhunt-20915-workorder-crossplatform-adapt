"""六个变异体：每个只回退参考解的一个修复点（逐个定位缺陷）。

用法：python3 scripts/build_mutants.py    # 生成 mutants/mN_xxx/ 六个目录
"""
import os
import pathlib
import shutil
import sys

PACK = pathlib.Path(__file__).resolve().parent.parent
REF = PACK / "03_reference"
OUT = PACK / "mutants"

MUTANTS = [
    {
        "id": "m1_no_negotiation",
        "title": "端协商缺失：忽略请求头，一律按 spec 默认端响应",
        "file": "app/adapters.py",
        "patches": [(
            "        key = (header_value or \"\").strip().lower()\n"
            "        if not key:\n"
            "            key = self.default_platform\n"
            "        if key not in self.platforms:\n"
            "            raise UnknownPlatform(key)\n"
            "        return key\n",
            "        return self.default_platform\n",
        )],
        "expect_fail": ["G1", "G3", "G4", "G5", "G6", "G8", "G9", "G10", "G11", "H1", "H2"],
    },
    {
        "id": "m2_no_omit",
        "title": "载荷裁剪缺失：所有端返回全部字段",
        "file": "app/adapters.py",
        "patches": [(
            "        omit = set(self.config(platform).get(\"omit_fields\") or [])\n"
            "        return {k: v for k, v in row.items() if k not in omit}\n",
            "        return row\n",
        )],
        "expect_fail": ["G5", "G8", "N3", "N4", "X2", "X3"],
    },
    {
        "id": "m3_no_clamp",
        "title": "页长未夹取：page_size 原样回显",
        "file": "app/adapters.py",
        "patches": [(
            "        upper = min(int(self.config(platform)[\"page_size_max\"]), self.max_page_size)\n"
            "        return max(1, min(value, upper))\n",
            "        return value\n",
        )],
        "expect_fail": ["G6", "H2", "N3", "N4", "X2", "X3"],
    },
    {
        "id": "m4_etag_shared",
        "title": "缓存指纹未按端隔离且缺 Vary",
        "file": "app/adapters.py",
        "patches": [
            (
                "        h.update(platform.encode(\"utf-8\"))\n"
                "        h.update(b\"|\")\n"
                "        h.update(salt.encode(\"utf-8\"))\n"
                "        h.update(b\"|\")\n"
                "        h.update(body_bytes)\n",
                "        h.update(body_bytes)\n",
            ),
            (
                "    def vary_header(self, platform):\n        return \"X-Client-Platform\"\n",
                "    def vary_header(self, platform):\n        return \"\"\n",
            ),
        ],
        "expect_fail": ["G10", "G11"],
    },
    {
        "id": "m5_layout_fixed",
        "title": "前端布局写死三栏，不随 spec 变化",
        "file": "web/layout.js",
        "patches": [(
            "    var count = Number(cfg.columns) || 1;\n"
            "    return {\n"
            "      layout: cfg.layout,\n"
            "      columns: count,\n"
            "      drawer: !!cfg.drawer,\n"
            "      roles: COLUMN_ROLES.slice(0, count),\n"
            "      omit_fields: cfg.omit_fields || []\n"
            "    };\n",
            "    return {\n"
            "      layout: \"desktop-3col\",\n"
            "      columns: 3,\n"
            "      drawer: false,\n"
            "      roles: COLUMN_ROLES,\n"
            "      omit_fields: []\n"
            "    };\n",
        )],
        "expect_fail": ["X2", "X3"],
    },
    {
        "id": "m6_unknown_fallback",
        "title": "未知端静默回落默认端（不报 E_UNKNOWN_PLATFORM）",
        "file": "app/adapters.py",
        "patches": [(
            "        if key not in self.platforms:\n            raise UnknownPlatform(key)\n",
            "        if key not in self.platforms:\n            key = self.default_platform\n",
        )],
        "expect_fail": ["G4", "X4"],
    },
]


def build():
    if OUT.is_dir():
        shutil.rmtree(OUT)
    for m in MUTANTS:
        dst = OUT / m["id"]
        shutil.copytree(REF, dst, ignore=shutil.ignore_patterns("__pycache__", "*.pyc"))
        target = dst / m["file"]
        text = target.read_text(encoding="utf-8")
        for old, new in m["patches"]:
            if old not in text:
                raise SystemExit("mutant %s: patch anchor not found in %s" % (m["id"], m["file"]))
            text = text.replace(old, new, 1)
        target.write_text(text, encoding="utf-8")
        print("built %s -> %s" % (m["id"], dst))
    return len(MUTANTS)


if __name__ == "__main__":
    print("mutants built: %d" % build())
