# -*- coding: utf-8 -*-
"""한자끝판왕 — 세븐 파스텔 UI 실브라우저 검증 (2026-12-16)

원장님 확정 5대 규격을 1024(태블릿)·390(폰) 두 화면에서 확인한다.
  1) 좌우 끝까지(가운데 액자 없음)        2) 파스텔 9색(data-tone) — 한 화면 한 톤
  3) 지문 왼쪽 6px 강조선 + 큰 글씨 + 마침표 줄바꿈
  4) 첫 화면 파스텔 인트로(코카) + 숫자 키패드는 숫자 칸을 누를 때만
  5) 채점 뒤 선지 번호 뱃지 + 색연필 동그라미/별표 + 화면 맨 위로
그리고 한자끝판왕 고유 기능(부수 조합식·훈 그룹·다각형 마인드맵·한자어·졸라맨 낙서·
한중일 발음·보기 5초 가림·오답 풀이 읽기 시간)이 그대로인지 함께 본다.

실행:  LD_LIBRARY_PATH=/workspace/work/tamsa-mobile-check/libs \\
       python3 tests/test_seven.py
그림은 downloads/seven-pastel-hanja/ 에 남긴다.
"""
import functools
import http.server
import json
import os
import socketserver
import sys
import threading
import time
from urllib.parse import quote

from playwright.sync_api import sync_playwright

HERE = os.path.dirname(os.path.abspath(__file__))
APP = os.path.dirname(HERE)
WS = os.path.normpath(os.path.join(APP, "..", ".."))
SHOTS = os.path.join(WS, "downloads", "seven-pastel-hanja")
PORT = 8813
CHROME = os.environ.get("CHROME_BIN", "/workspace/.cache/ms-playwright/chromium-1255/chrome-linux64/chrome")

os.makedirs(SHOTS, exist_ok=True)
fails = []


def ok(name, cond, extra=""):
    print(("PASS " if cond else "FAIL ") + name + (("  — " + str(extra)) if extra and not cond else ""))
    if not cond:
        fails.append(name)


class Q(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a):
        pass


socketserver.TCPServer.allow_reuse_address = True
threading.Thread(target=lambda: socketserver.TCPServer(("127.0.0.1", PORT), functools.partial(Q, directory=APP)).serve_forever(),
                 daemon=True).start()
time.sleep(0.6)
BASE = "http://127.0.0.1:%d/index.html" % PORT

errors = []


def shot(pg, name):
    pg.screenshot(path=os.path.join(SHOTS, name + ".png"))


def go(pg, h):
    pg.goto(BASE + h, wait_until="load")
    pg.wait_for_timeout(900)


def grade(pg, sel, right):
    """보기 5초 가림이 끝난 뒤 답을 누른다(찍기 방지 규칙 유지 확인 포함)."""
    pg.wait_for_timeout(5300)
    ans = pg.evaluate("window.__hanjaUI.quiz.q.answer")
    i = ans if right else (0 if ans != 0 else 1)
    pg.click("%s >> nth=%d" % (sel, i))
    pg.wait_for_timeout(750)
    return ans


