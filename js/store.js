/* 한자끝판왕 · 학습 기록 저장 (localStorage)
   - 오답은 D+1 · D+3 · D+7 · D+14 간격으로 다시 만난다(망각 방어).
     2026-12-07 원장님 지시(#34370) — 전 과목 공통: 1·3·7·14일 최소 네 번, 30일 단계는 없다.
       시작 누적오답에서 틀리면 그 회차는 통과로 치지 않고 다음 주(+7일)에 한 번 더 낸다.
   - 2026-12-06 수업 시작 누적오답 · 마칠 때 마무리 오답 테스트 · 새 학년 오답 보관:
     · 오답(attempts)에는 틀린 당시의 학년(grade)을 찍는다. 학년이 비면 '공통'으로 어느 학년에서나 낸다.
     · 그날 실제로 틀린 글자는 dayWrong[날짜]에 따로 모아 마무리 오답 테스트 재료로 쓴다.
     · 시작 복습·마무리 테스트는 하루 한 번(startDay·finalDay)만 안내한다.
   - 저장이 막힌 환경(파일 직접 열기 등)에서도 앱이 멈추지 않도록 메모리 대체 저장을 둔다. */
(function (global) {
  var KEY = "hanja.v1";
  var INTERVALS = [1, 3, 7, 14];
  var WRONG_GAP = 7;      /* 누적오답에서 틀렸을 때 다음 복습까지(일) */
  var mem = null;

  function C() { return global.HanjaCore; }
  function normGrade(v) {
    var c = C();
    return c && c.normGrade ? c.normGrade(v) : String(v || "");
  }
  function normSemester(v) {
    var c = C();
    if (c && c.normSemester) return c.normSemester(v);
    var s = String(v === undefined || v === null ? "" : v).trim();
    return (s === "1" || s === "2") ? s : "";
  }
  function stageOf(grade, semester) {
    var c = C();
    if (c && c.stageOf) return c.stageOf(grade, semester);
    var g = normGrade(grade), s = normSemester(semester);
    return g ? (s ? g + "-" + s : g) : "";
  }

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
      attempts: {},         // 글자 → {level, due, right, wrong, last, grade}
      wrong: {},            // 틀린 글자 → 횟수
      days: {},             // 날짜 → 푼 문제 수
      dayWrong: {},         // 날짜 → { 글자: 틀린 횟수 }  (마무리 오답 테스트)
      startDay: "",         // 마지막으로 시작 누적오답을 마친 날
      finalDay: "",         // 마지막으로 마무리 오답 테스트를 마친 날
      streak: 0,
      lastDay: "",
      settings: {
        cap: "all", theme: "all", kind: "basic", role: "all", grade: "", semester: "", carryGrade: false, lastTheme: "",
        /* 2026-12-08 3대 분류 개편 — 트랙·대분류·소분류·2급·원장님 핀·글꼴 */
        track: "deep", group: "nature", sub: "all", show2: false, pins: {}, font: "serif",
        /* 2026-12-09 체험 등록 — 이름·학교(선생님 화면 [등록]에 이어짐) */
        name: "", school: ""
      }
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
          d.dayWrong = (p.dayWrong && typeof p.dayWrong === "object") ? p.dayWrong : {};
          d.startDay = p.startDay || "";
          d.finalDay = p.finalDay || "";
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
      if (!s.attempts[c]) s.attempts[c] = { level: 0, due: plusDays(today(), 1), right: 0, wrong: 0, last: today(),
        grade: normGrade(s.settings.grade), semester: normSemester(s.settings.semester) };
      save();
    }
    return s.learned[c];
  }
  function isLearned(c) { return !!load().learned[c]; }

  function record(c, ok, opts) {
    opts = opts || {};
    var s = load(), t = today();
    var g = normGrade(s.settings.grade);
    var sem = normSemester(s.settings.semester);
    markDay();
    if (!s.attempts[c]) s.attempts[c] = { level: 0, due: plusDays(t, 1), right: 0, wrong: 0, last: t, grade: g, semester: sem };
    var a = s.attempts[c];
    if (ok) {
      a.right = (a.right || 0) + 1;
      a.level = (a.level || 0) + 1;
      if (a.level >= INTERVALS.length) {
        /* 1·3·7·14 네 번을 통과하면 이 글자는 졸업 — 복습 예정에서 빠진다 (30일 단계 없음) */
        a.level = INTERVALS.length;
        a.done = true;
        a.due = "";
      } else {
        a.done = false;
        a.due = plusDays(t, INTERVALS[a.level]);
      }
      if (s.wrong[c]) {
        s.wrong[c] = Math.max(0, s.wrong[c] - 1);
        if (!s.wrong[c]) delete s.wrong[c];
      }
    } else {
      a.wrong = (a.wrong || 0) + 1;
      /* 2026-12-07 #34370 — 누적오답(복습)에서 틀리면 통과로 치지 않고 다음 주(+7일)에 한 번 더.
         새로 틀린 글자(퀴즈)는 그대로 다음 날(D+1)부터. */
      if (opts.review) {
        a.due = plusDays(t, WRONG_GAP);
      } else {
        a.level = 0;
        a.due = plusDays(t, INTERVALS[0]);
      }
      a.done = false;
      if (g) a.grade = g;                 /* 학년·학기가 정해진 뒤에 틀리면 그 학기 기록으로 */
      if (sem) a.semester = sem;
      s.wrong[c] = (s.wrong[c] || 0) + 1;
      /* 마칠 때 마무리 오답 테스트 재료 — 그날 실제로 틀린 글자 */
      s.dayWrong[t] = s.dayWrong[t] || {};
      s.dayWrong[t][c] = (s.dayWrong[t][c] || 0) + 1;
      pruneDayWrong(s, t);
    }
    a.last = t;
    s.days[t] = (s.days[t] || 0) + 1;
    save();
    return a;
  }

  function pruneDayWrong(s, t) {
    var cutoff = plusDays(t, -7);
    Object.keys(s.dayWrong || {}).forEach(function (d) { if (d < cutoff) delete s.dayWrong[d]; });
  }

  /* 이 글자를 지금 학생에게 내도 되는가 — 같은 학년(같은 학기·뒤 학기) · 학기 미지정 · 이어 풀기 ON */
  function inGrade(a, cur, carry) {
    var c = C();
    var curStage = String(cur || "");
    if (!curStage) return true;
    var stage = a && a.grade ? stageOf(a.grade, a.semester) : "";
    if (!stage) return true;
    if (c && c.keepStage) return c.keepStage(stage, curStage, !!carry);
    return stage === curStage || !!carry;
  }
  /* 지금 학생의 학기 코드(설정의 학년+학기) */
  function currentStage(fromSettings) {
    var st = fromSettings || load().settings;
    return stageOf(st.grade, st.semester);
  }

  function dueList(day, opts) {
    opts = opts || {};
    var s = load(), t = day || today(), out = [];
    var cur = opts.grade !== undefined ? stageOf(opts.grade, opts.semester) : currentStage(s.settings);
    var carry = opts.carry !== undefined ? !!opts.carry : !!s.settings.carryGrade;
    Object.keys(s.attempts).forEach(function (c) {
      var a = s.attempts[c];
      if (!a || a.done || !a.due || a.due > t) return;
      if (!inGrade(a, cur, carry)) return;
      out.push({ c: c, due: a.due, level: a.level || 0, grade: a.grade || "", semester: a.semester || "" });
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

  /* 그날 실제로 틀린 글자 — 마무리 오답 테스트 재료 (학년 필터) */
  function todayWrongs(opts) {
    opts = opts || {};
    var s = load(), t = today();
    var cur = opts.grade !== undefined ? stageOf(opts.grade, opts.semester) : currentStage(s.settings);
    var carry = opts.carry !== undefined ? !!opts.carry : !!s.settings.carryGrade;
    var bucket = s.dayWrong[t] || {};
    var out = [];
    Object.keys(bucket).forEach(function (c) {
      var a = s.attempts[c] || {};
      if (!inGrade(a, cur, carry)) return;
      out.push({ c: c, n: bucket[c], due: a.due || "", level: a.level || 0, grade: a.grade || "", semester: a.semester || "" });
    });
    out.sort(function (a, b) { return b.n - a.n; });
    return out;
  }

  /* 이전 학기·다른 학년으로 보관된 오답 수 — 같은 학년(지금 학기·뒤 학기)·공통만 셈에서 뺀 나머지 */
  function archivedCount(opts) {
    opts = opts || {};
    var s = load();
    var cur = opts.grade !== undefined ? stageOf(opts.grade, opts.semester) : currentStage(s.settings);
    var carry = opts.carry !== undefined ? !!opts.carry : !!s.settings.carryGrade;
    if (!cur || carry) return 0;
    return byTerm(opts).reduce(function (n, row) { return n + row.archived; }, 0);
  }

  /* 학기별 현황 — [{stage, rank, total, queued, archived}] (보관은 지금 설정의 학기 기준) */
  function byTerm(opts) {
    opts = opts || {};
    var s = load();
    var c = C();
    var cur = opts.grade !== undefined ? stageOf(opts.grade, opts.semester) : currentStage(s.settings);
    var carry = opts.carry !== undefined ? !!opts.carry : !!s.settings.carryGrade;
    var map = {}, out = [];
    Object.keys(s.attempts).forEach(function (ch) {
      var a = s.attempts[ch] || {};
      var stage = a.grade ? stageOf(a.grade, a.semester) : "";
      var p = (c && c.stageParts) ? c.stageParts(stage) : null;
      var sk = p ? p.stage : "";
      var row = map[sk];
      if (!row) row = map[sk] = { stage: sk, rank: p ? p.rank : 9999, total: 0, queued: 0, archived: 0 };
      row.total += 1;
      if (!inGrade(a, cur, carry)) row.archived += 1;
      else row.queued += 1;
    });
    Object.keys(map).forEach(function (k) { out.push(map[k]); });
    out.sort(function (x, y) { return x.rank - y.rank; });
    return out;
  }

  function startDone() { return load().startDay === today(); }
  function markStartDone() { var s = load(); s.startDay = today(); save(); }
  function finalDone() { return load().finalDay === today(); }
  function markFinalDone() { var s = load(); s.finalDay = today(); save(); }

  function stats() {
    var s = load(), t = today();
    var learnedN = Object.keys(s.learned).length;
    return {
      learned: learnedN,
      today: s.days[t] || 0,
      streak: s.streak || 0,
      wrong: Object.keys(s.wrong || {}).length,
      due: dueList(t).length,
      archived: archivedCount(),
      todayWrong: todayWrongs().length,
      startDone: startDone(),
      finalDone: finalDone()
    };
  }

  function settings(patch) {
    var s = load();
    if (patch) {
      ["cap", "theme", "kind", "role", "grade", "semester", "track", "group", "sub", "font", "name", "school", "lastTheme"].forEach(function (k) {
        if (Object.prototype.hasOwnProperty.call(patch, k)) s.settings[k] = patch[k];
      });
      if (Object.prototype.hasOwnProperty.call(patch, "carryGrade")) s.settings.carryGrade = !!patch.carryGrade;
      if (Object.prototype.hasOwnProperty.call(patch, "show2")) s.settings.show2 = !!patch.show2;
      if (patch.pins && typeof patch.pins === "object") s.settings.pins = patch.pins;
      s.settings.grade = normGrade(s.settings.grade);
      s.settings.semester = normSemester(s.settings.semester);
      save();
    }
    return s.settings;
  }

  /* =====================================================================
     🧪 처음 온 학생 체험 등록 (2026-12-09 원장님 지시 — 전 과목 체험학습 학교·번호 연계)
     한자끝판왕은 예전에 학생 이름을 받는 화면이 없었다. 이 화면에서 처음 온 학생이
     이름·학교·학생 번호·엄마 번호를 한 번 적으면, 수학 앱과 같은 Supabase(trial_login)에
     체험 학생으로 등록되면서 선생님 화면 체험 목록·[등록]에 바로 뜨게 한다.
       · 이미 수학·영어·국어·과사역에서 체험한 학생이 같은 이름·번호로 등록하면
         같은 학생 기록에 '한자' 과목만 더해진다(수학, 한자).
       · 성공했을 때만 이 기기에 이름·학교를 적어 둔다(다음에 화면에 보임).
       · 학습 기록은 그대로 이 기기(localStorage)에만 남는다. */
  var CLOUD = {
    url: "https://ojkzilteoayhnznptskt.supabase.co",
    key: "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJpc3MiOiJzdXBhYmFzZSIsInJlZiI6Im9qa3ppbHRlb2F5aG56bnB0c2t0Iiwicm9sZSI6ImFub24iLCJpYXQiOjE3OTU4NTg3NTQsImV4cCI6MjExMTQzNDc1NH0.GtbfkLdXlvVkhQCEbWlAbDl9Ju9HL7kCwN4zF5AivUQ"
  };
  var trialToken = null;
  var MY_SUBJECT = "한자";
  function cloudRpc(fn, args) {
    if (typeof fetch !== "function") return Promise.reject(new Error("no_fetch"));
    return fetch(CLOUD.url + "/rest/v1/rpc/" + fn, {
      method: "POST",
      headers: { "Content-Type": "application/json", apikey: CLOUD.key, Authorization: "Bearer " + CLOUD.key },
      body: JSON.stringify(args || {})
    }).then(function (r) {
      if (!r.ok) throw new Error("http_" + r.status);
      return r.json();
    });
  }
  function subjectParts(v) {
    return String(v === null || v === undefined ? "" : v).split(",")
      .map(function (x) { return x.replace(/^\s+|\s+$/g, ""); }).filter(Boolean);
  }
  function mergeSubject(prev, mine) {
    var out = [], parts = subjectParts(prev);
    for (var i = 0; i < parts.length; i++) {
      if (parts[i] === mine || parts[i].split("·").indexOf(mine) >= 0) continue;
      out.push(parts[i]);
    }
    if (mine) out.push(mine);
    return out.join(", ");
  }
  function trialLogin(name, phone8, confirm, guardian8, profile) {
    var n = String(name === null || name === undefined ? "" : name).trim();
    var p = String(phone8 === null || phone8 === undefined ? "" : phone8).replace(/\D/g, "");
    var g = String(guardian8 === null || guardian8 === undefined ? "" : guardian8).replace(/\D/g, "");
    if (!/^\d{8}$/.test(g)) g = "";
    var pf = profile || {};
    var pfSchool = String(pf.school || "").replace(/\s+/g, "").slice(0, 20);
    var pfSubject = String(pf.subject || MY_SUBJECT).trim();
    if (!n) return Promise.resolve({ ok: false, error: "id_required", message: "이름을 입력하세요." });
    if (!/^\d{8}$/.test(p)) return Promise.resolve({ ok: false, error: "pin_format", message: "전화번호 8자리를 다시 확인해 주세요." });
    function statePut(key, value) {
      return cloudRpc("state_put", { p_token: trialToken, p_kind: "student", p_key: key, p_value: value })
        .catch(function () { return { ok: false }; });
    }
    function stateGet(key) {
      return cloudRpc("state_get", { p_token: trialToken, p_kind: "student", p_key: key })
        .then(function (d) { return d && d.value !== undefined ? d.value : d; })
        .catch(function () { return null; });
    }
    function keepProfile(res) {
      if (!res || !res.ok) return Promise.resolve(res);
      var patch = {};
      if (g) patch.parentPhone = "010-" + g.slice(0, 4) + "-" + g.slice(4);
      if (pfSchool) patch.school = pfSchool;
      if (pfSubject) patch.subject = pfSubject;
      if (!Object.keys(patch).length) return Promise.resolve(res);
      patch.updatedAt = new Date().toISOString();
      return statePut("hanja:trialSettings", patch).then(function () {
        if (!pfSubject) return res;
        return stateGet("settings").then(function (cur) {
          if (cur && typeof cur !== "object") cur = null;
          if (cur && cur.ok === false) cur = null;      /* 토큰 오류 응답은 없는 것으로 본다 */
          var prev = cur ? String(cur.subject || "") : "";
          var prevSchool = cur ? String(cur.school || "") : "";
          var prevPhone = cur ? String(cur.parentPhone || "") : "";
          var merged = mergeSubject(prev, pfSubject);
          var needSchool = !prevSchool && !!pfSchool;
          var needPhone = !prevPhone && !!g;
          if (cur && merged === prev && !needSchool && !needPhone) return res;
          var next = {};
          if (cur) for (var k in cur) next[k] = cur[k];
          next.subject = merged;
          if (needSchool) next.school = pfSchool;
          if (needPhone) next.parentPhone = "010-" + g.slice(0, 4) + "-" + g.slice(4);
          next.updatedAt = new Date().toISOString();
          return statePut("settings", next).then(function () { return res; });
        }, function () { return res; });
      }, function () { return res; });
    }
    return cloudRpc("trial_login", { p_name: n, p_phone8: p, p_confirm: !!confirm }).then(function (d) {
      if (!d) return { ok: false, error: "fail", message: "체험 등록을 하지 못했습니다." };
      if (d.ok && d.token) {
        trialToken = d.token;
        /* 성공했을 때만 이 기기에 이름·학교를 적어 둔다 */
        try { settings({ name: n, school: pfSchool || "" }); } catch (e) {}
        return keepProfile({ ok: true, student: d.student || { name: n } });
      }
      return { ok: false, error: d.error || "fail", need_confirm: !!d.need_confirm,
               message: d.message || "체험 등록을 하지 못했습니다." };
    }, function () {
      return { ok: false, error: "network", message: "지금은 체험 등록을 할 수 없습니다. 선생님께 확인하세요." };
    });
  }
  function isTrial() { return !!trialToken; }

  global.HanjaStore = {
    INTERVALS: INTERVALS, WRONG_GAP: WRONG_GAP,
    load: load, save: save, reset: reset, today: today, plusDays: plusDays,
    learn: learn, isLearned: isLearned, record: record,
    dueList: dueList, wrongList: wrongList, todayWrongs: todayWrongs, archivedCount: archivedCount, byTerm: byTerm,
    currentStage: currentStage,
    startDone: startDone, markStartDone: markStartDone,
    finalDone: finalDone, markFinalDone: markFinalDone,
    stats: stats, settings: settings, trialLogin: trialLogin, isTrial: isTrial
  };
})(typeof window !== "undefined" ? window : this);
