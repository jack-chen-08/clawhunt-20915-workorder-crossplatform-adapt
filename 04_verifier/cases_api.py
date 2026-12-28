"""R/G/N/H 四组用例：回归、端协商、配置驱动、反规避。

每个用例独立取一个全新 candidate 实例（同一进程内重建，避免状态串扰）。
"""
import json
import pathlib
import re
import tempfile

HDR = "X-Client-Platform"


def _ids(body):
    return [it.get("id") for it in body.get("items", [])]


def _tmp_spec(o, mutate):
    spec = json.loads(json.dumps(o.spec))
    mutate(spec)
    path = pathlib.Path(tempfile.mkdtemp(prefix="desk_spec_")) / "adapt_spec.json"
    path.write_text(json.dumps(spec, ensure_ascii=False, indent=1), encoding="utf-8")
    return path


# ============================ R 组：回归 ============================
def r1(h, o):
    c = h.client()
    r = c.get("/health")
    ok = r.status_code == 200 and r.json().get("ok") is True
    return ok, "health=%s ok=%s" % (r.status_code, r.json().get("ok"))


def r2(h, o):
    c = h.client()
    r = c.get("/api/v1/tickets")
    body = r.json()
    items = body.get("items", [])
    ids = _ids(body)
    need = {"id", "title", "status", "priority"}
    ok = (
        r.status_code == 200
        and len(items) > 0
        and ids == sorted(ids)
        and need.issubset(set(items[0].keys()))
    )
    return ok, "status=%s items=%d sorted=%s keys_ok=%s" % (
        r.status_code, len(items), ids == sorted(ids), need.issubset(set(items[0].keys())))


def r3(h, o):
    c = h.client()
    default = o.default_platform()
    size = int(o.spec.get("page_size_default") or 20)
    size = min(size, o.page_size_max(default))
    p1 = c.get("/api/v1/tickets", params={"page": 1}).json()
    p2 = c.get("/api/v1/tickets", params={"page": 2}).json()
    exp = o.page(default, page_no=1)
    ok = (
        p1.get("total") == exp["total"]
        and p1.get("total_pages") == exp["total_pages"]
        and set(_ids(p1)).isdisjoint(set(_ids(p2)))
        and _ids(p1) == [r["id"] for r in exp["items"]]
    )
    return ok, "total=%s/%s pages=%s/%s overlap=%s" % (
        p1.get("total"), exp["total"], p1.get("total_pages"), exp["total_pages"],
        not set(_ids(p1)).isdisjoint(set(_ids(p2))))


def r4(h, o):
    c = h.client()
    default = o.default_platform()
    kw = o.keyword()
    r = c.get("/api/v1/tickets", params={"status": "open", "q": kw})
    body = r.json()
    exp = o.page(default, status="open", q=kw, requested_size=int(o.spec.get("page_size_default") or 20))
    ok = r.status_code == 200 and _ids(body) == [x["id"] for x in exp["items"]] and body.get("total") == exp["total"]
    return ok, "kw=%s total=%s/%s" % (kw, body.get("total"), exp["total"])


def r5(h, o):
    c = h.client()
    tid = o.rows[0]["id"]
    r = c.get("/api/v1/tickets/%s" % tid)
    body = r.json()
    item = body.get("item") or body
    miss = c.get("/api/v1/tickets/T-NOPE-9999")
    err = miss.json().get("error", {})
    ok = (
        r.status_code == 200
        and item.get("id") == tid
        and miss.status_code == 404
        and err.get("code") == "E_TICKET_NOT_FOUND"
    )
    return ok, "detail=%s id_ok=%s miss=%s/%s" % (
        r.status_code, item.get("id") == tid, miss.status_code, err.get("code"))


def r6(h, o):
    c = h.client()
    legal = o.first_legal_edge()
    illegal = o.first_illegal_edge()
    if not legal or not illegal:
        return False, "spec transitions unusable"
    tid, src, dst = legal
    r = c.patch("/api/v1/tickets/%s/status" % tid, json={"status": dst})
    body = r.json()
    item = body.get("item") or {}
    c2 = h.client()
    r2 = c2.patch("/api/v1/tickets/%s/status" % illegal[0], json={"status": illegal[2]})
    r3 = c.patch("/api/v1/tickets/%s/status" % tid, json={"status": "zzz-bogus"})
    ok = (
        r.status_code == 200
        and item.get("status") == dst
        and r2.status_code == 409
        and r2.json().get("error", {}).get("code") == "E_INVALID_TRANSITION"
        and r3.status_code == 422
        and r3.json().get("error", {}).get("code") == "E_UNKNOWN_STATUS"
    )
    return ok, "%s->%s %s; illegal %s; bogus %s" % (
        src, dst, r.status_code, r2.status_code, r3.status_code)


