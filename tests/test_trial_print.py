# -*- coding: utf-8 -*-
"""🧪 한자끝판왕 체험 등록(이름·학교 한 칸 + ①②번호) · 🖨 인쇄 — 390×844 실브라우저

원장님 2026-12-08 13:51~14:15: 한자 앱에도 체험학습에 학교 한 칸 + 타 과목 앱 연계.
한자끝판왕은 원래 이름을 받지 않던 앱이라, 홈 아래 `🧪 체험 등록` 화면을 새로 두었다.
(과사역도 체험 입장이 없던 앱에 같은 규칙을 붙인 전례가 있다.)

RPC는 테스트에서 가로채 가짜 응답을 준다 — 운영 DB에는 아무 기록도 남기지 않는다.

실행:  python3 tests/test_trial_print.py
"""
import functools
import http.server
import json
import os
import socketserver
import threading
import time

HERE = os.path.dirname(os.path.abspath(__file__))
APP = os.path.dirname(HERE)
WS = os.path.normpath(os.path.join(APP, "..", ".."))
SHOTS = os.path.join(WS, "downloads", "trial-print-2026-12-09")
PORT = 8833

LIBS = "/workspace/work/academy-nav-check/libs-extra:/workspace/work/tamsa-mobile-check/libs"
if os.path.isdir("/workspace/work/tamsa-mobile-check/libs"):
    os.environ["LD_LIBRARY_PATH"] = LIBS + (":" + os.environ["LD_LIBRARY_PATH"] if os.environ.get("LD_LIBRARY_PATH") else "")
    os.environ.setdefault("TMPDIR", APP)

from playwright.sync_api import sync_playwright  # noqa: E402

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
time.sleep(0.4)

os.makedirs(SHOTS, exist_ok=True)

calls = []
errors = []

