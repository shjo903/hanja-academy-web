# -*- coding: utf-8 -*-
"""글자 화면(마인드맵 + 상세 패널) 캡처 — screens/dev/panel_*.png"""
import functools
import http.server
import os
import socketserver
import sys
import threading
from urllib.parse import quote

APP = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(APP, "tests"))
import test_ui as T  # noqa: E402
from playwright.sync_api import sync_playwright  # noqa: E402

PORT = 8841
OUT = os.path.join(APP, "screens", "dev")

handler = functools.partial(T._Quiet, directory=APP)
socketserver.TCPServer.allow_reuse_address = True
srv = socketserver.TCPServer(("127.0.0.1", PORT), handler)
threading.Thread(target=srv.serve_forever, daemon=True).start()

chars = [c for c in sys.argv[1:] if not c.startswith("-")] or ["酒", "醉", "木"]
os.makedirs(OUT, exist_ok=True)

with sync_playwright() as p:
    kwargs = {"args": ["--no-sandbox", "--disable-dev-shm-usage", "--disable-gpu"],
              "env": dict(os.environ, LD_LIBRARY_PATH=T.find_libs())}
    ch = T.find_chrome()
    if ch:
        kwargs["executable_path"] = ch
    b = p.chromium.launch(**kwargs)

    for c in chars:
        ctx = b.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=2)
        pg = ctx.new_page()
        errs = []
        pg.on("pageerror", lambda e: errs.append(str(e)))
        pg.on("console", lambda m: errs.append("console:" + m.text) if m.type == "error" else None)
        pg.goto("http://127.0.0.1:%d/index.html#/char/%s" % (PORT, quote(c)), wait_until="networkidle")
        pg.wait_for_timeout(400)
        pg.screenshot(path=os.path.join(OUT, "panel_" + c + ".png"), full_page=True)
        pg.locator(".panel").first.screenshot(path=os.path.join(OUT, "zoom_panel_" + c + ".png"))
        print(c, "errors:", errs)
        ctx.close()
    b.close()

srv.shutdown()
