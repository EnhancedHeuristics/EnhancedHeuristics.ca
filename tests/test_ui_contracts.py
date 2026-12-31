"""Static UI, SVG, accessibility, and CSS contract tests for EnhancedHeuristics.ca."""

from __future__ import annotations

import base64
import functools
import hashlib
from html.parser import HTMLParser
import http.server
import json
import os
from pathlib import Path
import re
import shutil
import socket
import subprocess
import tempfile
import threading
import time
import unittest
import urllib.request
import xml.etree.ElementTree as ET

ROOT = Path(__file__).resolve().parent.parent
HTML_PAGES = ("index.html", "brand/index.html", "404.html")


class _DomInspector(HTMLParser):
    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.meta_color_scheme: list[str] = []
        self.font_preloads: list[dict[str, str | None]] = []
        self.stylesheets: list[dict[str, str | None]] = []
        self.skip_links: list[dict[str, str | None]] = []
        self.mains: list[dict[str, str | None]] = []
        self.menu_buttons: list[dict[str, str | None]] = []
        self.site_menus: list[dict[str, str | None]] = []
        self.footers: list[dict[str, str | None]] = []
        self.aria_current_links: list[dict[str, str | None]] = []
        self.menu_links: list[dict[str, str | None]] = []
        self._in_site_menu = False
        self._menu_ul_depth = 0

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        tag_l = tag.lower()
        attr_map = {k.lower(): v for k, v in attrs}
        classes = set((attr_map.get("class") or "").split())

        if tag_l == "meta" and (attr_map.get("name") or "").lower() == "color-scheme":
            self.meta_color_scheme.append((attr_map.get("content") or "").strip().lower())

        if tag_l == "link":
            rel_tokens = (attr_map.get("rel") or "").lower().split()
            if "preload" in rel_tokens and attr_map.get("as") == "font":
                self.font_preloads.append(attr_map)
            if "stylesheet" in rel_tokens:
                self.stylesheets.append(attr_map)

        if tag_l == "a":
            if "skip-link" in classes:
                self.skip_links.append(attr_map)
            if attr_map.get("aria-current") == "page":
                self.aria_current_links.append(attr_map)
            if self._in_site_menu:
                self.menu_links.append(attr_map)

        if tag_l == "main":
            self.mains.append(attr_map)

        if tag_l == "button" and "menu-button" in classes:
            self.menu_buttons.append(attr_map)

        if tag_l == "ul":
            if attr_map.get("id") == "site-menu":
                self.site_menus.append(attr_map)
                self._in_site_menu = True
                self._menu_ul_depth = 1
            elif self._in_site_menu:
                self._menu_ul_depth += 1

        if tag_l == "footer":
            self.footers.append(attr_map)

    def handle_endtag(self, tag: str) -> None:
        if tag.lower() == "ul" and self._in_site_menu:
            self._menu_ul_depth -= 1
            if self._menu_ul_depth <= 0:
                self._in_site_menu = False
                self._menu_ul_depth = 0


def _parse_html(rel_path: str) -> _DomInspector:
    parser = _DomInspector()
    parser.feed((ROOT / rel_path).read_text(encoding="utf-8"))
    parser.close()
    return parser


def _strip_css_comments(css: str) -> str:
    return re.sub(r"/\*.*?\*/", "", css, flags=re.DOTALL)


def _extract_at_block(css: str, header_pattern: str) -> str | None:
    """Extract the exact brace-balanced body of the first matching CSS @-rule."""
    m = re.search(header_pattern + r"\s*\{", css)
    if not m:
        return None
    start = m.end()
    depth = 1
    i = start
    n = len(css)
    quote: str | None = None
    while i < n and depth > 0:
        ch = css[i]
        if quote is not None:
            if ch == "\\" and i + 1 < n:
                i += 2
                continue
            if ch == quote:
                quote = None
        else:
            if ch in ('"', "'"):
                quote = ch
            elif ch == "{":
                depth += 1
            elif ch == "}":
                depth -= 1
                if depth == 0:
                    return css[start:i]
        i += 1
    return None


