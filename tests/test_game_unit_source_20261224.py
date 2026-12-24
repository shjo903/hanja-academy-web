# -*- coding: utf-8 -*-
"""한자끝판왕 · 게임 문항 출처 전수 검사 — 2026-12-24 사용자 지시.

"게임을 하면 배운(방금 학습한) 단원의 문제가 나와야 되는데 다른 단원의 게임 문제가 나온다.
 배운 단원의 문제들 안에서 게임 문제를 만들어야 된다."

전 주제(32개)와 마인드맵 글자(37개)를 실제로 게임에 넣어, 게임에 나오는 모든 문제(부수 합체 목표 글자 ·
한자어 한짝의 한자어)가 그 단원 글자에서만 나왔는지 확인한다. 모자랄 때 다른 단원·전체 목록으로
넓히면 실패.
실행: python3 tests/test_game_unit_source_20261224.py
"""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
APP = os.path.dirname(HERE)
sys.path.insert(0, HERE)

from harness import make_ctx, j  # noqa: E402

ctx = make_ctx()
fails = []
total = []


def ok(name, cond, extra=""):
    total.append(name)
    print(("PASS " if cond else "FAIL ") + name + (("  — " + str(extra)[:240]) if extra and not cond else ""))
    if not cond:
        fails.append(name)


# ---------- 1) 소스 검사: 다른 단원으로 넓히는 fallback 이 없다 ----------
core_src = open(os.path.join(APP, "js", "core.js"), encoding="utf-8").read()
ui_src = open(os.path.join(APP, "js", "ui.js"), encoding="utf-8").read()
ok("core.js — comboGameRound: chars 를 주면 그 글자 안에서만(전체 풀 fallback 없음)",
   'pool = pool.filter(function (d) { return want[d.c]; });' in core_src and 'if (sub.length) pool = sub;' not in core_src)
ok("core.js — matchDeck: chars 를 주면 그 글자 한자어만(6개 미만 fallback 없음)",
   'list = WORD_LIST.filter(function (w) { return w.keys.some(function (c) { return set[c]; }); });' in core_src
   and 'if (sub.length >= 6) list = sub;' not in core_src)
ok("ui.js — 게임 단원 해석(gameUnitFrom·themeGameUnit·lastTheme) 존재",
   "function gameUnitFrom(" in ui_src and "function themeGameUnit(" in ui_src and "lastTheme" in ui_src)
ok("ui.js — 게임 화면은 해석한 단원 글자(u.chars)만 넘긴다",
   "chars: u.chars" in ui_src and "chars: chars" not in ui_src)

# ---------- 2) 전 주제 · 전 지도 글자 전수 검사 ----------
r = j(ctx, r"""(function () {
  var T = window.HANJA_TAXONOMY;
  var out = { themes: [], maps: [], zeroCombo: [], zeroWord: [] };
  var seeds = [11, 101, 1009, 7919, 104729];

  T.themes.forEach(function (th) {
    var chars = HanjaTax.list({ theme: th.id, cap: 'all', track: '', sub: 'all', group: '', show2: true, pins: {}, kind: 'basic' })
      .map(function (x) { return x.c; });
    var want = {}; chars.forEach(function (c) { want[c] = 1; });
    var targets = [], bad = 0, nul = 0;
    seeds.forEach(function (sd) {
      for (var k = 0; k < 20; k++) {
        var g = HanjaCore.comboGameRound(sd + k * 31, { chars: chars });
        if (!g) { nul += 1; continue; }
        targets.push(g.target);
        if (!want[g.target]) bad += 1;
      }
    });
    var deck = HanjaCore.matchDeck(7, chars).map(function (w) { return w.hanja; });
    var allowed = {};
    HanjaCore.words().forEach(function (w) { if (w.keys.some(function (c) { return want[c]; })) allowed[w.hanja] = 1; });
    var badW = 0;
    deck.forEach(function (h) { if (!allowed[h]) badW += 1; });
    var rec = { id: th.id, label: th.label, chars: chars.length, targets: targets.length, nul: nul, bad: bad,
                words: deck.length, badW: badW };
    if (!targets.length) out.zeroCombo.push(rec);
    if (!deck.length) out.zeroWord.push(rec);
    out.themes.push(rec);
  });

  T.chars.forEach(function (row) {
    var hub = HanjaCore.hubChildren(row.c, 'all').map(function (k) { return k.c; });
    if (!hub.length) return;
    var chars = [row.c].concat(hub.filter(function (x) { return x !== row.c; }));
    var want = {}; chars.forEach(function (c) { want[c] = 1; });
    var targets = [], bad = 0;
    seeds.forEach(function (sd) {
      for (var k = 0; k < 20; k++) {
        var g = HanjaCore.comboGameRound(sd + k * 31, { chars: chars });
        if (g) { targets.push(g.target); if (!want[g.target]) bad += 1; }
      }
    });
    var deck = HanjaCore.matchDeck(7, chars).map(function (w) { return w.hanja; });
    var allowed = {};
    HanjaCore.words().forEach(function (w) { if (w.keys.some(function (c) { return want[c]; })) allowed[w.hanja] = 1; });
    var badW = 0;
    deck.forEach(function (h) { if (!allowed[h]) badW += 1; });
    out.maps.push({ c: row.c, chars: chars.length, targets: targets.length, bad: bad, words: deck.length, badW: badW });
  });
  return out;
})()""")