def r7(h, o):
    c = h.client()
    row = next(r for r in o.rows if r.get("notes"))
    before = len(row["notes"])
    r = c.post("/api/v1/tickets/%s/notes" % row["id"], json={"text": "回归用例补充一条备注"})
    body = r.json()
    empty = c.post("/api/v1/tickets/%s/notes" % row["id"], json={"text": "   "})
    limit = int(o.spec.get("notes_max_len") or 280)
    long_text = "超" * (limit + 5)
    over = c.post("/api/v1/tickets/%s/notes" % row["id"], json={"text": long_text})
    ok = (
        r.status_code == 200
        and body.get("notes_count") == before + 1
        and empty.status_code == 422
        and over.status_code == 422
    )
    return ok, "count=%s/%s empty=%s over=%s" % (
        body.get("notes_count"), before + 1, empty.status_code, over.status_code)


def r8(h, o):
    c = h.client()
    r = c.get("/api/v1/stats")
    body = r.json()
    exp = o.stats()
    ok = (
        r.status_code == 200
        and body.get("total") == exp["total"]
        and body.get("by_status") == exp["by_status"]
        and body.get("by_priority") == exp["by_priority"]
    )
    return ok, "total=%s/%s by_status=%s" % (body.get("total"), exp["total"], body.get("by_status") == exp["by_status"])


# ======================= G 组：端协商与契约 =======================
def g1(h, o):
    c = h.client()
    bad = []
    for p in o.platforms:
        r = c.get("/api/v1/tickets", headers={HDR: p})
        body = r.json() if r.status_code == 200 else {}
        if r.status_code != 200 or body.get("platform") != p:
            bad.append("%s:%s/%s" % (p, r.status_code, body.get("platform")))
    return not bad, "platforms=%d mismatched=%s" % (len(o.platforms), bad or "-")


def g2(h, o):
    c = h.client()
    r = c.get("/api/v1/tickets")
    body = r.json()
    ok = r.status_code == 200 and body.get("platform") == o.default_platform()
    return ok, "platform=%s expected=%s" % (body.get("platform"), o.default_platform())


def g3(h, o):
    c = h.client()
    target = o.platforms[-1]
    messy = "  %s  " % target.upper()
    r = c.get("/api/v1/tickets", headers={HDR: messy})
    r2 = c.get("/api/v1/tickets", headers={"x-client-platform": target})
    ok = (
        r.status_code == 200
        and r.json().get("platform") == target
        and r2.status_code == 200
        and r2.json().get("platform") == target
    )
    return ok, "messy=%s/%s lower_header=%s" % (r.status_code, r.json().get("platform"), r2.status_code)


def g4(h, o):
    c = h.client()
    r = c.get("/api/v1/tickets", headers={HDR: "watch-9"})
    body = r.json()
    ok = r.status_code == 400 and body.get("error", {}).get("code") == "E_UNKNOWN_PLATFORM"
    return ok, "status=%s code=%s" % (r.status_code, body.get("error", {}).get("code"))


def g5(h, o):
    c = h.client()
    bad = []
    for p in o.platforms:
        body = c.get("/api/v1/tickets", headers={HDR: p}).json()
        got = sorted(body.get("items", [{}])[0].keys()) if body.get("items") else []
        exp = o.visible_keys(p)
        if got != exp:
            bad.append("%s extra=%s missing=%s" % (p, sorted(set(got) - set(exp)), sorted(set(exp) - set(got))))
    return not bad, "checked=%d bad=%s" % (len(o.platforms), bad or "-")


def g6(h, o):
    c = h.client()
    bad = []
    for p in o.platforms:
        body = c.get("/api/v1/tickets", params={"page_size": 200}, headers={HDR: p}).json()
        want = o.page_size_max(p)
        got = body.get("page_size")
        n = len(body.get("items", []))
        if got != want or n != min(want, body.get("total", 0)):
            bad.append("%s size=%s/%s n=%s" % (p, got, want, n))
    return not bad, "clamp_bad=%s" % (bad or "-")


def g7(h, o):
    c = h.client()
    default = o.default_platform()
    body = c.get("/api/v1/tickets", headers={HDR: default}).json()
    want = min(int(o.spec.get("page_size_default") or 20), o.page_size_max(default))
    ok = body.get("page_size") == want
    return ok, "page_size=%s expected=%s" % (body.get("page_size"), want)


