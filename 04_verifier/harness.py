"""候选装载与 UI 探测（Python 端 TestClient / Node 端布局探针 / Playwright）。"""
import json
import os
import pathlib
import socket
import subprocess
import sys
import time
import urllib.error
import urllib.request


def find_chromium():
    cands = []
    for base in [
        os.environ.get("PLAYWRIGHT_BROWSERS_PATH"),
        str(pathlib.Path.home() / ".cache" / "ms-playwright"),
    ]:
        if not base:
            continue
        root = pathlib.Path(base)
        if not root.is_dir():
            continue
        for pat in ("chromium-*/chrome-linux/chrome", "chromium_headless_shell-*/chrome-linux/headless_shell"):
            for exe in sorted(root.glob(pat), reverse=True):
                if os.access(str(exe), os.X_OK):
                    cands.append(str(exe))
    return cands[0] if cands else None


class Harness:
    def __init__(self, pack_root, app_dir, skip_ui=False, timeout=25):
        self.root = pathlib.Path(pack_root)
        self.app_dir = pathlib.Path(app_dir).resolve()
        self.skip_ui = skip_ui
        self.timeout = timeout
        self._proc = None
        self._port = None
        self._logfile = None
        self._pw = None
        self._browser = None
        self._pages = []
        self.ui_note = ""

    # ---------------- 环境变量 ----------------
    def spec_default(self):
        return self.root / "02_input" / "adapt_spec.json"

    def data_default(self):
        return self.app_dir / "data" / "tickets.json"

    def _apply_env(self, spec_path=None, data_path=None):
        os.environ["DESK_SPEC"] = str(spec_path or self.spec_default())
        os.environ["DESK_DATA"] = str(data_path or self.data_default())
        os.environ["DESK_VENDOR"] = str(self.root / "02_input" / "vendor")
        os.environ["PYTHONDONTWRITEBYTECODE"] = "1"

    def _purge(self):
        for name in [m for m in list(sys.modules) if m == "app" or m.startswith("app.")]:
            sys.modules.pop(name, None)
        while str(self.app_dir) in sys.path:
            sys.path.remove(str(self.app_dir))

    # ---------------- Python 候选 ----------------
    def client(self, spec_path=None, data_path=None):
        self._apply_env(spec_path, data_path)
        self._purge()
        sys.path.insert(0, str(self.app_dir))
        from fastapi.testclient import TestClient
        import app.api as api
        application = api.create_app(app_dir=str(self.app_dir))
        return TestClient(application)

    def client_expect_error(self, spec_path):
        """spec 缺失/结构不合法时，装载必须显式失败（不得静默兜底）。"""
        self._apply_env(spec_path, None)
        self._purge()
        sys.path.insert(0, str(self.app_dir))
        try:
            import app.api as api
            api.create_app(app_dir=str(self.app_dir))
        except Exception as exc:  # noqa: BLE001
            return True, "%s: %s" % (type(exc).__name__, exc)
        return False, "create_app returned without error"

    # ---------------- UI 服务 ----------------
    def _free_port(self):
        sock = socket.socket()
        sock.bind(("127.0.0.1", 0))
        port = sock.getsockname()[1]
        sock.close()
        return port

    def ui_url(self):
        if self._proc is None:
            self._start_server()
        return "http://127.0.0.1:%d/" % self._port

    def _start_server(self):
        self._apply_env(None, None)
        self._port = self._free_port()
        env = dict(os.environ)
        env["PYTHONPATH"] = str(self.app_dir)
        self._logfile = self.root / "04_verifier" / "_ui_server.log"
        fh = open(str(self._logfile), "w", encoding="utf-8")
        self._proc = subprocess.Popen(
            [sys.executable, "-m", "uvicorn", "app.api:create_app", "--factory",
             "--host", "127.0.0.1", "--port", str(self._port), "--log-level", "warning"],
            cwd=str(self.app_dir), env=env, stdout=fh, stderr=fh,
        )
        deadline = time.time() + self.timeout
        last = ""
        while time.time() < deadline:
            if self._proc.poll() is not None:
                break
            try:
                with urllib.request.urlopen("http://127.0.0.1:%d/health" % self._port, timeout=2) as resp:
                    if resp.status == 200:
                        return
            except Exception as exc:  # noqa: BLE001
                last = str(exc)
            time.sleep(0.25)
        tail = ""
        try:
            tail = self._logfile.read_text(encoding="utf-8")[-600:]
        except Exception:  # noqa: BLE001
            pass
        raise RuntimeError("ui server not ready (%s) %s" % (last, tail))

    # ---------------- 浏览器 ----------------
    def browser(self):
        if self._browser is not None:
            return self._browser
        from playwright.sync_api import sync_playwright
        self._pw = sync_playwright().start()
        exe = find_chromium()
        args = ["--no-sandbox", "--disable-dev-shm-usage"]
        if exe:
            self._browser = self._pw.chromium.launch(executable_path=exe, args=args)
        else:
            try:
                self._browser = self._pw.chromium.launch(args=args)
            except Exception as exc:  # noqa: BLE001
                raise RuntimeError("no chromium available: %s" % exc)
        return self._browser

    def open_page(self, query=""):
        ctx = self.browser().new_context()
        page = ctx.new_page()
        page.set_default_timeout(9000)
        page.goto(self.ui_url() + query)
        self._pages.append((ctx, page))
        return page

    def close_pages(self):
        for ctx, _page in self._pages:
            try:
                ctx.close()
            except Exception:  # noqa: BLE001
                pass
        self._pages = []

    # ---------------- Node 布局探针（无浏览器降级） ----------------
    def layout_probe(self, spec_path=None):
        probe = self.root / "04_verifier" / "tools" / "layout_probe.js"
        web = self.app_dir / "web"
        out = subprocess.run(
            ["node", str(probe), str(web), str(spec_path or self.spec_default())],
            capture_output=True, text=True, timeout=60,
        )
        if out.returncode != 0:
            raise RuntimeError("layout probe failed: %s %s" % (out.stdout[-300:], out.stderr[-300:]))
        return json.loads(out.stdout.strip().splitlines()[-1])

    def close(self):
        self.close_pages()
        try:
            if self._browser is not None:
                self._browser.close()
            if self._pw is not None:
                self._pw.stop()
        except Exception:  # noqa: BLE001
            pass
        self._browser = None
        self._pw = None
        if self._proc is not None:
            try:
                self._proc.terminate()
                self._proc.wait(timeout=10)
            except Exception:  # noqa: BLE001
                try:
                    self._proc.kill()
                except Exception:  # noqa: BLE001
                    pass
            self._proc = None