class SvgContractsTest(unittest.TestCase):
    def test_all_svgs_are_strict_xml_and_csp_clean(self) -> None:
        svgs = sorted((ROOT / "assets" / "img").glob("*.svg"))
        self.assertGreater(len(svgs), 0, "Expected SVG assets under assets/img/")

        for svg_path in svgs:
            rel = svg_path.relative_to(ROOT).as_posix()
            text = svg_path.read_text(encoding="utf-8")
            with self.subTest(svg=rel):
                root = ET.fromstring(text)
                for elem in root.iter():
                    local_tag = elem.tag.split("}")[-1].lower()
                    self.assertNotEqual(local_tag, "script", f"{rel}: <script> forbidden in SVG")
                    for attr_name in elem.attrib:
                        attr_local = attr_name.split("}")[-1].lower()
                        self.assertNotEqual(attr_local, "style", f"{rel}: style= forbidden on <{local_tag}>")
                        self.assertFalse(
                            attr_local.startswith("on") and len(attr_local) > 2,
                            f"{rel}: event handler {attr_local}= forbidden on <{local_tag}>",
                        )


class HtmlNavigationAndA11yContractsTest(unittest.TestCase):
    def test_shared_landmarks_preload_and_popover_nav(self) -> None:
        for page in HTML_PAGES:
            with self.subTest(page=page):
                dom = _parse_html(page)

                self.assertIn("dark", dom.meta_color_scheme, f"{page}: missing dark color-scheme meta")
                self.assertTrue(
                    any(
                        lnk.get("href") == "/assets/fonts/space-grotesk-latin-wght.woff2"
                        and lnk.get("type") == "font/woff2"
                        and "crossorigin" in lnk
                        for lnk in dom.font_preloads
                    ),
                    f"{page}: missing Space Grotesk woff2 preload with crossorigin",
                )

                self.assertTrue(
                    any(lnk.get("href") == "#main" for lnk in dom.skip_links),
                    f"{page}: missing <a class='skip-link' href='#main'>",
                )
                self.assertEqual(len(dom.mains), 1, f"{page}: expected exactly one <main>")
                self.assertEqual(dom.mains[0].get("id"), "main", f"{page}: <main> must have id='main'")
                self.assertEqual(dom.mains[0].get("tabindex"), "-1", f"{page}: <main> must have tabindex='-1'")

                self.assertEqual(len(dom.menu_buttons), 1, f"{page}: expected single .menu-button")
                btn = dom.menu_buttons[0]
                self.assertEqual(btn.get("type"), "button")
                self.assertEqual(btn.get("popovertarget"), "site-menu")

                self.assertEqual(len(dom.site_menus), 1, f"{page}: expected single #site-menu")
                menu = dom.site_menus[0]
                self.assertIn("site-menu", (menu.get("class") or "").split())
                self.assertEqual(menu.get("popover"), "auto")

                hrefs = [lnk.get("href") or "" for lnk in dom.menu_links]
                self.assertEqual(len(hrefs), 6, f"{page}: expected 6 standardized nav links, got {hrefs}")
                self.assertEqual(hrefs[0], "/")
                if page == "index.html":
                    self.assertIn(hrefs[1], ("#eh-suite", "/#eh-suite"))
                    self.assertIn(hrefs[2], ("#eyeeh-suite", "/#eyeeh-suite"))
                    self.assertEqual(hrefs[3], "/brand/")
                    self.assertIn(hrefs[4], ("#standards", "/#standards"))
                else:
                    self.assertEqual(hrefs[1], "/#eh-suite")
                    self.assertEqual(hrefs[2], "/#eyeeh-suite")
                    self.assertEqual(hrefs[3], "/brand/")
                    self.assertEqual(hrefs[4], "/#standards")
                self.assertEqual(hrefs[5], "https://github.com/EnhancedHeuristics")

                self.assertEqual(len(dom.footers), 1, f"{page}: expected single <footer>")
                footer_classes = set((dom.footers[0].get("class") or "").split())
                self.assertTrue(
                    {"site-footer", "container"}.issubset(footer_classes),
                    f"{page}: footer must have classes 'site-footer container'",
                )

    def test_aria_current_page_markers(self) -> None:
        index_dom = _parse_html("index.html")
        self.assertEqual([a.get("href") for a in index_dom.aria_current_links], ["/"])
        self.assertEqual(
            [a.get("href") for a in index_dom.menu_links if a.get("aria-current") == "page"],
            ["/"],
        )

        brand_dom = _parse_html("brand/index.html")
        self.assertEqual([a.get("href") for a in brand_dom.aria_current_links], ["/brand/"])
        self.assertEqual(
            [a.get("href") for a in brand_dom.menu_links if a.get("aria-current") == "page"],
            ["/brand/"],
        )

        not_found_dom = _parse_html("404.html")
        self.assertEqual(not_found_dom.aria_current_links, [])

    def test_stylesheet_links_carry_matching_sha256_version(self) -> None:
        css_sha8 = hashlib.sha256((ROOT / "assets" / "css" / "style.css").read_bytes()).hexdigest()[:8]
        expected_href = f"/assets/css/style.css?v={css_sha8}"
        for page in HTML_PAGES:
            with self.subTest(page=page):
                dom = _parse_html(page)
                hrefs = [lnk.get("href") for lnk in dom.stylesheets]
                self.assertIn(expected_href, hrefs, f"{page}: expected versioned stylesheet {expected_href}, got {hrefs}")


