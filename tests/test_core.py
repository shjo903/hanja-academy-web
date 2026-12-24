# -*- coding: utf-8 -*-
"""핵심 로직 검사 — 급수 필터 · 마인드맵 · 조합식 문제 · 문맥 문제 · 복습 일정."""
import json
import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from harness import make_ctx, js, j  # noqa: E402


class CoreTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.ctx = make_ctx()

    # ---------- 급수 상한 ----------
    def test_grade_cap(self):
        self.assertTrue(js(self.ctx, "HanjaCore.passesGrade({c:'木',g:8}, 8)"))
        self.assertFalse(js(self.ctx, "HanjaCore.passesGrade({c:'鬼',g:2}, 3)"))
        self.assertTrue(js(self.ctx, "HanjaCore.passesGrade({c:'鬼',g:2}, 2)"))
        self.assertTrue(js(self.ctx, "HanjaCore.passesGrade({c:'鬼',g:2}, 'all')"))

    def test_grade_cap_filters_list(self):
        cnt8 = js(self.ctx, "HanjaCore.list({cap:8}).length")
        cntall = js(self.ctx, "HanjaCore.all().length")
        self.assertLess(cnt8, cntall)
        self.assertTrue(js(self.ctx, "HanjaCore.list({cap:8}).every(function(e){return e.g>=8})"))
        # 8급 상한 → 8급만, 3급 상한 → 2급(鬼·魅)은 빠진다
        self.assertTrue(all(e["g"] == 8 for e in j(self.ctx, "HanjaCore.list({cap:8})")))
        chars3 = {e["c"] for e in j(self.ctx, "HanjaCore.list({cap:3})")}
        self.assertNotIn("鬼", chars3)
        self.assertNotIn("魅", chars3)

    def test_list_easy_first(self):
        gs = [e["g"] for e in j(self.ctx, "HanjaCore.list({})")]
        self.assertEqual(gs, sorted(gs, reverse=True), "급수가 쉬운(8급) 순서로 정렬")

    def test_theme_filter(self):
        nature = j(self.ctx, "HanjaCore.list({theme:'nature'})")
        self.assertTrue(nature)
        self.assertTrue(all(e["th"] == "nature" for e in nature))

    # ---------- 마인드맵 ----------
    def test_mindmap_role_split(self):
        all_br = j(self.ctx, "HanjaCore.mindmap('木','all').branches.map(function(b){return b.entry.c})")
        mean_br = j(self.ctx, "HanjaCore.mindmap('木','뜻').branches.map(function(b){return b.entry.c})")
        sound_br = j(self.ctx, "HanjaCore.mindmap('木','소리').branches.map(function(b){return b.entry.c})")
        self.assertEqual(sound_br, ["沐"])
        self.assertEqual(sorted(mean_br + sound_br), sorted(all_br))

    def test_mindmap_unknown(self):
        self.assertEqual(js(self.ctx, "HanjaCore.mindmap('X')"), None)
        # 데이터에 없는 부품 낱자도 소리 트랙으로 열린다
        self.assertTrue(js(self.ctx, "HanjaCore.mindmap('寺') !== null"))
        self.assertEqual(j(self.ctx, "HanjaCore.mindmap('寺').branches.map(function(b){return b.entry.c})"), ["時", "持"])

    def test_sound_centers(self):
        top = j(self.ctx, "HanjaCore.soundCenters()")[0]
        self.assertEqual(top["entry"]["c"], "靑")
        self.assertEqual(top["entry"]["eum"], "청")
        self.assertEqual(top["count"], 5)

    # ---------- 마인드맵 배치(다단계·정N각형·화살표) ----------
    def test_mind_layout_multilevel(self):
        lay = j(self.ctx, "HanjaCore.mindLayout('足')")
        nodes = {n["c"]: n for n in lay["nodes"]}
        self.assertEqual(nodes["路"]["depth"], 1)
        self.assertEqual(nodes["露"]["depth"], 2)
        r1 = ((nodes["路"]["x"] - 50) ** 2 + (nodes["路"]["y"] - 50) ** 2) ** 0.5
        r2 = ((nodes["露"]["x"] - 50) ** 2 + (nodes["露"]["y"] - 50) ** 2) ** 0.5
        self.assertGreater(r2, r1, "露는 路 바깥(2단계)에 놓인다")
        self.assertEqual(lay["maxDepth"], 2)

        mok = j(self.ctx, "HanjaCore.mindLayout('木')")
        names = {n["c"]: n for n in mok["nodes"]}
        self.assertEqual(names["森"]["depth"], 2)
        # 林 → 森 줄기는 林 위치에서 다시 뻗는다
        lab = [x for x in mok["labels"] if x["owner"] == "森"][0]
        self.assertEqual(lab["c"], "木")
        self.assertEqual(lab["depth"], 2)

    def test_polygon_vertices_and_line_starts(self):
        """가운데 다각형은 갈래 수만큼의 정N각형이고, 줄은 꼭짓점에서 정확히 출발한다.

        2026-12-07 — 갈래가 8개를 넘으면 한 판에 8개씩 나눠 그린다(쪽 넘김).
        """
        for center, n in [("足", 8), ("門", 3), ("木", 7), ("酒", 5), ("日", 8)]:
            lay = j(self.ctx, "HanjaCore.mindLayout('%s')" % center)
            self.assertEqual(len(lay["center"]["poly"]), n, "%s: %d각형" % (center, n))
            verts = {(round(p["x"], 1), round(p["y"], 1)) for p in lay["center"]["poly"]}
            d1 = [l for l in lay["links"] if l["depth"] == 1 and l["type"] == "derive"]
            self.assertTrue(d1, center)
            for l in d1:
                self.assertIn((round(l["x1"], 1), round(l["y1"], 1)), verts, "%s: 줄이 꼭짓점에서 출발" % center)
            # 꼭짓점은 중심에서 같은 거리(정N각형)
            rads = [((p["x"] - 50) ** 2 + (p["y"] - 50) ** 2) ** 0.5 for p in lay["center"]["poly"]]
            self.assertLess(max(rads) - min(rads), 0.05, "%s: 정N각형 반지름 동일" % center)

    def test_layout_link_labels(self):
        lay = j(self.ctx, "HanjaCore.mindLayout('木')")
        by_owner = {x["owner"]: x for x in lay["labels"]}
        self.assertEqual([by_owner["休"]["c"], by_owner["休"]["hun"], by_owner["休"]["eum"]], ["人", "사람", "인"])
        self.assertEqual([by_owner["沐"]["c"], by_owner["沐"]["hun"]], ["水", "물"])
        self.assertEqual(by_owner["沐"]["role"], "뜻", "沐에서 더해진 水는 뜻 역할")

        jok = {x["owner"]: x for x in j(self.ctx, "HanjaCore.mindLayout('足')")["labels"]}
        self.assertEqual([jok["路"]["c"], jok["路"]["hun"], jok["路"]["eum"]], ["各", "각각", "각"])
        self.assertEqual([jok["露"]["c"], jok["露"]["hun"]], ["雨", "비"])

    def test_layout_arrow_direction(self):
        """酉 → 酒는 가운데로 들어오고, 酒 → 醉는 바깥으로 나간다."""
        lay = j(self.ctx, "HanjaCore.mindLayout('酒')")
        nodes = {n["c"]: n for n in lay["nodes"]}
        arrows = {a["owner"]: a for a in lay["arrows"]}

        def tip(a):
            first = a["points"].split(" ")[0].split(",")
            return float(first[0]), float(first[1])

        def dist(pt):
            return ((pt[0] - 50) ** 2 + (pt[1] - 50) ** 2) ** 0.5

        self.assertEqual(arrows["酉"]["type"], "origin")
        self.assertLess(dist(tip(arrows["酉"])), dist((nodes["酉"]["x"], nodes["酉"]["y"])), "어원 화살표는 가운데(酒) 쪽")
        self.assertLess(dist(tip(arrows["酉"])), lay["center"]["rp"] + 1.5, "어원 화살촉은 다각형 곁")
        self.assertEqual(arrows["醉"]["type"], "derive")
        self.assertGreater(dist(tip(arrows["醉"])), lay["center"]["rp"] + 8, "파생 화살표는 바깥")

    def test_layout_no_overlap(self):
        """모든 중심 글자의 지도에서 노드끼리 겹치지 않고 화면 안에 들어온다."""
        centers = j(self.ctx, "HanjaCore.all().filter(function(e){return HanjaCore.hubChildren(e.c,'all').length>0}).map(function(e){return e.c})")
        self.assertGreaterEqual(len(centers), 25)
        for c in centers:
            lay = j(self.ctx, "HanjaCore.mindLayout('%s')" % c)
            ns = lay["nodes"]
            for n in ns:
                self.assertTrue(5 <= n["x"] <= 95 and 4 <= n["y"] <= 96, "%s/%s 좌표 %s,%s" % (c, n["c"], n["x"], n["y"]))
            for i in range(len(ns)):
                for k in range(i + 1, len(ns)):
                    d = ((ns[i]["x"] - ns[k]["x"]) ** 2 + (ns[i]["y"] - ns[k]["y"]) ** 2) ** 0.5
                    self.assertGreater(d, (ns[i]["half"] + ns[k]["half"]) * 0.95, "%s: %s·%s 겹침 %.1f" % (c, ns[i]["c"], ns[k]["c"], d))

    # ---------- 줄 옆 부품 칩(2026-12-05 피드백) ----------
    @staticmethod
    def _tag_support(lb, ux, uy):
        """칩이 줄에 딱 붙을 때 중심에서 줄까지의 거리(축정렬 상자의 지지함수)"""
        nx, ny = -uy, ux
        return abs(nx) * lb["w"] / 2 + abs(ny) * lb["h"] / 2

    def test_layout_tag_beside_own_line(self):
        """부품 칩이 줄 위를 덮지 않고, 줄 바로 옆(또는 자식 동그라미 바깥)에 붙어 있다.

        2026-12-07 — 갈래가 늘어 자리가 모자라면 칩을 줄 바로 옆에 두거나,
        화살표를 그대로 이어 간 자식 바깥에 둔다. 어느 쪽이든 줄·화살촉을 가리지 않는다.
        """
        centers = j(self.ctx, "HanjaCore.all().filter(function(e){return HanjaCore.hubChildren(e.c,'all').length>0}).map(function(e){return e.c})")
        checked = 0
        for c in centers:
            for reveal in [False, True]:
                expr = "HanjaCore.mindLayout('%s','all',%s)" % (c, "function(){return true}" if reveal else "undefined")
                lay = j(self.ctx, expr)
                links = {l["owner"]: l for l in lay["links"]}
                for lb in lay["labels"]:
                    L = links[lb["owner"]]
                    dx, dy = L["x2"] - L["x1"], L["y2"] - L["y1"]
                    D = (dx * dx + dy * dy) ** 0.5 or 1
                    ux, uy = dx / D, dy / D
                    d = abs((lb["x"] - L["x1"]) * -uy + (lb["y"] - L["y1"]) * ux)
                    along = (lb["x"] - L["x1"]) * ux + (lb["y"] - L["y1"]) * uy
                    sup = self._tag_support(lb, ux, uy)
                    if along > D + 0.5:
                        # 자식 동그라미 바깥 — 줄이 끝난 뒤라 덮을 줄이 없다
                        self.assertGreaterEqual(along - D, sup - 0.15, "%s/%s(%s): 칩이 줄 끝에 걸림" % (c, lb["owner"], lb["c"]))
                    elif along < -0.5:
                        # 어원 글자 바깥 — 줄이 시작되기 전이라 덮을 줄이 없다
                        self.assertGreaterEqual(-along, sup - 0.15, "%s/%s(%s): 칩이 줄 시작에 걸림" % (c, lb["owner"], lb["c"]))
                    else:
                        self.assertGreaterEqual(d, sup - 0.15,
                            "%s/%s(%s): 칩이 줄을 덮음 d=%.2f sup=%.2f" % (c, lb["owner"], lb["c"], d, sup))
                        self.assertLessEqual(d, sup + 1.2,
                            "%s/%s(%s): 칩이 줄에서 떨어짐 d=%.2f sup=%.2f" % (c, lb["owner"], lb["c"], d, sup))
                    checked += 1
        self.assertGreaterEqual(checked, 120, "칩 %d개를 확인" % checked)

    def test_layout_tag_no_collision(self):
        """칩은 노드·다른 줄·다른 칩을 가리지 않고 지도 밖으로 나가지도 않는다."""
        centers = j(self.ctx, "HanjaCore.all().filter(function(e){return HanjaCore.hubChildren(e.c,'all').length>0}).map(function(e){return e.c})")

        def rect_pt_dist(b, px, py):
            ddx = max(b["x"] - b["w"] / 2 - px, 0, px - (b["x"] + b["w"] / 2))
            ddy = max(b["y"] - b["h"] / 2 - py, 0, py - (b["y"] + b["h"] / 2))
            return (ddx * ddx + ddy * ddy) ** 0.5

        def rect_seg_dist(b, x1, y1, x2, y2):
            return min(rect_pt_dist(b, x1 + (x2 - x1) * i / 30, y1 + (y2 - y1) * i / 30) for i in range(31))

        for c in centers:
            for reveal in [False, True]:
                expr = "HanjaCore.mindLayout('%s','all',%s)" % (c, "function(){return true}" if reveal else "undefined")
                lay = j(self.ctx, expr)
                for lb in lay["labels"]:
                    self.assertTrue(-0.01 <= lb["x"] - lb["w"] / 2 and lb["x"] + lb["w"] / 2 <= 100.01, "%s/%s x 넘침" % (c, lb["owner"]))
                    self.assertTrue(-0.01 <= lb["y"] - lb["h"] / 2 and lb["y"] + lb["h"] / 2 <= 100.01, "%s/%s y 넘침" % (c, lb["owner"]))
                    for nd in lay["nodes"]:
                        self.assertGreaterEqual(rect_pt_dist(lb, nd["x"], nd["y"]), nd["half"] - 0.05,
                            "%s: 칩 %s 가 노드 %s 를 덮음" % (c, lb["owner"], nd["c"]))
                    for L in lay["links"]:
                        if L["owner"] == lb["owner"]:
                            continue
                        self.assertGreaterEqual(rect_seg_dist(lb, L["x1"], L["y1"], L["x2"], L["y2"]), 0.14,
                            "%s: 칩 %s 가 %s 줄을 덮음" % (c, lb["owner"], L["owner"]))
                labs = lay["labels"]
                for i in range(len(labs)):
                    for k in range(i + 1, len(labs)):
                        a, b = labs[i], labs[k]
                        hit = (a["x"] - a["w"] / 2 < b["x"] + b["w"] / 2 - 0.05 and b["x"] - b["w"] / 2 < a["x"] + a["w"] / 2 - 0.05 and
                               a["y"] - a["h"] / 2 < b["y"] + b["h"] / 2 - 0.05 and b["y"] - b["h"] / 2 < a["y"] + a["h"] / 2 - 0.05)
                        self.assertFalse(hit, "%s: 칩 %s·%s 겹침" % (c, a["owner"], b["owner"]))

    def test_layout_tag_on_arrow_right(self):
        """모든 마인드맵 화살표 칩이 진행 방향 오른쪽 법선 쪽에 붙고, 같은 공간에 두 칩이 몰리지 않는다.

        방사형 지도에서 칩을 화살표마다 왼쪽·오른쪽 번갈아 놓으면 인접한 두 화살표 사이
        같은 부채꼴에 칩 두 개가 마주 들어가 겹친다. 오른쪽 하나만 쓰면 부채꼴마다 하나씩이다.
        """
        centers = j(self.ctx, "HanjaCore.all().filter(function(e){return HanjaCore.hubChildren(e.c,'all').length>0}).map(function(e){return e.c})")
        self.assertGreaterEqual(len(centers), 25)
        roles = ["all", "뜻", "소리"]
        for c in centers:
            for role in roles:
                for reveal in [False, True]:
                    expr = "HanjaCore.mindLayout('%s','%s',%s)" % (c, role, "function(){return true}" if reveal else "undefined")
                    lay = j(self.ctx, expr)
                    if not lay:
                        continue
                    links = {l["owner"]: l for l in lay["links"]}
                    for lb in lay["labels"]:
                        L = links[lb["owner"]]
                        dx, dy = L["x2"] - L["x1"], L["y2"] - L["y1"]
                        D = (dx * dx + dy * dy) ** 0.5 or 1
                        ux, uy = dx / D, dy / D
                        # 진행 방향(부모 → 자식)을 기준으로 오른쪽 법선 (-uy, ux) 쪽 거리
                        side = (lb["x"] - L["x1"]) * -uy + (lb["y"] - L["y1"]) * ux
                        along = (lb["x"] - L["x1"]) * ux + (lb["y"] - L["y1"]) * uy
                        # 자식 동그라미 바깥(줄이 끝난 뒤)은 줄의 연장선 위에 둘 수 있다
                        if -0.5 <= along <= D + 0.5:
                            self.assertGreater(side, 1.0, "%s/%s(%s,%s): 칩이 화살표 왼쪽에 있음 side=%.2f" % (c, role, lb["owner"], lb["c"], side))
                    labs = lay["labels"]
                    for i in range(len(labs)):
                        for k in range(i + 1, len(labs)):
                            a, b = labs[i], labs[k]
                            gx = max(a["x"] - a["w"] / 2 - (b["x"] + b["w"] / 2), b["x"] - b["w"] / 2 - (a["x"] + a["w"] / 2))
                            gy = max(a["y"] - a["h"] / 2 - (b["y"] + b["h"] / 2), b["y"] - b["h"] / 2 - (a["y"] + a["h"] / 2))
                            self.assertGreaterEqual(max(gx, gy), 0.4,
                                "%s/%s: 칩 %s·%s 가 같은 공간에 몰림" % (c, role, a["owner"], b["owner"]))

    def test_layout_scale_when_crowded(self):
        """자리가 모자란 지도(酉→酒→醉·醒·酌·釀)는 노드를 줄여 그린다."""
        lay = j(self.ctx, "HanjaCore.mindLayout('酉')")
        self.assertLess(lay["scale"], 1, "酉 지도는 노드를 줄여야 자리가 난다")
        self.assertGreaterEqual(lay["scale"], 0.6, "너무 작아지지는 않는다")
        for c in ["木", "足", "酒", "日", "靑"]:
            self.assertEqual(j(self.ctx, "HanjaCore.mindLayout('%s')" % c)["scale"], 1, "%s는 그대로" % c)

    # ---------- ② 조합식 ----------
    def test_combo_question(self):
        q = j(self.ctx, "HanjaCore.comboQuestion(3)")
        self.assertEqual(q["type"], "combo")
        self.assertEqual(len(q["options"]), 4)
        keys = {o["hun"] + o["eum"] for o in q["options"]}
        self.assertEqual(len(keys), 4, "보기 훈음 중복 없음")
        self.assertEqual(q["options"][q["answer"]]["c"], q["char"])
        self.assertEqual(q["formula"].split(" + "), [c for c in q["comps"]])
        self.assertTrue(js(self.ctx, "HanjaCore.entry('%s').comps.length >= 2" % q["char"]))

    def test_combo_question_deterministic(self):
        a = j(self.ctx, "HanjaCore.comboQuestion(11).char")
        b = j(self.ctx, "HanjaCore.comboQuestion(11).char")
        self.assertEqual(a, b)

    def test_combo_question_respects_cap(self):
        for seed in range(20):
            q = j(self.ctx, "HanjaCore.comboQuestion(%d,{cap:3})" % seed)
            self.assertGreaterEqual(js(self.ctx, "HanjaCore.entry('%s').g" % q["char"]), 3, q["char"])
            for o in q["options"]:
                self.assertGreaterEqual(js(self.ctx, "HanjaCore.entry('%s').g" % o["c"]), 3, o["c"])

    def test_combo_question_forced_char(self):
        q = j(self.ctx, "HanjaCore.comboQuestion(5,{char:'森'})")
        self.assertEqual(q["char"], "森")
        self.assertEqual(q["formula"], "木 + 木 + 木")

    def test_combo_game_round(self):
        r = j(self.ctx, "HanjaCore.comboGameRound(9)")
        tiles = [t["c"] for t in r["tiles"]]
        for need in r["need"]:
            self.assertIn(need, tiles, "정답 부품이 타일 안에 있어야 함")
        self.assertGreaterEqual(len(tiles), len(r["need"]) + 2, "방해 타일 2개 이상")

    # ---------- ③ 한자어 ----------
    def test_words_for(self):
        ws = j(self.ctx, "HanjaCore.wordsFor('休').map(function(w){return w.hanja})")
        for w in ["休日", "休息", "休學", "休戰"]:
            self.assertIn(w, ws)

    def test_word_groups_fallback(self):
        g = j(self.ctx, "HanjaCore.wordGroups('花')")
        self.assertEqual(len(g), 1)
        self.assertGreaterEqual(len(g[0]["words"]), 1)
        self.assertFalse(js(self.ctx, "HanjaCore.hasWordGroups('花')"))

    # ---------- ④ 문맥 ----------
    def test_homophone_question(self):
        q = j(self.ctx, "HanjaCore.homophoneQuestion(0)")
        self.assertEqual(q["type"], "context")
        self.assertEqual(len(q["options"]), 2)
        self.assertEqual(q["options"][q["answer"]]["h"], "謝過")
        # 8개를 돌려도 안전
        for i in range(20):
            self.assertTrue(j(self.ctx, "HanjaCore.homophoneQuestion(%d)" % i)["word"])

    # ---------- 게임 ----------
    def test_match_pairs(self):
        pairs = j(self.ctx, "HanjaCore.matchPairs(1,6)")
        self.assertEqual(len(pairs), 6)
        self.assertEqual(len({p["hanja"] for p in pairs}), 6)
        self.assertTrue(all(len(p["parts"]) >= 2 for p in pairs))

    def test_match_time_by_chars(self):
        """6쌍 줄긋기 — 판 시간 = 9 + 0.15 × 글자수 (12~24초, 상한 30초)"""
        T = j(self.ctx, "HanjaCore.MATCH_TIME")
        self.assertEqual((T["base"], T["perChar"], T["min"], T["max"], T["cap"]), (9, 0.15, 12, 24, 30))
        self.assertEqual(T["perBoard"], 6)
        # 글자 수 = 한자어 + 읽기 + 뜻
        self.assertEqual(j(self.ctx, "HanjaCore.pairChars({hanja:'學校',read:'학교',mean:'학교'})"), 6)
        self.assertEqual(j(self.ctx, "HanjaCore.matchSec(0)"), 12)             # 짧은 판 = 최소
        self.assertAlmostEqual(j(self.ctx, "HanjaCore.matchSec(20)"), 12, places=2)
        self.assertAlmostEqual(j(self.ctx, "HanjaCore.matchSec(60)"), 18, places=2)   # 9 + 9
        self.assertAlmostEqual(j(self.ctx, "HanjaCore.matchSec(100)"), 24, places=2)  # 24 (상한)
        self.assertEqual(j(self.ctx, "HanjaCore.matchSec(100000)"), 24)               # 아무리 길어도 24
        # 판 = 6쌍 + 글자 수 + 시간을 함께 준다
        b = j(self.ctx, """(function(){
          var pairs = HanjaCore.matchPairs(7, 6);
          var b = HanjaCore.matchBoard(pairs);
          var sum = 0; pairs.forEach(function(p){ sum += HanjaCore.pairChars(p); });
          return {n: b.pairs.length, chars: b.chars, sum: sum, sec: b.sec, want: HanjaCore.matchSec(sum)};
        })()""")
        self.assertEqual((b["n"], b["chars"]), (6, b["sum"]))
        self.assertEqual(b["sec"], b["want"])
        self.assertTrue(12 <= b["sec"] <= 24, b["sec"])
        # 덱은 전체 한자어를 섞어 둔다 (판마다 6쌍씩 꺼내 쓴다)
        deck = j(self.ctx, "HanjaCore.matchDeck(3).length")
        self.assertGreaterEqual(deck, 12)

    # ---------- 사전(원장님 정리 자료) 조회 ----------
    def test_dict_lookup(self):
        self.assertEqual(j(self.ctx, "HanjaCore.lookalikeGroup('song').label"), "보내다 · 남기다")
        self.assertIsNone(j(self.ctx, "HanjaCore.lookalikeGroup('없는묶음')"))
        t = j(self.ctx, "HanjaCore.trap('cheongmun')")
        self.assertEqual((t["word"], t["read"], t["guess"]), ("聽聞會", "청문회", "聽問會"))
        self.assertEqual(j(self.ctx, "HanjaCore.trap('sebi').word"), "歲費")
        self.assertIsNone(j(self.ctx, "HanjaCore.trap('없는말')"))
        self.assertEqual(j(self.ctx, "HanjaCore.multiSense('pok').c"), "暴")
        self.assertEqual(j(self.ctx, "HanjaCore.soundheadCount('叚')"), 4)
        self.assertEqual(j(self.ctx, "HanjaCore.soundheadCount('可')"), 11)
        self.assertEqual(j(self.ctx, "HanjaCore.pack('81칸 벌레충').count"), 81)
        self.assertIsNone(j(self.ctx, "HanjaCore.pack('없는판')"))
        # noteOf — 앱의 글자 > 판에 적힌 훈음 > 낱자 풀이 > 빈 칸
        self.assertEqual(j(self.ctx, "HanjaCore.noteOf('蜂', {})"), ["벌", "봉"])
        self.assertEqual(j(self.ctx, "HanjaCore.noteOf('獨', HanjaCore.pack('81칸 벌레충').notes)"), ["홀로", "독"])
        self.assertEqual(j(self.ctx, "HanjaCore.noteOf('醫', {})"), ["의원", "의"])
        self.assertEqual(j(self.ctx, "HanjaCore.noteOf('없는글자', {})"), ["", ""])
        c = j(self.ctx, "HanjaCore.dictCounts()")
        self.assertGreaterEqual(c["like"], 40)
        self.assertGreaterEqual(c["trap"], 15)
        self.assertGreaterEqual(c["head"], 50)
        self.assertGreaterEqual(c["pack"], 20)


