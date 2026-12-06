/* 한자끝판왕 · 졸라맨 낙서 그림(SVG) — 2026-12-05 사용자 지시
   "그림을 옛날 졸라맨처럼 간단한 낙서같은걸로 넣어도 좋을것 같네"
   - 글자의 썰(탄생 스토리 · 이렇게 외우면 안 잊는다) 옆에 붙는 손그림 느낌의 선화.
   - viewBox 0 0 120 92, 선은 currentColor 하나. 글자마다 장면 하나(없으면 안 그린다).
   - 이 파일은 DOM 을 쓰지 않는다 — 검사가 quickjs 로 그대로 읽는다. */
(function () {
  /* ---------- 도구 ---------- */
  function p(d) { return '<path d="' + d + '"/>'; }
  function c(x, y, r) { return '<circle cx="' + x + '" cy="' + y + '" r="' + r + '"/>'; }
  function el(cx, cy, rx, ry) { return '<ellipse cx="' + cx + '" cy="' + cy + '" rx="' + rx + '" ry="' + ry + '"/>'; }
  function dot(x, y, r) { return '<circle cx="' + x + '" cy="' + y + '" r="' + (r || 1.7) + '" fill="currentColor" stroke="none"/>'; }
  function n(v) { return Math.round(v * 10) / 10; }

  /* ---------- 사람(졸라맨) ----------
     머리 중심이 (0,0), 발끝이 y≈35. 자세마다 팔·다리 선만 바꾼다. */
  var POSE = {
    stand: "M0 6.4V20M0 20L-7.5 35M0 20L7.5 35M0 11L-8.5 23M0 11L8.5 23",
    walk: "M0 6.4V20M0 20L-10 34M0 20L9 34M0 11L-8 21M0 11L8 17",
    run: "M0 6.4V19M0 19L-11 28M0 19L9 33M0 11L-9 14M0 11L9 10",
    cheer: "M0 6.4V20M0 20L-8 34M0 20L8 34M0 11L-9 1M0 11L9 1",
    point: "M0 6.4V20M0 20L-7.5 35M0 20L7.5 35M0 11L11 6M0 11L-8.5 23",
    look: "M0 6.4V20M0 20L-7.5 35M0 20L7.5 35M0 11L-7 4M-7 4L-1 1M0 11L8.5 23",
    reach: "M0 6.4V20M0 20L-7.5 35M0 20L7.5 35M0 11L10 24M0 11L-8.5 23",
    carry: "M0 6.4V20M0 20L-7.5 35M0 20L7.5 35M0 11L7 13M0 11L-7 13",
    dig: "M0 6.4V20M0 20L-8 35M0 20L8 35M0 11L7 17M0 11L-6 19",
    sit: "M0 6.4V16M0 16L-8 20L-8 31M0 16L8 20L8 31M0 11L-7 20M0 11L7 20",
    kneel: "M0 6.4V16M0 16L-7 21L-7 31M0 16L6 23L14 23M0 11L-6 18M0 11L6 16",
    lie: "M6.4 0H22M13 0L17 -11M13 0L20 5M22 0L31 -4L35 3",
    lean: "M0 6.4V20M0 20L-6 35M0 20L7 35M0 11L-6 2M0 11L6 2",
    chest: "M0 6.4V20M0 20L-7.5 35M0 20L7.5 35M0 11L-6 15M-6 15L-3 7M0 11L8.5 23",
    think: "M0 6.4V20M0 20L-7.5 35M0 20L7.5 35M0 11L-6 1M-6 1L-2 -2M0 11L8.5 23",
    push: "M0 6.4V19M0 19L-9 33M0 19L8 33M0 11L11 12M0 11L9 8",
    swing: "M0 6.4V20M0 20L-9 33M0 20L8 33M0 11L10 4M0 11L-2 6",
    hands: "M0 6.4V20M0 20L-7.5 35M0 20L7.5 35M0 11L-4 16M0 11L4 16"
  };
  function man(x, y, pose, o) {
    o = o || {};
    var s = o.s || 1;
    return '<g transform="translate(' + x + ' ' + y + ') scale(' + (o.flip ? -s : s) + ' ' + s + ')">' +
      c(0, 0, 6.4) + p(POSE[pose] || POSE.stand) + "</g>";
  }
  function woman(x, y, o) {
    o = o || {};
    var s = o.s || 1;
    return '<g transform="translate(' + x + ' ' + y + ') scale(' + (o.flip ? -s : s) + ' ' + s + ')">' +
      c(0, 0, 6.4) + p("M-6.2 3q-2 7 1 9M6.2 3q2 7-1 9") +
      p("M0 6.4V16M0 16L-11 32H11ZM0 11L-8 20M0 11L8 20M-5 32V35M5 32V35") + "</g>";
  }

  /* ---------- 사물 ---------- */
  function ground(x1, x2, y) { return p("M" + x1 + " " + y + "H" + x2); }
  function dashed(y) { return '<path d="M8 ' + y + 'H112" stroke-dasharray="2 7"/>'; }

  function tree(x, base, h, o) {
    o = o || {};
    var r = h * 0.34, cy = base - h + r * 0.85;
    var s = "M" + x + " " + base + "V" + (base - h * 0.5) +
      "M" + x + " " + (base - h * 0.4) + "L" + (x - h * 0.22) + " " + (base - h * 0.62) +
      "M" + x + " " + (base - h * 0.34) + "L" + (x + h * 0.2) + " " + (base - h * 0.54);
    var out = p(s);
    if (!o.bare) out += c(x, cy, r);
    return out;
  }
  function sun(x, y, r) {
    var s = c(x, y, r);
    for (var i = 0; i < 8; i++) {
      var a = i * Math.PI / 4;
      s += p("M" + n(x + Math.cos(a) * (r + 4)) + " " + n(y + Math.sin(a) * (r + 4)) + "L" +
        n(x + Math.cos(a) * (r + 9)) + " " + n(y + Math.sin(a) * (r + 9)));
    }
    return s;
  }
  function moon(x, y, r) {
    return p("M" + x + " " + (y - r) + "a" + r + " " + r + " 0 1 0 0 " + (2 * r) +
      "a" + n(r * 0.78) + " " + n(r * 0.78) + " 0 1 1 0 " + (-2 * r) + "z");
  }
  function star(x, y, r) {
    var k = r * 0.3;
    return p("M" + x + " " + (y - r) + "L" + n(x + k) + " " + n(y - k) + "L" + (x + r) + " " + y +
      "L" + n(x + k) + " " + n(y + k) + "L" + x + " " + (y + r) + "L" + n(x - k) + " " + n(y + k) +
      "L" + (x - r) + " " + y + "L" + n(x - k) + " " + n(y - k) + "Z");
  }
  function z(x, y, s) {
    s = s || 1;
    return p("M" + x + " " + y + "h" + n(7 * s) + "l" + n(-7 * s) + " " + n(7 * s) + "h" + n(7 * s));
  }
  function cloud(x, y, s) {
    s = s || 1;
    var r = 8 * s;
    return c(n(x - r), y, r) + c(n(x + r * 0.2), n(y - r * 0.55), n(r * 1.15)) + c(n(x + r * 1.35), n(y - r * 0.05), n(r * 0.85));
  }
  function rain(x1, x2, y, n2, len) {
    len = len || 7;
    var s = "", span = x2 - x1, cnt = n2 || 5;
    for (var i = 0; i < cnt; i++) {
      var x = x1 + span * (cnt === 1 ? 0.5 : i / (cnt - 1));
      s += p("M" + n(x) + " " + y + "l-2 " + len);
    }
    return s;
  }
  function waves(x1, x2, y, deps) {
    var s = "", span = x2 - x1, d = deps || 3;
    for (var i = 0; i < d; i++) {
      var yy = y + i * 5, step = span / 4;
      s += p("M" + x1 + " " + yy +
        "q" + n(step / 2) + " -5 " + n(step) + " 0" +
        "t" + n(step) + " 0" +
        "t" + n(step) + " 0" +
        "t" + n(step) + " 0");
    }
    return s;
  }
  function fire(x, base, s) {
    s = s || 1;
    var h = 20 * s, w = 11 * s;
    return p("M" + (x - w) + " " + base + "q" + w + " -4 " + (2 * w) + " 0" +
      "M" + (x - w * 0.7) + " " + base + "q" + n(w * 0.2) + " " + n(-h * 0.55) + " " + n(w * 0.2) + " " + n(-h * 0.75) +
      "q" + n(w * 0.1) + " " + n(h * 0.25) + " " + n(w * 0.3) + " " + n(h * 0.1) +
      "q" + n(w * 0.35) + " " + n(-h * 0.3) + " " + n(w * 0.15) + " " + n(h * 0.65) + "z") +
      p("M" + (x + w * 0.8) + " " + base + "q" + n(-w * 0.15) + " " + n(-h * 0.3) + " 0 " + n(-h * 0.45) +
        "q" + n(w * 0.1) + " " + n(h * 0.3) + " " + n(w * 0.25) + " " + n(h * 0.45));
  }
  function bottle(x, y, rot) {
    return '<g transform="rotate(' + (rot || -18) + " " + x + " " + y + ')">' +
      '<rect x="' + (x - 6.5) + '" y="' + (y - 9) + '" width="13" height="22" rx="4"/>' +
      p("M" + x + " " + (y - 9) + "V" + (y - 15)) + "</g>";
  }
  function cup(x, y) {
    return p("M" + (x - 6) + " " + (y - 6) + "h12l-2 12h-8z");
  }
  function jar(x, base, w, h) {
    return p("M" + (x - w * 0.4) + " " + (base - h) + "h" + n(w * 0.8) +
      "M" + (x - w * 0.28) + " " + (base - h) + "c" + n(-w * 0.2) + " " + n(h * 0.2) + " " + n(-w * 0.22) + " " + n(h * 0.7) + " " + n(w * 0.05) + " " + n(h * 0.92) +
      "h" + n(w * 0.46) +
      "c" + n(w * 0.27) + " " + n(-h * 0.22) + " " + n(w * 0.25) + " " + n(-h * 0.72) + " " + n(w * 0.05) + " " + n(-h * 0.92) +
      "M" + (x - w * 0.3) + " " + (base - h * 0.32) + "h" + n(w * 0.6));
  }
  function house(x, base, w, h) {
    return p("M" + (x - w / 2) + " " + (base - h * 0.5) + "L" + x + " " + (base - h) + "L" + (x + w / 2) + " " + (base - h * 0.5) +
      "M" + (x - w / 2 + 3) + " " + (base - h * 0.5) + "V" + base + "H" + (x + w / 2 - 3) + "V" + (base - h * 0.5)) +
      p("M" + (x - 5) + " " + base + "V" + (base - h * 0.26) + "H" + (x + 5) + "V" + base);
  }
  function door(x, base, w, h, open) {
    var s = p("M" + (x - w / 2) + " " + base + "V" + (base - h) + "H" + (x + w / 2) + "V" + base);
    if (open) s += p("M" + (x - w / 2 + 4) + " " + base + "V" + (base - h + 4) + "L" + (x - w / 2 + 14) + " " + (base - h + 10) + "V" + (base - 6));
    else s += p("M" + x + " " + (base - h) + "V" + base);
    s += dot(x + (open ? -w / 2 + 9 : w / 2 - 5), base - h * 0.5, 1.6);
    return s;
  }
  function mountain(x, base, w, h) {
    return p("M" + (x - w / 2) + " " + base + "L" + (x - w * 0.14) + " " + (base - h) + "L" + (x + w * 0.06) + " " + (base - h * 0.55) +
      "L" + (x + w * 0.26) + " " + (base - h * 0.92) + "L" + (x + w / 2) + " " + base);
  }
  function boat(x, y, s) {
    s = s || 1;
    return p("M" + (x - 15 * s) + " " + y + "h" + n(30 * s) + "l" + n(-5 * s) + " " + n(7 * s) + "h" + n(-20 * s) + "z") +
      p("M" + x + " " + y + "V" + n(y - 20 * s) + "l" + n(13 * s) + " " + n(16 * s) + "z");
  }
  function fish(x, y, s, flip) {
    s = s || 1;
    return '<g transform="translate(' + x + " " + y + ") scale(" + (flip ? -s : s) + " " + s + ')">' +
      el(0, 0, 10, 6) + p("M10 0l7 -5v10z") + dot(-3, -1, 1.2) + "</g>";
  }
  function cart(x, base, s) {
    s = s || 1;
    return p("M" + (x - 14 * s) + " " + (base - 14 * s) + "h" + n(22 * s) + "l" + n(5 * s) + " " + n(10 * s) + "h" + n(-24 * s) + "z") +
      p("M" + (x - 20 * s) + " " + (base - 4 * s) + "l" + n(10 * s) + " " + n(-8 * s)) +
      c(n(x - 8 * s), n(base + 1), n(4 * s)) + c(n(x + 9 * s), n(base + 1), n(4 * s));
  }
  function bee(x, y, s, rot) {
    s = s || 1;
    return '<g transform="translate(' + x + " " + y + ") rotate(" + (rot || 0) + ') scale(' + s + ')">' +
      el(0, 0, 6, 4) + p("M-5 0h10") + p("M-2 0h4") +
      '<path d="M-1 -4q3 -5 5 0M2 -3q3 -4 4 0"/>' + dot(4, -1, 1) + "</g>";
  }
  function snake(x, y, s) {
    s = s || 1;
    return '<g transform="translate(' + x + " " + y + ") scale(" + s + ')">' +
      p("M-24 8q6 -10 12 -2t12 -4q6 -8 12 2") + c(18, 3, 3.4) + dot(20, 2, 1) +
      p("M20 6l5 2") + "</g>";
  }
  function ghost(x, y, s) {
    s = s || 1;
    return '<g transform="translate(' + x + " " + y + ") scale(" + s + ')">' +
      c(0, -6, 12) + p("M-12 -2v22l5 -4 4 5 4 -5 4 5 4 -5 5 4V-2") +
      dot(-4, -8, 1.4) + dot(4, -8, 1.4) + "</g>";
  }
  function crown(x, y, s) {
    s = s || 1;
    return p("M" + (x - 11 * s) + " " + y + "v" + n(-9 * s) + "l" + n(6 * s) + " " + n(5 * s) + "l" + n(5 * s) + " " + n(-8 * s) +
      "l" + n(5 * s) + " " + n(8 * s) + "l" + n(6 * s) + " " + n(-5 * s) + "v" + n(9 * s) + "z") +
      dot(x, n(y - 10 * s), n(1.4 * s)) + dot(n(x - 11 * s), y, n(1.4 * s)) + dot(n(x + 11 * s), y, n(1.4 * s));
  }
  function heart(x, y, s) {
    s = s || 1;
    return p("M" + x + " " + n(y + 8 * s) + "C" + n(x - 16 * s) + " " + n(y - 4 * s) + " " + n(x - 6 * s) + " " + n(y - 14 * s) + " " + x + " " + n(y - 5 * s) +
      "C" + n(x + 6 * s) + " " + n(y - 14 * s) + " " + n(x + 16 * s) + " " + n(y - 4 * s) + " " + x + " " + n(y + 8 * s) + "z");
  }
  function coins(x, base, s) {
    s = s || 1;
    var out = "";
    for (var i = 0; i < 3; i++) out += el(x, base - i * 5 * s, 9 * s, 3.6 * s);
    out += el(x, base - 15 * s, 5 * s, 2.2 * s);
    return out;
  }
  function bubble(x, y, w, h, flip) {
    return p("M" + (x - w / 2) + " " + y + "h" + w + "v" + h + "h" + n(-w * 0.55) + "l" + (flip ? 6 : -6) + " 8v-8h" + n(-w * 0.45) + "z");
  }
  function note(x, y, s) {
    s = s || 1;
    return el(x, y, 3.4 * s, 2.6 * s) + p("M" + n(x + 3.4 * s) + " " + y + "V" + n(y - 12 * s) + "q" + n(5 * s) + " " + n(3 * s) + " " + n(6 * s) + " " + n(2 * s));
  }
  function grass(x, base, s) {
    s = s || 1;
    return p("M" + x + " " + base + "q" + n(-4 * s) + " " + n(-8 * s) + " " + n(-1 * s) + " " + n(-11 * s) +
      "M" + x + " " + base + "q2 " + n(-9 * s) + " 0 " + n(-13 * s) +
      "M" + x + " " + base + "q" + n(4 * s) + " " + n(-7 * s) + " " + n(2 * s) + " " + n(-10 * s));
  }
  function fruit(x, y, r) {
    return c(x, y, r) + p("M" + x + " " + (y - r) + "v-4");
  }
  function clock(x, y, r, hh, mm) {
    return c(x, y, r) + p("M" + x + " " + y + "L" + n(x + r * 0.55 * Math.cos(hh)) + " " + n(y + r * 0.55 * Math.sin(hh))) +
      p("M" + x + " " + y + "L" + n(x + r * 0.8 * Math.cos(mm)) + " " + n(y + r * 0.8 * Math.sin(mm)));
  }
  function flag(x, base, h) {
    return p("M" + x + " " + base + "V" + (base - h)) + p("M" + x + " " + (base - h) + "l14 5-14 5z");
  }
  function drop(x, y, s) {
    s = s || 1;
    return p("M" + x + " " + n(y - 8 * s) + "q" + n(5 * s) + " " + n(8 * s) + " 0 " + n(12 * s) +
      "q" + n(-5 * s) + " " + n(-4 * s) + " 0 " + n(-12 * s) + "z");
  }
  function lines(x, y, s, dir) {
    s = s || 1;
    var d = dir || 1;
    return p("M" + x + " " + y + "h" + n(d * 9 * s) + "M" + n(x + d * 2 * s) + " " + n(y + 4 * s) + "h" + n(d * 8 * s) +
      "M" + n(x + d * 3 * s) + " " + n(y - 4 * s) + "h" + n(d * 7 * s));
  }
  function sprout(x, base, s) {
    s = s || 1;
    return p("M" + x + " " + base + "V" + n(base - 12 * s) +
      "M" + x + " " + n(base - 8 * s) + "q" + n(-9 * s) + " " + n(-2 * s) + " " + n(-8 * s) + " " + n(-8 * s) +
      "q" + n(8 * s) + " " + n(-1 * s) + " " + n(8 * s) + " " + n(8 * s) +
      "M" + x + " " + n(base - 11 * s) + "q" + n(8 * s) + " 0 " + n(8 * s) + " " + n(-7 * s) +
      "q" + n(-7 * s) + " 0 " + n(-8 * s) + " " + n(7 * s));
  }
  function umbrella(x, y, s) {
    s = s || 1;
    return p("M" + n(x - 20 * s) + " " + y + "a" + n(20 * s) + " " + n(14 * s) + " 0 0 1 " + n(40 * s) + " 0" +
      "M" + n(x - 10 * s) + " " + y + "q" + n(10 * s) + " " + n(-6 * s) + " " + n(20 * s) + " 0" +
      "M" + x + " " + y + "v" + n(16 * s) + "q0 4 5 3");
  }
  function book(x, y, s) {
    s = s || 1;
    return p("M" + n(x - 9 * s) + " " + y + "v" + n(-12 * s) + "h" + n(18 * s) + "v" + n(12 * s) +
      "M" + x + " " + y + "v" + n(-12 * s) + "M" + n(x - 9 * s) + " " + n(y - 4 * s) + "q" + n(5 * s) + " " + n(-3 * s) + " " + n(9 * s) + " 0" +
      "q" + n(4 * s) + " " + n(3 * s) + " " + n(9 * s) + " 0");
  }
  function stone(x, base, s) {
    s = s || 1;
    return p("M" + n(x - 14 * s) + " " + base + "l" + n(3 * s) + " " + n(-13 * s) + "l" + n(9 * s) + " " + n(-4 * s) +
      "l" + n(10 * s) + " " + n(5 * s) + "l" + n(2 * s) + " " + n(12 * s) + "z");
  }
  function broom(x, base, s) {
    s = s || 1;
    return p("M" + n(x + 8 * s) + " " + n(base - 26 * s) + "L" + n(x - 2 * s) + " " + base +
      "M" + n(x - 6 * s) + " " + n(base - 2 * s) + "q" + n(6 * s) + " " + n(-4 * s) + " " + n(11 * s) + " 0" +
      "M" + n(x - 4 * s) + " " + n(base - 6 * s) + "l" + n(8 * s) + " " + n(2 * s));
  }
  function pot(x, base, w, h) {
    return el(x, base, w * 0.5, 4) + p("M" + (x - w / 2) + " " + base + "v" + (-h) + "h" + w + "v" + h) +
      p("M" + (x - w / 2 - 4) + " " + (base - h + 4) + "h" + (w + 8));
  }
  function pig(x, base, s) {
    s = s || 1;
    return '<g transform="translate(' + x + " " + base + ") scale(" + s + ')">' +
      el(0, -8, 13, 8) + c(11, -13, 6) + p("M17 -14h4M17 -11h4") + dot(12, -15, 1) +
      p("M-13 -6q-6 -1 -4 4M-6 -1v4M4 -1v4") + "</g>";
  }
  function hen(x, base, s) {
    s = s || 1;
    return '<g transform="translate(' + x + " " + base + ") scale(" + s + ')">' +
      el(0, -8, 10, 7) + c(9, -17, 4.4) + p("M9 -21l2 -4 2 4") + p("M12 -17l4 1") +
      p("M-3 -2v3M4 -2v3M-10 -8l-5 -3") + dot(10, -18, 1) + "</g>";
  }
  function eye(x, y, r) {
    return p("M" + (x - r) + " " + y + "q" + r + " " + (-r * 0.9) + " " + (2 * r) + " 0q" + (-r) + " " + (r * 0.9) + " " + (-2 * r) + " 0z") +
      c(x, y, r * 0.32);
  }
  function hand(x, y, s) {
    s = s || 1;
    return '<g transform="translate(' + x + " " + y + ') scale(' + s + ') translate(-50 -55)">' +
      p("M34 88V58c0-6 6-8 8-2l4 10V34c0-6 8-6 8 0v26m0 0V28c0-6 8-6 8 0v32m0 0V36c0-6 8-6 8 0v34c0 12-8 18-18 18z") + "</g>";
  }
  function ear(x, y, s) {
    s = s || 1;
    return '<g transform="translate(' + x + " " + y + ") scale(" + s + ')">' +
      p("M8 -15q-15 -3 -16 13q-1 12 7 15q7 2 7 -5q0 -5 -4 -7q-4 -3 -1 -8q2 -4 7 -3") +
      p("M5 5q0 6 -4 8") + p("M4 -8q-7 1 -7 8") + "</g>";
  }
  function box(x, y, w, h) {
    return '<rect x="' + (x - w / 2) + '" y="' + (y - h / 2) + '" width="' + w + '" height="' + h + '" rx="2"/>' +
      p("M" + (x - w / 2) + " " + (y - h / 2) + "l4 4M" + (x + w / 2) + " " + (y - h / 2) + "l-4 4");
  }
  function knife(x, y, s, rot) {
    s = s || 1;
    return '<g transform="translate(' + x + " " + y + ") rotate(" + (rot || 0) + ') scale(' + s + ')">' +
      p("M-12 4L8 -8q4 -2 5 2q1 3 -2 5L-8 8z") + p("M-12 4l-4 3") + "</g>";
  }
  function path2(x1, y1, x2, y2) {
    return p("M" + x1 + " " + y1 + "q" + n((x2 - x1) * 0.2) + " " + n((y2 - y1) * -0.35) + " " +
      n((x2 - x1) * 0.5) + " " + n((y2 - y1) * 0.4) + "T" + x2 + " " + y2);
  }
  function steam(x, y, s) {
    s = s || 1;
    return p("M" + x + " " + y + "q" + n(5 * s) + " " + n(-6 * s) + " 0 " + n(-12 * s) +
      "M" + n(x + 8 * s) + " " + y + "q" + n(5 * s) + " " + n(-5 * s) + " 0 " + n(-10 * s));
  }

  /* ---------- 글자별 장면 ---------- */
  var D = {};

  /* 기본자 */
  D["一"] = p("M18 46h84") + man(60, 20, "point") ;                       /* 선 하나 위에 선 사람 */
  D["二"] = p("M22 40h76M18 56h84") + man(60, 8, "point");
  D["三"] = p("M26 28h68M20 44h80M14 60h92") + man(60, 4, "point");
  D["日"] = sun(84, 26, 11) + p("M6 78q34 -26 70 -4") + man(34, 42, "cheer");
  D["月"] = moon(84, 26, 12) + star(52, 20, 4) + star(70, 46, 3) + dashed(80) + man(34, 44, "sit");
  D["水"] = drop(72, 32, 1.4) + waves(10, 110, 66, 2) + man(28, 34, "reach") + rain(62, 96, 44, 2, 5);
  D["火"] = fire(80, 78, 1.2) + man(34, 40, "carry") + p("M44 50q-6 4 -10 2M50 46q-6 4 -10 2");
  D["木"] = tree(80, 82, 58) + man(34, 40, "point") + p("M18 82h92");
  D["金"] = coins(78, 76, 1.2) + star(94, 44, 4) + star(64, 40, 3) + man(32, 40, "point");
  D["土"] = p("M56 80q18 -18 36 0") + p("M62 80h24") + man(34, 40, "dig") +
    p("M48 60l10 -16M44 58l10 -16");                                       /* 삽 */
  D["山"] = mountain(78, 80, 74, 52) + p("M70 80h16") + flag(74, 34, 14) + man(26, 40, "walk") +
    p("M18 44l14 34");
  D["川"] = waves(8, 112, 62, 2) + p("M30 52h12M62 52h12M90 52h10") + man(58, 34, "walk");
  D["人"] = man(38, 38, "wave") + man(82, 38, "wave", { flip: true }) + ground(16, 104, 78);
  D["口"] = el(78, 40, 18, 13) + p("M60 36h36M62 30q16 6 32 0") + man(28, 40, "point") +
    p("M46 36q-8 -6 -14 -2M46 44q-8 6 -14 2");
  D["大"] = man(60, 34, "cheer") + p("M20 28h14M86 28h14M14 40h12M94 40h12");
  D["小"] = man(60, 46, "sit", { s: 0.62 }) + p("M30 70h8M78 66h8M44 30h6M72 26h6");
  D["手"] = hand(86, 44, 0.72) + man(30, 40, "wave") + p("M46 24q-8 -6 -16 -4M46 31q-9 -2 -16 2");
  D["足"] = man(70, 38, "run", { flip: true }) + lines(96, 52, 1, 1) +
    '<ellipse cx="26" cy="78" rx="4" ry="2.4"/><ellipse cx="42" cy="72" rx="4" ry="2.4"/><ellipse cx="58" cy="78" rx="4" ry="2.4"/>';
  D["目"] = eye(80, 38, 15) + man(32, 40, "point") + p("M62 26q-6 -4 -12 -2");
  D["耳"] = ear(84, 40, 1.6) + man(30, 40, "think") + p("M58 22q-8 -4 -14 0M60 30q-8 -4 -14 0");
  D["心"] = heart(84, 40, 1.5) + man(36, 40, "chest");
  D["女"] = woman(46, 40) + heart(80, 34, 0.9) + dashed(80);
  D["子"] = man(42, 36, "stand") + man(68, 52, "stand", { s: 0.6 }) + p("M50 46q8 2 12 2") + dashed(78);
  D["力"] = man(58, 36, "cheer") + box(58, 22, 44, 8) + p("M38 42q-6 4 -8 10M78 42q6 4 8 10") + dashed(80);
  D["刀"] = knife(72, 40, 1.5, -18) + man(30, 40, "point") + p("M50 24q-8 -2 -12 4");
  D["田"] = p("M36 50h70v28H36zM36 64h70M59 50v28M82 50v28") + man(16, 44, "dig", { s: 0.9 }) +
    p("M26 62L44 52");
  D["門"] = door(80, 80, 44, 50) + man(34, 40, "walk") + p("M52 36h8M44 44h10");
  D["車"] = cart(82, 78, 1.1) + man(30, 40, "walk") + p("M40 50q16 2 24 12");
  D["雨"] = cloud(76, 26, 1.15) + rain(56, 96, 40, 4, 8) + umbrella(30, 34, 1.05) + man(30, 46, "stand", { s: 0.85 });
  D["言"] = bubble(76, 20, 40, 22) + p("M66 28h20M66 34h14") + man(34, 40, "stand") + p("M46 34q8 -4 12 0");
  D["米"] = p("M40 54q20 -6 40 0") + p("M46 54q4 10 2 18M62 54q0 10 -2 18M56 54v20") + man(84, 40, "carry");
  D["靑"] = sprout(84, 76, 1.5) + p("M62 54q6 2 10 8M64 44q8 -2 12 4") + man(32, 40, "reach") + drop(46, 44, 0.8);
  D["酉"] = jar(80, 80, 40, 44) + hen(32, 78, 1.05) + p("M10 80h100");
  D["虫"] = snake(62, 62, 1.1) + man(86, 34, "cheer", { s: 0.85 }) + p("M104 20v8M101 24h6");
  D["王"] = p("M56 60V38h28v22M52 38h36M56 60h28") /* 의자 */ + man(70, 22, "sit") + crown(70, 12, 0.85) +
    p("M30 46h12M26 54h10");
  D["鬼"] = ghost(80, 40, 1.15) + man(30, 40, "run") + lines(46, 30, 0.9, 1) + drop(44, 26, 0.7);

  /* 파생자 */
  D["休"] = tree(84, 82, 58) + man(52, 34, "lean") + z(38, 20, 0.9) + z(48, 10, 0.7) + ground(10, 104, 82);
  D["沐"] = p("M40 62h40l-4 16H44z") + p("M40 62h40") + man(60, 30, "kneel") +
    p("M40 52q8 -6 16 -2M66 50q8 -4 14 2") + c(46, 44, 2.4) + c(74, 40, 2);
  D["林"] = tree(26, 82, 46) + tree(96, 82, 46) + man(60, 40, "walk") + ground(10, 112, 82);
  D["森"] = tree(20, 82, 38) + tree(60, 82, 50) + tree(100, 82, 34) + man(62, 44, "think", { s: 0.8 }) +
    p("M86 30q-8 -4 -14 0");
  D["校"] = house(78, 80, 56, 44) + flag(54, 36, 16) + man(30, 40, "walk") + box(34, 40, 12, 10) + ground(10, 110, 80);
  D["材"] = tree(84, 80, 54) + man(40, 40, "chop") + p("M41 44L58 22") + p("M54 20q9 -2 11 5q-7 4 -13 1z") +
    p("M18 78h26M18 73h26");
  D["本"] = tree(78, 70, 50) + p("M70 70q-6 8 -12 12M78 70q2 10 0 14M86 70q6 8 10 12") + ground(14, 104, 70) +
    man(30, 38, "point");
  D["江"] = p("M20 58q22 -18 44 0q22 18 44 0") /* 다리 */ + p("M20 58h8M56 58h8M92 58h8") +
    waves(8, 112, 70, 2) + man(56, 32, "walk");
  D["河"] = waves(8, 112, 64, 3) + man(58, 32, "reach") + p("M46 34h24") + fish(74, 68, 0.9, true);
  D["海"] = waves(8, 112, 62, 3) + boat(74, 56, 1.1) + sun(28, 26, 9);
  D["洋"] = waves(6, 114, 58, 3) + boat(72, 50, 1.3) + p("M40 24q8 -6 16 0");
  D["湖"] = p("M12 66q24 -8 48 0t48 0") + man(30, 34, "sit") + p("M36 40l22 -16M58 24l6 4") + fish(84, 60, 1, true) +
    p("M12 74h96");
  D["炎"] = fire(56, 80, 1.1) + fire(84, 80, 0.9) + man(28, 40, "stand") + drop(46, 34, 0.8) + drop(54, 28, 0.7);
  D["燈"] = moon(104, 20, 7) + p("M26 80V34M18 34h16M30 34v6") +
    p("M20 44h20l-4 16H24zM24 60h12") + p("M14 52h-5M44 52h5M30 68v6") +
    man(66, 40, "reach") + p("M80 34h6M80 44h6");
  D["燒"] = pot(72, 62, 26, 14) + fire(72, 78, 0.85) + steam(66, 44, 1) + man(30, 40, "stand") + drop(44, 32, 0.8);
  D["明"] = sun(26, 26, 10) + moon(96, 26, 11) + man(60, 44, "cheer") + dashed(80);
  D["時"] = clock(82, 36, 16, -1.2, -0.4) + sun(30, 24, 8) + man(48, 48, "point", { s: 0.9 }) + dashed(80);
  D["昨"] = moon(88, 22, 9) + star(64, 18, 3) + man(42, 40, "sit") + p("M24 66q10 -6 18 0");
  D["東"] = tree(26, 82, 44) + tree(96, 82, 44) + sun(61, 30, 9) + p("M55 40q6 4 12 0") + man(61, 46, "point", { s: 0.9 });
  D["品"] = box(42, 58, 22, 18) + box(66, 58, 22, 18) + box(54, 38, 22, 18) + man(92, 40, "look", { s: 0.9 });
  D["問"] = door(80, 80, 44, 50) + man(34, 40, "point") + bubble(30, 12, 24, 14) + p("M25 19h10");
  D["名"] = moon(98, 22, 8) + man(38, 38, "wave") + man(78, 38, "wave", { flip: true }) +
    p("M50 28q-6 -6 -12 -2M66 28q6 -6 12 -2");
  D["信"] = man(36, 38, "stand") + man(78, 38, "stand", { flip: true }) + p("M46 46l8 5 8 -5") +
    c(54, 51, 2.2) + dashed(78);
  D["位"] = p("M40 80h44M46 80V66h32v14") + man(62, 32, "stand") + p("M28 40h10M26 48h8");
  D["使"] = man(34, 38, "stand") + man(80, 38, "walk", { flip: true }) + p("M46 28h20M50 22q8 4 14 0");
  D["淸"] = p("M30 56h22l-3 16H33z") + p("M30 56h22") + man(74, 38, "reach") + broom(90, 78, 1) + dashed(80);
  D["請"] = man(54, 36, "hands") + heart(54, 16, 0.7) + bubble(90, 24, 26, 14, true) + p("M84 31h8");
  D["晴"] = sun(76, 26, 12) + man(34, 40, "cheer") + p("M14 78q10 -4 20 0"); 
  D["情"] = man(34, 40, "stand") + man(86, 40, "stand", { flip: true }) + heart(60, 22, 1.1) + dashed(78);
  D["精"] = p("M38 52h34l-4 16H42z") + p("M38 52h34") + p("M48 52v-4M58 52v-4M52 48v-4") + man(86, 38, "reach");
  D["酒"] = jar(26, 80, 32, 40) + ground(10, 112, 80) + man(64, 34, "drink") + bottle(82, 30, -140) + drop(58, 54, 0.6);
  /* ---------- 2026-12-06 원장님 블로그·81칸 HWP 썰 그림 ---------- */
  function bird(x, y, s, flip) {
    s = s || 1;
    return '<g transform="translate(' + x + " " + y + ') scale(' + (flip ? -s : s) + " " + s + ')">' +
      p("M-18 6c2-8 12-12 20-8 4-4 12-4 14 2 1 4-2 7-6 7-3 8-16 10-22 4-3-3-5-4-6-5z") +
      p("M-26 4l6 4-6 4") + dot(11, -1, 1.2) + p("M-4 12v7M2 12v7") + "</g>";
  }
  function egg(x, y, s) {
    s = s || 1;
    return el(x, y, 6 * s, 7.5 * s);
  }
  function nest(x, y, s) {
    s = s || 1;
    return p("M" + n(x - 20 * s) + " " + y + "q" + n(20 * s) + " " + n(14 * s) + " " + n(40 * s) + " 0") +
      p("M" + n(x - 16 * s) + " " + n(y + 4 * s) + "q" + n(16 * s) + " " + n(10 * s) + " " + n(32 * s) + " 0") +
      p("M" + n(x - 12 * s) + " " + n(y - 2 * s) + "l-5 5M" + n(x + 8 * s) + " " + n(y - 2 * s) + "l5 5");
  }
  D["病"] = '<rect x="30" y="46" width="62" height="6" rx="2"/>' + '<path d="M36 52v22M86 52v22M32 74h8M82 74h8"/>' +
    man(62, 40, "lie", { s: 1 }) + p("M40 26h10v10H40zM43 29v4M41 31h8") + cup(104, 60) +
    p("M44 20q-6 -6 -2 -12M52 18q-4 -6 0 -12") + dashed(84);
  D["軍"] = ground(6, 114, 86) + c(34, 78, 11) + c(76, 78, 11) + p("M22 60h66v18H22z") + p("M30 60V44h50v16") +
    p("M44 44V36h22v8") + man(18, 30, "point") + p("M8 30h-6M8 36h-8M8 42h-6");
  D["運"] = ground(6, 114, 86) + c(32, 78, 10) + c(72, 78, 10) + p("M22 62h60v16H22z") + p("M30 62V48h44v14") +
    man(60, 40, "point") + p("M8 50h-6M8 58h-10M8 66h-6") + p("M96 58h10M90 50h6M96 66h8");
  D["醫"] = '<rect x="44" y="20" width="32" height="30" rx="3"><path d="M60 26v18M51 35h18"/></rect>' +
    bottle(30, 72, 0) + cup(100, 74) + p("M86 34l10 10M96 34l-10 10") + man(78, 38, "point") + dashed(84);
  D["醜"] = ghost(76, 40, 1.05) + '<ellipse cx="34" cy="82" rx="16" ry="3"/>' + bottle(20, 74, 88) +
    p("M66 20l-5 -8 7 4M86 20l6 -8 -7 4") + z(96, 58, 1) + z(106, 44, 0.75);
  D["糞"] = '<ellipse cx="38" cy="22" rx="5" ry="8" transform="rotate(-20 38 22)"/>' +
    '<ellipse cx="52" cy="20" rx="5" ry="8" transform="rotate(10 52 20)"/>' +
    '<ellipse cx="46" cy="32" rx="5" ry="8" transform="rotate(25 46 32)"/>' +
    p("M50 42v18") + p("M44 54l6 8 6-8") + p("M30 76q16 -12 32 0t28 0") + p("M36 84q14 -10 26 0t24 0") +
    man(100, 40, "point");
  D["便"] = '<rect x="24" y="22" width="30" height="58" rx="2"/>' + dot(44, 52, 2) + p("M54 22v58") +
    man(80, 44, "sit") + z(102, 50, 1) + z(110, 36, 0.75) + ground(6, 114, 86);
  D["習"] = sun(94, 24, 8) + nest(44, 74, 1) + egg(38, 66, 0.9) + egg(50, 66, 0.9) +
    bird(74, 40, 1.1, true) + p("M60 28q8 -8 16 -6M64 36q8 -6 14 -2");
  D["雇"] = '<rect x="22" y="26" width="26" height="56" rx="2"/>' + dot(42, 56, 2) +
    nest(84, 76, 0.9) + egg(84, 68, 1) + bird(84, 32, 1.1) + p("M92 48q4 6 0 10");
  D["醉"] = ground(6, 114, 84) +
    '<ellipse cx="34" cy="82" rx="16" ry="3"/>' +                 /* 흘린 술 */
    bottle(20, 78, 88) +                                            /* 누운 술병 */
    man(52, 76, "lie", { s: 1.25 }) +                                /* 뻗어 잠든 졸라맨 */
    star(44, 56, 4) + star(60, 50, 3) + star(74, 56, 2.4) +
    z(92, 62, 1) + z(104, 50, 0.75) +
    cup(110, 80);
  D["醒"] = sun(94, 32, 9) + man(52, 44, "sit") + p("M46 30q-6 -6 -2 -12") + star(78, 16, 3) + dashed(80);
  D["酌"] = man(32, 40, "sit") + man(88, 40, "sit", { flip: true }) + cup(52, 66) + cup(68, 66) + bottle(60, 74, 96) +
    p("M40 34q10 -6 18 0M62 34q10 -6 18 0");
  D["釀"] = jar(74, 80, 38, 42) + steam(66, 44, 1) + man(30, 40, "reach") + p("M42 34l22 -14");
  D["蚊"] = bee(92, 30, 0.8, -20) + bee(74, 20, 0.6, -10) + man(44, 40, "cheer", { s: 0.95 }) +
    p("M54 30q-8 -4 -12 2") + drop(36, 30, 0.7);
  D["蛇"] = snake(56, 64, 1.2) + man(88, 34, "cheer", { s: 0.9 }) + p("M100 18v8M97 22h6");
  D["蜂"] = bee(34, 26, 0.9, -14) + bee(54, 16, 0.8, -4) + bee(24, 44, 0.7, 18) + bee(48, 40, 0.65, 10) +
    man(78, 38, "run", { flip: true }) + lines(96, 58, 0.9, 1) + dashed(80);
  D["魅"] = ghost(74, 40, 1.05) + p("M68 22l-4 -7 6 3M80 22l4 -7 -6 3") +
    p("M58 44q-10 -4 -14 2M58 50q-10 4 -14 -2") + man(26, 40, "think", { s: 0.85 });
  D["魂"] = man(46, 76, "lie") + p("M62 66q-8 -12 2 -20t-2 -16") + cloud(88, 22, 0.9) + star(104, 40, 3) +
    ground(6, 114, 82);
  D["忠"] = man(48, 38, "chest") + heart(48, 16, 0.8) + flag(96, 80, 30) + dashed(80);
  D["想"] = cloud(84, 24, 0.95) + star(84, 20, 3) + man(40, 40, "think") + p("M54 30q6 -4 10 -6");
  D["忘"] = man(40, 38, "walk") + bubble(84, 16, 26, 16) + p("M76 22h12M76 27h8") +
    '<path d="M80 44h14M86 52h8" stroke-dasharray="2 5"/>' + dashed(78);
  D["怒"] = man(56, 34, "cheer") + p("M40 16q-8 -2 -10 -10M72 16q8 -2 10 -10") +
    p("M36 26q-8 -6 -10 -14M76 26q8 -6 10 -14") + dashed(80);
  D["惜"] = man(46, 38, "walk", { flip: true }) + p("M56 24q-8 -4 -12 2") + p("M86 74V52M78 60q8 -6 8 -8M94 60q-8 -6 -8 -8") +
    c(86, 48, 4) + dashed(80);
  D["安"] = house(70, 80, 56, 44) + man(70, 44, "sit", { s: 0.85 }) + p("M52 72h36");
  D["字"] = house(70, 78, 56, 42) + man(70, 38, "sit", { s: 0.7 }) + book(70, 66, 0.9);
  D["家"] = house(70, 78, 58, 46) + pig(70, 76, 1.1) + ground(10, 112, 78);
  D["室"] = p("M20 78V30h76v48M20 78h76") + door(76, 78, 22, 34) + man(44, 40, "reach") + p("M34 44h8M34 52h10");
  D["花"] = p("M84 78V48") + p("M84 56q-10 -4 -14 4M84 60q10 -4 14 4") + c(84, 40, 6) +
    p("M78 34q0 -8 6 -10q6 2 6 10M72 40q-8 0 -10 6q2 6 10 6M96 40q8 0 10 6q-2 6 -10 6") + man(34, 40, "look");
  D["苗"] = p("M20 66h84M20 78h84M40 66v12M62 66v12M84 66v12") + p("M52 62q-2 -14 8 -18q10 4 8 18") +
    man(96, 36, "dig");
  D["草"] = man(40, 72, "lie") + grass(74, 80, 1.4) + grass(94, 80, 1.1) + grass(24, 80, 1.2) + sun(100, 24, 8) +
    dashed(80);
  D["男"] = p("M34 54h72v26H34zM34 67h72M58 54v26M82 54v26") + man(16, 42, "dig", { s: 0.92 }) + p("M27 62L44 54");
  D["果"] = tree(72, 78, 54) + fruit(58, 34, 4) + fruit(84, 40, 4) + fruit(72, 50, 3.6) + man(34, 40, "reach") + ground(10, 112, 78);
  D["界"] = p("M10 70h46M64 70h46") + p("M58 44v36M62 44v36") + p("M58 52h4M58 60h4M58 68h4") +
    man(26, 34, "stand", { s: 0.9 }) + man(94, 34, "stand", { s: 0.9, flip: true });
  D["好"] = woman(38, 38) + man(70, 50, "stand", { s: 0.62 }) + p("M46 48q8 2 12 2") + heart(72, 20, 0.8) + dashed(80);
  D["孝"] = man(46, 36, "stand") + man(84, 40, "stand", { s: 0.9 }) + p("M56 42q12 4 20 2") +
    p("M96 40v34M92 72q4 4 8 0") + dashed(80);
  D["動"] = box(84, 46, 30, 30) + man(48, 40, "push") + lines(24, 34, 0.9, 1) + dashed(80);
  D["助"] = box(60, 40, 26, 26) + man(30, 40, "carry") + man(90, 40, "carry", { flip: true }) + dashed(80);
  D["分"] = knife(64, 26, 1.2, 22) + c(30, 58, 12) + p("M30 46v-4M30 58v12M18 58q12 -8 24 0") +
    p("M56 58q10 -8 20 0v12H56z") + p("M56 58h20") + dashed(78);
  D["切"] = knife(62, 30, 1.3, 24) + p("M24 64h34l-4 12H28z") + p("M62 64h34l-4 12H66z") + dashed(78);
  D["聞"] = door(76, 80, 44, 50) + man(30, 40, "look", { flip: true }) + p("M44 26q-8 -4 -12 2M46 34q-8 -2 -12 2");
  D["開"] = door(80, 80, 44, 50, true) + man(34, 40, "reach") + p("M48 36h10M48 44h8");
  D["語"] = man(34, 38, "stand") + man(84, 38, "stand", { flip: true }) + bubble(30, 12, 24, 14) + bubble(88, 12, 24, 14, true) +
    p("M24 19h8M84 19h8");
  D["計"] = p("M24 40h34M24 50h34M24 60h34M28 40v24M38 40v24M48 40v24") + man(82, 36, "point") + p("M70 60h8");
  D["話"] = bubble(58, 16, 44, 20) + p("M44 24h26M44 30h18") + man(36, 40, "stand") + man(78, 40, "stand", { flip: true }) +
    dashed(78);
  D["岩"] = stone(70, 80, 1.5) + man(70, 34, "cheer", { s: 0.85 }) + sun(24, 24, 8) + dashed(80);
  D["島"] = p("M20 78q26 -34 52 0") + waves(8, 112, 82, 1) + man(50, 38, "wave") + p("M74 42q6 -14 12 0") + dashed(78);
  D["銀"] = coins(46, 76, 1.2) + star(82, 40, 4) + star(100, 30, 3) + p("M70 56l8 -8M78 64l10 -10") + dashed(80);
  D["針"] = p("M24 64L90 22") + c(90, 22, 2) + p("M24 64q-10 2 -12 10") +
    p("M12 74h30v12H12zM18 74v6M28 74v6M36 74v6") + man(96, 36, "stand", { s: 0.8 });
  D["地"] = c(56, 44, 22) + p("M40 34q16 8 32 0M36 50q20 10 40 0M52 22q-8 20 0 44M64 22q8 20 0 44") +
    man(94, 38, "point", { s: 0.85 });
  D["城"] = p("M18 78V50h28v6h10v-6h28v28M18 78h84") + door(46, 78, 18, 24) + flag(86, 50, 18) + man(96, 34, "stand", { s: 0.75 });
  D["雲"] = cloud(60, 30, 1.2) + cloud(94, 50, 0.7) + man(34, 50, "look") + p("M46 26q-8 -4 -12 2") + dashed(80);
  D["電"] = p("M68 10L52 44h14l-8 30 24 -36H70z") + man(28, 40, "cheer") + p("M18 20l4 8M38 16l-2 8") + dashed(80);
  D["打"] = man(40, 36, "swing") + p("M52 40l26 -14") + c(92, 24, 4) + lines(96, 54, 0.8, 1) + dashed(78);
  D["持"] = man(56, 38, "carry") + box(56, 42, 30, 24) + p("M34 44q-6 6 -6 14M90 44q6 6 6 14") + dashed(80);
  D["相"] = man(36, 38, "stand") + man(78, 38, "stand", { flip: true }) + p("M46 26q8 -4 14 0M66 26q-8 -4 -14 0") + dashed(78);
  D["看"] = man(40, 38, "look", { flip: true }) + mountain(92, 78, 40, 26) + sun(104, 24, 7) + p("M20 22q6 -4 12 0") + dashed(78);
  D["天"] = man(58, 36, "cheer") + cloud(26, 22, 0.8) + sun(94, 22, 8) + p("M44 14h6M70 12h6");
  D["路"] = path2(10, 80, 100, 56) + p("M18 80q14 -6 26 -4M60 66q14 -6 26 -4") + man(40, 42, "walk") + p("M96 58h8");
  D["露"] = grass(46, 80, 1.6) + drop(38, 60, 0.8) + drop(52, 54, 0.7) + sun(92, 26, 9) + p("M28 80q12 -4 22 0") + dashed(80);
  D["昌"] = sun(40, 30, 10) + sun(74, 30, 10) + man(56, 54, "cheer", { s: 0.9 }) + dashed(80);
  D["唱"] = man(46, 38, "stand") + note(76, 26, 1.1) + note(94, 36, 0.9) + p("M56 26q6 -4 10 0") + dashed(78);
  D["盟"] = man(36, 38, "stand") + man(84, 38, "stand", { flip: true }) + p("M52 40q8 6 16 0") +
    p("M48 56h24l-4 10H52z") + p("M54 62h12") + dashed(80);
  D["談"] = man(34, 40, "sit") + man(86, 40, "sit", { flip: true }) + bubble(36, 14, 28, 16) + bubble(86, 14, 28, 16, true) +
    p("M30 21h10M80 21h10");

  /* ---------- 내보내기 ---------- */
  window.HANJA_DOODLE = D;
  window.renderDoodle = function (ch, size) {
    var body = D[ch];
    if (!body) return "";
    var s = size || 100;
    return '<svg class="doodle-svg" viewBox="0 0 120 92" width="' + s + '" height="' + Math.round(s * 0.77) +
      '" fill="none" stroke="currentColor" stroke-width="2.5" stroke-linecap="round" stroke-linejoin="round" ' +
      'data-doodle="' + ch + '" aria-hidden="true">' + body + "</svg>";
  };
})();
