# -*- coding: utf-8 -*-
"""데이터 무결성 검사 — 한자·한자어·마인드맵·문맥 문제의 알맹이가 서로 맞는지."""
import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from harness import make_ctx, js, j  # noqa: E402


class DataTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.ctx = make_ctx()
        cls.summary = j(cls.ctx, "HanjaCore.summary()")
        cls.basics = j(cls.ctx, "HanjaCore.basics()")
        cls.derived = j(cls.ctx, "HanjaCore.derived()")
        cls.words = j(cls.ctx, "HanjaCore.words()")
        cls.all = j(cls.ctx, "HanjaCore.all()")

    def test_volume(self):
        """1차 시범 분량: 기본자 30+ · 파생자 30+ · 한자어 120+."""
        self.assertGreaterEqual(len(self.basics), 30, "기본자 30자 이상")
        self.assertGreaterEqual(len(self.derived), 30, "파생자 30자 이상")
        self.assertGreaterEqual(len(self.words), 120, "한자어 120개 이상")
        self.assertGreaterEqual(len(j(self.ctx, "HanjaCore.stories()")), 5)
        self.assertGreaterEqual(len(j(self.ctx, "HanjaCore.homophones()")), 5)

    def test_required_chars(self):
        """사용자가 지정한 대표 예시가 모두 들어 있어야 한다."""
        chars = {e["c"] for e in self.all}
        for c in ["木", "休", "沐", "靑", "淸", "請", "晴", "情", "精", "口", "人", "日", "月",
                  "水", "火", "酉", "虫", "魅", "鬼"]:
            self.assertIn(c, chars, f"{c} 누락")

    def test_field_shape(self):
        for e in self.all:
            for k in ["c", "hun", "eum", "g", "th", "story"]:
                self.assertIn(k, e, f"{e['c']}에 {k} 없음")
            self.assertIn(e["g"], [8, 7, 6, 5, 4, 3, 2], f"{e['c']} 급수 {e['g']}")
            self.assertEqual(len(e["c"]), 1, "한 글자여야 함")
            self.assertTrue(e["story"].strip(), f"{e['c']} 스토리 비어 있음")

    def test_no_duplicates(self):
        chars = [e["c"] for e in self.all]
        self.assertEqual(len(chars), len(set(chars)), "중복 글자")
        words = [w["hanja"] for w in self.words]
        self.assertEqual(len(words), len(set(words)), "중복 한자어")

    def test_theme_ids(self):
        themes = {t["id"] for t in j(self.ctx, "HanjaCore.data.themes")}
        for e in self.all:
            self.assertIn(e["th"], themes, f"{e['c']} 주제 {e['th']}")

    def test_components_resolvable(self):
        """모든 부품은 훈음이 풀려야 한다(? 금지)."""
        bad = j(self.ctx, "HanjaCore.derived().filter(function(d){return d.comps.some(function(c){return HanjaCore.glossOf(c[0])[0]==='?'})}).map(function(d){return d.c})")
        self.assertEqual(bad, [], f"훈음 없는 부품: {bad}")

    def test_formula_matches_components(self):
        for d in self.derived:
            f = js(self.ctx, "HanjaCore.formulaOf(HanjaCore.entry('%s'))" % d["c"])
            self.assertEqual(f, " + ".join(c[0] for c in d["comps"]), d["c"])

    def test_mindmap_relations(self):
        """木의 사방 확장: 休는 뜻, 沐은 소리로 갈라져야 한다."""
        br = j(self.ctx, "HanjaCore.mindmap('木').branches.map(function(b){return [b.entry.c,b.role]})")
        roles = {c: r for c, r in br}
        self.assertEqual(roles.get("休"), "뜻")
        self.assertEqual(roles.get("沐"), "소리")
        self.assertIn("林", roles)
        self.assertIn("森", roles)
        # 靑은 다섯 글자 모두 소리 역할
        br2 = j(self.ctx, "HanjaCore.mindmap('靑').branches.map(function(b){return [b.entry.c,b.role]})")
        self.assertEqual(sorted(c for c, _ in br2), sorted(["淸", "請", "晴", "情", "精"]))
        self.assertTrue(all(r == "소리" for _, r in br2))
        # 세 글자 조합(木+木+木)도 조합식이 나온다
        self.assertEqual(js(self.ctx, "HanjaCore.formulaOf(HanjaCore.entry('森'))"), "木 + 木 + 木")

    def test_new_chars_present(self):
        """후속 추가한 다단계·술(酒) 허브 글자가 데이터에 들어 있는지."""
        chars = {e["c"] for e in self.all}
        for c in ["路", "露", "昌", "唱", "盟", "談", "醉", "醒", "酌", "釀"]:
            self.assertIn(c, chars, f"{c} 누락")

    def test_multilevel_lineage(self):
        """2~3단계 계통: 足 → 路 → 露, 木 → 林 → 森, 日 → 昌 → 唱."""
        foot = j(self.ctx, "HanjaCore.linkOfChar('路')")
        self.assertEqual([foot["parent"], foot["add"], foot["role"]], ["足", "各", "소리"])
        dew = j(self.ctx, "HanjaCore.linkOfChar('露')")
        self.assertEqual([dew["parent"], dew["add"], dew["role"]], ["路", "雨", "뜻"])
        self.assertEqual(j(self.ctx, "HanjaCore.lineageTree('足').children[0].children[0].c"), "露")

        self.assertEqual(j(self.ctx, "HanjaCore.linkOfChar('森')")["parent"], "林")
        forest = j(self.ctx, "HanjaCore.lineageTree('木').children.map(function(n){return n.c})")
        self.assertNotIn("森", forest, "森은 林의 자식(2단계)이어야 한다")
        self.assertEqual(j(self.ctx, "HanjaCore.lineageTree('木').children.filter(function(n){return n.c==='林'})[0].children[0].c"), "森")

        self.assertEqual(j(self.ctx, "HanjaCore.linkOfChar('唱')")["parent"], "昌")
        self.assertEqual(j(self.ctx, "HanjaCore.lineageTree('日').children.filter(function(n){return n.c==='昌'})[0].children[0].c"), "唱")
        self.assertEqual(j(self.ctx, "HanjaCore.lineageTree('日').children.filter(function(n){return n.c==='明'})[0].children[0].c"), "盟")
        self.assertEqual(j(self.ctx, "HanjaCore.linkOfChar('談')")["parent"], "炎")
        doors = j(self.ctx, "HanjaCore.lineageTree('門').children.map(function(n){return n.c})")
        self.assertEqual(sorted(doors), sorted(["問", "聞", "開"]))

    def test_origin_hub_jiu(self):
        """酒는 상용 허브, 酉는 어원(유입), 醉·醒·酌·釀은 파생."""
        self.assertEqual(j(self.ctx, "HanjaCore.originOf('酒')"), "酉")
        kids = j(self.ctx, "HanjaCore.hubChildren('酒','all').map(function(k){return [k.c, k.link.type]})")
        self.assertEqual(kids[0], ["酉", "origin"])
        derive = [c for c, t in kids if t == "derive"]
        self.assertEqual(sorted(derive), sorted(["醉", "醒", "酌", "釀"]))
        for c in derive:
            self.assertEqual(j(self.ctx, "HanjaCore.linkOfChar('%s')" % c)["parent"], "酒")
        # 酉 지도에서는 酒가 파생으로 나간다 (화살표도 酉 → 酒)
        self.assertIn("酒", j(self.ctx, "HanjaCore.lineageTree('酉').children.map(function(n){return n.c})"))
        # 어원 노드는 뜻/소리 갈래 수에 넣지 않는다
        self.assertNotIn("酉", j(self.ctx, "HanjaCore.hubChildren('酒','뜻').map(function(k){return k.c})"))
        self.assertNotIn("酉", j(self.ctx, "HanjaCore.hubChildren('酒','소리').map(function(k){return k.c})"))

    def test_fun_story_on_cards(self):
        """카드 클릭 때 보여 줄 재밌는 썰 — 醉는 '졸도/졸업' 썰을 반드시 갖는다."""
        zui = j(self.ctx, "HanjaCore.entry('醉')")
        self.assertIn("졸도", zui["fun"])
        self.assertIn("졸업", zui["fun"])
        self.assertIn("卒", zui["fun"])
        for c in ["休", "魅", "路", "露", "明", "忘", "忠", "酒", "森"]:
            fun = j(self.ctx, "HanjaCore.entry('%s')" % c)["fun"]
            self.assertTrue(fun.strip(), f"{c} 재밌는 썰 비어 있음")
            self.assertGreaterEqual(len(fun), 30, f"{c} 썰이 너무 짧음")

    def test_words_common_first(self):
        """일상에서 많이 쓰는 한자어가 앞에 온다 — 2026-12-05 피드백("취의 한자어를 보면 많이 쓰는 글자 우선순위로 함").
        醉: 마취·만취·자아도취·취중진담 → 취객·도취. 니취(泥醉)·취중(醉中)처럼 어렵거나 잘 안 쓰는 말은 빠진다."""
        zui = j(self.ctx, "HanjaCore.wordsFor('醉').map(function(w){return [w.hanja,w.read]})")
        self.assertEqual(zui[:4], [["麻醉", "마취"], ["滿醉", "만취"], ["自我陶醉", "자아도취"], ["醉中眞談", "취중진담"]])
        self.assertIn(["醉客", "취객"], zui)
        hanja = [h for h, _ in zui]
        self.assertNotIn("泥醉", hanja)
        self.assertNotIn("醉中", hanja, "醉中은 醉中眞談으로 풀어 쓴다")

    def test_words_follow_data_order(self):
        """한자어 목록은 데이터에 적은 순서(빈출도)를 지킨다 — 酒는 酒類부터."""
        def firsts(c):
            return j(self.ctx, "HanjaCore.wordsFor('%s').map(function(w){return w.hanja})" % c)
        self.assertEqual(firsts("酒")[0], "酒類")
        self.assertEqual(firsts("醉")[0], "麻醉")
        self.assertEqual(firsts("炎")[0], "肺炎")

    def test_word_first_textbook(self):
        """교과서 어휘(DATA.wordFirst)가 그 글자 한자어 목록의 맨 앞에 온다 — 2026-12-05 22:53 피드백."""
        first = j(self.ctx, "HanjaCore.data.wordFirst")
        self.assertGreaterEqual(len(first), 40, "교과서 우선 글자 40개 이상")
        for c, arr in first.items():
            hanja = j(self.ctx, "HanjaCore.wordsFor('%s').map(function(w){return w.hanja})" % c)
            for h in arr:
                self.assertIn(h, hanja, "%s: %s가 그 글자 한자어에 없다" % (c, h))
                self.assertTrue(2 <= len(h) <= 4, "%s: %s 글자수" % (c, h))
            self.assertEqual(hanja[:len(arr)], arr, "%s: 교과서 어휘가 앞에 오지 않았다" % c)
        # 대표 확인 — 수학·과학·역사·국어 교과서에서 먼저 만나는 말
        self.assertEqual(j(self.ctx, "HanjaCore.wordsFor('水')[0].hanja"), "水分")
        self.assertEqual(j(self.ctx, "HanjaCore.wordsFor('二')[0].hanja"), "二次")
        self.assertEqual(j(self.ctx, "HanjaCore.wordsFor('姓')[0].hanja"), "百姓")
        self.assertEqual(j(self.ctx, "HanjaCore.wordsFor('蜂')[0].hanja"), "蜂起")
        self.assertEqual(j(self.ctx, "HanjaCore.wordsFor('雲')[0].hanja"), "雲集")

    def test_words_are_split(self):
        """한자어의 모든 낱자가 훈음으로 풀려야 한다."""
        bad = j(self.ctx, "HanjaCore.words().filter(function(w){return HanjaCore.splitWord(w.hanja).some(function(p){return p.hun==='?'})}).map(function(w){return w.hanja})")
        self.assertEqual(bad, [], f"뜻풀이 없는 글자 포함: {bad}")
        parts = j(self.ctx, "HanjaCore.splitWord('休日')")
        self.assertEqual([p["hun"] for p in parts], ["쉴", "날"])
        self.assertEqual([p["eum"] for p in parts], ["휴", "일"])

    def test_word_groups(self):
        """③ 같은 훈끼리 묶음이 실제 한자어를 가리켜야 한다."""
        g = j(self.ctx, "HanjaCore.wordGroups('休').map(function(x){return [x.hun,x.words.map(function(w){return w.hanja})]})")
        self.assertEqual(g[0], ["쉴 휴", ["休日", "休息"]])
        self.assertEqual(g[1], ["그만둘·멈출 휴", ["休學", "休戰"]])
        named = j(self.ctx, "HanjaCore.derived().filter(function(d){return HanjaCore.hasWordGroups(d.c)}).map(function(d){return d.c})")
        self.assertGreaterEqual(len(named), 4, "같은 훈 묶음이 있는 글자 4개 이상")
        for h in named:
            for w in j(self.ctx, "HanjaCore.wordGroups('%s')[0].words.map(function(w){return w.hanja})" % h):
                self.assertIn(w, [x["hanja"] for x in self.words], f"{h}: {w} 없는 한자어")

    def test_homophones(self):
        for q in j(self.ctx, "HanjaCore.homophones()"):
            self.assertEqual(len(q["options"]), 2, q["word"])
            self.assertIn(q["answer"], [0, 1])
            self.assertIn("___", q["sentence"], q["word"])
            self.assertNotEqual(q["options"][0]["h"], q["options"][1]["h"])
            self.assertTrue(q["why"].strip())

    def test_stories(self):
        for s in j(self.ctx, "HanjaCore.stories()"):
            self.assertTrue(s["title"].strip() and s["body"].strip())
            self.assertTrue(s["char"])
            self.assertTrue(js(self.ctx, "!!HanjaCore.entry('%s')" % s["tag"]), "%s 태그 글자 없음" % s["tag"])

    def test_story_textbook_words(self):
        """오해를 깨는 교과서 어휘 썰·부수 묵음 썰이 이야기 카드에 있다 — 2026-12-05 22:53 피드백."""
        cards = {s["id"]: s for s in j(self.ctx, "HanjaCore.stories()")}
        bong = cards.get("bong")
        self.assertIsNotNone(bong, "蜂起 썰 카드")
        self.assertEqual(bong["tag"], "蜂")
        for t in ["蜂起", "벌", "起"]:
            self.assertIn(t, bong["body"])
        u = cards.get("u")
        self.assertIsNotNone(u, "雨 부수 묵음 썰 카드")
        self.assertEqual(u["tag"], "雨")
        for t in ["雪糖", "雪辱", "霧散", "雲集", "운집", "설욕", "무산"]:
            self.assertIn(t, u["body"])
        # 썰에 나온 낱자어가 실제 한자어로도 살아 있다(雲集)
        yun = j(self.ctx, "HanjaCore.wordsFor('雲').map(function(w){return w.hanja})")
        self.assertIn("雲集", yun)

    def test_pictograms(self):
        """기본자마다 자원 그림(SVG)이 있어야 한다."""
        missing = j(self.ctx, "HanjaCore.basics().filter(function(e){return !e.pic || !HANJA_PICTO[e.pic]}).map(function(e){return e.c})")
        self.assertEqual(missing, [])
        self.assertGreaterEqual(len(j(self.ctx, "Object.keys(HANJA_PICTO)")), 30)

    def test_word_book_volume(self):
        """한자어 보강 — 2026-12-05 23:07 "한자어 수도 늘리고": 650~750개, 글자당 5~8개."""
        self.assertGreaterEqual(len(self.words), 650, "한자어 650개 이상")
        counts = j(self.ctx, "HanjaCore.all().map(function(e){return [e.c, HanjaCore.wordsFor(e.c).length]})")
        per = dict(counts)
        rich = [c for c, n in per.items() if n >= 5]
        self.assertGreaterEqual(len(rich), int(len(per) * 0.85),
            "글자의 85%% 이상이 한자어 5개 이상 (%d/%d)" % (len(rich), len(per)))
        for c in ["木", "水", "火", "人", "心", "酒", "醉", "路", "露", "足", "校", "家", "花", "地"]:
            self.assertGreaterEqual(per[c], 5, "%s 한자어 %d개" % (c, per[c]))
        # 부수가 하나뿐이라 뜻으로 쓰이지 않는 글자(宀·艹)·지지 글자(酉)·희귀자만 적은 것은 인정
        thin = {c: n for c, n in per.items() if n < 4}
        self.assertLessEqual(len(thin), 12, "한자어가 적은 글자: %s" % thin)
        self.assertNotIn("木", thin)

    def test_word_book_shape(self):
        """보강한 한자어도 [한자어, 읽기, 뜻] 세 칸을 갖추고 낱자가 모두 풀린다."""
        book = j(self.ctx, "window.HANJA_WORD_BOOK")
        self.assertGreaterEqual(len(book), 100, "보강한 글자 수")
        for c, arr in book.items():
            for w in arr:
                self.assertEqual(len(w), 3, "%s: %s" % (c, w))
                self.assertTrue(2 <= len(w[0]) <= 4, "%s: %s 글자수" % (c, w[0]))
                self.assertTrue(w[1].strip() and w[2].strip(), "%s: %s 빈 칸" % (c, w[0]))
                self.assertIsNotNone(j(self.ctx, "HanjaCore.word('%s')" % w[0]), "%s: %s 누락" % (c, w[0]))
                for ch in w[0]:
                    self.assertNotEqual(js(self.ctx, "HanjaCore.glossOf('%s')[0]" % ch), "?", "%s: %s 훈음 없음" % (w[0], ch))

    def test_doodles(self):
        """졸라맨 낙서 그림 — 2026-12-05 "그림을 옛날 졸라맨처럼 간단한 낙서같은걸로".
        썰(fun)이 있는 글자는 반드시 그림이 있고, 그림은 글자 데이터 안의 글자만 가리킨다."""
        keys = j(self.ctx, "Object.keys(HANJA_DOODLE)")
        self.assertGreaterEqual(len(keys), 80, "낙서 그림 80장 이상 (%d장)" % len(keys))
        chars = {e["c"] for e in self.all}
        for k in keys:
            self.assertIn(k, chars, "%s는 앱의 글자가 아니다" % k)
            svg = js(self.ctx, "renderDoodle('%s', 100)" % k)
            self.assertIn('data-doodle="%s"' % k, svg)
            self.assertIn("viewBox=\"0 0 120 92\"", svg)
            self.assertTrue(svg.count("<path") + svg.count("<circle") + svg.count("<ellipse") >= 3,
                            "%s 그림이 너무 비었다" % k)
        # 대표 글자·썰
        for c in ["醉", "休", "看", "明", "蜂", "酒", "木", "水", "火", "日", "月", "人", "口", "心"]:
            self.assertIn(c, keys, "%s 낙서 누락" % c)
        # fun(이렇게 외우면 안 잊는다)이 있는 글자는 그림이 있어야 한다
        for e in self.all:
            if e["fun"].strip():
                self.assertIn(e["c"], keys, "%s 썰에 그림이 없다" % e["c"])
        # 없는 글자는 빈 문자열
        self.assertEqual(js(self.ctx, "renderDoodle('宀', 100)"), "")

    def test_gloss_shape(self):
        gloss = j(self.ctx, "HanjaCore.data.gloss")
        for k, v in gloss.items():
            self.assertEqual(len(v), 2, k)
            self.assertTrue(v[0] and v[1], k)

    # ---------- 영어단어 짝 (2026-12-05 사용자 지시) ----------
    def test_word_en_all(self):
        """993개 한자어 전부에 자연스러운 영단어/짧은 표현이 붙어야 한다."""
        en = j(self.ctx, "window.HANJA_WORD_EN")
        words = [w["hanja"] for w in self.words]
        self.assertEqual(len(words), 993, "한자어 993개(변동 시 이 검사도 함께 고친다)")
        missing = [w for w in words if not en.get(w, "").strip()]
        self.assertEqual(missing, [], "영단어가 없는 한자어: %s" % missing)
        extra = [k for k in en if k not in words]
        self.assertEqual(extra, [], "앱에 없는 한자어의 영단어: %s" % extra)
        for w, v in en.items():
            self.assertRegex(v, r"^[A-Za-z][A-Za-z' .\-]*$", "%s: %s — 영단어 형식" % (w, v))
            self.assertLessEqual(len(v.split()), 4, "%s: %s — 너무 길다" % (w, v))
            self.assertLessEqual(len(v), 26, "%s: %s — 26자 이내" % (w, v))

    def test_word_en_examples(self):
        """사용자가 예로 든 짝이 그대로 들어 있어야 한다(취객 drunk 등)."""
        en = j(self.ctx, "window.HANJA_WORD_EN")
        for hanja, word in [("麻醉", "anesthesia"), ("醉客", "drunk"), ("蜂起", "uprising"),
                            ("自我陶醉", "narcissism"), ("醉中眞談", "honest talk")]:
            self.assertEqual(en.get(hanja), word, "%s → %s" % (hanja, word))
        # 같은 뜻의 영단어가 두 한자어에 붙는 것은 허용(개수만 기록)
        self.assertGreaterEqual(len(set(en.values())), 650, "표현이 지나치게 겹치면 안 된다")

    def test_char_en_all(self):
        """원글자 183자도 대표 영단어가 빠짐없이 있어야 한다("원글자도 영어단어 알려주고")."""
        cen = j(self.ctx, "window.HANJA_CHAR_EN")
        chars = [e["c"] for e in self.all]
        self.assertEqual(len(chars), 183, "원글자 183자")
        missing = [c for c in chars if not cen.get(c, "").strip()]
        self.assertEqual(missing, [], "영단어가 없는 글자: %s" % missing)
        extra = [k for k in cen if k not in chars]
        self.assertEqual(extra, [], "앱에 없는 글자의 영단어: %s" % extra)
        for c, v in cen.items():
            self.assertRegex(v, r"^[A-Za-z][A-Za-z' .\-]*$", "%s: %s — 영단어 형식" % (c, v))
            self.assertLessEqual(len(v.split()), 2, "%s: %s — 낱자는 1~2단어" % (c, v))
        for c, word in [("醉", "drunk"), ("木", "tree"), ("酒", "alcohol"), ("水", "water"), ("王", "king")]:
            self.assertEqual(cen.get(c), word, "%s → %s" % (c, word))

    def test_en_lookup_helpers(self):
        self.assertEqual(js(self.ctx, "hanjaWordEn('醉客')"), "drunk")
        self.assertEqual(js(self.ctx, "hanjaWordEn('없는말')"), "")
        self.assertEqual(js(self.ctx, "hanjaCharEn('醉')"), "drunk")
        self.assertEqual(js(self.ctx, "hanjaCharEn('宀')"), "roof")

    # ---------- 여러 뜻(다의 훈) + 영단어 (2026-12-06 사용자 지시) ----------
    def test_char_senses_all(self):
        """원글자 183자 전수 여러 뜻 — 실제로 자주 쓰는 뜻만 1~3개, 대표훈은 반드시 목록에 있다."""
        sn = j(self.ctx, "window.HANJA_CHAR_SENSES")
        chars = [(e["c"], e["hun"]) for e in self.all]
        self.assertEqual(len(chars), 183, "원글자 183자")
        missing = [c for c, _ in chars if not sn.get(c)]
        self.assertEqual(missing, [], "여러 뜻이 없는 글자: %s" % missing)
        extra = [k for k in sn if k not in [c for c, _ in chars]]
        self.assertEqual(extra, [], "앱에 없는 글자의 여러 뜻: %s" % extra)
        for c, hun in chars:
            arr = sn[c]
            self.assertTrue(1 <= len(arr) <= 3, "%s: 뜻 %d개 — 1~3개만" % (c, len(arr)))
            self.assertIn(hun, [a[0] for a in arr], "%s: 대표훈 '%s'이 목록에 없다 %s" % (c, hun, arr))
            self.assertEqual(len({a[0] for a in arr}), len(arr), "%s: 같은 훈이 두 번" % c)
            self.assertEqual(len({a[1].lower() for a in arr}), len(arr), "%s: 같은 영단어가 두 번" % c)
            for hun_i, en in arr:
                self.assertTrue(hun_i.strip(), "%s: 빈 훈" % c)
                self.assertRegex(en, r"^[A-Za-z][A-Za-z' .\-]*$", "%s %s: 영단어 형식" % (c, en))
                self.assertLessEqual(len(en.split()), 2, "%s %s: 1~2단어" % (c, en))
                self.assertLessEqual(len(en), 16, "%s %s: 너무 길다" % (c, en))
        # 억지로 늘리지 않았는지 — 2개 이상인 글자는 절반을 넘지 않는다
        multi = [c for c, _ in chars if len(sn[c]) >= 2]
        self.assertGreaterEqual(len(multi), 40, "여러 뜻이 2개 이상인 글자 %d자" % len(multi))
        self.assertLessEqual(len(multi), 80, "억지로 늘리지 않았는지(2개 이상 %d자)" % len(multi))
        self.assertEqual(len([c for c, _ in chars if len(sn[c]) == 3]), 1, "세 뜻은 金 하나만")

    def test_char_senses_examples(self):
        """사용자가 예로 든 짝 그대로 — 日 해 sun·날 day, 月 달 moon·개월 month, 火 불 하나.
        요일·단위처럼 무리한 뜻은 넣지 않는다."""
        sn = j(self.ctx, "window.HANJA_CHAR_SENSES")
        self.assertEqual(sn["日"], [["해", "sun"], ["날", "day"]])
        self.assertEqual(sn["月"], [["달", "moon"], ["개월", "month"]])
        self.assertEqual(sn["火"], [["불", "fire"]], "火는 억지로 늘리지 않는다")
        self.assertEqual(sn["足"], [["발", "foot"], ["넉넉할", "enough"]])
        self.assertEqual(sn["電"], [["번개", "lightning"], ["전기", "electricity"]])
        bad = []
        for c, arr in sn.items():
            for hun_i, en in arr:
                if "요일" in hun_i or en.lower() in {"monday", "tuesday", "wednesday", "thursday",
                                                   "friday", "saturday", "sunday"}:
                    bad.append((c, hun_i, en))
        self.assertEqual(bad, [], "요일 같은 무리한 뜻: %s" % bad)

    def test_char_senses_helper(self):
        self.assertEqual(j(self.ctx, "hanjaCharSenses('日')"), [["해", "sun"], ["날", "day"]])
        self.assertEqual(j(self.ctx, "hanjaCharSenses('없는글자')"), [])
        self.assertEqual(len(j(self.ctx, "hanjaCharSenses('金')")), 3)

    # ---------- 원장님 정리 자료(2026-12-06): 비슷한 글자·헷갈리는 말·소리글자·81칸 ----------
    def test_lookalike_groups(self):
        """비슷한 글자 묶음 — 글자마다 훈음이 붙고, 왜 헷갈리는지 한 줄이 있다."""
        groups = j(self.ctx, "HanjaCore.lookalike()")
        self.assertGreaterEqual(len(groups), 40, "비슷한 글자 묶음 40개 이상")
        ids = [g["id"] for g in groups]
        self.assertEqual(len(ids), len(set(ids)), "묶음 id 중복")
        for g in groups:
            self.assertTrue(g["label"].strip(), g["id"])
            self.assertGreaterEqual(len(g["why"]), 20, "%s: 구별법이 너무 짧다" % g["id"])
            self.assertTrue(2 <= len(g["chars"]) <= 8, "%s: 글자 수" % g["id"])
            for c, hun, eum in g["chars"]:
                self.assertEqual(len(c), 1, "%s: 한 글자" % g["id"])
                self.assertEqual(j(self.ctx, "HanjaCore.glossOf('%s')" % c), [hun, eum], "%s 훈음" % c)
        # 원장님이 짚은 대표 묶음
        labels = {g["id"] for g in groups}
        for gid in ["byeon", "sa", "jae", "mak", "gal", "hon", "myeong", "un", "ji"]:
            self.assertIn(gid, labels, "%s 묶음 누락" % gid)

    def test_traps(self):
        """잘못 쓰기 쉬운 한자어 — 맞는 말·흔한 오답·이유·낱자 풀이가 다 있다."""
        traps = j(self.ctx, "HanjaCore.traps()")
        self.assertGreaterEqual(len(traps), 15, "헷갈리는 말 15개 이상")
        for t in traps:
            for k in ["id", "word", "read", "mean", "why"]:
                self.assertTrue(str(t[k]).strip(), "%s: %s 비어 있음" % (t["id"], k))
            self.assertNotEqual(t["guess"], t["word"], "%s: 오답이 정답과 같다" % t["id"])
            self.assertGreaterEqual(len(t["why"]), 20, "%s: 이유가 짧다" % t["id"])
            for c, hun, eum in t["chars"]:
                self.assertEqual(j(self.ctx, "HanjaCore.glossOf('%s')" % c), [hun, eum], "%s 훈음" % c)
            self.assertIn(t["word"][0], [c[0] for c in t["chars"]], "%s: 낱자 풀이에 첫 글자가 없다" % t["id"])
        multi = j(self.ctx, "HanjaCore.multiSenses()")
        self.assertGreaterEqual(len(multi), 8, "한 글자 두 뜻 8개 이상")
        for m in multi:
            self.assertEqual(len(m["c"]), 1)
            self.assertNotEqual(m["hun"], m["hun2"], "%s: 두 뜻이 같다" % m["id"])

    def test_soundheads(self):
        """소리글자 모음 — 낱자마다 소리 갈래와 그 소리로 읽는 글자가 있다."""
        heads = j(self.ctx, "HanjaCore.soundheads()")
        self.assertGreaterEqual(len(heads), 50, "소리글자 50낱자 이상")
        chars = [h["c"] for h in heads]
        self.assertEqual(len(chars), len(set(chars)), "낱자 중복")
        total = 0
        for h in heads:
            self.assertTrue(h["groups"], "%s: 소리 갈래 없음" % h["c"])
            for g in h["groups"]:
                self.assertTrue(g["sound"].strip(), "%s: 소리 이름" % h["c"])
                self.assertTrue(g["items"], "%s: 빈 갈래" % h["c"])
                for c, hun, eum in g["items"]:
                    self.assertEqual(len(c), 1)
                    self.assertTrue(hun.strip() and eum.strip(), "%s: 훈음 빈 칸" % c)
                    total += 1
        self.assertGreaterEqual(total, 300, "소리로 읽는 글자 300개 이상")
        self.assertEqual(j(self.ctx, "HanjaCore.soundhead('叚').groups.length"), 2)
        self.assertIsNone(j(self.ctx, "HanjaCore.soundhead('없는낱자')"))
        self.assertEqual(j(self.ctx, "HanjaCore.soundhead('可').eum"), "가")

    def test_packs(self):
        """81칸 주제 묶음 — 판 크기와 실제 글자 수가 맞고, 원장님 훈음이 실려 있다."""
        packs = j(self.ctx, "HanjaCore.packs()")
        self.assertGreaterEqual(len(packs), 20, "81칸 판 20장 이상")
        for p in packs:
            self.assertTrue(p["label"].strip() and p["desc"].strip(), p["id"])
            n = sum(1 for row in p["rows"] for c in row if c)
            self.assertEqual(n, p["count"], "%s: 글자 수" % p["id"])
            self.assertGreaterEqual(n, 15, "%s: 너무 적다" % p["id"])
            self.assertTrue(1 <= len(p["rows"]) <= 9, "%s: 줄 수" % p["id"])
            for c, note in list(p["notes"].items())[:40]:
                self.assertRegex(note, r"^[가-힣]+ [가-힣]+$", "%s %s: 훈음 형식" % (p["id"], c))
        self.assertEqual(j(self.ctx, "HanjaCore.pack('81칸 벌레충').count"), 81)
        self.assertEqual(j(self.ctx, "HanjaCore.noteOf('獨', HanjaCore.pack('81칸 벌레충').notes)"), ["홀로", "독"])

    def test_material_chars_and_lineage(self):
        """블로그·81칸에서 더한 글자가 계통에 제대로 붙었다 — 車→軍→運, 酉→醫·醜, 鬼→魔."""
        chars = {e["c"] for e in self.all}
        for c in ["肉", "鳥", "羽", "病", "軍", "運", "轉", "醫", "醜", "魔", "蟲", "糞", "便", "習", "雇", "顧", "尿"]:
            self.assertIn(c, chars, "%s 누락" % c)
        self.assertEqual(j(self.ctx, "HanjaCore.linkOfChar('軍')")["parent"], "車")
        self.assertEqual(j(self.ctx, "HanjaCore.linkOfChar('運')")["parent"], "軍")
        self.assertEqual(j(self.ctx, "HanjaCore.lineageTree('車').children.filter(function(n){return n.c==='軍'})[0].children[0].c"), "運")
        self.assertEqual(j(self.ctx, "HanjaCore.linkOfChar('顧')")["parent"], "雇")
        kids = j(self.ctx, "HanjaCore.hubChildren('酉','all').map(function(k){return k.c})")
        for c in ["醫", "醜"]:
            self.assertIn(c, kids, "酉 허브에 %s" % c)
        self.assertIn("魔", j(self.ctx, "HanjaCore.hubChildren('鬼','all').map(function(k){return k.c})"))
        self.assertEqual(j(self.ctx, "HanjaCore.formulaOf(HanjaCore.entry('蟲'))"), "虫 + 虫 + 虫")
        self.assertEqual(j(self.ctx, "HanjaCore.formulaOf(HanjaCore.entry('醫'))"), "矢 + 殳 + 酉")
        # 肉·鳥·羽는 기본자(부수)로 들어갔다
        basics = {e["c"] for e in self.basics}
        for c in ["肉", "鳥", "羽"]:
            self.assertIn(c, basics, "%s는 기본자" % c)

    def test_blog_story_cards(self):
        """블로그 14편·81칸에서 옮긴 이야기 카드가 그 글자와 함께 살아 있다."""
        cards = {s["id"]: s for s in j(self.ctx, "HanjaCore.stories()")}
        for cid, tag in [("cha", "車"), ("yukdal", "肉"), ("byeong", "病"), ("chung2", "蟲"),
                         ("ui", "醫"), ("seup", "習"), ("go", "雇"), ("jo", "鳥"),
                         ("bunnyo", "糞"), ("mun", "聞")]:
            self.assertIn(cid, cards, "%s 카드 없음" % cid)
            self.assertEqual(cards[cid]["tag"], tag)
            self.assertGreaterEqual(len(cards[cid]["body"]), 80, "%s 카드가 짧다" % cid)
        # 대표 문구가 그대로 살아 있는지
        self.assertIn("聽聞會", cards["mun"]["body"])
        self.assertIn("燕尾服", cards["jo"]["body"])
        self.assertIn("Practice makes perfect", cards["seup"]["body"])

    # ---------- 부수별 파생 확충 (2026-12-07 원장님 #34431·#34565) ----------
    def test_derived_expansion_by_radical(self):
        """"현재 足에 路·露 2글자만 연결된 것처럼 부수별 파생 한자가 너무 적다"
        → 81칸·교육부 상용 한자를 부수별로 더했다. 足은 10자(距·跡·踐·躍·踏·跳·促·蹴·躊·躇)가 붙었다."""
        foot = j(self.ctx, "HanjaCore.hubChildren('足','all').map(function(k){return k.c})")
        for c in ["路", "距", "跡", "踐", "躍", "踏", "跳", "促", "蹴", "躊", "躇"]:
            self.assertIn(c, foot, "足 지도에 %s" % c)
        self.assertGreaterEqual(len(foot), 11, "足 갈래 11개")
        # 露는 路에서 다시 뻗는 2단계(路를 누르면 지도에 나온다)
        self.assertEqual(j(self.ctx, "HanjaCore.parentOf('露')"), "路")
        self.assertIn("露", j(self.ctx, "HanjaCore.mindLayout('足').nodes.map(function(n){return n.c})"), "첫 쪽에 露")
        # 주요 부수마다 갈래가 4개 이상 — 부수 하나에 파생이 몰려 있지 않다
        for center, need in [("手", ["投", "抱", "指", "拾"]), ("口", ["右", "吸", "味"]),
                             ("水", ["洗", "活", "消"]), ("火", ["熱", "災"]),
                             ("日", ["暗", "星", "春"]), ("人", ["住", "作"]),
                             ("心", ["念", "急", "悲"]), ("言", ["記", "說", "訓"]),
                             ("女", ["婚", "始"]), ("車", ["連"]), ("土", ["場", "基"]),
                             ("雨", ["雪", "霧"]), ("金", ["銅"]), ("木", ["松"])]:
            kids = j(self.ctx, "HanjaCore.hubChildren('%s','all').map(function(k){return k.c})" % center)
            for c in need:
                self.assertIn(c, kids, "%s 지도에 %s" % (center, c))
        # 새 글자도 앱 규칙 그대로 — 조합식·한자어 5개·영단어·여러 뜻
        for c in ["距", "躍", "促", "投", "味", "洗", "熱", "星", "作", "悲", "訓", "婚", "連", "場", "雪", "銅", "松"]:
            d = j(self.ctx, "HanjaCore.entry('%s')" % c)
            self.assertGreaterEqual(len(d["comps"]), 2, "%s 부품" % c)
            self.assertTrue(d["story"].strip(), "%s 이야기" % c)
            self.assertGreaterEqual(len(j(self.ctx, "HanjaCore.wordsFor('%s')" % c)), 5, "%s 한자어 5개" % c)
            self.assertTrue(j(self.ctx, "hanjaCharEn('%s')" % c), "%s 영단어" % c)
            self.assertTrue(j(self.ctx, "hanjaCharSenses('%s')" % c), "%s 여러 뜻" % c)
        # 조합식이 실제 부품과 맞는다(足 + 各 = 路 처럼)
        self.assertEqual(js(self.ctx, "HanjaCore.formulaOf(HanjaCore.entry('距'))"), "足 + 巨")
        self.assertEqual(js(self.ctx, "HanjaCore.formulaOf(HanjaCore.entry('促'))"), "人 + 足")
        self.assertEqual(j(self.ctx, "HanjaCore.linkOfChar('促')")["parentRole"], "소리", "促에서 足은 소리 역할")



if __name__ == "__main__":
    unittest.main()
