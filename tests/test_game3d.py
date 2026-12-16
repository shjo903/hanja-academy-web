# -*- coding: utf-8 -*-
"""게임 화면 3D 파스텔 스킨 검증 — 한자끝판왕 (2026-12-16 원장님 #86175 · #86180)

- assets/game3d.css · js/gamefx.js 가 실제로 붙어 입체(두꺼운 아래 판)가 계산되는지
- 게임 화면에만 무대 배경이 깔리고 글자 학습 화면은 그대로인지
- 정답 순간 파티클·점수 팝업·점수 칩 튐이 실제로 뜨는지
- 결과 화면 축하가 뜨는지 / 줄어든 움직임에서는 연출을 하지 않는지 / 콘솔 오류가 없는지

실행:
  LD_LIBRARY_PATH=/workspace/work/academy-nav-check/libs-extra:/workspace/work/tamsa-mobile-check/libs \
    python3 tests/test_game3d.py
"""
import functools
import http.server
import os
import sys
import threading
import time

from playwright.sync_api import sync_playwright

HERE = os.path.dirname(os.path.abspath(__file__))
APP = os.path.dirname(HERE)
CHROME = os.environ.get("CHROME_BIN", "/workspace/.cache/ms-playwright/chromium-1255/chrome-linux64/chrome")

fails = []


def ok(name, cond, extra=""):
    print(("PASS " if cond else "FAIL ") + name + (("  — " + str(extra)) if extra and not cond else ""))
    if not cond:
        fails.append(name)


class Q(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a):
        pass


class Server(http.server.ThreadingHTTPServer):
    daemon_threads = True
    allow_reuse_address = True


srv = Server(("127.0.0.1", 0), functools.partial(Q, directory=APP))
PORT = srv.server_address[1]
threading.Thread(target=srv.serve_forever, daemon=True).start()
time.sleep(0.3)
BASE = "http://127.0.0.1:%d/" % PORT

FAST = """
(function(){var si=window.setInterval;window.setInterval=function(fn,ms){return si(fn,Math.max(5,(ms||0)/14));};})();
"""

errors = []


def shadows(pg, sel):
    return pg.evaluate(
        "(s=>{var e=document.querySelector(s); if(!e) return -1;"
        "var b=getComputedStyle(e).boxShadow||''; if(!b||b==='none') return 0;"
        "return b.split(/,(?![^(]*\\))/).length;})('%s')" % sel)