class CssContractsTest(unittest.TestCase):
    def setUp(self) -> None:
        self.css = _strip_css_comments((ROOT / "assets" / "css" / "style.css").read_text(encoding="utf-8"))

    def test_container_padding_inline_preserved(self) -> None:
        container_blocks = re.findall(r"(?:^|\}|\{)\s*\.container\s*\{([^}]*)\}", self.css, flags=re.DOTALL)
        self.assertTrue(container_blocks, ".container rule missing")
        self.assertTrue(
            any("padding-inline" in blk for blk in container_blocks),
            ".container must set padding-inline",
        )

        for selector in (".hero", ".section", ".site-footer", ".not-found"):
            blocks = re.findall(
                rf"(?:^|\}}|\{{)\s*{re.escape(selector)}\s*\{{([^}}]*)\}}",
                self.css,
                flags=re.DOTALL,
            )
            for blk in blocks:
                self.assertIsNone(
                    re.search(r"(?:^|;)\s*padding\s*:", blk),
                    f"{selector} must use padding-block instead of shorthand padding",
                )
                self.assertIsNone(
                    re.search(r"(?:^|;)\s*padding-inline(?:-(?:start|end))?\s*:\s*0", blk),
                    f"{selector} must not zero out .container padding-inline",
                )

    def test_responsive_grids_use_min_100_pct(self) -> None:
        minmax_calls = re.findall(r"grid-template-columns\s*:[^;]*minmax\(([^;]+)\)", self.css)
        self.assertGreater(len(minmax_calls), 0, "Expected responsive minmax() grid declarations")
        for expr in minmax_calls:
            self.assertIn("min(100%,", expr.replace(" ", ""), f"Grid minmax() must guard with min(100%, ...): {expr}")

    def test_popover_and_desktop_media_rules(self) -> None:
        supports_body = _extract_at_block(self.css, r"@supports\s+selector\(:popover-open\)")
        self.assertIsNotNone(supports_body, "Expected @supports selector(:popover-open) block")
        assert supports_body is not None

        not_supports_body = _extract_at_block(self.css, r"@supports\s+not\s+selector\(:popover-open\)")
        self.assertIsNotNone(not_supports_body, "Expected @supports not selector(:popover-open) block")

        self.assertRegex(supports_body, r"inset\s*:\s*auto")
        self.assertRegex(supports_body, r"margin\s*:\s*0")

        media_body = _extract_at_block(self.css, r"@media\s*\(\s*min-width\s*:\s*52rem\s*\)")
        self.assertIsNotNone(media_body, "Expected @media (min-width: 52rem) block")
        assert media_body is not None
        self.assertIn(":popover-open", media_body)

    def test_og_preview_and_accessibility_hooks(self) -> None:
        og_blocks = re.findall(r"(?:^|\})\s*\.og-preview\s*\{([^}]*)\}", self.css, flags=re.DOTALL)
        self.assertTrue(og_blocks, ".og-preview rule missing")
        self.assertTrue(
            any(re.search(r"height\s*:\s*auto", blk) for blk in og_blocks),
            ".og-preview must set height: auto",
        )

        self.assertIn("scroll-margin-block-start", self.css)
        self.assertIn('[aria-current="page"]', self.css)
        self.assertIn(":focus-visible", self.css)
        self.assertRegex(self.css, r"@media\s*\(\s*forced-colors\s*:\s*active\s*\)")
        self.assertRegex(self.css, r"@media\s*\(\s*prefers-reduced-motion\s*:\s*reduce\s*\)")


