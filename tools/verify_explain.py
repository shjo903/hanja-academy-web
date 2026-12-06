"""한자끝판왕 · 오답 해설 위치·체류 시간·자동 넘김 현장 검증 (2026-12-06)

사용자 지시
  "빈칸의 경우 틀렸을 때 설명이 밑에 있으니 잘 안 읽게 되고 너무 빨리 넘어감.
   단어들을 밀어내고 문제 아래서 설명하고 보는 시간도 조금 늘려 줘 / 자동넘김 안 되는 것도 있고
   해설 볼 때도 자동 넘김되어야 됨"

확인하는 것
  1) ② 조합식(빈칸) 에서 틀리면 해설이 보기 단추들 '위'(문제 바로 아래)에 온다.
  2) 오답 해설 체류 11초 카운트다운, 정답 확인 4초 뒤 다음 문제로 저절로 넘어간다.
  3) 부수 합체 게임에서 틀리면 정답 조합식을 크게 보여 준다(2.2초 유지).
  4) 화면 오류 없음.

실행: python3 tools/verify_explain.py
캡처: /workspace/downloads/eng-hanja-explain/hanja-*.png
"""
import functools
import http.server
import os
import socketserver
import sys
import threading

from playwright.sync_api import sync_playwright

HERE = os.path.dirname(os.path.abspath(__file__))
APP = os.path.dirname(HERE)
OUT = "/workspace/downloads/eng-hanja-explain"
PORT = 8821
errors = []
R = []


class _Quiet(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *args):
        pass


def check(name, ok, extra=""):
    R.append((name, bool(ok), extra))
    print(("PASS " if ok else "FAIL ") + name + (("  — " + str(extra)) if extra else ""))


def libs():
    dirs = ["/workspace/work/tamsa-mobile-check/libs",
            "/workspace/work/academy-nav-check/libs-extra",
            "/workspace/.pwlibs/root/usr/lib/x86_64-linux-gnu"]
    return ":".join(d for d in dirs if os.path.isdir(d))


os.makedirs(OUT, exist_ok=True)
handler = functools.partial(_Quiet, directory=APP)
socketserver.TCPServer.allow_reuse_address = True
srv = socketserver.TCPServer(("127.0.0.1", PORT), handler)
threading.Thread(target=srv.serve_forever, daemon=True).start()
BASE = "http://127.0.0.1:%d/index.html" % PORT

with sync_playwright() as p:
    env = dict(os.environ)
    if libs():
        env["LD_LIBRARY_PATH"] = libs()
    b = p.chromium.launch(args=["--no-sandbox", "--disable-dev-shm-usage", "--disable-gpu"], env=env)
    ctx = b.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=2)
    pg = ctx.new_page()
    pg.on("pageerror", lambda e: errors.append("pageerror:" + str(e)))
    pg.on("console", lambda m: errors.append("console:" + m.text) if m.type == "error" else None)

    def open(path):
        pg.goto(BASE + path, wait_until="networkidle")
        pg.wait_for_timeout(350)

    # ---------- 1) ② 조합식 — 틀린 해설 ----------
    open("#/quiz/combo")
    ans = pg.evaluate("window.__hanjaUI.quiz.q.answer")
    pg.click(".opt >> nth=%d" % ((ans + 1) % 4))
    pg.wait_for_timeout(350)
    box = pg.evaluate("""() => {
      var fb = document.querySelector('.fb.qfb');
      var q = document.querySelector('.qtext');
      var o = document.querySelector('.opts');
      var a = document.getElementById('quizAutoLeft');
      var r = function (el) { return el ? el.getBoundingClientRect() : null; };
      return { fb: r(fb), q: r(q), o: r(o), auto: a ? a.innerText : '',
               no: fb ? fb.classList.contains('no') : false, txt: fb ? fb.innerText : '' };
    }""")
    check("조합식: 틀림 표시(.fb.no)", box["no"], box["txt"][:50])
    check("조합식: 해설이 보기 단추보다 위",
          box["fb"] and box["o"] and box["fb"]["y"] + box["fb"]["height"] <= box["o"]["y"] + 1,
          "fb.bottom=%s opts.top=%s" % (box["fb"] and box["fb"]["y"] + box["fb"]["height"], box["o"] and box["o"]["y"]))
    check("조합식: 해설이 문제(qtext) 아래", box["fb"] and box["q"] and box["fb"]["y"] >= box["q"]["y"] - 1,
          "fb.top=%s q.bottom=%s" % (box["fb"] and box["fb"]["y"], box["q"] and box["q"]["y"] + box["q"]["height"]))
    check("조합식: 오답 해설 11초 체류", "11초" in box["auto"], box["auto"])
    pg.evaluate("window.scrollTo(0,0)")
    pg.wait_for_timeout(150)
    pg.screenshot(path=OUT + "/hanja-combo-explain.png")
    print("캡처: hanja-combo-explain.png")

    # ---------- 2) ④ 문맥 빈칸 — 정답 뒤 4초 자동 넘김 ----------
    open("#/quiz/context")
    ans = pg.evaluate("window.__hanjaUI.quiz.q.answer")
    pg.click(".ctxopt >> nth=%d" % ans)
    pg.wait_for_timeout(300)
    cnt1 = pg.eval_on_selector(".qhead .cnt", "el=>el.innerText")
    pg.screenshot(path=OUT + "/hanja-context-explain.png")
    print("캡처: hanja-context-explain.png")
    pg.wait_for_timeout(4300)
    cnt2 = pg.eval_on_selector(".qhead .cnt", "el=>el.innerText")
    check("문맥: 정답 확인 4초 뒤 자동으로 다음 문제", "1 /" in cnt1 and "2 /" in cnt2, "%s → %s" % (cnt1, cnt2))

    # ---------- 3) 부수 합체 게임 — 틀린 정답 공개 ----------
    open("#/game/combo")
    info = pg.evaluate("""() => {
      var root = document.getElementById('gameRoot');
      return { need: root.__st.data.need, tiles: root.__tiles.map(function (t) { return t.c; }) };
    }""")
    picks = [i for i, c in enumerate(info["tiles"]) if c not in info["need"]][:len(info["need"])]
    for i in picks:
        pg.click('#gameRoot [data-tile="%d"]' % i)
        pg.wait_for_timeout(90)
    pg.wait_for_timeout(300)
    msg = pg.evaluate("""() => { var m = document.getElementById('gcMsg');
      return m ? { txt: m.innerText, cls: m.className } : null; }""")
    check("합체 게임: 틀리면 정답 조합식", msg and "정답은" in msg["txt"], msg["txt"][:60] if msg else "")
    check("합체 게임: 크게 표시(combo big)", msg and "big" in msg["cls"], msg["cls"] if msg else "")
    pg.screenshot(path=OUT + "/hanja-game-explain.png")
    print("캡처: hanja-game-explain.png")
    pg.wait_for_timeout(1200)
    txt2 = pg.eval_on_selector("#gcMsg", "el=>el.innerText")
    check("합체 게임: 해설이 2.2초 머문다", "정답은" in txt2, txt2[:40])

    check("화면 오류 없음", not errors, errors[:3])
    b.close()
srv.shutdown()

ok = sum(1 for _, o, _ in R if o)
print("\n결과: %d / %d 통과" % (ok, len(R)))
for n, o, d in R:
    if not o:
        print("  실패:", n, d)
sys.exit(0 if ok == len(R) else 1)
