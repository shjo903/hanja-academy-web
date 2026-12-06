# -*- coding: utf-8 -*-
"""개발용 화면 캡처 — screens/dev/ 에 남긴다. 사용: python3 tools/devshot.py [글자...]"""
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

PORT = 8830
OUT = os.path.join(APP, "screens", "dev")

handler = functools.partial(T._Quiet, directory=APP)
socketserver.TCPServer.allow_reuse_address = True
srv = socketserver.TCPServer(("127.0.0.1", PORT), handler)
threading.Thread(target=srv.serve_forever, daemon=True).start()

chars = [c for c in sys.argv[1:] if not c.startswith("-")]
chars = chars or ["足", "木", "靑"]
os.makedirs(OUT, exist_ok=True)

with sync_playwright() as p:
    kwargs = {"args": ["--no-sandbox", "--disable-dev-shm-usage", "--disable-gpu"],
              "env": dict(os.environ, LD_LIBRARY_PATH=T.find_libs())}
    ch = T.find_chrome()
    if ch:
        kwargs["executable_path"] = ch
    b = p.chromium.launch(**kwargs)

    def grab(w, h, path, name, act=None, sel=None):
        ctx = b.new_context(viewport={"width": w, "height": h}, device_scale_factor=2)
        pg = ctx.new_page()
        errs = []
        pg.on("pageerror", lambda e: errs.append(str(e)))
        pg.on("console", lambda m: errs.append("console:" + m.text) if m.type == "error" else None)
        pg.goto("http://127.0.0.1:%d/index.html%s" % (PORT, path), wait_until="networkidle")
        pg.wait_for_timeout(350)
        if act:
            act(pg)
            pg.wait_for_timeout(350)
        if sel:
            pg.locator(sel).first.screenshot(path=os.path.join(OUT, name + ".png"))
        else:
            pg.screenshot(path=os.path.join(OUT, name + ".png"), full_page=True)
        print(name, "errors:", errs)
        ctx.close()

    for c in chars:
        grab(390, 844, "#/char/" + quote(c), "phone_" + c)
        grab(390, 844, "#/char/" + quote(c), "zoom_phone_" + c, sel=".mindwrap")
        grab(1180, 820, "#/char/" + quote(c), "tablet_" + c)
        grab(1180, 820, "#/char/" + quote(c), "zoom_tablet_" + c, sel=".mindwrap")
    grab(390, 844, "#/char/" + quote("足"), "phone_jok_reveal", lambda pg: pg.click('.node[data-c="路"]'))
    grab(390, 844, "#/char/" + quote("足"), "zoom_jok_reveal", lambda pg: pg.click('.node[data-c="路"]'), sel=".mindwrap")
    grab(390, 844, "#/char/" + quote("木"), "phone_mok_all", lambda pg: pg.click('[data-act="hunall"]'))
    grab(390, 844, "#/char/" + quote("木"), "zoom_mok_all", lambda pg: pg.click('[data-act="hunall"]'), sel=".mindwrap")
    b.close()

srv.shutdown()