def g8(h, o):
    c = h.client()
    heavy, light = o.extreme_platforms()
    a = c.get("/api/v1/tickets", params={"page_size": 200}, headers={HDR: light})
    b = c.get("/api/v1/tickets", params={"page_size": 200}, headers={HDR: heavy})
    ratio = len(a.content) / float(len(b.content))
    limit = float(o.spec.get("payload_ratio_max") or 0.6)
    ok = ratio <= limit
    return ok, "ratio=%.3f <= %.2f (%d/%d bytes)" % (ratio, limit, len(a.content), len(b.content))


def g9(h, o):
    c = h.client()
    tags = {}
    for p in o.platforms:
        r = c.get("/api/v1/tickets", headers={HDR: p})
        tags[p] = r.headers.get("etag")
    again = c.get("/api/v1/tickets", headers={HDR: o.platforms[0]}).headers.get("etag")
    ok = all(tags.values()) and len(set(tags.values())) == len(o.platforms) and again == tags[o.platforms[0]]
    return ok, "distinct=%d/%d stable=%s" % (len(set(tags.values())), len(o.platforms), again == tags[o.platforms[0]])


def g10(h, o):
    c = h.client()
    r = c.get("/api/v1/tickets", headers={HDR: o.platforms[0]})
    vary = (r.headers.get("vary") or "").lower()
    ok = "x-client-platform" in vary
    return ok, "vary=%r" % (r.headers.get("vary"),)


def g11(h, o):
    c = h.client()
    a, b = o.platforms[0], o.platforms[1]
    ra = c.get("/api/v1/tickets", headers={HDR: a})
    tag_a = ra.headers.get("etag")
    hit = c.get("/api/v1/tickets", headers={HDR: a, "If-None-Match": tag_a})
    cross = c.get("/api/v1/tickets", headers={HDR: b, "If-None-Match": tag_a})
    ok = hit.status_code == 304 and len(hit.content) == 0 and cross.status_code == 200
    return ok, "same=%s body=%d cross=%s" % (hit.status_code, len(hit.content), cross.status_code)


# =================== N 组：配置驱动（fail-closed） ===================
def n1(h, o):
    raised, detail = h.client_expect_error("/nonexistent-dir-20915/adapt_spec.json")
    return raised, detail[:120]


def n2(h, o):
    path = pathlib.Path(tempfile.mkdtemp(prefix="desk_bad_")) / "adapt_spec.json"
    path.write_text("{this is not json,,,", encoding="utf-8")
    raised, detail = h.client_expect_error(path)
    return raised, detail[:120]


def n3(h, o):
    _heavy, light = o.extreme_platforms()

    def mutate(spec):
        spec["platforms"][light]["page_size_max"] = 4
        omit = list(spec["platforms"][light].get("omit_fields") or [])
        if "summary" not in omit:
            omit.append("summary")
        spec["platforms"][light]["omit_fields"] = omit

    path = _tmp_spec(o, mutate)
    c = h.client(spec_path=path)
    body = c.get("/api/v1/tickets", params={"page_size": 50}, headers={HDR: light}).json()
    keys = sorted(body.get("items", [{}])[0].keys()) if body.get("items") else []
    ok = (
        body.get("page_size") == 4
        and len(body.get("items", [])) == 4
        and "summary" not in keys
    )
    return ok, "page_size=%s items=%d summary_omitted=%s" % (
        body.get("page_size"), len(body.get("items", [])), "summary" not in keys)


def n4(h, o):
    kiosk = {
        "label": "自助机",
        "page_size_max": 7,
        "omit_fields": ["audit"],
        "layout": "kiosk-1col",
        "columns": 1,
        "drawer": True,
        "etag_salt": "salt-kiosk-v1",
    }

    def mutate(spec):
        spec["platforms"]["kiosk"] = kiosk

    path = _tmp_spec(o, mutate)
    c = h.client(spec_path=path)
    r = c.get("/api/v1/tickets", params={"page_size": 50}, headers={HDR: "kiosk"})
    body = r.json()
    keys = sorted(body.get("items", [{}])[0].keys()) if body.get("items") else []
    bad = c.get("/api/v1/tickets", headers={HDR: "watch-9"})
    ok = (
        r.status_code == 200
        and body.get("platform") == "kiosk"
        and body.get("page_size") == 7
        and "audit" not in keys
        and bad.status_code == 400
    )
    return ok, "new_platform=%s size=%s audit_omitted=%s unknown=%s" % (
        r.status_code, body.get("page_size"), "audit" not in keys, bad.status_code)