class StoreTest(unittest.TestCase):
    def setUp(self):
        self.ctx = make_ctx()

    def test_initial(self):
        s = j(self.ctx, "HanjaStore.stats()")
        self.assertEqual(s["learned"], 0)
        self.assertEqual(s["due"], 0)

    def test_learn_and_review_interval(self):
        self.ctx.eval("HanjaStore.learn('木')")
        self.assertTrue(js(self.ctx, "HanjaStore.isLearned('木')"))
        self.ctx.eval("HanjaStore.record('木', true)")
        a = j(self.ctx, "HanjaStore.load().attempts['木']")
        self.assertEqual(a["level"], 1)
        self.assertEqual(a["due"], js(self.ctx, "HanjaStore.plusDays(HanjaStore.today(),3)"))

    def test_wrong_resets_and_schedules_tomorrow(self):
        self.ctx.eval("HanjaStore.record('水', false)")
        a = j(self.ctx, "HanjaStore.load().attempts['水']")
        self.assertEqual(a["level"], 0)
        self.assertEqual(a["due"], js(self.ctx, "HanjaStore.plusDays(HanjaStore.today(),1)"))
        self.assertEqual(j(self.ctx, "HanjaStore.wrongList()")[0]["c"], "水")
        tomorrow = js(self.ctx, "HanjaStore.plusDays(HanjaStore.today(),1)")
        due = j(self.ctx, "HanjaStore.dueList('%s')" % tomorrow)
        self.assertEqual(due[0]["c"], "水")
        self.assertEqual(j(self.ctx, "HanjaStore.dueList()"), [], "내일 다시 만나는 글자는 오늘 목록에 없음")

    def test_due_list_window(self):
        self.ctx.eval("HanjaStore.record('火', false)")
        yesterday = js(self.ctx, "HanjaStore.plusDays(HanjaStore.today(),-1)")
        self.assertEqual(j(self.ctx, "HanjaStore.dueList('%s')" % yesterday), [])
        tomorrow = js(self.ctx, "HanjaStore.plusDays(HanjaStore.today(),5)")
        self.assertEqual(len(j(self.ctx, "HanjaStore.dueList('%s')" % tomorrow)), 1)

    def test_correct_clears_wrong_counter(self):
        self.ctx.eval("HanjaStore.record('山', false); HanjaStore.record('山', false); HanjaStore.record('山', true)")
        self.assertEqual(js(self.ctx, "HanjaStore.load().wrong['山']"), 1)
        self.assertEqual(js(self.ctx, "HanjaStore.load().attempts['山'].level"), 1)

    def test_settings_persist(self):
        self.ctx.eval("HanjaStore.settings({cap:5,theme:'nature',kind:'derived'})")
        s = j(self.ctx, "HanjaStore.settings()")
        self.assertEqual((s["cap"], s["theme"], s["kind"]), (5, "nature", "derived"))
        # 저장된 문자열을 다시 읽어도 유지된다
        raw = js(self.ctx, "localStorage.getItem('hanja.v1')")
        self.assertIn('"cap":5', raw)

    def test_reset(self):
        self.ctx.eval("HanjaStore.learn('月'); HanjaStore.reset()")
        self.assertEqual(j(self.ctx, "HanjaStore.stats()")["learned"], 0)

    # ---------- 갈래 쪽 나누기 · 마인드맵에서 게임으로 (2026-12-07) ----------
    def test_mindmap_pages(self):
        """갈래가 8개를 넘으면 한 판에 8개씩 나눠 그리고, 쪽 정보를 돌려준다."""
        lay = j(self.ctx, "HanjaCore.mindLayout('足','all')")
        self.assertEqual(lay["totalBranches"], 11)
        self.assertEqual(lay["pages"], 2)
        self.assertEqual(lay["page"], 0)
        self.assertEqual(lay["center"]["branches"], 8, "첫 쪽 8갈래")
        page2 = j(self.ctx, "HanjaCore.mindLayout('足','all',undefined,1)")
        self.assertEqual(page2["page"], 1)
        self.assertEqual(page2["center"]["branches"], 3, "둘째 쪽 3갈래")
        self.assertEqual(sorted(page2["pageBranches"]), sorted(["路", "距", "跡", "踐", "躍", "踏", "跳", "促", "蹴", "躊", "躇"]))
        # 쪽은 모든 갈래를 한 번씩 담는다(겹침·누락 없음)
        allc = j(self.ctx, "HanjaCore.mindLayout('足','all',undefined,0).nodes.filter(function(n){return n.depth===1}).map(function(n){return n.c})")
        allc += j(self.ctx, "HanjaCore.mindLayout('足','all',undefined,1).nodes.map(function(n){return n.c})")
        self.assertEqual(sorted(allc), sorted(["路", "距", "跡", "踐", "躍", "踏", "跳", "促", "蹴", "躊", "躇"]))
        # 갈래가 적은 지도는 한 쪽
        self.assertEqual(j(self.ctx, "HanjaCore.mindLayout('門').pages"), 1)

    def test_combo_game_round_by_char(self):
        """마인드맵에서 본 글자만으로 부수 합체를 연습한다(#34565)."""
        chars = ["足", "路", "距", "跡", "踐", "躍", "踏", "跳", "促", "蹴", "躊", "躇", "露"]
        got = set()
        for seed in range(100003, 100003 + 60 * 7919, 7919):
            r = j(self.ctx, "HanjaCore.comboGameRound(%d,{chars:%s})" % (seed, json.dumps(chars, ensure_ascii=False)))
            self.assertIsNotNone(r)
            got.add(r["target"])
        self.assertTrue(got <= set(chars), "지도 글자만 나온다: %s" % (got - set(chars)))
        self.assertGreaterEqual(len(got), 4, "여러 글자가 나온다")
        # 2026-12-24 사용자 지시 — 그 단원 글자만! 지도/단원에 없는 글자만 주면 다른 단원으로 넓히지 않고 null
        r = j(self.ctx, "HanjaCore.comboGameRound(5,{chars:['없는글자']})")
        self.assertIsNone(r)

    def test_match_deck_by_char(self):
        """한자어 한짝도 그 지도 글자가 든 한자어로만 덱을 만든다."""
        chars = ["足", "路", "距", "跡", "踐", "躍", "踏", "跳", "促", "蹴", "躊", "躇"]
        deck = j(self.ctx, "HanjaCore.matchDeck(7, %s).map(function(w){return w.hanja})" % json.dumps(chars, ensure_ascii=False))
        self.assertGreaterEqual(len(deck), 6)
        for h in deck:
            parts = j(self.ctx, "HanjaCore.splitWord('%s').map(function(p){return p.c})" % h)
            self.assertTrue(any(p in chars for p in parts), "%s가 지도 글자를 쓰지 않는다" % h)
        # 2026-12-24 사용자 지시 — 그 단원 글자가 든 한자어만. 모자라도 전체 한자어로 넓히지 않는다
        deck2 = j(self.ctx, "HanjaCore.matchDeck(7, ['宀'])")
        self.assertEqual(deck2, [], "宀이 든 한자어가 없으면 빈 덱(다른 단원 한자어로 채우지 않는다)")



if __name__ == "__main__":
    unittest.main()
