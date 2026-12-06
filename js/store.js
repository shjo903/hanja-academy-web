/* 한자끝판왕 · 학습 기록 저장 (localStorage)
   - 오답은 D+1 · D+3 · D+7 · D+15 · D+30 간격으로 다시 만난다(망각 방어).
   - 저장이 막힌 환경(파일 직접 열기 등)에서도 앱이 멈추지 않도록 메모리 대체 저장을 둔다. */
(function (global) {
  var KEY = "hanja.v1";
  var INTERVALS = [1, 3, 7, 15, 30];
  var mem = null;

  function safeGet() {
    try { return global.localStorage ? global.localStorage.getItem(KEY) : null; }
    catch (e) { return null; }
  }
  function safeSet(v) {
    try { if (global.localStorage) { global.localStorage.setItem(KEY, v); return true; } }
    catch (e) { /* 저장 불가 → 메모리 */ }
    return false;
  }

  function blank() {
    return {
      v: 1,
      learned: {},          // 글자 → 처음 익힌 날
      attempts: {},         // 글자 → {level, due, right, wrong, last}
      wrong: {},            // 틀린 글자 → 횟수
      days: {},             // 날짜 → 푼 문제 수
      streak: 0,
      lastDay: "",
      settings: { cap: "all", theme: "all", kind: "basic", role: "all" }
    };
  }

  function load() {
    if (mem) return mem;
    var raw = safeGet();
    var d = blank();
    if (raw) {
      try {
        var p = JSON.parse(raw);
        if (p && typeof p === "object") {
          d.learned = p.learned || {};
          d.attempts = p.attempts || {};
          d.wrong = p.wrong || {};
          d.days = p.days || {};
          d.streak = p.streak || 0;
          d.lastDay = p.lastDay || "";
          d.settings = Object.assign(d.settings, p.settings || {});
        }
      } catch (e) { /* 깨진 기록은 버린다 */ }
    }
    mem = d;
    return d;
  }
  function save() { if (mem) safeSet(JSON.stringify(mem)); }
  function reset() { mem = blank(); save(); }

  function today(d) {
    var t = d || new Date();
    var m = t.getMonth() + 1, day = t.getDate();
    return t.getFullYear() + "-" + (m < 10 ? "0" : "") + m + "-" + (day < 10 ? "0" : "") + day;
  }
  function plusDays(iso, n) {
    var p = iso.split("-").map(Number);
    var t = new Date(p[0], p[1] - 1, p[2]);
    t.setDate(t.getDate() + n);
    return today(t);
  }

  function markDay() {
    var s = load(), t = today();
    if (s.lastDay === t) return s;
    var y = plusDays(t, -1);
    s.streak = (s.lastDay === y) ? (s.streak || 0) + 1 : 1;
    s.lastDay = t;
    save();
    return s;
  }

  function learn(c) {
    var s = load();
    if (!s.learned[c]) {
      s.learned[c] = today();
      if (!s.attempts[c]) s.attempts[c] = { level: 0, due: plusDays(today(), 1), right: 0, wrong: 0, last: today() };
      save();
    }
    return s.learned[c];
  }
  function isLearned(c) { return !!load().learned[c]; }

  function record(c, ok) {
    var s = load(), t = today();
    markDay();
    if (!s.attempts[c]) s.attempts[c] = { level: 0, due: plusDays(t, 1), right: 0, wrong: 0, last: t };
    var a = s.attempts[c];
    if (ok) {
      a.right = (a.right || 0) + 1;
      a.level = Math.min((a.level || 0) + 1, INTERVALS.length - 1);
      a.due = plusDays(t, INTERVALS[a.level]);
      if (s.wrong[c]) {
        s.wrong[c] = Math.max(0, s.wrong[c] - 1);
        if (!s.wrong[c]) delete s.wrong[c];
      }
    } else {
      a.wrong = (a.wrong || 0) + 1;
      a.level = 0;
      a.due = plusDays(t, INTERVALS[0]);
      s.wrong[c] = (s.wrong[c] || 0) + 1;
    }
    a.last = t;
    s.days[t] = (s.days[t] || 0) + 1;
    save();
    return a;
  }

  function dueList(day) {
    var s = load(), t = day || today(), out = [];
    Object.keys(s.attempts).forEach(function (c) {
      var a = s.attempts[c];
      if (a && a.due && a.due <= t) out.push({ c: c, due: a.due, level: a.level || 0 });
    });
    out.sort(function (a, b) { return a.due < b.due ? -1 : a.due > b.due ? 1 : 0; });
    return out;
  }
  function wrongList() {
    var s = load(), out = [];
    Object.keys(s.wrong || {}).forEach(function (c) { out.push({ c: c, n: s.wrong[c] }); });
    out.sort(function (a, b) { return b.n - a.n; });
    return out;
  }

  function stats() {
    var s = load(), t = today();
    var learnedN = Object.keys(s.learned).length;
    return {
      learned: learnedN,
      today: s.days[t] || 0,
      streak: s.streak || 0,
      wrong: Object.keys(s.wrong || {}).length,
      due: dueList(t).length
    };
  }

  function settings(patch) {
    var s = load();
    if (patch) {
      ["cap", "theme", "kind", "role"].forEach(function (k) {
        if (Object.prototype.hasOwnProperty.call(patch, k)) s.settings[k] = patch[k];
      });
      save();
    }
    return s.settings;
  }

  global.HanjaStore = {
    INTERVALS: INTERVALS,
    load: load, save: save, reset: reset, today: today, plusDays: plusDays,
    learn: learn, isLearned: isLearned, record: record,
    dueList: dueList, wrongList: wrongList, stats: stats, settings: settings
  };
})(typeof window !== "undefined" ? window : this);
