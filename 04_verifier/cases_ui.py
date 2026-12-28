"""X 组用例：页面呈现与交互（浏览器优先，缺浏览器时退化为 Node 布局探针）。"""
PAGE_SIZE_PREF = 50


def _browser(h):
    if h.skip_ui:
        return None
    try:
        return h.browser()
    except Exception as exc:  # noqa: BLE001
        h.ui_note = str(exc)[:160]
        h.skip_ui = True
        return None


def _mid_platform(o):
    for p in o.platforms:
        if o.layout_of(p)["columns"] == 2:
            return p
    return o.platforms[1] if len(o.platforms) > 1 else o.platforms[0]


def _slim_platform(o):
    for p in o.platforms:
        if o.layout_of(p)["drawer"]:
            return p
    return o.platforms[-1]


def _dom(page):
    return page.evaluate(
        """() => {
            const root = document.querySelector('[data-role=root]');
            const roles = (name) => document.querySelectorAll('[data-role=' + name + ']').length;
            const err = document.querySelector('[data-role=error-code]');
            return {
              layout: root ? root.dataset.layout : null,
              columns: root ? root.dataset.columns : null,
              platform: root ? root.dataset.platform : null,
              state: root ? root.dataset.state : null,
              colCount: roles('col'),
              itemCount: roles('item'),
              audit: roles('audit'),
              notes: roles('notes'),
              attachments: roles('attachments'),
              drawer: roles('drawer-toggle'),
              errorCode: err ? err.textContent.trim() : null
            };
        }"""
    )


def x1(h, o):
    """默认端（无 query）：三栏布局、列数、页长等于该端上限。"""
    default = o.default_platform()
    want = o.layout_of(default)
    exp_items = min(PAGE_SIZE_PREF, o.page_size_max(default), len(o.rows))
    b = _browser(h)
    if b is None:
        probe = h.layout_probe()
        lay = probe["layouts"].get(default) or {}
        ok = bool(probe["available"]) and lay.get("layout") == want["layout"] and lay.get("columns") == want["columns"] \
            and probe["picks"].get("__empty__") == default
        return ok, "node-fallback layout=%s pick=%s" % (lay.get("layout"), probe["picks"].get("__empty__"))
    page = h.open_page("")
    page.wait_for_selector("[data-role=root][data-state=ready]", timeout=9000)
    d = _dom(page)
    ok = (d["layout"] == want["layout"] and d["colCount"] == want["columns"] and d["itemCount"] == exp_items)
    h.close_pages()
    return ok, "layout=%s cols=%s items=%s/%s" % (d["layout"], d["colCount"], d["itemCount"], exp_items)


def x2(h, o):
    """中间端：两栏布局、页长等于该端上限、被裁剪字段不出现。"""
    p = _mid_platform(o)
    want = o.layout_of(p)
    exp_items = min(PAGE_SIZE_PREF, o.page_size_max(p), len(o.rows))
    omit = o.omit_fields(p)
    b = _browser(h)
    if b is None:
        probe = h.layout_probe()
        lay = probe["layouts"].get(p) or {}
        ok = lay.get("layout") == want["layout"] and lay.get("columns") == want["columns"] \
            and probe["picks"].get(p) == p
        return ok, "node-fallback layout=%s pick=%s" % (lay.get("layout"), probe["picks"].get(p))
    page = h.open_page("?platform=%s" % p)
    page.wait_for_selector("[data-role=root][data-state=ready]", timeout=9000)
    d = _dom(page)
    ok = d["layout"] == want["layout"] and d["colCount"] == want["columns"] and d["itemCount"] == exp_items
    if "audit" in omit:
        ok = ok and d["audit"] == 0
    h.close_pages()
    return ok, "layout=%s cols=%s items=%s/%s audit_badge=%s omit_audit=%s" % (
        d["layout"], d["colCount"], d["itemCount"], exp_items, d["audit"], "audit" in omit)


