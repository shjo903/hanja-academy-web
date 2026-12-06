/* 한자끝판왕 · 미니 게임 2종
   1) 부수 합체 게임 — 목표 한자의 부품을 순서 상관없이 골라 합체한다.
   2) 한자어 짝짓기 — 한자어와 뜻을 짝지어 없앤다(0.1초 감각 훈련).
   두 게임 모두 타이머·점수를 스스로 관리하고, 화면을 떠날 때 stop()으로 정리한다. */
(function (global) {
  var C = global.HanjaCore, S = global.HanjaStore;

  function pick(arr) { return arr[Math.floor(Math.random() * arr.length)]; }
  function esc(s) { return String(s == null ? "" : s).replace(/[&<>"]/g, function (c) { return ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" })[c]; }); }

  /* ---------------- 부수 합체 게임 ---------------- */
  function combo(root, opts) {
    opts = opts || {};
    var duration = opts.duration || 60;
    var st = { score: 0, combo: 0, bestCombo: 0, round: 0, left: duration, slots: [], data: null, done: false, solved: [] };
    var timer = null, nextTimer = null;

    function newRound() {
      st.data = C.comboGameRound(Date.now() % 100000 + st.round * 131);
      st.slots = [];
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
      var slots = "";
      for (var i = 0; i < d.need.length; i++) {
        var v = st.slots[i];
        slots += '<div class="slot ' + (v ? "filled" : "empty") + '">' + (v || "?") + "</div>";
        if (i < d.need.length - 1) slots += '<span class="eq">+</span>';
      }
      var tiles = d.tiles.map(function (t, i) {
        var used = st.slots.indexOf(t.c) >= 0 && st.usedTiles && st.usedTiles.indexOf(i) >= 0;
        return '<button class="tile' + (used ? " used" : "") + '" data-tile="' + i + '">' + esc(t.c) + "</button>";
      }).join("");
      root.innerHTML = head() +
        '<div class="arena">' +
        '<div class="target"><div class="lab">이 글자를 만드세요</div>' +
        '<div class="hz"><em>' + esc(d.hun + " " + d.eum) + "</em> · 부품 " + d.need.length + "개</div></div>" +
        '<div class="slots">' + slots + "</div>" +
        '<div class="combo" id="gcMsg">' + (st.combo >= 2 ? "🔥 " + st.combo + "콤보!" : "부품을 눌러 합쳐 보세요") + "</div>" +
        '<div class="tiles">' + tiles + "</div>" +
        '<div class="row" style="justify-content:center;margin-top:10px">' +
        '<button class="btn sm" data-gact="clear">지우기</button>' +
        '<button class="btn sm soft" data-gact="skip">건너뛰기</button></div>' +
        "</div>";
      root.querySelector("[data-tile]");
      st.usedTiles = st.usedTiles || [];
    }

    function addTile(i) {
      var d = st.data;
      if (!d || st.done) return;
      if (st.slots.length >= d.need.length) return;
      var ch = d.tiles[i].c;
      st.slots.push(ch);
      st.usedTiles.push(i);
      paint();
      if (st.slots.length === d.need.length) setTimeout(check, 180);
    }
    function check() {
      var d = st.data;
      var a = st.slots.slice().sort().join(""), b = d.need.slice().sort().join("");
      var msg = root.querySelector("#gcMsg");
      if (a === b) {
        st.score += 10 + st.combo * 2;
        st.combo++;
        st.bestCombo = Math.max(st.bestCombo, st.combo);
        st.solved.push(d.target);
        try { S.learn(d.target); } catch (e) { }
        if (msg) msg.innerHTML = "✅ " + d.formula + " = " + d.target + " (" + d.hun + " " + d.eum + ")";
        updateHud();
        nextTimer = setTimeout(function () { st.usedTiles = []; newRound(); }, 620);
      } else {
        st.combo = 0;
        if (msg) msg.innerHTML = "❌ 다시! 부품의 뜻과 소리를 떠올려 보세요";
        updateHud();
        setTimeout(function () { st.slots = []; st.usedTiles = []; paint(); }, 520);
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
      root.innerHTML = '<div class="arena gresult">' +
        '<div class="big">' + st.score + "점</div>" +
        "<p>" + st.round + "문제 중 " + st.solved.length + "개 합체 · 최고 " + st.bestCombo + "콤보</p>" +
        '<p class="tiny muted">' + (st.solved.length ? "합체한 글자: " + st.solved.join(" · ") : "다음엔 부품의 뜻을 먼저 떠올려 보세요.") + "</p>" +
        '<div class="row"><button class="btn primary" data-gact="again">다시 하기</button>' +
        '<button class="btn" data-gact="leave">그만하기</button></div></div>';
      if (opts.onFinish) opts.onFinish(st);
    }
    function reset() {
      clearInterval(timer); clearTimeout(nextTimer);
      st = { score: 0, combo: 0, bestCombo: 0, round: 0, left: duration, slots: [], data: null, done: false, solved: [], usedTiles: [] };
      newRound();
      timer = setInterval(tick, 1000);
    }

    root.onclick = function (e) {
      var t = e.target.closest("[data-tile]");
      if (t) { addTile(Number(t.getAttribute("data-tile"))); return; }
      var b = e.target.closest("[data-gact]");
      if (!b) return;
      var act = b.getAttribute("data-gact");
      if (act === "clear") { st.slots = []; st.usedTiles = []; paint(); }
      else if (act === "skip") { st.usedTiles = []; st.combo = 0; newRound(); }
      else if (act === "again") reset();
      else if (act === "leave") { if (opts.onLeave) opts.onLeave(); }
    };

    reset();
    return { stop: function () { clearInterval(timer); clearTimeout(nextTimer); } };
  }

  /* ---------------- 한자어 짝짓기 ---------------- */
  function match(root, opts) {
    opts = opts || {};
    var n = opts.pairs || 6;
    var items = C.matchPairs(Date.now() % 100000, n);
    var cards = [];
    items.forEach(function (it, i) {
      cards.push({ key: i, kind: "w", main: it.hanja, sub: it.read, mean: it.mean, parts: it.parts });
      cards.push({ key: i, kind: "m", main: it.mean, sub: "" });
    });
    cards = C.shuffle(cards);
    var st = { sel: null, matched: 0, tries: 0, locked: false, t0: Date.now(), done: false };
    var timer = null;

    function paint() {
      root.__cards = cards;
      root.__st2 = st;
      var grid = cards.map(function (c, i) {
        var cls = "pcard";
        if (c.off) cls += " off";
        if (st.sel === i) cls += " sel";
        if (c.mate) cls += " mate";
        var body = c.kind === "w"
          ? '<span class="wc">' + esc(c.main) + '</span><span class="wm">' + esc(c.sub) + "</span>"
          : '<span class="wm" style="font-size:12.5px;color:var(--ink2)">' + esc(c.main) + "</span>";
        return '<button class="' + cls + '" data-card="' + i + '">' + body + "</button>";
      }).join("");
      root.innerHTML = '<div class="gtop"><span class="pill">🀄 한자어 짝짓기</span>' +
        '<span class="sc">' + st.matched + " / " + n + "쌍</span>" +
        '<span class="sc" style="margin-left:10px" id="gmTime">0:00</span></div>' +
        '<div class="arena"><div class="pairs">' + grid + "</div>" +
        '<p class="tiny muted center" style="margin-top:10px">한자어와 그 뜻을 차례로 눌러 짝을 지어 보세요.</p></div>';
    }
    function elapsed() {
      var s = Math.floor((Date.now() - st.t0) / 1000);
      return Math.floor(s / 60) + ":" + (s % 60 < 10 ? "0" : "") + (s % 60);
    }
    function tap(i) {
      if (st.locked || st.done || cards[i].off) return;
      if (st.sel == null) { st.sel = i; paint(); return; }
      if (st.sel === i) { st.sel = null; paint(); return; }
      var a = cards[st.sel], b = cards[i];
      st.tries++;
      if (a.key === b.key && a.kind !== b.kind) {
        a.off = true; b.off = true; a.mate = true; b.mate = true;
        st.matched++; st.sel = null;
        if (st.matched === n) { finish(); return; }
        paint();
      } else {
        st.locked = true;
        var sel = st.sel;
        st.sel = null;
        var els = root.querySelectorAll("[data-card]");
        if (els[sel]) els[sel].classList.add("wrong");
        if (els[i]) els[i].classList.add("wrong");
        setTimeout(function () { st.locked = false; paint(); }, 430);
      }
    }
    function finish() {
      st.done = true;
      clearInterval(timer);
      var sec = Math.round((Date.now() - st.t0) / 1000);
      root.innerHTML = '<div class="arena gresult"><div class="big">' + sec + "초</div>" +
        "<p>" + n + "쌍을 " + st.tries + "번 만에 맞혔어요</p>" +
        '<p class="tiny muted">짝을 지은 한자어는 오답 노트 없이 바로 기억에 남습니다.</p>' +
        '<div class="row"><button class="btn primary" data-gact="again">한 번 더</button>' +
        '<button class="btn" data-gact="leave">그만하기</button></div></div>';
      if (opts.onFinish) opts.onFinish(st);
    }
    root.onclick = function (e) {
      var c = e.target.closest("[data-card]");
      if (c) { tap(Number(c.getAttribute("data-card"))); return; }
      var b = e.target.closest("[data-gact]");
      if (!b) return;
      if (b.getAttribute("data-gact") === "again") { root.innerHTML = ""; match(root, opts); }
      else if (b.getAttribute("data-gact") === "leave" && opts.onLeave) opts.onLeave();
    };
    paint();
    timer = setInterval(function () {
      var t = root.querySelector("#gmTime");
      if (t) t.textContent = elapsed();
    }, 1000);
    return { stop: function () { clearInterval(timer); } };
  }

  global.HanjaGames = { combo: combo, match: match };
})(typeof window !== "undefined" ? window : this);
