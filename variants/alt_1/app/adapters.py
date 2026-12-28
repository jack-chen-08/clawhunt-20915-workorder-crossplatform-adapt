"""端适配层（变体 alt_1）：casefold 索引 + frozenset 裁剪 + md5 指纹，等价但写法不同。"""
import hashlib


class UnknownPlatform(Exception):
    code = "E_UNKNOWN_PLATFORM"


class InvalidPageSize(Exception):
    code = "E_INVALID_PAGE_SIZE"


class Adapter:
    def __init__(self, spec):
        self.spec = spec
        self.platforms = dict(spec["platforms"])
        self.default_platform = spec["default_platform"]
        self.page_size_default = int(spec.get("page_size_default") or 20)
        self.max_page_size = int(spec.get("max_page_size") or 200)
        self._index = {str(name).casefold(): name for name in self.platforms}
        self._drop = {name: frozenset(cfg.get("omit_fields") or []) for name, cfg in self.platforms.items()}

    def resolve(self, header_value):
        raw = str(header_value or "").strip().casefold()
        if not raw:
            return self.default_platform
        if raw not in self._index:
            raise UnknownPlatform(header_value)
        return self._index[raw]

    def config(self, platform):
        return self.platforms[platform]

    def clamp_page_size(self, requested, platform):
        if requested is None or requested == "":
            value = self.page_size_default
        else:
            try:
                value = int(requested)
            except (TypeError, ValueError):
                raise InvalidPageSize(requested)
        if value <= 0:
            raise InvalidPageSize(requested)
        ceiling = int(self.config(platform)["page_size_max"])
        if self.max_page_size and ceiling > self.max_page_size:
            ceiling = self.max_page_size
        return value if value < ceiling else ceiling

    def project(self, row, platform):
        drop = self._drop[platform]
        return {k: row[k] for k in row if k not in drop}

    def project_many(self, rows, platform):
        return [self.project(row, platform) for row in rows]

    def etag(self, body_bytes, platform):
        salt = str(self.config(platform).get("etag_salt") or "")
        digest = hashlib.md5()
        digest.update(salt.encode("utf-8"))
        digest.update(b"\n")
        digest.update(platform.encode("utf-8"))
        digest.update(b"\n")
        digest.update(body_bytes)
        return '"%s-%d"' % (digest.hexdigest()[:20], len(body_bytes))

    def vary_header(self, platform):
        return "X-Client-Platform"

    def public_view(self):
        view = {}
        for name in sorted(self.platforms):
            cfg = self.platforms[name]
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
