# -*- coding: utf-8 -*-
"""새 화면 기능 점검 — 서랍·2급·핀·인쇄·글꼴·손바닥·마인드맵."""
import functools, http.server, os, socketserver, sys, threading
APP = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(APP, "tests"))
import test_ui as T
from playwright.sync_api import sync_playwright
PORT = 8848
handler = functools.partial(T._Quiet, directory=APP)
socketserver.TCPServer.allow_reuse_address = True
srv = socketserver.TCPServer(("127.0.0.1", PORT), handler)
threading.Thread(target=srv.serve_forever, daemon=True).start()
BASE = "http://127.0.0.1:%d/index.html" % PORT
OUT = os.path.join(APP, "screens", "dev")
with sync_playwright() as p:
    kw = {"args": ["--no-sandbox", "--disable-gpu"], "env": dict(os.environ, LD_LIBRARY_PATH=T.find_libs())}
    ch = T.find_chrome()
    if ch:
        kw["executable_path"] = ch
    b = p.chromium.launch(**kw)
    ctx = b.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=2)
    pg = ctx.new_page()
    errs = []
    pg.on("pageerror", lambda e: errs.append(str(e)))
    pg.goto(BASE, wait_until="networkidle"); pg.wait_for_timeout(400)
    n0 = pg.eval_on_selector_all(".hz", "e=>e.length")
    pg.click('[data-act="show2"]'); pg.wait_for_timeout(300)
    print("2급 전", n0, "후", pg.eval_on_selector_all(".hz", "e=>e.length"), "two", pg.eval_on_selector_all(".hz.two", "e=>e.length"))
    pg.screenshot(path=os.path.join(OUT, "two_on.png"))
    pg.click('[data-act="show2"]'); pg.wait_for_timeout(300)
    # 8급 강조
    pg.click('[data-act="grade"][data-v="8"]'); pg.wait_for_timeout(300)
    print("dim", pg.eval_on_selector_all(".hz.dim", "e=>e.length"), "all", pg.eval_on_selector_all(".hz", "e=>e.length"))
    pg.click('[data-act="grade"][data-v="all"]'); pg.wait_for_timeout(200)
    # 서랍
    pg.click('[data-act="drawer"]'); pg.wait_for_timeout(350)
    print("drawer", pg.eval_on_selector("#drawer", "e=>e.className"))
    pg.screenshot(path=os.path.join(OUT, "drawer.png"))
    pg.click('[data-act="font"][data-v="gothic"]'); pg.wait_for_timeout(300)
    print("gothic", pg.evaluate("document.body.className"), pg.evaluate("getComputedStyle(document.querySelector('.hz .hc')).fontFamily"))
    pg.click('[data-act="drawer"]'); pg.wait_for_timeout(300)
    pg.click('[data-act="font"][data-v="serif"]'); pg.wait_for_timeout(250)
    # 핀 설정
    pg.goto(BASE + "#/pins", wait_until="networkidle"); pg.wait_for_timeout(400)
    print("pins chars", pg.eval_on_selector_all(".pinc", "e=>e.length"))
    pg.click(".pinc"); pg.wait_for_timeout(300)
    print("pin on", pg.eval_on_selector(".pinc", "e=>e.className"))
    pg.goto(BASE, wait_until="networkidle"); pg.wait_for_timeout(400)
    print("pinned on home", pg.eval_on_selector_all(".hz .pin", "e=>e.length"))
    # 손바닥
    pg.click('[data-act="hand"]'); pg.wait_for_timeout(300)
    print("hand items", pg.eval_on_selector_all(".hitem", "e=>e.length"))
    pg.screenshot(path=os.path.join(OUT, "hand.png"))
    pg.click('[data-act="hclose"]'); pg.wait_for_timeout(200)
    # 인쇄
    pg.goto(BASE + "#/print", wait_until="networkidle"); pg.wait_for_timeout(600)
    print("print rows", pg.eval_on_selector_all(".ptable tr", "e=>e.length"))
    # 마인드맵 단어 클릭
    pg.goto(BASE + "#/char/日", wait_until="networkidle"); pg.wait_for_timeout(400)
    pg.click(".wnode"); pg.wait_for_timeout(300)
    print("wdetail", pg.eval_on_selector("#wdetail", "e=>e.innerText.replace(/\\n/g,' | ')"))
    pg.screenshot(path=os.path.join(OUT, "char_wdetail.png"))
    print("errors", errs[:5])
    b.close()
srv.shutdown()