def _find_chrome_binary() -> str | None:
    for candidate in (
        shutil.which("google-chrome"),
        shutil.which("chromium"),
        shutil.which("chromium-browser"),
        r"C:\Program Files\Google\Chrome\Application\chrome.exe",
        r"C:\Program Files (x86)\Google\Chrome\Application\chrome.exe",
    ):
        if candidate and Path(candidate).is_file():
            return candidate
    return None


class _QuietHandler(http.server.SimpleHTTPRequestHandler):
    def log_message(self, format: str, *args: object) -> None:
        pass


class _QuietHTTPServer(http.server.ThreadingHTTPServer):
    def handle_error(self, request: object, client_address: object) -> None:
        pass


class _MinimalCdpClient:
    def __init__(self, ws_url: str) -> None:
        rest = ws_url.split("://", 1)[1]
        host_port, path = rest.split("/", 1)
        host, port_s = host_port.split(":")
        self.sock = socket.create_connection((host, int(port_s)), timeout=15)
        key = base64.b64encode(os.urandom(16)).decode()
        self.sock.sendall(
            (
                f"GET /{path} HTTP/1.1\r\n"
                f"Host: {host_port}\r\n"
                f"Upgrade: websocket\r\n"
                f"Connection: Upgrade\r\n"
                f"Sec-WebSocket-Key: {key}\r\n"
                f"Sec-WebSocket-Version: 13\r\n\r\n"
            ).encode()
        )
        buf = b""
        while b"\r\n\r\n" not in buf:
            chunk = self.sock.recv(4096)
            if not chunk:
                raise ConnectionError("CDP handshake failed")
            buf += chunk
        self.extra = buf.split(b"\r\n\r\n", 1)[1]
        self._id = 0

    def _recv_exact(self, n: int) -> bytes:
        out = bytearray()
        if self.extra:
            take = min(n, len(self.extra))
            out.extend(self.extra[:take])
            self.extra = self.extra[take:]
        while len(out) < n:
            chunk = self.sock.recv(n - len(out))
            if not chunk:
                raise ConnectionError("CDP socket closed")
            out.extend(chunk)
        return bytes(out)

    def _recv_frame(self) -> tuple[int, bytes]:
        b1, b2 = self._recv_exact(2)
        op, masked, ln = b1 & 0xF, (b2 & 0x80) != 0, b2 & 0x7F
        if ln == 126:
            ln = int.from_bytes(self._recv_exact(2), "big")
        elif ln == 127:
            ln = int.from_bytes(self._recv_exact(8), "big")
        mask = self._recv_exact(4) if masked else b""
        pl = self._recv_exact(ln)
        if masked:
            pl = bytes(b ^ mask[i % 4] for i, b in enumerate(pl))
        return op, pl

    def _send_text(self, text: str) -> None:
        data = text.encode("utf-8")
        header = bytearray([0x81])
        mask = os.urandom(4)
        n = len(data)
        if n < 126:
            header.append(0x80 | n)
        elif n < 65536:
            header.append(0x80 | 126)
            header.extend(n.to_bytes(2, "big"))
        else:
            header.append(0x80 | 127)
            header.extend(n.to_bytes(8, "big"))
        header.extend(mask)
        self.sock.sendall(bytes(header) + bytes(b ^ mask[i % 4] for i, b in enumerate(data)))

    def call(self, method: str, params: dict | None = None) -> dict:
        self._id += 1
        cid = self._id
        self._send_text(json.dumps({"id": cid, "method": method, "params": params or {}}))
        while True:
            op, pl = self._recv_frame()
            if op == 0x8:
                raise ConnectionError("CDP closed")
            if op != 0x1:
                continue
            msg = json.loads(pl.decode("utf-8"))
            if msg.get("id") == cid:
                if "error" in msg:
                    raise RuntimeError(f"CDP error for {method}: {msg['error']}")
                return msg.get("result", {})

    def eval(self, expr: str) -> object:
        res = self.call(
            "Runtime.evaluate",
            {"expression": expr, "returnByValue": True, "awaitPromise": True},
        )
        if "exceptionDetails" in res:
            raise RuntimeError(f"JS exception: {res['exceptionDetails']}")
        return res.get("result", {}).get("value")

    def close(self) -> None:
        try:
            self.sock.close()
        except OSError:
            pass


