/* 布局决策：只读 /api/v1/platforms 返回的 spec，不写死任何端名。 */
(function (root) {
  var COLUMN_ROLES = ["list", "detail", "activity"];

  function pickPlatform(spec, requested) {
    var names = Object.keys(spec.platforms || {});
    var key = String(requested || "").trim().toLowerCase();
    if (!key) {
      key = spec.default;
    }
    if (names.indexOf(key) === -1) {
      return null;
    }
    return key;
  }

  function layoutFor(spec, platform) {
    var cfg = (spec.platforms || {})[platform];
    if (!cfg) {
      return null;
    }
    return {
      layout: "desktop-3col",
      columns: 3,
      drawer: false,
      roles: COLUMN_ROLES,
      omit_fields: []
    };
  }

  root.DeskLayout = { pickPlatform: pickPlatform, layoutFor: layoutFor };
})(window);