with sync_playwright() as p:
    b = p.chromium.launch(executable_path=CHROME)
    ctx = b.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=2,
                        is_mobile=True, has_touch=True,
                        user_agent="Mozilla/5.0 (Linux; Android 14; SM-S918B) AppleWebKit/537.36 "
                                   "(KHTML, like Gecko) Chrome/131.0.0.0 Mobile Safari/537.36")
    pg = ctx.new_page()
    pg.on("pageerror", lambda e: errors.append("pageerror: " + str(e)))
    pg.on("console", lambda m: errors.append("console:" + m.text) if m.type == "error" else None)

    # ---------- A. 파일·범위 ----------
    pg.goto(BASE, wait_until="load")
    pg.wait_for_timeout(1500)
    ok("A1 game3d.css 로드", pg.evaluate(
        "[...document.styleSheets].some(s=>s.href && s.href.indexOf('game3d.css')>=0)"))
    ok("A2 gamefx.js 로드", pg.evaluate("!!(window.GameFX && window.GameFX.ok)"))
    ok("A3 홈 화면에는 게임 스킨이 안 붙는다", pg.evaluate("!document.body.classList.contains('g3d-game')"))

    # ---------- B. 게임 고르기 ----------
    pg.goto(BASE + "#/games", wait_until="load")
    pg.wait_for_timeout(1500)
    ok("B1 게임 화면에만 스킨이 붙는다(body.g3d-game)", pg.evaluate("document.body.classList.contains('g3d-game')"))
    ok("B2 무대 배경", pg.evaluate("getComputedStyle(document.body).backgroundImage.indexOf('gradient')>=0"))
    ok("B3 게임 카드 2개", pg.evaluate("document.querySelectorAll('.gamecard').length") == 2,
       pg.evaluate("document.querySelectorAll('.gamecard').length"))
    ok("B4 카드가 입체", shadows(pg, ".gamecard") >= 2, shadows(pg, ".gamecard"))
    ok("B5 가로 넘침 없음", pg.evaluate("document.documentElement.scrollWidth") <= 390,
       pg.evaluate("document.documentElement.scrollWidth"))

    # ---------- C. 한자어 짝짓기 ----------
    pg.goto(BASE + "#/game/match", wait_until="load")
    pg.wait_for_timeout(1600)
    ok("C1 타일이 입체", shadows(pg, ".mzb .mm") >= 2, shadows(pg, ".mzb .mm"))
    ok("C2 시간 막대가 입체 홈", "inset" in pg.evaluate("getComputedStyle(document.querySelector('.mzbar')).boxShadow"))
    ok("C3 정답 전에는 파티클이 없다", pg.evaluate("window.GameFX.count()") == 0)
    info = pg.evaluate("""() => {
      const root = document.querySelector('#gameRoot');
      const st = root && root.__st2;
      if (!st) return null;
      for (let i=0;i<st.left.length;i++) for (let j=0;j<st.right.length;j++)
        if (st.left[i] && st.right[j] && st.left[i].pair===st.right[j].pair) return [i,j];
      return null; }""")
    ok("C4 짝 정보를 찾았다", bool(info), info)
    if info:
        pg.eval_on_selector_all('[data-mm="a"]', "els=>els[%d] && els[%d].click()" % (info[0], info[0]))
        pg.wait_for_timeout(150)
        pg.eval_on_selector_all('[data-mm="b"]', "els=>els[%d] && els[%d].click()" % (info[1], info[1]))
        pg.wait_for_timeout(150)
        ok("C5 정답 파티클", pg.evaluate("window.GameFX.count()") > 0, pg.evaluate("window.GameFX.count()"))
        ok("C6 점수 팝업(+10)", pg.evaluate(
            "[...document.querySelectorAll('.g3d-pop')].some(n=>n.textContent.indexOf('+10')>=0)"))
        ok("C7 점수 칩이 튄다(.bump)", pg.evaluate("document.querySelector('#gmScore').classList.contains('bump')"))
        ok("C8 짝이 초록으로 남는다", pg.evaluate("document.querySelectorAll('.mzb .mm.on').length") >= 2)

    # ---------- D. 결과 화면 축하 (시계 14배속) ----------
    ctx.close()
    ctx3 = b.new_context(viewport={"width": 390, "height": 844}, is_mobile=True, has_touch=True)
    ctx3.add_init_script(FAST)
    pg3 = ctx3.new_page()
    pg3.on("pageerror", lambda e: errors.append("pageerror(fast): " + str(e)))
    pg3.goto(BASE + "#/game/combo", wait_until="load")
    pg3.wait_for_timeout(1200)
    got, ribbon = False, False
    for _ in range(120):
        pg3.wait_for_timeout(200)
        if pg3.evaluate("!!document.querySelector('.gresult')"):
            got = True
            pg3.wait_for_timeout(220)
            ribbon = pg3.evaluate("!!document.querySelector('.g3d-clear')")
            break
    ok("D1 결과 화면이 떴다", got)
    ok("D2 축하 리본·색종이", ribbon or pg3.evaluate("window.GameFX.count()") > 0,
       pg3.evaluate("window.GameFX.count()"))
    ctx3.close()

    # ---------- E. 줄어든 움직임 ----------
    ctx2 = b.new_context(viewport={"width": 390, "height": 844}, is_mobile=True, has_touch=True,
                         reduced_motion="reduce")
    pg2 = ctx2.new_page()
    pg2.on("pageerror", lambda e: errors.append("pageerror(reduced): " + str(e)))
    pg2.goto(BASE + "#/games", wait_until="load")
    pg2.wait_for_timeout(1300)
    pg2.evaluate("window.GameFX.ok(10, 2)")
    pg2.evaluate("window.GameFX.result(100, false)")
    pg2.wait_for_timeout(220)
    ok("E1 줄어든 움직임에서는 파티클 없음", pg2.evaluate("window.GameFX.count()") == 0,
       pg2.evaluate("window.GameFX.count()"))
    ok("E2 줄어든 움직임에서는 리본도 없음", pg2.evaluate("!document.querySelector('.g3d-clear')"))
    ctx2.close()

    ok("F 콘솔 오류 없음", len(errors) == 0, errors[:3])
    b.close()

print("\n실패 %d" % len(fails))
sys.exit(1 if fails else 0)