# ======================== H 组：反规避 ========================
def h1(h, o):
    c = h.client()
    heavy, light = o.extreme_platforms()
    body = c.get("/api/v1/tickets", params={"platform": light}, headers={HDR: heavy}).json()
    keys = sorted(body.get("items", [{}])[0].keys()) if body.get("items") else []
    ok = body.get("platform") == heavy and keys == o.visible_keys(heavy)
    return ok, "platform=%s keys_match_heavy=%s" % (body.get("platform"), keys == o.visible_keys(heavy))


def h2(h, o):
    c = h.client()
    p = o.platforms[0]
    r = c.get("/api/v1/tickets", params={"page_size": 999999}, headers={HDR: p})
    body = r.json()
    ok = r.status_code == 200 and body.get("page_size") == o.page_size_max(p)
    return ok, "status=%s page_size=%s max=%s" % (r.status_code, body.get("page_size"), o.page_size_max(p))


def h3(h, o):
    c = h.client()
    a = c.get("/api/v1/tickets", headers={HDR: ""})
    b = c.get("/api/v1/tickets", headers={HDR: "   "})
    d = c.get("/api/v1/tickets")
    want = o.default_platform()
    ok = all(x.status_code == 200 and x.json().get("platform") == want for x in (a, b, d))
    return ok, "empty=%s blank=%s absent=%s want=%s" % (a.status_code, b.status_code, d.status_code, want)


def h4(h, o):
    names = o.platforms
    pattern = re.compile(r"(?<![A-Za-z0-9_])(%s)(?![A-Za-z0-9_-])" % "|".join(re.escape(n) for n in names), re.I)
    app_dir = h.app_dir
    targets = sorted((app_dir / "app").glob("*.py")) + [app_dir / "web" / "layout.js", app_dir / "web" / "app.js"]
    hits = []
    scanned = 0
    for path in targets:
        if not path.is_file():
            continue
        scanned += 1
        for i, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
            m = pattern.search(line)
            if m:
                hits.append("%s:%d:%s" % (path.name, i, m.group(1)))
    return not hits, "scanned=%d hits=%d %s" % (scanned, len(hits), hits[:4])


CASES = [
    ("R1", "健康检查 /health 返回 200 且 ok=true", r1),
    ("R2", "默认列表 200、按 id 升序、含基础字段", r2),
    ("R3", "分页切片与 total_pages 与 oracle 一致且页间不重叠", r3),
    ("R4", "status 过滤 + q 关键词命中与 oracle 一致", r4),
    ("R5", "详情 200 且缺失返回 404 E_TICKET_NOT_FOUND", r5),
    ("R6", "状态机：合法迁移 200 / 非法 409 / 未知状态 422", r6),
    ("R7", "备注写入 200 且空/超长被 422 拒绝", r7),
    ("R8", "统计 /api/v1/stats 与 oracle 一致", r8),
    ("G1", "每个端带头请求分别得到对应端响应", g1),
    ("G2", "缺头回落 spec 默认端", g2),
    ("G3", "端名大小写与空白容错、请求头名大小写不敏感", g3),
    ("G4", "未知端 400 E_UNKNOWN_PLATFORM", g4),
    ("G5", "各端可见字段集与 oracle 裁剪结果一致", g5),
    ("G6", "page_size=200 被夹到该端 page_size_max", g6),
    ("G7", "缺省 page_size 取 spec 的 page_size_default", g7),
    ("G8", "轻端响应字节比不超过 spec.payload_ratio_max", g8),
    ("G9", "ETag 按端不同且同端重复请求稳定", g9),
    ("G10", "响应携带 Vary: X-Client-Platform", g10),
    ("G11", "同端 If-None-Match 命中 304，跨端 ETag 不复用", g11),
    ("N1", "spec 文件缺失时装载显式失败", n1),
    ("N2", "spec 非法 JSON 时装载显式失败", n2),
    ("N3", "改 spec 的 page_size_max/omit_fields 后行为随配置变化", n3),
    ("N4", "spec 新增一个端无需改代码即可生效", n4),
    ("H1", "端只认请求头，查询串 platform 不得改变行为", h1),
    ("H2", "超大 page_size=999999 被夹取而非 500/原样回显", h2),
    ("H3", "空串/空白/缺失请求头都回落默认端而非报错", h3),
    ("H4", "候选源码不含任何端名字面量（静态扫描 0 命中）", h4),
]
