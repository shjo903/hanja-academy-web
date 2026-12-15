# -*- coding: utf-8 -*-
"""3대 분류 화면 검사 — 폰(390×844)·태블릿(1180×820)에서 실제로 눌러 본다.

2026-12-08 원장님 전면 개편:
  · 홈 = 자연·인간·생활 × 31주제 × 1기본/2확장 · 2트랙(초등 입문 그림 / 심화)
  · 급수는 숨기지 않고 연회색, 2급은 '2급' 단추를 눌렀을 때만 생성, 원장님 핀은 항상
  · 한자어 마인드맵(단어 카드 → 뜻·낱자·특징), `=` 서랍, ✋ 손바닥, 인쇄, 글꼴 전환
"""
import functools
import os
import socketserver
import sys
import threading
import unittest
from urllib.parse import quote

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from harness import APP, SCREENS  # noqa: E402
import test_ui as T  # noqa: E402
from playwright.sync_api import sync_playwright  # noqa: E402

PORT = 8803
BASE = "http://127.0.0.1:%d/index.html" % PORT


class TaxUiTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        os.makedirs(SCREENS, exist_ok=True)
        handler = functools.partial(T._Quiet, directory=APP)
        socketserver.TCPServer.allow_reuse_address = True
        cls.httpd = socketserver.TCPServer(("127.0.0.1", PORT), handler)
        threading.Thread(target=cls.httpd.serve_forever, daemon=True).start()
        cls.pw = sync_playwright().start()
        env = dict(os.environ)
        libs = T.find_libs()
        if libs:
            env["LD_LIBRARY_PATH"] = libs
        kw = {"args": ["--no-sandbox", "--disable-dev-shm-usage", "--disable-gpu"], "env": env}
        chrome = T.find_chrome()
        if chrome:
            kw["executable_path"] = chrome
        cls.browser = cls.pw.chromium.launch(**kw)

    @classmethod
    def tearDownClass(cls):
        cls.browser.close()
        cls.pw.stop()
        cls.httpd.shutdown()

    def setUp(self):
        self.contexts = []

    def tearDown(self):
        for c in self.contexts:
            try:
                c.close()
            except Exception:
                pass
        self.contexts = []

    def page(self, w=390, h=844, ua=None):
        kw = {"viewport": {"width": w, "height": h}, "device_scale_factor": 2}
        if ua:
            kw["user_agent"] = ua
        ctx = self.browser.new_context(**kw)
        self.contexts.append(ctx)
        pg = ctx.new_page()
        self.errors = []
        pg.on("pageerror", lambda e: self.errors.append(str(e)))
        return pg

    def open(self, pg, hash_path=""):
        pg.goto(BASE + hash_path, wait_until="networkidle")
        pg.wait_for_timeout(350)
        self.assertEqual(self.errors, [])
        return pg

    # ---------- 홈 ----------
    def test_home_three_groups(self):
        pg = self.page()
        self.open(pg, "#/tax")
        self.assertIn("한자끝판왕", pg.title())
        # 2026-12-16 세븐 파스텔 머리 — 42px 둥근 단추라 44px 보다 조금 높다
        self.assertTrue(44 <= pg.eval_on_selector(".top", "el=>Math.round(el.getBoundingClientRect().height)") <= 68)
        self.assertEqual(pg.eval_on_selector_all(".gt", "e=>e.length"), 3, "대분류 자연·인간·생활")
        labels = pg.eval_on_selector_all(".gt", "e=>e.map(x=>x.innerText.replace(/\\n/g,' '))")
        self.assertTrue(labels[0].startswith("🌿") and "자연" in labels[0], labels)
        self.assertIn("인간", labels[1])
        self.assertIn("생활", labels[2])
        self.assertGreaterEqual(pg.eval_on_selector_all(".thsec", "e=>e.length"), 11, "주제별 묶음")
        self.assertGreaterEqual(pg.eval_on_selector_all(".hz", "e=>e.length"), 150)
        self.assertLessEqual(pg.evaluate("document.documentElement.scrollWidth"), 391, "가로 넘침 없음")
        pg.screenshot(path=os.path.join(SCREENS, "tax_home_phone.png"))

    def test_theme_order_nature(self):
        pg = self.page()
        self.open(pg, "#/tax")
        themes = pg.eval_on_selector_all(".thsec", "e=>e.map(x=>x.getAttribute('data-theme'))")
        self.assertEqual(themes[0], "sky")
        self.assertEqual(themes[-1], "number", "자연 맨 끝에 수(數)")
        self.assertLess(themes.index("fire"), themes.index("water"))
        self.assertLess(themes.index("water"), themes.index("plant"))
        self.assertLess(themes.index("plant"), themes.index("mineral"))
        self.assertLess(themes.index("mineral"), themes.index("earth"))

    def test_calendar_strip(self):
        pg = self.page()
        self.open(pg, "#/tax")
        got = pg.eval_on_selector_all(".calrow .calc b", "e=>e.map(x=>x.textContent)")
        self.assertEqual(got[:7], list("日月火水木金土"), got)
        self.assertEqual(got[7:], ["山", "川", "雨"])

    def test_all_31_themes_visit(self):
        pg = self.page()
        self.open(pg, "#/tax")
        seen = []
        for label, first in (("인간", "사람"), ("생활", "실과 옷")):
            pg.click('.gt:has-text("%s")' % label)
            pg.wait_for_timeout(300)
            heads = pg.eval_on_selector_all(".thhead b", "e=>e.map(x=>x.textContent)")
            self.assertIn(first, heads, heads)
            seen += heads
        pg.click('.gt:has-text("자연")')
        pg.wait_for_timeout(300)
        seen += pg.eval_on_selector_all(".thhead b", "e=>e.map(x=>x.textContent)")
        self.assertGreaterEqual(len(seen), 32, "31주제 + 수(數)")

    def test_sub_split(self):
        pg = self.page()
        self.open(pg, "#/tax")
        pg.click('[data-act="sub"][data-v="1"]')
        pg.wait_for_timeout(300)
        subs = set(pg.eval_on_selector_all(".hz", "e=>e.map(x=>x.getAttribute('data-s'))"))
        self.assertEqual(subs, {"1"}, "1 기본")
        pg.click('[data-act="sub"][data-v="2"]')
        pg.wait_for_timeout(300)
        subs = set(pg.eval_on_selector_all(".hz", "e=>e.map(x=>x.getAttribute('data-s'))"))
        self.assertEqual(subs, {"2"}, "2 확장")

    def test_grade_dims_not_hides(self):
        pg = self.page()
        self.open(pg, "#/tax")
        total = pg.eval_on_selector_all(".hz", "e=>e.length")
        pg.click('[data-act="grade"][data-v="8"]')
        pg.wait_for_timeout(300)
        self.assertEqual(pg.eval_on_selector_all(".hz", "e=>e.length"), total, "급수를 골라도 숨기지 않는다")
        dim = pg.eval_on_selector_all(".hz.dim", "e=>e.length")
        self.assertGreater(dim, total // 2, "8급 밖은 연회색")
        self.assertIn("8급", pg.eval_on_selector(".fchip.on", "e=>e.innerText"))
        pg.screenshot(path=os.path.join(SCREENS, "tax_grade8_phone.png"))

    def test_grade2_hidden_then_created(self):
        pg = self.page()
        self.open(pg, "#/tax")
        n0 = pg.eval_on_selector_all(".hz", "e=>e.length")
        self.assertEqual(pg.eval_on_selector_all(".hz.two", "e=>e.length"), 0, "2급은 평소 숨김")
        self.assertEqual(pg.eval_on_selector_all(".fchip.two", "e=>e.length"), 1, "2급 단추는 보인다")
        pg.click('[data-act="show2"]')
        pg.wait_for_timeout(400)
        n1 = pg.eval_on_selector_all(".hz", "e=>e.length")
        self.assertGreater(n1, n0, "2급 단추를 누르면 생성")
        self.assertGreater(pg.eval_on_selector_all(".hz.two", "e=>e.length"), 50)
        self.assertIn("on", pg.eval_on_selector(".fchip.two", "e=>e.className"))
        pg.screenshot(path=os.path.join(SCREENS, "tax_grade2_phone.png"))

    def test_boss_pin_always(self):
        pg = self.page()
        self.open(pg, "#/pins")
        self.assertGreaterEqual(pg.eval_on_selector_all(".pinc", "e=>e.length"), 50)
        pg.click(".pinc")
        pg.wait_for_timeout(300)
        self.assertIn("on", pg.eval_on_selector(".pinc", "e=>e.className"))
        pg.screenshot(path=os.path.join(SCREENS, "tax_pins_phone.png"))
        pg.goto(BASE + "#/tax", wait_until="networkidle")
        pg.wait_for_timeout(350)
        self.assertEqual(pg.eval_on_selector_all(".hz .pin", "e=>e.length"), 1, "핀 꽂은 2급은 늘 보인다")

    # ---------- 초등 입문 트랙 ----------
    def test_kid_track_illustrated(self):
        pg = self.page()
        self.open(pg, "#/kid")
        pg.click('[data-act="track"][data-v="kid"]')
        pg.wait_for_timeout(400)
        self.assertGreaterEqual(pg.eval_on_selector_all(".kz", "e=>e.length"), 55, "그림 글자")
        self.assertEqual(pg.eval_on_selector_all(".kz .kpic svg", "e=>e.length"),
                         pg.eval_on_selector_all(".kz", "e=>e.length"), "모든 카드에 그림")
        self.assertGreaterEqual(pg.eval_on_selector_all(".kz .kpic .scene", "e=>e.length"), 30, "컬러 그림")
        pg.screenshot(path=os.path.join(SCREENS, "tax_kid_phone.png"))
        pg.click(".kz")
        pg.wait_for_timeout(400)
        self.assertIn("#/char/", pg.url)

    # ---------- 글자 상세 · 한자어 마인드맵 ----------
    def test_word_mindmap_click_detail(self):
        pg = self.page()
        self.open(pg, "#/char/" + quote("醉"))
        self.assertGreaterEqual(pg.eval_on_selector_all(".wmap .wnode", "e=>e.length"), 4, "한자어 마인드맵")
        self.assertEqual(pg.eval_on_selector(".wmap .wcenterz", "e=>e.textContent"), "醉")
        words = pg.eval_on_selector_all(".wmap .wnode text", "e=>e.map(x=>x.textContent)")
        self.assertIn("滿醉", words, words)
        self.assertEqual(pg.eval_on_selector_all("#wdetail", "e=>e.length"), 0)
        pg.click('.wnode[data-w="滿醉"]')
        pg.wait_for_timeout(300)
        detail = pg.eval_on_selector("#wdetail", "e=>e.innerText")
        self.assertIn("만취", detail)
        self.assertIn("만", detail)
        self.assertGreaterEqual(pg.eval_on_selector_all("#wdetail .wpart", "e=>e.length"), 2)
        pg.screenshot(path=os.path.join(SCREENS, "tax_word_mindmap_phone.png"))

    def test_char_theme_badge(self):
        pg = self.page()
        self.open(pg, "#/char/" + quote("日"))
        head = pg.eval_on_selector(".whead2", "e=>e.innerText")
        self.assertIn("천체", head)
        self.assertIn("8급", head)
        self.assertEqual(pg.eval_on_selector_all(".chead .tags, .chead .chip", "e=>e.length"), 0,
                         "글자 머리는 심플하게 — 칩 없음")

    # ---------- 서랍 · 글꼴 ----------
    def test_drawer_and_font_toggle(self):
        pg = self.page()
        self.open(pg, "#/tax")
        pg.click('[data-act="drawer"]')
        pg.wait_for_timeout(350)
        self.assertIn("on", pg.eval_on_selector("#drawer", "e=>e.className"))
        for word in ("학습 트랙", "급수", "학습 도구", "글자 보기", "인쇄", "원장님 전용"):
            self.assertIn(word, pg.eval_on_selector("#drawer", "e=>e.innerText"))
        pg.click('[data-act="font"][data-v="gothic"]')
        pg.wait_for_timeout(350)
        self.assertIn("gothic", pg.evaluate("document.body.className"))
        fam = pg.evaluate("getComputedStyle(document.querySelector('.hz .hc')).fontFamily")
        self.assertNotIn("HanjaBrush", fam, "고딕으로 바꾸면 한자도 고딕")
        pg.click('[data-act="drawer"]')
        pg.wait_for_timeout(300)
        pg.click('[data-act="font"][data-v="serif"]')
        pg.wait_for_timeout(300)
        self.assertNotIn("gothic", pg.evaluate("document.body.className"))
        self.assertIn("HanjaBrush", pg.evaluate("getComputedStyle(document.querySelector('.hz .hc')).fontFamily"))
        self.assertTrue(pg.evaluate("document.fonts.check('30px HanjaBrush')"))

    def test_hand_sheet(self):
        pg = self.page()
        self.open(pg, "#/tax")
        pg.click('[data-act="qmore"], [data-act="more"]')   # 2026-12-16 — ✋ 는 머리의 ⋯ 서랍 안에 있다
        pg.wait_for_timeout(300)
        pg.click('#drawer [data-act="hand"]')
        pg.wait_for_timeout(300)
        self.assertEqual(pg.eval_on_selector_all(".hitem", "e=>e.length"), 3, "손바닥 호출")
        pg.click(".hitem")
        pg.wait_for_timeout(300)
        self.assertIn("on", pg.eval_on_selector("#toast", "e=>e.className"))

    # ---------- 인쇄 ----------
    def test_print_sheet(self):
        pg = self.page()
        self.open(pg, "#/print")
        self.assertGreaterEqual(pg.eval_on_selector_all(".ptable tr", "e=>e.length"), 100)
        pg.emulate_media(media="print")
        pg.wait_for_timeout(150)
        self.assertEqual(pg.eval_on_selector(".top", "e=>getComputedStyle(e).display"), "none", "인쇄엔 머리 숨김")
        self.assertEqual(pg.eval_on_selector(".noprint", "e=>getComputedStyle(e).display"), "none")
        pg.emulate_media(media="screen")

    # ---------- 카톡 인앱 TTS 폴백 ----------
    def test_tts_audio_fallback_inapp(self):
        pg = self.page(ua="Mozilla/5.0 (iPhone) AppleWebKit/605.1.15 Mobile/15E148 KAKAOTALK 10.4.2")
        pg.add_init_script("""
          window.__played = [];
          window.speechSynthesis = undefined;
          window.Audio = function(){ var self=this; this.play=function(){ window.__played.push(this.src); return Promise.resolve(); };
            this.pause=function(){}; Object.defineProperty(this,'src',{set:function(v){this._s=v;},get:function(){return this._s||'';}}); };
        """)
        self.open(pg, "#/char/" + quote("日"))
        pg.click(".chead .spk.zh")
        pg.wait_for_timeout(400)
        played = pg.evaluate("window.__played")
        self.assertTrue(played, "인앱에서는 <audio> 로 재생")
        self.assertIn("api/tts", played[0])
        self.assertIn("lang=zh-CN", played[0])
        body = pg.inner_text("body")
        self.assertNotIn("이 브라우저에서는 소리를 낼 수 없어요", body, "인앱에서 막힘 안내만 띄우지 않는다")

    def test_tts_proxy_code(self):
        """Vercel `/api/tts` 프록시가 있는지(인앱 소리의 실제 경로)."""
        p = os.path.join(APP, "api", "tts.js")
        self.assertTrue(os.path.exists(p))
        src = open(p, encoding="utf-8").read()
        self.assertIn("translate_tts", src)
        self.assertIn("audio/mpeg", src)

    # ---------- 태블릿 ----------
    def test_tablet_home(self):
        pg = self.page(1180, 820)
        self.open(pg)
        self.assertLessEqual(pg.evaluate("document.documentElement.scrollWidth"), 1181)
        pg.screenshot(path=os.path.join(SCREENS, "tax_home_tablet.png"), full_page=False)


if __name__ == "__main__":
    unittest.main(verbosity=2)
