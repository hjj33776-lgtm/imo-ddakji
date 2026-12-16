#!/usr/bin/env python3
"""로컬 서버 + 스크린샷 (이모딱지).  python3 shots.py [widths...]"""
import functools
import http.server
import os
import pathlib
import socketserver
import sys
import threading

os.environ.setdefault("PLAYWRIGHT_BROWSERS_PATH", "/workspace/.pw-browsers")
os.environ.setdefault("LD_LIBRARY_PATH", "/workspace/.libs/root/usr/lib/x86_64-linux-gnu")
os.environ.setdefault("TMPDIR", "/workspace/tmp/pw")
from playwright.sync_api import sync_playwright  # noqa: E402

ROOT = pathlib.Path(__file__).resolve().parent
SHOTS = ROOT / "screenshots"
PORT = 8932


class Quiet(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a):
        pass


def serve():
    handler = functools.partial(Quiet, directory=str(ROOT))
    class S(socketserver.TCPServer):
        allow_reuse_address = True
    httpd = S(("127.0.0.1", PORT), handler)
    t = threading.Thread(target=httpd.serve_forever, daemon=True)
    t.start()
    return httpd


def main():
    widths = [int(w) for w in sys.argv[1:]] or [320, 360, 390, 412, 768, 1280, 1440]
    SHOTS.mkdir(exist_ok=True)
    httpd = serve()
    with sync_playwright() as p:
        b = p.chromium.launch(args=["--force-color-profile=srgb"])
        for w in widths:
            ctx = b.new_context(viewport={"width": w, "height": 900 if w < 700 else 950},
                                device_scale_factor=1, locale="ko-KR",
                                is_mobile=w < 700, has_touch=w < 700,
                                permissions=["clipboard-read", "clipboard-write"])
            pg = ctx.new_page()
            errs = []
            pg.on("console", lambda m: errs.append(m.text) if m.type == "error" else None)
            pg.on("pageerror", lambda e: errs.append(str(e)))
            pg.goto(f"http://127.0.0.1:{PORT}/index.html", wait_until="load")
            pg.wait_for_timeout(900)
            pg.screenshot(path=str(SHOTS / f"w{w}-top.png"))
            pg.evaluate("document.querySelector('#pick').scrollIntoView()")
            pg.wait_for_timeout(700)
            pg.screenshot(path=str(SHOTS / f"w{w}-grid.png"))
            pg.evaluate("window.scrollTo(0, document.body.scrollHeight*0.52)")
            pg.wait_for_timeout(500)
            pg.screenshot(path=str(SHOTS / f"w{w}-mid.png"))
            pg.evaluate("document.querySelector('#pack').scrollIntoView()")
            pg.wait_for_timeout(500)
            pg.screenshot(path=str(SHOTS / f"w{w}-pack.png"))
            sw = pg.evaluate("document.documentElement.scrollWidth")
            iw = pg.evaluate("window.innerWidth")
            print(f"{w}px  scrollWidth={sw} innerWidth={iw} errors={errs[:3]}")
            ctx.close()
        b.close()
    httpd.shutdown()


if __name__ == "__main__":
    main()
