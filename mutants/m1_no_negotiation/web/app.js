/* 跨端工单台：按 spec 做端适配（布局/列数/抽屉/字段裁剪可见性/错误可见）。 */
(function () {
  var e = React.createElement;
  var useState = React.useState;
  var useEffect = React.useEffect;
  var PAGE_SIZE_PREFERENCE = 50;

  var params = new URLSearchParams(window.location.search);
  var requestedPlatform = params.get("platform") || "";
  var requestedStatus = params.get("status") || "";
  var requestedQuery = params.get("q") || "";

  function Badge(props) {
    return e("span", { "data-role": props.role, className: "badge" }, props.text);
  }

  function App() {
    var specState = useState(null);
    var spec = specState[0], setSpec = specState[1];
    var platState = useState(null);
    var platform = platState[0], setPlatform = platState[1];
    var dataState = useState(null);
    var data = dataState[0], setData = dataState[1];
    var errState = useState(null);
    var error = errState[0], setError = errState[1];
    var selState = useState(null);
    var selectedId = selState[0], setSelectedId = selState[1];
    var statusState = useState(requestedStatus);
    var status = statusState[0], setStatus = statusState[1];
    var queryState = useState(requestedQuery);
    var query = queryState[0], setQuery = queryState[1];

    useEffect(function () {
      window.DeskApi.requestJson("/api/v1/platforms", "").then(function (res) {
        if (!res.ok || !res.body) {
          setError((res.body && res.body.error) || { code: "E_SPEC", message: "spec unavailable" });
          return;
        }
        setSpec(res.body);
        var picked = window.DeskLayout.pickPlatform(res.body, requestedPlatform);
        setPlatform(picked || requestedPlatform);
      });
    }, []);

    useEffect(function () {
      if (platform === null || spec === null) {
        return;
      }
      var parts = ["page=1", "page_size=" + PAGE_SIZE_PREFERENCE];
      if (status) {
        parts.push("status=" + encodeURIComponent(status));
      }
      if (query) {
        parts.push("q=" + encodeURIComponent(query));
      }
      window.DeskApi.requestJson("/api/v1/tickets?" + parts.join("&"), platform).then(function (res) {
        if (!res.ok) {
          setData(null);
          setError((res.body && res.body.error) || { code: "E_HTTP_" + res.status, message: "request failed" });
          return;
        }
        setError(null);
        setData(res.body);
      });
    }, [platform, status, query]);

    var layout = spec && platform ? window.DeskLayout.layoutFor(spec, platform) : null;

    var items = (data && data.items) || [];
    var selected = null;
    for (var i = 0; i < items.length; i += 1) {
      if (items[i].id === selectedId) {
        selected = items[i];
      }
    }
    if (!selected && items.length) {
      selected = items[0];
    }

    var children = [
      e("header", { key: "hd", "data-role": "header" },
        e("h1", null, "跨端工单台"),
        e("span", { "data-role": "platform-label" }, spec && platform && spec.platforms[platform] ? spec.platforms[platform].label : "-")
      ),
      e("div", { key: "bar", "data-role": "toolbar" },
        e("select", {
          "data-role": "status-filter",
          value: status,
          onChange: function (ev) { setStatus(ev.target.value); }
        }, ["", "open", "in_progress", "resolved", "closed"].map(function (s) {
          return e("option", { key: s || "all", value: s }, s || "全部状态");
        })),
        e("input", {
          "data-role": "search",
          value: query,
          placeholder: "搜索标题/标签",
          onChange: function (ev) { setQuery(ev.target.value); }
        }),
        layout && layout.drawer
          ? e("button", { "data-role": "drawer-toggle", onClick: function () { setSelectedId(selected ? selected.id : null); } }, "详情")
          : null
      )
    ];

    if (error) {
      children.push(e("div", { key: "err", "data-role": "error" },
        e("strong", null, "请求被拒绝"),
        e("code", { "data-role": "error-code" }, error.code || "E_UNKNOWN"),
        e("span", null, error.message || "")
      ));
    }

    if (layout) {
      var cols = layout.roles.map(function (role) {
        if (role === "list") {
          return e("section", { key: role, "data-role": "col", "data-column": role },
            e("h2", null, "工单列表（" + items.length + "）"),
            e("ul", { "data-role": "list" }, items.map(function (row) {
              return e("li", {
                key: row.id,
                "data-role": "item",
                "data-id": row.id,
                onClick: function () { setSelectedId(row.id); }
              },
                e("span", { "data-role": "title" }, row.title),
                row.audit ? e(Badge, { role: "audit", text: "审计来源 " + row.audit.source }) : null,
                row.notes ? e(Badge, { role: "notes", text: "备注 " + row.notes.length }) : null,
                row.attachments ? e(Badge, { role: "attachments", text: "附件 " + row.attachments.length }) : null
              );
            }))
          );
        }
        if (role === "detail") {
          return e("section", { key: role, "data-role": "col", "data-column": role },
            e("h2", null, "工单详情"),
            selected
              ? e("div", { "data-role": "detail-body" },
                  e("h3", null, selected.id + " " + selected.title),
                  e("p", { "data-role": "detail-status" }, "状态：" + selected.status),
                  e("p", null, selected.summary))
              : e("p", null, "未选中")
          );
        }
        return e("section", { key: role, "data-role": "col", "data-column": role },
          e("h2", null, "处理记录"),
          e("p", { "data-role": "total" }, "命中 " + ((data && data.total) || 0) + " 条，本页 " + items.length + " 条")
        );
      });
      children.push(e("main", { key: "main", "data-role": "columns", "data-columns": layout.columns }, cols));
    }

    return e("div", {
      "data-role": "root",
      "data-platform": platform || "",
      "data-layout": layout ? layout.layout : "",
      "data-columns": layout ? String(layout.columns) : "",
      "data-drawer": layout && layout.drawer ? "on" : "off",
      "data-state": error ? "error" : (data ? "ready" : "loading")
    }, children);
  }

  ReactDOM.createRoot(document.getElementById("root")).render(e(App, null));
})();