def run(pg, label, vw, vh):
    print("\n===== %s (%dx%d) =====" % (label, vw, vh))
    # ---------------- 1. 홈 = 파스텔 인트로 + 한 줄 카드 ----------------
    go(pg, "#/")
    ok("[%s] 홈 화면 톤(data-tone)" % label, bool(pg.get_attribute("body", "data-tone")),
       pg.get_attribute("body", "data-tone"))
    ok("[%s] 좌우 끝까지(액자 max-width 없음)" % label,
       pg.evaluate("getComputedStyle(document.querySelector('.shell')).maxWidth") in ("none", ""),
       pg.evaluate("getComputedStyle(document.querySelector('.shell')).maxWidth"))
    ok("[%s] 가로 넘침 없음(홈)" % label, pg.evaluate("document.documentElement.scrollWidth") <= vw,
       pg.evaluate("document.documentElement.scrollWidth"))
    ok("[%s] 첫 화면 인트로 카드에 금빛 세잎매듭 로고" % label,
       bool(pg.query_selector("#welcomeCard .wc-ic img")))
    # 2026-12-16 원장님 #85089 — 인트로는 둥근 라운드 대신 각진 사각(영어끝판왕 커밋 2d57076과 같은 톤)
    ok("[%s] 인트로 카드 각진 사각(4px 이하)" % label,
       pg.evaluate("parseFloat(getComputedStyle(document.querySelector('.wcard')).borderRadius)") <= 4,
       pg.evaluate("getComputedStyle(document.querySelector('.wcard')).borderRadius"))
    ok("[%s] 漢 로고도 각진 사각(4px 이하)" % label,
       pg.evaluate("parseFloat(getComputedStyle(document.querySelector('.top .mark')).borderRadius)") <= 4,
       pg.evaluate("getComputedStyle(document.querySelector('.top .mark')).borderRadius"))
    ok("[%s] 한 줄 카드 테두리 없음" % label,
       pg.evaluate("getComputedStyle(document.querySelector('#courseGrid .mrow')).borderTopWidth") in ("0px", "0"),
       pg.evaluate("getComputedStyle(document.querySelector('#courseGrid .mrow')).borderTopWidth"))
    tones = pg.evaluate("""()=>Array.from(document.querySelectorAll('#courseGrid .mrow')).slice(0,3)
        .map(n=>[getComputedStyle(n).getPropertyValue('--tone').trim(),
                 getComputedStyle(n).getPropertyValue('--tone-bg').trim()])""")
    ok("[%s] 한 줄 카드가 9색을 돌려 쓴다" % label, len(tones) >= 2 and tones[0] != tones[1], tones)
    ok("[%s] 홈 머리는 ≡·제목·⋯ 한 줄" % label,
       pg.evaluate("document.querySelectorAll('.top > button').length") == 2 and
       bool(pg.query_selector('.top [data-act="drawer"]')) and bool(pg.query_selector('.top [data-act="more"]')),
       pg.evaluate("document.querySelectorAll('.top > button').length"))
    shot(pg, "01-home-%s" % label)

    # ---------------- 2. 글자 화면 = 흰 카드 + 세로 강조선 + 기존 기능 ----------------
    go(pg, "#/char/" + quote("日"))
    ok("[%s] 글자 화면 톤(lavender)" % label, pg.get_attribute("body", "data-tone") == "lavender",
       pg.get_attribute("body", "data-tone"))
    top = pg.evaluate("""()=>{var t=document.querySelector('.top');
        return {h:Math.round(t.getBoundingClientRect().height),
                btns:[].slice.call(t.querySelectorAll('button')).filter(n=>n.offsetParent!==null)
                       .map(n=>n.getAttribute('data-act')||n.className)};}""")
    ok("[%s] 학습 머리는 [←]·제목·[⋯] 만 보인다" % label,
       top["btns"] == ["back", "qmore"], top["btns"])
    ok("[%s] 학습 머리는 한 줄(높이 80px 이하)" % label, top["h"] <= 80, top["h"])
    ok("[%s] ?·✋ 는 머리에서 빠지고 ⋯ 서랍 안으로" % label,
       not pg.is_visible('.top [data-act="help"]') and not pg.is_visible('.top [data-act="hand"]'))
    cs = pg.evaluate("""()=>{var b=document.querySelector('.panel .pstory'),s=getComputedStyle(b);
        return {lw:s.borderLeftWidth, bg:s.backgroundColor, fs:parseFloat(s.fontSize),
                br:(b.innerHTML.match(/<br>/g)||[]).length};}""")
    ok("[%s] 이야기 왼쪽 6px 세로 강조선" % label, cs["lw"] == "6px", cs)
    ok("[%s] 이야기 연한 파스텔 바탕" % label, cs["bg"] not in ("rgb(255, 255, 255)", "rgba(0, 0, 0, 0)"), cs["bg"])
    need = 18.0 if vw <= 480 else 19.0
    ok("[%s] 이야기 글씨 큼직하게(%.1fpx+)" % (label, need), cs["fs"] >= need, cs["fs"])
    ok("[%s] 마침표 뒤 줄바꿈" % label, cs["br"] >= 1, cs)
    ok("[%s] 다각형 사방 확장 마인드맵 그대로" % label,
       pg.evaluate("document.querySelectorAll('.mind .node').length") >= 4 and
       bool(pg.query_selector(".mind .node.center")))
    go(pg, "#/char/" + quote("明"))
    ok("[%s] 부수 조합식(부품 역할 칩 + 식) 그대로" % label,
       pg.evaluate("document.querySelectorAll('.panel .how .eq').length") >= 1 and
       pg.evaluate("document.querySelectorAll('.panel .how .chip').length") >= 2,
       pg.evaluate("document.querySelectorAll('.panel .how').length"))
    go(pg, "#/char/" + quote("日"))
    ok("[%s] 한자어 마인드맵 그대로" % label,
       pg.evaluate("document.querySelectorAll('.wmap .wnode').length") >= 4)
    ok("[%s] 졸라맨 낙서(renderDoodle) 그대로" % label, pg.evaluate("typeof window.renderDoodle === 'function'"))
    ok("[%s] 한중일 발음 버튼 그대로(중·일·영)" % label,
       pg.evaluate("document.querySelectorAll('.spk.zh').length") >= 1 and
       pg.evaluate("document.querySelectorAll('.spk.ja').length") >= 1 and
       pg.evaluate("document.querySelectorAll('.spk.en').length") >= 1)
    ok("[%s] 가로 넘침 없음(글자)" % label, pg.evaluate("document.documentElement.scrollWidth") <= vw,
       pg.evaluate("document.documentElement.scrollWidth"))
    shot(pg, "02-char-%s" % label)

    # ⋯ 서랍 안에 기존 기능이 모두 있다
    pg.click('.top [data-act="qmore"]')
    pg.wait_for_timeout(350)
    sheet = pg.evaluate("""()=>{var d=document.getElementById('drawer');
        var txt=d.innerText;
        return {on:d.className.indexOf('on')>=0, right:getComputedStyle(d.querySelector('.dpanel')).right,
                acts:[].slice.call(d.querySelectorAll('[data-act]')).map(n=>n.getAttribute('data-act')),
                words:['학습 도구','글자 보기','도움말','선생님','처음 오셨나요','원장님'].filter(w=>txt.indexOf(w)>=0)};}""")
    ok("[%s] ⋯ 서랍이 열린다" % label, sheet["on"], sheet)
    ok("[%s] ⋯ 서랍은 오른쪽에서" % label, sheet["right"] in ("0px", "0"), sheet["right"])
    ok("[%s] ⋯ 서랍에 기존 기능(도움말·선생님·글꼴·인쇄·체험·핀) 그대로" % label,
       all(a in sheet["acts"] for a in ("help", "hand", "font", "goto", "back", "home")) and
       len(sheet["words"]) >= 6, sheet["acts"])
    shot(pg, "03-more-sheet-%s" % label)
    pg.click('[data-act="dclose"]')
    pg.wait_for_timeout(250)

    # ---------------- 3. 부수 조합식(②) = 5초 가림 · 번호 숨김 · 채점 표시 ----------------
    go(pg, "#/quiz/combo")
    ok("[%s] 보기 5초 가림 그대로" % label, bool(pg.query_selector("#holdSec")))
    pg.wait_for_timeout(5300)
    ok("[%s] 5초 뒤 보기가 열린다(선지 4개)" % label,
       pg.evaluate("document.querySelectorAll('.opts .opt').length") == 4,
       pg.evaluate("document.querySelectorAll('.opts .opt').length"))
    ok("[%s] 풀 때는 선지 번호가 보이지 않는다" % label,
       pg.evaluate("getComputedStyle(document.querySelector('.opt .num')).color") in ("rgba(0, 0, 0, 0)", "transparent"),
       pg.evaluate("getComputedStyle(document.querySelector('.opt .num')).color"))
    shot(pg, "04-combo-ask-%s" % label)
    ans = pg.evaluate("window.__hanjaUI.quiz.q.answer")
    pg.evaluate("window.scrollTo(0, 400)")
    pg.click(".opt >> nth=%d" % ans)
    pg.wait_for_timeout(800)
    ok("[%s] 채점하면 선지 번호 뱃지가 나온다" % label,
       pg.evaluate("document.querySelectorAll('.opts.graded').length") >= 1)
    ok("[%s] 번호 색이 보인다" % label,
       pg.evaluate("""()=>{var n=[].slice.call(document.querySelectorAll('.opt .num'))
            .filter(x=>getComputedStyle(x).backgroundColor.indexOf('134, 144, 239')<0 &&
                       getComputedStyle(x).backgroundColor.indexOf('64, 145, 108')<0);
            return n.length?getComputedStyle(n[0]).color:'none';}""") not in ("rgba(0, 0, 0, 0)", "transparent", "none"))
    mark = pg.evaluate("""()=>{var c=document.querySelector('.quizbox .pencil-mark.show'),
        s=document.querySelector('.quizbox .star-mark.show');
        return {circle:!!c, star:!!s, w:c?getComputedStyle(c).width:'', h:c?getComputedStyle(c).height:''};}""")
    ok("[%s] 정답이면 색연필 동그라미" % label, mark["circle"], mark)
    if mark["circle"]:
        cw = float(mark["w"].replace("px", "") or 0)
        ch = float(mark["h"].replace("px", "") or 0)
        ok("[%s] 동그라미는 1:1 손그림(최대 240×240)" % label,
           110 <= cw <= 245 and ch > 0 and 0.95 <= (cw / ch) <= 1.05, mark)
        img = pg.evaluate("""()=>{var i=document.querySelector('.quizbox .pencil-mark img');
            return i?{src:i.getAttribute('src'), ok:i.complete && i.naturalWidth>0}:null;}""")
        ok("[%s] 동그라미 그림 = red_pencil_circle.png 로드됨" % label,
           bool(img and img["src"] == "assets/red_pencil_circle.png" and img["ok"]), img)
    ok("[%s] 채점하면 화면 맨 위로" % label, pg.evaluate("window.scrollY") <= 4,
       pg.evaluate("window.scrollY"))
    geo2 = pg.evaluate("""()=>{var t=document.querySelector('.opt.right').getBoundingClientRect(),
        m=document.querySelector('.quizbox .pencil-mark').getBoundingClientRect();
        return {d:Math.round(Math.abs((t.top+t.height/2)-(m.top+m.height/2)))};}""")
    ok("[%s] 동그라미가 정답 선지 위에 놓인다(가운데 차이 8px 이내)" % label, geo2["d"] <= 8, geo2)
    ok("[%s] 오답 풀이 읽기 시간 기록 그대로" % label,
       pg.evaluate("typeof window.__hanjaExplainOpen === 'function' && typeof window.__hanjaExplainLog === 'function'"))
    shot(pg, "05-combo-ok-%s" % label)

    # 오답 → 별표
    go(pg, "#/quiz/combo")
    grade(pg, ".opt", False)
    star = pg.evaluate("""()=>{var s=document.querySelector('.quizbox .star-mark.show');
        return {on:!!s, w:s?parseFloat(getComputedStyle(s).width):0};}""")
    ok("[%s] 오답이면 색연필 별표" % label, star["on"], star)
    if star["on"]:
        ok("[%s] 별표는 정사각(115~225px)" % label, 115 <= star["w"] <= 225, star["w"])
        simg = pg.evaluate("""()=>{var i=document.querySelector('.quizbox .star-mark img');
            return i?{src:i.getAttribute('src'), ok:i.complete && i.naturalWidth>0}:null;}""")
        ok("[%s] 별표 그림 = red_pencil_star.png 로드됨" % label,
           bool(simg and simg["src"] == "assets/red_pencil_star.png" and simg["ok"]), simg)
    pg.evaluate("window.__hanjaExplainClose()")   # 다음 문제로 넘어갈 때 닫히며 기록된다
    pg.wait_for_timeout(200)
    ok("[%s] 오답 해설 읽기 시간이 기록된다" % label,
       pg.evaluate("window.__hanjaExplainLog().length") >= 1,
       pg.evaluate("window.__hanjaExplainLog().length"))
    ok("[%s] 채점하면 화면 맨 위로(오답)" % label, pg.evaluate("window.scrollY") <= 4,
       pg.evaluate("window.scrollY"))
    shot(pg, "06-combo-no-%s" % label)

    # ---------------- 4. 문맥 빈칸(④) = 지문 강조선 + 번호 뱃지 ----------------
    go(pg, "#/quiz/context")
    ok("[%s] 문맥 화면 톤(orange)" % label, pg.get_attribute("body", "data-tone") == "orange",
       pg.get_attribute("body", "data-tone"))
    se = pg.evaluate("""()=>{var s=getComputedStyle(document.querySelector('.sentence'));
        return {lw:s.borderLeftWidth, fs:parseFloat(s.fontSize), bg:s.backgroundColor};}""")
    ok("[%s] 문맥 문장 왼쪽 6px 강조선" % label, se["lw"] == "6px", se)
    ok("[%s] 문맥 문장 글씨 큼직하게(18px+)" % label, se["fs"] >= 18, se["fs"])
    pg.wait_for_timeout(5300)
    ok("[%s] 문맥 선지도 네모 번호를 풀 때는 감춘다" % label,
       pg.evaluate("getComputedStyle(document.querySelector('.ctxopt .num')).color") in ("rgba(0, 0, 0, 0)", "transparent"),
       pg.evaluate("getComputedStyle(document.querySelector('.ctxopt .num')).color"))
    a = pg.evaluate("window.__hanjaUI.quiz.q.answer")
    pg.click(".ctxopt >> nth=%d" % a)
    pg.wait_for_timeout(800)
    ok("[%s] 문맥 채점 표시(동그라미)" % label,
       pg.evaluate("!!document.querySelector('.quizbox .pencil-mark.show')"))
    geo = pg.evaluate("""()=>{var t=document.querySelector('.ctxopt.right').getBoundingClientRect(),
        m=document.querySelector('.quizbox .pencil-mark').getBoundingClientRect();
        return {d:Math.round(Math.abs((t.top+t.height/2)-(m.top+m.height/2)))};}""")
    ok("[%s] 동그라미가 정답 선지 위에 놓인다(가운데 차이 8px 이내)" % label, geo["d"] <= 8, geo)
    shot(pg, "07-ctx-%s" % label)

    # ---------------- 5. 복습 화면 톤 + 체험 등록 숫자판 ----------------
    go(pg, "#/review")
    ok("[%s] 복습 화면 톤(rose)" % label, pg.get_attribute("body", "data-tone") == "rose",
       pg.get_attribute("body", "data-tone"))
    go(pg, "#/trial")
    ok("[%s] 숫자판은 평소 감춰 둔다" % label, not pg.is_visible("#sevenNumpad"))
    pg.click("#trNum")
    pg.wait_for_timeout(300)
    ok("[%s] 숫자 칸을 누르면 숫자판이 올라온다" % label, pg.is_visible("#sevenNumpad"))
    pg.click("#sevenNumpad .np-k[data-np='1']")
    pg.wait_for_timeout(150)
    ok("[%s] 숫자판으로 번호가 들어간다" % label, pg.input_value("#trNum").endswith("1"),
       pg.input_value("#trNum"))
    shot(pg, "08-trial-numpad-%s" % label)
    pg.click("#npClose")
    pg.wait_for_timeout(250)
    ok("[%s] 숫자판을 닫으면 다시 감춘다" % label, not pg.is_visible("#sevenNumpad"))

    # ---------------- 6. 누적오답 복습 — 5초 가림 뒤에도 복습이 닫히지 않는다 ----------------
    #  (2026-12-16 수정: 가림이 끝날 때 render()(=route)로 통째로 다시 그려 복습이 닫히던 버그)
    store = {"v": 1, "learned": {}, "attempts": {}, "wrong": {"日": 2}, "days": {}, "dayWrong": {},
             "startDay": "", "finalDay": "", "streak": 0, "lastDay": "",
             "settings": {"cap": "all", "theme": "all", "kind": "basic", "role": "all", "grade": "",
                          "semester": "", "carryGrade": False, "track": "deep", "group": "nature",
                          "sub": "all", "show2": False, "pins": {}, "font": "serif", "name": "테스트", "school": "부흥중"}}
    for c in ("日", "月", "火"):
        store["attempts"][c] = {"level": 0, "due": "2000-01-01", "right": 0, "wrong": 1, "last": "2026-12-01"}
    pg2 = pg.context.new_page()
    pg2.add_init_script("localStorage.setItem('hanja.v1', %s);" % json.dumps(json.dumps(store, ensure_ascii=False)))
    pg2.on("pageerror", lambda e: errors.append("pageerror(review): " + str(e)))
    pg2.goto(BASE + "#/review", wait_until="load")
    pg2.wait_for_timeout(900)
    ok("[%s] 복습 노트에 오늘 복습 글자" % label, pg2.is_visible('[data-act="reviewstart"]'))
    pg2.click('[data-act="reviewstart"]')
    pg2.wait_for_timeout(500)
    pg2.click('[data-act="reviewbegin"]')
    pg2.wait_for_timeout(300)
    pg2.wait_for_timeout(5600)        # 보기 5초 가림
    ok("[%s] 누적오답: 5초 뒤에도 복습이 닫히지 않고 보기가 열린다" % label,
       pg2.evaluate("!!window.__hanjaUI.review") and pg2.evaluate("document.querySelectorAll('.quizbox .opt').length") >= 3,
       pg2.evaluate("(document.querySelectorAll('.quizbox .opt')||[]).length"))
    a2 = pg2.evaluate("window.__hanjaUI.review.q.answer")
    pg2.click(".quizbox .opt >> nth=%d" % a2)
    pg2.wait_for_timeout(800)
    ok("[%s] 누적오답 채점 표시(동그라미)" % label,
       pg2.evaluate("!!document.querySelector('.quizbox .pencil-mark.show')"))
    shot(pg2, "10-review-graded-%s" % label)
    pg2.close()

    # ---------------- 7. 게임 화면 (기존 기능) ----------------
    go(pg, "#/games")
    ok("[%s] 게임 2종 그대로" % label,
       pg.evaluate("document.querySelectorAll('.gamecard').length") == 2,
       pg.evaluate("document.querySelectorAll('.gamecard').length"))
    ok("[%s] 가로 넘침 없음(게임)" % label, pg.evaluate("document.documentElement.scrollWidth") <= vw,
       pg.evaluate("document.documentElement.scrollWidth"))
    shot(pg, "09-games-%s" % label)


with sync_playwright() as p:
    b = p.chromium.launch(executable_path=CHROME)
    for label, vw, vh in (("tab", 1024, 768), ("phone", 390, 844)):
        ctx = b.new_context(viewport={"width": vw, "height": vh}, device_scale_factor=2,
                            is_mobile=(vw < 500), has_touch=(vw < 500))
        pg = ctx.new_page()
        pg.on("pageerror", lambda e: errors.append("pageerror: " + str(e)))

        def _on_console(m):
            if m.type != "error":
                return
            if "AudioContext encountered an error" in (m.text or ""):
                return
            if "api/tts" in (m.text or ""):
                return
            errors.append("console:" + m.text)
        pg.on("console", _on_console)
        run(pg, label, vw, vh)
        ctx.close()
    ok("콘솔·페이지 오류 없음", not errors, errors[:4])
    b.close()

print("\n실패 %d" % len(fails))
sys.exit(1 if fails else 0)
