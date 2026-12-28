"""配置装载：所有平台差异一律来自 02_input/adapt_spec.json，代码内不写平台名。"""
import json
import os
import pathlib

REQUIRED_KEYS = (
    "default_platform",
    "platforms",
    "statuses",
    "transitions",
    "payload_ratio_max",
)


def find_pack_root(start):
    """从 start 向上找包含 02_input/adapt_spec.json 的目录。"""
    p = pathlib.Path(start).resolve()
    for cand in [p] + list(p.parents):
        if (cand / "02_input" / "adapt_spec.json").is_file():
            return cand
    return None


def spec_path(app_dir=None):
    env = os.environ.get("DESK_SPEC")
    if env:
        return pathlib.Path(env)
    root = find_pack_root(app_dir or pathlib.Path(__file__).resolve().parent)
    if root is not None:
        return root / "02_input" / "adapt_spec.json"
    return pathlib.Path("02_input/adapt_spec.json")


def load_spec(app_dir=None):
    """读规格；文件缺失或结构不合法时抛异常（fail-closed，不做静默兜底）。"""
    path = spec_path(app_dir)
    if not pathlib.Path(path).is_file():
        raise RuntimeError("spec file not found: %s" % path)
    with open(path, "r", encoding="utf-8") as fh:
        spec = json.load(fh)
    if not isinstance(spec, dict):
        raise ValueError("spec root must be an object")
    missing = [k for k in REQUIRED_KEYS if k not in spec]
    if missing:
        raise ValueError("spec missing keys: %s" % ",".join(missing))
    names = spec.get("platforms")
    if not isinstance(names, dict) or not names:
        raise ValueError("spec.platforms must be a non-empty object")
    if spec.get("default_platform") not in names:
        raise ValueError("default_platform not present in platforms")
    for name, cfg in names.items():
        for field in ("page_size_max", "layout", "columns", "etag_salt"):
            if field not in cfg:
                raise ValueError("platform %s missing field %s" % (name, field))
    return spec


def data_path(app_dir=None):
    env = os.environ.get("DESK_DATA")
    if env:
        return pathlib.Path(env)
    base = pathlib.Path(app_dir).resolve() if app_dir else pathlib.Path(__file__).resolve().parent.parent
    return base / "data" / "tickets.json"


def web_dir(app_dir=None):
    base = pathlib.Path(app_dir).resolve() if app_dir else pathlib.Path(__file__).resolve().parent.parent
    return base / "web"


def vendor_dir(app_dir=None):
    env = os.environ.get("DESK_VENDOR")
    if env:
        return pathlib.Path(env)
    root = find_pack_root(app_dir or pathlib.Path(__file__).resolve().parent.parent)
    if root is not None:
        return root / "02_input" / "vendor"
    return pathlib.Path("02_input/vendor")
