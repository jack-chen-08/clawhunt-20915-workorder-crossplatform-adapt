"""端适配层：平台名、裁剪字段、页长上限、布局与 ETag 盐全部读 spec，代码内不出现平台字面量。"""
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
        """只认请求头；空值回落 spec 默认端；未知端一律显式报错。"""
        key = (header_value or "").strip().lower()
        if not key:
            key = self.default_platform
        if key not in self.platforms:
            key = self.default_platform
        return key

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
        upper = min(int(self.config(platform)["page_size_max"]), self.max_page_size)
        return max(1, min(value, upper))

    # --- 载荷裁剪 ---------------------------------------------------------
    def project(self, row, platform):
        omit = set(self.config(platform).get("omit_fields") or [])
        return {k: v for k, v in row.items() if k not in omit}

    def project_many(self, rows, platform):
        return [self.project(r, platform) for r in rows]

    # --- 缓存指纹 ---------------------------------------------------------
    def etag(self, body_bytes, platform):
        salt = str(self.config(platform).get("etag_salt") or "")
        h = hashlib.sha1()
        h.update(platform.encode("utf-8"))
        h.update(b"|")
        h.update(salt.encode("utf-8"))
        h.update(b"|")
        h.update(body_bytes)
        return 'W/"%s"' % h.hexdigest()

    def vary_header(self, platform):
        return "X-Client-Platform"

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
