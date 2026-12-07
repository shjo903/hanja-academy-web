# -*- coding: utf-8 -*-
"""3대 분류(자연·인간·생활) × 31주제 자료 검사 — 2026-12-08 원장님 전면 개편.

quickjs 로 data/taxonomy.js · js/tax.js 를 그대로 올려 확인한다(DOM 없이).
"""
import json
import os
import re
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import harness  # noqa: E402
from harness import js  # noqa: E402


def ctx():
    return harness.make_ctx()


class TaxonomyData(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.c = ctx()
        cls.data = json.loads(js(cls.c, "JSON.stringify(window.HANJA_TAXONOMY)"))

    def test_three_groups(self):
        ids = [g["id"] for g in self.data["groups"]]
        self.assertEqual(ids, ["nature", "human", "life"])
        labels = [g["label"] for g in self.data["groups"]]
        self.assertEqual(labels, ["자연", "인간", "생활"])

    def test_31_themes_and_labels(self):
        th = [t for t in self.data["themes"] if not t.get("meta")]
        self.assertEqual(len(th), 31, [t["label"] for t in th])
        meta = [t for t in self.data["themes"] if t.get("meta")]
        self.assertEqual([t["label"] for t in meta], ["수(數)"], "31주제 밖의 수 묶음")
        want = {
            "nature": ["천체", "흙과 지형", "광물", "날씨", "물과 강", "불", "가축과 짐승", "새",
                       "물고기와 조개", "벌레", "나무와 풀"],
            "human": ["사람", "머리와 얼굴", "입", "손", "손과 막대기", "발", "고기와 뼈·털", "병", "마음"],
            "life": ["실과 옷", "주거 생활", "농사와 쌀", "음식과 그릇", "붓과 책", "도로와 운송",
                     "칼과 무기", "깃발과 북", "형벌", "귀신과 점", "나라와 고을"],
        }
        got = {}
        for t in th:
            got.setdefault(t["g"], []).append(t["label"])
        for g, labels in want.items():
            for label in labels:
                self.assertIn(label, got[g], "%s/%s" % (g, label))

    def test_every_theme_rich(self):
        for t in self.data["themes"]:
            self.assertGreaterEqual(t["count"], 14, t["label"])

    def test_only_grade_2_to_8(self):
        grades = sorted({r["g"] for r in self.data["chars"]})
        self.assertEqual(grades, [2, 3, 4, 5, 6, 7, 8], "2급까지만(1급·특급 없음)")

    def test_two_tracks_exist(self):
        kid = js(self.c, "HanjaTax.list({track:'kid', show2:true}).length")
        deep = js(self.c, "HanjaTax.list({show2:true}).length")
        self.assertGreaterEqual(kid, 50, "초등 입문 글자")
        self.assertGreater(deep, kid, "심화는 더 많다")
        kid_chars = js(self.c, "JSON.stringify(HanjaTax.list({track:'kid', show2:true}).map(r=>r.c))")
        for c in ["日", "月", "山", "水", "木", "火", "人", "手"]:
            self.assertIn(c, kid_chars)

    def test_radicals_present(self):
        rads = self.data["radicals"]
        self.assertGreaterEqual(len(rads), 120, "부수 135자 분류표")
        by = {r["c"] for r in self.data["chars"]}
        for r in rads:
            self.assertIn(r, by, "부수 %s 가 주제에 들어 있다" % r)
        # 분류표의 대표 부수가 소분류 '1 기본'에 놓인다
        for c in ["日", "月", "火", "水", "木", "金", "土", "山", "雨", "人", "口", "手", "足", "心"]:
            r = js(self.c, "JSON.stringify(HanjaTax.entry('%s'))" % c)
            rec = json.loads(r)
            self.assertEqual(rec["s"], 1, c)
            self.assertEqual(rec["r"], 1, c)

    def test_nature_order_calendar(self):
        """자연은 日月… → 火 → 水 → 木 → 金 → 土, 맨 끝에 수(數)."""
        themes = js(self.c, "JSON.stringify(HanjaTax.themes('nature').map(t=>t.id))")
        order = __import__("json").loads(themes)
        self.assertEqual(order[0], "sky")
        for a, b in [("sky", "fire"), ("fire", "water"), ("water", "plant"), ("plant", "mineral"),
                     ("mineral", "earth"), ("earth", "weather"), ("weather", "beast")]:
            self.assertLess(order.index(a), order.index(b), "%s → %s" % (a, b))
        self.assertEqual(order[-1], "number", "숫자는 자연 맨 끝")
        first = __import__("json").loads(js(self.c, "JSON.stringify(HanjaTax.list({group:'nature', show2:true}).slice(0,2).map(r=>r.c))"))
        self.assertEqual(first, ["日", "月"])

    def test_number_block_order(self):
        nums = js(self.c, "JSON.stringify(HanjaTax.list({theme:'number', show2:true}).map(r=>r.c))")
        order = __import__("json").loads(nums)
        want = list("一二三四五六七八九十百千萬")
        self.assertEqual(order[:13], want)

    def test_2급_hidden_until_pressed(self):
        base = js(self.c, "HanjaTax.list({}).length")
        with2 = js(self.c, "HanjaTax.list({show2:true}).length")
        self.assertGreater(with2, base, "2급은 누를 때만 생긴다")
        two = js(self.c, "HanjaTax.list({show2:true}).filter(r=>HanjaTax.is2(r)).length")
        self.assertEqual(with2 - base, two)
        self.assertGreaterEqual(two, 100)

    def test_pin_always_visible(self):
        c = js(self.c, "HanjaTax.list({show2:true}).filter(r=>HanjaTax.is2(r))[0].c")
        before = js(self.c, "HanjaTax.list({}).filter(r=>r.c==='%s').length" % c)
        self.assertEqual(before, 0)
        pins = '{ "%s": 1 }' % c
        after = js(self.c, "HanjaTax.list({pins:%s}).filter(r=>r.c==='%s').length" % (pins, c))
        self.assertEqual(after, 1, "핀을 꽂으면 2급도 기본 화면에")

    def test_grade_dims_not_hides(self):
        n = js(self.c, "HanjaTax.list({}).length")
        m = js(self.c, "HanjaTax.list({cap:8}).length")
        self.assertEqual(n, m, "급수를 골라도 글자를 숨기지 않는다")
        dim = js(self.c, "HanjaTax.list({cap:8}).filter(r=>!HanjaTax.bright(r,{cap:8})).length")
        self.assertGreater(dim, 0, "선택 급수 밖은 연회색")

    def test_sub_split(self):
        for sub in (1, 2):
            rows = __import__("json").loads(js(self.c, "JSON.stringify(HanjaTax.list({sub:%d, show2:true}).map(r=>r.s))" % sub))
            self.assertTrue(rows, sub)
            self.assertEqual(set(rows), {sub})

    def test_every_char_has_words(self):
        chars = self.data["chars"]
        no = [r["c"] for r in chars if len(r["w"]) < 1]
        self.assertLessEqual(len(no), 25, "한자어가 없는 글자: %s" % "".join(no))
        thin = [r["c"] for r in chars if len(r["w"]) < 3]
        self.assertLess(len(thin), len(chars) * 0.1, "3개 미만 글자 %d자" % len(thin))

    def test_word_shape(self):
        cjk = re.compile(r"^[\u4e00-\u9fff]{2,4}$")
        bad = []
        for r in self.data["chars"]:
            for w in r["w"]:
                h, read, mean = w[0], w[1], w[2]
                if not cjk.match(h) or (r["c"] not in h and {"虫": "蟲", "蟲": "虫"}.get(r["c"]) not in h):
                    bad.append((r["c"], h, "글자"))
                elif len(read) != len(h):
                    bad.append((r["c"], h, "읽기:" + read))
                elif not mean:
                    bad.append((r["c"], h, "뜻"))
        self.assertEqual(bad[:6], [], "%d개" % len(bad))

    def test_word_total(self):
        n = sum(len(r["w"]) for r in self.data["chars"])
        self.assertGreaterEqual(n, 3000, "한자어 %d개" % n)

    def test_mind_words(self):
        for c in ["日", "月", "水", "木", "人", "心", "學", "醉"]:
            n = js(self.c, "HanjaTax.wordsOf('%s').length" % c)
            self.assertGreaterEqual(n, 1, c)

    def test_parts_gloss(self):
        p = __import__("json").loads(js(self.c, "JSON.stringify(HanjaTax.parts('日記'))"))
        self.assertEqual([x["c"] for x in p], ["日", "記"])
        self.assertEqual(p[0]["hun"], "날")
        self.assertEqual(p[0]["eum"], "일")
        self.assertEqual(p[1]["hun"], "기록할")


if __name__ == "__main__":
    unittest.main(verbosity=2)
