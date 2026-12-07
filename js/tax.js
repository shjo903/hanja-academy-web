/* 한자끝판왕 · 3대 분류(자연·인간·생활) × 31주제 × 1기본/2확장 로직
   - data/taxonomy.js 를 읽어 주제별 글자판·급수 강조·2급 숨김/생성·원장님 핀을 계산한다.
   - 화면(ui.js)은 여기서 나온 목록만 그린다. DOM 을 쓰지 않아 테스트에서 그대로 돌린다. */
(function (global) {
  var T = global.HANJA_TAXONOMY || { groups: [], themes: [], chars: [], radicals: [] };
  var BY = {};
  T.chars.forEach(function (r) { BY[r.c] = r; });

  var GROUP_ORDER = ["nature", "human", "life"];
  var GRADE_TEXT = { 8: "8급", 7: "7급", 6: "6급", 5: "5급", 4: "4급", 3: "3급", 2: "2급" };

  function groups() { return T.groups.slice(); }
  function themes(group) {
    var out = T.themes.filter(function (t) { return !group || t.g === group; });
    return out.sort(function (a, b) {
      if (a.g !== b.g) return GROUP_ORDER.indexOf(a.g) - GROUP_ORDER.indexOf(b.g);
      return a.order - b.order;
    });
  }
  function theme(id) {
    for (var i = 0; i < T.themes.length; i++) if (T.themes[i].id === id) return T.themes[i];
    return null;
  }
  function group(id) {
    for (var i = 0; i < T.groups.length; i++) if (T.groups[i].id === id) return T.groups[i];
    return null;
  }
  function entry(c) { return BY[c] || null; }
  function is2(r) { return r && Number(r.g) === 2; }
  function isKid(r) { return !!(r && (r.p || (r.r && r.g >= 6) || (global.HANJA_SCENES && global.HANJA_SCENES[r.c]))); }
  function gradeText(g) { return GRADE_TEXT[g] || g + "급"; }

  /* ---------- 보임 규칙 ----------
     ① 3급까지는 언제나 바탕에 깔린다(선택 급수가 아니면 연한 회색).
     ② 2급은 '2급' 단추를 눌렀거나(show2) 원장님이 핀을 꽂았을 때만 목록에 생긴다.
     ③ 급수 단추(cap)는 숨기지 않고 '그 급수 이상'만 선명하게 만든다(dim = 연회색). */
  function shown(r, o) {
    if (!r) return false;
    if (o && o.track === "kid" && !isKid(r)) return false;
    if (is2(r) && !(o.show2 || (o.pins && o.pins[r.c]))) return false;
    if (o.sub && o.sub !== "all" && Number(r.s) !== Number(o.sub)) return false;
    if (o.theme && o.theme !== "all" && r.th !== o.theme) return false;
    if (o.group && r.gr !== o.group) return false;
    return true;
  }
  function bright(r, o) {
    var cap = o && o.cap;
    if (cap == null || cap === "" || cap === "all") return true;
    return Number(r.g) >= Number(cap);
  }
  function order(a, b) {
    if (a.th !== b.th) {
      var ta = theme(a.th), tb = theme(b.th);
      if (ta && tb && ta.g === tb.g) return ta.order - tb.order;
      return GROUP_ORDER.indexOf(a.gr) - GROUP_ORDER.indexOf(b.gr);
    }
    if (a.s !== b.s) return a.s - b.s;      /* 1 기본 → 2 확장 */
    if (a.g !== b.g) return b.g - a.g;      /* 쉬운 글자 먼저 */
    return 0;
  }
  function list(o) {
    o = o || {};
    var out = T.chars.filter(function (r) { return shown(r, o); });
    out.sort(order);
    return out;
  }
  /* 주제별 묶음 — 자연은 日月火水木金土(달력) → 山川雨 → 숫자 순서 */
  function sections(o) {
    o = o || {};
    var rows = list(o), map = {}, out = [];
    themes(o.group).forEach(function (t) { map[t.id] = { theme: t, chars: [] }; });
    rows.forEach(function (r) {
      if (!map[r.th]) map[r.th] = { theme: theme(r.th) || { id: r.th, label: r.th, icon: "" }, chars: [] };
      map[r.th].chars.push(r);
    });
    themes(o.group).forEach(function (t) {
      if (map[t.id] && map[t.id].chars.length) out.push(map[t.id]);
    });
    return out;
  }
  function counts(o) {
    var out = {};
    list(o || {}).forEach(function (r) { out[r.th] = (out[r.th] || 0) + 1; });
    return out;
  }
  function gradeCount(o) {
    var n = {};
    list(o || {}).forEach(function (r) { n[r.g] = (n[r.g] || 0) + 1; });
    return n;
  }
  function wordsOf(c) {
    var r = BY[c];
    return (r && r.w) || [];
  }
  /* 한자어 낱자 풀이 — 아는 글자만 훈·음을 붙여 '滿(가득할 만)' 꼴로 만든다 */
  function parts(hanja) {
    var C = global.HanjaCore;
    var out = [];
    for (var i = 0; i < hanja.length; i++) {
      var ch = hanja.charAt(i);
      var r = BY[ch];
      var g = r || (C && C.entry(ch));
      out.push({ c: ch, hun: (g && (g.h || g.hun)) || "", eum: (g && (g.e || g.eum)) || "" });
    }
    return out;
  }
  function wordNote(w) {
    if (w && w[3]) return w[3];
    return "";
  }

  global.HanjaTax = {
    data: T, groups: groups, themes: themes, theme: theme, group: group,
    entry: entry, is2: is2, isKid: isKid, gradeText: gradeText,
    shown: shown, bright: bright, list: list, sections: sections,
    counts: counts, gradeCount: gradeCount, wordsOf: wordsOf, parts: parts, wordNote: wordNote
  };
})(typeof window !== "undefined" ? window : this);
