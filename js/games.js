/* 한자끝판왕 · 미니 게임 2종
   1) 부수 합체 게임 — 목표 한자의 부품을 순서 상관없이 골라 합체한다.
   2) 한자어 짝짓기 — 한자어와 뜻을 짝지어 없앤다(0.1초 감각 훈련).
   두 게임 모두 타이머·점수를 스스로 관리하고, 화면을 떠날 때 stop()으로 정리한다. */
(function (global) {
  var C = global.HanjaCore, S = global.HanjaStore;

  function pick(arr) { return arr[Math.floor(Math.random() * arr.length)]; }
  function esc(s) { return String(s == null ? "" : s).replace(/[&<>"]/g, function (c) { return ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" })[c]; }); }
  /* 🎮 3D 파스텔 연출 (2026-12-16 원장님 #86175·#86180) — 파티클·점수 팝업은 js/gamefx.js 가 맡는다.
     화면이 없거나 연출이 막혀 있으면 gamefx 쪽에서 조용히 넘어간다(게임 진행에는 영향 없음). */
  function fx(how) {
    var F = global.GameFX;
    if (!F || !F[how]) return;
    try { F[how].apply(F, Array.prototype.slice.call(arguments, 1)); } catch (e) { }
  }

  /* ---------------- 부수 합체 게임 ---------------- */
  function combo(root, opts) {
    opts = opts || {};
    var duration = opts.duration || 60;
    var st = { score: 0, combo: 0, bestCombo: 0, round: 0, left: duration, slots: [], data: null, done: false, solved: [], lastOk: null, lock: false };
    var timer = null, nextTimer = null;

    function newRound() {
      st.data = C.comboGameRound(Date.now() % 100000 + st.round * 131, { chars: opts.chars });
      st.slots = [];
      st.lastOk = null;
      st.round++;
      paint();
    }
    function head() {
      return '<div class="gtop">' +
        '<span class="pill">⏱ <b id="gcTime">' + st.left + '</b>초</span>' +
        '<span class="sc">점수 <b id="gcScore">' + st.score + '</b></span>' +
        '<span class="sc" style="margin-left:10px">콤보 <b id="gcCombo">' + st.combo + '</b></span>' +
        '</div>';
    }
    function paint() {
      var d = st.data;
      root.__st = st;
      root.__tiles = d ? d.tiles : [];
      if (!d) { root.innerHTML = '<div class="empty">게임 자료를 불러오지 못했어요.</div>'; return; }
      /* 2026-12-07 원장님 지시(#34466·#34506·#34517) —
         `[ ? ] + [ ? ] = [ 완성 ]` 한 줄 수식. "· 부품 2개" 같은 안내는 지웠다(칸 수로 이미 보인다). */
      var slots = "";
      for (var i = 0; i < d.need.length; i++) {
        var v = st.slots[i];
        slots += '<div class="slot ' + (v ? "filled" : "empty") + '">' + (v || "?") + "</div>";
        if (i < d.need.length - 1) slots += '<span class="eq">+</span>';
      }
      var solved = st.lastOk === true;
      var result = '<span class="eq">=</span><div class="slot result' + (solved ? " done" : "") + '">' + (solved ? esc(d.target) : "?") + "</div>";
      var tiles = d.tiles.map(function (t, i) {
        var used = st.slots.indexOf(t.c) >= 0 && st.usedTiles && st.usedTiles.indexOf(i) >= 0;
        return '<button class="tile' + (used ? " used" : "") + '" data-tile="' + i + '">' + esc(t.c) + "</button>";
      }).join("");
      root.innerHTML = head() +
        '<div class="arena">' +
        '<div class="target"><div class="lab">이 글자를 만드세요</div>' +
        '<div class="hz"><em>' + esc(d.hun + " " + d.eum) + "</em></div></div>" +
        '<div class="eqline">' + slots + result + "</div>" +
        '<div class="tiles">' + tiles + "</div>" +
        '<div class="combo' + (st.lastOk === false ? " no" : (st.lastOk === true ? " ok" : "")) + '" id="gcMsg">' + (st.lastOk === false
          ? "❌ " + esc(d.formula) + " = " + esc(d.target) + "(" + esc(d.hun + " " + d.eum) + ")"
          : (st.combo >= 2 ? "🔥 " + st.combo + "콤보!" : "")) + "</div>" +
        '<div class="row" style="justify-content:center;margin-top:8px">' +
        '<button class="btn sm" data-gact="clear">지우기</button>' +
        '<button class="btn sm soft" data-gact="skip">건너뛰기</button></div>' +
        "</div>";
      st.usedTiles = st.usedTiles || [];
    }

    function addTile(i) {
      var d = st.data;
      if (!d || st.done || st.lock) return;
      if (st.slots.length >= d.need.length) return;
      var ch = d.tiles[i].c;
      st.slots.push(ch);
      st.usedTiles.push(i);
      paint();
      if (st.slots.length === d.need.length) setTimeout(check, 160);
    }
    function check() {
      var d = st.data;
      var a = st.slots.slice().sort().join(""), b = d.need.slice().sort().join("");
      if (a === b) {
        var gain = 10 + st.combo * 2;
        st.score += gain;
        st.combo++;
        st.bestCombo = Math.max(st.bestCombo, st.combo);
        st.solved.push(d.target);
        st.lastOk = true;
        try { S.learn(d.target); } catch (e) { }
        updateHud();
        paint();
        /* 연출은 paint 뒤에 — 점수 칩(#gcScore)이 새로 그려진 다음에 붙어야 튐 표시가 보인다 */
        fx('ok', gain, st.combo);
        /* 합쳐진 완성 글자를 눈에 담을 시간 — 2초 이상 머문다(원장님 지시 "체류 시간 2초 이상"). */
        st.lock = true;
        nextTimer = setTimeout(function () {
          st.lock = false; st.lastOk = null; st.usedTiles = []; newRound();
        }, 2400);
      } else {
        st.combo = 0;
        st.lastOk = false;
        updateHud();
        paint();
        fx('no');
        /* 정답을 읽을 시간을 주고 다음 문제로 */
        st.lock = true;
        setTimeout(function () {
          st.lock = false; st.lastOk = null; st.slots = []; st.usedTiles = []; paint();
        }, 2400);
      }
    }
    function updateHud() {
      var s = root.querySelector("#gcScore"), c = root.querySelector("#gcCombo");
      if (s) s.textContent = st.score;
      if (c) c.textContent = st.combo;
    }
    function tick() {
      if (st.done) return;
      st.left--;
      var t = root.querySelector("#gcTime");
      if (t) t.textContent = st.left;
      if (st.left <= 0) finish();
    }
    function finish() {
      st.done = true;
      clearInterval(timer);
      fx('result', st.score, false);
      root.innerHTML = '<div class="arena gresult">' +
        '<div class="big">' + st.score + "점</div>" +
        "<p>" + st.round + "문제 중 " + st.solved.length + "개 합체 · 최고 " + st.bestCombo + "콤보</p>" +
        (st.solved.length ? '<p class="tiny muted">합체한 글자: ' + st.solved.join(" · ") + "</p>" : "") +
        '<div class="row"><button class="btn primary" data-gact="again">다시 하기</button>' +
        '<button class="btn" data-gact="leave">그만하기</button></div></div>';
      if (opts.onFinish) opts.onFinish(st);
    }
    function reset() {
      clearInterval(timer); clearTimeout(nextTimer);
      st = { score: 0, combo: 0, bestCombo: 0, round: 0, left: duration, slots: [], data: null, done: false, solved: [], usedTiles: [], lastOk: null, lock: false };
      newRound();
      timer = setInterval(tick, 1000);
    }

    root.onclick = function (e) {
      var t = e.target.closest("[data-tile]");
      if (t) { addTile(Number(t.getAttribute("data-tile"))); return; }
      var b = e.target.closest("[data-gact]");
      if (!b) return;
      var act = b.getAttribute("data-gact");
      if (act === "clear") { if (st.lock) return; st.slots = []; st.usedTiles = []; paint(); }
      else if (act === "skip") { st.usedTiles = []; st.combo = 0; newRound(); }
      else if (act === "again") reset();
      else if (act === "leave") { if (opts.onLeave) opts.onLeave(); }
    };

    reset();
    return { stop: function () { clearInterval(timer); clearTimeout(nextTimer); } };
  }

  /* ---------------- 한자어 짝짓기 (2026-12-06 · 6쌍 줄긋기 다판 타임어택) ----------------
     왼쪽 한자어 6장 ↔ 오른쪽 뜻 6장. 차례로 누르면 두 카드 사이에 실제 초록 선(SVG)이 이어진다.
     · 판을 다 이으면 새 6쌍이 깔리고, 다음 판 시간은 그 6쌍의 글자 수로 새로 계산한다.
       (기본 9초 + 글자당 0.15초, 12~24초 · 시계 상한 30초)
     · 틀리면 빨간 흔들림 + 시간 1초·점수 5점 감점, 그 판은 계속(재시도 무제한).
     · 시간이 다 되면 그 자리에서 끝난다(끝낸 판 수 = 기록). 예전 시간 제한 없는 스톱워치를
       타임어택으로 바꿔 긴장감을 붙였다. */
  var MATCH_PENALTY_SCORE = 5, MATCH_PENALTY_MS = 1000, MATCH_CLEAR_BONUS = 20, MATCH_PAIR_SCORE = 10;

  function match(root, opts) {
    opts = opts || {};
    var per = Math.max(2, opts.pairs || (C.MATCH_TIME.perBoard || 6));
    var deck = C.matchDeck(Date.now() % 100000, opts.chars);
    var at = 0, prevKeys = {};
    var st = {
      left: [], right: [], links: [], linked: {}, sel: null,
      hit: 0, misses: 0, boards: 0, combo: 0, maxCombo: 0, score: 0,
      chars: 0, boardMs: 6000, leftMs: 6000, boardNo: 0,
      locked: false, flash: null, done: false, msg: ""
    };
    var tick = null, afterTimer = null;

    function drawBoard(no) {
      var picks = [], seen = {}, pass, k, w, key;
      for (pass = 0; pass < 2 && picks.length < per; pass++) {
        for (k = 0; k < deck.length && picks.length < per; k++) {
          w = deck[(at + k) % deck.length];
          key = w.hanja;
          if (seen[key]) continue;
          if (pass === 0 && prevKeys[key]) continue;
          seen[key] = 1;
          picks.push(w);
        }
      }
      at = (at + per) % deck.length;
      var keys = {};
      picks.forEach(function (p) { keys[p.hanja] = 1; });
      prevKeys = keys;
      var b = C.matchBoard(picks);
      var orderL = C.shuffle(picks.map(function (p, i) { return i; })), j;
      var orderR = C.shuffle(picks.map(function (p, i) { return i; }));
      for (var tries = 0; tries < 40 && orderR.length > 1; tries++) {
        var same = 0;
        for (j = 0; j < orderR.length; j++) if (orderR[j] === orderL[j]) same += 1;
        if (!same) break;
        orderR = C.shuffle(picks.map(function (p, i) { return i; }));
      }
      st.boardNo = (no || 0) + 1;
      st.left = orderL.map(function (pi) {
        return { pair: pi, hanja: picks[pi].hanja, read: picks[pi].read, mean: picks[pi].mean };
      });
      st.right = orderR.map(function (pi) {
        return { pair: pi, mean: picks[pi].mean };
      });
      st.chars = b.chars;
      st.boardMs = Math.round(Math.min(C.MATCH_TIME.cap, b.sec) * 1000);
      st.leftMs = st.boardMs;
      st.links = []; st.linked = {}; st.sel = null; st.locked = false; st.flash = null;
      st.msg = "";
    }

    function clockText() { return (Math.max(0, st.leftMs) / 1000).toFixed(1); }

    function paintClock() {
      var t = root.querySelector("#gmTime"), bar = root.querySelector("#gmBar"), wrap = root.querySelector("#gmWrap");
      var ratio = Math.max(0, Math.min(1, st.leftMs / Math.max(1000, st.boardMs)));
      if (t) { t.textContent = clockText(); t.className = "tm" + (ratio <= 0.35 ? " hot" : ""); }
      if (bar) bar.style.width = (ratio * 100).toFixed(1) + "%";
      if (wrap) wrap.className = "mzbar" + (ratio <= 0.35 ? " hot" : "");
    }

    function cardHtml(side, i) {
      var it = (side === "a" ? st.left : st.right)[i];
      var cls = "mm" + (side === "b" ? " ko" : "");
      if (it && st.linked[it.pair]) cls += " on";
      if (st.sel && st.sel.side === side && st.sel.i === i) cls += " pick";
      if (st.flash) {
        var slot = side === "a" ? st.flash.left : st.flash.right;
        if (slot === i) cls += st.flash.ok ? " hit" : " bad";
      }
      /* 왼쪽은 순수 한자만 — 한글 독음은 지운다(2026-12-07 원장님 #34541).
         한자만 보고 뜻을 찾아야 머리에 남는다. 오른쪽 뜻은 노안에 맞춰 크게. */
      var body = side === "a"
        ? '<span class="wc">' + esc(it ? it.hanja : "") + "</span>"
        : '<span class="wq">' + esc(it ? it.mean : "") + "</span>";
      return '<button class="' + cls + '" data-mm="' + side + '" data-mi="' + i + '"' +
        ((st.locked || (it && st.linked[it.pair])) ? " disabled" : "") + ">" + body + "</button>";
    }

    function paint() {
      root.__st2 = st;
      var l = "", r = "", i;
      for (i = 0; i < st.left.length; i++) l += cardHtml("a", i);
      for (i = 0; i < st.right.length; i++) r += cardHtml("b", i);
      root.innerHTML =
        '<div class="gtop"><span class="sc info">' + st.boardNo + '판 · ' + st.left.length + '쌍 ' + st.chars + '자 → ' + (st.boardMs / 1000).toFixed(1) + '초</span>' +
        '<span class="sc">점수 <b id="gmScore">' + st.score + '</b></span>' +
        '<span class="tm" id="gmTime">' + clockText() + '</span></div>' +
        '<div class="arena">' +
        '<div class="mzbar" id="gmWrap"><i id="gmBar"></i></div>' +
        '<div class="mzb" id="mzB"><svg class="mzl" aria-hidden="true"></svg>' +
        '<div class="mzc">' + l + '</div><div class="mzc">' + r + '</div></div>' +
        '<p class="mzmsg' + (st.flash ? " big" : "") + '">' + st.msg + '</p>' +
        '</div>';
      paintLines();
      paintClock();
    }

    /* 초록 선 — 왼쪽 카드 오른쪽 끝 → 오른쪽 카드 왼쪽 끝. 배치를 못 읽으면 자리 순서로 */
    function paintLines() {
      var host = root.querySelector("#mzB");
      if (!host) return 0;
      var svg = host.querySelector(".mzl");
      if (!svg) return 0;
      var hb = host.getBoundingClientRect ? host.getBoundingClientRect() : null;
      var w = (hb && hb.width) || host.offsetWidth || 0;
      var h = (hb && hb.height) || host.offsetHeight || 0;
      var out = "", n = 0;
      for (var i = 0; i < st.links.length; i++) {
        var lk = st.links[i];
        var le = host.querySelector('[data-mm="a"][data-mi="' + lk.l + '"]');
        var re = host.querySelector('[data-mm="b"][data-mi="' + lk.r + '"]');
        if (!le || !re) continue;
        var lb = le.getBoundingClientRect ? le.getBoundingClientRect() : null;
        var rb = re.getBoundingClientRect ? re.getBoundingClientRect() : null;
        var laid = !!(lb && rb && hb && w > 0 && (lb.right !== rb.right || lb.top !== rb.top || lb.left !== hb.left));
        var x1, y1, x2, y2;
        if (laid) {
          x1 = lb.right - hb.left; y1 = lb.top + lb.height / 2 - hb.top;
          x2 = rb.left - hb.left; y2 = rb.top + rb.height / 2 - hb.top;
        } else {
          x1 = w ? w * 0.30 : 60; x2 = w ? w * 0.36 : 74;
          y1 = ((lk.l + 0.5) / Math.max(1, st.left.length)) * (h || 240);
          y2 = ((lk.r + 0.5) / Math.max(1, st.right.length)) * (h || 240);
        }
        out += '<line class="mzl-line' + (i === st.links.length - 1 && st.flash && st.flash.ok ? " new" : "") + '"' +
          ' x1="' + x1.toFixed(1) + '" y1="' + y1.toFixed(1) + '" x2="' + x2.toFixed(1) + '" y2="' + y2.toFixed(1) + '"' +
          ' data-l="' + lk.l + '" data-r="' + lk.r + '" />';
        out += '<circle class="mzl-dot" cx="' + x1.toFixed(1) + '" cy="' + y1.toFixed(1) + '" r="3.2" />' +
          '<circle class="mzl-dot" cx="' + x2.toFixed(1) + '" cy="' + y2.toFixed(1) + '" r="3.2" />';
        n += 1;
      }
      svg.innerHTML = out;
      return n;
    }

    function tap(side, i) {
      if (st.done || st.locked) return;
      var it = (side === "a" ? st.left : st.right)[i];
      if (!it || st.linked[it.pair]) return;
      if (!st.sel) { st.sel = { side: side, i: i }; return paint(); }
      if (st.sel.side === side) {
        st.sel = (st.sel.i === i) ? null : { side: side, i: i };
        return paint();
      }
      var first = st.sel;
      var other = (first.side === "a" ? st.left : st.right)[first.i];
      var l = first.side === "a" ? first.i : i;
      var r = first.side === "b" ? first.i : i;
      st.sel = null;
      if (other && other.pair === it.pair) {
        st.linked[it.pair] = 1;
        st.hit += 1;
        st.combo += 1;
        if (st.combo > st.maxCombo) st.maxCombo = st.combo;
        st.score += MATCH_PAIR_SCORE;
        st.links.push({ l: l, r: r, pair: it.pair });
        try { S.learn(it.hanja || other.hanja); } catch (e) { }
        var done = Object.keys(st.linked).length >= st.left.length;
        st.flash = { ok: true, left: l, right: r };
        st.msg = done ? "✅ " + st.left.length + "쌍 완성!"
          : (st.combo >= 2 ? "🔥 " + st.combo + "연속! " : "✅ 짝! ") + it.mean;
        if (done) { fx('ok', MATCH_PAIR_SCORE, st.combo); return clearBoard(); }
        paint();
        fx('ok', MATCH_PAIR_SCORE, st.combo);
        return;
      }
      /* 오답 — 빨간 흔들림 + 시간·점수 감점, 같은 판에서 다시 */
      st.misses += 1;
      st.combo = 0;
      st.score = Math.max(0, st.score - MATCH_PENALTY_SCORE);
      st.leftMs = Math.max(0, st.leftMs - MATCH_PENALTY_MS);
      st.flash = { ok: false, left: l, right: r };
      st.msg = "😣 짝이 아니에요 · 시간 −1초 · 점수 −" + MATCH_PENALTY_SCORE;
      st.locked = true;
      paint();
      fx('no');
      afterTimer = setTimeout(function () {
        if (st.done) return;
        st.locked = false; st.flash = null;
        st.msg = "다시 골라 보세요";
        paint();
      }, 420);
    }

    function clearBoard() {
      st.boards += 1;
      st.score += MATCH_CLEAR_BONUS + (st.leftMs >= 0 ? Math.min(20, Math.round(st.leftMs / 1000)) : 0);
      st.locked = true;
      st.msg = "🎉 " + st.left.length + "쌍 완성 · +" + MATCH_CLEAR_BONUS + "점 · 다음 판 준비!";
      fx('boardClear', MATCH_CLEAR_BONUS);
      paint();
      afterTimer = setTimeout(function () {
        if (st.done) return;
        drawBoard(st.boardNo);
        st.msg = "새 " + st.left.length + "쌍 · " + st.chars + "자 → " + (st.boardMs / 1000).toFixed(1) + "초";
        paint();
      }, 760);
    }

    function finish(reason) {
      if (st.done) return;
      st.done = true;
      clearInterval(tick);
      clearTimeout(afterTimer);
      fx('result', st.score, false);
      var body = "";
      if (st.left.length) {
        for (var i = 0; i < st.left.length; i++) if (!st.linked[st.left[i].pair]) body += st.left[i].hanja + " ";
      }
      root.innerHTML = '<div class="arena gresult"><div class="big">' + st.boards + "판</div>" +
        "<p>" + st.hit + "쌍을 이었어요 · 점수 " + st.score + "점" + (st.misses ? " · 틀린 짝 " + st.misses + "번" : "") + "</p>" +
        '<p class="tiny muted">' + (reason === "time" ? "제한시간 종료" : "끝") + "</p>" +
        '<div class="row"><button class="btn primary" data-gact="again">한 번 더</button>' +
        '<button class="btn" data-gact="leave">그만하기</button></div></div>';
      if (opts.onFinish) opts.onFinish(st);
    }

    root.onclick = function (e) {
      var c = e.target.closest("[data-mm]");
      if (c) { tap(c.getAttribute("data-mm"), Number(c.getAttribute("data-mi"))); return; }
      var b = e.target.closest("[data-gact]");
      if (!b) return;
      var act = b.getAttribute("data-gact");
      if (act === "again") { root.innerHTML = ""; if (opts.onRestart) opts.onRestart(); else match(root, opts); }
      else if (act === "leave" && opts.onLeave) opts.onLeave();
    };

    drawBoard(0);
    paint();
    tick = setInterval(function () {
      if (st.done) return;
      st.leftMs = Math.max(0, st.leftMs - 50);
      paintClock();
      if (st.leftMs <= 0) finish("time");
    }, 50);
    return { stop: function () { clearInterval(tick); clearTimeout(afterTimer); st.done = true; } };
  }

  global.HanjaGames = { combo: combo, match: match };
})(typeof window !== "undefined" ? window : this);
