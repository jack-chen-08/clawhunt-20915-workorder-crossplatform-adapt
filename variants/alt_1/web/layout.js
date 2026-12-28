/* 布局决策（变体 alt_1）：forEach 查表 + parseInt，语义等价写法不同。 */
(function (root) {
  function pickPlatform(spec, requested) {
    var map = spec.platforms || {};
    var key = String(requested || "").trim().toLowerCase();
    if (key === "") {
      return spec.default;
    }
    var hit = null;
    Object.keys(map).forEach(function (name) {
      if (name.toLowerCase() === key) {
        hit = name;
      }
    });
    return hit;
  }

  function layoutFor(spec, platform) {
    var map = spec.platforms || {};
    var cfg = map[platform];
    if (!cfg) {
      return null;
    }
    var count = parseInt(cfg.columns, 10) || 1;
    return {
      layout: cfg.layout,
      columns: count,
      drawer: cfg.drawer === true,
      roles: ["list", "detail", "activity"].slice(0, count),
      omit_fields: cfg.omit_fields || []
    };
  }

  root.DeskLayout = { pickPlatform: pickPlatform, layoutFor: layoutFor };
})(window);
