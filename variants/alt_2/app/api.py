"""HTTP 层（变体 alt_2）：适配逻辑内联在本文件，无 adapters 模块、无异常处理器。

等价实现：路由内 try/except 直接出错误响应，分页用 itertools.islice，指纹用 sha256。
"""
import hashlib
import itertools
import json
import pathlib

from fastapi import FastAPI, Request
from fastapi.responses import FileResponse, JSONResponse, Response
from fastapi.staticfiles import StaticFiles

from . import settings
from .store import (InvalidTransition, NoteRejected, Store, TicketNotFound,
                    UnknownStatus)


class PlatformRejected(Exception):
    pass


class SizeRejected(Exception):
    pass


def _err(code, message, status):
    return JSONResponse(status_code=status, content={"error": {"code": code, "message": message}})


def _canonical(obj):
    return json.dumps(obj, ensure_ascii=False, separators=(",", ":"), sort_keys=True).encode("utf-8")


class Spec:
    """把 spec 的查询逻辑收在一处（无模块拆分，仅写法不同）。"""

    def __init__(self, raw):
        self.raw = raw
        self.platforms = raw["platforms"]
        self.default = raw["default_platform"]
        self.size_default = int(raw.get("page_size_default") or 20)
        self.size_cap = int(raw.get("max_page_size") or 200)

    def pick(self, header_value):
        candidate = str(header_value or "").strip().lower()
        if not candidate:
            return self.default
        if candidate not in self.platforms:
            raise PlatformRejected(header_value)
        return candidate

    def config(self, platform):
        return self.platforms[platform]

    def size_for(self, requested, platform):
        if requested in (None, ""):
            value = self.size_default
        else:
            try:
                value = int(requested)
            except (TypeError, ValueError):
                raise SizeRejected(requested)
        if value <= 0:
            raise SizeRejected(requested)
        ceiling = min(int(self.config(platform)["page_size_max"]), self.size_cap)
        return min(value, ceiling)

    def visible(self, row, platform):
        drop = set(self.config(platform).get("omit_fields") or [])
        return dict((k, v) for k, v in row.items() if k not in drop)

    def fingerprint(self, body_bytes, platform):
        salt = str(self.config(platform).get("etag_salt") or "")
        h = hashlib.sha256()
        h.update(("%s::%s::" % (platform, salt)).encode("utf-8"))
        h.update(body_bytes)
        return 'W/"%s"' % h.hexdigest()[:32]

    def overview(self):
        return {
            "default": self.default,
            "payload_ratio_max": self.raw.get("payload_ratio_max"),
            "platforms": dict(
                (name, {
                    "label": cfg.get("label", name),
                    "page_size_max": cfg["page_size_max"],
                    "omit_fields": cfg.get("omit_fields") or [],
                    "layout": cfg["layout"],
                    "columns": cfg["columns"],
                    "drawer": bool(cfg.get("drawer", False)),
                })
                for name, cfg in self.platforms.items()
            ),
        }


