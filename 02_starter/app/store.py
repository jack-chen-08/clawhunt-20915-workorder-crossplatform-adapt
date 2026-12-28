"""内存工单仓储（数据来自 data/tickets.json，纯合成样例）。"""
import json
import pathlib


class TicketNotFound(Exception):
    code = "E_TICKET_NOT_FOUND"


class UnknownStatus(Exception):
    code = "E_UNKNOWN_STATUS"


class InvalidTransition(Exception):
    code = "E_INVALID_TRANSITION"


class NoteRejected(Exception):
    code = "E_NOTE_REJECTED"


class Store:
    def __init__(self, path, spec):
        self.path = pathlib.Path(path)
        if not self.path.is_file():
            raise RuntimeError("data file not found: %s" % self.path)
        with open(self.path, "r", encoding="utf-8") as fh:
            doc = json.load(fh)
        rows = doc.get("rows") if isinstance(doc, dict) else doc
        if not isinstance(rows, list):
            raise ValueError("data rows must be a list")
        self.rows = rows
        self.spec = spec
        self.index = {r["id"]: r for r in self.rows}

    def all(self):
        return list(self.rows)

    def get(self, ticket_id):
        row = self.index.get(ticket_id)
        if row is None:
            raise TicketNotFound(ticket_id)
        return row

    def query(self, status=None, q=None):
        out = []
        needle = (q or "").strip().lower()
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

    def set_status(self, ticket_id, new_status):
        statuses = self.spec.get("statuses") or []
        transitions = self.spec.get("transitions") or {}
        if new_status not in statuses:
            raise UnknownStatus(new_status)
        row = self.get(ticket_id)
        current = row.get("status")
        if new_status == current:
            return row
        allowed = transitions.get(current) or []
        if new_status not in allowed:
            raise InvalidTransition("%s -> %s" % (current, new_status))
        row["status"] = new_status
        return row

    def add_note(self, ticket_id, text):
        limit = int(self.spec.get("notes_max_len") or 280)
        cleaned = (text or "").strip()
        if not cleaned or len(cleaned) > limit:
            raise NoteRejected("note length must be 1..%d" % limit)
        row = self.get(ticket_id)
        notes = row.setdefault("notes", [])
        notes.append({"author": "api-client", "at": "2026-11-30T00:00:00Z", "text": cleaned})
        return len(notes)

    def stats(self):
        by_status = {}
        by_priority = {}
        for row in self.rows:
            by_status[row["status"]] = by_status.get(row["status"], 0) + 1
            by_priority[row["priority"]] = by_priority.get(row["priority"], 0) + 1
        return {"total": len(self.rows), "by_status": by_status, "by_priority": by_priority}
