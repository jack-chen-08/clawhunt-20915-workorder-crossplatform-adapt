"""端适配层（初始实现，待补：端协商、载荷裁剪、页长夹取、缓存指纹按端隔离）。"""
import hashlib


class UnknownPlatform(Exception):
    code = "E_UNKNOWN_PLATFORM"


class InvalidPageSize(Exception):
    code = "E_INVALID_PAGE_SIZE"


class Adapter:
    def __init__(self, spec):
        self.spec = spec
        self.platforms = spec["platforms"]
        self.default_platform = spec["default_platform"]
        self.page_size_default = int(spec.get("page_size_default") or 20)
        self.max_page_size = int(spec.get("max_page_size") or 200)

    # --- 平台协商 ---------------------------------------------------------
    def resolve(self, header_value):
        """TODO: 目前一律按默认端处理，未读取请求头，也未校验端是否存在于 spec。"""
        return self.default_platform

    def config(self, platform):
        return self.platforms[platform]

    # --- 页长夹取 ---------------------------------------------------------
    def clamp_page_size(self, requested, platform):
        if requested is None or requested == "":
            requested = self.page_size_default
        try:
            value = int(requested)
        except (TypeError, ValueError):
            raise InvalidPageSize(requested)
        if value <= 0:
            raise InvalidPageSize(requested)
        return value

    # --- 载荷裁剪 ---------------------------------------------------------
    def project(self, row, platform):
        """TODO: 未按端裁剪字段，各行原样返回。"""
        return row

    def project_many(self, rows, platform):
        return [self.project(r, platform) for r in rows]

    # --- 缓存指纹 ---------------------------------------------------------
    def etag(self, body_bytes, platform):
        return 'W/"%s"' % hashlib.sha1(body_bytes).hexdigest()

    def vary_header(self, platform):
        return ""

    # --- 公共视图 ---------------------------------------------------------
    def public_view(self):
        view = {}
        for name, cfg in self.platforms.items():
            view[name] = {
                "label": cfg.get("label", name),
                "page_size_max": cfg["page_size_max"],
                "omit_fields": cfg.get("omit_fields") or [],
                "layout": cfg["layout"],
                "columns": cfg["columns"],
                "drawer": bool(cfg.get("drawer", False)),
            }
        return {
            "default": self.default_platform,
            "payload_ratio_max": self.spec.get("payload_ratio_max"),
            "platforms": view,
        }