with sync_playwright() as p:
    b = p.chromium.launch()
    ctx = b.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=2,
                        is_mobile=True, has_touch=True,
                        user_agent="Mozilla/5.0 (Linux; Android 14; SM-S918B) AppleWebKit/537.36 "
                                   "(KHTML, like Gecko) Chrome/131.0.0.0 Mobile Safari/537.36")
    pg = ctx.new_page()
    pg.on("pageerror", lambda e: errors.append("pageerror: " + str(e)))

    def rpc(route):
        name = route.request.url.rsplit("/rpc/", 1)[-1]
        try:
            body = json.loads(route.request.post_data or "{}")
        except Exception:
            body = {}
        calls.append((name, body))
        if name == "trial_login":
            data = {"ok": True, "token": "test-token-0003", "trial": True,
                    "student": {"id": "st-test", "name": body.get("p_name"), "login_id": "p12345678",
                                "grade": "", "class_name": ""}}
        elif name == "state_get":
            key = body.get("p_key") or ""
            if key == "settings":
                data = {"value": {"subject": "수학", "school": "부흥중", "parentPhone": "010-1111-2222"}}
            else:
                data = {"value": None}
        else:
            data = {"ok": True}
        route.fulfill(status=200, content_type="application/json", body=json.dumps(data))

    pg.route("**/rest/v1/rpc/*", rpc)

    pg.goto("http://127.0.0.1:%d/" % PORT)
    pg.wait_for_timeout(900)

    # ---------- 1. ⋯ 서랍에서 체험 등록으로 (2026-12-16 — 부가 기능은 ⋯ 한 곳에) ----------
    pg.click('[data-act="more"]')
    pg.wait_for_timeout(300)
    ok("⋯ 서랍에 체험 등록 링크", pg.eval_on_selector_all('[data-go="#/trial"]', "e=>e.length") >= 1)
    pg.eval_on_selector('[data-act="goto"][data-go="#/trial"]', "e=>e.click()")
    pg.wait_for_timeout(500)
    ok("체험 등록 화면", pg.is_visible("#trName") and pg.is_visible("#trSchool"))
    ok("학교 칸이 번호 칸 위", pg.evaluate("""() => {
      const s = document.getElementById('trSchool'), n = document.getElementById('trNum');
      if (!s || !n) return false;
      return s.getBoundingClientRect().bottom <= n.getBoundingClientRect().top + 2;
    }"""))
    ok("학교 placeholder", pg.get_attribute("#trSchool", "placeholder") == "학교 (예: 부흥중)")
    ok("처음엔 ① 학생", pg.inner_text("#tpStep").strip() == "① 학생")
    ok("버튼 잠김", pg.is_disabled("#trGo"))

    pg.fill("#trName", "박테스트")
    pg.fill("#trSchool", "해운대중학교")
    pg.fill("#trNum", "12345678")
    pg.wait_for_timeout(200)
    ok("② 엄마로 전환", pg.inner_text("#tpStep").strip() == "② 엄마")
    ok("엄마 단계 placeholder 바뀜", "엄마" in (pg.get_attribute("#trNum", "placeholder") or ""))
    ok("학생 번호 배지", pg.inner_text("#tpDoneNum").strip() == "010-1234-5678")
    ok("아직 잠김", pg.is_disabled("#trGo"))
    pg.fill("#trNum", "87654321")
    pg.wait_for_timeout(200)
    ok("엄마 번호까지 차면 열림", not pg.is_disabled("#trGo"))
    pg.screenshot(path=os.path.join(SHOTS, "hanja-01-trial-filled.png"))

    pg.click("#trGo")
    pg.wait_for_timeout(1400)

    tl = [c for c in calls if c[0] == "trial_login"]
    ok("trial_login 호출", len(tl) == 1, len(tl))
    if tl:
        b0 = tl[0][1]
        ok("이름", b0.get("p_name") == "박테스트", b0)
        ok("학생번호", b0.get("p_phone8") == "12345678", b0)
        ok("confirm", b0.get("p_confirm") is True, b0)
    puts = {c[1].get("p_key"): c[1].get("p_value") for c in calls if c[0] == "state_put"}
    own = puts.get("hanja:trialSettings") or {}
    ok("이 앱 설정에 학교('중학교' 줄임)", own.get("school") == "해운대중", own)
    ok("이 앱에 엄마 번호", own.get("parentPhone") == "010-8765-4321", own)
    ok("이 앱에 과목 한자", own.get("subject") == "한자", own)
    merged = puts.get("settings") or {}
    ok("수학 앱 설정에 '수학, 한자'", merged.get("subject") == "수학, 한자", merged)
    ok("수학 쪽 학교 유지", merged.get("school") == "부흥중", merged)

    pg.wait_for_timeout(400)
    ok("등록 후 홈으로", pg.is_visible("#welcomeCard") or pg.is_visible(".taxhome"))
    # 이 기기에 이름·학교가 남았다(다시 열면 채워져 있음)
    prof = pg.evaluate("() => { const s = window.HanjaStore.settings(); return { name: s.name, school: s.school }; }")
    ok("이 기기에 이름 저장", prof.get("name") == "박테스트", prof)
    ok("이 기기에 학교 저장", prof.get("school") == "해운대중", prof)
    pg.screenshot(path=os.path.join(SHOTS, "hanja-02-home-after-trial.png"))

    # 다시 열면 이름·학교가 채워져 있다
    pg.goto("http://127.0.0.1:%d/#/trial" % PORT)
    pg.wait_for_timeout(400)
    ok("다시 열면 이름 채워짐", pg.input_value("#trName") == "박테스트")
    ok("다시 열면 학교 채워짐", pg.input_value("#trSchool") == "해운대중")

    # ---------- 2. 인쇄 ----------
    pg.goto("http://127.0.0.1:%d/#/print" % PORT)
    pg.wait_for_timeout(700)
    ok("인쇄 화면", pg.is_visible(".printpage"))
    ok("인쇄 버튼", pg.is_visible("[data-act='doprint']"))
    tbl = pg.eval_on_selector_all(".printpage .ptable tr", "els => els.length")
    ok("단어장 줄이 그려짐", tbl > 50, tbl)
    ok("인쇄 때 화면 요소 숨김 규칙", pg.evaluate("""() => {
      for (const sh of document.styleSheets) {
        try { for (const r of sh.cssRules) {
          if (r.conditionText && r.conditionText.indexOf('print') >= 0 && r.cssText.indexOf('noprint') >= 0) return true;
        } } catch (e) {}
      }
      return false;
    }"""))
    pg.emulate_media(media="print")
    pg.wait_for_timeout(200)
    ok("인쇄 모드에서 인쇄 버튼 숨김", not pg.is_visible("[data-act='doprint']"))
    pg.pdf(path=os.path.join(SHOTS, "hanja-03-wordbook.pdf"), format="A4", print_background=True)
    pg.emulate_media(media="screen")

    ctx.close()
    b.close()

print()
if errors:
    print("페이지 오류:", errors)
ok("페이지 오류 없음", not errors)
print()
if fails:
    print("실패 %d: %s" % (len(fails), ", ".join(fails)))
    raise SystemExit(1)
print("전부 통과")