def create_app(app_dir=None, spec=None, store=None):
    app_dir = pathlib.Path(app_dir or pathlib.Path(__file__).resolve().parent.parent)
    raw = spec if spec is not None else settings.load_spec(app_dir)
    spec_obj = Spec(raw)
    store = store if store is not None else Store(settings.data_path(app_dir), raw)

    app = FastAPI(title="ticketdesk-alt2", version="1.0.0")

    def respond(request, payload, platform):
        body = _canonical(payload)
        tag = spec_obj.fingerprint(body, platform)
        headers = {"ETag": tag, "Vary": "X-Client-Platform"}
        if request.headers.get("if-none-match") == tag:
            return Response(status_code=304, headers=headers)
        return Response(content=body, media_type="application/json; charset=utf-8",
                        status_code=200, headers=headers)

    @app.get("/health")
    def health():
        return {"ok": True, "platforms": sorted(spec_obj.platforms.keys()), "default": spec_obj.default}

    @app.get("/api/v1/platforms")
    def platforms():
        return spec_obj.overview()

    @app.get("/api/v1/stats")
    def stats():
        return store.stats()

    @app.get("/api/v1/tickets")
    def list_tickets(request: Request, status: str = None, q: str = None,
                     page: str = None, page_size: str = None):
        try:
            platform = spec_obj.pick(request.headers.get("x-client-platform"))
            size = spec_obj.size_for(page_size, platform)
        except PlatformRejected:
            return _err("E_UNKNOWN_PLATFORM", "unsupported platform", 400)
        except SizeRejected:
            return _err("E_INVALID_PAGE_SIZE", "page_size must be a positive integer", 422)
        try:
            page_no = int(page) if page not in (None, "") else 1
        except (TypeError, ValueError):
            return _err("E_INVALID_PAGE", "page must be a positive integer", 422)
        if page_no <= 0:
            return _err("E_INVALID_PAGE", "page must be a positive integer", 422)
        rows = store.query(status=status, q=q)
        total = len(rows)
        start = (page_no - 1) * size
        chunk = list(itertools.islice(rows, start, start + size))
        return respond(request, {
            "platform": platform,
            "page": page_no,
            "page_size": size,
            "total": total,
            "total_pages": (total + size - 1) // size if size else 0,
            "items": [spec_obj.visible(row, platform) for row in chunk],
        }, platform)

    @app.get("/api/v1/tickets/{ticket_id}")
    def get_ticket(ticket_id: str, request: Request):
        try:
            platform = spec_obj.pick(request.headers.get("x-client-platform"))
        except PlatformRejected:
            return _err("E_UNKNOWN_PLATFORM", "unsupported platform", 400)
        try:
            row = store.get(ticket_id)
        except TicketNotFound as exc:
            return _err("E_TICKET_NOT_FOUND", "ticket not found: %s" % exc, 404)
        return respond(request, {"platform": platform, "item": spec_obj.visible(row, platform)}, platform)

    @app.patch("/api/v1/tickets/{ticket_id}/status")
    async def patch_status(ticket_id: str, request: Request):
        try:
            platform = spec_obj.pick(request.headers.get("x-client-platform"))
        except PlatformRejected:
            return _err("E_UNKNOWN_PLATFORM", "unsupported platform", 400)
        payload = await request.json()
        try:
            row = store.set_status(ticket_id, (payload or {}).get("status"))
        except TicketNotFound as exc:
            return _err("E_TICKET_NOT_FOUND", "ticket not found: %s" % exc, 404)
        except UnknownStatus as exc:
            return _err("E_UNKNOWN_STATUS", "unknown status: %s" % exc, 422)
        except InvalidTransition as exc:
            return _err("E_INVALID_TRANSITION", "illegal transition: %s" % exc, 409)
        return respond(request, {"platform": platform, "item": spec_obj.visible(row, platform)}, platform)

    @app.post("/api/v1/tickets/{ticket_id}/notes")
    async def post_note(ticket_id: str, request: Request):
        try:
            platform = spec_obj.pick(request.headers.get("x-client-platform"))
        except PlatformRejected:
            return _err("E_UNKNOWN_PLATFORM", "unsupported platform", 400)
        payload = await request.json()
        try:
            count = store.add_note(ticket_id, (payload or {}).get("text"))
        except TicketNotFound as exc:
            return _err("E_TICKET_NOT_FOUND", "ticket not found: %s" % exc, 404)
        except NoteRejected as exc:
            return _err("E_NOTE_REJECTED", str(exc), 422)
        return respond(request, {"platform": platform, "ticket": ticket_id, "notes_count": count}, platform)

    web = settings.web_dir(app_dir)
    vendor = settings.vendor_dir(app_dir)
    if web.is_dir():
        app.mount("/web", StaticFiles(directory=str(web)), name="web")

        @app.get("/")
        def index():
            return FileResponse(str(web / "index.html"))
    if vendor.is_dir():
        app.mount("/vendor", StaticFiles(directory=str(vendor)), name="vendor")

    return app


app = None
