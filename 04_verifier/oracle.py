"""独立 oracle：只吃 spec 与 hidden/tickets_ref.json，不看候选代码。

所有期望值（字段集、页长上限、分页切片、载荷比、载荷大小）都在这里由
spec + 参考数据重算，因此候选实现换写法也能通过，只要行为对。
"""
import json
import os
import pathlib


def load_json(path):
    with open(path, "r", encoding="utf-8") as fh:
        return json.load(fh)


class Oracle:
    def __init__(self, pack_root):
        self.root = pathlib.Path(pack_root)
        self.spec = load_json(self.root / "02_input" / "adapt_spec.json")
        self.rows = load_json(self.root / "04_verifier" / "hidden" / "tickets_ref.json")["rows"]
        self.index = {r["id"]: r for r in self.rows}

    # --- 基础量 -----------------------------------------------------------
    @property
    def platforms(self):
        return list(self.spec["platforms"].keys())

    def default_platform(self):
        return self.spec["default_platform"]

    def extreme_platforms(self):
        """载荷最重端（页长上限最大）与最轻端（最小），避免任何端名字面量。"""
        names = self.platforms
        heavy = max(names, key=lambda n: self.spec["platforms"][n]["page_size_max"])
        light = min(names, key=lambda n: self.spec["platforms"][n]["page_size_max"])
        return heavy, light

    def page_size_max(self, platform):
        cfg = self.spec["platforms"][platform]
        return min(int(cfg["page_size_max"]), int(self.spec.get("max_page_size") or 200))

    def omit_fields(self, platform):
        return set(self.spec["platforms"][platform].get("omit_fields") or [])

    def layout_of(self, platform):
        cfg = self.spec["platforms"][platform]
        return {
            "layout": cfg["layout"],
            "columns": int(cfg["columns"]),
            "drawer": bool(cfg.get("drawer", False)),
        }

    def visible_keys(self, platform):
        cfg = self.spec["platforms"][platform]
        keys = set()
        for row in self.rows:
            keys |= set(row.keys())
        return sorted(keys - self.omit_fields(platform))

    # --- 查询重算 ---------------------------------------------------------
    def query(self, status=None, q=None):
        needle = (q or "").strip().lower()
        out = []
        for row in self.rows:
            if status and row.get("status") != status:
                continue
            if needle:
                hay = " ".join(
                    [
                        str(row.get("id", "")),
                        str(row.get("title", "")),
                        str(row.get("summary", "")),
                        " ".join(row.get("tags", []) or []),
                    ]
                ).lower()
                if needle not in hay:
                    continue
            out.append(row)
        out.sort(key=lambda r: r["id"])
        return out

    def project(self, row, platform):
        omit = self.omit_fields(platform)
        return {k: v for k, v in row.items() if k not in omit}

    def page(self, platform, page_no=1, requested_size=None, status=None, q=None):
        rows = self.query(status=status, q=q)
        size = requested_size if requested_size is not None else int(self.spec.get("page_size_default") or 20)
        size = max(1, min(int(size), self.page_size_max(platform)))
        start = (page_no - 1) * size
        chunk = rows[start:start + size]
        return {
            "platform": platform,
            "page": page_no,
            "page_size": size,
            "total": len(rows),
            "total_pages": (len(rows) + size - 1) // size,
            "items": [self.project(r, platform) for r in chunk],
        }

    def payload_ratio(self, heavy, light, requested_size=None, status=None, q=None):
        """轻端 / 重端 响应字节比（同查询条件）。"""
        a = self.page(light, requested_size=requested_size, status=status, q=q)
        b = self.page(heavy, requested_size=requested_size, status=status, q=q)
        size_a = len(json.dumps(a, ensure_ascii=False, separators=(",", ":"), sort_keys=True).encode("utf-8"))
        size_b = len(json.dumps(b, ensure_ascii=False, separators=(",", ":"), sort_keys=True).encode("utf-8"))
        return size_a / float(size_b), size_a, size_b

    def transitions(self):
        return self.spec.get("transitions") or {}

    def first_legal_edge(self):
        for src, targets in self.transitions().items():
            for dst in targets or []:
                for row in self.rows:
                    if row.get("status") == src:
                        return row["id"], src, dst
        return None

    def first_illegal_edge(self):
        for src, targets in self.transitions().items():
            for dst, _ in list(self.transitions().items()):
                if dst == src or dst in (targets or []):
                    continue
                for row in self.rows:
                    if row.get("status") == src:
                        return row["id"], src, dst
        return None

    def keyword(self):
        row = self.rows[0]
        tag = (row.get("tags") or ["工单"])[0]
        return tag

    def stats(self):
        by_status = {}
        by_priority = {}
        for row in self.rows:
            by_status[row["status"]] = by_status.get(row["status"], 0) + 1
            by_priority[row["priority"]] = by_priority.get(row["priority"], 0) + 1
        return {"total": len(self.rows), "by_status": by_status, "by_priority": by_priority}