class BrowserViewportRegressionTest(unittest.TestCase):
    def test_320px_header_does_not_overflow_or_clip_menu_button(self) -> None:
        chrome = _find_chrome_binary()
        if not chrome:
            self.skipTest("Chrome/Chromium binary not available for headless layout regression check")

        handler_cls = functools.partial(_QuietHandler, directory=str(ROOT))
        server = _QuietHTTPServer(("127.0.0.1", 0), handler_cls)
        port = server.server_address[1]
        threading.Thread(target=server.serve_forever, daemon=True).start()

        tmp_profile = tempfile.mkdtemp(prefix="eh_ui_reg_")
        with socket.socket() as s:
            s.bind(("127.0.0.1", 0))
            dbg_port = s.getsockname()[1]

        chrome_args = [
            chrome,
            "--headless=new",
            "--disable-gpu",
            "--disable-extensions",
            "--disable-background-networking",
            "--disable-sync",
            "--disable-default-apps",
            "--mute-audio",
            "--no-first-run",
            "--no-default-browser-check",
            f"--remote-debugging-port={dbg_port}",
            f"--user-data-dir={tmp_profile}",
        ]
        chrome_env = os.environ.copy()
        if os.name != "nt":
            chrome_args.extend(["--no-sandbox", "--disable-dev-shm-usage"])
            chrome_env["DBUS_SESSION_BUS_ADDRESS"] = "/dev/null"
        chrome_args.append("about:blank")

        stderr_path = Path(tmp_profile) / "chrome_stderr.log"
        stderr_fh = stderr_path.open("wb")
        proc = subprocess.Popen(
            chrome_args,
            env=chrome_env,
            stdout=subprocess.DEVNULL,
            stderr=stderr_fh,
        )

        cdp: _MinimalCdpClient | None = None
        try:
            ws_url = None
            for _ in range(200):
                if proc.poll() is not None:
                    break
                try:
                    with urllib.request.urlopen(f"http://127.0.0.1:{dbg_port}/json/list", timeout=1) as resp:
                        pages = [x for x in json.loads(resp.read().decode()) if x.get("type") == "page"]
                        if pages:
                            ws_url = pages[0]["webSocketDebuggerUrl"]
                            break
                except Exception:
                    time.sleep(0.1)
            if ws_url is None:
                stderr_fh.flush()
                stderr_tail = stderr_path.read_text(encoding="utf-8", errors="replace")[-1000:]
                self.fail(
                    f"Failed to attach to headless Chrome CDP (returncode={proc.poll()}): {stderr_tail}"
                )
            assert ws_url is not None
            cdp = _MinimalCdpClient(ws_url)
            cdp.call("Page.enable")
            cdp.call("Runtime.enable")
            cdp.call(
                "Emulation.setDeviceMetricsOverride",
                {"width": 320, "height": 844, "deviceScaleFactor": 1, "mobile": True},
            )

            for route in ("/", "/brand/", "/404.html"):
                with self.subTest(route=route):
                    cdp.call("Page.navigate", {"url": f"http://127.0.0.1:{port}{route}"})
                    for _ in range(100):
                        if cdp.eval("document.readyState") == "complete":
                            break
                        time.sleep(0.05)
                    cdp.eval("document.fonts ? document.fonts.ready : Promise.resolve()")

                    metrics = cdp.eval(
                        """
                        (() => {
                          const vw = window.innerWidth;
                          const btn = document.querySelector('.menu-button').getBoundingClientRect();
                          const brand = document.querySelector('.brand').getBoundingClientRect();
                          return {
                            vw,
                            docScrollWidth: document.documentElement.scrollWidth,
                            bodyScrollWidth: document.body.scrollWidth,
                            brandLeft: Math.round(brand.left * 10) / 10,
                            brandRight: Math.round(brand.right * 10) / 10,
                            btnLeft: Math.round(btn.left * 10) / 10,
                            btnRight: Math.round(btn.right * 10) / 10,
                          };
                        })()
                        """
                    )
                    assert isinstance(metrics, dict)
                    self.assertLessEqual(
                        metrics["docScrollWidth"],
                        320,
                        f"{route} at 320px: documentElement.scrollWidth={metrics['docScrollWidth']} > 320",
                    )
                    self.assertLessEqual(
                        metrics["bodyScrollWidth"],
                        320,
                        f"{route} at 320px: body.scrollWidth={metrics['bodyScrollWidth']} > 320 ({metrics})",
                    )
                    self.assertGreaterEqual(metrics["btnLeft"], 0, f"{route}: .menu-button clipped on left ({metrics})")
                    self.assertLessEqual(
                        metrics["btnRight"],
                        320,
                        f"{route}: .menu-button overflows 320px viewport right edge ({metrics})",
                    )

            cdp.call(
                "Emulation.setDeviceMetricsOverride",
                {"width": 1440, "height": 900, "deviceScaleFactor": 1, "mobile": False},
            )
            cdp.call("Page.navigate", {"url": f"http://127.0.0.1:{port}/"})
            for _ in range(100):
                if cdp.eval("document.readyState") == "complete":
                    break
                time.sleep(0.05)
            desktop = cdp.eval(
                """
                (() => {
                  const btn = document.querySelector('.menu-button');
                  const menu = document.querySelector('#site-menu');
                  return {
                    btnDisplay: btn ? getComputedStyle(btn).display : null,
                    menuDisplay: menu ? getComputedStyle(menu).display : null,
                    menuFlexDir: menu ? getComputedStyle(menu).flexDirection : null,
                  };
                })()
                """
            )
            assert isinstance(desktop, dict)
            self.assertEqual(desktop["btnDisplay"], "none", f"1440px desktop .menu-button must be hidden: {desktop}")
            self.assertEqual(desktop["menuDisplay"], "flex", f"1440px desktop #site-menu must be flex: {desktop}")
            self.assertEqual(desktop["menuFlexDir"], "row", f"1440px desktop #site-menu must be row: {desktop}")
        finally:
            if cdp is not None:
                cdp.close()
            proc.terminate()
            try:
                proc.wait(timeout=5)
            except subprocess.TimeoutExpired:
                proc.kill()
            stderr_fh.close()
            server.shutdown()
            server.server_close()
            shutil.rmtree(tmp_profile, ignore_errors=True)


if __name__ == "__main__":
    unittest.main()
