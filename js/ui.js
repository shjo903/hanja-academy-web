/* 한자끝판왕 · 화면(해시 라우터 + 렌더링)
   화면: 홈 · 글자 상세(스토리+사방 확장 퍼즐) · ② 조합식 · ③ 파생 한자어 · ④ 동음이의어 · ⑤ 이야기·게임 · 복습 */
(function () {
  var C = window.HanjaCore, S = window.HanjaStore;
  var app = document.getElementById("app");
  var toastEl = document.getElementById("toast");

  var ui = { mapRole: "all", mapPage: 0, branch: null, quiz: null, stopGame: null, reveal: {}, showHun: false, wordOpen: {}, wordAll: false, packPick: "" };

  /* ---------- 작은 도구 ---------- */
  function esc(s) {
    return String(s == null ? "" : s).replace(/[&<>"]/g, function (c) {
      return ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" })[c];
    });
  }
  function toast(msg, kind) {
    if (!toastEl) return;
    toastEl.textContent = msg;
    toastEl.className = "toast on" + (kind ? " " + kind : "");
    clearTimeout(toastEl._t);
    toastEl._t = setTimeout(function () { toastEl.className = "toast"; }, 1700);
  }

  /* ---------- 해설을 읽을 시간을 주고 자동으로 다음 문제 ----------
     2026-12-06 사용자 지시 — "빈칸의 경우 틀렸을 때 설명이 밑에 있으니 잘 안 읽게 되고
     너무 빨리 넘어감 … 문제 아래서 설명하고 보는 시간도 조금 늘려 줘" /
     "자동넘김 안 되는 것도 있고 해설 볼 때도 자동 넘김되어야 됨".
     · 정답 확인은 4초, 오답 해설은 11초 머문 뒤 다음 문제로 넘어간다.
     · 화면을 떠나거나 [다음]을 먼저 누르면 바로 멈춘다(token 으로 낡은 타이머 차단). */
  var QUIZ_AUTO_OK_MS = 4000;
  var QUIZ_AUTO_EXPLAIN_MS = 11000;
  var quizAuto = { id: 0, total: 0, left: 0, label: "", token: 0 };

  function clearQuizAuto() {
    quizAuto.token++;
    if (quizAuto.id) { clearInterval(quizAuto.id); quizAuto.id = 0; }
    quizAuto.left = 0;
  }
  function paintQuizAuto() {
    var n = document.getElementById("quizAutoLeft");
    if (n) n.textContent = "⏱ " + quizAuto.left + "초 뒤 " + quizAuto.label + " (지금 넘기려면 다음 단추)";
  }
  function armQuizAuto(ms, label, onDone) {
    clearQuizAuto();
    var secs = Math.round(Number(ms) / 1000);
    if (!(secs > 0)) return 0;
    var tok = quizAuto.token;
    quizAuto.total = secs;
    quizAuto.left = secs;
    quizAuto.label = label || "다음 문제로";
    paintQuizAuto();
    var myId = setInterval(function () {
      if (tok !== quizAuto.token) { clearInterval(myId); return; }
      quizAuto.left--;
      if (quizAuto.left <= 0) { clearQuizAuto(); onDone(); return; }
      paintQuizAuto();
    }, 1000);
    quizAuto.id = myId;
    return secs;
  }
  function quizAutoHtml() {
    return '<div class="qauto" id="quizAutoHint"><span id="quizAutoLeft"></span></div>';
  }
  function capValue() { var s = S.settings(); return s.cap; }
  function capLabel() {
    var v = capValue();
    if (v === "all" || v == null || v === "") return "전체 급수";
    return v + "급까지";
  }
  function gradeChip() {
    return '<span class="chipgrade" data-act="gradecycle" title="누르면 급수 상한이 바뀝니다">📚 ' + esc(capLabel()) + "</span>";
  }
  /* 머리는 한 줄 — [←] 제목 ······ [⋯] (2026-12-16 세븐 파스텔 표준).
     부가 기능(뒤로·홈·도움말·선생님 호출·학습 도구·글꼴·인쇄·체험 등록·원장님 핀)은
     전부 오른쪽 `⋯` 서랍 하나에 모은다. 왼쪽 `=` 서랍은 홈에서만(트랙·급수·학습 도구). */
  function topbar(title, opts) {
    opts = opts || {};
    return '<header class="top">' +
      (opts.back
        ? '<button class="back" data-act="back" aria-label="뒤로" title="뒤로">←</button>'
        : '<button class="dbtn" data-act="drawer" aria-label="메뉴 열기" title="메뉴"><i></i><i></i></button>') +
      '<div class="brand"><span class="unit' + (title === '한자끝판왕' ? ' brush-brand-unit' : '') + '">' + esc(title) + "</span></div>" +
      '<span class="spacer"></span>' +
      '<button class="hbtn morebtn" data-act="' + (opts.back ? "qmore" : "more") + '" aria-label="더 보기" title="더 보기">⋯</button>' +
      "</header>";
  }
  /* 마침표 뒤 줄바꿈 — 이야기·본문을 문장 단위로 끊어 읽게 한다(세븐 파스텔 원칙 3). */
  function sevText(s) {
    var t = esc(s);
    t = t.replace(/\r?\n+/g, "<br>");
    t = t.replace(/([.!?])\s+(?=[^\s<])/g, "$1<br>");
    return t;
  }
  /* 채점 표시 — 정답이면 문제 카드 위에 색연필 동그라미, 오답이면 색연필 별표.
     그리고 화면 맨 위로 올라가 표시·결과를 바로 보게 한다(js/seven.js). */
  function markAnswer(ok, optSel) {
    var host = document.querySelector(".quizbox") || document.querySelector(".shell");
    if (!host) return;
    /* 한 박자 미룬다 — 채점 직후 붙는 자동넘김 줄(⏱ 4초 뒤 …)까지 다 그려진 뒤에
       자리를 재야 색연필 표시가 정답 선지 위에 정확히 놓인다. */
    setTimeout(function () {
      if (!host.isConnected || !window.Seven || !window.Seven.pencilAt) return;
      var target = null;
      try { target = host.querySelector(optSel + (ok ? ".right" : ".wrong")); } catch (e) { target = null; }
      window.Seven.pencilAt(host, ok, target);
    }, 0);
  }
  function partsHTML(word) {
    return C.splitWord(word.hanja).map(function (p) {
      return '<span class="part">' + esc(p.c) + " " + esc(p.hun) + " " + esc(p.eum) + "</span>";
    }).join("");
  }

  /* ---------- 발음(TTS) — 중국어·일본어·영어 ----------
     2026-12-05 사용자 지시 "🔊 조그만 아이콘 붙여 누르면 발음이 나오고 … 한번만 눌러보면 다 알잖아".
     - 화면에는 라벨 글자를 쓰지 않는다. 버튼의 title·aria-label 에만 '중국어/일본어/영어 발음'을 적는다.
     - 앞 버튼 = 중국어(zh-CN), 뒤 버튼 = 일본어(ja-JP). 한자어·낱자 글자 자체를 읽힌다(일본어 음독).
     - 영어(en-US)는 그 자리에 붙은 영단어를 읽힌다.
     - 검사(tests/test_ui.py)는 speechSynthesis 를 모킹해 lang·text 가 정확히 넘어가는지 본다. */
  /* 세 언어 버튼이 함께 쓰는 스피커 아이콘 — 색은 CSS 의 currentColor 로 버튼 색을 따라간다. */
  var SPK_ICON = '<svg class="spkic" viewBox="0 0 24 24" aria-hidden="true" focusable="false">' +
    '<path d="M3.6 9.6h3.3L11.6 5.5v13L6.9 14.4H3.6z" fill="currentColor"/>' +
    '<path d="M14.6 8.7a4.7 4.7 0 0 1 0 6.6M17.3 6.1a8.4 8.4 0 0 1 0 11.8" fill="none" ' +
    'stroke="currentColor" stroke-width="2.1" stroke-linecap="round"/></svg>';
  var SPEECH_LOG = [];
  function voiceFor(syn, lang) {
    try {
      var vs = (syn.getVoices && syn.getVoices()) || [];
      var want = String(lang).toLowerCase();
      var head = want.split("-")[0];
      var i, v;
      for (i = 0; i < vs.length; i++) {
        v = vs[i];
        if (String(v.lang || "").toLowerCase().replace("_", "-") === want) return v;
      }
      for (i = 0; i < vs.length; i++) {
        v = vs[i];
        if (String(v.lang || "").toLowerCase().indexOf(head) === 0) return v;
      }
    } catch (e) { }
    return null;
  }
  /* 카톡·네이버 인앱 브라우저는 speechSynthesis 가 막혀 있다(2026-12-08 원장님 스크린샷).
     → 인앱이거나 음성 합성이 없으면 Vercel `/api/tts` 프록시로 만든 MP3 를 <audio> 로 재생하고,
       그마저 막히면 바깥 브라우저로 여는 방법을 알려 준다. */
  function isInApp() {
    var ua = (navigator && navigator.userAgent) || "";
    return /KAKAOTALK|NAVER|FBAN|FBAV|Instagram|Line\//i.test(ua);
  }
  function ttsUrl(text, lang) {
    return "api/tts?lang=" + encodeURIComponent(lang || "ko-KR") + "&text=" + encodeURIComponent(String(text).slice(0, 120));
  }
  var audioEl = null;
  function audioSpeak(lang, text, btn) {
    if (!text) return false;
    try {
      if (!audioEl) audioEl = new Audio();
      audioEl.pause();
      audioEl.src = ttsUrl(text, lang);
      SPEECH_LOG.push({ lang: lang, text: text, via: "audio" });
      window.__hanjaSpeak = SPEECH_LOG;
      if (btn) { btn.classList.add("on"); setTimeout(function () { btn.classList.remove("on"); }, 2200); }
      var pr = audioEl.play();
      if (pr && pr.catch) pr.catch(function () {
        if (btn) btn.classList.remove("on");
        toast("소리가 막혔어요. 오른쪽 위 ⋯ 에서 '브라우저로 열기'를 눌러 주세요", "no");
      });
      return true;
    } catch (e) {
      toast("소리가 막혔어요. 오른쪽 위 ⋯ 에서 '브라우저로 열기'를 눌러 주세요", "no");
      return false;
    }
  }
  function speak(lang, text, btn) {
    if (!text) return false;
    var syn = window.speechSynthesis;
    var Utt = window.SpeechSynthesisUtterance;
    if (!syn || typeof Utt !== "function" || isInApp()) return audioSpeak(lang, text, btn);
    try { syn.cancel(); } catch (e) { }            // 앞 발음이 겹치지 않게 끊고 새로 읽는다
    var u = new Utt(text);
    u.lang = lang;
    u.rate = lang === "en-US" ? 0.95 : 0.85;      // 한자는 조금 천천히 또박또박
    var v = voiceFor(syn, lang);
    if (v) u.voice = v;
    SPEECH_LOG.push({ lang: lang, text: text });
    window.__hanjaSpeak = SPEECH_LOG;              // 검사용(앱 동작에는 쓰지 않음)
    var clear = function () {
      if (!btn) return;
      btn.classList.remove("on");
      clearTimeout(btn._spk);
    };
    if (btn) {
      btn.classList.add("on");
      clearTimeout(btn._spk);
      btn._spk = setTimeout(clear, 1700);          // onend 가 오지 않는 기기 대비
    }
    u.onend = clear;
    /* 음성 합성이 실패하면(음성 엔진 없음·인앱 차단) MP3 폴백으로 넘어간다 */
    u.onerror = function () { clear(); audioSpeak(lang, text, btn); };
    syn.speak(u);
    return true;
  }
  function spkBtn(lang, text, label) {
    var cls = lang === "zh-CN" ? "zh" : (lang === "ja-JP" ? "ja" : "en");
    /* 아이콘은 글자(🔊) 대신 같은 모양의 SVG 한 개 — 버튼마다 색만 중국어 빨강·일본어 노랑·영어 초록으로
       바뀐다(2026-12-06 사용자 지시 "중빨 일노 영초", "영어 소리 아이콘도 … 색깔만 바꿔줘").
       기기마다 이모지 글꼴이 달라 같은 버튼이 다른 그림으로 보이던 문제도 없앤다. 라벨 글자는 쓰지 않는다. */
    return '<button class="spk ' + cls + '" type="button" data-act="speak" data-lang="' + lang + '" data-text="' + esc(text) + '"' +
      ' title="' + label + ' 발음" aria-label="' + label + ' 발음으로 듣기">' + SPK_ICON + "</button>";
  }
  /* 한자 옆 — 중국어·일본어 버튼 두 개를 나란히 */
  function spkPair(text) {
    return '<span class="spkrow">' + spkBtn("zh-CN", text, "중국어") + spkBtn("ja-JP", text, "일본어") + "</span>";
  }
  /* 한글 옆·글자 머리 — 영단어 + 영어 발음 버튼 */
  function enBlock(en) {
    if (!en) return "";
    return '<span class="wen"><b>' + esc(en) + "</b>" + spkBtn("en-US", en, "영어") + "</span>";
  }
  function wordEn(h) { return (window.hanjaWordEn && window.hanjaWordEn(h)) || ""; }
  function charEn(c) { return (window.hanjaCharEn && window.hanjaCharEn(c)) || ""; }
  function charSenses(c) { return (window.hanjaCharSenses && window.hanjaCharSenses(c)) || []; }
  /* 여러 뜻 — 한 글자가 지닌 뜻(훈)을 그 뜻의 영단어와 짝지어 1~3개 보여 준다(각 영어 옆에 🔊 en-US).
     대표 훈음은 머리에 그대로 두고, 상세 패널 맨 위에 내려 놓는다.
     (2026-12-06 사용자 지시 "날일은 대표훈은 지금위치 그래로 두구 아래에 해 sun 날 day") */
  function sensesHTML(c) {
    var ss = charSenses(c);
    if (!ss || ss.length < 2) return "";   // 뜻이 하나뿐인 글자는 머리의 훈음 하나로 충분하다
    return '<div class="senses" role="list" aria-label="여러 뜻">' +
      '<span class="slab">여러 뜻</span>' +
      ss.map(function (s) {
        return '<span class="sense" role="listitem"><b>' + esc(s[0]) + "</b>" + enBlock(s[1]) + "</span>";
      }).join("") + "</div>";
  }
  /* 한자어 한 줄 — 처음엔 한자만 보이고, 누르면 음·뜻·낱자 훈음이 열린다.
     (2026-12-05 사용자 피드백: "한자어도 먼저 스스로 읽어보고 클릭하면 음과 뜻이 나오게") */
  function isWordOpen(h) { return !!(ui.wordAll || ui.wordOpen[h]); }
  /* 한자어 한 줄 — 접혀 있을 땐 한자 + ?만. 펼치면 세 줄로 정돈한다.
       ① `醉客 🔊🔊 취객` — 한자 옆에 🔊🔊(앞 중국어 zh-CN · 뒤 일본어 ja-JP), 그 오른쪽에 한글 읽기
       ② `drunk 🔊` — 한글 바로 아래 줄에 영단어 + 영어 발음(en-US), 같은 줄 오른쪽에 뜻
       ③ 맨 아래 줄에 낱자 훈음 칩
     (2026-12-05 피드백 "영어가 한글 밑에 가면 별로인가" — 폰 390px 에서 한 줄에 밀어 넣지 않는다) */
  function wordRow(w) {
    var on = isWordOpen(w.hanja);
    var en = on ? enBlock(wordEn(w.hanja)) : "";
    return '<div class="wcard' + (on ? " on" : "") + '" data-act="wordopen" data-h="' + esc(w.hanja) + '" role="button" tabindex="0" aria-expanded="' + (on ? "true" : "false") + '">' +
      '<div class="wline">' +
      '<span class="wh">' + esc(w.hanja) + "</span>" +
      (on ? spkPair(w.hanja) : "") +
      (on ? '<span class="wr">' + esc(w.read) + "</span>" : "") +
      (on ? "" : '<span class="wq" aria-hidden="true">?</span>') +
      "</div>" +
      (on ? '<div class="wsub">' + en + '<span class="wm">' + esc(w.mean) + "</span></div>" : "") +
      (on ? '<div class="wparts">' + partsHTML(w) + "</div>" : "") +
      "</div>";
  }
  function wordListHTML(ws) {
    return '<div class="wlist">' + ws.map(wordRow).join("") + "</div>";
  }
  function wordToggleHTML() {
    return '<button class="link small wtoggle" data-act="wordall">' + (ui.wordAll ? "모두 가리기" : "모두 보기") + "</button>";
  }
  /* 글꼴 — 기본은 서예 붓글씨(Yuji Syuku), 서랍에서 고딕으로 바꾸면 body.gothic */
  function applyFont() {
    try {
      document.body.classList.toggle("gothic", (S.settings().font || "serif") === "gothic");
    } catch (e) { }
  }
  function render(opts) {
    var y = window.scrollY;
    applyFont();
    route();
    if (opts && opts.keepScroll) window.scrollTo(0, y);
  }


  /* ------------------------------------------------------------------
     2026-12-09 원장님 지시 — 프라이빗노트처럼 '찍기 방지'.
     4지·5지선다(보기 고르기) 문제가 뜨면 5초 동안 보기를 가리고,
     그동안 문제를 먼저 읽게 한다. 5초가 지나면 보기가 나타난다.
     ------------------------------------------------------------------ */
  var HOLD_MS = 5000;
  var hold = { key: "", until: 0, id: null, done: {} };
  /* 보기를 가리고 있는 동안만 참 — 화면에 가림 상자가 떠 있을 때만 반응한다 */
  function holdActive() { return !!hold.key && Date.now() < hold.until && !!document.getElementById('holdSec'); }
  function holdGate(key) {
    if (!key) return false;
    if (hold.key === key) { if (!holdActive()) return false; holdStart(); return true; }
    if (hold.done[key]) return false;
    hold.key = key; hold.until = Date.now() + HOLD_MS; hold.done[key] = 1;
    holdStart();
    return true;
  }
  function holdStart() {
    if (hold.id) return;
    hold.id = setInterval(function () {
      var secEl = document.getElementById("holdSec");
      var barEl = document.getElementById("holdBar");
      if (!secEl) { holdClear(); return; }
      var left = hold.until - Date.now();
      if (left <= 0) {
        holdClear();
        /* 5초가 지나면 보기를 보여 준다.
           누적오답 복습·마무리 오답 테스트는 해시 화면이 아니라 그 자리에 그리는 화면이라
           render()(=route)로 다시 그리면 복습이 닫혀 버린다(2026-12-16 수정) → 그 화면만 다시 그린다. */
        if (ui.review) { renderReviewScreen(); return; }
        render(); return;
      }
      secEl.textContent = String(Math.max(1, Math.ceil(left / 1000)));
      if (barEl) barEl.style.width = Math.min(100, Math.round((1 - left / HOLD_MS) * 100)) + "%";
    }, 100);
  }
  function holdClear() {
    if (hold.id) { clearInterval(hold.id); hold.id = null; }
    hold.key = ""; hold.until = 0;
  }
  function holdHtml() {
    var left = holdActive() ? Math.ceil((hold.until - Date.now()) / 1000) : Math.ceil(HOLD_MS / 1000);
    return '<div class="hold-box" id="holdBox">' +
      '<div class="hold-count"><b id="holdSec">' + Math.max(1, left) + '</b>초</div>' +
      '<div class="hold-bar"><i id="holdBar"></i></div>' +
      '<div class="hold-ghost"><i></i><i></i><i></i><i></i></div>' +
      '</div>';
  }

  /* ---------------- 풀이 읽기 시간 (2026-12-09 원장님 지시) ----------------
     틀려서 해설(정답·이야기·팁)이 열린 순간부터 닫힐 때까지를 초로 재서 기록한다. */
  var explain = { at: 0, key: "" };
  var exLog = [];
  var EX_STORE = "hanja.explain.v1.";
  function exStoreKey() { return EX_STORE + ((S.settings() || {}).name || "anon"); }
  function exRead() { try { return JSON.parse(localStorage.getItem(exStoreKey()) || "{}") || {}; } catch (e) { return {}; } }
  function exWrite(d) {
    try {
      var ks = Object.keys(d.items || {});
      if (ks.length > 400) ks.slice(0, ks.length - 400).forEach(function (k) { delete d.items[k]; });
      var ds = Object.keys(d.days || {}).sort();
      if (ds.length > 60) ds.slice(0, ds.length - 60).forEach(function (k) { delete d.days[k]; });
      localStorage.setItem(exStoreKey(), JSON.stringify(d));
    } catch (e) { }
  }
  function explainOpen(key) { if (explain.at) return; explain.at = Date.now(); explain.key = key || ""; }
  function explainClose() {
    if (!explain.at) return 0;
    var sec = Math.round((Date.now() - explain.at) / 100) / 10;
    var key = explain.key;
    explain.at = 0; explain.key = "";
    if (!key || !(sec >= 0.5) || sec > 1800) return 0;
    exLog.push({ key: key, sec: sec });
    var d = exRead();
    d.items = d.items || {}; d.days = d.days || {};
    var rec = d.items[key] || { sec: 0, n: 0 };
    rec.sec = Math.round((Number(rec.sec || 0) + sec) * 10) / 10;
    rec.n = Number(rec.n || 0) + 1;
    d.items[key] = rec;
    var day = (new Date()).toISOString().slice(0, 10);
    d.days[day] = Math.round((Number(d.days[day] || 0) + sec) * 10) / 10;
    d.updatedAt = new Date().toISOString();
    exWrite(d);
    return sec;
  }
  function exSession() {
    var sum = 0;
    for (var i = 0; i < exLog.length; i++) sum += exLog[i].sec;
    return { n: exLog.length, sec: Math.round(sum * 10) / 10, avg: exLog.length ? Math.round((sum / exLog.length) * 10) / 10 : 0 };
  }

  /* 다음 문제·다음 카드로 넘어갈 때는 항상 맨 위부터 (2026-12-06 #33898) */
  function nextView() { explainClose(); window.scrollTo(0, 0); render(); }

  /* ---------- 옛 5단계 홈(학습 루프 화면) — 2026-12-08 부터 `#/learn` ---------- */
  function viewLearn() {
    var set = S.settings(), stats = S.stats();
    var list = C.list({ cap: set.cap, theme: set.theme, kind: set.kind === "like" ? "basic" : set.kind });
    var next = null;
    for (var i = 0; i < list.length; i++) { if (!S.isLearned(list[i].c)) { next = list[i]; break; } }
    if (!next) next = list[0];
    var sum = C.summary();
    var story = C.stories()[new Date().getDate() % C.stories().length];

    /* 🗂️ 급수 칩에 그 안의 글자 수를 붙인다 (2026-12-07 #34307 — 카테고리를 나누되 한눈에)
       '전체 41 · 8급 25 · 7급 12 …' 처럼 보여 어디에 몇 자가 있는지 누르기 전에 안다. */
    var baseKind = set.kind === "like" ? "basic" : set.kind;
    function capCount(cap) { return C.list({ cap: cap, theme: set.theme, kind: baseKind }).length; }
    /* 급수 칩은 '상한'이라 숫자를 붙이면 오해를 부른다(7급 36자 = 8급까지 합친 수).
       숫자는 '전체'에만 붙이고, 급수별 글자 수는 글자 판의 급수 머리(8급 29자)가 알려 준다. */
    var gradeChips = '<button class="fchip' + (set.cap === "all" ? " on" : "") + '" data-act="grade" data-v="all">전체<small>' + capCount("all") + "</small></button>" +
      C.data.grades.map(function (g) {
        return '<button class="fchip' + (String(set.cap) === String(g.g) ? " on" : "") + '" data-act="grade" data-v="' + g.g + '">' + g.label + "</button>";
      }).join("");

    var kindTabs = [["basic", "기본자"], ["derived", "파생 한자"], ["sound", "소리글자"], ["like", "비슷한 글자"]].map(function (k) {
      return '<button class="tab' + (set.kind === k[0] ? " on" : "") + '" data-act="kind" data-v="' + k[0] + '">' + k[1] + "</button>";
    }).join("");

    var themeChips = '<button class="tg' + (set.theme === "all" ? " on" : "") + '" data-act="theme" data-v="all">전체 주제</button>' +
      C.data.themes.map(function (t) {
        return '<button class="tg' + (set.theme === t.id ? " on" : "") + '" data-act="theme" data-v="' + t.id + '">' + t.icon + " " + t.label + "</button>";
      }).join("");

    /* 급수 머리 — '전체'로 볼 때 41자가 한 덩어리로 보이지 않게 급수별로 한 줄씩 나눈다 */
    var curG = null;
    var cards = list.map(function (e) {
      var learned = S.isLearned(e.c);
      var head = "";
      if (set.cap === "all" && (set.kind === "basic" || set.kind === "derived")) {
        if (e.g !== curG) {
          curG = e.g;
          head = '<div class="graderow"><span class="badge">' + e.g + "급" + '<small>' +
            list.filter(function (x) { return x.g === e.g; }).length + "자</small></span></div>";
        }
      }
      return head + '<button class="charcard k-' + e.kind + '" data-act="char" data-c="' + e.c + '">' +
        '<span class="gg">' + e.g + "급</span>" +
        (learned ? '<span class="learned">✓</span>' : "") +
        '<div class="ch">' + e.c + "</div>" +
        '<div class="he">' + esc(e.hun + " " + e.eum) + "</div>" +
        (C.isSoundCenter(e.c) ? '<span class="role" title="소리글자"></span>' : "") +
        "</button>";
    }).join("") || '<div class="empty">이 조건에 맞는 글자가 없어요. 급수나 주제를 넓혀 보세요.</div>';

    /* 소리글자 탭 — 소리를 빌려 주는 대표 낱자(성부) 트랙 */
    var afterGrid = "";
    if (set.kind === "sound") {
      var leaders = C.soundCenters(set.cap);
      var main = leaders.filter(function (l) { return l.count >= 2; });
      var rest = leaders.filter(function (l) { return l.count < 2; });
      function leaderCard(l) {
        var le = l.entry;
        return '<button class="charcard k-derived" data-act="sound" data-c="' + le.c + '">' +
          '<span class="gg">' + l.count + "글자</span>" +
          '<div class="ch">' + le.c + "</div>" +
          '<div class="he">' + esc(le.hun + " " + le.eum) + "</div>" +
          '<span class="role" title="소리글자"></span></button>';
      }
      cards = main.map(leaderCard).join("") || '<div class="empty">소리글자가 없어요.</div>';
      afterGrid = '';
    }

    /* 비슷한 글자 탭 — 글자 카드 대신 사전 네 갈래(비슷한 글자·헷갈리는 말·소리글자·주제 묶음)를 보여 준다 */
    if (set.kind === "like") {
      var dc = C.dictCounts();
      cards = [
        { k: "like", t: "비슷한 글자", s: "닮아서 헷갈리는 글자를 나란히", n: dc.like + "묶음" },
        { k: "trap", t: "헷갈리는 말", s: "잘못 쓰기 쉬운 한자어", n: dc.trap + dc.multi + "개" },
        { k: "head", t: "소리글자 모음", s: "소리를 빌려 주는 낱자", n: dc.head + "낱자" },
        { k: "pack", t: "주제 묶음", s: "81칸 부수·주제 판", n: dc.pack + "장" }
      ].map(function (d) {
        return '<button class="dictcard" data-act="goto" data-go="#/dict/' + d.k + '">' +
          '<b>' + esc(d.t) + '</b><i>' + esc(d.s) + '</i><span class="dn">' + esc(d.n) + "</span></button>";
      }).join("");
      afterGrid = '';
    }

    /* 다른 종류로 건너뛰기 — 지금 고른 조건에서 몇 자가 더 있는지 보여 준다 */
    if (set.kind === "basic" || set.kind === "derived") {
      var other = set.kind === "basic" ? "derived" : "basic";
      var otherN = C.list({ cap: set.cap, theme: set.theme, kind: other }).length;
      afterGrid += '<div class="card pad row" style="margin-top:10px;gap:8px"><span class="small grow" style="word-break:keep-all">이 조건의 ' +
        (other === "derived" ? "파생 한자" : "기본자") + " <b>" + otherN + "자</b>도 있어요.</span>" +
        '<button class="btn sm soft" data-act="kind" data-v="' + other + '">' + (other === "derived" ? "파생 한자" : "기본자") + " 보기</button></div>";
    }

    var steps = [
      { no: "①", nm: "탄생 스토리", ds: "사방 확장 퍼즐", go: next ? "#/char/" + next.c : "#/" },
      { no: "②", nm: "부수 조합식", ds: "人 + 木 = ?", go: "#/quiz/combo" },
      { no: "③", nm: "한자어 확장", ds: "같은 훈끼리", go: "#/quiz/words" },
      { no: "④", nm: "문맥 빈칸", ds: "사과(謝過)?", go: "#/quiz/context" },
      { no: "⑤", nm: "썰과 게임", ds: "이야기 카드 + 2종", go: "#/games" }
    ].map(function (s) {
      return '<button class="step" data-act="goto" data-go="' + s.go + '">' +
        '<span class="no">' + s.no + "</span>" +
        '<span class="nm">' + s.nm + "</span>" +
        '<span class="ds">' + s.ds + "</span>" +
        '</button>';
    }).join("");

    app.innerHTML =
      topbar("한자끝판왕") +
      '<div class="shell home">' +
      '<div class="hero">' +
      '<img class="koka" src="assets/icon-192.png" alt="공부끝판王">' +
      '<div class="htxt"><div class="pick">오늘의 한자</div>' +
      "<h2>" + esc(next ? next.c + " · " + next.hun + " " + next.eum : "한자 여행을 시작해요") + "</h2>" +
      "<p>" + esc(next ? (next.kind === "basic" ? "이 글자가 어디서 왔는지부터 볼까요?" : "부품의 뜻과 소리로 풀어 봐요.") : "") + "</p></div>" +
      '<button class="go" data-act="goto" data-go="' + (next ? "#/char/" + next.c : "#/") + '">이어서</button>' +
      '<span class="bigchar">' + (next ? next.c : "漢") + "</span>" +
      "</div>" +

      '<div class="statrow">' +
      '<div class="stat"><b>' + stats.learned + "</b><span>익힌 글자</span></div>" +
      '<div class="stat"><b>' + stats.today + "</b><span>오늘 푼 문제</span></div>" +
      '<div class="stat"><b>' + stats.streak + "</b><span>연속 일수</span></div>" +
      '<div class="stat"><b>' + stats.due + "</b><span>복습 대기</span></div>" +
      "</div>" +

      '<div class="sec"><div><h3>5단계 학습 루프</h3><p>스토리 → 조합식 → 한자어 → 문맥 → 게임</p></div></div>' +
      '<div class="loop">' + steps + "</div>" +

      '<div class="sec"><div><h3>글자 찾기</h3></div></div>' +
      (set.kind === "like" ? "" : '<div class="filterbar">' + gradeChips + "</div>") +
      '<div class="tabs">' + kindTabs + "</div>" +
      (set.kind === "like" ? "" : '<div class="themegrid">' + themeChips + "</div>") +
      '<div class="' + (set.kind === "like" ? "dictgrid" : "chars") + '" id="charGrid">' + cards + "</div>" + afterGrid +

      '<div class="sec"><div><h3>신기한 한자 이야기</h3></div>' +
      '<button class="link" data-act="goto" data-go="#/stories">모두 보기</button></div>' +
      (story ? '<button class="storycard" data-act="goto" data-go="#/stories">' +
        '<span class="tag">' + esc(story.tag) + " 이야기</span>" +
        "<h4>" + esc(story.title) + "</h4><p>" + esc(story.body.slice(0, 78)) + "…</p></button>" : "") +

      '<div class="sec"><div><h3>미니 게임</h3></div></div>' +
      '<div class="games">' +
      '<button class="gamecard" data-act="goto" data-go="#/game/combo"><div class="ic">🧩</div><h4>부수 합체</h4><p>60초 안에 몇 글자?</p></button>' +
      '<button class="gamecard" data-act="goto" data-go="#/game/match"><div class="ic">🀄</div><h4>한자어 한짝</h4><p>6쌍 줄 긋기 · 글자 수 맞춤</p></button>' +
      "</div>" +

      '<div class="sec"><div><h3>복습</h3></div>' +
      '<button class="link" data-act="goto" data-go="#/review">복습 노트</button></div>' +
      (stats.due && !stats.startDone
        ? '<button class="card pad row" data-act="reviewstart" style="width:100%;gap:10px;text-align:left;margin-bottom:8px">' +
          '<span class="grow"><b>🔁 오늘의 누적 오답 복습</b>' +
          '<span class="tiny muted" style="display:block;margin-top:2px">복습 예정 ' + stats.due + '개 · 먼저 콜고 학습으로' +
          (stats.archived ? ' · 이전 학년 보관 ' + stats.archived + '개' : '') + '</span></span>' +
          '</button>'
        : "") +
      '<div class="card pad small muted">오늘 다시 만날 글자 <b>' + stats.due + "개</b> · 틀린 글자 <b>" + stats.wrong + "</b>개</div>" +

      '<div class="foot"><span>기본자 ' + sum.basics + " · 파생 " + sum.derived + " · 한자어 " + sum.words + " · 소리지도 " + sum.maps + " · 급수는 시범용 추정값</span>" +
      '<button class="link" data-act="reset">기록 지우기</button></div>' +
      "</div>";
  }

  /* ================= 3대 분류 홈 (2026-12-08 전면 개편) =================
     자연·인간·생활 → 31주제 → 1 기본/2 확장. 급수는 숨기지 않고 연하게,
     2급만 단추를 눌렀을 때 생기며, 원장님이 핀을 꽂은 2급 글자는 늘 보인다. */
  var TAX = window.HanjaTax;

  function taxOpts(extra) {
    var s = S.settings();
    var o = {
      group: s.group || "nature", track: s.track || "deep", sub: s.sub || "all",
      cap: s.cap, show2: !!s.show2, pins: s.pins || {}, theme: "all"
    };
    if (extra) for (var k in extra) if (Object.prototype.hasOwnProperty.call(extra, k)) o[k] = extra[k];
    return o;
  }
  function gradeBar() {
    var s = S.settings(), o = taxOpts({ show2: true, cap: "all" });
    var n = TAX.gradeCount(o);
    var total = TAX.list(taxOpts({ cap: "all" })).length;   /* 2급을 만들면 전체에도 들어간다 */
    var html = '<button class="fchip' + (s.cap === "all" || s.cap == null ? " on" : "") + '" data-act="grade" data-v="all">전체<small>' + total + "</small></button>";
    [8, 7, 6, 5, 4, 3].forEach(function (k) {
      html += '<button class="fchip' + (String(s.cap) === String(k) ? " on" : "") + '" data-act="grade" data-v="' + k + '">' + k + "급" +
        (n[k] ? "<small>" + n[k] + "</small>" : "") + "</button>";
    });
    html += '<button class="fchip two' + (s.show2 ? " on" : "") + '" data-act="show2" title="2급 글자는 누를 때만 나타납니다">2급' +
      (s.show2 ? "<small>" + (n[2] || 0) + "</small>" : "<small>＋</small>") + "</button>";
    return '<div class="fbar" role="group" aria-label="급수"><span class="flab">급수</span>' + html + "</div>";
  }
  function groupTabs() {
    var s = S.settings();
    return '<div class="gbar" role="tablist" aria-label="대분류">' + TAX.groups().map(function (g) {
      var o = taxOpts({ group: g.id, cap: "all" });
      var n = TAX.list(o).length;
      return '<button class="gt' + ((s.group || "nature") === g.id ? " on" : "") + '" data-act="group" data-v="' + g.id + '">' +
        '<span class="gi">' + g.icon + "</span>" + esc(g.label) + "<small>" + n + "</small></button>";
    }).join("") + "</div>";
  }
  function subTabs() {
    var s = S.settings(), cur = s.sub || "all";
    var base = taxOpts({ cap: "all" });
    var n1 = TAX.list(Object.assign({}, base, { sub: 1 })).length;
    var n2 = TAX.list(Object.assign({}, base, { sub: 2 })).length;
    return '<div class="sbar" role="group" aria-label="소분류">' +
      [["1", "1 기본", n1], ["2", "2 확장", n2], ["all", "전체", n1 + n2]].map(function (t) {
        return '<button class="st' + (String(cur) === t[0] ? " on" : "") + '" data-act="sub" data-v="' + t[0] + '">' + t[1] + "<small>" + t[2] + "</small></button>";
      }).join("") + "</div>";
  }
  function trackSwitch() {
    var s = S.settings(), cur = s.track || "deep";
    return '<div class="tbar" role="tablist" aria-label="학습 트랙">' +
      '<button class="tb' + (cur === "kid" ? " on" : "") + '" data-act="track" data-v="kid"><b>🧸 초등 입문</b><span>그림으로 만나는 기본 글자</span></button>' +
      '<button class="tb' + (cur === "deep" ? " on" : "") + '" data-act="track" data-v="deep"><b>📚 심화</b><span>주제별 3급까지 · 한자어까지</span></button>' +
      "</div>";
  }
  function hzCard(r) {
    var two = TAX.is2(r), on = TAX.bright(r, taxOpts());
    return '<button class="hz' + (on ? "" : " dim") + (two ? " two" : "") + '" data-act="char" data-c="' + r.c +
      '" data-g="' + r.g + '" data-s="' + r.s + '" data-th="' + r.th + '" title="' + esc(r.h + " " + r.e) + '">' +
      '<span class="hc">' + r.c + "</span>" +
      '<span class="hn">' + esc(r.h + " " + r.e) + "</span>" +
      '<span class="hg">' + (two ? "2" : r.g) + '</span>' +
      ((S.settings().pins || {})[r.c] ? '<span class="pin" title="원장님 항상 노출">📌</span>' : "") +
      "</button>";
  }
  function themeSections(opts, cardFn) {
    var secs = TAX.sections(opts);
    if (!secs.length) return '<div class="empty">이 주제에는 아직 글자가 없어요.</div>';
    return secs.map(function (sc) {
      var t = sc.theme;
      var n1 = sc.chars.filter(function (r) { return r.s === 1; }).length;
      return '<section class="thsec" data-theme="' + t.id + '">' +
        '<div class="thhead"><span class="thi">' + (t.icon || "") + '</span><b>' + esc(t.label) + "</b>" +
        '<span class="thn">' + sc.chars.length + "자</span>" +
        '<em>기본 ' + n1 + " · 확장 " + (sc.chars.length - n1) + "</em></div>" +
        '<div class="hzgrid">' + sc.chars.map(cardFn).join("") + "</div></section>";
    }).join("");
  }
  /* 달력 순서 日·月·火·水·木·金·土 → 山·川·雨 — 자연 맨 위에 한 줄로 (2026-12-08 정렬 지시) */
  function calendarStrip() {
    var order = ["日", "月", "火", "水", "木", "金", "土", "山", "川", "雨"];
    var rows = order.map(function (c) { return TAX.entry(c); }).filter(Boolean);
    if (!rows.length) return "";
    return '<div class="calrow" aria-label="달력 순서 기본 글자">' +
      '<span class="callab">달력 순서</span>' +
      rows.map(function (r) {
        return '<button class="calc" data-act="char" data-c="' + r.c + '" title="' + esc(r.h + " " + r.e) + '">' +
          '<b>' + r.c + '</b><i>' + esc(r.h + " " + r.e) + "</i></button>";
      }).join("") + "</div>";
  }
  function viewDeep() {
    var opts = taxOpts({ cap: S.settings().cap });
    var n = TAX.list(taxOpts({ cap: "all" })).length;
    app.innerHTML = topbar("한자끝판왕") +
      '<div class="shell taxhome">' +
      trackSwitch() +
      '<div class="taxhow">한자를 쓰는 게 아니라 <b>한자어를 읽는 힘</b> — 우리말의 60~70%가 한자어예요.</div>' +
      groupTabs() + subTabs() + gradeBar() +
      '<div class="taxmeta"><span>글자 <b>' + n + "자</b></span></div>" +
      ((S.settings().group || "nature") === "nature" ? calendarStrip() : "") +
      '<div id="taxSections">' + themeSections(opts, hzCard) + "</div>" +
      '<div class="foot"><button class="link" data-act="goto" data-go="#/learn">5단계 학습 루프</button>' +
      '<button class="link" data-act="goto" data-go="#/trial">🧪 체험 등록</button>' +
      '<button class="link" data-act="reset">기록 지우기</button></div>' +
      "</div>";
  }
  /* 초등 그림 카드 — 선화 자원 그림에 글자별 색을 입힌다(바탕도 같은 색의 옅은 판) */
  var KIDCOL = {
    "日": "#E8973A", "月": "#7FA8CE", "夕": "#E08A4A", "靑": "#4E9AC0", "一": "#B08A5A", "二": "#B08A5A",
    "三": "#B08A5A", "火": "#DE6242", "水": "#4C9CCB", "川": "#4C9CCB", "木": "#4E9A5B", "竹": "#4E9A5B",
    "艹": "#4E9A5B", "小": "#B08A5A", "金": "#C9A02E", "石": "#8E959C", "土": "#A9793F", "山": "#8C7A55",
    "雨": "#5B8FB8", "犬": "#A9793F", "牛": "#9A7B5C", "羊": "#9A8B7A", "馬": "#8A5A33", "鳥": "#6A8FA8",
    "羽": "#6A8FA8", "魚": "#4C9CCB", "虫": "#6FA05A", "人": "#B98A5E", "大": "#B98A5E", "子": "#DE9A5A",
    "女": "#D07A9A", "母": "#D07A9A", "長": "#B08A5A", "耳": "#B98A5E", "目": "#7A5E4A", "見": "#7A5E4A",
    "口": "#C97B6B", "言": "#6B8F9E", "手": "#B98A5E", "足": "#B98A5E", "肉": "#C97B6B", "心": "#D4636E",
    "宀": "#A9793F", "門": "#8A5A33", "田": "#8FA86A", "力": "#A05A3C", "米": "#D9B26A", "酉": "#8C7BA0",
    "行": "#8A7A6A", "車": "#7A6A5A", "刀": "#8A8F96", "鬼": "#7B6FA0", "王": "#C99A2E"
  };
  function viewKid() {
    var opts = taxOpts({ track: "kid", cap: "all", sub: "all" });
    var n = TAX.list(opts).length;
    app.innerHTML = topbar("한자끝판왕") +
      '<div class="shell kidhome">' +
      trackSwitch() +
      '<div class="kidlead"><b>그림을 보고 글자를 만나요</b></div>' +
      groupTabs() +
      '<div class="taxmeta"><span>그림 글자 <b>' + n + "자</b></span></div>" +
      themeSections(opts, function (r) {
        var sci = (window.hanjaScene && window.hanjaScene(r.c, 96)) || "";
        if (!sci && r.p && window.renderPicto) {
          var col = KIDCOL[r.c] || "#B98A5E";
          sci = '<span class="picoring" style="color:' + col + ';background:' + col + '1F">' +
            window.renderPicto(r.p, 74) + "</span>";
        }
        return '<button class="kz" data-act="char" data-c="' + r.c + '" data-th="' + r.th + '" title="' + esc(r.h + " " + r.e) + '">' +
          '<span class="kpic">' + sci + "</span>" +
          '<span class="kch">' + r.c + "</span>" +
          '<span class="khe">' + esc(r.h + " " + r.e) + "</span></button>";
      }) +
      '<div class="foot"><button class="link" data-act="goto" data-go="#/learn">5단계 학습 루프</button></div>' +
      "</div>";
  }
  /* 2026-12-12 원장님 지시 — 학생 홈은 미니앱 스타일 한 줄 카드 (수학 앱과 같은 구성) */

  /* ================================================================
     🎨 미니앱 스타일 홈 — 한 줄 카드 · 계층 드릴다운 (2026-12-12 원장님 지시)
       수학 앱(work/academy-web)과 같은 구성:
         머리 ≡ … [漢] 한자끝판왕 … ⋯ / {이름}의 오늘의 학습 / [− 전체 +] 급수 스테퍼 /
         한 줄 카드 메뉴 → 주제 → 글자,  [나가기]는 직전 카테고리로
       글자 학습 화면(스토리·사방 확장 퍼즐·조합식·한자어·퀴즈)은 그대로 둔다.
     ================================================================ */
  var MINI_CAPS = ["all", 8, 7, 6, 5, 4, 3];

  function miniState() {
    if (!ui.home || typeof ui.home !== "object") ui.home = { lv: "", theme: "" };
    return ui.home;
  }
  function miniGo(lv, theme) {
    var h = miniState();
    h.lv = lv || ""; h.theme = theme || "";
    render();
    try { window.scrollTo(0, 0); } catch (e) { }
  }
  function miniName() {
    var n = String((S.settings() || {}).name || "").trim();
    return n || "";
  }
  function miniDueCount() {
    try { return S.dueList().length; } catch (e) { return 0; }
  }
  /* 머리글 — ≡ 왼쪽 · [漢] 한자끝판왕 가운데 · ⋯ 오른쪽 */
  function miniTop() {
    return '<header class="top mtop">' +
      '<button class="mtool" data-act="drawer" type="button" aria-label="메뉴 열기" title="오늘 — 학습 트랙 · 급수 · 복습">≡</button>' +
      '<div class="brand"><img class="mark" src="assets/icon-192.png" alt="공부끝판王"><div class="unit brush-brand-unit">한자끝판왕</div></div>' +
      '<button class="mtool" data-act="more" type="button" aria-label="더 보기" title="내 정보 — 글꼴 · 인쇄 · 도움말 · 선생님 호출">⋯</button>' +
      '</header>';
  }
  /* 2026-12-24 홈 메뉴 6개 — 픽사 3D 아이콘 (assets/home-icons, 320px WebP) */
  function cgIcon(name) {
    return '<img class="cg-ico" src="assets/home-icons/' + name + '.webp" alt="" width="96" height="96" loading="lazy" decoding="async">';
  }
  function miniRow(o) {
    var tag = o.tag || "button";
    return "<" + tag + ' class="mrow' + (o.cls ? " " + o.cls : "") + '" ' + (o.attr || "") +
      (tag === "button" ? ' type="button"' : "") + (o.style ? ' style="' + o.style + '"' : "") + ">" +
      '<span class="ic' + (o.ic2 ? " " + o.ic2 : "") + '">' + (o.icon || "📘") + "</span>" +
      '<span class="mt"><b>' + o.title + "</b>" +
      (o.desc ? '<span class="md">' + o.desc + "</span>" : "") + "</span>" +
      (o.extra || "") +
      "</" + tag + ">";
  }
  function miniCrumb(parts) {
    return parts.filter(function (p) { return p; }).map(function (p, i, arr) {
      return i === arr.length - 1 ? '<span class="cur">' + esc(p) + "</span>" : esc(p);
    }).join('<span class="sep">·</span>');
  }
  /* ② 급수 스테퍼 [− 전체 +] */
  function miniGradeStep() {
    var cap = String(capValue() == null || capValue() === "" ? "all" : capValue());
    var i = MINI_CAPS.map(String).indexOf(cap);
    if (i < 0) i = 0;
    return '<div id="termStep"><div class="termstep">' +
      '<button class="tsb" data-act="grade" data-v="' + (i <= 0 ? "all" : MINI_CAPS[i - 1]) + '" type="button"' +
        (i <= 0 ? " disabled" : "") + ' aria-label="쉬운 급수로">−</button>' +
      '<div class="tsv"><b>' + esc(cap === "all" ? "전체" : cap + "급") + '</b></div>' +
      '<button class="tsb" data-act="grade" data-v="' + (i >= MINI_CAPS.length - 1 ? MINI_CAPS[i] : MINI_CAPS[i + 1]) + '" type="button"' +
        (i >= MINI_CAPS.length - 1 ? " disabled" : "") + ' aria-label="더 높은 급수로">+</button>' +
      "</div></div>";
  }
  /* ① 환영 카드 */
  function miniWelcome() {
    var name = miniName();
    var due = miniDueCount();
    var track = (S.settings().track || "deep") === "kid" ? "초등 입문" : "심화";
    function flow(label, sub, on, act) {
      return '<button class="fb' + (on ? " on" : "") + '" type="button" data-act="' + act + '">' +
        "<b>" + label + "</b><small>" + sub + "</small></button>";
    }
    var title = name ? esc(name) + "의 오늘의 학습" : "오늘의 학습";
    var hello = name ? "안녕 " + esc(name) + "! 오늘도 한자어 읽는 힘을 키워 보자~ 화이팅"
                     : "안녕하세요! 오늘도 한자어 읽는 힘을 키워 보자~ 화이팅";
    return '<div id="welcomeCard"><div class="wcard">' +
      '<div class="wc-h"><span class="wc-ic"><img class="sev-logo" src="assets/icon-192.png" alt="공부끝판王"></span><b>' + title + "</b></div>" +
      '<div class="wc-hello">' + hello + "</div>" +
      '<div class="wc-flow">' +
        flow("누적오답", due ? due + "자" : "없음", due > 0, "reviewstart") +
        '<span class="fa">→</span>' +
        flow("본학습", track + " 글자", true, "mini-chars") +
        '<span class="fa">→</span>' +
        flow("게임", "썰과 게임", false, "goto") +
      "</div></div></div>";
  }
  /* ③ 홈 뿌리 */
  /* 2026-12-24 — 영어끝판왕 단원 카드식 목록: 연한 번호 박스(01·02…) + 오른쪽 알약(시작/N%/완료) */
  function ucPad2(n) { n = Math.max(0, Math.round(Number(n) || 0)); return (n < 10 ? "0" : "") + n; }
  function miniHomeHTML() {
    var h = miniState();
    var o = taxOpts({ cap: "all" });
    var secs = TAX.sections(taxOpts({ cap: capValue() }));
    var nChar = 0;
    secs.forEach(function (s) { nChar += s.chars.length; });
    var due = miniDueCount();
    var track = (S.settings().track || "deep") === "kid" ? "🧸 초등 입문" : "📚 심화";
    var body = "";
    if (!h.lv) {
      body = miniRow({ cls: "cg-tile", ic2: "cg-imic", attr: 'data-act="mini-track"', icon: cgIcon("hanja_track"), title: "학습 트랙",
          desc: esc(track) + " · 누르면 바꿀 수 있어요" }) +
        miniRow({ cls: "cg-tile", ic2: "cg-imic", attr: 'data-act="mini-themes"', icon: cgIcon("hanja_themes"), title: "주제별 글자",
          desc: secs.length + "주제 · " + nChar + "자 · " + esc(capLabel()) }) +
        miniRow({ cls: "cg-tile", ic2: "cg-imic", attr: 'data-act="reviewstart"', icon: cgIcon("hanja_review"), title: "복습 노트",
          desc: due ? "오늘 복습 " + due + "자 · 1·3·7·14일" : "오늘 복습할 글자가 없어요" }) +
        miniRow({ cls: "cg-tile", ic2: "cg-imic", attr: 'data-act="goto" data-go="#/learn"', icon: cgIcon("hanja_loop"), title: "5단계 학습 루프",
          desc: "글자 → 조합식 → 한자어 → 이야기 → 복습" }) +
        miniRow({ cls: "cg-tile", ic2: "cg-imic", attr: 'data-act="goto" data-go="#/games"', icon: cgIcon("hanja_games"), title: "썰과 게임",
          desc: "짝맞추기 · 조합식 · 매치 게임" }) +
        miniRow({ cls: "cg-tile", ic2: "cg-imic", attr: 'data-act="goto" data-go="#/print"', icon: cgIcon("hanja_print"), title: "단어장 인쇄",
          desc: "지금 주제 글자·한자어를 종이로" });
      return body;
    }
    if (h.lv === "track") {
      var curTrack = (S.settings().track || "deep");
      body = miniRow({ cls: curTrack === "kid" ? "" : "off", attr: 'data-act="track" data-v="kid"',
          icon: "01", ic2: "ucno", title: "초등 입문",
          desc: "그림으로 만나는 기본 글자",
          extra: '<span class="cg-go' + (curTrack === "kid" ? ' done' : '') + '">' + (curTrack === "kid" ? '사용 중' : '고르기') + '</span>' }) +
        miniRow({ cls: curTrack === "deep" ? "" : "off", attr: 'data-act="track" data-v="deep"',
          icon: "02", ic2: "ucno", title: "심화",
          desc: "주제별 3급까지 · 한자어까지",
          extra: '<span class="cg-go' + (curTrack === "deep" ? ' done' : '') + '">' + (curTrack === "deep" ? '사용 중' : '고르기') + '</span>' });
      return body;
    }
    if (h.lv === "themes") {
      body = secs.map(function (sc, si) {
        var t = sc.theme;
        var learned = 0;
        (sc.chars || []).forEach(function (ch) { if (S.isLearned(ch.c)) learned += 1; });
        var total = (sc.chars || []).length;
        var pct = total ? Math.round(learned * 100 / total) : 0;
        var go = (total && learned >= total) ? { text: "완료", done: true }
          : (learned > 0 ? { text: pct + "%", done: false } : { text: "시작", done: false });
        return miniRow({ attr: 'data-act="mini-theme" data-th="' + esc(t.id) + '"',
          icon: esc(ucPad2(si + 1)), ic2: "ucno",
          title: esc(t.label), desc: sc.chars.length + "자 · " + esc(TAX.group(t.g) ? TAX.group(t.g).label : ""),
          extra: '<span class="cg-go' + (go.done ? ' done' : '') + '">' + go.text + '</span>' });
      }).join("") || '<div class="catemptybox"><div class="ceb-t">이 급수에는 아직 글자가 없습니다</div></div>';
      return body;
    }
    if (h.lv === "chars") {
      var theme = TAX.theme(h.theme);
      var rows = (theme ? TAX.list(taxOpts({ theme: h.theme, cap: capValue() })) : []);
      body = rows.map(function (r) {
        var known = S.isLearned(r.c);
        return miniRow({ attr: 'data-act="char" data-c="' + esc(r.c) + '" data-th="' + esc(r.th) + '"',
          icon: esc(r.c), ic2: "badge charbadge",
          title: esc(r.h + " " + r.e) + " · " + esc(r.c),
          desc: esc(TAX.gradeText(r.g)) + " · " + (Number(r.s) === 2 ? "확장" : "기본") +
            " · 한자어 " + TAX.wordsOf(r.c).length + "개",
          extra: '<span class="cg-go' + (known ? ' done' : '') + '">' + (known ? '익힘' : '시작') + '</span>' });
      }).join("") || '<div class="catemptybox"><div class="ceb-t">이 주제에는 아직 글자가 없습니다</div></div>';
      /* 2026-12-24 — 이 주제 글자만으로 게임을 연다(다른 주제 글자가 섞이지 않는다) */
      var gu = themeGameUnit(h.theme), gi = gameUnitInfo(gu);
      var gbtns = (gi.combo ? '<button class="flowbtn" data-act="goto" data-go="#/game/combo?th=' + encodeURIComponent(h.theme) + '">🧩 부수 합체</button>' : '') +
                  (gi.match ? '<button class="flowbtn" data-act="goto" data-go="#/game/match?th=' + encodeURIComponent(h.theme) + '">🀄 한자어 한짝</button>' : '');
      if (gbtns) body += '<div class="flowrow"><span class="lab">' + esc(theme ? theme.label : "") + ' ' + gu.chars.length + '자로</span>' + gbtns + '</div>';
      return body;
    }
    return "";
  }
  function miniBar() {
    var h = miniState();
    if (!h.lv) return "";
    var theme = TAX.theme(h.theme);
    var name = h.lv === "track" ? "학습 트랙"
      : h.lv === "themes" ? "주제별 글자"
        : (theme ? theme.label : "글자");
    return '<div id="pickBox"><div class="pickbar">' +
      '<button class="btn ghost sm" id="pickBack" data-act="mini-back" type="button" title="한 단계 위로">나가기</button>' +
      '<div class="pickcrumb">' + miniCrumb(["주제별 글자", (h.lv === "chars" ? name : "")]) + "</div>" +
      '<span class="pickcnt" id="pickCnt"></span>' +
      "</div></div>";
  }
  function viewMini() {
    /* 2026-12-24 첫 화면 '영어끝판왕식 파스텔' — 미니 홈일 때만 body.cg-home (다른 화면은 기존 세븐 파스텔 그대로) */
    try { document.body.classList.add("cg-home"); } catch (e) { }
    var _h = miniState();
    app.innerHTML = miniTop() +
      '<div class="shell minihome">' +
      miniWelcome() +
      miniGradeStep() +
      miniBar() +
      '<div class="course-grid' + (!_h.lv ? ' cg-grid' : '') + '" id="courseGrid">' + miniHomeHTML() + "</div>" +
      "</div>";
  }

  function viewHome() { return viewMini(); }

  /* ---------- 서랍(`=`) · 손바닥(✋) ---------- */
  function drawerHTML() {
    var s = S.settings();
    var caps = [["all", "전체"], [8, "8급"], [7, "7급"], [6, "6급"], [5, "5급"], [4, "4급"], [3, "3급"]];
    return '<div class="dhead"><b>한자끝판왕</b><button class="dclose" data-act="dclose" aria-label="닫기">✕</button></div>' +
      '<div class="dsec"><h4>학습 트랙</h4><div class="drow">' +
      '<button class="dbtn2' + ((s.track || "deep") === "kid" ? " on" : "") + '" data-act="track" data-v="kid">🧸 초등 입문</button>' +
      '<button class="dbtn2' + ((s.track || "deep") === "deep" ? " on" : "") + '" data-act="track" data-v="deep">📚 심화</button></div></div>' +
      '<div class="dsec"><h4>급수</h4><div class="drow wrap">' + caps.map(function (c) {
        return '<button class="dchip' + (String(s.cap) === String(c[0]) ? " on" : "") + '" data-act="grade" data-v="' + c[0] + '">' + c[1] + "</button>";
      }).join("") + '<button class="dchip' + (s.show2 ? " on" : "") + '" data-act="show2">2급 ' + (s.show2 ? "보임" : "보기") + "</button></div></div>" +
      '<div class="dsec"><h4>학습 도구</h4><div class="dlist">' +
      [['#/tax', '🗂️ 주제별 글자 (3대 분류 전체 보기)'], ['#/kid', '🧸 초등 그림 글자'],
        ['#/quiz/combo', '🧩 부수 조합식'], ['#/quiz/words', '📚 한자어 확장'], ['#/quiz/context', '📝 문맥 빈칸'],
        ['#/games', '🎮 썰과 게임'], ['#/stories', '✨ 신기한 한자 이야기'], ['#/review', '🔁 복습 노트'], ['#/learn', '5단계 학습 루프']].map(function (x) {
        return '<button class="ditem" data-act="goto" data-go="' + x[0] + '">' + x[1] + "</button>";
      }).join("") + "</div></div>" +
      '<div class="dsec"><h4>글자 보기</h4><div class="drow">' +
      '<button class="dbtn2' + ((s.font || "serif") === "serif" ? " on" : "") + '" data-act="font" data-v="serif">✒️ 명조(붓글씨)</button>' +
      '<button class="dbtn2' + (s.font === "gothic" ? " on" : "") + '" data-act="font" data-v="gothic">🖥️ 고딕</button></div></div>' +
      '<div class="dsec"><h4>인쇄</h4><div class="dlist">' +
      '<button class="ditem" data-act="goto" data-go="#/print">🖨️ 지금 주제 단어장 인쇄</button></div></div>' +
      '<div class="dsec"><h4>처음 오셨나요?</h4><div class="dlist">' +
      '<button class="ditem" data-act="goto" data-go="#/trial">🧪 체험 등록 (이름·학교·번호)</button></div></div>' +
      '<div class="dsec boss"><h4>원장님 전용</h4>' +
      '<button class="ditem" data-act="goto" data-go="#/pins">📌 2급 글자 항상 노출 설정 <span>' + Object.keys(s.pins || {}).length + '개</span></button>' +
      '<p class="dtip">핀을 꽂은 2급 글자는 [2급] 단추를 누르지 않아도 기본 화면에 늘 나옵니다.</p></div>';
  }
  function ensureDrawer() {
    var d = document.getElementById("drawer");
    if (d) return d;
    d = document.createElement("div");
    d.id = "drawer";
    d.className = "drawer";
    d.setAttribute("aria-hidden", "true");
    d.addEventListener("click", function (e) {
      if (e.target === d || (e.target.closest && e.target.closest('[data-act="dclose"]'))) closeDrawer();
    });
    document.body.appendChild(d);
    return d;
  }
  function openDrawer() {
    var d = ensureDrawer();
    d.classList.remove("hand"); d.classList.remove("qmore");
        d.innerHTML = '<div class="dpanel" role="dialog" aria-label="메뉴">' + drawerHTML() + "</div>";
    d.classList.add("on");
    d.setAttribute("aria-hidden", "false");
    document.body.classList.add("locked");
  }
  /* ⋯ 더 보기 — 내 정보·글꼴·인쇄·도움말·선생님 호출 (2026-12-12) */
  function moreHTML() {
    var s = S.settings();
    return '<div class="dhead"><b>내 정보</b><button class="dclose" data-act="dclose" aria-label="닫기">✕</button></div>' +
      '<div class="dsec"><div class="macc-d"><b>' + esc(miniName() || "이 기기 학생") + '</b><span>' + esc(capLabel()) +
        ' · ' + ((s.track || "deep") === "kid" ? "초등 입문" : "심화") +'</span></div></div>' +
      '<div class="dsec"><h4>학습 도구</h4><div class="dlist">' +
      [["#/tax", "🗂️ 주제별 글자 (3대 분류)"], ["#/kid", "🧸 초등 그림 글자"],
        ["#/learn", "🎴 5단계 학습 루프"], ["#/review", "🔁 복습 노트"], ["#/games", "🎮 썰과 게임"],
        ["#/stories", "✨ 신기한 한자 이야기"], ["#/quiz/combo", "🧩 부수 조합식"], ["#/quiz/words", "📚 한자어 확장"],
        ["#/quiz/context", "📝 문맥 빈칸"]].map(function (x) {
        return '<button class="ditem" data-act="goto" data-go="' + x[0] + '">' + x[1] + "</button>";
      }).join("") + "</div></div>" +
      '<div class="dsec"><h4>글자 보기</h4><div class="drow">' +
      '<button class="dbtn2' + ((s.font || "serif") === "serif" ? " on" : "") + '" data-act="font" data-v="serif">✒️ 명조(붓글씨)</button>' +
      '<button class="dbtn2' + (s.font === "gothic" ? " on" : "") + '" data-act="font" data-v="gothic">🖥️ 고딕</button></div></div>' +
      '<div class="dsec"><h4>도움말</h4><div class="dlist">' +
      '<button class="ditem" data-act="help">? 도움말</button>' +
      '<button class="ditem" data-act="goto" data-go="#/print">🖨️ 지금 주제 단어장 인쇄</button></div></div>' +
      '<div class="dsec"><h4>선생님</h4><div class="dlist">' +
      '<button class="ditem" data-act="hand">✋ 선생님 호출</button></div></div>' +
      '<div class="dsec"><h4>처음 오셨나요?</h4><div class="dlist">' +
      '<button class="ditem" data-act="goto" data-go="#/trial">🧪 체험 등록 (이름·학교·번호)</button></div></div>' +
      '<div class="dsec boss"><h4>원장님 전용</h4>' +
      '<button class="ditem" data-act="goto" data-go="#/pins">📌 2급 글자 항상 노출 설정 <span>' + Object.keys(s.pins || {}).length + '개</span></button></div>';
  }
  function openMore() {
    var d = ensureDrawer();
    d.classList.remove("hand"); d.classList.remove("qmore");
    d.innerHTML = '<div class="dpanel" role="dialog" aria-label="더 보기">' + moreHTML() + "</div>";
    d.classList.add("on");
    d.setAttribute("aria-hidden", "false");
    document.body.classList.add("locked");
  }
  /* 학습 화면 머리의 `⋯` — 부가 기능을 전부 여기 한 곳에 모은다(2026-12-16 세븐 파스텔 표준).
     모든 줄은 원래 있던 기능 그대로다(data-act 그대로 → 같은 동작). */
  function qmoreHTML() {
    var s = S.settings();
    function row(act, label, extra, go) {
      return '<button class="ditem" data-act="' + act + '"' + (go ? ' data-go="' + go + '"' : "") + ">" +
        label + (extra ? "<span>" + extra + "</span>" : "") + "</button>";
    }
    var tools = [["#/tax", "🗂️ 주제별 글자 (3대 분류)"], ["#/kid", "🧸 초등 그림 글자"],
      ["#/learn", "🎴 5단계 학습 루프"], ["#/review", "🔁 복습 노트"], ["#/games", "🎮 썰과 게임"],
      ["#/stories", "✨ 신기한 한자 이야기"], ["#/quiz/combo", "🧩 부수 조합식"], ["#/quiz/words", "📚 한자어 확장"],
      ["#/quiz/context", "📝 문맥 빈칸"], ["#/dict/like", "📖 비슷한 글자·헷갈리는 말"]];
    return '<div class="dhead"><b>더 보기</b><button class="dclose" data-act="dclose" aria-label="닫기">✕</button></div>' +
      '<div class="dsec"><div class="macc-d"><b>' + esc(miniName() || "이 기기 학생") + '</b><span>' + esc(capLabel()) +
        ' · ' + ((s.track || "deep") === "kid" ? "초등 입문" : "심화") + '</span></div></div>' +
      '<div class="dsec"><h4>이동</h4><div class="dlist">' +
      row("back", "← 뒤로") + row("home", "🏠 홈") + "</div></div>" +
      '<div class="dsec"><h4>학습 도구</h4><div class="dlist">' + tools.map(function (x) {
        return row("goto", x[1], "", x[0]);
      }).join("") + "</div></div>" +
      '<div class="dsec"><h4>글자 보기</h4><div class="drow">' +
      '<button class="dbtn2' + ((s.font || "serif") === "serif" ? " on" : "") + '" data-act="font" data-v="serif">✒️ 명조(붓글씨)</button>' +
      '<button class="dbtn2' + (s.font === "gothic" ? " on" : "") + '" data-act="font" data-v="gothic">🖥️ 고딕</button></div></div>' +
      '<div class="dsec"><h4>도움말</h4><div class="dlist">' +
      row("help", "? 도움말") + row("hand", "✋ 선생님 호출") +
      row("goto", "🖨️ 지금 주제 단어장 인쇄", "", "#/print") + "</div></div>" +
      '<div class="dsec"><h4>처음 오셨나요?</h4><div class="dlist">' +
      row("goto", "🧪 체험 등록 (이름·학교·번호)", "", "#/trial") + "</div></div>" +
      '<div class="dsec boss"><h4>원장님 전용</h4>' +
      row("goto", "📌 2급 글자 항상 노출 설정", Object.keys(s.pins || {}).length + "개", "#/pins") + "</div>";
  }
  function openQMore() {
    var d = ensureDrawer();
    d.classList.remove("hand");
    d.classList.add("qmore");
    d.innerHTML = '<div class="dpanel" role="dialog" aria-label="더 보기">' + qmoreHTML() + "</div>";
    d.classList.add("on");
    d.setAttribute("aria-hidden", "false");
    document.body.classList.add("locked");
  }
  function closeDrawer() {
    var d = document.getElementById("drawer");
    if (!d) return;
    d.classList.remove("on");
    d.setAttribute("aria-hidden", "true");
    document.body.classList.remove("locked");
  }
  /* ? 도움말 — 화면에는 ? 하나만, 설명은 이 서랍 한 곳에 (2026-12-09 원장님 지시) */
  function helpHTML() {
    return '<div class="dpanel" role="dialog" aria-label="도움말">' +
      '<div class="dhead"><b>? 도움말</b><button class="dclose" data-act="dclose" aria-label="닫기">✕</button></div>' +
      '<div class="dsec"><ul class="helplist">' +
      '<li>글자를 누르면 훈·음이 열리고, 한 번 더 누르면 설명이 열려요.</li>' +
      '<li>한자어는 먼저 스스로 읽고, 누르면 음·뜻이 열려요.</li>' +
      '<li>퍼즐·가지를 누르면 결합 원리와 한자어 카드가 열려요.</li>' +
      '<li>문제는 <b>보기가 5초</b> 뒤에 열립니다. 그동안 문제를 읽어요.</li>' +
      '<li>문제를 틀리면 정답·풀이를 보고, 복습 노트에서 다시 만나요.</li>' +
      '<li>복습은 맞히면 3일 → 7일 → 14일로 벌어지고, 네 번 통과하면 졸업해요.</li>' +
      '</ul></div></div>';
  }
  function openHelp() {
    var d = ensureDrawer();
    d.classList.remove("hand"); d.classList.remove("qmore");
    d.innerHTML = helpHTML();
    d.classList.add("on");
    d.setAttribute("aria-hidden", "false");
    document.body.classList.add("locked");
  }
  function handHTML() {
    return '<div class="hpanel" role="dialog" aria-label="선생님 호출">' +
      '<div class="hhead"><b>✋ 선생님, 여기까지 봤어요</b><button class="dclose" data-act="hclose" aria-label="닫기">✕</button></div>' +
      '<p class="htip">막힌 곳을 누르면 선생님 화면에 바로 표시됩니다.</p>' +
      '<div class="hlist">' + [["help", "이 글자가 이해가 안 돼요"], ["more", "한자어를 더 설명해 주세요"], ["check", "제가 읽은 게 맞는지 봐 주세요"]]
        .map(function (x) { return '<button class="hitem" data-act="handpick" data-v="' + x[0] + '">' + x[1] + "</button>"; }).join("") + "</div>" +
      '<button class="btn soft wide" data-act="hclose">닫기</button></div>';
  }
  function openHand() {
    var d = ensureDrawer();
    d.classList.remove("qmore");
    d.innerHTML = handHTML();
    d.classList.add("on", "hand");
    d.setAttribute("aria-hidden", "false");
    document.body.classList.add("locked");
  }
  function closeHand() {
    closeDrawer();
    var d = document.getElementById("drawer");
    if (d) d.classList.remove("hand");
  }

  /* ---------- 원장님: 2급 항상 노출 핀 ---------- */
  function viewPins() {
    var s = S.settings(), pins = s.pins || {};
    var o = taxOpts({ show2: true, cap: "all", sub: "all" });
    var two = TAX.list(o).filter(function (r) { return TAX.is2(r); });
    var secs = TAX.sections(o).map(function (sc) {
      var rows = sc.chars.filter(function (r) { return TAX.is2(r); });
      if (!rows.length) return "";
      return '<section class="thsec"><div class="thhead"><b>' + esc(sc.theme.label) + '</b><span class="thn">' + rows.length + "자</span></div>" +
        '<div class="pingrid">' + rows.map(function (r) {
          return '<button class="pinc' + (pins[r.c] ? " on" : "") + '" data-act="pin" data-c="' + r.c + '">' +
            '<span class="hc">' + r.c + '</span><span class="hn">' + esc(r.h + " " + r.e) + "</span>" +
            '<span class="pk">' + (pins[r.c] ? "📌 항상" : "＋") + "</span></button>";
        }).join("") + "</div></section>";
    }).join("");
    app.innerHTML = topbar("2급 항상 노출", { back: true }) +
      '<div class="shell">' +
      '<div class="card pad bossnote"><b>원장님 전용</b><p>2급 글자 ' + two.length + '자 가운데, 아이들이 기본 화면에서도 만나야 할 글자에 핀을 꽂아 두세요. 핀을 꽂으면 [2급] 단추를 누르지 않아도 늘 보입니다.</p>' +
      '<span class="small muted">지금 핀 ' + Object.keys(pins).length + '자</span></div>' +
      secs + "</div>";
  }

  /* ---------- 인쇄용 단어장 ---------- */
  function viewPrint() {
    var s = S.settings(), o = taxOpts({ cap: "all", show2: true });
    var secs = TAX.sections(o);
    var title = (TAX.group(s.group) || {}).label || "한자";
    var body = secs.map(function (sc) {
      return '<h3 class="pth">' + esc(sc.theme.label) + '</h3><table class="ptable"><tbody>' +
        sc.chars.map(function (r) {
          var ws = (r.w || []).slice(0, 4).map(function (w) { return esc(w[0] + "(" + w[1] + ") " + w[2]); }).join(" · ");
          return '<tr><td class="pc">' + r.c + '</td><td class="ph">' + esc(r.h + " " + r.e) + '</td><td class="pw">' + ws + "</td></tr>";
        }).join("") + "</tbody></table>";
    }).join("");
    app.innerHTML = topbar("인쇄", { back: true }) +
      '<div class="shell printpage">' +
      '<div class="noprint row"><button class="btn primary grow" data-act="doprint">🖨️ 인쇄하기</button>' +
      '<button class="btn grow" data-act="back">돌아가기</button></div>' +
      '<h2 class="ptitle">한자끝판왕 · ' + esc(title) + ' 단어장</h2>' + body + "</div>";
    setTimeout(function () { try { window.print(); } catch (e) { } }, 350);
  }

  /* ---------- 한자어 마인드맵 (중심 한자 → 단어 카드) ---------- */
  function wordMapHTML(c) {
    var ws = TAX.wordsOf(c).slice(0, 6);
    if (!ws.length) return "";
    var N = ws.length, cx = 170, cy = 148, R = N > 4 ? 108 : 104;
    var nodes = ws.map(function (w, i) {
      var a = (-90 + i * 360 / N) * Math.PI / 180;
      var x = cx + Math.cos(a) * R, y = cy + Math.sin(a) * (R * 0.82);
      var mx = (cx + x) / 2 + (y - cy) * 0.12, my = (cy + y) / 2 - (x - cx) * 0.12;
      var on = ui.wsel === w[0];
      return '<path class="wlink' + (on ? " on" : "") + '" d="M' + cx + ' ' + cy + ' Q' + mx + ' ' + my + ' ' + x + ' ' + y + '"/>' +
        '<g class="wnode' + (on ? " on" : "") + '" data-act="wmap" data-w="' + esc(w[0]) + '" data-c="' + c + '" tabindex="0" role="button">' +
        '<rect x="' + (x - 42) + '" y="' + (y - 16) + '" width="84" height="32" rx="16"/>' +
        '<text x="' + x + '" y="' + (y + 5) + '">' + esc(w[0]) + "</text></g>";
    }).join("");
    var sel = null;
    ws.forEach(function (w) { if (w[0] === ui.wsel) sel = w; });
    var meta = "";
    if (TAX.entry(c)) {
      var t = TAX.theme(TAX.entry(c).th) || {};
      meta = (t.label || "") + " · " + TAX.gradeText(TAX.entry(c).g) +
        (TAX.entry(c).r ? " · 부수" : "") + " · ";
    }
    return '<div class="wmapwrap">' +
      '<div class="whead2"><div><h3>한자어 마인드맵</h3><p>' + esc(meta) + c + "에서 뻗어 나가는 말 — 단어를 누르면 뜻과 쓰임이 열려요</p></div></div>" +
      '<div class="wmapbox"><svg class="wmap" viewBox="0 0 340 300" role="img" aria-label="' + esc(c) + ' 한자어 마인드맵">' +
      nodes +
      '<circle class="wcenter" cx="' + cx + '" cy="' + cy + '" r="34"/>' +
      '<text class="wcenterz" x="' + cx + '" y="' + (cy + 12) + '">' + c + "</text></svg></div>" +
      (sel ? wdetailHTML(sel) : '') + "</div>";
  }
  function wdetailHTML(w) {
    var parts = TAX.parts(w[0]).map(function (p) {
      return '<span class="wpart"><b>' + p.c + "</b>" + (p.hun ? '<i>' + esc(p.hun + " " + p.eum) + "</i>" : "") + "</span>";
    }).join("");
    var note = TAX.wordNote(w);
    if (!note) {
      /* 설명이 없는 옛 자료 단어는 낱자 뜻을 이어 붙여 특징을 만든다 */
      var known = TAX.parts(w[0]).filter(function (p) { return p.hun; });
      if (known.length >= 2) {
        note = known.map(function (p) { return p.c + "(" + p.hun + ")"; }).join(" + ") + " → " + w[2] + "라는 뜻이에요.";
      }
    }
    return '<div class="wdetail" id="wdetail">' +
      '<div class="wdhead"><span class="wdh">' + esc(w[0]) + "</span>" +
      '<span class="wdr">' + esc(w[1]) + "</span>" + spkPair(w[0]) + "</div>" +
      '<div class="wdmean">' + esc(w[2]) + "</div>" +
      '<div class="wdparts">' + parts + "</div>" +
      (note ? '<div class="wdnote">💬 ' + sevText(note) + "</div>" : "") +
      '<div class="wdrow"><button class="btn sm soft" data-act="speak" data-lang="ko-KR" data-text="' + esc(w[0]) + '">🔊 우리말 발음</button>' +
      '<button class="btn sm soft" data-act="wclose">닫기</button></div></div>';
  }

  /* ---------- 글자 상세 ---------- */
  function hunHTML(hun, eum) {
    return '<span class="rz"><i class="qh" aria-hidden="true">?</i>' +
      '<i class="hq">' + esc(hun + " " + eum) + "</i></span>";
  }
  function isRevealed(c) { return !!(ui.showHun || ui.reveal[c]); }

  function mindmapHTML(c) {
    var kids = C.hubChildren(c, "all");
    if (!kids.length) return "";
    var counts = { "뜻": 0, "소리": 0 };
    kids.forEach(function (k) {
      var role = (k.link && k.link.parentRole) || "";
      if (role) counts[role] = (counts[role] || 0) + 1;
    });
    var roleTabs = [["all", "전체 " + kids.length], ["뜻", "뜻으로 " + (counts["뜻"] || 0)], ["소리", "소리로 " + (counts["소리"] || 0)]].map(function (r) {
      return '<button class="fchip' + (ui.mapRole === r[0] ? " on" : "") + '" data-act="maprole" data-v="' + r[0] + '">' + r[1] + "</button>";
    }).join("");
    var lay = C.mindLayout(c, ui.mapRole, isRevealed, ui.mapPage);
    if (lay && lay.page !== ui.mapPage) ui.mapPage = lay.page;
    var bar = '<div class="mindbar">' + roleTabs +
      '<button class="fchip hunall' + (ui.showHun ? " on" : "") + '" data-act="hunall">' + (ui.showHun ? "뜻 가리기" : "뜻 모두 보기") + "</button>" +
      '<span class="lg"><i class="dot" style="background:var(--mean)"></i>뜻 <i class="dot" style="background:var(--sound)"></i>소리</span></div>' +
      (lay && lay.pages > 1
        ? '<div class="mappager"><button class="pgb" data-act="mappage" data-v="-1" aria-label="이전 갈래"' + (lay.page <= 0 ? " disabled" : "") + '>‹</button>' +
          '<b>' + (lay.page + 1) + " / " + lay.pages + '</b><span class="pgt">' + lay.totalBranches + '갈래</span>' +
          '<button class="pgb" data-act="mappage" data-v="1" aria-label="다음 갈래"' + (lay.page >= lay.pages - 1 ? " disabled" : "") + '>›</button></div>'
        : "");
    if (!lay) {
      return '<div class="mindwrap">' + bar +
        '<div class="mindempty">이 역할로 뻗은 글자가 아직 없어요. 다른 칩을 눌러 보세요.</div></div>';
    }

    var lines = lay.links.map(function (l) {
      return '<line class="link d' + l.depth + (l.type === "origin" ? " origin" : "") + '" x1="' + l.x1 + '" y1="' + l.y1 + '" x2="' + l.x2 + '" y2="' + l.y2 + '"/>';
    }).join("");
    var arrows = lay.arrows.map(function (a) {
      return '<polygon class="arrow ' + a.type + '" points="' + a.points + '"/>';
    }).join("");
    var pts = lay.center.poly.map(function (p) { return p.x + "," + p.y; }).join(" ");

    var labels = lay.labels.map(function (lb) {
      var on = lb.type === "origin" ? true : (lb.wide && isRevealed(lb.owner));
      var cls = lb.type === "origin" ? "origin" : (lb.role === "소리" ? "sound" : "mean");
      return '<span class="plabel ' + cls + (on ? " on" : "") + '" data-owner="' + lb.owner + '" style="left:' + lb.x + "%;top:" + lb.y + '%">' +
        '<b>' + lb.c + "</b><i>" + (lb.type === "origin" ? "어원" : esc(lb.hun + " " + lb.eum)) + "</i></span>";
    }).join("");

    var nodes = lay.nodes.map(function (nd) {
      var g = C.glossOf(nd.c);
      var on = isRevealed(nd.c);
      return '<button class="node d' + nd.depth + (nd.origin ? " origin" : " role-" + nd.role) + (on ? " revealed" : "") + '" data-act="branch" data-c="' + nd.c + '" style="left:' + nd.x + "%;top:" + nd.y + '%" aria-label="' + nd.c + '">' +
        '<span class="zc">' + nd.c + "</span>" + hunHTML(g[0], g[1]) + "</button>";
    }).join("");

    var ce = C.entry(c) || { hun: C.glossOf(c)[0], eum: C.glossOf(c)[1] };
    var sparse = lay.center.branches <= 2 ? " sparse" : "";
    return '<div class="mindwrap' + sparse + '">' + bar +
      '<div class="mind" data-center="' + c + '" style="--msc:' + (lay.scale || 1) + '">' +
      '<svg class="lines" viewBox="0 0 100 100" preserveAspectRatio="none">' +
      '<polygon class="cage" points="' + pts + '"/>' + lines + arrows + "</svg>" +
      '<button class="node center' + (isRevealed(c) ? " revealed" : "") + '" data-act="center" data-c="' + c + '" aria-label="' + c + '">' +
      '<span class="zc">' + c + "</span>" + hunHTML(ce.hun, ce.eum) + "</button>" +
      nodes + labels +
      "</div>" +
      '<div class="mindhint"></div>' +
      "</div>";
  }

  /* 2026-12-14 원장님 #74928 — "개념 설명은 문단씩 띄워 줘".
     글자 카드 설명(탄생 스토리 → 외우는 법 → 팁 → 한자어 …)이 한꺼번에 쏟아지지 않고
     문단(블록) 하나씩 차례로 나타나게 한다. 한 번 연 글자는 다시 열 때 바로 보인다. */
  var panelShown = {};
  function panelHTML(c) {
    var e = C.entry(c);
    if (!e) return "";
    var firstOpen = !panelShown[c];
    panelShown[c] = 1;
    /* 2026-12-05 사용자 피드백 — "오른쪽 사진 아래는 불필요 여기서도 대원칙 깔끔하고심플하게".
       접힌 설명(① 탄생 스토리·부품과 결합 원리·한자어)과 하단 버튼 줄을 걷어 내고,
       마인드맵 아래 '선택한 글자의 상세 패널' 하나만 남긴다(중심 글자 ↔ 누른 노드). */
    var isBranch = !!(ui.branch && ui.branch === c);
    var roleChips = (e.comps || []).map(function (cp) {
      return '<span class="chip ' + (cp[1] === "소리" ? "sound" : "mean") + '">' + cp[0] + " " + cp[1] + "</span>";
    }).join("");
    var ws = C.wordsFor(c).slice(0, 8);
    var kids = C.hubChildren(c, "all").filter(function (k) { return (k.link && k.link.type) !== "origin"; });
    var learned = S.isLearned(c);
    var nextChips = kids.length
      ? '<div class="nextrow"><span class="lab">여기서 또 뻗는 글자</span>' + kids.map(function (k) {
        var g = C.glossOf(k.c);
        return '<button class="chip acc" data-act="char" data-c="' + k.c + '">' + k.c + " " + esc(g[0] + " " + g[1]) + "</button>";
      }).join("") + "</div>"
      : "";
    /* 썰 옆 졸라맨 낙서 — 탄생 스토리·이렇게 외우면 안 잊는다에 어울리는 장면(SVG) */
    var doodle = (window.renderDoodle && window.renderDoodle(c, 104)) || "";
    var doodleHTML = doodle ? '<span class="doodle">' + doodle + "</span>" : "";
    var origin = (e.pic && window.renderPicto)
      ? '<div class="originrow">' + window.renderPicto(e.pic, 42) + '<span class="arrow">→</span>' +
        '<div><b>원래 모양</b>' + esc(e.shape || "") + "</div></div>"
      : "";
    /* 패널 머리도 두 줄 — ① 훈음 + 🔊🔊 ② 영단어 + 🔊 (2026-12-05 "위에 3칸일 필요가 없고") */
    return '<div class="panel' + (firstOpen ? ' pv' : '') + '">' +
      (isBranch ? '<div class="ph"><span class="pc">' + e.c + "</span>" +
        '<div class="pmeta"><div class="pn">' + esc(e.hun + " " + e.eum) + spkPair(e.c) +
        '<span class="pen">' + enBlock(charEn(e.c)) + "</span></div></div>" +
        '<button class="close" data-act="closepanel" aria-label="닫기">✕</button></div>' : "") +
      sensesHTML(e.c) +
      (roleChips ? '<div class="how">' + roleChips + '<span class="eq">' + esc(C.formulaOf(e)) + "</span><span class=\"op\">=</span><span class=\"eq\">" + e.c + "</span></div>" : "") +
      '<p class="pstory">' + (e.fun ? "" : doodleHTML) + sevText(e.story) + "</p>" +
      origin +
      (e.fun ? '<div class="funbox">' + doodleHTML + "<b>😆 이렇게 외우면 안 잊는다</b><p>" + sevText(e.fun) + "</p></div>" : "") +
      (e.tip ? '<p class="ptip">💡 ' + esc(e.tip) + "</p>" : "") +
      (ws.length ? '<div class="whead"><div><h3>이 글자가 들어간 한자어</h3></div>' + wordToggleHTML() + "</div>" + wordListHTML(ws) : "") +
      (ws.length ? '<div class="flowrow"><span class="lab">배운 한자어로</span>' +
        '<button class="flowbtn" data-act="goto" data-go="#/game/match?c=' + encodeURIComponent(c) + '">🀄 한자어 한짝</button></div>' : "") +
      nextChips +
      '<div class="prow">' +
      '<button class="btn sm' + (learned ? " ok" : " soft") + '" data-act="learn" data-c="' + e.c + '">' + (learned ? "✓ 익힘" : "익혔어요") + "</button>" +
      (isBranch ? '<button class="btn primary sm" data-act="char" data-c="' + e.c + '">이 글자 배우기</button>' : "") +
      "</div></div>";
  }

  /* 대표 소리글자(성부) 트랙 — 소리만 빌려 주는 낱자 하나에서 뻗은 글자들 */
  function viewSound(c) {
    var mm = C.mindmap(c, "all");
    if (!mm) {
      app.innerHTML = topbar("소리글자", { back: true }) + '<div class="shell"><div class="empty">이 글자에서 뻗은 글자를 찾지 못했어요.</div></div>';
      return;
    }
    var e = C.entry(c);
    var ws = [];
    mm.branches.forEach(function (b) {
      C.wordsFor(b.entry.c).forEach(function (w) { if (ws.indexOf(w) < 0) ws.push(w); });
    });
    app.innerHTML = topbar("소리글자 " + c, { back: true }) +
      '<div class="shell detail">' +
      '<div class="chhead"><div class="big">' + c + "</div>" +
      '<div class="cmeta"><div class="cline"><h2>' + esc(mm.center.hun + " " + mm.center.eum) + "</h2>" +
      spkPair(c) + '<span class="enline">' + enBlock(charEn(c)) + "</span></div>" +
      '<div class="he">소리글자(성부) 트랙 · ' + mm.branches.length + "글자</div>" +
      '<div class="tags"><span class="chip sound">소리만 빌려 줌</span>' +
      (e ? '<span class="chip acc">' + e.g + "급</span>" : '<span class="chip">부품 낱자</span>') + "</div></div></div>" +
      '<div class="story"><div class="lab">소리글자 트랙</div><p>' +
      sevText("아래 글자들은 모두 '" + mm.center.eum + "' 소리를 냅니다. 뜻은 왼쪽(또는 위)의 다른 글자가 맡고, " + c + "는 읽는 소리만 보태 줍니다.") +
      '</p><div class="tip">💡 소리글자는 한 글자를 알면 열 글자의 읽기가 열립니다.</div></div>' +
      mindmapHTML(c) +
      (ui.branch ? panelHTML(ui.branch) : "") +
      (ws.length ? '<div class="whead"><div><h3 style="font-size:15px">이 소리로 읽는 한자어</h3></div>' + wordToggleHTML() + "</div>" +
        '<div class="card pad">' + wordListHTML(ws.slice(0, 8)) + "</div>" : "") +
      '<div class="row" style="margin-top:16px">' +
      (e ? '<button class="btn primary grow" data-act="char" data-c="' + c + '">글자 카드 보기</button>' : "") +
      '<button class="btn grow" data-act="back">돌아가기</button></div>' +
      "</div>";
  }

  function viewChar(c) {
    var e = C.entry(c);
    if (!e) { app.innerHTML = topbar("글자를 찾을 수 없어요", { back: true }) + '<div class="shell"><div class="empty">없는 글자예요.</div></div>'; return; }
    /* 2026-12-24 — 이 글자의 주제를 '지금 배운 단원'으로 기억해 게임이 그 주제 안에서만 나오게 한다 */
    var tr = TAX.entry(c);
    if (tr && TAX.theme(tr.th)) noteTheme(tr.th);
    var hub = C.hubChildren(c, "all");
    var parent = C.parentOf(c);
    /* 학습 동선(2026-12-07 원장님 #34565) — 마인드맵을 본 뒤 그 글자들로 바로 부수 합체 연습 */
    var flow = hub.length
      ? '<div class="flowrow map"><span class="lab">방금 본 ' + (hub.length > 1 ? hub.length + "글자" : "글자") + "로</span>" +
        '<button class="flowbtn" data-act="goto" data-go="#/game/combo?c=' + encodeURIComponent(c) + '">🧩 부수 합체 연습</button></div>'
      : "";
    app.innerHTML =
      topbar(e.c + " " + e.hun + " " + e.eum, { back: true }) +
      '<div class="shell detail">' +
      /* 글자 머리는 한 줄 — `발 족 🔊🔊  foot 🔊`.
         2026-12-07 원장님 지시(#34410) "발 족 옆 커다란 스피커 아이콘 2개·foot 옆 초록 스피커를
         최소화/통합하고, 영문을 크게 키워 바로 옆에 깔끔히" → 두 줄을 한 줄로 합치고
         발음 버튼을 작게(20px) 줄였으며 영단어를 17px 로 키워 오른쪽에 붙였다. */
      '<div class="chead">' +
      '<div class="big">' + e.c + "</div>" +
      '<div class="cmeta"><div class="cline"><h2>' + esc(e.hun + " " + e.eum) + "</h2>" +
      spkPair(e.c) + '<span class="enline">' + enBlock(charEn(e.c)) + "</span></div>" +
      "</div></div>" +

      (hub.length ? mindmapHTML(c) : "") +
      flow +
      (!hub.length && parent ? '<button class="upnote" data-act="char" data-c="' + parent + '">🧩 <b>' + parent + "</b>에서 뻗어 나온 글자예요 · " + parent + " 지도 보기</button>" : "") +
      wordMapHTML(c) +
      panelHTML(ui.branch || c) +
      "</div>";
  }

  /* ---------- ② 부수 조합식 ---------- */
  function startCombo() {
    ui.quiz = { mode: "combo", i: 0, total: 8, right: 0, wrong: [] };
    nextComboQ();
  }
  function nextComboQ() {
    var q = ui.quiz;
    q.q = C.comboQuestion((Date.now() % 100000) + q.i * 97, { cap: S.settings().cap });
    q.answered = false;
    q.pick = null;
    q.showParts = false;
  }
  function viewCombo() {
    if (gateStart()) return;
    if (!ui.quiz || ui.quiz.mode !== "combo") startCombo();
    var q = ui.quiz;
    if (q.i >= q.total) return comboResult();
    var qq = q.q;
    var holding = !q.answered && holdGate("combo|" + q.i + "|" + qq.char);
    var boxes = qq.comps.map(function (c, i) {
      return '<span class="fbox">' + c + "</span>" + (i < qq.comps.length - 1 ? '<span class="fop">+</span>' : "");
    }).join("");
    var filled = q.answered && q.pick === qq.answer;
    var opts = qq.options.map(function (o, i) {
      var cls = "opt";
      if (q.answered) {
        if (i === qq.answer) cls += " right";
        else if (i === q.pick) cls += " wrong";
      }
      return '<button class="' + cls + '" data-act="comboopt" data-i="' + i + '"' + (q.answered ? " disabled" : "") + ">" +
        '<span class="num">' + (i + 1) + "</span>" +
        '<span class="otx">' + esc(o.hun + " " + o.eum) + "</span>" +
        (q.answered ? "<small>" + o.c + "</small>" : "") + "</button>";
    }).join("");
    var fb = "";
    if (q.answered) {
      var ok = q.pick === qq.answer;
      /* 2026-12-06 사용자 지시 — 해설은 보기 아래가 아니라 문제(빈칸 조합식) 바로 아래.
         정답·이야기·팁을 크게 보여 주고 보기 단추들을 아래로 밀어낸다. */
      fb = '<div class="fb qfb ' + (ok ? "ok" : "no") + '"><b>' + (ok ? "✅ 정답! " : "정답은 ") + qq.char + " (" + qq.hunEum + ")" + "</b>" +
        esc(qq.formula) + " = " + qq.char + " · " + esc(qq.story || "") +
        (qq.tip ? '<div style="margin-top:4px;font-weight:800">💡 ' + esc(qq.tip) + "</div>" : "") +
        '<div class="row" style="margin-top:8px"><button class="btn sm soft" data-act="char" data-c="' + qq.char + '">' + qq.char + " 카드 보기</button></div>" +
        quizAutoHtml() + "</div>";
    }
    var hint = "";
    if (!q.answered) {
      hint = q.showParts
        ? '<div class="row wrap" style="justify-content:center;gap:5px;padding:2px 6px 6px">' +
          qq.comps.map(function (c) {
            var g = C.glossOf(c);
            var role = (qq.roles.filter(function (r) { return r.c === c; })[0] || {}).role || "뜻";
            return '<span class="chip ' + (role === "소리" ? "sound" : "mean") + '">' + c + " " + esc(g[0] + " " + g[1]) + " · " + role + "</span>";
          }).join("") + '</div>'
        : '<div class="row" style="justify-content:center;padding:0 0 6px"><button class="fchip" data-act="showparts">부품의 훈음·역할 보기</button></div>';
    }
    app.innerHTML = topbar("② 부수 조합식", { back: true }) +
      '<div class="shell quizbox">' +
      '<div class="qhead"><span class="pill">② 조합식</span>' +
      '<div class="prog"><i style="width:' + Math.round((q.i / q.total) * 100) + '%"></i></div>' +
      '<span class="cnt">' + (q.i + 1) + " / " + q.total + "</span></div>" +
      '<div class="formula">' + boxes + '<span class="fop">=</span><span class="fbox blank' + (filled ? " filled" : "") + '">' + (filled ? qq.char : "□") + "</span></div>" +
      '<p class="qtext">' + esc(qq.formula) + " — 빈칸에 들어갈 한자의 훈음을 고르세요</p>" +
      fb +
      hint +
      (holding ? holdHtml() : '<div class="opts' + (q.answered ? " graded" : "") + '">' + opts + "</div>") +
      '<div class="qfoot">' +
      (q.answered ? '<button class="btn primary lg grow" data-act="combonext">' + (q.i + 1 >= q.total ? "결과 보기" : "다음 문제") + "</button>" : "") +
      "</div>" +
      "</div>";
  }
  function comboResult() {
    if (gateFinal(function () { showComboResult(); })) return;
    showComboResult();
  }
  function showComboResult() {
    var q = ui.quiz;
    app.innerHTML = topbar("② 조합식 결과", { back: true }) +
      '<div class="shell quizbox"><div class="arena gresult">' +
      '<div class="big">' + q.right + " / " + q.total + "</div>" +
      "<p>합쳐서 읽는 감각이 붙었어요.</p>" +
      (q.wrong.length ? '<p class="tiny muted">다시 볼 글자: ' + q.wrong.join(" · ") + "</p>" : '<p class="tiny muted">전부 맞혔어요! ③ 한자어 확장으로 가 볼까요?</p>') +
      '<div class="row"><button class="btn primary" data-act="comboagain">다시 풀기</button>' +
      '<button class="btn" data-act="goto" data-go="#/quiz/words">③ 한자어</button>' +
      '<button class="btn" data-act="home">홈</button></div></div></div>';
  }

  /* ---------- ③ 파생 한자어(같은 훈끼리) ---------- */
  function startWords() {
    var pool = C.derived().filter(function (d) { return C.hasWordGroups(d.c); });
    pool = C.shuffle(pool).slice(0, 4);
    ui.quiz = { mode: "words", i: 0, total: Math.max(1, pool.length), right: 0, set: pool };
    nextWordsQ();
  }
  function nextWordsQ() {
    var q = ui.quiz;
    if (q.i >= q.total) return;
    var ch = q.set[q.i].c;
    var groups = C.wordGroups(ch);
    var words = [];
    groups.forEach(function (g, gi) {
      g.words.forEach(function (w) { words.push({ hanja: w.hanja, read: w.read, mean: w.mean, g: gi }); });
    });
    q.cur = { char: ch, groups: groups, words: C.shuffle(words), placed: {}, sel: null, mistakes: 0, answered: false };
  }
  function viewWords() {
    if (gateStart()) return;
    if (!ui.quiz || ui.quiz.mode !== "words") startWords();
    var q = ui.quiz;
    if (q.i >= q.total) return wordsResult();
    var cur = q.cur;
    var e = C.entry(cur.char);
    var unplaced = cur.words.filter(function (w) { return !cur.placed[w.hanja]; });
    var pick = unplaced.map(function (w) {
      return '<button class="wpick' + (cur.sel === w.hanja ? " sel" : "") + '" data-act="wordpick" data-h="' + w.hanja + '">' + w.hanja + '<span class="r">' + esc(w.read) + "</span></button>";
    }).join("");
    var slots = cur.groups.map(function (g, gi) {
      var inG = cur.words.filter(function (w) { return cur.placed[w.hanja] && w.g === gi; });
      return '<button class="gs" data-act="worddrop" data-g="' + gi + '">' +
        '<div class="gh">[' + esc(g.hun) + "]</div>" +
        '<div class="gws">' + inG.map(function (w) {
          return '<span class="gw ' + (cur.lastWrong === w.hanja ? "wrong" : "right") + '">' + w.hanja + "</span>";
        }).join("") + "</div></button>";
    }).join("");
    var fb = "";
    if (cur.answered) {
      fb = '<div class="fb ok qfb"><b>좋아요! 같은 글자도 뜻이 갈린다는 걸 잡았어요.</b>' +
        cur.groups.map(function (g) {
          return "[" + esc(g.hun) + "] " + g.words.map(function (w) { return w.hanja + "(" + w.read + ")"; }).join(" · ");
        }).join("<br>") + quizAutoHtml() + "</div>";
    }
    app.innerHTML = topbar("③ 한자어 확장", { back: true }) +
      '<div class="shell quizbox">' +
      '<div class="qhead"><span class="pill">③ 같은 훈끼리</span>' +
      '<div class="prog"><i style="width:' + Math.round((q.i / q.total) * 100) + '%"></i></div>' +
      '<span class="cnt">' + (q.i + 1) + " / " + q.total + "</span></div>" +
      '<div class="chhead" style="justify-content:center;margin-bottom:2px"><div class="big" style="width:64px;height:64px;font-size:38px">' + cur.char + "</div>" +
      "<div><h2>" + esc(e ? e.hun + " " + e.eum : cur.char) + '</h2><div class="he">한자어를 뜻에 맞게 나눠 보세요</div></div></div>' +
      '<div class="wordpick">' + (pick || '<span class="chip ok">모두 나눴어요</span>') + "</div>" +
      '<p class="tiny muted center" style="margin:-2px 0 8px">' + (unplaced.length ? "남은 한자어 " + unplaced.length + "개" : "") + "</p>" +
      '<div class="gslot">' + slots + "</div>" + fb +
      '<div class="qfoot">' +
      (cur.answered ? '<button class="btn primary lg grow" data-act="wordsnext">' + (q.i + 1 >= q.total ? "결과 보기" : "다음") + "</button>" : "") +
      "</div>" +
      "</div>";
  }
  function wordsResult() {
    if (gateFinal(function () { showWordsResult(); })) return;
    showWordsResult();
  }
  function showWordsResult() {
    app.innerHTML = topbar("③ 결과", { back: true }) +
      '<div class="shell quizbox"><div class="arena gresult"><div class="big">' + ui.quiz.total + "단원</div>" +
      "<p>같은 글자, 다른 뜻 — 이 감각이 한자어 독해의 힘이에요.</p>" +
      '<div class="row"><button class="btn primary" data-act="wordsagain">다시</button>' +
      '<button class="btn" data-act="goto" data-go="#/quiz/context">④ 문맥 빈칸</button>' +
      '<button class="btn" data-act="home">홈</button></div></div></div>';
  }

  /* ---------- ④ 동음이의어 문맥 ---------- */
  function startCtx() {
    var n = C.homophones().length;
    ui.quiz = { mode: "ctx", i: 0, total: n, right: 0, order: C.shuffle(C.homophones().map(function (_, i) { return i; })) };
    nextCtxQ();
  }
  function nextCtxQ() {
    var q = ui.quiz;
    if (q.i >= q.total) return;
    q.q = C.homophoneQuestion(q.order[q.i]);
    q.answered = false;
    q.pick = null;
  }
  function viewCtx() {
    if (gateStart()) return;
    if (!ui.quiz || ui.quiz.mode !== "ctx") startCtx();
    var q = ui.quiz;
    if (q.i >= q.total) {
      if (gateFinal(function () { showCtxResult(); })) return;
      return showCtxResult();
    }
    var qq = q.q;
    var holding = !q.answered && holdGate("ctx|" + q.i + "|" + qq.options[qq.answer].h);
    var sent = esc(qq.sentence).replace("___", '<span class="bl">' + (q.answered ? esc(qq.options[qq.answer].h) : "○○") + "</span>");
    var opts = qq.options.map(function (o, i) {
      var cls = "ctxopt";
      if (q.answered) {
        if (i === qq.answer) cls += " right";
        else if (i === q.pick) cls += " wrong";
      }
      return '<button class="' + cls + '" data-act="ctxopt" data-i="' + i + '"' + (q.answered ? " disabled" : "") + ">" +
        '<span class="num">' + (i + 1) + "</span>" +
        '<span class="h">' + o.h + "</span>" +
        (q.answered ? '<span class="m">' + esc(o.m) + "</span>" : "") + "</button>";
    }).join("");
    var fb = q.answered ? '<div class="fb qfb ' + (q.pick === qq.answer ? "ok" : "no") + '"><b>' +
      (q.pick === qq.answer ? "✅ 맞았어요! " : "정답은 ") + qq.options[qq.answer].h + " (" + esc(qq.options[qq.answer].m) + ")" + "</b>" +
      esc(qq.why) + quizAutoHtml() + "</div>" : "";
    app.innerHTML = topbar("④ 동음이의어 문맥", { back: true }) +
      '<div class="shell quizbox">' +
      '<div class="qhead"><span class="pill">④ 문맥 빈칸</span>' +
      '<div class="prog"><i style="width:' + Math.round((q.i / q.total) * 100) + '%"></i></div>' +
      '<span class="cnt">' + (q.i + 1) + " / " + q.total + "</span></div>" +
      '<p class="sentence">' + sent + "</p>" +
      '<p class="qtext">소리는 같은데 한자가 다른 말 — 문맥에 맞는 쪽을 고르세요</p>' +
      fb +
      (holding ? holdHtml("문맥에 맞는 쪽을 고르는 문제예요.") : '<div class="ctxopts' + (q.answered ? " graded" : "") + '">' + opts + "</div>") +
      '<div class="qfoot">' + (q.answered ? '<button class="btn primary lg grow" data-act="ctxnext">' + (q.i + 1 >= q.total ? "결과 보기" : "다음") + "</button>" : "") +
      "</div>" +
      "</div>";
  }

  /* ④ 결과 — 마무리 오답 테스트를 거친 뒤 보여 줄 결과 화면 */
  function showCtxResult() {
    var q = ui.quiz;
    app.innerHTML = topbar("④ 결과", { back: true }) +
      '<div class="shell quizbox"><div class="arena gresult"><div class="big">' + q.right + " / " + q.total + "</div>" +
      "<p>문맥을 보고 한자를 고르는 힘, 그게 독해예요.</p>" +
      '<div class="row"><button class="btn primary" data-act="ctxagain">다시</button>' +
      '<button class="btn" data-act="goto" data-go="#/games">⑤ 게임</button>' +
      '<button class="btn" data-act="home">홈</button></div></div></div>';
  }

  /* ---------- ⑤ 이야기 · 게임 ---------- */
  function viewStories() {
    var storyList = C.stories().map(function (s) {
      var has = !!C.entry(s.tag);
      return '<div class="sitem"><div class="st"><span class="sc">' + s.char + "</span>" +
        "<h4>" + esc(s.title) + '</h4><span class="tag">' + esc(s.tag) + "</span></div>" +
        "<p>" + sevText(s.body) + "</p>" +
        (has ? '<div class="row" style="margin-top:8px"><button class="btn sm soft" data-act="char" data-c="' + s.tag + '">' + s.tag + " 글자 보기</button></div>" : "") + "</div>";
    }).join("");
    app.innerHTML = topbar("신기한 한자 이야기", { back: true }) +
      '<div class="shell"><div class="storylist">' + storyList + "</div>" +
      '<div class="row" style="margin-top:14px"><button class="btn primary grow" data-act="goto" data-go="#/game/combo">게임으로 이어가기</button></div></div>';
  }
  /* 게임 단원 안내 화면 — 그 단원에 게임 자료가 없을 때(다른 단원으로 채우지 않는다) */
  function gameEmptyView(ico, title, unit, why) {
    app.innerHTML = topbar(ico + " " + title, { back: true }) +
      '<div class="shell"><div class="empty">' + esc(unit ? unit.label : "단원") + " — " + esc(why) +
      '<div class="row" style="margin-top:12px;justify-content:center"><button class="btn primary" data-act="goto" data-go="#/games">게임 목록</button></div></div></div>';
  }
  function viewGames() {
    var u = themeGameUnit(""), info = gameUnitInfo(u);
    var go = '?th=' + encodeURIComponent(u.id);
    var cards = "";
    if (info.combo) cards += '<button class="gamecard" data-act="goto" data-go="#/game/combo' + go + '"><div class="ic">🧩</div><h4>부수 합체</h4><p>60초 · 부품을 골라 글자 완성</p></button>';
    if (info.match) cards += '<button class="gamecard" data-act="goto" data-go="#/game/match' + go + '"><div class="ic">🀄</div><h4>한자어 한짝</h4><p>왼쪽 한자어 ↔ 오른쪽 뜻을 선으로 잇기</p></button>';
    app.innerHTML = topbar("⑤ 게임", { back: true }) +
      '<div class="shell home">' +
      '<div class="sec"><div><h3>지금 배운 주제 · ' + esc(u.label) + ' ' + u.chars.length + '자</h3><p>그 주제 글자·한자어로만 놀아요</p></div></div>' +
      (cards ? '<div class="games">' + cards + "</div>"
             : '<div class="empty">' + esc(u.label) + " 주제에는 아직 게임 자료가 없어요.<br>글자를 더 배우면 이 자리에 열립니다.</div>") +
      '<div class="sec"><div><h3>이야기 카드</h3><p>게임 사이 한 장씩</p></div>' +
      '<button class="link" data-act="goto" data-go="#/stories">모두 보기</button></div>' +
      '<button class="storycard" data-act="goto" data-go="#/stories"><span class="tag">오늘의 썰</span><h4>' + esc(C.stories()[0].title) + "</h4><p>" + esc(C.stories()[0].body.slice(0, 76)) + "…</p></button>" +
      "</div>";
  }
  function viewGameCombo(query) {
    var u = gameUnitFrom(query);
    if (!u || !u.chars.length) { gameEmptyView("🧩", "부수 합체", u, "게임할 단원을 찾을 수 없어요."); return; }
    /* 그 단원 글자로 만들 수 있는 문제가 없으면 다른 단원으로 넓히지 않고 안내만 한다 */
    if (!C.comboGameRound(1, { chars: u.chars })) { gameEmptyView("🧩", "부수 합체", u, "부수 합체 문제가 없어요. 글자를 더 배우면 열립니다."); return; }
    var title = u.kind === "map" ? u.id : u.label;
    var sub = u.kind === "map" ? (u.id + " 지도에서 뻗은 " + (u.chars.length - 1) + "글자로 연습해요")
                               : (u.label + " 주제 " + u.chars.length + "자로 연습해요");
    app.innerHTML = topbar("🧩 부수 합체 · " + title, { back: true }) +
      '<div class="shell gamebox"><p class="gsub">' + esc(sub) + "</p>" +
      '<div id="gameRoot"></div></div>';
    var root = document.getElementById("gameRoot");
    ui.stopGame = window.HanjaGames.combo(root, {
      chars: u.chars,
      onLeave: function () { location.hash = "#/games"; },
      onFinish: function (st) { if (st.solved.length) toast("합체한 글자 " + st.solved.length + "개!", "ok"); }
    }).stop;
  }
  function viewGameMatch(query) {
    var u = gameUnitFrom(query);
    if (!u || !u.chars.length) { gameEmptyView("🀄", "한자어 한짝", u, "게임할 단원을 찾을 수 없어요."); return; }
    var n = C.matchDeck(1, u.chars).length;
    if (n < 2) { gameEmptyView("🀄", "한자어 한짝", u, "이 단원 글자가 든 한자어가 모자라요. 글자를 더 배우면 열립니다."); return; }
    var title = u.kind === "map" ? u.id : u.label;
    var sub = u.kind === "map" ? (u.id + " 지도 글자가 든 한자어로 짝을 맞춰요")
                               : (u.label + " 주제 한자어 " + n + "개로 짝을 맞춰요");
    app.innerHTML = topbar("🀄 한자어 한짝 · " + title, { back: true }) +
      '<div class="shell gamebox"><p class="gsub">' + esc(sub) + "</p>" +
      '<div id="gameRoot"></div></div>';
    var root = document.getElementById("gameRoot");
    /* 한 번 더 — 새 판을 같은 자리에 다시 연다. 예전 게임의 타이머는 stop()으로 반드시 끊는다 */
    function start() {
      if (ui.stopGame) { try { ui.stopGame(); } catch (e) { } ui.stopGame = null; }
      root.innerHTML = "";
      ui.stopGame = window.HanjaGames.match(root, {
        pairs: Math.min(6, n),
        chars: u.chars,
        onRestart: start,
        onLeave: function () { location.hash = "#/games"; }
      }).stop;
    }
    start();
  }

  /* ---------- 사전: 비슷한 글자 · 헷갈리는 말 · 소리글자 모음 · 주제 묶음 ----------
     원장님이 직접 모은 자료(블로그 「재미있는 한자이야기」 14편, 드라이브 81칸 HWP·소리글자모음)를
     앱 안에서 읽고 비교하는 자리다. 글자 카드와 달리 급수·주제 필터를 걸지 않는다(2026-12-06). */
  var DICT = [
    { kind: "like", label: "비슷한 글자", sub: "닮아서 헷갈리는 글자를 나란히" },
    { kind: "trap", label: "헷갈리는 말", sub: "잘못 쓰기 쉬운 한자어" },
    { kind: "head", label: "소리글자", sub: "소리를 빌려 주는 낱자" },
    { kind: "pack", label: "주제 묶음", sub: "81칸 부수·주제 판" }
  ];
  function dictCount(kind) {
    var d = C.dictCounts();
    if (kind === "trap") return d.trap + d.multi;
    return d[kind] || 0;
  }
  function dictTabs(cur) {
    return '<div class="dtabs">' + DICT.map(function (d) {
      return '<button class="dtab' + (d.kind === cur ? " on" : "") + '" data-act="goto" data-go="#/dict/' + d.kind + '">' + d.label + "</button>";
    }).join("") + "</div>";
  }
  function glossof(c) { return C.glossOf(c); }
  function bigChar(c, hun, eum) {
    var e = C.entry(c);
    var en = charEn(c);
    return '<div class="lbig">' +
      '<span class="lc">' + esc(c) + "</span>" +
      '<span class="lhe">' + esc(hun + " " + eum) + "</span>" +
      spkPair(c) + (en ? '<span class="len">' + enBlock(en) + "</span>" : "") +
      (e ? '<button class="btn sm soft lbtn" data-act="char" data-c="' + esc(c) + '">카드</button>' : "") +
      "</div>";
  }
  function dictList(kind) {
    if (kind === "trap") {
      var tr = C.traps().map(function (t) {
        return '<button class="dictrow" data-act="goto" data-go="#/dict/trap/' + t.id + '">' +
          '<span class="dh">' + esc(t.word) + "</span>" +
          '<span class="dtx"><b>' + esc(t.read) + (t.guess ? ' <s>' + esc(t.guess) + "</s>" : "") + "</b><i>" + esc(t.mean) + "</i></span>" +
          '</button>';
      }).join("");
      var mu = C.multiSenses().map(function (m) {
        return '<button class="dictrow" data-act="goto" data-go="#/dict/trap/' + m.id + '">' +
          '<span class="dh">' + esc(m.c) + "</span>" +
          '<span class="dtx"><b>' + esc(m.hun) + " · " + esc(m.hun2) + "</b><i>두 가지 뜻으로 쓰는 글자</i></span>" +
          '</button>';
      }).join("");
      return '<div class="sec"><div><h3>잘못 쓰기 쉬운 한자어</h3><p>취소선은 흔히 틀리는 모양</p></div></div>' +
        '<div class="dictlist">' + tr + "</div>" +
        '<div class="sec"><div><h3>한 글자, 두 가지 뜻</h3><p>뜻에 따라 읽는 자리가 달라요</p></div></div>' +
        '<div class="dictlist">' + mu + "</div>";
    }
    if (kind === "like") {
      return '' +
        '<div class="dictlist">' + C.lookalike().map(function (g) {
          return '<button class="dictrow" data-act="goto" data-go="#/dict/like/' + g.id + '">' +
            '<span class="dh">' + g.chars.map(function (c) { return c[0]; }).join("") + "</span>" +
            '<span class="dtx"><b>' + esc(g.label) + "</b><i>" + esc(g.chars.map(function (c) { return c[1] + " " + c[2]; }).join(" · ")) + "</i></span>" +
            '</button>';
        }).join("") + "</div>";
    }
    if (kind === "head") {
      return '<p class="tiny muted" style="margin:2px 2px 8px">한 낱자가 소리를 빌려 주면 그 소리로 읽는 글자가 무리로 늘어나요. 낱자를 누르면 무리 전체를 볼 수 있어요.</p>' +
        '<div class="dictgrid2">' + C.soundheads().map(function (h) {
          return '<button class="hcard" data-act="goto" data-go="#/dict/head/' + encodeURIComponent(h.c) + '">' +
            '<span class="hc">' + esc(h.c) + '</span><span class="hh">' + esc(h.hun + " " + h.eum) + '</span>' +
            '<span class="hn">' + C.soundheadCount(h.c) + "글자</span></button>";
        }).join("") + "</div>";
    }
    return '' +
      '<div class="dictlist">' + C.packs().map(function (p) {
        return '<button class="dictrow" data-act="goto" data-go="#/dict/pack/' + encodeURIComponent(p.id) + '">' +
          '<span class="dic">' + esc(p.icon || "漢") + '</span>' +
          '<span class="dtx"><b>' + esc(p.label) + '</b><i>' + esc(p.desc) + '</i></span>' +
          '<span class="dn">' + p.count + "자</span></button>";
      }).join("") + "</div>";
  }
  function dictDetail(kind, id) {
    if (kind === "like") {
      var g = C.lookalikeGroup(id);
      if (!g) return dictList("like");
      return '<div class="sec"><div><h3>' + esc(g.label) + '</h3><p>' + esc(g.src || "원장님 정리 자료") + '</p></div></div>' +
        '<div class="lrow">' + g.chars.map(function (c) { return bigChar(c[0], c[1], c[2]); }).join("") + "</div>" +
        '<div class="card pad whybox" style="margin-top:12px"><div class="slab">어디가 다른가</div><p>' + sevText(g.why) + "</p></div>" +
        '<div class="row" style="margin-top:12px"><button class="btn soft grow" data-act="goto" data-go="#/dict/like">다른 묶음 보기</button></div>';
    }
    if (kind === "trap") {
      var t = C.trap(id), m = null;
      if (!t) { m = C.multiSense(id); }
      if (m) {
        var gg = glossof(m.c);
        return '<div class="sec"><div><h3>' + esc(m.c) + " · " + esc(m.hun) + '</h3><p>' + esc(m.src || "원장님 정리 자료") + '</p></div></div>' +
          '<div class="traphead"><span class="tw">' + esc(m.c) + '</span><span class="tr">' + esc(m.hun) + " / " + esc(m.hun2) + "</span>" + spkPair(m.c) + "</div>" +
          '<div class="card pad whybox" style="margin-top:12px"><div class="slab">왜 두 뜻인가</div><p>' + sevText(m.why) + "</p></div>" +
          (C.entry(m.c) ? '<div class="row" style="margin-top:12px"><button class="btn soft grow" data-act="char" data-c="' + esc(m.c) + '">' + esc(m.c) + ' 글자 카드</button></div>' : "") +
          '<div class="row" style="margin-top:8px"><button class="btn soft grow" data-act="goto" data-go="#/dict/trap">다른 말 보기</button></div>';
      }
      if (!t) return dictList("trap");
      return '<div class="sec"><div><h3>' + esc(t.mean) + '</h3><p>' + esc(t.src || "원장님 정리 자료") + '</p></div></div>' +
        '<div class="traphead"><span class="tw">' + esc(t.word) + '</span><span class="tr">' + esc(t.read) + "</span>" + spkPair(t.word) + "</div>" +
        (t.guess ? '<div class="wrongline">흔히 이렇게 쓴다 <s>' + esc(t.guess) + "</s></div>" : "") +
        '<div class="card pad whybox" style="margin-top:10px"><div class="slab">왜 이 글자인가</div><p>' + sevText(t.why) + "</p>" +
        '<div class="row wrap" style="gap:5px;margin-top:8px">' + (t.chars || []).map(function (c) {
          var e = C.entry(c[0]);
          var chip = '<span class="chip">' + esc(c[0]) + " " + esc(c[1] + " " + c[2]) + "</span>";
          return e ? '<button class="chip acc" data-act="char" data-c="' + esc(c[0]) + '">' + esc(c[0]) + " " + esc(c[1] + " " + c[2]) + "</button>" : chip;
        }).join("") + "</div></div>" +
        '<div class="row" style="margin-top:12px"><button class="btn soft grow" data-act="goto" data-go="#/dict/trap">다른 말 보기</button></div>';
    }
    if (kind === "head") {
      var h = C.soundhead(id);
      if (!h) return dictList("head");
      return '<div class="sec"><div><h3>' + esc(h.c) + " · " + esc(h.hun + " " + h.eum) + '</h3><p>소리를 빌려 준 낱자 · ' + C.soundheadCount(id) + "글자</p></div></div>" +
        '<div class="bigone"><span class="lc">' + esc(h.c) + '</span><span class="lhe">' + esc(h.hun + " " + h.eum) + "</span>" + spkPair(h.c) + "</div>" +
        h.groups.map(function (grp) {
          return '<div class="hgrp"><div class="hlabel"><b>' + esc(grp.sound) + '</b> 소리로 나는 글자</div><div class="hchips">' +
            grp.items.map(function (it) {
              var cc = it[0], hh = it[1], ee = it[2];
              var e = C.entry(cc);
              var inner = '<span class="hcc">' + esc(cc) + '</span><span class="hch">' + esc(hh + " " + ee) + "</span>";
              return e ? '<button class="hchip on" data-act="char" data-c="' + esc(cc) + '">' + inner + "</button>"
                : '<span class="hchip">' + inner + "</span>";
            }).join("") + "</div></div>";
        }).join("") +
        '<div class="row" style="margin-top:12px"><button class="btn soft grow" data-act="goto" data-go="#/dict/head">다른 낱자 보기</button></div>';
    }
    var p = C.pack(id);
    if (!p) return dictList("pack");
    var known = 0, cells = "";
    p.rows.forEach(function (row) {
      row.forEach(function (c) {
        if (!c) { cells += '<span class="pcell empty"></span>'; return; }
        var note = C.noteOf(c, p.notes);
        if (note[0]) known++;
        cells += '<button class="pcell' + (ui.packPick === c ? " on" : "") + '" data-act="packcell" data-c="' + esc(c) + '">' + esc(c) + "</button>";
      });
    });
    var info = "";
    if (ui.packPick) {
      var note2 = C.noteOf(ui.packPick, p.notes), e2 = C.entry(ui.packPick);
      info = '<div class="packinfo"><b>' + esc(ui.packPick) + '</b><span>' + (note2[0] ? esc(note2[0] + " " + note2[1]) : "훈음이 아직 없어요") + "</span>" +
        spkPair(ui.packPick) + (e2 ? '<button class="btn sm soft" data-act="char" data-c="' + esc(ui.packPick) + '">글자 카드</button>' : "") + "</div>";
    }
    return '<div class="sec"><div><h3>' + esc(p.icon) + " " + esc(p.label) + '</h3><p>' + esc(p.desc) + " · " + p.count + "자</p></div></div>" +
      '<div class="packgrid">' + cells + "</div>" + info +
      '' +
      '<div class="row" style="margin-top:12px"><button class="btn soft grow" data-act="goto" data-go="#/dict/pack">다른 판 보기</button></div>';
  }
  function viewDict(kind, id) {
    kind = kind || "like";
    var ok = DICT.filter(function (d) { return d.kind === kind; })[0];
    if (!ok) kind = "like";
    var title = ok ? ok.label : "사전";
    var body = id ? dictDetail(kind, id) : dictList(kind);
    app.innerHTML = topbar(title, { back: true }) +
      '<div class="shell home dict">' + dictTabs(kind) + body + "</div>";
  }

  /* 선생님 설정 — 누적오답 학년·학기 + 이전 학기 이어 풀기 (2026-12-07 #34055 학기별 보관) */
  function reviewSettingsCard() {
    var set = S.settings(), st = S.stats();
    var chips = '<button class="fchip' + (!set.grade ? " on" : "") + '" data-act="sgrade" data-v="">공통</button>' +
      C.gradeOptions().filter(function (g) { return g.v; }).map(function (g) {
        return '<button class="fchip' + (set.grade === g.v ? " on" : "") + '" data-act="sgrade" data-v="' + g.v + '">' + g.label + "</button>";
      }).join("");
    var semChips = ["", "1", "2"].map(function (v) {
      var label = v ? v + "학기" : "학기 미정";
      return '<button class="fchip' + (String(set.semester || "") === v ? " on" : "") + '" data-act="ssemester" data-v="' + v + '">' + label + "</button>";
    }).join("");
    var terms = S.byTerm ? S.byTerm() : [];
    var termChips = terms.filter(function (t) { return t.stage; }).map(function (t) {
      return '<span class="chip ' + (t.archived ? "mean" : "g") + '">' + esc(t.stage) +
        ' · 대기 ' + t.queued + (t.archived ? ' · 보관 ' + t.archived : '') + '</span>';
    }).join("");
    return '<div class="card pad" style="margin-top:12px">' +
      '<div class="row" style="gap:8px;align-items:center"><b class="grow" style="font-size:14.5px">📚 누적오답 학년·학기</b>' +
      '<span class="chip g">이전 학기 보관 ' + st.archived + '개</span></div>' +
      '<p class="tiny muted" style="margin:4px 0 8px;line-height:1.55">선생님 설정 — 시작 누적오답은 <b>지금 학기 + 같은 학년의 뒤 학기 + 학기 미지정(공통)</b>만 내요. 학기가 바뀌면 지난 학기 오답은 기록을 남긴 채 자동 보관됩니다.</p>' +
      '<div class="row wrap" style="gap:5px">' + chips + '</div>' +
      '<div class="row wrap" style="gap:5px;margin-top:6px">' + semChips + '</div>' +
      (termChips ? '<div class="row wrap" style="gap:5px;margin-top:8px">' + termChips + '</div>' : '') +
      '<button class="fchip' + (set.carryGrade ? " on" : "") + '" data-act="carry" style="margin-top:8px">' +
      '이전 학기(학년) 오답 이어 풀기 · ' + (set.carryGrade ? "켜짐" : "꺼짐") + '</button>' +
      '</div>';
  }

  /* ---------- 복습 ---------- */
  function viewReview() {
    var due = S.dueList(), wrong = S.wrongList(), st = S.stats(), set = S.settings();
    var dueHTML = due.length ? due.map(function (d) {
      var e = C.entry(d.c);
      return '<button class="charcard" data-act="char" data-c="' + d.c + '"><span class="gg">D+' + (d.level + 1) + "</span>" +
        '<div class="ch">' + d.c + "</div><div class=\"he\">" + esc(e ? e.hun + " " + e.eum : "") + "</div></button>";
    }).join("") : '<div class="empty">오늘 다시 볼 글자가 없어요. 새 글자를 만나 볼까요?</div>';
    app.innerHTML = topbar("복습 노트", { back: true }) +
      '<div class="shell home">' +
      '<div class="statrow">' +
      '<div class="stat"><b>' + st.learned + "</b><span>익힌 글자</span></div>" +
      '<div class="stat"><b>' + st.due + "</b><span>오늘 복습</span></div>" +
      '<div class="stat"><b>' + st.wrong + "</b><span>틀린 글자</span></div>" +
      '<div class="stat"><b>' + st.streak + "</b><span>연속 일수</span></div></div>" +
      (exSession().n || (exRead().days && Object.keys(exRead().days).length)
        ? '<p class="tiny muted center" style="margin:8px 0 0">🧠 오답 풀이 읽기 — 이번엔 평균 ' + exSession().avg + '초 · ' +
          exSession().n + '번' + (exRead().days && Object.keys(exRead().days).length
            ? ' (오늘 ' + exRead().days[Object.keys(exRead().days).sort().pop()] + '초)' : '') + '</p>'
        : "") +
      (st.todayWrong && !st.finalDone
        ? '<button class="card pad row" data-act="goto" data-go="#/quiz/combo" style="width:100%;gap:10px;text-align:left">' +
          '<span class="grow"><b>🎯 오늘 틀린 글자 ' + st.todayWrong + '개</b>' +
          '</span></button>'
        : "") +
      reviewSettingsCard() +
      '<div class="sec"><div><h3>' + (st.startDone ? '오늘 누적오답 완료' : '오늘 다시 만날 글자') + '</h3><p>' +
      (set.grade ? '학기 ' + esc(C.stageName(set.grade, set.semester)) : '') + '</p></div>' +
      (st.due && !st.startDone ? '<button class="link" data-act="reviewstart">지금 복습 시작</button>' : '') + '</div>' +
      '<div class="chars">' + dueHTML + "</div>" +
      (wrong.length ? '<div class="sec"><div><h3>틀린 글자</h3><p>많이 틀린 순서</p></div></div><div class="chars">' +
        wrong.slice(0, 12).map(function (w) {
          var e = C.entry(w.c);
          return '<button class="charcard" data-act="char" data-c="' + w.c + '"><span class="gg">' + w.n + "회</span>" +
            '<div class="ch">' + w.c + "</div><div class=\"he\">" + esc(e ? e.hun + " " + e.eum : "") + "</div></button>";
        }).join("") + "</div>" : "") +
      '<div class="row" style="margin-top:16px"><button class="btn primary grow" data-act="goto" data-go="#/quiz/combo">조합식으로 복습</button></div>' +
      "</div>";
  }

  /* ---------- 🔁 오늘의 누적 오답 복습 · 🎯 마무리 오답 테스트 (2026-12-06) ----------
     시작: 퀴즈(②③④)를 열 때 그날 처음이면 복습 예정 글자를 먼저. (하루 한 번)
     마무리: 조합식·한자어·문맥 결과로 가기 전에 그날 틀린 글자를 한 번 더. (하루 한 번)
     두 화면은 해시 라우트를 바꾸지 않고 그 자리에 그려서, 끝나면 render()로 원래 화면을 다시 그린다. */
  /* 2026-12-07 #34370 — 시작 누적오답도 마무리 오답 테스트도 **개수 제한 없이** 전부 낸다 */
  var REVIEW_MAX_START = 0;      /* 0 = 무제한 */
  var REVIEW_MAX_FINAL = 0;

  function startReviewScreen(kind, after) {
    var src = kind === "final" ? S.todayWrongs() : S.dueList();
    var cap = kind === "final" ? REVIEW_MAX_FINAL : REVIEW_MAX_START;
    var list = cap > 0 ? src.slice(0, cap) : src.slice();
    if (!list.length) {
      toast(kind === "final" ? "오늘 틀린 글자가 없어요." : "오늘 복습할 누적 오답이 없어요.");
      return false;
    }
    ui.review = {
      kind: kind, chars: list, i: 0, total: list.length, right: 0, wrong: [],
      phase: "intro", q: null, answered: false, pick: null, after: after || null
    };
    renderReviewScreen();
    return true;
  }

  /* 퀴즈를 열 때 수업 첫머리 누적오답이 남아 있으면 먼저 */
  function gateStart() {
    if (ui.review) return false;
    if (S.startDone()) return false;
    if (!S.dueList().length) return false;
    return startReviewScreen("start", null);
  }

  /* 학습을 마칠 때 오늘 틀린 글자를 한 번 더 */
  function gateFinal(after) {
    if (ui.review) return false;
    if (S.finalDone()) return false;
    if (!S.todayWrongs().length) return false;
    return startReviewScreen("final", after);
  }

  function reviewTitleOf(r) {
    return r.kind === "final" ? "마무리 오답 테스트" : "오늘의 누적 오답 복습";
  }

  function renderReviewScreen() {
    var r = ui.review;
    if (!r) return;
    if (r.phase === "intro") return renderReviewIntro();
    if (r.phase === "quiz") return renderReviewQuiz();
    return renderReviewResult();
  }

  function renderReviewIntro() {
    var r = ui.review, set = S.settings();
    var isStart = r.kind === "start";
    var rows = r.chars.slice(0, 10).map(function (x) {
      var g = C.glossOf(x.c);
      var tag = isStart ? ("D+" + ((x.level || 0) + 1)) : ("오늘 " + (x.n || 1) + "회 틀림");
      return '<div class="rrow"><span class="rc">' + x.c + '</span>' +
        '<span class="rh2">' + esc(g[0] + " " + g[1]) + '</span><i>' + esc(tag) + '</i></div>';
    }).join("");
    var more = r.chars.length > 10 ? '<div class="tiny muted" style="margin-top:6px">외 ' + (r.chars.length - 10) + '개</div>' : "";
    var sub = isStart
      ? "오늘 학습을 시작하기 전에, 복습 예정일이 된 누적 오답 <b>" + r.total + "개</b>를 먼저 확인해요."
      : "오늘 학습에서 틀린 글자 <b>" + r.total + "개</b>를 마지막으로 한 번 더 확인합니다.";
    var chips = '<span class="chip acc">' + r.total + '글자</span>' +
      (isStart ? '<span class="chip g">학년 ' + esc(C.gradeLabel(set.grade)) + '</span>' : '') +
      (isStart && set.grade && set.carryGrade ? '<span class="chip mean">이전 학기 이어 풀기</span>' : '');
    app.innerHTML = topbar(isStart ? "🔁 누적 오답 복습" : "🎯 마무리 오답 테스트", { back: false }) +
      '<div class="shell quizbox">' +
      '<div class="card pad" style="margin-bottom:12px">' +
      '<div class="row wrap" style="gap:5px;justify-content:center">' + chips + '</div>' +
      '<h2 style="margin:10px 0 4px;font-size:19px">' + esc(reviewTitleOf(r)) + '</h2>' +
      '<div class="rlist">' + rows + more + '</div>' +
      '</div>' +
      '<div class="row" style="flex-direction:column;gap:8px">' +
      '<button class="btn primary lg grow" data-act="reviewbegin" style="width:100%">' + (isStart ? "누적 오답 복습 시작" : "마무리 테스트 시작") + '</button>' +
      '<button class="btn" data-act="reviewskip" style="width:100%">' + (isStart ? "오늘은 건너뛰기" : "건너뛰기") + '</button>' +
      '</div></div>';
    window.scrollTo(0, 0);
  }

  function reviewQuestionNow() {
    var r = ui.review;
    r.q = C.reviewQuestion(r.chars.map(function (x) { return x.c; }), (Date.now() % 100000) + r.i * 97, { cap: S.settings().cap });
    r.answered = false;
    r.pick = null;
  }

  function renderReviewQuiz() {
    var r = ui.review;
    if (!r.q) reviewQuestionNow();
    var q = r.q;
    var holding = !r.answered && holdGate("review|" + r.kind + "|" + r.i + "|" + q.char);
    var opts = q.options.map(function (o, i) {
      var cls = "opt";
      if (r.answered) {
        if (i === q.answer) cls += " right";
        else if (i === r.pick) cls += " wrong";
      }
      return '<button class="' + cls + '" data-act="reviewopt" data-i="' + i + '"' + (r.answered ? " disabled" : "") + ">" +
        '<span class="num">' + (i + 1) + "</span>" +
        '<span class="otx">' + esc(o.hun + " " + o.eum) + "</span>" +
        (r.answered ? "<small>" + o.c + "</small>" : "") + "</button>";
    }).join("");
    var fb = "";
    if (r.answered) {
      var ok = r.pick === q.answer;
      fb = '<div class="fb qfb ' + (ok ? "ok" : "no") + '"><b>' + (ok ? "✅ 정답! " : "정답은 ") + q.char + " (" + esc(q.hunEum) + ")" + '</b>' +
        (q.formula ? esc(q.formula) + " = " + q.char + " · " : "") + esc(q.story || "") +
        (q.tip ? '<div style="margin-top:4px;font-weight:800">💡 ' + esc(q.tip) + "</div>" : "") +
        quizAutoHtml() + "</div>";
    }
    app.innerHTML = topbar(r.kind === "final" ? "🎯 마무리 오답 테스트" : "🔁 누적 오답 복습", { back: true }) +
      '<div class="shell quizbox">' +
      '<div class="qhead"><span class="pill">' + (r.kind === "final" ? "🎯 마무리" : "🔁 누적") + '</span>' +
      '<div class="prog"><i style="width:' + Math.round((r.i / r.total) * 100) + '%"></i></div>' +
      '<span class="cnt">' + (r.i + 1) + " / " + r.total + "</span></div>" +
      '<div class="chhead" style="justify-content:center;margin-bottom:2px"><div class="big" style="width:84px;height:84px;font-size:52px">' + q.char + "</div></div>" +
      '<p class="qtext">이 글자의 훈음은?</p>' +
      fb +
      (holding ? holdHtml("이 글자의 훈음을 고르는 문제예요.") : '<div class="opts' + (r.answered ? " graded" : "") + '">' + opts + "</div>") +
      '<div class="qfoot">' + (r.answered ? '<button class="btn primary lg grow" data-act="reviewnext">' +
        (r.i + 1 >= r.total ? "결과 보기" : "다음 글자") + "</button>" : "") + "</div>" +
      '</div>';
    window.scrollTo(0, 0);
  }

  function renderReviewResult() {
    var r = ui.review;
    var pct = r.total ? Math.round((r.right / r.total) * 100) : 0;
    var wrong = r.wrong.length ? r.wrong.join(" · ") : "없음";
    app.innerHTML = topbar(r.kind === "final" ? "🎯 마무리 결과" : "🔁 복습 결과", { back: false }) +
      '<div class="shell quizbox"><div class="arena gresult">' +
      '<div class="big">' + r.right + " / " + r.total + "</div>" +
      "<p>" + (pct === 100 ? "전부 맞혔어요!" : "오늘 복습 끝") + "</p>" +
      '<p class="tiny muted">다시 볼 글자: ' + esc(wrong) + "</p>" +
      '<div class="row"><button class="btn primary" data-act="reviewdone">확인</button></div></div></div>';
    window.scrollTo(0, 0);
  }

  function advanceReviewQuestion() {
    var r = ui.review;
    if (!r) return;
    clearQuizAuto();
    r.i++;
    if (r.i >= r.total) {
      /* 2026-12-07 #34370 — 마무리 오답 테스트는 다 맞을 때까지. 틀린 글자는 원래 문제로 다시 낸다(쌍둥이 없음) */
      if (r.kind === "final" && r.wrong.length) {
        var again = [];
        r.wrong.forEach(function (c) {
          var found = null;
          r.chars.forEach(function (x) { if (!found && x.c === c) found = x; });
          again.push(found || { c: c, n: 1, level: 0 });
        });
        r.round = (r.round || 1) + 1;
        r.chars = again;
        r.total = again.length;
        r.i = 0;
        r.right = 0;
        r.wrong = [];
        r.q = null;
        toast("틀린 " + again.length + "글자를 다시 봅니다 · 다 맞을 때까지 이어져요");
        renderReviewQuiz();
        return;
      }
      r.phase = "done"; renderReviewResult(); return;
    }
    reviewQuestionNow();
    renderReviewQuiz();
  }

  function finishReviewScreen() {
    var r = ui.review;
    if (!r) return;
    var kind = r.kind, after = r.after;
    ui.review = null;
    if (kind === "start") {
      S.markStartDone();
      toast("누적 오답 복습 완료 · 학습으로 들어갑니다", "ok");
      render();
      return;
    }
    S.markFinalDone();
    if (after) { after(); return; }
    render();
  }

  /* ---------- 라우터 ---------- */
  function queryObj(s) {
    var out = {};
    (s || "").split("&").forEach(function (kv) {
      if (!kv) return;
      var i = kv.indexOf("=");
      var k = i < 0 ? kv : kv.slice(0, i), v = i < 0 ? "" : kv.slice(i + 1);
      out[decodeURIComponent(k)] = decodeURIComponent(v);
    });
    return out;
  }
  /* 게임에 넘길 글자 목록 — `?c=足` 이면 그 지도에서 뻗은 글자 전부(2026-12-07 학습 동선). */
  function mapChars(c) {
    if (!c || !C.entry(c)) return null;
    var out = [c];
    C.hubChildren(c, "all").forEach(function (k) { if (out.indexOf(k.c) < 0) out.push(k.c); });
    return out;
  }
  /* ---------- 🎮 게임 단원 — 2026-12-24 사용자 지시 ----------
     "게임을 하면 배운(방금 학습한) 단원의 문제가 나와야 되는데 다른 단원의 게임 문제가 나온다.
      배운 단원의 문제들 안에서 게임 문제를 만들어야 된다."
     → 게임 문제는 지금 배운 주제(단원) 안에서만 만든다.
       · 글자 상세의 「방금 본 N글자로」 버튼(?c=) → 그 글자 지도에서 뻗은 글자
       · 게임 목록·쉼과 게임(?th= 또는 기본값) → 마지막으로 배운 주제(lastTheme), 없으면 다음에 배울 글자의 주제 */
  function themeUnitChars(th) {
    if (!th || !TAX.theme(th)) return [];
    return TAX.list({ theme: th, cap: "all", track: "", sub: "all", group: "", show2: true, pins: {}, kind: "basic" })
      .map(function (r) { return r.c; });
  }
  function currentThemeId() {
    var s = S.settings();
    return (s.lastTheme && TAX.theme(s.lastTheme)) ? s.lastTheme : "";
  }
  function nextThemeId() {
    var list = TAX.list(taxOpts({ cap: "all", theme: "all", show2: false }));
    var next = null;
    for (var i = 0; i < list.length; i++) { if (!S.isLearned(list[i].c)) { next = list[i]; break; } }
    if (!next && list.length) next = list[0];
    if (next && next.th && TAX.theme(next.th)) return next.th;
    var ths = TAX.themes();
    return ths.length ? ths[0].id : "";
  }
  function noteTheme(th) {
    if (!th || !TAX.theme(th)) return;
    if (S.settings().lastTheme !== th) S.settings({ lastTheme: th });
  }
  function themeGameUnit(th) {
    th = th || currentThemeId() || nextThemeId();
    var t = TAX.theme(th);
    return { kind: "theme", id: th, label: t ? t.label : "", chars: themeUnitChars(th) };
  }
  function gameUnitFrom(query) {
    query = query || {};
    if (query.c) {
      var cs = mapChars(query.c);
      if (!cs) return null;
      var e = C.entry(query.c), row = TAX.entry(query.c);
      if (row && TAX.theme(row.th)) noteTheme(row.th);
      return { kind: "map", id: query.c, label: (e ? e.c : query.c) + " 지도", chars: cs };
    }
    if (query.th) {
      if (!TAX.theme(query.th)) return null;
      noteTheme(query.th);
      return themeGameUnit(query.th);
    }
    return themeGameUnit("");
  }
  /* 그 단원에서 열 수 있는 게임 — 자료가 없으면 카드를 내지 않는다(다른 단원으로 채우지 않는다) */
  function gameUnitInfo(u) {
    if (!u || !u.chars || !u.chars.length) return { combo: false, match: false, words: 0 };
    var nWords = C.matchDeck(1, u.chars).length;
    return { combo: !!C.comboGameRound(1, { chars: u.chars }), match: nWords >= 2, words: nWords };
  }
  /* ---------- 🧪 처음 온 학생 체험 등록 (2026-12-09 — 전 과목 체험학습 연계)
     한자끝판왕은 원래 이름을 받지 않았다. 서랍·홈 아래 `🧪 체험 등록`을 누르면
     이름·학교 한 칸 + ①②번호(학생→엄마)를 받아 수학 앱과 같은 서버(trial_login)에 등록한다.
     등록되면 선생님 화면 체험 목록·[등록]에 학교·과목(한자)까지 채워져 뜨고,
     이미 다른 과목에서 체험한 학생이면 같은 기록에 '한자'만 더해진다. */
  var trStu = "", trMom = "";
  function trSchoolName() {
    var el = document.getElementById("trSchool");
    if (!el) return "";
    return String(el.value || "").replace(/\s+/g, "")
      .replace(/(초등학교|중학교|고등학교)$/, function (m) { return m.charAt(0); }).slice(0, 20);
  }
  function trPaint() {
    var name = document.getElementById("trName");
    var done = document.getElementById("tpDone"), num = document.getElementById("tpDoneNum");
    var step = document.getElementById("tpStep"), go = document.getElementById("trGo");
    var stage2 = !!trStu;
    if (done) done.hidden = !stage2;
    if (num) num.textContent = stage2 ? ("010-" + trStu.slice(0, 4) + "-" + trStu.slice(4)) : "";
    if (step) { step.textContent = stage2 ? "② 엄마" : "① 학생"; step.className = "tp-step" + (stage2 ? " mom" : ""); }
    var numEl = document.getElementById("trNum");
    if (numEl && numEl.setAttribute) {
      var narrow = false;
      try { narrow = Number(numEl.clientWidth || 0) > 0 && Number(numEl.clientWidth) < 180; } catch (e) { narrow = false; }
      numEl.setAttribute("placeholder", stage2
        ? (narrow ? "엄마 번호 8자리" : "엄마(보호자) 번호 뒤 8자리")
        : (narrow ? "본인 번호 8자리" : "학생 본인 번호 뒤 8자리"));
    }
    var nm = name ? String(name.value || "").trim() : "";
    if (go) go.disabled = !(nm && /^\d{8}$/.test(trStu) && /^\d{8}$/.test(trMom));
  }
  function viewTrial() {
    var set = S.settings();
    app.innerHTML = topbar("체험 등록", { back: true }) +
      '<div class="shell">' +
      '<div class="card pad trialcard">' +
      '<div class="trial-h"><b>처음 오셨나요?</b><span>이름·학교를 쓰고, 번호를 차례로 입력하세요</span></div>' +
      '<input class="input tname" id="trName" type="text" maxlength="20" autocomplete="off" placeholder="이름 (예: 김민준)" value="' + esc(set.name || "") + '">' +
      '<input class="input tschool" id="trSchool" type="text" maxlength="20" autocomplete="off" placeholder="학교 (예: 부흥중)" value="' + esc(set.school || "") + '">' +
      '<div class="tp-done" id="tpDone" hidden><span class="tp-tag">학생 <b id="tpDoneNum">010-0000-0000</b></span>' +
      '<button class="tp-edit" id="tpEdit" type="button">수정</button></div>' +
      '<div class="trial-ph"><span class="tp-step" id="tpStep">① 학생</span><span class="tp-fix">010</span>' +
      '<span class="tp-dash">-</span>' +
      '<input class="input tp8" id="trNum" inputmode="numeric" maxlength="8" autocomplete="off" placeholder="본인 번호 뒤 8자리"></div>' +
      '<button class="btn primary block" id="trGo" type="button" disabled>체험 등록하기</button>' +
      '<p class="trial-note">선생님이 <b>정식 학생으로 등록</b>해 주시면 그때부터 학원 기록으로 이어집니다. 지금 배운 기록은 이 기기에 저장돼요.</p>' +
      '</div></div>';
    var el = document.getElementById("trNum"), go = document.getElementById("trGo"), edit = document.getElementById("tpEdit");
    /* 숫자 칸을 누를 때만 숫자판이 올라온다 — 평소에는 화면을 가리지 않는다(2026-12-16 세븐 파스텔). */
    if (el && window.Seven && window.Seven.attachNumPad) window.Seven.attachNumPad(el, { title: "번호 뒤 8자리" });
    if (el) el.addEventListener("input", function () {
      var v = String(el.value || "").replace(/\D/g, "").slice(0, 8);
      if (el.value !== v) el.value = v;
      if (!trStu) { if (v.length === 8) { trStu = v; trMom = ""; el.value = ""; trPaint(); return; } }
      else { trMom = (v.length === 8) ? v : ""; }
      trPaint();
    });
    if (edit) edit.addEventListener("click", function () { trStu = ""; trMom = ""; if (el) { el.value = ""; el.focus(); } trPaint(); });
    var nm = document.getElementById("trName");
    if (nm) nm.addEventListener("input", trPaint);
    var sc = document.getElementById("trSchool");
    if (sc) sc.addEventListener("blur", function () { var v = trSchoolName(); if (v !== sc.value) sc.value = v; });
    if (go) go.addEventListener("click", function () {
      var n = nm ? String(nm.value || "").trim() : "";
      var school = trSchoolName();
      if (!n) { toast("이름을 적어 주세요.", "no"); if (nm) nm.focus(); return; }
      if (!school) { toast("학교 이름을 적어 주세요. (예: 부흥중)", "no"); if (sc) sc.focus(); return; }
      if (!/^\d{8}$/.test(trStu) || !/^\d{8}$/.test(trMom)) { toast("학생·엄마 번호를 모두 넣어 주세요.", "no"); return; }
      go.disabled = true; go.textContent = "등록 중…";
      function after(res) {
        if (res && res.ok) {
          trStu = ""; trMom = "";
          toast("체험 등록 완료 — 선생님 화면에 떴어요!", "ok");
          location.hash = "#/";
          return;
        }
        if (res && res.need_confirm) { S.trialLogin(n, trStu, true, trMom, { school: school, subject: "한자" }).then(after, function () { go.disabled = false; go.textContent = "체험 등록하기"; toast("등록하지 못했습니다.", "no"); }); return; }
        go.disabled = false; go.textContent = "체험 등록하기";
        toast((res && res.message) || "체험 등록을 하지 못했습니다.", "no");
      }
      S.trialLogin(n, trStu, true, trMom, { school: school, subject: "한자" }).then(after, function () {
        go.disabled = false; go.textContent = "체험 등록하기"; toast("등록하지 못했습니다.", "no");
      });
    });
    trPaint();
  }

  /* 화면마다 연한 파스텔 한 톤 — body[data-tone] (assets/seven.css · js/seven.js TONES)
     한 화면은 한 색만. 강조가 필요한 곳(포인트·정답·오답)만 다른 색을 쓴다. */
  var TONE_BY_ROUTE = {
    "": "blueberry", learn: "sky", tax: "sky", kid: "yellow", char: "lavender", sound: "pink",
    quiz: "blueberry", games: "yellow", game: "yellow", stories: "sage",
    dict: "sky", review: "rose", trial: "green", pins: "lavender", print: ""
  };
  function applyTone(name, sub) {
    var t = Object.prototype.hasOwnProperty.call(TONE_BY_ROUTE, name) ? TONE_BY_ROUTE[name] : "blueberry";
    if (name === "quiz") t = sub === "words" ? "green" : (sub === "context" ? "orange" : "blueberry");
    if (t) document.body.setAttribute("data-tone", t);
    else document.body.removeAttribute("data-tone");
    /* 2026-12-16 원장님 #86175·#86180 — 게임 화면에만 '3D 파스텔 놀이터' 스킨(assets/game3d.css)을 입힌다.
       다른 화면(글자·학습·복습)은 세븐 파스텔 그대로 — 이 클래스 하나로 범위가 갈린다. */
    try { document.body.classList.toggle("g3d-game", name === "game" || name === "games"); } catch (e) {}
  }

  function route() {
    clearQuizAuto();
    try { document.body.classList.remove("cg-home"); } catch (e) { }
    /* 누적오답 화면은 해시 없이 그 자리에 그리는 화면 — 다른 곳으로 이동하면 깨끗이 닫는다 */
    ui.review = null;
    if (ui.stopGame) { try { ui.stopGame(); } catch (e) { } ui.stopGame = null; }
    var h = (location.hash || "#/").replace(/^#\/?/, "");
    var qs = "";
    var qi = h.indexOf("?");
    if (qi >= 0) { qs = h.slice(qi + 1); h = h.slice(0, qi); }
    var query = queryObj(qs);
    var p = h.split("/").filter(Boolean);
    applyTone(p[0] || "", p[1] || "");
    if (!p.length) return viewHome();
    switch (p[0]) {
      case "learn": return viewLearn();
      /* 3대 분류(자연·인간·생활) 화면 — 미니앱 홈에서도 드릴다운하지만,
         주제·기본/확장·달력 순서·급수 연하게 보기를 한 번에 보는 자리로 남겨 둔다(2026-12-16). */
      case "tax": return viewDeep();
      case "kid": return viewKid();
      case "pins": return viewPins();
      case "trial": return viewTrial();
      case "print": return viewPrint();
      case "char": return viewChar(decodeURIComponent(p[1] || ""));
      case "quiz":
        if (p[1] === "combo") return viewCombo();
        if (p[1] === "words") return viewWords();
        if (p[1] === "context") return viewCtx();
        return viewHome();
      case "games": return viewGames();
      case "game":
        if (p[1] === "combo") return viewGameCombo(query);
        if (p[1] === "match") return viewGameMatch(query);
        return viewGames();
      case "stories": return viewStories();
      case "dict": return viewDict(p[1] || "like", p[2] ? decodeURIComponent(p[2]) : "");
      case "sound": return viewSound(decodeURIComponent(p[1] || ""));
      case "review": return viewReview();
      default: return viewHome();
    }
  }

  /* ---------- 이벤트 ---------- */
  document.addEventListener("click", function (e) {
    var el = e.target.closest("[data-act]");
    if (!el) return;
    var act = el.getAttribute("data-act");
    var q = ui.quiz;
    switch (act) {
      case "none": break;
      case "speak": {
        /* 🔊 는 한자어 행을 펼치거나 접는 클릭과 겹치면 안 된다 → 전파를 반드시 끊는다. */
        e.stopPropagation();
        speak(el.getAttribute("data-lang"), el.getAttribute("data-text"), el);
        break;
      }
      case "back":
        if (history.length > 1) history.back(); else location.hash = "#/";
        break;
      case "home": location.hash = "#/"; break;
      case "goto": closeDrawer(); location.hash = el.getAttribute("data-go"); break;
      /* ---- 2026-12-08 3대 분류 화면 ---- */
      case "drawer": openDrawer(); break;
      /* ---- 2026-12-12 미니 홈 ---- */
      case "more": openMore(); break;
      case "qmore": openQMore(); break;
      case "mini-track": miniGo("track"); break;
      case "mini-themes": miniGo("themes"); break;
      case "mini-chars": miniGo("themes"); break;
      case "mini-theme": noteTheme(el.getAttribute("data-th") || ""); miniGo("chars", el.getAttribute("data-th") || ""); break;
      case "mini-back": {
        var mh = miniState();
        if (mh.lv === "chars") miniGo("themes");
        else miniGo("");
        break;
      }
      case "dclose": closeDrawer(); break;
      case "help": openHelp(); break;
      case "hand": openHand(); break;
      case "hclose": closeHand(); break;
      case "handpick":
        S.bumpHand ? S.bumpHand(el.getAttribute("data-v")) : null;
        closeHand();
        toast("선생님께 손을 들었어요. 잠시만 기다려 주세요", "ok");
        break;
      case "track":
        S.settings({ track: el.getAttribute("data-v") });
        closeDrawer();
        /* 주제별 글자(#/tax)·초등 그림 글자(#/kid) 화면에서는 그 자리에서 다시 그린다 */
        if (location.hash === "#/tax" || location.hash === "#/kid") render();
        else if (location.hash !== "#/" && location.hash !== "") location.hash = "#/";
        else render();
        break;
      case "group": S.settings({ group: el.getAttribute("data-v") }); render({ keepScroll: true }); break;
      case "sub": S.settings({ sub: el.getAttribute("data-v") }); render({ keepScroll: true }); break;
      case "show2":
        S.settings({ show2: !S.settings().show2 });
        closeDrawer();
        render({ keepScroll: true });
        toast(S.settings().show2 ? "2급 글자를 만들었어요" : "2급 글자를 담아 두었어요");
        break;
      case "pin": {
        var pins = Object.assign({}, S.settings().pins || {});
        var pc = el.getAttribute("data-c");
        if (pins[pc]) delete pins[pc]; else pins[pc] = 1;
        S.settings({ pins: pins });
        render({ keepScroll: true });
        toast(pins[pc] ? pc + " 를 항상 보이게 했어요" : pc + " 핀을 풀었어요");
        break;
      }
      case "font":
        S.settings({ font: el.getAttribute("data-v") });
        applyFont();
        closeDrawer();
        toast(S.settings().font === "gothic" ? "고딕 글씨로 바꿨어요" : "명조(붓글씨)로 바꿨어요");
        break;
      case "wmap":
        ui.wsel = ui.wsel === el.getAttribute("data-w") ? null : el.getAttribute("data-w");
        render({ keepScroll: true });
        break;
      case "wclose": ui.wsel = null; render({ keepScroll: true }); break;
      case "doprint": try { window.print(); } catch (err) { } break;
      case "grade":
        S.settings({ cap: el.getAttribute("data-v") === "all" ? "all" : Number(el.getAttribute("data-v")) });
        render({ keepScroll: true }); break;
      case "gradecycle": {
        var caps = ["all", 8, 7, 6, 5, 4, 3, 2];
        var cur = String(capValue());
        var i = caps.map(String).indexOf(cur);
        S.settings({ cap: caps[(i + 1) % caps.length] });
        render({ keepScroll: true });
        toast("급수 상한: " + capLabel());
        break;
      }
      /* 🔁 누적오답 — 시작 복습 · 마무리 테스트 · 학년 설정 (2026-12-06) */
      case "reviewstart": startReviewScreen("start", null); break;
      case "reviewbegin":
        if (ui.review && ui.review.phase === "intro") {
          ui.review.phase = "quiz";
          reviewQuestionNow();
          renderReviewScreen();
        }
        break;
      case "reviewskip": {
        var rv = ui.review;
        if (!rv) break;
        var rk = rv.kind, rafter = rv.after;
        ui.review = null;
        if (rk === "start") {
          S.markStartDone();
          toast("오늘 누적 오답은 건너뛰었어요. 내일 다시 안내할게요.");
          render();
        } else {
          S.markFinalDone();
          if (rafter) rafter(); else render();
        }
        break;
      }
      case "reviewopt": {
        var rr = ui.review;
        if (!rr || rr.phase !== "quiz" || !rr.q || rr.answered) break;
        var ri = Number(el.getAttribute("data-i"));
        rr.answered = true;
        rr.pick = ri;
        var rok = ri === rr.q.answer;
        var rch = rr.q.char;
        if (rok) {
          rr.right++;
          if (rr.kind === "start") S.record(rch, true);   /* 맞히면 1·3·7·14 다음 단계 */
        } else {
          rr.wrong.push(rch);
          explainOpen("review|" + rr.kind + "|" + rr.i + "|" + rch);
          /* 누적오답(복습)에서 틀림 — 그 회차는 통과로 치지 않고 다음 주(+7일)에 한 번 더 */
          S.record(rch, false, { review: true });
        }
        renderReviewQuiz();
        markAnswer(rok, ".opt");
        var ridx = rr.i;
        armQuizAuto(rok ? QUIZ_AUTO_OK_MS : QUIZ_AUTO_EXPLAIN_MS,
          rr.i + 1 >= rr.total ? "결과로" : "다음 글자로",
          function () {
            if (ui.review !== rr || rr.i !== ridx || !rr.answered) return;
            advanceReviewQuestion();
          });
        break;
      }
      case "reviewnext": advanceReviewQuestion(); break;
      case "reviewdone": finishReviewScreen(); break;
      case "sgrade":
        S.settings({ grade: el.getAttribute("data-v") || "" });
        render({ keepScroll: true });
        toast("누적오답 학기: " + C.stageName(S.settings().grade, S.settings().semester));
        break;
      case "ssemester":
        S.settings({ semester: el.getAttribute("data-v") || "" });
        render({ keepScroll: true });
        toast("누적오답 학기: " + C.stageName(S.settings().grade, S.settings().semester));
        break;
      case "carry":
        S.settings({ carryGrade: !S.settings().carryGrade });
        render({ keepScroll: true });
        toast("이전 학기 오답 이어 풀기: " + (S.settings().carryGrade ? "켜짐" : "꺼짐"));
        break;
      case "gradepick":
        window.scrollTo({ top: 0, behavior: "smooth" }); break;
      case "kind": S.settings({ kind: el.getAttribute("data-v") }); render({ keepScroll: true }); break;
      case "theme": S.settings({ theme: el.getAttribute("data-v") }); if (el.getAttribute("data-v") !== "all") noteTheme(el.getAttribute("data-v")); render({ keepScroll: true }); break;
      case "char": ui.branch = null; ui.mapPage = 0; location.hash = "#/char/" + encodeURIComponent(el.getAttribute("data-c")); break;
      case "sound": ui.branch = null; location.hash = "#/sound/" + encodeURIComponent(el.getAttribute("data-c")); break;
      case "branch": {
        var bc = el.getAttribute("data-c");
        if (!isRevealed(bc)) { ui.reveal[bc] = true; render({ keepScroll: true }); break; }
        ui.branch = ui.branch === bc ? null : bc;
        render({ keepScroll: true });
        if (ui.branch) setTimeout(function () {
          var p = document.querySelector(".panel");
          if (p) p.scrollIntoView({ block: "center", behavior: "smooth" });
        }, 30);
        break;
      }
      case "center":
        if (!ui.showHun) { ui.reveal[el.getAttribute("data-c")] = true; render({ keepScroll: true }); }
        break;
      case "hunall":
        ui.showHun = !ui.showHun;
        render({ keepScroll: true });
        break;
      case "closepanel": ui.branch = null; render({ keepScroll: true }); break;
      case "packcell": ui.packPick = el.getAttribute("data-c"); render({ keepScroll: true }); break;
      case "wordopen": {
        var hw = el.getAttribute("data-h");
        if (ui.wordAll) { ui.wordAll = false; ui.wordOpen = {}; }
        ui.wordOpen[hw] = !ui.wordOpen[hw];
        render({ keepScroll: true });
        break;
      }
      case "wordall":
        ui.wordAll = !ui.wordAll;
        ui.wordOpen = {};
        render({ keepScroll: true });
        break;
      case "maprole": ui.mapRole = el.getAttribute("data-v"); ui.mapPage = 0; render({ keepScroll: true }); break;
      case "mappage": {
        var d = Number(el.getAttribute("data-v")) || 0;
        ui.mapPage = Math.max(0, (ui.mapPage || 0) + d);
        render({ keepScroll: true });
        break;
      }
      case "learn":
        S.learn(el.getAttribute("data-c"));
        toast("익혔어요! 복습 일정에 넣었습니다", "ok");
        render({ keepScroll: true });
        break;
      case "comboopt": {
        if (!q || q.answered) break;
        var idx = Number(el.getAttribute("data-i"));
        q.answered = true; q.pick = idx;
        var ok = idx === q.q.answer;
        if (ok) q.right++; else q.wrong.push(q.q.char);
        if (!ok) explainOpen("combo|" + q.i + "|" + q.q.char);   /* 틀린 문제의 해설을 읽기 시작 */
        S.record(q.q.char, ok);
        render({ keepScroll: true });
        markAnswer(ok, ".opt");
        /* 정답은 짧게, 오답 해설은 길게 보여 준 뒤 다음 문제로 (2026-12-06) */
        armQuizAuto(ok ? QUIZ_AUTO_OK_MS : QUIZ_AUTO_EXPLAIN_MS,
          q.i + 1 >= q.total ? "결과로" : "다음 문제로",
          function () { q.i++; nextComboQ(); nextView(); });
        break;
      }
      case "combonext": clearQuizAuto(); q.i++; nextComboQ(); nextView(); break;
      case "comboagain": startCombo(); render(); break;
      case "wordpick": {
        var cur = ui.quiz && ui.quiz.cur;
        if (!cur || cur.answered) break;
        cur.sel = el.getAttribute("data-h");
        render({ keepScroll: true });
        break;
      }
      case "worddrop": {
        var cur2 = ui.quiz && ui.quiz.cur;
        if (!cur2 || !cur2.sel || cur2.answered) break;
        var gi = Number(el.getAttribute("data-g"));
        var w = cur2.words.filter(function (x) { return x.hanja === cur2.sel; })[0];
        if (w && w.g === gi) {
          cur2.placed[w.hanja] = true;
          cur2.sel = null;
          cur2.lastWrong = null;
          if (Object.keys(cur2.placed).length === cur2.words.length) cur2.answered = true;
          if (cur2.answered) ui.quiz.right++;
          render({ keepScroll: true });
          if (cur2.answered) armQuizAuto(6000, q.i + 1 >= q.total ? "결과로" : "다음 단원으로",
            function () { q.i++; nextWordsQ(); nextView(); });
        } else {
          cur2.mistakes++;
          cur2.lastWrong = cur2.sel;
          cur2.sel = null;
          S.record(cur2.char, false);
          render({ keepScroll: true });
          toast("다른 뜻 칸이에요. 한자어의 낱자 뜻을 떠올려 보세요", "no");
        }
        break;
      }
      case "wordsnext": clearQuizAuto(); q.i++; nextWordsQ(); nextView(); break;
      case "wordsagain": startWords(); render(); break;
      case "ctxopt": {
        if (!q || q.answered) break;
        var ci = Number(el.getAttribute("data-i"));
        q.answered = true; q.pick = ci;
        var cok = ci === q.q.answer;
        if (cok) q.right++; else explainOpen("ctx|" + q.i + "|" + q.q.options[q.q.answer].h);
        render({ keepScroll: true });
        markAnswer(cok, ".ctxopt");
        /* 정답은 짧게, 오답 해설은 길게 보여 준 뒤 다음 문제로 (2026-12-06) */
        armQuizAuto(cok ? QUIZ_AUTO_OK_MS : QUIZ_AUTO_EXPLAIN_MS,
          q.i + 1 >= q.total ? "결과로" : "다음 문제로",
          function () { q.i++; nextCtxQ(); nextView(); });
        break;
      }
      case "showpart":
      case "showparts":
        if (q) { q.showParts = !q.showParts; render({ keepScroll: true }); }
        break;
      case "ctxnext": clearQuizAuto(); q.i++; nextCtxQ(); nextView(); break;
      case "ctxagain": startCtx(); render(); break;
      case "reset":
        if (window.confirm("학습 기록을 모두 지울까요? 되돌릴 수 없어요.")) { S.reset(); toast("기록을 지웠어요"); render(); }
        break;
    }
  });

  /* div 로 만든 클릭 카드(.wcard)는 키보드 Enter·Space 로도 열리게 한다. */
  document.addEventListener("keydown", function (e) {
    if (e.key !== "Enter" && e.key !== " " && e.key !== "Spacebar") return;
    var el = e.target && e.target.closest ? e.target.closest('[data-act][role="button"]') : null;
    if (!el) return;
    e.preventDefault();
    el.click();
  });

  window.addEventListener("hashchange", function () { ui.branch = null; ui.mapRole = "all"; ui.mapPage = 0; ui.reveal = {}; ui.wordOpen = {}; ui.wordAll = false; ui.wsel = null; closeDrawer(); route(); });
  window.__hanjaUI = ui;   // 검사 도구가 현재 문제·화면 상태를 읽는 통로(앱 동작에는 쓰지 않음)
  window.__hanjaHold = function () { return { key: hold.key, active: holdActive() }; };
  window.__hanjaExplainLog = function () { return exLog.slice(); };
  window.__hanjaExplainOpen = explainOpen;
  window.__hanjaExplainClose = explainClose;
  window.__hanjaRender = render;
  window.__hanjaApplyFont = applyFont;
  applyFont();
  if (!location.hash) location.hash = "#/";
  route();
})();
