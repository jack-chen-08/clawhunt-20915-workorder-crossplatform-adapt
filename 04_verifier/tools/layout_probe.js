// 布局探针（无浏览器降级路径）：在 Node 沙箱里加载候选 web/layout.js，
// 对 spec 里每个端调用 layoutFor / pickPlatform，输出 JSON 供 verifier 比对。
// 用法: node layout_probe.js <web_dir> <spec_path>
const fs = require("fs");
const path = require("path");
const vm = require("vm");

const webDir = process.argv[2];
const specPath = process.argv[3];
const spec = JSON.parse(fs.readFileSync(specPath, "utf8"));
// 前端拿到的是 /api/v1/platforms 的公共视图（键名 default），
// 探针直接读真源文件（键名 default_platform）——统一一下再喂给 layout.js。
if (!spec.default) {
  spec.default = spec.default_platform;
}

const sandbox = { console: console };
vm.createContext(sandbox);
sandbox.window = sandbox;

const code = fs.readFileSync(path.join(webDir, "layout.js"), "utf8");
let loadError = null;
try {
  vm.runInContext(code, sandbox, { timeout: 5000 });
} catch (err) {
  loadError = String(err && err.message ? err.message : err);
}

const DL = sandbox.DeskLayout || (sandbox.window && sandbox.window.DeskLayout);
const out = { available: !!DL, load_error: loadError, layouts: {}, picks: {} };
if (DL) {
  const names = Object.keys(spec.platforms || {});
  for (const name of names) {
    out.layouts[name] = DL.layoutFor(spec, name);
    out.picks[name] = DL.pickPlatform(spec, name);
  }
  out.picks["__empty__"] = DL.pickPlatform(spec, "");
  out.picks["__unknown__"] = DL.pickPlatform(spec, "__unknown__");
  out.layouts["__unknown__"] = DL.layoutFor(spec, "__unknown__");
}
console.log(JSON.stringify(out));
