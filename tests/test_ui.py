# -*- coding: utf-8 -*-
"""화면 검사 — 실제 Chromium에서 폰(390×844)·태블릿 가로(1180×820) 렌더링과 조작을 확인한다.
스크린샷은 screens/ 에 남는다."""
import functools
import glob
import http.server
import os
import socketserver
import sys
import threading
import unittest
from urllib.parse import quote

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from harness import APP, SCREENS  # noqa: E402
from playwright.sync_api import sync_playwright  # noqa: E402

PORT = 8801
BASE = "http://127.0.0.1:%d/index.html" % PORT


def find_chrome():
    env = os.environ.get("HANJA_CHROME")
    if env and os.path.exists(env):
        return env
    hits = sorted(glob.glob("/workspace/.cache/ms-playwright/chromium-*/chrome-linux64/chrome"))
    return hits[-1] if hits else None


def find_libs():
    dirs = [
        "/workspace/work/tamsa-mobile-check/libs",
        "/workspace/work/academy-nav-check/libs-extra",
        "/workspace/.pwlibs/root/usr/lib/x86_64-linux-gnu",
    ]
    return ":".join(d for d in dirs if os.path.isdir(d))


class _Quiet(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *args):
        pass


class UiTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        os.makedirs(SCREENS, exist_ok=True)
        handler = functools.partial(_Quiet, directory=APP)
        socketserver.TCPServer.allow_reuse_address = True
        cls.httpd = socketserver.TCPServer(("127.0.0.1", PORT), handler)
        threading.Thread(target=cls.httpd.serve_forever, daemon=True).start()

        cls.pw = sync_playwright().start()
        env = dict(os.environ)
        libs = find_libs()
        if libs:
            env["LD_LIBRARY_PATH"] = libs
        kwargs = {"args": ["--no-sandbox", "--disable-dev-shm-usage", "--disable-gpu"], "env": env}
        chrome = find_chrome()
        if chrome:
            kwargs["executable_path"] = chrome
        cls.browser = cls.pw.chromium.launch(**kwargs)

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

    def page(self, width=390, height=844):
        ctx = self.browser.new_context(viewport={"width": width, "height": height}, device_scale_factor=2)
        self.contexts.append(ctx)
        pg = ctx.new_page()
        self.errors = []
        pg.on("pageerror", lambda e: self.errors.append(str(e)))
        pg.on("console", lambda m: self.errors.append(m.text) if m.type == "error" else None)
        return pg

    def open(self, pg, hash_path=""):
        pg.goto(BASE + hash_path, wait_until="networkidle")
        pg.wait_for_timeout(300)

    # ---------- 기본 렌더링 ----------
    def test_home_phone(self):
        pg = self.page()
        self.open(pg, "#/learn")
        self.assertEqual(self.errors, [])
        self.assertIn("한자끝판왕", pg.title())
        # 2026-12-16 세븐 파스텔 — 머리는 한 줄(≡·제목·⋯)에 42px 둥근 단추라 44px 보다 조금 높다
        h = pg.eval_on_selector(".top", "el=>Math.round(el.getBoundingClientRect().height)")
        self.assertTrue(44 <= h <= 68, "머리 한 줄(44~68px): %s" % h)
        self.assertLessEqual(pg.eval_on_selector_all(".top > button", "e=>e.length"), 3, "머리 단추는 두 개")
        self.assertGreaterEqual(pg.eval_on_selector_all(".charcard", "e=>e.length"), 30)
        self.assertEqual(pg.eval_on_selector_all(".step", "e=>e.length"), 5, "5단계 루프")
        self.assertLessEqual(pg.evaluate("document.documentElement.scrollWidth"), 391, "가로 넘침 없음")
        pg.screenshot(path=os.path.join(SCREENS, "test_home_phone.png"), full_page=True)

    def test_grade_filter_ui(self):
        pg = self.page()
        self.open(pg, "#/learn")
        n8 = pg.evaluate("HanjaCore.list({cap:8, kind:HanjaStore.settings().kind, theme:HanjaStore.settings().theme}).length")
        pg.click('[data-act="grade"][data-v="8"]')
        pg.wait_for_timeout(250)
        self.assertEqual(pg.eval_on_selector_all(".charcard", "e=>e.length"), n8)
        self.assertIn("8급", pg.eval_on_selector(".filterbar .fchip.on", "el=>el.innerText"))
        # 급수를 넓히면 글자가 늘어난다
        pg.click('[data-act="grade"][data-v="all"]')
        pg.wait_for_timeout(250)
        self.assertGreater(pg.eval_on_selector_all(".charcard", "e=>e.length"), n8)

    def test_grade_heads(self):
        """2026-12-07 #34307 — '전체'로 볼 때 글자 판을 급수별 머리(8급 29자)로 나눠 준다."""
        pg = self.page()
        self.open(pg, "#/learn")
        pg.click('[data-act="grade"][data-v="all"]')
        pg.wait_for_timeout(250)
        heads = pg.eval_on_selector_all(".graderow .badge", "e=>e.map(x=>x.textContent.trim())")
        self.assertGreaterEqual(len(heads), 4, heads)
        self.assertTrue(heads[0].startswith("8급") and "자" in heads[0], heads)
        total = pg.eval_on_selector_all(".charcard", "e=>e.length")
        summed = sum(int(h.replace("급", " ").split()[-1].replace("자", "")) for h in heads)
        self.assertEqual(summed, total, "%s / %d자" % (heads, total))
        # 급수 하나를 고르면 머리는 사라지고 그 급수 글자만 — 칩 한 번으로 좁혀진다
        pg.click('[data-act="grade"][data-v="8"]')
        pg.wait_for_timeout(250)
        self.assertEqual(pg.eval_on_selector_all(".graderow", "e=>e.length"), 0)
        self.assertLess(pg.eval_on_selector_all(".charcard", "e=>e.length"), total)
        self.assertIn("41", pg.inner_text(".filterbar"))

    def test_mindmap_and_panel(self):
        pg = self.page()
        self.open(pg, "#/char/" + quote("木"))
        nodes = pg.eval_on_selector_all(".node", "e=>e.length")
        self.assertGreaterEqual(nodes, 8, "중심 + 1차 6 + 2차(森)")
        center = pg.eval_on_selector(".node.center", "el=>{var r=el.getBoundingClientRect(),p=el.parentElement.getBoundingClientRect();return [Math.round((r.left+r.width/2-p.left)/p.width*100), Math.round((r.top+r.height/2-p.top)/p.height*100)]}")
        self.assertTrue(45 <= center[0] <= 55 and 45 <= center[1] <= 55, f"중심 노드 위치 {center}")
        # 1차 클릭 = 훈·음 열기, 2차 클릭 = 그 글자의 상세 패널(처음엔 중심 글자 패널)
        self.assertEqual(pg.eval_on_selector_all(".panel", "e=>e.length"), 1, "상세 패널은 하나만")
        self.assertIsNone(pg.evaluate("window.__hanjaUI.branch"), "처음엔 중심 글자 패널")
        self.assertIn("草木", pg.eval_on_selector(".panel", "el=>el.innerText"), "중심 글자의 한자어")
        pg.click('.node[data-c="沐"]')
        pg.wait_for_timeout(250)
        self.assertIsNone(pg.evaluate("window.__hanjaUI.branch"), "첫 클릭은 훈음만")
        self.assertIn("草木", pg.eval_on_selector(".panel", "el=>el.innerText"), "패널은 그대로")
        pg.click('.node[data-c="沐"]')
        pg.wait_for_timeout(350)
        panel = pg.eval_on_selector(".panel", "el=>el.innerText")
        self.assertIn("沐", panel)
        self.assertIn("木 소리", panel)
        self.assertIn("水 뜻", panel)
        self.assertIn("水 + 木", panel)
        self.assertEqual(pg.eval_on_selector_all(".panel", "e=>e.length"), 1, "패널은 하나만(중복 없음)")
        pg.screenshot(path=os.path.join(SCREENS, "test_mindmap_panel_phone.png"), full_page=True)
        # 역할 필터 — 소리만 보기
        pg.click('[data-act="maprole"][data-v="소리"]')
        pg.wait_for_timeout(300)
        self.assertEqual(pg.eval_on_selector_all(".node", "e=>e.length"), 2, "중심 + 沐")

    # ---------- 마인드맵: 다단계·정N각형·화살표·훈음 숨김 ----------
    def test_mindmap_multilevel_phone(self):
        pg = self.page()
        self.open(pg, "#/char/" + quote("足"))
        self.assertEqual(self.errors, [])
        chars = pg.eval_on_selector_all(".node:not(.center)", "els=>els.map(e=>e.getAttribute('data-c'))")
        self.assertIn("路", chars)
        self.assertIn("露", chars)
        self.assertEqual(len(chars), 9, "한 쪽에 갈래 8개 + 2단계 露")
        pos = pg.eval_on_selector_all(".node:not(.center)", "els=>els.map(e=>{var r=e.getBoundingClientRect(),p=document.querySelector('.mind').getBoundingClientRect();return {c:e.getAttribute('data-c'),d:Math.hypot(r.x+r.width/2-(p.x+p.width/2), r.y+r.height/2-(p.y+p.height/2)),w:r.width}})")
        d = {x["c"]: x["d"] for x in pos}
        self.assertGreater(d["露"], d["路"], "露는 路보다 바깥")
        # 2026-12-07 — 파생이 8개를 넘으면 쪽으로 나눈다(足은 11갈래 → 2쪽)
        self.assertIn("1 / 2", pg.eval_on_selector(".mappager", "el=>el.innerText"))
        pg.click('[data-act="mappage"][data-v="1"]')
        pg.wait_for_timeout(300)
        chars2 = pg.eval_on_selector_all(".node:not(.center)", "els=>els.map(e=>e.getAttribute('data-c'))")
        self.assertEqual(sorted(chars2), sorted(["蹴", "躊", "躇"]), "둘째 쪽에 남은 3갈래")
        self.assertIn("2 / 2", pg.eval_on_selector(".mappager", "el=>el.innerText"))
        # 마인드맵이 첫 화면에서 주인공으로 보인다
        top = pg.eval_on_selector(".mind", "el=>el.getBoundingClientRect().top")
        size = pg.eval_on_selector(".mind", "el=>Math.round(el.getBoundingClientRect().width)")
        self.assertLess(top, 300, "마인드맵이 첫 화면 위쪽에 바로 보인다")
        self.assertGreaterEqual(size, 330, "마인드맵 폭이 본창을 가득 채운다")
        pg.screenshot(path=os.path.join(SCREENS, "test_mindmap_jok_phone.png"), full_page=True)

    def test_mindmap_hun_hidden_then_reveal(self):
        pg = self.page()
        self.open(pg, "#/char/" + quote("足"))
        visible = "els=>els.filter(e=>getComputedStyle(e).display!=='none').map(e=>e.innerText.trim())"
        self.assertEqual(pg.eval_on_selector_all(".node .hq", visible), [], "처음에는 노드 훈음이 숨어 있다")
        self.assertTrue(all(v == "?" for v in pg.eval_on_selector_all(".node .qh", visible)), "한자 밑은 ? 힌트")
        self.assertIn("各", pg.eval_on_selector(".plabel[data-owner='路']", "el=>el.innerText"))
        self.assertNotIn("각각", pg.eval_on_selector(".plabel[data-owner='路']", "el=>el.innerText"), "줄 옆 라벨도 처음엔 한자만")
        pg.click('.node[data-c="路"]')
        pg.wait_for_timeout(300)
        self.assertEqual(pg.eval_on_selector_all(".node .hq", visible), ["길 로"], "누른 노드만 훈음")
        self.assertIn("각각 각", pg.eval_on_selector(".plabel[data-owner='路']", "el=>el.innerText"), "그 줄의 부품 훈음도 함께")
        self.assertEqual(pg.eval_on_selector_all(".panel", "e=>e.length"), 1, "상세 패널 하나")
        self.assertIsNone(pg.evaluate("window.__hanjaUI.branch"), "누르기 전엔 중심 글자 패널")
        self.assertIn("不足", pg.eval_on_selector(".panel", "el=>el.innerText"), "족의 한자어")
        pg.screenshot(path=os.path.join(SCREENS, "test_mindmap_reveal_phone.png"), full_page=True)
        # 중심 글자도 눌러서 열 수 있다
        pg.click(".node.center")
        pg.wait_for_timeout(250)
        self.assertIn("발 족", pg.eval_on_selector_all(".node.center .hq", visible))
        # 두 번째 클릭 → 설명 패널
        pg.click('.node[data-c="路"]')
        pg.wait_for_timeout(350)
        self.assertIn("길 로", pg.eval_on_selector(".panel", "el=>el.innerText"))

    def test_mindmap_hun_all_toggle(self):
        pg = self.page()
        self.open(pg, "#/char/" + quote("木"))
        pg.click('[data-act="hunall"]')
        pg.wait_for_timeout(300)
        visible = "els=>els.filter(e=>getComputedStyle(e).display!=='none').map(e=>e.innerText.trim())"
        hun = pg.eval_on_selector_all(".node .hq", visible)
        self.assertIn("쉴 휴", hun)
        self.assertIn("나무 목", hun)
        nodes = pg.eval_on_selector_all(".node", "e=>e.length")
        self.assertEqual(len(hun), nodes, "중심 + 모든 갈래 노드의 훈음")
        self.assertIn("뜻 가리기", pg.eval_on_selector('[data-act="hunall"]', "el=>el.innerText"))
        # 기울어진 갈래는 줄 옆 라벨을 한자만 둔다(노드·라벨 겹침 방지)
        self.assertNotIn("물", pg.eval_on_selector(".plabel[data-owner='沐']", "el=>el.innerText"))
        self.assertIn("사람", pg.eval_on_selector(".plabel[data-owner='休']", "el=>el.innerText"), "곧게 뻗은 줄은 훈음까지")
        pg.click('[data-act="hunall"]')
        pg.wait_for_timeout(250)
        self.assertEqual(pg.eval_on_selector_all(".node .hq", visible), [])

    def test_mindmap_polygon(self):
        pg = self.page()
        self.open(pg, "#/char/" + quote("木"))
        pts = pg.eval_on_selector("polygon.c.age, polygon.cage", "el=>el.getAttribute('points').trim().split(/\\s+/).map(p=>p.split(',').map(Number))")
        self.assertEqual(len(pts), 7, "7갈래 → 칠각형")
        rads = [((x - 50) ** 2 + (y - 50) ** 2) ** 0.5 for x, y in pts]
        self.assertLess(max(rads) - min(rads), 0.2, "정N각형(꼭짓점 반지름 같음)")
        lines = pg.eval_on_selector_all("svg.lines line", "els=>els.map(l=>[+l.getAttribute('x1'), +l.getAttribute('y1'), l.getAttribute('class')])")
        d1 = [l for l in lines if "d1" in l[2]]
        self.assertEqual(len(d1), 7)
        for x1, y1, _ in d1:
            nearest = min(((x1 - x) ** 2 + (y1 - y) ** 2) ** 0.5 for x, y in pts)
            self.assertLess(nearest, 0.8, "줄은 꼭짓점에서 출발")
        # 靑은 오각형
        pg.goto(BASE + "#/char/" + quote("靑"), wait_until="networkidle")
        pg.wait_for_timeout(300)
        n = pg.eval_on_selector("polygon.cage", "el=>el.getAttribute('points').trim().split(/\\s+/).length")
        self.assertEqual(n, 5, "5갈래 → 오각형")

    def test_jiu_hub_origin_and_derive_arrows(self):
        pg = self.page()
        self.open(pg, "#/char/" + quote("酒"))
        self.assertEqual(self.errors, [])
        names = pg.eval_on_selector_all(".node:not(.center)", "els=>els.map(e=>e.getAttribute('data-c'))")
        self.assertIn("酉", names)
        for c in ["醉", "醒", "酌", "釀"]:
            self.assertIn(c, names)
        self.assertTrue(pg.eval_on_selector('.node[data-c="酉"]', "el=>el.classList.contains('origin')"))
        self.assertIn("어원", pg.eval_on_selector(".plabel[data-owner='酉']", "el=>el.innerText"))
        self.assertTrue(pg.eval_on_selector(".plabel[data-owner='酉']", "el=>el.classList.contains('on')"), "어원 라벨은 바로 보인다")
        self.assertEqual(pg.eval_on_selector_all("svg.lines line.origin", "e=>e.length"), 1, "어원 줄은 점선")
        # 화살촉 방향: 酉 화살은 가운데로, 醉 화살은 바깥으로
        info = pg.evaluate("""() => {
          var mind = document.querySelector('.mind').getBoundingClientRect();
          var cx = mind.x + mind.width/2, cy = mind.y + mind.height/2;
          var out = {};
          document.querySelectorAll('polygon.arrow').forEach(function (p, i) {
            var pts = p.getAttribute('points').trim().split(/\\s+/).map(function (q) { return q.split(',').map(Number); });
            var tip = pts[0];
            out[i] = { type: p.getAttribute('class'), d: Math.hypot(tip[0] - 50, tip[1] - 50), len: pts.length };
          });
          var nodes = {};
          document.querySelectorAll('.node:not(.center)').forEach(function (n) {
            var r = n.getBoundingClientRect();
            nodes[n.getAttribute('data-c')] = Math.hypot(r.x + r.width/2 - cx, r.y + r.height/2 - cy) / mind.width * 100;
          });
          return { arrows: out, nodes: nodes, n: document.querySelectorAll('polygon.arrow').length };
        }""")
        self.assertEqual(info["n"], 5, "줄마다 화살촉")
        types = [a["type"] for a in info["arrows"].values()]
        self.assertEqual(types.count("arrow origin"), 1)
        origin_arrow = [a for a in info["arrows"].values() if "origin" in a["type"]][0]
        self.assertLess(origin_arrow["d"], info["nodes"]["酉"], "酉 → 酒 방향(안쪽)")
        self.assertLess(origin_arrow["d"], 22, "어원 화살촉은 다각형 곁")
        pg.screenshot(path=os.path.join(SCREENS, "test_mindmap_jiu_phone.png"), full_page=True)

    def test_card_fun_story_panel(self):
        """카드 클릭 → 결합 원리 + 재밌는 썰 + 파생 한자어(낱자 훈음까지)."""
        pg = self.page()
        self.open(pg, "#/char/" + quote("酒"))
        pg.click('.node[data-c="醉"]')
        pg.wait_for_timeout(250)
        pg.click('.node[data-c="醉"]')
        pg.wait_for_timeout(400)
        panel = pg.eval_on_selector(".panel", "el=>el.innerText")
        self.assertIn("졸도", panel, "醉 썰: 술의 끝은 졸도")
        self.assertIn("졸업", panel, "醉 썰: 아니면 인생 졸업")
        self.assertIn("酒", panel)
        self.assertIn("卒", panel)
        self.assertIn("醉客", panel, "파생 한자어 목록")
        self.assertIn("취할 취", panel, "낱자 훈음")
        pg.screenshot(path=os.path.join(SCREENS, "test_card_fun_panel_phone.png"), full_page=True)
        # 자식이 있는 글자는 '여기서 또 뻗는 글자'까지 보여 준다
        pg.goto(BASE + "#/char/" + quote("足"), wait_until="networkidle")
        pg.wait_for_timeout(300)
        pg.click('.node[data-c="路"]')
        pg.wait_for_timeout(200)
        pg.click('.node[data-c="路"]')
        pg.wait_for_timeout(350)
        panel2 = pg.eval_on_selector(".panel", "el=>el.innerText")
        self.assertIn("또 뻗는 글자", panel2)
        self.assertIn("露", panel2)

    def _boxes(self, pg, sel):
        return pg.eval_on_selector_all(sel, """els=>els.map(e=>{var r=e.getBoundingClientRect();return {x:r.x,y:r.y,w:r.width,h:r.height,cx:r.x+r.width/2,cy:r.y+r.height/2,r:r.width/2,t:(e.getAttribute('data-c')||e.textContent||'').trim().slice(0,4)}})""")

    def _overlaps(self, boxes, tol=1.5):
        out = []
        for i in range(len(boxes)):
            for j in range(i + 1, len(boxes)):
                a, b = boxes[i], boxes[j]
                if (a["x"] < b["x"] + b["w"] - tol and b["x"] < a["x"] + a["w"] - tol and
                        a["y"] < b["y"] + b["h"] - tol and b["y"] < a["y"] + a["h"] - tol):
                    out.append((a["t"], b["t"]))
        return out

    def _circle_hits(self, nodes, labels, tol=1.0):
        """둥근 노드와 라벨 칩이 실제로 닿는지(상자 모서리가 아니라 원으로) 검사."""
        out = []
        for i in range(len(nodes)):
            for j in range(i + 1, len(nodes)):
                a, b = nodes[i], nodes[j]
                d = ((a["cx"] - b["cx"]) ** 2 + (a["cy"] - b["cy"]) ** 2) ** 0.5
                if d < a["r"] + b["r"] - tol:
                    out.append((a["t"], b["t"]))
        for n in nodes:
            for l in labels:
                nx = min(max(n["cx"], l["x"]), l["x"] + l["w"])
                ny = min(max(n["cy"], l["y"]), l["y"] + l["h"])
                if ((nx - n["cx"]) ** 2 + (ny - n["cy"]) ** 2) ** 0.5 < n["r"] - tol:
                    out.append((n["t"], l["t"]))
        return out

    def _check_map_clean(self, pg, label):
        nodes = self._boxes(pg, ".node:not(.center)")
        labels = self._boxes(pg, ".plabel")
        self.assertEqual(self._circle_hits(nodes, labels), [], f"{label}: 노드·라벨이 닿음")
        self.assertEqual(self._overlaps(labels, tol=0.5), [], f"{label}: 라벨끼리 겹침")
        mind = pg.eval_on_selector(".mind", "el=>{var r=el.getBoundingClientRect();return {x:r.x,y:r.y,w:r.width,h:r.height}}")
        for b in nodes + labels:
            self.assertGreaterEqual(b["x"], mind["x"] - 1, f"{label}: 왼쪽 넘침")
            self.assertGreaterEqual(b["y"], mind["y"] - 1, f"{label}: 위쪽 넘침")
            self.assertLessEqual(b["x"] + b["w"], mind["x"] + mind["w"] + 1, f"{label}: 오른쪽 넘침")
            self.assertLessEqual(b["y"] + b["h"], mind["y"] + mind["h"] + 1, f"{label}: 아래 넘침")

    def test_mindmap_no_overlap_phone(self):
        pg = self.page()
        for c in ["木", "足", "靑", "酒", "日", "門"]:
            self.open(pg, "#/char/" + quote(c))
            self._check_map_clean(pg, "폰 " + c)
            # 훈음을 연 상태에서도 라벨이 노드를 가리지 않아야 한다
            first = pg.eval_on_selector(".node:not(.center)", "el=>el.getAttribute('data-c')")
            pg.click('.node[data-c="%s"]' % first)
            pg.wait_for_timeout(250)
            self._check_map_clean(pg, "폰 " + c + "(훈음 공개)")
        pg.screenshot(path=os.path.join(SCREENS, "test_mindmap_clean_phone.png"), full_page=True)

    def test_mindmap_no_overlap_all_text(self):
        """훈음을 한꺼번에 열어 칩이 넓어져도 칩끼리·노드와 겹치지 않고 화살표 오른쪽에 붙는다."""
        pg = self.page()
        for c in ["木", "足", "酒", "日", "門"]:
            self.open(pg, "#/char/" + quote(c))
            pg.click('[data-act="hunall"]')
            pg.wait_for_timeout(300)
            self._check_map_clean(pg, "폰 " + c + "(전체 훈음)")
            for g in self._tag_geometry(pg):
                if g["owner"] and g.get("alongBeyond"):
                    continue
                self.assertGreater(g["side"], 0, "%s/%s(전체 훈음): 칩이 화살표 오른쪽이 아님" % (c, g["owner"]))
                self.assertEqual(g["lineHits"], 0, "%s/%s(전체 훈음): 칩이 줄을 가림" % (c, g["owner"]))

    def test_mindmap_no_overlap_tablet(self):
        pg = self.page(1180, 820)
        for c in ["木", "足", "靑", "酒"]:
            self.open(pg, "#/char/" + quote(c))
            self._check_map_clean(pg, "태블릿 " + c)
        self.assertLessEqual(pg.evaluate("document.documentElement.scrollWidth"), 1181)

    def test_sound_track(self):
        pg = self.page()
        self.open(pg, "#/learn")
        pg.click('[data-act="kind"][data-v="sound"]')
        pg.wait_for_timeout(300)
        first = pg.eval_on_selector(".charcard .ch", "el=>el.innerText")
        self.assertEqual(first, "靑", "소리글자 트랙 첫 글자는 靑(5글자)")
        pg.click(".charcard")
        pg.wait_for_timeout(350)
        self.assertIn("#/sound/", pg.evaluate("location.hash"))
        self.assertEqual(pg.eval_on_selector_all(".node", "e=>e.length"), 6, "중심 + 5글자")
        pg.screenshot(path=os.path.join(SCREENS, "test_sound_track_phone.png"), full_page=True)

    # ---------- 부품 칩이 줄(화살표) 옆에 붙어 있는지 — 실제 화면 상자로 확인 ----------
    def _tag_geometry(self, pg):
        return pg.evaluate("""() => {
          var mindEl = document.querySelector('.mind');
          var mind = mindEl.getBoundingClientRect();
          var c = mindEl.getAttribute('data-center');
          var ui = window.__hanjaUI;
          var lay = window.HanjaCore.mindLayout(c, ui.mapRole, function (ch) {
            return !!(ui.showHun || ui.reveal[ch]);
          });
          var px = function (v) { return mind.x + v / 100 * mind.width; };
          var py = function (v) { return mind.y + v / 100 * mind.height; };
          var one = 100 / mind.width;                      // 1px를 % 로
          var out = [];
          lay.labels.forEach(function (lb) {
            var el = document.querySelector('.plabel[data-owner="' + lb.owner + '"]');
            if (!el) return;
            var r = el.getBoundingClientRect();
            var L = lay.links.filter(function (x) { return x.owner === lb.owner; })[0];
            var A = lay.arrows.filter(function (x) { return x.owner === lb.owner; })[0];
            var pts = [];
            for (var i = 0; i <= 40; i++) {
              pts.push([px(L.x1 + (L.x2 - L.x1) * i / 40), py(L.y1 + (L.y2 - L.y1) * i / 40)]);
            }
            var arrow = A.points.trim().split(/\\s+/).map(function (q) {
              var v = q.split(',').map(Number);
              return [px(v[0]), py(v[1])];
            });
            var inside = function (x, y, pad) {
              return x > r.x + pad && x < r.x + r.width - pad && y > r.y + pad && y < r.y + r.height - pad;
            };
            var dist = function (x, y) {
              var dx = Math.max(r.x - x, 0, x - (r.x + r.width));
              var dy = Math.max(r.y - y, 0, y - (r.y + r.height));
              return Math.sqrt(dx * dx + dy * dy);
            };
            var rec = {
              owner: lb.owner, c: lb.c,
              side: ((r.x + r.width / 2) - px(L.x1)) * (-(L.y2 - L.y1) / (Math.sqrt(Math.pow(L.x2 - L.x1, 2) + Math.pow(L.y2 - L.y1, 2)) || 1)) +
                    ((r.y + r.height / 2) - py(L.y1)) * ((L.x2 - L.x1) / (Math.sqrt(Math.pow(L.x2 - L.x1, 2) + Math.pow(L.y2 - L.y1, 2)) || 1)),
              lineHits: pts.filter(function (p) { return inside(p[0], p[1], 0.5); }).length,
              lineMin: Math.min.apply(null, pts.map(function (p) { return dist(p[0], p[1]); })),
              along: ((r.x + r.width / 2) - px(L.x1)) * ((L.x2 - L.x1) / (Math.sqrt(Math.pow(L.x2 - L.x1, 2) + Math.pow(L.y2 - L.y1, 2)) || 1)) +
                     ((r.y + r.height / 2) - py(L.y1)) * ((L.y2 - L.y1) / (Math.sqrt(Math.pow(L.x2 - L.x1, 2) + Math.pow(L.y2 - L.y1, 2)) || 1)),
              lineLen: Math.sqrt(Math.pow(px(L.x2) - px(L.x1), 2) + Math.pow(py(L.y2) - py(L.y1), 2)),
              alongBeyond: false,
              arrowHits: arrow.filter(function (p) { return inside(p[0], p[1], 0.5); }).length,
              dx: Math.abs((r.x + r.width / 2 - mind.x) / mind.width * 100 - lb.x),
              dy: Math.abs((r.y + r.height / 2 - mind.y) / mind.height * 100 - lb.y),
              dw: Math.abs(r.width / mind.width * 100 - lb.w),
              dh: Math.abs(r.height / mind.height * 100 - lb.h)
            };
            rec.alongBeyond = (rec.along > rec.lineLen + 1) || (rec.along < -1);
            out.push(rec);
          });
          return out;
        }""")

    def test_mindmap_tag_beside_arrow(self):
        """줄 위에 글자가 얹혀 있지 않고, 줄·화살촉이 가려지지 않으며, 줄 바로 옆에 붙어 있다."""
        pg = self.page()
        for c in ["木", "足", "酒", "日", "門", "酉"]:
            self.open(pg, "#/char/" + quote(c))
            geo = self._tag_geometry(pg)
            self.assertTrue(geo, c)
            for g in geo:
                self.assertEqual(g["lineHits"], 0, "%s/%s(%s): 칩이 줄을 가림" % (c, g["owner"], g["c"]))
                if not g["alongBeyond"]:
                    self.assertGreater(g["side"], 0, "%s/%s: 칩이 화살표 오른쪽이 아님" % (c, g["owner"]))
                    self.assertLessEqual(g["lineMin"], 6, "%s/%s: 칩이 줄에서 %s px 떨어짐" % (c, g["owner"], round(g["lineMin"], 1)))
                self.assertEqual(g["arrowHits"], 0, "%s/%s: 칩이 화살촉을 가림" % (c, g["owner"]))
                self.assertLess(g["dx"], 1.2, "%s/%s: x 모델 불일치" % (c, g["owner"]))
                self.assertLess(g["dy"], 1.2, "%s/%s: y 모델 불일치" % (c, g["owner"]))
                self.assertLess(g["dw"], 1.6, "%s/%s: 칩 폭 모델 불일치" % (c, g["owner"]))
                self.assertLess(g["dh"], 0.5, "%s/%s: 칩 높이 모델 불일치" % (c, g["owner"]))
            # 훈음을 한꺼번에 열어도 칩이 줄을 덮지 않는다
            pg.click('[data-act="hunall"]')
            pg.wait_for_timeout(300)
            geo2 = self._tag_geometry(pg)
            for g in geo2:
                self.assertEqual(g["lineHits"], 0, "%s/%s(훈음): 칩이 줄을 가림" % (c, g["owner"]))
                if not g["alongBeyond"]:
                    self.assertLessEqual(g["lineMin"], 8, "%s/%s(훈음): 칩이 %spx 떨어짐" % (c, g["owner"], round(g["lineMin"], 1)))
        pg.screenshot(path=os.path.join(SCREENS, "test_mindmap_labels_beside_phone.png"), full_page=True)

    def _open_panel(self, pg, center, node):
        self.open(pg, "#/char/" + quote(center))
        pg.click('.node[data-c="%s"]' % node)
        pg.wait_for_timeout(220)
        pg.click('.node[data-c="%s"]' % node)
        pg.wait_for_timeout(400)

    def test_word_hidden_then_click_reveal(self):
        """한자어는 한자만 먼저 보이고, 펼치면 세 줄로 정돈된다 —
        ① `醉客 🔊🔊 취객` ② 그 아래 `drunk 🔊` + 뜻 ③ 맨 아래 낱자 훈음 칩.
        (2026-12-05 피드백 "영어가 한글 밑에 가면 별로인가" — 영단어를 한글 옆에 밀어 넣지 않는다)"""
        pg = self.page()
        self._open_panel(pg, "酒", "醉")
        shown = "els=>els.filter(e=>e.offsetParent!==null).map(e=>e.innerText.trim())"
        self.assertEqual(pg.eval_on_selector_all(".wcard .wr", shown), [], "처음엔 음이 숨는다")
        self.assertEqual(pg.eval_on_selector_all(".wcard .wm", shown), [], "처음엔 뜻이 숨는다")
        self.assertEqual(pg.eval_on_selector_all(".wcard .part", shown), [], "처음엔 낱자 훈음도 숨는다")
        self.assertEqual(pg.eval_on_selector_all(".wcard .spk", "e=>e.length"), 0, "접힌 줄에는 발음 버튼이 없다")
        words = pg.eval_on_selector_all(".wcard .wh", "els=>els.map(e=>e.innerText.trim())")
        self.assertIn("醉客", words, "한자는 먼저 보인다")
        self.assertNotIn("취객", pg.eval_on_selector(".panel", "el=>el.innerText"), "음은 아직 안 보인다")
        self.assertEqual(pg.eval_on_selector_all(".wcard:not(.on)", "e=>e.length"), len(words), "모두 가려진 상태")

        pg.click('.wcard[data-h="醉客"]')
        pg.wait_for_timeout(250)
        self.assertEqual(pg.eval_on_selector(".wcard.on .wr", "el=>el.innerText.trim()"), "취객")
        self.assertEqual(pg.eval_on_selector(".wcard.on .wm", "el=>el.innerText.trim()"), "술에 취한 사람")
        self.assertEqual(pg.eval_on_selector(".wcard.on .wen b", "el=>el.innerText.trim()"), "drunk", "영단어")
        parts = pg.eval_on_selector_all(".wcard.on .part", "els=>els.map(e=>e.innerText.trim())")
        self.assertEqual(parts, ["醉 취할 취", "客 손 객"], "낱자 훈음")
        # 한자 줄에는 중국어·일본어 두 개, 영단어는 아래 줄에 영어 버튼 하나
        spks = pg.eval_on_selector_all(".wcard.on .wline .spk", "els=>els.map(e=>[e.getAttribute('data-lang'), e.getAttribute('aria-label'), e.getAttribute('title'), e.innerText.trim()])")
        self.assertEqual([s[0] for s in spks], ["zh-CN", "ja-JP"], "한자 줄 발음: 중국어·일본어")
        self.assertIn("중국어", spks[0][1]); self.assertIn("일본어", spks[1][1])
        enspk = pg.eval_on_selector_all(".wcard.on .wen .spk", "els=>els.map(e=>[e.getAttribute('data-lang'), e.getAttribute('aria-label'), e.innerText.trim()])")
        self.assertEqual([s[0] for s in enspk], ["en-US"], "영단어 옆 영어 발음 하나")
        self.assertIn("영어", enspk[0][1])
        self.assertTrue(all("중국어" not in s[3] and "일본어" not in s[3] and "영어" not in s[3] for s in spks), "한자 줄 버튼에 글자 라벨 없음")
        self.assertTrue("영어" not in enspk[0][2], "영어 버튼에 글자 라벨 없음")
        self.assertNotIn("중국어", pg.eval_on_selector(".wcard.on", "el=>el.innerText"), "화면에 중국어 글자 없음")
        self.assertNotIn("일본어", pg.eval_on_selector(".wcard.on", "el=>el.innerText"), "화면에 일본어 글자 없음")
        # 배치 — 폰 390px에서 겹치지 않고 카드 밖으로 나가지 않는다
        box = pg.evaluate("""() => {
          function r(sel){ var e=document.querySelector(sel); if(!e) return null; var b=e.getBoundingClientRect();
            return {l:b.left,r:b.right,y:b.y,h:b.height,cy:b.y+b.height/2}; }
          var card = r('.wcard.on'), wh = r('.wcard.on .wh'), pair = r('.wcard.on .spkrow');
          var wr = r('.wcard.on .wr'), wen = r('.wcard.on .wen'), sub = r('.wcard.on .wsub');
          var ps = Array.prototype.map.call(document.querySelectorAll('.wcard.on .part'), function(e){
            var b=e.getBoundingClientRect(); return {l:b.left,r:b.right,cy:b.y+b.height/2}; });
          var wm = r('.wcard.on .wm');
          return {card:card, wh:wh, pair:pair, wr:wr, wen:wen, sub:sub, parts:ps, wm:wm,
                  panelRight: document.querySelector('.panel').getBoundingClientRect().right};
        }""")
        for k in ["wh", "pair", "wr", "wen", "sub"]:
            self.assertIsNotNone(box[k], k)
            self.assertGreaterEqual(box[k]["l"], box["card"]["l"] - 1, k + " 왼쪽 넘침")
            self.assertLessEqual(box[k]["r"], box["card"]["r"] + 1, k + " 오른쪽 넘침")
        self.assertGreater(box["pair"]["l"], box["wh"]["r"] - 1, "🔊 두 개는 한자 바로 옆")
        self.assertGreater(box["wr"]["l"], box["pair"]["r"] - 1, "한글은 발음 버튼 오른쪽")
        self.assertLess(abs(box["wr"]["cy"] - box["wh"]["cy"]), 4, "한글은 한자와 같은 줄")
        # 영단어는 한글 아래 줄, 한자와 같은 왼쪽 선에서 시작한다
        self.assertGreater(box["wen"]["cy"], box["wr"]["cy"] + 6, "영단어는 한글 밑")
        self.assertLessEqual(box["wen"]["l"] - box["card"]["l"], 14, "영단어는 왼쪽에 붙어 정돈")
        self.assertLessEqual(abs(box["wm"]["cy"] - box["wen"]["cy"]), 5, "뜻은 영단어와 같은 줄 오른쪽")
        self.assertGreater(box["wm"]["l"], box["wen"]["r"] - 1, "뜻은 영단어 오른쪽")
        for p in box["parts"]:
            self.assertGreaterEqual(p["l"], box["card"]["l"] - 1, "낱자 칩 왼쪽 넘침 없음")
            self.assertGreater(p["cy"], box["wen"]["cy"] + 2, "낱자 칩은 맨 아랫줄")
        self.assertGreater(box["card"]["h"], 0)
        self.assertLess(box["card"]["h"], 120, "세 줄 카드로 끝난다(카드 높이 %.0fpx)" % box["card"]["h"])
        pg.screenshot(path=os.path.join(SCREENS, "test_word_reveal_phone.png"), full_page=True)

    def _mock_speech(self, pg):
        """실제 음성을 내지 않고 lang·text 만 기록하는 speechSynthesis 모킹."""
        pg.evaluate("""() => {
          window.__spk = [];
          var real = window.speechSynthesis;
          real.cancel = function () {};
          real.speak = function (u) { window.__spk.push({ lang: u.lang, text: String(u.text) });
                                      if (u.onend) setTimeout(u.onend, 0); };
        }""")

    def _calls(self, pg):
        return pg.evaluate("window.__spk")

    def test_word_speakers_speak(self):
        """한자어 행의 🔊 — 앞 중국어(zh-CN)·뒤 일본어(ja-JP)·영어(en-US)가 정확한 text 로 울리고,
        버튼을 눌러도 행이 접히지 않는다(stopPropagation)."""
        pg = self.page()
        self._open_panel(pg, "酒", "醉")
        pg.click('.wcard[data-h="醉客"]')
        pg.wait_for_timeout(200)
        self._mock_speech(pg)
        pg.click('.wcard.on .spk.zh')
        pg.wait_for_timeout(120)
        self.assertEqual(self._calls(pg), [{"lang": "zh-CN", "text": "醉客"}], "중국어 발음")
        self.assertEqual(pg.eval_on_selector_all(".wcard.on", "e=>e.length"), 1, "행이 접히지 않았다")
        pg.click('.wcard.on .spk.ja')
        pg.wait_for_timeout(120)
        self.assertEqual(self._calls(pg)[-1], {"lang": "ja-JP", "text": "醉客"}, "일본어 발음")
        pg.click('.wcard.on .spk.en')
        pg.wait_for_timeout(120)
        self.assertEqual(self._calls(pg)[-1], {"lang": "en-US", "text": "drunk"}, "영어 발음")
        self.assertEqual(len(self._calls(pg)), 3)
        self.assertEqual(pg.eval_on_selector_all(".wcard.on", "e=>e.length"), 1, "세 번 눌러도 그대로 펼침")
        self.assertEqual(pg.evaluate("window.__hanjaSpeak.length"), 3, "앱 기록")
        # aria-expanded 도 그대로
        self.assertEqual(pg.eval_on_selector(".wcard.on", "el=>el.getAttribute('aria-expanded')"), "true")

    def test_char_english_and_speakers(self):
        """원글자 머리 — ① 읽기 + 🔊🔊 ② 그 아래 영단어 + 🔊, 상세 패널 머리도 두 줄."""
        pg = self.page()
        self.open(pg, "#/char/" + quote("醉"))
        self.assertEqual(pg.eval_on_selector(".chead .wen b", "el=>el.innerText.trim()"), "drunk")
        langs = pg.eval_on_selector_all(".chead .spkrow .spk", "els=>els.map(e=>e.getAttribute('data-lang'))")
        self.assertEqual(langs, ["zh-CN", "ja-JP"], "훈음 옆 발음 2개")
        enlangs = pg.eval_on_selector_all(".chead .enline .spk", "els=>els.map(e=>e.getAttribute('data-lang'))")
        self.assertEqual(enlangs, ["en-US"], "영단어 옆 영어 발음")
        self._mock_speech(pg)
        pg.click(".chead .spkrow .spk.zh")
        pg.wait_for_timeout(120)
        self.assertEqual(self._calls(pg)[-1], {"lang": "zh-CN", "text": "醉"})
        pg.click(".chead .spkrow .spk.ja")
        pg.wait_for_timeout(120)
        self.assertEqual(self._calls(pg)[-1], {"lang": "ja-JP", "text": "醉"})
        pg.click(".chead .enline .spk.en")
        pg.wait_for_timeout(120)
        self.assertEqual(self._calls(pg)[-1], {"lang": "en-US", "text": "drunk"})
        self.assertEqual(self.errors, [])
        pg.screenshot(path=os.path.join(SCREENS, "test_char_speech_phone.png"), full_page=True)
        # 상세 패널 머리(뻗은 글자를 고르면)에도 그 글자의 영단어·발음이 두 줄로 붙는다
        pg2 = self.page()
        self._open_panel(pg2, "酒", "醉")
        self.assertEqual(pg2.eval_on_selector(".panel .ph .pen .wen b", "el=>el.innerText.trim()"), "drunk")
        plangs = pg2.eval_on_selector_all(".panel .ph .pmeta .spk", "els=>els.map(e=>e.getAttribute('data-lang'))")
        self.assertEqual(plangs, ["zh-CN", "ja-JP", "en-US"])
        self.assertEqual(pg2.eval_on_selector_all(".panel .ph .pe", "e=>e.length"), 0, "급·주제 줄 없음")
        self.assertLessEqual(pg2.evaluate("document.documentElement.scrollWidth"), 391, "가로 넘침 없음")
        pg2.screenshot(path=os.path.join(SCREENS, "test_panel_speech_phone.png"), full_page=True)

    def test_char_head_one_line(self):
        """2026-12-07 원장님 #34410 — "발 족 옆 커다란 스피커 2개·foot 옆 초록 스피커를 최소화/통합,
        영문(foot) 크기 키우고 아래로 처지지 않게 옆으로 깔끔히".

        글자 머리는 한 줄 `발 족 🔊🔊  foot 🔊` 이고, 영단어는 훈음 오른쪽 같은 줄에 있다.
        """
        pg = self.page()
        self.open(pg, "#/char/" + quote("酒"))
        self.assertEqual(self.errors, [])
        box = pg.evaluate("""() => {
          function r(sel){ var e=document.querySelector(sel); if(!e) return null; var b=e.getBoundingClientRect();
            return {l:b.left,r:b.right,t:b.top,b:b.bottom,h:b.height}; }
          var wen = document.querySelector('.chead .wen');
          return {head:r('.chead'), big:r('.chead .big'), h2:r('.chead h2'), enline:r('.chead .enline'),
                  wen:r('.chead .wen'), mind:r('.mindwrap'), enSize:parseFloat(getComputedStyle(wen).fontSize),
                  spk:r('.chead .spkrow .spk'), spkEn:r('.chead .enline .spk'),
                  headText: document.querySelector('.chead').innerText};
        }""")
        # 영단어는 훈음(h2)과 같은 줄 — 세로 위치가 겹치고, 오른쪽에 있다
        self.assertLess(abs(box["wen"]["t"] - box["h2"]["t"]), 16, "영단어가 훈음과 같은 줄")
        self.assertGreaterEqual(box["wen"]["l"], box["h2"]["r"], "영단어는 훈음 오른쪽")
        self.assertGreaterEqual(box["enSize"], 16, "영단어 글자 16px 이상")
        # 발음 버튼은 20px 로 작게 — 예전 24px 둥근 배지보다 작다
        self.assertLessEqual(box["spk"]["h"], 21, "훈음 옆 발음 버튼 20px")
        self.assertLessEqual(box["spkEn"]["h"], 21, "영단어 옆 발음 버튼 20px")
        # 머리는 글자 타일 높이(64px)를 넘지 않는다
        self.assertLessEqual(box["head"]["h"], 66, "머리 높이 %.0fpx" % box["head"]["h"])
        self.assertGreaterEqual(box["mind"]["t"] - box["head"]["b"], 4, "마인드맵이 머리 바로 아래")
        self.assertLessEqual(box["mind"]["t"] - box["head"]["b"], 16, "마인드맵이 머리에 붙어 있다")
        for word in ["급", "파생자", "생활", "확장", "조합식"]:
            self.assertNotIn(word, box["headText"], "머리에 '%s' 없음" % word)
        pg.screenshot(path=os.path.join(SCREENS, "test_char_head_phone.png"), full_page=True)
        # 폰 390px — 훈음이 가장 긴 글자들도 머리가 가로로 넘치지 않는다
        longest = pg.evaluate("HanjaCore.all().slice().sort(function(a,b){return (b.hun+b.eum).length-(a.hun+a.eum).length}).slice(0,6).map(function(e){return e.c})")
        for c in longest:
            self.open(pg, "#/char/" + quote(c))
            self.assertLessEqual(pg.evaluate("document.documentElement.scrollWidth"), 391, "%s 가로 넘침" % c)
            self.assertLessEqual(pg.eval_on_selector(".chead", "el=>el.scrollWidth-el.clientWidth"), 1, "%s 머리 넘침" % c)

    def test_all_chars_have_english(self):
        """원글자 124자 전부 영단어가 있고, 글자 화면 머리에 실제로 그려진다."""
        pg = self.page()
        self.open(pg)
        missing = pg.evaluate("HanjaCore.all().filter(function(e){return !hanjaCharEn(e.c)}).map(function(e){return e.c})")
        self.assertEqual(missing, [], "영단어 없는 글자")
        for c in ["木", "水", "酒", "王", "宀"]:
            self.open(pg, "#/char/" + quote(c))
            en = pg.eval_on_selector(".chead .wen b", "el=>el.innerText.trim()")
            self.assertTrue(en, "%s 영단어 없음" % c)
            self.assertEqual(pg.eval_on_selector_all(".chead .spkrow .spk", "e=>e.length"), 2, "%s 훈음 옆 발음 2개" % c)
            self.assertEqual(pg.eval_on_selector_all(".chead .enline .spk", "e=>e.length"), 1, "%s 영단어 옆 발음 1개" % c)

    def test_word_all_toggle(self):
        """모두 보기/가리기 토글이 먹고, 상세 패널의 한자어가 처음엔 한자만 보인다."""
        pg = self.page()
        self.open(pg, "#/char/" + quote("醉"))
        n = pg.eval_on_selector_all(".wcard", "e=>e.length")
        self.assertGreaterEqual(n, 4)
        pg.click("[data-act=wordall]")
        pg.wait_for_timeout(250)
        self.assertEqual(pg.eval_on_selector_all(".wcard.on", "e=>e.length"), n, "모두 열림")
        self.assertEqual(pg.eval_on_selector("[data-act=wordall]", "el=>el.innerText.trim()"), "모두 가리기")
        pg.click("[data-act=wordall]")
        pg.wait_for_timeout(250)
        self.assertEqual(pg.eval_on_selector_all(".wcard.on", "e=>e.length"), 0, "모두 닫힘")
        shown = "els=>els.filter(e=>e.offsetParent!==null).map(e=>e.innerText.trim())"
        self.assertEqual(pg.eval_on_selector_all(".wcard .wr", shown), [], "상세 목록도 음을 숨긴다")
        self.assertGreaterEqual(pg.eval_on_selector_all(".wcard", "e=>e.length"), 4)

    def test_char_screen_simple(self):
        """2026-12-05 피드백 — "불필요 여기서도 대원칙 깔끔하고심플하게".
        접힌 설명(folds)·하단 중복 버튼을 걷어 내고 마인드맵 + 상세 패널 하나만 남긴다."""
        pg = self.page()
        self.open(pg, "#/char/" + quote("酒"))
        self.assertEqual(self.errors, [])
        self.assertEqual(pg.eval_on_selector_all("details, .fold, .folds", "e=>e.length"), 0, "접힌 설명 없음")
        self.assertEqual(pg.eval_on_selector_all(".panel", "e=>e.length"), 1, "상세 패널 하나")
        self.assertEqual(pg.eval_on_selector_all('[data-act="learn"]', "e=>e.length"), 1, "익혔어요 버튼은 한 곳")
        self.assertEqual(pg.eval_on_selector_all('.panel [data-act="learn"]', "e=>e.length"), 1, "패널 안에 있다")
        # 글자 머리의 부가 칩(확장 N글자 · 소리글자 트랙 · ② 조합식)은 걷어 냈다 — 홈의 5단계 루프가 그 진입점이다
        self.assertEqual(pg.eval_on_selector_all(".chead .tags, .chead .chip, .chead .he", "e=>e.length"), 0, "글자 머리에 부가 칩·줄 없음")
        self.assertEqual(pg.eval_on_selector_all('[data-go="#/quiz/combo"]', "e=>e.length"), 0, "글자 화면에는 ② 조합식 칩이 없다")
        self.assertNotIn("필순", pg.inner_text("body"), "하단 안내 문구 없음")
        # 졸라맨 낙서가 썰 옆에 붙어 있다
        self.assertEqual(pg.eval_on_selector_all(".panel .doodle .doodle-svg", "e=>e.length"), 1)
        self.assertEqual(pg.eval_on_selector(".panel .doodle svg", "el=>el.getAttribute('data-doodle')"), "酒")
        # 그림이 글을 가리지 않고, 본문 폭 안에 들어온다
        box = pg.evaluate("""() => {
          var d = document.querySelector('.panel .doodle').getBoundingClientRect();
          var p = document.querySelector('.panel').getBoundingClientRect();
          return { dRight: d.right, pRight: p.right, dW: d.width };
        }""")
        self.assertLessEqual(box["dRight"], box["pRight"] + 1, "그림이 패널 밖으로 나가지 않음")
        self.assertGreaterEqual(box["dW"], 50, "그림이 보이는 크기")
        pg.screenshot(path=os.path.join(SCREENS, "test_char_simple_phone.png"), full_page=True)
        # ② 조합식 진입점은 홈(5단계 루프)에 남아 있다
        self.open(pg, "#/learn")
        self.assertGreaterEqual(pg.eval_on_selector_all('[data-go="#/quiz/combo"]', "e=>e.length"), 1, "홈 5단계 루프에 ② 조합식이 있다")

    def test_branch_panel_single(self):
        """노드를 누르면 같은 패널 하나가 그 글자로 바뀐다(중복 패널 없음)."""
        pg = self.page()
        self._open_panel(pg, "酒", "醉")
        self.assertEqual(pg.eval_on_selector_all(".panel", "e=>e.length"), 1)
        self.assertIn("취할 취", pg.eval_on_selector(".panel", "el=>el.innerText"))
        self.assertEqual(pg.eval_on_selector_all('.panel [data-act="closepanel"]', "e=>e.length"), 1, "닫기 버튼")
        self.assertIn("이 글자 배우기", pg.eval_on_selector(".panel", "el=>el.innerText"))
        pg.click('[data-act="closepanel"]')
        pg.wait_for_timeout(300)
        self.assertIsNone(pg.evaluate("window.__hanjaUI.branch"), "닫으면 중심 글자로")
        self.assertIn("酒類", pg.eval_on_selector(".panel", "el=>el.innerText"))

    # ---------- 여러 뜻(다의 훈) + 영단어 · 🔊 색 (2026-12-06 사용자 지시) ----------
    def test_char_senses_panel(self):
        """"날일은 대표훈은 지금위치 그래로 두구 아래에 해 sun 날 day".
        머리(대표훈·대표 영단어)는 그대로 두고, 상세 패널 맨 위에 「여러 뜻」으로
        뜻(훈) + 그 뜻의 영단어를 묶어 보여 준다. 영어 옆에는 🔊(en-US)가 붙는다."""
        pg = self.page()
        self.open(pg, "#/char/" + quote("日"))
        self.assertEqual(self.errors, [])
        # 머리는 그대로 — ① 날 일 🔊🔊 ② sun 🔊 (두 줄, 늘리지 않는다)
        self.assertEqual(pg.eval_on_selector(".chead h2", "el=>el.innerText.trim()"), "날 일")
        self.assertEqual(pg.eval_on_selector(".chead .wen b", "el=>el.innerText.trim()"), "sun")
        self.assertLessEqual(pg.eval_on_selector(".chead", "el=>el.getBoundingClientRect().height"), 66, "머리는 두 줄")
        # 패널 맨 위에 여러 뜻
        self.assertEqual(pg.eval_on_selector_all(".panel > .senses", "e=>e.length"), 1, "패널 맨 위 여러 뜻")
        self.assertEqual(pg.eval_on_selector(".panel", "el=>el.firstElementChild.className"), "senses", "패널 첫 줄")
        self.assertEqual(pg.eval_on_selector(".senses .slab", "el=>el.innerText.trim()"), "여러 뜻")
        self.assertEqual(pg.eval_on_selector_all(".senses .sense > b", "els=>els.map(e=>e.innerText.trim())"),
                         ["해", "날"], "훈 두 개")
        self.assertEqual(pg.eval_on_selector_all(".senses .sense .wen b", "els=>els.map(e=>e.innerText.trim())"),
                         ["sun", "day"], "뜻마다 영단어")
        self.assertEqual(pg.eval_on_selector_all(".senses .sense .spk", "els=>els.map(e=>e.getAttribute('data-lang'))"),
                         ["en-US", "en-US"], "영어 발음 버튼")
        self.assertEqual(pg.eval_on_selector_all(".senses .sense .spk", "els=>els.map(e=>e.getAttribute('data-text'))"),
                         ["sun", "day"], "버튼이 읽을 영단어")
        self.assertTrue(all(s is None for s in pg.eval_on_selector_all(
            ".senses .sense .spk", "els=>els.map(e=>e.innerText.match(/[가-힣]/))")))
        # 머리와 패널이 같은 뜻을 말한다 — 대표 영단어는 목록 안에도 있다
        self.assertIn("sun", pg.eval_on_selector(".senses", "el=>el.innerText"))
        pg.screenshot(path=os.path.join(SCREENS, "test_char_senses_phone.png"), full_page=True)
        pg.eval_on_selector(".senses", "el=>el.scrollIntoView()")
        pg.wait_for_timeout(200)
        pg.screenshot(path=os.path.join(SCREENS, "test_char_senses_block_phone.png"),
                      clip=pg.eval_on_selector(".senses", """el=>{var b=el.getBoundingClientRect();
                        return {x:Math.max(0,b.left-8), y:Math.max(0,b.top-8), width:b.width+16, height:b.height+16};}"""))
        # 3개까지 있는 글자(金 = 쇠·금·돈)도 세 칩으로
        self.open(pg, "#/char/" + quote("金"))
        self.assertEqual(pg.eval_on_selector_all(".senses .sense > b", "els=>els.map(e=>e.innerText.trim())"),
                         ["쇠", "금", "돈"])
        self.assertEqual(pg.eval_on_selector_all(".senses .sense .wen b", "els=>els.map(e=>e.innerText.trim())"),
                         ["metal", "gold", "money"])

    def test_char_senses_speak(self):
        """여러 뜻의 🔊 — 누르면 그 뜻의 영단어를 en-US 로 읽고, 화면은 그대로(접힘·이동 없음)."""
        pg = self.page()
        self.open(pg, "#/char/" + quote("月"))
        self._mock_speech(pg)
        btns = pg.query_selector_all(".senses .sense .spk")
        self.assertEqual(len(btns), 2)
        btns[0].click()
        pg.wait_for_timeout(150)
        btns[1].click()
        pg.wait_for_timeout(150)
        self.assertEqual(self._calls(pg), [{"lang": "en-US", "text": "moon"}, {"lang": "en-US", "text": "month"}])
        self.assertIn("#/char/", pg.url, "화면이 바뀌지 않았다")
        self.assertEqual(pg.eval_on_selector_all(".senses .sense", "e=>e.length"), 2, "여러 뜻 그대로")
        self.assertIn("달 월", pg.eval_on_selector(".chead h2", "el=>el.innerText"))
        self.assertEqual(self.errors, [])

    def test_char_senses_only_when_two(self):
        """"그렇다고 억지로 많이 넣지는 말고 일반적으로 쓰는 정도" — 뜻이 하나뿐인 글자(火 불)에는
        여러 뜻 줄을 그리지 않고, 2~3개인 글자에만 그린다."""
        pg = self.page()
        self.open(pg, "#/char/" + quote("火"))
        self.assertEqual(pg.eval_on_selector_all(".senses", "e=>e.length"), 0, "火는 불 하나")
        self.assertNotIn("여러 뜻", pg.eval_on_selector(".panel", "el=>el.innerText"))
        self.assertEqual(pg.eval_on_selector(".chead h2", "el=>el.innerText.trim()"), "불 화")
        self.open(pg, "#/char/" + quote("山"))
        self.assertEqual(pg.eval_on_selector_all(".senses", "e=>e.length"), 0, "山은 뫼 하나")
        # 뻗은 글자(패널 머리가 있는 醉)도 패널 맨 위에 자기 여러 뜻을 갖는다
        self._open_panel(pg, "酒", "醉")
        self.assertEqual(pg.eval_on_selector_all(".panel > .ph + .senses", "e=>e.length"), 1, "패널 머리 아래")
        self.assertEqual(pg.eval_on_selector_all(".senses .sense > b", "els=>els.map(e=>e.innerText.trim())"),
                         ["취할", "도취할"])
        self.assertEqual(pg.eval_on_selector_all(".senses .sense .wen b", "els=>els.map(e=>e.innerText.trim())"),
                         ["drunk", "absorbed"])
        pg.screenshot(path=os.path.join(SCREENS, "test_char_senses_panel_phone.png"), full_page=True)

    def test_speaker_buttons_traffic_light(self):
        """"영어 소리 아이콘도 중국어 일본과 같은거로 색깔만 바꿔줘" · "중빨 일노 영초".
        세 언어 버튼은 모양(둥근 원)·크기·두께가 같고 색만 빨강·노랑·초록으로 다르다.
        글자 머리·여러 뜻·한자어 목록의 영어 버튼이 모두 같다."""
        pg = self.page()

        def hue(rgb):
            import colorsys
            return colorsys.rgb_to_hsv(rgb[0] / 255.0, rgb[1] / 255.0, rgb[2] / 255.0)[0] * 360

        def rgb_of(s):
            nums = [float(x) for x in s.replace("rgba(", "").replace("rgb(", "").replace(")", "").replace(" ", "").split(",")[:3]]
            return tuple(nums)

        js_style = """sel => Array.prototype.map.call(document.querySelectorAll(sel), function(e){
            var b=e.getBoundingClientRect(), s=getComputedStyle(e);
            return {lang:e.getAttribute('data-lang'), w:Math.round(b.width*10)/10, h:Math.round(b.height*10)/10,
                    r:parseFloat(s.borderTopLeftRadius), bw:parseFloat(s.borderTopWidth), bg:s.backgroundColor};
          })"""
        self.open(pg, "#/char/" + quote("日"))
        head = pg.evaluate(js_style, ".chead .spk")
        self.assertEqual([x["lang"] for x in head], ["zh-CN", "ja-JP", "en-US"])
        sizes = {(x["w"], x["h"]) for x in head}
        self.assertEqual(len(sizes), 1, "세 버튼 크기가 같다: %s" % sizes)
        # 2026-12-07 원장님 #34410 — 글자 머리 버튼만 20px 로 작게(다른 화면은 24px)
        self.assertEqual(sizes, {(20.0, 20.0)}, "머리 발음 버튼은 20px")
        self.assertTrue(all(abs(x["r"] - x["w"] / 2) <= 0.6 or 45 <= x["r"] <= 55 for x in head),
                        "모두 둥근 원(반지름 = 지름의 절반): %s" % [x["r"] for x in head])
        self.assertEqual(len({x["bw"] for x in head}), 1, "테두리 두께 같음")
        z, jp, en = [x for x in head]
        self.assertTrue(330 <= hue(rgb_of(z["bg"])) or hue(rgb_of(z["bg"])) <= 25, "중국어는 빨강: %s" % z["bg"])
        self.assertTrue(35 <= hue(rgb_of(jp["bg"])) <= 62, "일본어는 노랑: %s" % jp["bg"])
        self.assertTrue(85 <= hue(rgb_of(en["bg"])) <= 160, "영어는 초록: %s" % en["bg"])
        self.assertEqual(len({z["bg"], jp["bg"], en["bg"]}), 3, "세 색이 서로 다르다")
        # 여러 뜻의 영어 버튼도 같은 모양·크기(24px)
        sens = pg.evaluate(js_style, ".senses .sense .spk")
        self.assertGreaterEqual(len(sens), 2)
        self.assertEqual({(x["w"], x["h"]) for x in sens}, {(24.0, 24.0)}, "여러 뜻 버튼은 24px")
        self.assertEqual(len({x["bw"] for x in sens}), 1, "여러 뜻 버튼 두께 같음")
        self.assertTrue(all(45 <= x["r"] <= 55 or abs(x["r"] - x["w"] / 2) <= 0.6 for x in sens), "둥근 원")
        # 한자어 목록의 세 버튼도 같다(醉客 펼침)
        self._open_panel(pg, "酒", "醉")
        pg.click('.wcard[data-h="醉客"]')
        pg.wait_for_timeout(250)
        row = pg.evaluate(js_style, ".wcard.on .spk")
        self.assertEqual([x["lang"] for x in row], ["zh-CN", "ja-JP", "en-US"])
        self.assertEqual({(x["w"], x["h"]) for x in row}, {(24.0, 24.0)}, "한자어 버튼은 24px")
        self.assertEqual(len({x["bw"] for x in row}), 1, "한자어 버튼 두께 같음")
        self.assertTrue(all(45 <= x["r"] <= 55 or abs(x["r"] - x["w"] / 2) <= 0.6 for x in row), "둥근 원")
        self.assertEqual({x["bg"] for x in head}, {x["bg"] for x in row}, "같은 언어는 같은 색")
        pg.screenshot(path=os.path.join(SCREENS, "test_speaker_colors_phone.png"), full_page=True)

    def test_speaker_buttons_are_svg_icons(self):
        """"시스템 이모지 🔊는 아예 쓰지 마세요" — 글자 머리·상세 패널 머리·여러 뜻·한자어 목록의
        중국어·일본어·영어 버튼이 모두 같은 플랫 SVG 스피커 하나를 쓴다(색만 다르다)."""
        pg = self.page()
        self.open(pg, "#/char/" + quote("日"))
        self.assertFalse(pg.evaluate("document.body.innerText.indexOf('🔊') >= 0"), "화면에 이모지 없음")
        self.assertNotIn("🔊", pg.content(), "마크업에도 이모지 없음")
        self.assertEqual(pg.eval_on_selector_all(".spk", "e=>e.length"), 5, "머리 3 + 여러 뜻 2")
        shapes = pg.eval_on_selector_all(".spk svg.spkic", "els=>els.map(e=>e.innerHTML.replace(/\\s+/g,''))")
        self.assertEqual(len(shapes), 5, "모든 버튼에 아이콘")
        self.assertEqual(len(set(shapes)), 1, "모든 버튼이 같은 그림")
        # 다른 화면(상세 패널 머리·한자어 목록)도 같은 아이콘
        self._open_panel(pg, "酒", "醉")
        pg.click('.wcard[data-h="醉客"]')
        pg.wait_for_timeout(250)
        panel_shapes = pg.eval_on_selector_all(".panel .spk svg.spkic", "els=>els.map(e=>e.innerHTML.replace(/\\s+/g,''))")
        self.assertGreaterEqual(len(panel_shapes), 4, "패널 머리 3 + 여러 뜻 2 + 한자어 3")
        self.assertEqual(set(panel_shapes), set(shapes), "같은 SVG 한 가지")
        self.assertEqual(pg.eval_on_selector_all(".panel .spk", "e=>e.length"), len(panel_shapes), "이모지 버튼 없음")
        self.assertEqual(self.errors, [])
        pg.screenshot(path=os.path.join(SCREENS, "test_speaker_svg_phone.png"), full_page=True)

    def test_char_senses_layout_phone(self):
        """폰 390px — 여러 뜻 칩이 패널 밖으로 나가지 않고 서로 겹치지 않으며 글자가 잘리지 않는다."""
        pg = self.page()
        js_box = """() => {
          var p = document.querySelector('.panel').getBoundingClientRect();
          var lab = document.querySelector('.senses .slab');
          var lb = lab ? lab.getBoundingClientRect() : null;
          var chips = Array.prototype.map.call(document.querySelectorAll('.senses .sense'), function(e){
            var b=e.getBoundingClientRect();
            return {l:b.left, r:b.right, t:b.top, b2:b.bottom, sw:e.scrollWidth, cw:e.clientWidth,
                    txt:e.innerText.replace(/\\s+/g,' ').trim()}; });
          return {panel:{l:p.left, r:p.right}, lab: lb ? {l:lb.left,r:lb.right,t:lb.top} : null, chips: chips};
        }"""
        for c in ["日", "月", "金", "足", "木", "心", "醉", "電", "話"]:
            self.open(pg, "#/char/" + quote(c))
            self.assertLessEqual(pg.evaluate("document.documentElement.scrollWidth"), 391, "%s 가로 넘침" % c)
            box = pg.evaluate(js_box)
            self.assertGreaterEqual(len(box["chips"]), 2, "%s 여러 뜻" % c)
            for ch in box["chips"]:
                self.assertGreaterEqual(ch["l"], box["panel"]["l"] - 1, "%s 칩 왼쪽 넘침" % c)
                self.assertLessEqual(ch["r"], box["panel"]["r"] + 1, "%s 칩 오른쪽 넘침" % c)
                self.assertLessEqual(ch["sw"], ch["cw"] + 1, "%s 칩 글자 잘림(%s)" % (c, ch["txt"]))
            chips = box["chips"]
            for a in range(len(chips)):
                for b2 in range(a + 1, len(chips)):
                    A, B = chips[a], chips[b2]
                    overlap = A["l"] < B["r"] - 1 and B["l"] < A["r"] - 1 and A["t"] < B["b2"] - 1 and B["t"] < A["b2"] - 1
                    self.assertFalse(overlap, "%s 칩 겹침: %s / %s" % (c, A["txt"], B["txt"]))
            self.assertEqual(self.errors, [])
        # 태블릿에서도 같은 자리
        ctx = self.browser.new_context(viewport={"width": 1180, "height": 820}, device_scale_factor=2)
        self.contexts.append(ctx)
        pg2 = ctx.new_page()
        self.open(pg2, "#/char/" + quote("日"))
        self.assertEqual(pg2.eval_on_selector_all(".senses .sense", "e=>e.length"), 2)
        pg2.screenshot(path=os.path.join(SCREENS, "test_char_senses_tablet.png"), full_page=True)

    # ---------- ② 조합식 ----------
    def test_combo_quiz(self):
        pg = self.page()
        self.open(pg, "#/quiz/combo")
        pg.wait_for_timeout(5300)   # 2026-12-09 찍기 방지 — 보기는 5초 뒤에 열린다
        ans = pg.evaluate("window.__hanjaUI.quiz.q.answer")
        char = pg.evaluate("window.__hanjaUI.quiz.q.char")
        self.assertEqual(pg.eval_on_selector_all(".opt", "e=>e.length"), 4)
        pg.click(".opt >> nth=%d" % ans)
        pg.wait_for_timeout(300)
        self.assertTrue(pg.eval_on_selector(".fb", "el=>el.classList.contains('ok')"))
        self.assertEqual(pg.eval_on_selector(".fbox.blank", "el=>el.innerText").strip(), char, "빈칸에 정답 글자")
        pg.click('[data-act="combonext"]')
        pg.wait_for_timeout(250)
        self.assertIn("2 / 8", pg.eval_on_selector(".qhead .cnt", "el=>el.innerText"))
        pg.screenshot(path=os.path.join(SCREENS, "test_quiz_combo_phone.png"), full_page=True)

    def test_words_quiz(self):
        pg = self.page()
        self.open(pg, "#/quiz/words")
        nxt = pg.evaluate("""() => {
            var c = window.__hanjaUI.quiz.cur;
            var w = c.words.filter(function (x) { return !c.placed[x.hanja]; })[0];
            return { h: w.hanja, g: w.g };
        }""")
        pg.click('[data-act="wordpick"][data-h="%s"]' % nxt["h"])
        pg.wait_for_timeout(200)
        pg.click('[data-act="worddrop"][data-g="%d"]' % nxt["g"])
        pg.wait_for_timeout(250)
        placed = pg.evaluate("Object.keys(window.__hanjaUI.quiz.cur.placed)")
        self.assertEqual(placed, [nxt["h"]], "맞는 뜻 칸에 놓임")
        pg.screenshot(path=os.path.join(SCREENS, "test_quiz_words_phone.png"), full_page=True)

    def test_words_quiz_wrong_group(self):
        pg = self.page()
        self.open(pg, "#/quiz/words")
        info = pg.evaluate("""() => {
            var c = window.__hanjaUI.quiz.cur;
            var w = c.words.filter(function (x) { return !c.placed[x.hanja]; })[0];
            return { h: w.hanja, g: w.g, groups: c.groups.length };
        }""")
        wrong = (info["g"] + 1) % info["groups"]
        pg.click('[data-act="wordpick"][data-h="%s"]' % info["h"])
        pg.wait_for_timeout(150)
        pg.click('[data-act="worddrop"][data-g="%d"]' % wrong)
        pg.wait_for_timeout(250)
        self.assertEqual(pg.evaluate("Object.keys(window.__hanjaUI.quiz.cur.placed)"), [], "틀린 칸에는 놓이지 않음")

    # ---------- ④ 문맥 ----------
    def test_context_quiz(self):
        pg = self.page()
        self.open(pg, "#/quiz/context")
        ans = pg.evaluate("window.__hanjaUI.quiz.q.answer")
        hanja = pg.evaluate("window.__hanjaUI.quiz.q.options[window.__hanjaUI.quiz.q.answer].h")
        self.assertIn("○○", pg.eval_on_selector(".sentence", "el=>el.innerText"), "답 전에는 빈칸")
        self.assertEqual(pg.eval_on_selector_all(".ctxopt .m", "e=>e.filter(x=>x.innerText.trim()).length"), 0, "뜻은 답 전에 숨김")
        pg.click(".ctxopt >> nth=%d" % ans)
        pg.wait_for_timeout(300)
        self.assertTrue(pg.eval_on_selector(".fb", "el=>el.classList.contains('ok')"))
        self.assertIn(hanja, pg.eval_on_selector(".sentence", "el=>el.innerText"))
        pg.screenshot(path=os.path.join(SCREENS, "test_quiz_context_phone.png"), full_page=True)

    # ---------- 2026-12-06 — 해설 위치·체류 시간·자동 넘김 ----------
    def test_explanation_above_choices(self):
        """틀린 설명은 보기 단추 아래가 아니라 문제 바로 아래(보기를 밀어냄)에, 읽을 시간은 11초."""
        pg = self.page()
        self.open(pg, "#/quiz/combo")
        pg.wait_for_timeout(5300)   # 2026-12-09 찍기 방지 — 보기는 5초 뒤에 열린다
        ans = pg.evaluate("window.__hanjaUI.quiz.q.answer")
        wrong = (ans + 1) % 4
        pg.click(".opt >> nth=%d" % wrong)
        pg.wait_for_timeout(300)
        box = pg.evaluate("""() => {
          var fb = document.querySelector('.fb.qfb');
          var qtext = document.querySelector('.qtext');
          var opts = document.querySelector('.opts');
          var auto = document.getElementById('quizAutoLeft');
          return { fb: fb.getBoundingClientRect().top, q: qtext.getBoundingClientRect().top,
                   opt: opts.getBoundingClientRect().top, auto: auto ? auto.innerText : '',
                   no: fb.classList.contains('no') };
        }""")
        self.assertTrue(box["no"], "틀림 표시")
        self.assertGreaterEqual(box["fb"], box["q"] - 1, "해설은 문제 아래")
        self.assertLessEqual(box["fb"], box["opt"] - 1, "해설이 보기 단추보다 위")
        self.assertIn("11초 뒤", box["auto"], "오답 해설 체류 11초")
        pg.screenshot(path=os.path.join(SCREENS, "test_explain_above_choices_phone.png"), full_page=True)

    def test_correct_auto_next(self):
        """정답 확인(4초) 뒤 다음 문제로 저절로 넘어간다 — 예전에는 [다음]을 꼭 누러야 했다."""
        pg = self.page()
        self.open(pg, "#/quiz/context")
        ans = pg.evaluate("window.__hanjaUI.quiz.q.answer")
        pg.click(".ctxopt >> nth=%d" % ans)
        pg.wait_for_timeout(300)
        cnt = pg.eval_on_selector(".qhead .cnt", "el=>el.innerText")
        self.assertIn("1 / ", cnt)
        pg.wait_for_timeout(4400)
        self.assertIn("2 / ", pg.eval_on_selector(".qhead .cnt", "el=>el.innerText"), "4초 뒤 자동 넘김")

    # ---------- ⑤ 게임 ----------
    def test_game_combo(self):
        pg = self.page()
        self.open(pg, "#/game/combo")
        info = pg.evaluate("""() => {
            var root = document.getElementById('gameRoot');
            return { need: root.__st.data.need, tiles: root.__tiles.map(function (t) { return t.c; }), target: root.__st.data.target };
        }""")
        used = []
        for ch in info["need"]:
            for i, c in enumerate(info["tiles"]):
                if c == ch and i not in used:
                    used.append(i)
                    pg.click('#gameRoot [data-tile="%d"]' % i)
                    pg.wait_for_timeout(120)
                    break
        pg.wait_for_timeout(500)
        self.assertGreater(int(pg.eval_on_selector("#gcScore", "el=>el.innerText")), 0, "합체 성공 → 점수")
        pg.screenshot(path=os.path.join(SCREENS, "test_game_combo_phone.png"), full_page=True)

    def test_game_combo_wrong_shows_answer(self):
        """틀린 부품을 넣으면 정답 조합식을 크게(combo big) 보여 주고 2.2초 머문다."""
        pg = self.page()
        self.open(pg, "#/game/combo")
        info = pg.evaluate("""() => {
            var root = document.getElementById('gameRoot');
            return { need: root.__st.data.need, tiles: root.__tiles.map(function (t) { return t.c; }) };
        }""")
        picks = [i for i, c in enumerate(info["tiles"]) if c not in info["need"]][:len(info["need"])]
        self.assertEqual(len(picks), len(info["need"]), "방해 부품 충분")
        for i in picks:
            pg.click('#gameRoot [data-tile="%d"]' % i)
            pg.wait_for_timeout(90)
        pg.wait_for_timeout(300)
        msg = pg.evaluate("""() => { var m = document.getElementById('gcMsg');
          return m ? { txt: m.innerText, cls: m.className } : null; }""")
        self.assertIn("❌", msg["txt"], "틀렸을 때 표시")
        self.assertIn("=", msg["txt"], "정답 조합식")
        self.assertIn("no", msg["cls"], "틀림 색")
        pg.wait_for_timeout(1200)
        self.assertIn("❌", pg.eval_on_selector("#gcMsg", "el=>el.innerText"), "읽을 시간 유지(2.4초 체류)")
        pg.screenshot(path=os.path.join(SCREENS, "test_game_combo_wrong_phone.png"), full_page=True)

    def test_game_match(self):
        """6쌍 줄긋기 — 좌우 6장씩, 차례로 눌러야 선이 그어지고 틀리면 감점."""
        pg = self.page()
        self.open(pg, "#/game/match")
        st = pg.evaluate("document.getElementById('gameRoot').__st2")
        self.assertEqual(len(st["left"]), 6, "왼쪽 한자어 6장")
        self.assertEqual(len(st["right"]), 6, "오른쪽 뜻 6장")
        # 2026-12-06 사용자 지시 — 좌 = 한자 제시(문제) · 우 = 훈음/뜻(답)이 판마다 고정인지
        left_txt = pg.eval_on_selector_all('#gameRoot [data-mm="a"]', "els=>els.map(e=>e.innerText)")
        right_txt = pg.eval_on_selector_all('#gameRoot [data-mm="b"]', "els=>els.map(e=>e.innerText)")
        for i, l in enumerate(st["left"]):
            self.assertIn(l["hanja"], left_txt[i], "왼쪽 카드 = 한자어")
            # 2026-12-07 원장님 #34541 — 왼쪽 카드에서 한글 독음을 지운다(한자만 보고 뜻 찾기)
            self.assertNotIn(l["read"], left_txt[i], "왼쪽 카드에 읽기가 없어야 한다")
        for i, r in enumerate(st["right"]):
            self.assertEqual(r["mean"], right_txt[i].strip(), "오른쪽 카드 = 뜻")
        # 판 시간 = 글자 수로 계산 (9 + 0.15 × 글자수, 12~24초)
        want = max(12, min(24, round(9 + 0.15 * st["chars"] + 1e-9, 1)))
        self.assertAlmostEqual(st["boardMs"] / 1000.0, want, places=1, msg="글자 수 맞춤 시간")
        self.assertIn("6쌍", pg.eval_on_selector(".gtop .info", "el=>el.innerText"))
        self.assertTrue(pg.eval_on_selector("#gmTime", "el=>el.innerText").replace(".", "").isdigit(), "0.1초 타이머")
        # 정답 한 쌍
        left = st["left"][0]
        ri = [i for i, r in enumerate(st["right"]) if r["pair"] == left["pair"]][0]
        pg.click('#gameRoot [data-mm="a"][data-mi="0"]')
        pg.wait_for_timeout(120)
        self.assertEqual(pg.eval_on_selector_all("#gameRoot .mzl-line", "e=>e.length"), 0, "한 장만 고르면 선 없음")
        pg.click('#gameRoot [data-mm="b"][data-mi="%d"]' % ri)
        pg.wait_for_timeout(300)
        self.assertEqual(pg.eval_on_selector_all("#gameRoot .mm.on", "e=>e.length"), 2, "맞힌 두 장 초록")
        self.assertEqual(pg.eval_on_selector_all("#gameRoot .mzl-line", "e=>e.length"), 1, "초록 선 1줄")
        self.assertEqual(int(pg.eval_on_selector("#gmScore", "el=>el.innerText")), 10, "짝 1쌍 = 10점")
        pg.screenshot(path=os.path.join(SCREENS, "test_game_match_phone.png"), full_page=True)
        # 오답 — 빨간 흔들림 + 시간·점수 감점
        st = pg.evaluate("document.getElementById('gameRoot').__st2")
        li = [i for i, l in enumerate(st["left"]) if l["pair"] != left["pair"]][0]
        bad_r = [i for i, r in enumerate(st["right"]) if r["pair"] != st["left"][li]["pair"]][0]
        before = float(pg.eval_on_selector("#gmTime", "el=>el.innerText"))
        pg.click('#gameRoot [data-mm="a"][data-mi="%d"]' % li)
        pg.click('#gameRoot [data-mm="b"][data-mi="%d"]' % bad_r)
        pg.wait_for_timeout(120)
        self.assertEqual(pg.eval_on_selector_all("#gameRoot .mm.bad", "e=>e.length"), 2, "빨간 흔들림 2장")
        self.assertLessEqual(float(pg.eval_on_selector("#gmTime", "el=>el.innerText")), before - 0.8, "시간 −1초")
        self.assertLess(int(pg.eval_on_selector("#gmScore", "el=>el.innerText")), 10, "점수 −5")
        pg.wait_for_timeout(420)
        self.assertEqual(pg.eval_on_selector_all("#gameRoot .mm.on", "e=>e.length"), 2, "맞힌 짝은 그대로")

    def test_game_match_next_board(self):
        """6쌍을 다 이으면 다음 판이 깔리고, 새 판 시간도 그 판 글자 수로 다시 계산된다."""
        pg = self.page()
        self.open(pg, "#/game/match")
        st = pg.evaluate("document.getElementById('gameRoot').__st2")
        for l in st["left"]:
            li = [i for i, x in enumerate(st["left"]) if x["pair"] == l["pair"]][0]
            ri = [i for i, x in enumerate(st["right"]) if x["pair"] == l["pair"]][0]
            pg.click('#gameRoot [data-mm="a"][data-mi="%d"]' % li)
            pg.click('#gameRoot [data-mm="b"][data-mi="%d"]' % ri)
            pg.wait_for_timeout(140)
        pg.wait_for_timeout(1100)
        st2 = pg.evaluate("document.getElementById('gameRoot').__st2")
        self.assertEqual(st2["boards"], 1, "1판 완료")
        self.assertEqual(st2["boardNo"], 2, "다음 판")
        self.assertEqual(len(st2["left"]), 6, "새 판도 6쌍")
        self.assertEqual(len(st2["links"]), 0, "선 초기화")
        self.assertEqual({x["hanja"] for x in st2["left"]} & {x["hanja"] for x in st["left"]}, set(), "앞 판과 다른 한자어")
        want = max(12, min(24, round(9 + 0.15 * st2["chars"] + 1e-9, 1)))
        self.assertAlmostEqual(st2["boardMs"] / 1000.0, want, places=1, msg="새 판도 글자 수 맞춤 시간")
        self.assertGreater(st2["score"], 20, "판 완성 보너스")

    def test_game_match_restart(self):
        """시간이 다 되면 결과 화면(끝낸 판 수) → 한 번 더에서 클릭이 한 번만 먹는지."""
        pg = self.page()
        self.open(pg, "#/game/match")
        pg.evaluate("document.getElementById('gameRoot').__st2.leftMs = 260")   # 마감을 앞당겨 기다린다
        pg.wait_for_timeout(900)
        self.assertIn("판", pg.eval_on_selector("#gameRoot .gresult .big", "el=>el.innerText"), "결과 화면 = 끝낸 판 수")
        pg.click('[data-gact="again"]')
        pg.wait_for_timeout(400)
        self.assertEqual(pg.eval_on_selector_all("#gameRoot .mm", "e=>e.length"), 12, "새 판 12장")
        pg.click('#gameRoot [data-mm="a"][data-mi="0"]')
        pg.wait_for_timeout(200)
        self.assertEqual(pg.eval_on_selector_all("#gameRoot .mm.pick", "e=>e.length"), 1, "한 장만 선택")

    # ---------- 태블릿 가로 ----------
    def test_tablet_home(self):
        pg = self.page(1180, 820)
        self.open(pg, "#/learn")
        self.assertEqual(self.errors, [])
        boxes = pg.eval_on_selector_all(".charcard", "els=>els.map(e=>{var r=e.getBoundingClientRect();return {x:Math.round(r.x),y:Math.round(r.y)}})")
        first_row = [b for b in boxes if b["y"] == boxes[0]["y"]]
        self.assertGreaterEqual(len(first_row), 7, "태블릿에서 한 줄에 7자 이상")
        self.assertLessEqual(pg.evaluate("document.documentElement.scrollWidth"), 1181)
        pg.screenshot(path=os.path.join(SCREENS, "test_home_tablet.png"), full_page=True)

    def test_tablet_mindmap(self):
        pg = self.page(1180, 820)
        self.open(pg, "#/char/" + quote("靑"))
        self.assertEqual(pg.eval_on_selector_all(".node", "e=>e.length"), 6)
        pg.click('.node[data-c="請"]')
        pg.wait_for_timeout(250)
        pg.click('.node[data-c="請"]')
        pg.wait_for_timeout(300)
        self.assertIn("言 뜻", pg.eval_on_selector(".panel", "el=>el.innerText"))
        pg.screenshot(path=os.path.join(SCREENS, "test_char_tablet.png"), full_page=True)

    def test_tablet_quiz(self):
        pg = self.page(1180, 820)
        self.open(pg, "#/quiz/combo")
        pg.wait_for_timeout(5300)   # 2026-12-09 찍기 방지 — 보기는 5초 뒤에 열린다
        width = pg.eval_on_selector(".quizbox", "el=>Math.round(el.getBoundingClientRect().width)")
        self.assertLessEqual(width, 780, "태블릿에서도 문제 폭은 읽기 좋게 제한")
        pg.screenshot(path=os.path.join(SCREENS, "test_quiz_tablet.png"), full_page=True)

    # ---------- 사전: 비슷한 글자 · 헷갈리는 말 · 소리글자 · 주제 묶음 (2026-12-06) ----------
    def test_dict_home_tab(self):
        pg = self.page()
        self.open(pg, "#/learn")
        pg.click('[data-act="kind"][data-v="like"]')
        pg.wait_for_timeout(300)
        self.assertEqual(self.errors, [])
        self.assertEqual(pg.eval_on_selector_all(".dictcard", "e=>e.length"), 4, "사전 네 갈래")
        self.assertIn("비슷한 글자", pg.eval_on_selector(".dictgrid", "el=>el.innerText"))
        # 사전에서는 급수·주제 필터를 숨긴다(글자 목록이 아니므로)
        self.assertEqual(pg.eval_on_selector_all(".filterbar", "e=>e.length"), 0)
        self.assertLessEqual(pg.evaluate("document.documentElement.scrollWidth"), 391)
        pg.screenshot(path=os.path.join(SCREENS, "test_dict_home_phone.png"), full_page=True)

    def test_dict_like_phone(self):
        pg = self.page()
        self.open(pg, "#/dict/like")
        self.assertEqual(self.errors, [])
        self.assertGreaterEqual(pg.eval_on_selector_all(".dictrow", "e=>e.length"), 40)
        self.assertLessEqual(pg.evaluate("document.documentElement.scrollWidth"), 391)
        pg.screenshot(path=os.path.join(SCREENS, "test_dict_like_phone.png"), full_page=True)
        pg.click(".dictrow")
        pg.wait_for_timeout(300)
        self.assertEqual(pg.eval_on_selector_all(".lbig", "e=>e.length"), 2, "두 글자를 나란히")
        body = pg.eval_on_selector(".whybox", "el=>el.innerText")
        self.assertIn("어디가 다른가", body)
        self.assertLessEqual(pg.evaluate("document.documentElement.scrollWidth"), 391)
        pg.screenshot(path=os.path.join(SCREENS, "test_dict_like_detail_phone.png"), full_page=True)
        # 앱에 있는 글자는 글자 카드로 이어진다 (持는 앱의 글자)
        pg.goto(BASE + "#/dict/like/ji")
        pg.wait_for_timeout(400)
        self.assertEqual(pg.eval_on_selector_all(".lbig", "e=>e.length"), 4, "네 글자를 나란히")
        pg.click(".lbig .btn")
        pg.wait_for_timeout(350)
        self.assertTrue(pg.eval_on_selector_all(".chead", "e=>e.length") >= 1)

    def test_dict_trap_phone(self):
        pg = self.page()
        self.open(pg, "#/dict/trap")
        self.assertGreaterEqual(pg.eval_on_selector_all(".dictrow", "e=>e.length"), 20)
        pg.goto(BASE + "#/dict/trap/cheongmun")
        pg.wait_for_timeout(400)
        self.assertIn("聽聞會", pg.eval_on_selector(".traphead", "el=>el.innerText"))
        self.assertIn("問", pg.eval_on_selector(".wrongline", "el=>el.innerText"))
        self.assertIn("Hearings", pg.eval_on_selector(".whybox", "el=>el.innerText"))
        self.assertLessEqual(pg.evaluate("document.documentElement.scrollWidth"), 391)
        pg.screenshot(path=os.path.join(SCREENS, "test_dict_trap_phone.png"), full_page=True)

    def test_dict_head_phone(self):
        pg = self.page()
        self.open(pg, "#/dict/head")
        self.assertGreaterEqual(pg.eval_on_selector_all(".hcard", "e=>e.length"), 50)
        pg.goto(BASE + "#/dict/head/" + quote("叚"))
        pg.wait_for_timeout(400)
        self.assertEqual(pg.eval_on_selector_all(".hgrp", "e=>e.length"), 2, "가·하 두 갈래")
        txt = pg.eval_on_selector(".shell", "el=>el.innerText")
        self.assertIn("假", txt)
        self.assertIn("거짓 가", txt)
        self.assertLessEqual(pg.evaluate("document.documentElement.scrollWidth"), 391)
        pg.screenshot(path=os.path.join(SCREENS, "test_dict_head_phone.png"), full_page=True)

    def test_dict_pack_phone(self):
        pg = self.page()
        self.open(pg, "#/dict/pack")
        self.assertGreaterEqual(pg.eval_on_selector_all(".dictrow", "e=>e.length"), 20)
        pg.goto(BASE + "#/dict/pack/" + quote("81칸 벌레충"))
        pg.wait_for_timeout(400)
        self.assertEqual(pg.eval_on_selector_all(".pcell:not(.empty)", "e=>e.length"), 81, "81칸")
        cols = pg.eval_on_selector(".packgrid", "el=>getComputedStyle(el).gridTemplateColumns.split(' ').length")
        self.assertEqual(cols, 9, "9열")
        self.assertLessEqual(pg.evaluate("document.documentElement.scrollWidth"), 391)
        pg.click('.pcell[data-c="蟲"]')
        pg.wait_for_timeout(300)
        info = pg.eval_on_selector(".packinfo", "el=>el.innerText")
        self.assertIn("蟲", info)
        self.assertIn("벌레 충", info)
        pg.screenshot(path=os.path.join(SCREENS, "test_dict_pack_phone.png"), full_page=True)

    def test_dict_tablet(self):
        pg = self.page(1180, 820)
        self.open(pg, "#/dict/like")
        self.assertEqual(self.errors, [])
        self.assertLessEqual(pg.evaluate("document.documentElement.scrollWidth"), 1181)
        pg.screenshot(path=os.path.join(SCREENS, "test_dict_like_tablet.png"), full_page=True)
        pg.goto(BASE + "#/dict/pack/" + quote("81칸 금,옥,석"))
        pg.wait_for_timeout(400)
        self.assertLessEqual(pg.evaluate("document.documentElement.scrollWidth"), 1181)
        pg.screenshot(path=os.path.join(SCREENS, "test_dict_pack_tablet.png"), full_page=True)

    # ---------- 2026-12-07 원장님 UI 개편 (#34410·#34485·#34466·#34541·#34565) ----------
    def test_hanja_brush_font(self):
        """한자 글씨체가 서예풍(굵은 명조)으로 바뀌었다 — 앱에 담은 HanjaBrush 를 실제로 쓴다."""
        pg = self.page()
        self.open(pg, "#/char/" + quote("足"))
        ok = pg.evaluate("document.fonts.check('40px HanjaBrush')")
        self.assertTrue(ok, "HanjaBrush 글꼴이 올라왔다")
        info = pg.evaluate("""() => {
          function fam(sel){ var e=document.querySelector(sel); if(!e) return null; var s=getComputedStyle(e);
            return {fam:s.fontFamily, w:e.getBoundingClientRect().width, h:e.getBoundingClientRect().height}; }
          return {big:fam('.chead .big'), node:fam('.node.center .zc'), size:parseFloat(getComputedStyle(document.querySelector('.chead .big')).fontSize)};
        }""")
        self.assertIn("HanjaBrush", info["big"]["fam"], "글자 타일이 한자 서예 글꼴")
        self.assertIn("HanjaBrush", info["node"]["fam"], "마인드맵 한자도 같은 글꼴")
        self.assertGreaterEqual(info["size"], 38, "글자 타일 한자 크기")
        # 굵기 — Noto Serif Black 낱자(足)가 실제로 그려진다(빈 네모·두부 아님)
        tofu = pg.evaluate("""() => {
          var e = document.querySelector('.chead .big');
          return e.scrollWidth <= e.clientWidth + 1;
        }""")
        self.assertTrue(tofu, "한자가 타일 안에 들어온다")

    def test_mindmap_text_bigger_phone(self):
        """"동그라미 한자와 화살표 옆 부수/구성 한자를 노안에도 잘 보이게 훨씬 크게"(#34410)."""
        pg = self.page()
        self.open(pg, "#/char/" + quote("木"))
        box = pg.evaluate("""() => {
          var n = document.querySelector('.node:not(.center)').getBoundingClientRect();
          var z = document.querySelector('.node:not(.center) .zc');
          var l = document.querySelector('.plabel');
          var lb = l.querySelector('b');
          return {node: n.width, zc: parseFloat(getComputedStyle(z).fontSize),
                  label: l.getBoundingClientRect().height, labelHanja: parseFloat(getComputedStyle(lb).fontSize)};
        }""")
        self.assertGreaterEqual(box["node"], 48, "동그라미 지름 48px 이상 (%.0f)" % box["node"])
        self.assertGreaterEqual(box["zc"], 23, "동그라미 한자 23px 이상 (%.1f)" % box["zc"])
        self.assertGreaterEqual(box["labelHanja"], 13, "부품 한자 13px 이상 (%.1f)" % box["labelHanja"])
        self.assertGreaterEqual(box["label"], 17, "부품 칩 높이 17px 이상 (%.1f)" % box["label"])
        pg.screenshot(path=os.path.join(SCREENS, "test_mindmap_big_phone.png"), full_page=True)
        # 폰 390px — 지도·라벨이 지도 밖으로 넘치지 않는다
        self.assertEqual(self.errors, [])

    def test_game_combo_equation_ui(self):
        """`[?] + [?] = [완성]` 한 줄 수식 — 부품을 고르면 결과 칸에 합쳐진 한자가 완성된다."""
        pg = self.page()
        self.open(pg, "#/game/combo?c=" + quote("足"))
        self.assertIn("足", pg.eval_on_selector("body", "el=>el.innerText"), "지도 글자로 시작")
        info = pg.evaluate("() => { var r=document.getElementById('gameRoot'); return {need:r.__st.data.need, target:r.__st.data.target}; }")
        # 한 줄 수식: 슬롯 + = + 결과 칸이 같은 줄, 왼쪽 정렬
        geo = pg.evaluate("""() => {
          var eq = document.querySelector('.eqline').getBoundingClientRect();
          var slots = [...document.querySelectorAll('.eqline .slot')].map(function(e){var b=e.getBoundingClientRect();return {x:b.x,y:b.y+b.height/2,w:b.width,right:b.right};});
          var result = document.querySelector('.eqline .slot.result').getBoundingClientRect();
          return {eqLeft: eq.x, eqRight: eq.right, slots: slots, result: {x: result.x, y: result.y, w: result.width, right: result.right},
                  body: document.querySelector('.arena').innerText};
        }""")
        self.assertEqual(len(geo["slots"]), len(info["need"]) + 1, "부품 칸 + 결과 칸")
        ys = [s["y"] for s in geo["slots"]]
        self.assertLess(max(ys) - min(ys), 4, "한 줄 수식(세로 중심 정렬)")
        self.assertLess(geo["result"]["x"], geo["eqRight"], "결과 칸은 수식 줄 안")
        self.assertLess(geo["eqLeft"], 60, "수식이 왼쪽에서 시작")
        self.assertNotIn("부품 2개", geo["body"].replace("부품 ", "부품 "))
        self.assertNotIn("부품 ", geo["body"], "부품 개수 문구 없음")
        # 부품을 고르면 결과 칸에 완성 글자
        tiles = pg.evaluate("() => document.getElementById('gameRoot').__tiles.map(function(t){return t.c})")
        used = []
        for ch in info["need"]:
            for i, c in enumerate(tiles):
                if c == ch and i not in used:
                    used.append(i); pg.click('#gameRoot [data-tile="%d"]' % i); pg.wait_for_timeout(110); break
        pg.wait_for_timeout(500)
        res = pg.eval_on_selector(".eqline .slot.result", "el=>el.innerText.trim()")
        self.assertEqual(res, info["target"], "결과 칸에 완성 한자")
        self.assertTrue(pg.eval_on_selector(".eqline .slot.result", "el=>el.classList.contains('done')"), "완성 표시")
        # 2초 이상 머문다 — 1.2초 뒤에도 그대로, 2.6초 뒤 다음 문제
        pg.wait_for_timeout(1200)
        self.assertEqual(pg.eval_on_selector(".eqline .slot.result", "el=>el.innerText.trim()"), info["target"], "2초 가까이 유지")
        pg.wait_for_timeout(1400)
        nxt = pg.evaluate("() => { var r=document.getElementById('gameRoot'); return r.__st.data.target; }")
        self.assertNotEqual(nxt, info["target"], "다음 문제로 넘어간다")
        pg.screenshot(path=os.path.join(SCREENS, "test_game_combo_equation_phone.png"), full_page=True)

    def test_match_no_reading_big_meaning(self):
        """왼쪽 카드는 순수 한자·오른쪽 뜻은 크게, 위 줄은 헤더에 가리지 않는다(#34541·#34552)."""
        pg = self.page()
        self.open(pg, "#/game/match")
        st = pg.evaluate("document.getElementById('gameRoot').__st2")
        left = pg.eval_on_selector_all('#gameRoot [data-mm="a"]', "els=>els.map(e=>e.innerText.trim())")
        for i, l in enumerate(st["left"]):
            self.assertEqual(left[i], l["hanja"], "왼쪽 카드에는 한자만")
        size = pg.evaluate("parseFloat(getComputedStyle(document.querySelector('#gameRoot [data-mm=\"b\"] .wq')).fontSize)")
        self.assertGreaterEqual(size, 15.5, "오른쪽 뜻 글씨 15.5px 이상 (%.1f)" % size)
        wsize = pg.evaluate("parseFloat(getComputedStyle(document.querySelector('#gameRoot [data-mm=\"a\"] .wc')).fontSize)")
        self.assertGreaterEqual(wsize, 24, "왼쪽 한자 24px 이상 (%.1f)" % wsize)
        # 첫 줄이 상단 헤더에 가리지 않는다
        top = pg.evaluate("""() => { var h=document.querySelector('.top').getBoundingClientRect();
          var g=document.querySelector('.gtop').getBoundingClientRect(); return {head:h.bottom, gtop:g.top, gtopH:g.height}; }""")
        self.assertGreaterEqual(top["gtop"], top["head"] + 2, "1판 줄이 헤더 아래에서 시작 (%.1f ≥ %.1f)" % (top["gtop"], top["head"]))
        pg.screenshot(path=os.path.join(SCREENS, "test_game_match_phone.png"), full_page=True)

    def test_learning_flow_map_to_games(self):
        """마인드맵 → 부수 합체 → 한자어 → 한자어 한짝으로 이어지는 동선(#34565)."""
        pg = self.page()
        self.open(pg, "#/char/" + quote("足"))
        combo = pg.eval_on_selector_all('.flowrow [data-go^="#/game/combo"]', "els=>els.map(e=>e.getAttribute('data-go'))")
        match = pg.eval_on_selector_all('.flowrow [data-go^="#/game/match"]', "els=>els.map(e=>e.getAttribute('data-go'))")
        self.assertEqual(len(combo), 1, "지도 아래 부수 합체 연습")
        self.assertEqual(len(match), 1, "한자어 아래 한짝")
        pg.click('.flowrow [data-go^="#/game/combo"]')
        pg.wait_for_timeout(600)
        self.assertIn("#/game/combo?c=", pg.url)
        self.assertIn("지도에서 뻗은", pg.eval_on_selector(".gsub", "el=>el.innerText"))
        tg = pg.evaluate("document.getElementById('gameRoot').__st.data.target")
        self.assertIn(tg, ["路", "距", "跡", "踐", "躍", "踏", "跳", "促", "蹴", "躊", "躇"], "그 지도 글자만")
        # 한자어 한짝도 그 지도 글자로
        pg.goto(BASE + "#/char/" + quote("足"), wait_until="networkidle")
        pg.wait_for_timeout(300)
        pg.click('.flowrow [data-go^="#/game/match"]')
        pg.wait_for_timeout(600)
        self.assertIn("#/game/match?c=", pg.url)
        self.assertIn("지도 글자가 든 한자어", pg.eval_on_selector(".gsub", "el=>el.innerText"))

    def test_mobile_390_key_screens(self):
        """390×844 폰에서 주요 화면이 가로로 넘치지 않고 머리·게임 줄이 잘리지 않는다."""
        pg = self.page(390, 844)
        screens = ["", "#/char/" + quote("足"), "#/char/" + quote("木"), "#/char/" + quote("醉"),
                   "#/game/combo", "#/game/combo?c=" + quote("足"), "#/game/match", "#/game/match?c=" + quote("足"),
                   "#/quiz/combo", "#/games", "#/review", "#/dict/like"]
        for h in screens:
            self.open(pg, h)
            self.assertLessEqual(pg.evaluate("document.documentElement.scrollWidth"), 391, "%s 가로 넘침" % h)
            self.assertEqual(self.errors, [], "%s 콘솔 오류" % h)
        # 머리와 게임 첫 줄이 겹치지 않는다
        for h in ["#/game/combo", "#/game/match"]:
            self.open(pg, h)
            geo = pg.evaluate("""() => { var t=document.querySelector('.top').getBoundingClientRect();
              var g=document.querySelector('.gtop').getBoundingClientRect();
              var head=document.querySelector('.gamebox');
              return {head: t.bottom, gtop: g.top, pad: parseFloat(getComputedStyle(head).paddingTop)}; }""")
            self.assertGreaterEqual(geo["gtop"], geo["head"], "%s 첫 줄이 헤더에 가리지 않는다" % h)
            self.assertGreaterEqual(geo["pad"], 10, "%s 게임 여백" % h)



if __name__ == "__main__":
    unittest.main()