ok("전 주제 32개", len(r["themes"]) == 32, len(r["themes"]))
ok("부수 합체 — 모든 주제에서 목표 글자가 그 주제 글자 안",
   all(t["bad"] == 0 for t in r["themes"]),
   [t for t in r["themes"] if t["bad"]][:3])
ok("한자어 한짝 — 모든 주제에서 한자어가 그 주제 글자를 쓴다",
   all(t["badW"] == 0 for t in r["themes"]),
   [t for t in r["themes"] if t["badW"]][:3])
ok("주제마다 실제로 문항이 나온다(자료 있는 주제)",
   sum(1 for t in r["themes"] if t["targets"] > 0) >= 20 and sum(1 for t in r["themes"] if t["words"] > 0) >= 20,
   (sum(1 for t in r["themes"] if t["targets"] > 0), sum(1 for t in r["themes"] if t["words"] > 0)))
ok("자료가 없는 주제는 다른 주제로 채우지 않고 비어 있다(부수 합체 null)",
   all(t["nul"] == 100 and t["targets"] == 0 for t in r["zeroCombo"]) and len(r["zeroCombo"]) >= 1,
   [(t["id"], t["nul"]) for t in r["zeroCombo"]][:4])
ok("자료가 없는 주제는 다른 한자어로 채우지 않고 빈 덱",
   all(t["words"] == 0 for t in r["zeroWord"]), [(t["id"], t["words"]) for t in r["zeroWord"]][:4])

ok("지도(마인드맵) 글자 37개", len(r["maps"]) == 37, len(r["maps"]))
ok("부수 합체(지도) — 목표 글자가 그 지도 글자 안",
   all(m["bad"] == 0 for m in r["maps"]), [m for m in r["maps"] if m["bad"]][:3])
ok("한자어 한짝(지도) — 한자어가 그 지도 글자를 쓴다",
   all(m["badW"] == 0 for m in r["maps"]), [m for m in r["maps"] if m["badW"]][:3])

# ---------- 3) 지도/단원 밖 글자만 주면 다른 단원으로 넓히지 않는다 ----------
edge = j(ctx, """({
  comboUnknown: HanjaCore.comboGameRound(5, { chars: ['없는글자'] }),
  comboNoneOpt: HanjaCore.comboGameRound(5),
  deckUnknown: HanjaCore.matchDeck(7, ['없는글자']).length,
  deckAll: HanjaCore.matchDeck(7).length
})""")
ok("모르는 글자만 준 부수 합체 = null(전체 풀 fallback 없음)", edge["comboUnknown"] is None, edge["comboUnknown"])
ok("모르는 글자만 준 한자어 덱 = 빈 덱(전체 덱 fallback 없음)", edge["deckUnknown"] == 0, edge["deckUnknown"])
ok("글자 목록을 안 주면 기존 전체 풀(기본 동작 유지)", edge["comboNoneOpt"] is not None and edge["deckAll"] > 6, edge)

print("\n한자끝판왕 게임 문항 출처 전수 검사: %d/%d 통과" % (len(total) - len(fails), len(total)))
sys.exit(1 if fails else 0)
sys.exit(1 if fails else 0)