def x3(h, o):
    """最轻端：单栏 + 抽屉入口 + 页长等于该端上限 + 备注/附件角标不出现。"""
    p = _slim_platform(o)
    want = o.layout_of(p)
    exp_items = min(PAGE_SIZE_PREF, o.page_size_max(p), len(o.rows))
    omit = o.omit_fields(p)
    b = _browser(h)
    if b is None:
        probe = h.layout_probe()
        lay = probe["layouts"].get(p) or {}
        ok = lay.get("layout") == want["layout"] and lay.get("drawer") == want["drawer"] \
            and probe["picks"].get(p) == p
        return ok, "node-fallback layout=%s drawer=%s" % (lay.get("layout"), lay.get("drawer"))
    page = h.open_page("?platform=%s" % p)
    page.wait_for_selector("[data-role=root][data-state=ready]", timeout=9000)
    d = _dom(page)
    ok = (
        d["layout"] == want["layout"]
        and d["colCount"] == want["columns"]
        and d["itemCount"] == exp_items
        and (d["drawer"] > 0) == want["drawer"]
        and (d["notes"] == 0 if "notes" in omit else True)
        and (d["attachments"] == 0 if "attachments" in omit else True)
    )
    h.close_pages()
    return ok, "layout=%s cols=%s items=%s/%s drawer=%s notes=%s att=%s" % (
        d["layout"], d["colCount"], d["itemCount"], exp_items, d["drawer"], d["notes"], d["attachments"])


def x4(h, o):
    """未知端：页面必须显式报错（可见的 E_UNKNOWN_PLATFORM），不得渲染成默认端。"""
    b = _browser(h)
    if b is None:
        return False, "ui-unavailable: %s" % (h.ui_note or "no browser")
    page = h.open_page("?platform=watch-9")
    page.wait_for_selector("[data-role=root][data-state=error]", timeout=9000)
    d = _dom(page)
    ok = d["errorCode"] == "E_UNKNOWN_PLATFORM" and d["colCount"] == 0
    h.close_pages()
    return ok, "error_code=%s cols=%s" % (d["errorCode"], d["colCount"])


def x5(h, o):
    """交互：状态筛选与关键词搜索后列表条数与 oracle 一致。"""
    b = _browser(h)
    if b is None:
        return False, "ui-unavailable: %s" % (h.ui_note or "no browser")
    default = o.default_platform()
    kw = o.keyword()
    size = o.page_size_max(default)
    exp_open = min(size, len(o.query(status="open")))
    exp_q = min(size, len(o.query(status="open", q=kw)))
    page = h.open_page("")
    page.wait_for_selector("[data-role=root][data-state=ready]", timeout=9000)
    page.select_option("[data-role=status-filter]", "open")
    page.wait_for_function(
        "n => document.querySelectorAll('[data-role=item]').length === n", arg=exp_open, timeout=9000)
    mid = _dom(page)["itemCount"]
    page.fill("[data-role=search]", kw)
    page.wait_for_function(
        "n => document.querySelectorAll('[data-role=item]').length === n", arg=exp_q, timeout=9000)
    end = _dom(page)["itemCount"]
    h.close_pages()
    ok = mid == exp_open and end == exp_q
    return ok, "status_open=%s/%s with_q=%s/%s" % (mid, exp_open, end, exp_q)


CASES = [
    ("X1", "默认端页面：布局名/列数/每页条数与 spec 一致", x1),
    ("X2", "中间端页面：两栏 + 页长夹取 + 裁剪字段角标不出现", x2),
    ("X3", "最轻端页面：单栏 + 抽屉入口 + 备注/附件角标不出现", x3),
    ("X4", "未知端页面：显示 E_UNKNOWN_PLATFORM 错误且不渲染列", x4),
    ("X5", "交互：状态筛选 + 关键词搜索后条数与 oracle 一致", x5),
]
