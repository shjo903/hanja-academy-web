# -*- coding: utf-8 -*-
"""찍기 방지(보기 5초 가리기) + 풀이 읽기 시간 — 한자끝판왕 실브라우저 검증 (2026-12-09).

  LD_LIBRARY_PATH=/workspace/work/academy-nav-check/libs-extra:/workspace/work/tamsa-mobile-check/libs \
    TMPDIR=. python3 tests/test_choice_hold.py
"""
import functools
import http.server
import os
import socketserver
import threading
import time

from playwright.sync_api import sync_playwright

HERE = os.path.dirname(os.path.abspath(__file__))
APP = os.path.dirname(HERE)
PORT = 8847
CHROME = os.environ.get("CHROME_BIN", "/workspace/.cache/ms-playwright/chromium-1255/chrome-linux64/chrome")

fails = []


def ok(name, cond, extra=""):
    print(("PASS " if cond else "FAIL ") + name + (("  — " + str(extra)) if extra and not cond else ""))
    if not cond:
        fails.append(name)


class Q(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a):
        pass


def serve():
    with socketserver.TCPServer(("127.0.0.1", PORT), functools.partial(Q, directory=APP)) as s:
        s.serve_forever()


socketserver.TCPServer.allow_reuse_address = True
threading.Thread(target=serve, daemon=True).start()
time.sleep(0.5)
BASE = "http://127.0.0.1:%d/" % PORT

with sync_playwright() as p:
    b = p.chromium.launch(executable_path=CHROME)
    ctx = b.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=2, is_mobile=True, has_touch=True)
    pg = ctx.new_page()
    errs = []
    pg.on("pageerror", lambda e: errs.append(str(e)))
    pg.goto(BASE + "#/quiz/combo", wait_until="load")
    pg.wait_for_timeout(1500)
    # 문지기(시작 확인) 창이 뜨면 넘긴다
    pg.evaluate("()=>{var b=document.querySelector('[data-act=\"gate-go\"],[data-act=\"gatestart\"],.gate .btn'); if(b) b.click();}")
    pg.wait_for_timeout(1200)

    ok("보기 가림 상자 표시", pg.evaluate("!!document.getElementById('holdBox')"))
    ok("진입 직후 보기 버튼 0개", pg.evaluate("document.querySelectorAll('.opts .opt').length") == 0)
    sec1 = pg.evaluate("(document.getElementById('holdSec')||{}).textContent")
    ok("카운트다운 숫자", str(sec1).isdigit(), sec1)
    pg.screenshot(path=os.path.join(APP, "screens", "hold_1_hidden.png"))
    pg.wait_for_timeout(1200)
    sec2 = pg.evaluate("(document.getElementById('holdSec')||{}).textContent")
    ok("1초 뒤 숫자가 줄어든다", str(sec2).isdigit() and int(sec2) < int(sec1), "%s→%s" % (sec1, sec2))
    pg.wait_for_timeout(4500)
    n = pg.evaluate("document.querySelectorAll('.opts .opt').length")
    ok("5초 뒤 보기 노출(4개)", n >= 4, n)
    ok("가림 상자 사라짐", pg.evaluate("!document.getElementById('holdBox')"))
    pg.screenshot(path=os.path.join(APP, "screens", "hold_2_shown.png"))

    # ④ 문맥 빈칸도 같은 규칙
    pg.evaluate("()=>{location.hash='#/quiz/context';}")
    pg.wait_for_timeout(900)
    ok("④ 문맥도 보기를 가린다", pg.evaluate("!!document.getElementById('holdBox')"))
    pg.wait_for_timeout(5200)
    ok("④ 문맥 5초 뒤 보기 노출", pg.evaluate("document.querySelectorAll('.ctxopts .ctxopt').length") >= 2)

    # 오답 → 해설 체류 시간
    pg.evaluate("""()=>{var q=window.__hanjaUI.quiz; var els=document.querySelectorAll('.ctxopts .ctxopt');
      var ai=q.q.answer, pick=(ai+1)%q.q.options.length; els[pick].click();}""")
    pg.wait_for_timeout(300)
    ok("오답 해설 열림", pg.evaluate("document.querySelector('.fb.no')!==null"))
    pg.wait_for_timeout(2200)
    pg.evaluate("()=>{var b=document.querySelector('[data-act=\"ctxnext\"]'); if(b) b.click();}")
    pg.wait_for_timeout(400)
    log = pg.evaluate("()=>window.__hanjaExplainLog()")
    ok("풀이 읽기 시간 기록(2초 전후)", bool(log) and 1 <= log[-1].get("sec", 0) <= 6, log)
    got = pg.evaluate("""()=>{try{var k=Object.keys(localStorage).filter(function(x){return x.indexOf('hanja.explain.v1.')===0;});
      if(!k.length) return null; var d=JSON.parse(localStorage.getItem(k[0])); var days=d.days||{}; var ks=Object.keys(days);
      return ks.length? days[ks[ks.length-1]] : null;}catch(e){return 'err:'+e.message}}""")
    ok("오늘 기록에 초가 남음", isinstance(got, (int, float)) and got >= 1, got)

    ok("자바스크립트 오류 없음", not errs, errs[:3])
    b.close()

print("\n" + ("모두 통과" if not fails else "실패: " + ", ".join(fails)))
raise SystemExit(1 if fails else 0)
