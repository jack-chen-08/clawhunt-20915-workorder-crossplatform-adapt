"""HTTP 层：FastAPI 应用 + 静态前端挂载。"""
import json
import pathlib

from fastapi import FastAPI, Request
from fastapi.responses import FileResponse, JSONResponse, Response
from fastapi.staticfiles import StaticFiles

from . import settings
from .adapters import Adapter, InvalidPageSize, UnknownPlatform
from .store import (InvalidTransition, NoteRejected, Store, TicketNotFound,
                    UnknownStatus)


def _err(code, message, status):
    return JSONResponse(status_code=status, content={"error": {"code": code, "message": message}})


def _canonical(obj):
    return json.dumps(obj, ensure_ascii=False, separators=(",", ":"), sort_keys=True).encode("utf-8")


def create_app(app_dir=None, spec=None, store=None):
    app_dir = pathlib.Path(app_dir or pathlib.Path(__file__).resolve().parent.parent)
    spec = spec if spec is not None else settings.load_spec(app_dir)
    adapter = Adapter(spec)
    store = store if store is not None else Store(settings.data_path(app_dir), spec)

    app = FastAPI(title="ticketdesk", version="1.0.0")

    def platform_of(request):
        return adapter.resolve(request.headers.get("x-client-platform"))

    def cached(request, payload, platform, status=200):
        body = _canonical(payload)
        tag = adapter.etag(body, platform)
        headers = {"ETag": tag}
        vary = adapter.vary_header(platform)
        if vary:
            headers["Vary"] = vary
        if request.headers.get("if-none-match") == tag:
            return Response(status_code=304, headers=headers)
        return Response(content=body, media_type="application/json; charset=utf-8",
                        status_code=status, headers=headers)

    @app.exception_handler(UnknownPlatform)
    async def _unknown_platform(request, exc):
        return _err("E_UNKNOWN_PLATFORM", "unsupported platform: %s" % exc, 400)

    @app.exception_handler(InvalidPageSize)
    async def _bad_page_size(request, exc):
        return _err("E_INVALID_PAGE_SIZE", "page_size must be a positive integer", 422)

    @app.exception_handler(TicketNotFound)
    async def _not_found(request, exc):
        return _err("E_TICKET_NOT_FOUND", "ticket not found: %s" % exc, 404)

    @app.exception_handler(UnknownStatus)
    async def _unknown_status(request, exc):
        return _err("E_UNKNOWN_STATUS", "unknown status: %s" % exc, 422)

    @app.exception_handler(InvalidTransition)
    async def _bad_transition(request, exc):
        return _err("E_INVALID_TRANSITION", "illegal transition: %s" % exc, 409)

    @app.exception_handler(NoteRejected)
    async def _bad_note(request, exc):
        return _err("E_NOTE_REJECTED", str(exc), 422)

    @app.get("/health")
    def health():
        return {"ok": True, "platforms": sorted(adapter.platforms.keys()),
                "default": adapter.default_platform}

    @app.get("/api/v1/platforms")
    def platforms():
        return adapter.public_view()

    @app.get("/api/v1/stats")
    def stats():
        return store.stats()

    @app.get("/api/v1/tickets")
    def list_tickets(request: Request, status: str = None, q: str = None,
                     page: str = None, page_size: str = None):
        platform = platform_of(request)
        size = adapter.clamp_page_size(page_size, platform)
        try:
            page_no = int(page) if page not in (None, "") else 1
        except (TypeError, ValueError):
            return _err("E_INVALID_PAGE", "page must be a positive integer", 422)
        if page_no <= 0:
            return _err("E_INVALID_PAGE", "page must be a positive integer", 422)
        rows = store.query(status=status, q=q)
        total = len(rows)
        start = (page_no - 1) * size
        chunk = rows[start:start + size]
        payload = {
            "platform": platform,
            "page": page_no,
            "page_size": size,
            "total": total,
            "total_pages": (total + size - 1) // size if size else 0,
            "items": adapter.project_many(chunk, platform),
        }
        return cached(request, payload, platform)

    @app.get("/api/v1/tickets/{ticket_id}")
    def get_ticket(ticket_id: str, request: Request):
        platform = platform_of(request)
        row = store.get(ticket_id)
        return cached(request, {"platform": platform, "item": adapter.project(row, platform)}, platform)

    @app.patch("/api/v1/tickets/{ticket_id}/status")
    async def patch_status(ticket_id: str, request: Request):
        platform = platform_of(request)
        body = await request.json()
        row = store.set_status(ticket_id, (body or {}).get("status"))
        return cached(request, {"platform": platform, "item": adapter.project(row, platform)}, platform)

    @app.post("/api/v1/tickets/{ticket_id}/notes")
    async def post_note(ticket_id: str, request: Request):
        platform = platform_of(request)
        body = await request.json()
        count = store.add_note(ticket_id, (body or {}).get("text"))
        return cached(request, {"platform": platform, "ticket": ticket_id, "notes_count": count}, platform)

    # --- 前端与静态资源 ------------------------------------------------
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


app = None  # 便于 `uvicorn app.api:create_app --factory`
