/* 布局决策（初始实现，待补：目前固定按桌面三栏渲染，未读 spec）。 */
(function (root) {
  var COLUMN_ROLES = ["list", "detail", "activity"];

  function pickPlatform(spec, requested) {
    return spec.default;
  }

  function layoutFor(spec, platform) {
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
