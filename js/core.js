/* 한자끝판왕 · 핵심 로직 (DOM 없이 돌아가는 순수 함수)
   - 급수 상한 필터, 주제 필터, 사방 확장 퍼즐 마인드맵, 부수 조합식 문제,
     파생 한자어(같은 훈 묶음), 동음이의어 문맥, 낱자 뜻풀이를 모두 여기서 만든다.
   - 브라우저와 테스트(quickjs) 양쪽에서 같은 코드로 돌도록 window/document를 쓰지 않는다. */
(function (global) {
  var DATA = global.HANJA_DATA;
  var ALL = [];
  var BY_CHAR = {};
  var KIND = {};

  function has(o, k) { return Object.prototype.hasOwnProperty.call(o, k); }

  function pushEntry(e, kind, order) {
    if (!e || !e.c) return;
    if (BY_CHAR[e.c]) return; // 같은 글자가 두 번 들어오면 첫 번째만
    var rec = {
      c: e.c, hun: e.hun, eum: e.eum, g: e.g, th: e.th, kind: kind, order: order,
      story: e.story || "", shape: e.shape || "", tip: e.tip || "", fun: e.fun || "", role: e.role || "",
      pic: e.pic || "", map: e.map || "", parent: e.parent || "", add: e.add || "", origin: e.origin || "",
      comps: e.comps || [], groups: e.groups || null
    };
    BY_CHAR[e.c] = rec;
    KIND[e.c] = kind;
    ALL.push(rec);
    return rec;
  }

  (DATA.basics || []).forEach(function (e, i) { pushEntry(e, "basic", i); });
  (DATA.derived || []).forEach(function (e, i) { pushEntry(e, "derived", 1000 + i); });

  function entry(c) { return BY_CHAR[c] || null; }
  function all() { return ALL.slice(); }
  function basics() { return ALL.filter(function (e) { return e.kind === "basic"; }); }
  function derived() { return ALL.filter(function (e) { return e.kind === "derived"; }); }

  /* ---------- 급수 ---------- */
  function passesGrade(e, cap) {
    if (cap == null || cap === "" || cap === "all") return true;
    var n = Number(cap);
    if (!n) return true;
    return e.g >= n;                 // 3급 상한 → 8·7·6·5·4·3급
  }
  function gradeCounts(cap) {
    var out = {};
    ALL.forEach(function (e) { if (passesGrade(e, cap)) out[e.g] = (out[e.g] || 0) + 1; });
    return out;
  }

  /* ---------- 목록(쉬운 글자 우선 + 주제 + 종류) ---------- */
  function sortEasyFirst(list) {
    return list.slice().sort(function (a, b) {
      if (a.g !== b.g) return b.g - a.g;          // 8급(쉬움) 먼저
      if (a.kind !== b.kind) return a.kind === "basic" ? -1 : 1;
      return a.order - b.order;
    });
  }
  function list(opts) {
    opts = opts || {};
    var out = ALL.filter(function (e) {
      if (!passesGrade(e, opts.cap)) return false;
      if (opts.theme && opts.theme !== "all" && e.th !== opts.theme) return false;
      if (opts.kind && opts.kind !== "all") {
        if (opts.kind === "sound") {
          if (!isSoundCenter(e.c)) return false;
        } else if (e.kind !== opts.kind) return false;
      }
      return true;
    });
    return sortEasyFirst(out);
  }

  /* ---------- 사방 확장 퍼즐 마인드맵 ---------- */
  function branchesOf(centerChar) {
    var out = [];
    derived().forEach(function (d) {
      var role = null, partner = null, seen = false;
      d.comps.forEach(function (cp) {
        if (cp[0] === centerChar) {
          seen = true;
          if (!role) role = cp[1];
        } else if (!partner) {
          partner = cp[0];
        }
      });
      if (seen) out.push({ entry: d, role: role, partner: partner });
    });
    return out;
  }
  function isSoundCenter(c) {
    return branchesOf(c).some(function (b) { return b.role === "소리"; });
  }

  /* ---------- 다단계 계통도(2~3단계) ----------
     파생자가 또 다른 파생자를 낳는 줄기를 잇는다. 낳은 글자 = parent(없으면 map),
     더해진 부품 = add(없으면 부품 중 parent가 아닌 글자). 森처럼 부품이 전부 같은 글자면
     parent/add를 데이터에 직접 적는다. */
  function linkOfChar(c) {
    var d = BY_CHAR[c];
    if (!d || !d.comps || d.comps.length < 2) return null;
    var parent = d.parent || d.map || "";
    if (!parent) return null;
    var add = d.add || "", role = "", parentRole = "";
    for (var i = 0; i < d.comps.length; i++) {
      if (!add && d.comps[i][0] !== parent) add = d.comps[i][0];
    }
    if (!add) add = parent;
    for (var j = 0; j < d.comps.length; j++) {
      if (d.comps[j][0] === add) { role = d.comps[j][1]; break; }
    }
    // 더해진 부품이 아닌 쪽(낳은 글자 쪽)의 역할 — 마인드맵의 뜻/소리 갈래를 가른다
    for (var k = 0; k < d.comps.length; k++) {
      if (d.comps[k][0] !== add) { parentRole = d.comps[k][1]; break; }
    }
    if (!parentRole) parentRole = d.comps[0][1];
    return { parent: parent, add: add, role: role, parentRole: parentRole, type: "derive" };
  }
  function parentOf(c) { var L = linkOfChar(c); return L ? L.parent : ""; }

  /* 중심 글자에서 자식 → 손자로 이어지는 나무(2~3단계, 그 이상도 가능) */
  function lineageTree(centerChar, role) {
    var center = entry(centerChar);
    if (!center) return null;
    var kids = {};
    derived().forEach(function (d) {
      var L = linkOfChar(d.c);
      if (!L) return;
      (kids[L.parent] = kids[L.parent] || []).push({ entry: d, link: L });
    });
    var seen = {};
    seen[centerChar] = 1;
    function build(c, depth) {
      var node = { c: c, depth: depth, children: [] };
      var list = (kids[c] || []).slice().sort(function (a, b) { return a.entry.order - b.entry.order; });
      for (var i = 0; i < list.length; i++) {
        var k = list[i];
        if (seen[k.entry.c]) continue;
        if (depth === 0 && role && role !== "all" && k.link.parentRole !== role) continue;
        seen[k.entry.c] = 1;
        var child = build(k.entry.c, depth + 1);
        child.link = k.link;
        child.entry = k.entry;
        node.children.push(child);
      }
      return node;
    }
    var tree = build(centerChar, 0);
    tree.entry = center;
    return tree;
  }
  /* 기원 글자 — 酒가 상용이므로 酉는 '어원'으로 받아들인다(화살표는 酉 → 酒) */
  function originOf(c) {
    var e = entry(c);
    if (!e || !e.origin) return "";
    return entry(e.origin) ? e.origin : "";
  }
  function hubChildren(c, role) {
    var tree = lineageTree(c, role);
    if (!tree) return [];
    var out = tree.children.slice();
    var org = originOf(c);
    if (org && (!role || role === "all")) {
      out.unshift({ c: org, depth: 1, children: [], link: { parent: c, add: org, role: "", type: "origin" } });
    }
    return out;
  }

  /* 마인드맵 배치 — 좌표는 정사각형 컨테이너의 %(0~100).
     가운데는 뻗는 갈래 수 N에 맞춘 정N각형, 줄은 꼭짓점에서 정확히 출발한다.
     N=1·2는 마름모(4각형)로 대칭을 맞춘다. */
  var MIND = {
    /* 2026-12-07 노안 대응 — 동그라미 한자와 화살표 옆 부품 한자를 키웠다(원장님 #34410).
       half 는 노드 반지름(%), assets/app.css 의 .node 크기와 같아야 한다. */
    half: [0, 8.0, 7.0, 6.0], label: 4.9, gap: 1.2, maxR: 45, S: 350,
    /* 한 지도에 담는 1차 갈래 수. 부수별 파생이 9~12개로 늘어 12개를 한 판에 몰면
       손가락만 한 동그라미에 글자가 겹친다 → 8개씩 끊어 쪽으로 넘긴다(2026-12-07). */
    perPage: 8,
    arrow: { len: 3.4, wid: 3.0 },
    /* 부품 칩 하나의 크기(% 단위). 높이·너비를 여기서 정해 두어 줄과의 간격을 계산한다.
       assets/app.css 의 .plabel 과 같은 값이어야 한다(검사가 실제 화면 상자로 확인한다). */
    /* base: 한자 한 글자만 보일 때의 칩 너비, textW: '훈 음' 한 글자가 늘리는 너비.
       실제 화면에서 잰 값(숨김 5.38 · '달 월' 10.58)에 맞춰 두었다. */
    tag: { h: 6.0, base: 7.6, gapText: 0.7, sylW: 2.75, spW: 0.8, edge: 0.25 }
  };

  /* 부품 칩에 들어갈 글자 — 숨김 상태면 한자만, 열리면 '훈 음'까지. */
  function tagText(lb) {
    if (lb.type === "origin") return "어원";
    return lb.hun + " " + lb.eum;
  }
  function tagTextWidth(t) {
    var sp = (String(t).match(/ /g) || []).length;
    var sy = String(t).length - sp;
    return sy * MIND.tag.sylW + sp * MIND.tag.spW;
  }
  function tagSize(lb) {
    var w = MIND.tag.base;
    if (lb.showText) w += MIND.tag.gapText + tagTextWidth(tagText(lb));
    return { w: w, h: MIND.tag.h };
  }
  /* 점에서 상자까지의 거리(상자 안이면 0) */
  function boxPointDist(box, px, py) {
    var dx = Math.max(box.x - box.w / 2 - px, 0, px - (box.x + box.w / 2));
    var dy = Math.max(box.y - box.h / 2 - py, 0, py - (box.y + box.h / 2));
    return Math.sqrt(dx * dx + dy * dy);
  }
  /* 상자와 선분(표본점으로 근사) 사이의 거리 */
  function boxSegDist(box, x1, y1, x2, y2) {
    var best = Infinity;
    for (var i = 0; i <= 12; i++) {
      var t = i / 12;
      var d = boxPointDist(box, x1 + (x2 - x1) * t, y1 + (y2 - y1) * t);
      if (d < best) best = d;
    }
    return best;
  }
  function boxHit(a, b, tol) {
    return a.x - a.w / 2 < b.x + b.w / 2 - tol && b.x - b.w / 2 < a.x + a.w / 2 - tol &&
      a.y - a.h / 2 < b.y + b.h / 2 - tol && b.y - b.h / 2 < a.y + a.h / 2 - tol;
  }
  /* 칩 자리 하나의 벌점 — 노드·다른 선·이미 놓은 칩·지도 밖으로 나가는 정도 */
  function tagCost(box, nodes, links, placed, self) {
    var s = 0, l = box.x - box.w / 2, r = box.x + box.w / 2, tp = box.y - box.h / 2, bt = box.y + box.h / 2;
    if (l < 0.5) s += (0.5 - l) * 120;
    if (r > 99.5) s += (r - 99.5) * 120;
    if (tp < 0.5) s += (0.5 - tp) * 120;
    if (bt > 99.5) s += (bt - 99.5) * 120;
    nodes.forEach(function (nd) {
      var d = boxPointDist(box, nd.x, nd.y) - nd.half;
      if (d < 0.5) s += 300 + (0.5 - d) * 140;
    });
    links.forEach(function (L) {
      if (L === self) return;
      var d = boxSegDist(box, L.x1, L.y1, L.x2, L.y2);
      if (d < 0.6) s += 100 + (0.6 - d) * 120;
    });
    placed.forEach(function (P) {
      if (boxHit(box, P, 0.3)) s += 500;
    });
    return s;
  }
  /* 줄 위 후보 자리(줄을 따라 몇 군데)를 비교해 가장 덜 부딪히는 곳에 칩을 놓는다.
     칩의 반지름만큼 줄의 법선으로 비켜 세우므로, 줄은 가려지지 않고 칩은 줄에 딱 붙는다.
     법선은 언제나 진행 방향(부모 → 자식)의 오른쪽 하나만 쓴다 — 방사형 지도에서
     왼쪽·오른쪽을 섞으면 인접한 두 화살표 사이 같은 부채꼴에 라벨 두 개가 마주 들어가
     겹치기 때문이다. 오른쪽이 부딪히면 줄을 따라 앞뒤로 밀어 빈 자리를 찾는다. */
  function placeTag(lb, nodes, links, placed) {
    var seg = lb.seg;
    var D = Math.sqrt(Math.pow(seg.x2 - seg.x1, 2) + Math.pow(seg.y2 - seg.y1, 2)) || 1;
    var ux = (seg.x2 - seg.x1) / D, uy = (seg.y2 - seg.y1) / D;
    var nx = -uy, ny = ux;                                  // 진행 방향 오른쪽 법선
    var sz = tagSize(lb), hw = sz.w / 2, hh = sz.h / 2;
    var along = Math.abs(ux) * hw + Math.abs(uy) * hh;      // 줄 방향으로 차지하는 반폭
    var band = Math.max(0.4, seg.freeEnd - seg.freeStart);
    var lo = seg.freeStart + along + 0.2;
    var hi = seg.freeEnd - seg.alen - along - 0.5;          // 화살촉을 가리지 않게
    if (hi < lo) {
      var mid = seg.freeStart + band * 0.46;
      lo = hi = Math.max(seg.freeStart + 0.2, Math.min(seg.freeEnd - 0.2, mid));
    }
    var off = Math.abs(nx) * hw + Math.abs(ny) * hh + MIND.tag.edge;   // 줄에 접하는 거리
    var best = null, bestCost = Infinity;
    /* 가운데부터 바깥으로 번지는 순서 — 맨 처음 드는 겹침 없는 자리를 쓴다. */
    var fr = [0.5, 0.36, 0.64, 0.24, 0.76, 0.14, 0.86, 0.06, 0.94];
    var i, s, bx, by, box, cost;
    /* 0) 어원 칩(酉 어원) — 글자 바깥쪽이 늘 비어 있다. 어원 표시는 하나뿐이라 여기 둔다. */
    if (lb.type === "origin") {
      var ox = seg.x1 - seg.x2, oy = seg.y1 - seg.y2;
      var OD = Math.sqrt(ox * ox + oy * oy) || 1;
      var oux = ox / OD, ouy = oy / OD;
      var oS = (lb.childHalf || 6) + Math.abs(oux) * hw + Math.abs(ouy) * hh + 0.95;
      var ob = { x: +(seg.x1 + oux * oS).toFixed(2), y: +(seg.y1 + ouy * oS).toFixed(2), w: sz.w, h: sz.h };
      if (tagCost(ob, nodes, links, placed, seg) <= 0.001) return { box: ob, clean: true };
    }
    /* 1) 진행 방향 오른쪽 — 원래 자리(사용자 지시: "화살표 오른쪽에 접하게"). */
    for (i = 0; i < fr.length; i++) {
      s = lo + (hi - lo) * fr[i];
      bx = seg.x1 + ux * s + nx * off;
      by = seg.y1 + uy * s + ny * off;
      box = { x: +bx.toFixed(2), y: +by.toFixed(2), w: sz.w, h: sz.h };
      cost = tagCost(box, nodes, links, placed, seg);
      if (cost <= 0.001) return { box: box, clean: true };
      if (cost < bestCost - 0.01) { bestCost = cost; best = box; }
    }
    /* 2) 자식 동그라미 바깥 — 화살표를 그대로 이어 간 자리(2026-12-07).
          동그라미와 화살표를 가리지 않고, 부품 글자가 자식 옆에 붙어 읽힌다. */
    var childHalf = lb.childHalf || 6;
    var outS = D + childHalf + Math.abs(ux) * hw + Math.abs(uy) * hh + 0.5;
    var pts = [
      [seg.x1 + ux * outS, seg.y1 + uy * outS],
      [seg.x1 + ux * outS + nx * (hw + 0.2), seg.y1 + uy * outS + ny * (hh + 0.2)],
      [seg.x1 + ux * outS - nx * (hw + 0.2), seg.y1 + uy * outS - ny * (hh + 0.2)]
    ];
    for (i = 0; i < pts.length; i++) {
      box = { x: +pts[i][0].toFixed(2), y: +pts[i][1].toFixed(2), w: sz.w, h: sz.h };
      if (tagCost(box, nodes, links, placed, seg) <= 0.001) return { box: box, clean: true };
    }
    /* 2026-12-07 — 자리가 없으면 칩을 억지로 겹쳐 놓지 않는다. 부딪히는 칩은 그리지 않고
       (그 글자를 누르면 훈음과 함께 제 칩이 맨 앞에 나온다), 지도는 동그라미와 화살표만 남긴다. */
    return { box: best || { x: 50, y: 50, w: sz.w, h: sz.h }, clean: false };
  }

  function mindPolyRadius(N) {
    return Math.max(10.5, Math.min(18, 9.6 / Math.cos(Math.PI / N)));
  }
  function mindPoint(deg, rad) {
    return {
      x: +(50 + rad * Math.cos(deg * Math.PI / 180)).toFixed(2),
      y: +(50 + rad * Math.sin(deg * Math.PI / 180)).toFixed(2)
    };
  }
  /* 부모 반지름 parentR에서 각도 off만큼 비껴난 자식의 반지름.
     두 노드 중심 거리가 minDist 이상이 되는 바깥 해를 고른다. */
  function solveRing(parentR, minDist, offDeg) {
    var b = 2 * parentR * Math.cos(offDeg * Math.PI / 180);
    var c = parentR * parentR - minDist * minDist;
    var disc = b * b - 4 * c;
    if (disc < 0) return null;
    return (b + Math.sqrt(disc)) / 2;
  }

  function mindLayout(centerChar, role, revealed, page) {
    var tree = lineageTree(centerChar, role);
    if (!tree) return null;
    var all = hubChildren(centerChar, role);
    if (!all.length) return null;
    /* 2026-12-07 — 갈래가 8개를 넘으면 쪽으로 나눈다. 한 판에 9~12개를 몰면
       동그라미끼리 닿고 화살표 옆 글자가 겹쳐 읽을 수 없다(노안 대응 #34410). */
    var pages = Math.max(1, Math.ceil(all.length / MIND.perPage));
    var pg = Math.max(0, Math.min(pages - 1, Number(page) || 0));
    var kids = all.slice(pg * MIND.perPage, pg * MIND.perPage + MIND.perPage);
    tree.children = kids;
    var n = kids.length;
    var N = n >= 3 ? n : 4;
    revealed = typeof revealed === "function" ? revealed : function () { return false; };

    var maxDepth = 1;
    (function dig(nd) {
      nd.children.forEach(function (k) { if (k.depth > maxDepth) maxDepth = k.depth; dig(k); });
    })(tree);

    var angles = [];
    if (n === 1) angles = [-90];
    else if (n === 2) angles = [-90, 90];
    else for (var a = 0; a < n; a++) angles.push(-90 + a * 360 / n);

    /* 글자가 상자 밖으로 밀려 남의 자리를 잡아먹으면(酉→酒→醉·醒·酌·釀처럼 깊은 지도)
       노드·다각형을 한 단계씩 줄여 다시 그린다. 칩 크기는 고정이라, 노드가 작아질수록 자리가 난다. */
    var scales = [1, 0.93, 0.86, 0.79, 0.72, 0.65];
    var drawn = null;
    for (var si = 0; si < scales.length; si++) {
      drawn = draw(scales[si]);
      if (!drawn.squashed) break;
    }

    function draw(sc) {
      var half = [0, MIND.half[1] * sc, MIND.half[2] * sc, MIND.half[3] * sc];
      var rp = mindPolyRadius(N) * sc;
      var squashed = false;

      var chordMin = (2 * half[1] + MIND.gap) / (2 * Math.sin(Math.PI / N));
      var r1 = Math.max(chordMin, rp + half[1] + MIND.label + MIND.gap + 4.5);
      if (n <= 2) r1 = Math.min(rp + 16, 30);            // 1·2갈래는 빈 공간이 남아 조금 더 벌린다

      var poly = [];
      for (var v = 0; v < N; v++) poly.push(mindPoint(-90 + v * 360 / N, rp));

      var nodes = [], links = [], pending = [], arrows = [];

      function arrowPoly(x1, y1, x2, y2, tipR, alen) {
        var dx = x2 - x1, dy = y2 - y1, D = Math.sqrt(dx * dx + dy * dy) || 1;
        var ux = dx / D, uy = dy / D;
        var tx = x2 - ux * tipR, ty = y2 - uy * tipR;
        var bx = tx - ux * alen, by = ty - uy * alen;
        var px = -uy * MIND.arrow.wid / 2, py = ux * MIND.arrow.wid / 2;
        return [[tx, ty], [bx + px, by + py], [bx - px, by - py]].map(function (p) {
          return p[0].toFixed(2) + "," + p[1].toFixed(2);
        }).join(" ");
      }

      /* 부모에서 offDeg만큼 비켜난 자식이 놓일 반지름 — 두 노드 중심이 minDist 이상 떨어지게.
         상자에 밀려 maxR을 넘으면 squashed(이 지도는 글자가 커서 자리가 모자란다)로 표시한다. */
      function ringNeed(parentR, parentDepth, offDeg) {
        var minDist = half[Math.min(parentDepth, 3)] + half[Math.min(parentDepth + 1, 3)] + MIND.label + MIND.gap + 3.4;
        var R = solveRing(parentR, minDist, Math.abs(offDeg));
        var need = (R == null ? parentR + minDist : R);
        if (need > MIND.maxR + 0.001) { squashed = true; need = MIND.maxR; }
        return need;
      }
      /* 자식이 하나뿐이면 부모 줄과 겹치지 않게 조금 비껴 세운다 */
      function pickOff(parentR, parentDepth) {
        var offs = [0, 11, 15, 19, 23, 27, 31];
        for (var i = 0; i < offs.length; i++) {
          var R = solveRing(parentR, half[Math.min(parentDepth, 3)] + half[Math.min(parentDepth + 1, 3)] + MIND.label + MIND.gap + 3.4, offs[i]);
          if (R != null && R <= MIND.maxR) return offs[i];
        }
        return offs[offs.length - 1];
      }

      /* 상자 밖으로 나가지 않도록 반지름을 줄인다(방향은 그대로) */
      function fitRadius(angle, rad, halfNode) {
        var pxy = Math.max(Math.abs(Math.cos(angle * Math.PI / 180)), Math.abs(Math.sin(angle * Math.PI / 180))) || 1;
        var maxRad = (49 - halfNode) / pxy;
        return Math.min(rad, maxRad);
      }

      function put(nd, angle, px, py, parentR, startPt, wantR) {
        var childHalf = half[Math.min(nd.depth, 3)];
        var want = wantR == null ? (nd.depth === 1 ? r1 : ringNeed(parentR, nd.depth - 1, 0)) : wantR;
        var rad = fitRadius(angle, want, childHalf);
        if (rad < want - 0.05) squashed = true;
        var p = mindPoint(angle, rad);
        var L = nd.link || {};
        var type = L.type || "derive";
        var startX, startY, endX, endY, freeStart, freeEnd, tipR;
        if (type === "origin") {
          startX = p.x; startY = p.y;                  // 기원 글자(주변)에서
          endX = startPt.x; endY = startPt.y;          // 상용자(가운데 꼭짓점) 쪽으로 들어온다
          freeStart = childHalf; freeEnd = Math.max(freeStart + MIND.label, Math.sqrt(Math.pow(endX - startX, 2) + Math.pow(endY - startY, 2)) - 1);
          tipR = 0.6;
        } else {
          startX = nd.depth === 1 ? startPt.x : px;
          startY = nd.depth === 1 ? startPt.y : py;
          endX = p.x; endY = p.y;
          var D0 = Math.sqrt(Math.pow(endX - startX, 2) + Math.pow(endY - startY, 2));
          freeStart = nd.depth === 1 ? 0 : half[Math.min(nd.depth - 1, 3)];
          freeEnd = Math.max(freeStart + MIND.label, D0 - childHalf);
          tipR = childHalf;
        }
        var band = Math.max(0, freeEnd - freeStart);
        var linkDeg = Math.atan2(endY - startY, endX - startX) * 180 / Math.PI;
        var ux = (endX - startX) / (Math.sqrt(Math.pow(endX - startX, 2) + Math.pow(endY - startY, 2)) || 1);
        var uy = (endY - startY) / (Math.sqrt(Math.pow(endX - startX, 2) + Math.pow(endY - startY, 2)) || 1);
        /* 화살촉 길이는 칩 자리를 뺀 나머지 — 줄이 짧으면 화살촉도 짧아져 둘이 겹치지 않는다 */
        var alongHidden = Math.abs(ux) * MIND.tag.base / 2 + Math.abs(uy) * MIND.tag.h / 2;
        var alen = Math.max(1.0, Math.min(MIND.arrow.len, band - 2 * alongHidden - 0.7));
        var g = glossOf(L.add || nd.c);
        /* 훈음까지 보이려면 줄에 그만한 틈이 있어야 한다 — 짧은 줄은 한자만 */
        var textW = MIND.tag.base + MIND.tag.gapText + tagTextWidth(g[0] + " " + g[1]);
        var alongText = Math.abs(ux) * textW / 2 + Math.abs(uy) * MIND.tag.h / 2;
        var wideAng = Math.abs(Math.cos(linkDeg * Math.PI / 180)) < 0.45;
        var wide = type === "origin" ? true : (wideAng && band >= alongText * 2 + alen + 0.9);
        nodes.push({
          c: nd.c, depth: nd.depth, x: p.x, y: p.y, role: L.parentRole || "", roleAdd: L.role || "", add: L.add || "",
          type: type, origin: type === "origin", half: childHalf, angle: +angle.toFixed(1)
        });
        links.push({ x1: startX, y1: startY, x2: endX, y2: endY, depth: nd.depth, role: L.role || "", parentRole: L.parentRole || "", type: type, owner: nd.c });
        arrows.push({ points: arrowPoly(startX, startY, endX, endY, tipR, alen), type: type, owner: nd.c });
        /* 칩 자리는 줄이 다 그어진 뒤에 한꺼번에 정한다(placeTag).
           곧게 뻗은 줄만 훈음까지 보여 주고, 기울어진 줄은 한자만 — 너비가 달라지면 자리도 다시 잡는다. */
        pending.push({
          c: L.add || nd.c, hun: g[0], eum: g[1], role: L.role || "", depth: nd.depth, type: type,
          owner: nd.c, wide: wide, childHalf: childHalf,
          showText: type === "origin" ? true : (wide && !!revealed(nd.c)),
          seg: { x1: startX, y1: startY, x2: endX, y2: endY, freeStart: freeStart, freeEnd: freeEnd, alen: alen }
        });

        var k = nd.children.length;
        if (!k) return;
        var sector = 360 / N;
        var span = Math.min(sector * 0.6, 62);
        var offs = [];
        for (var i = 0; i < k; i++) {
          offs.push(k === 1 ? 0 : (-span / 2 + span * i / (k - 1)));
        }
        if (k === 1) offs[0] = pickOff(rad, nd.depth);
        for (var j = 0; j < k; j++) {
          var cw = nd.children[j].depth === 1 ? r1 : ringNeed(rad, nd.depth, offs[j]);
          put(nd.children[j], angle + offs[j], p.x, p.y, rad, null, cw);
        }
      }

      for (var i2 = 0; i2 < tree.children.length; i2++) {
        put(tree.children[i2], angles[i2], 50, 50, rp, mindPoint(angles[i2], rp));
      }
      return { sc: sc, rp: rp, poly: poly, nodes: nodes, links: links, pending: pending, arrows: arrows, squashed: squashed };
    }

    drawn.nodes.sort(function (a, b) { return a.depth - b.depth; });

    /* 부품 칩 놓기 — 노드·모든 줄·다각형 테두리·이미 놓은 칩을 피해 줄 옆에 붙인다. */
    var solids = drawn.nodes.concat([{ x: 50, y: 50, half: drawn.rp * 0.96, c: "" }]);
    var cageLines = [];
    for (var ci = 0; ci < drawn.poly.length; ci++) {
      var p1 = drawn.poly[ci], p2 = drawn.poly[(ci + 1) % drawn.poly.length];
      cageLines.push({ x1: p1.x, y1: p1.y, x2: p2.x, y2: p2.y, cage: true });
    }
    var allLines = drawn.links.concat(cageLines);
    var placed = [], labels = [];
    /* 어원 칩(酉 어원)과 손가락으로 연 글자의 칩은 먼저 자리를 잡아, 자리가 모자라도 보이게 한다. */
    drawn.pending.sort(function (a, b) {
      var pa = (a.type === "origin" ? 2 : 0) + (revealed(a.owner) ? 1 : 0);
      var pb = (b.type === "origin" ? 2 : 0) + (revealed(b.owner) ? 1 : 0);
      return pb - pa;
    });
    drawn.pending.forEach(function (lb) {
      var r = placeTag(lb, solids, allLines, placed);
      if (!r.clean) return;                       // 자리가 없으면 칩을 그리지 않는다(겹침 방지)
      var box = r.box;
      placed.push(box);
      labels.push({
        c: lb.c, hun: lb.hun, eum: lb.eum, role: lb.role, depth: lb.depth, type: lb.type,
        owner: lb.owner, wide: lb.wide, w: box.w, h: box.h,
        x: +box.x.toFixed(2), y: +box.y.toFixed(2)
      });
    });
    return {
      center: { c: tree.c, x: 50, y: 50, n: N, branches: n, rp: +drawn.rp.toFixed(2), poly: drawn.poly, origin: originOf(centerChar) },
      nodes: drawn.nodes, links: drawn.links, labels: labels, arrows: drawn.arrows,
      maxDepth: maxDepth, scale: drawn.sc,
      page: pg, pages: pages, totalBranches: all.length,
      pageBranches: all.map(function (k) { return k.c; })
    };
  }

  /* 뜻 역할/소리 역할로 나눠 보기 (대표 소리글자 트랙의 뿌리) */
  function mindmap(centerChar, role) {
    var center = entry(centerChar);
    var br = branchesOf(centerChar);
    if (!center && !br.length) return null;
    if (!center) {
      var g = glossOf(centerChar);
      center = { c: centerChar, hun: g[0], eum: g[1], g: 0, kind: "gloss", story: "", tip: "", shape: "", pic: "", role: "소리" };
    }
    if (role && role !== "all") br = br.filter(function (b) { return b.role === role; });
    return { center: center, branches: br, hasSound: branchesOf(centerChar).some(function (b) { return b.role === "소리"; }) };
  }
  /* 소리 역할을 하는 대표 소리글자들 — 소리로 쓰인 횟수 많은 순 */
  function soundCenters(cap) {
    var counts = {};
    derived().forEach(function (d) {
      d.comps.forEach(function (cp) {
        if (cp[1] === "소리") counts[cp[0]] = (counts[cp[0]] || 0) + 1;
      });
    });
    var out = [];
    Object.keys(counts).forEach(function (c) {
      var e = entry(c);
      if (!e) { e = { c: c, hun: glossOf(c)[0], eum: glossOf(c)[1], g: 99, kind: "gloss" }; }
      if (!passesGrade(e, cap)) return;
      out.push({ entry: e, count: counts[c] });
    });
    out.sort(function (a, b) { return b.count - a.count || (b.entry.g || 0) - (a.entry.g || 0); });
    return out;
  }

  /* ---------- 한자어(낱자 뜻풀이 포함) ---------- */
  var WORD_LIST = [];
  var WORD_BY = {};
  (function buildWords() {
    function add(w) {
      if (!w || !w[0] || w[0].length < 2) return;
      var key = w[0];
      if (WORD_BY[key]) return;
      var rec = { hanja: w[0], read: w[1], mean: w[2], keys: [] };
      WORD_BY[key] = rec;
      WORD_LIST.push(rec);
    }
    ALL.forEach(function (e) {
      // 원본 배열의 words (rec에는 담지 않았으므로 원본에서 찾는다)
      var src = findSource(e.c);
      if (!src || !src.words) return;
      src.words.forEach(function (w) {
        add(w);
        var rec = WORD_BY[w[0]];
        if (rec && rec.keys.indexOf(e.c) < 0) rec.keys.push(e.c);
      });
    });
  })();

  function findSource(c) {
    var i;
    for (i = 0; i < (DATA.basics || []).length; i++) if (DATA.basics[i].c === c) return DATA.basics[i];
    for (i = 0; i < (DATA.derived || []).length; i++) if (DATA.derived[i].c === c) return DATA.derived[i];
    return null;
  }

  function glossOf(c) {
    var e = BY_CHAR[c];
    if (e) return [e.hun, e.eum];
    if (has(DATA.gloss || {}, c)) return DATA.gloss[c];
    return ["?", "?"];
  }
  /* 한자어를 낱자로 쪼개 뜻을 보여 준다 */
  function splitWord(hanja) {
    return String(hanja).split("").map(function (c) {
      var g = glossOf(c), e = BY_CHAR[c];
      return { c: c, hun: g[0], eum: g[1], learned: !!e, entry: e || null };
    });
  }
  function word(hanja) { return WORD_BY[hanja] || null; }
  function words() { return WORD_LIST.slice(); }
  function wordsFor(c) {
    /* 그 글자의 한자어 목록은 데이터에 적은 순서를 그대로 따른다.
       (WORD_LIST 는 글자 순서·중복 제거 때문에 다른 글자에서 먼저 들어온 말이 앞설 수 있다.
        예: 酒 목록이 燒酒부터 시작하던 것 → 酒類·飮酒·燒酒·酒量 로 바로잡음. 2026-12-05)
       그 위에 교과서 어휘 우선순위(DATA.wordFirst)가 있으면 그 말들을 맨 앞으로 올린다
       (2026-12-05 피드백 "국어·사회·역사·과학 교과서에 나오는 단어가 최상단에"). */
    var src = findSource(c);
    var list = (src && src.words && src.words.length)
      ? (function () {
        var out = [];
        src.words.forEach(function (w) {
          var rec = WORD_BY[w[0]];
          if (rec && out.indexOf(rec) < 0 && rec.keys.indexOf(c) >= 0) out.push(rec);
        });
        return out;
      })()
      : WORD_LIST.filter(function (w) { return w.keys.indexOf(c) >= 0; });

    var first = (DATA.wordFirst || {})[c];
    if (!first || !first.length) return list;
    var rank = {};
    first.forEach(function (h, i) { rank[h] = i; });
    return list.map(function (w, i) { return { w: w, i: i }; })
      .sort(function (a, b) {
        var ar = has(rank, a.w.hanja) ? rank[a.w.hanja] : 9999;
        var br = has(rank, b.w.hanja) ? rank[b.w.hanja] : 9999;
        return ar - br || a.i - b.i;
      })
      .map(function (x) { return x.w; });
  }
  function wordCount() { return WORD_LIST.length; }

  /* ③ 같은 훈끼리 묶인 파생 한자어 그룹 */
  function wordGroups(c) {
    var src = findSource(c);
    if (!src) return [];
    var out = [];
    if (src.groups && src.groups.length) {
      src.groups.forEach(function (g) {
        out.push({
          hun: g[0],
          words: g[1].map(function (h) { return WORD_BY[h] || { hanja: h, read: "", mean: "", keys: [c] }; })
        });
      });
    } else if (src.words && src.words.length) {
      out.push({
        hun: (src.hun || "") + " " + (src.eum || ""),
        words: src.words.map(function (w) { return WORD_BY[w[0]] || { hanja: w[0], read: w[1], mean: w[2], keys: [c] }; })
      });
    }
    return out;
  }
  function hasWordGroups(c) {
    var src = findSource(c);
    return !!(src && src.groups && src.groups.length > 1);
  }

  /* ---------- ② 부수 조합식 문제 ---------- */
  function formulaOf(e) {
    if (!e || !e.comps || !e.comps.length) return "";
    return e.comps.map(function (c) { return c[0]; }).join(" + ");
  }
  function comboPool(cap) {
    return derived().filter(function (d) {
      return d.comps.length >= 2 && passesGrade(d, cap);
    });
  }
  function rng(seed) {
    var s = (seed >>> 0) || 1;
    return function () {
      s ^= s << 13; s >>>= 0;
      s ^= s >> 17;
      s ^= s << 5; s >>>= 0;
      return s / 4294967296;
    };
  }
  function shuffle(arr, rand) {
    var a = arr.slice(), r = rand || Math.random;
    for (var i = a.length - 1; i > 0; i--) {
      var j = Math.floor(r() * (i + 1));
      var t = a[i]; a[i] = a[j]; a[j] = t;
    }
    return a;
  }

  function comboQuestion(seed, opts) {
    opts = opts || {};
    var rand = rng(seed == null ? 7 : seed);
    var pool = comboPool(opts.cap);
    if (!pool.length) return null;
    if (opts.char && BY_CHAR[opts.char]) {
      var pick = BY_CHAR[opts.char];
      if (pick.comps.length >= 2) pool = [pick].concat(pool.filter(function (d) { return d.c !== pick.c; }));
    }
    var answer = pool[Math.floor(rand() * pool.length)];
    var others = shuffle(ALL.filter(function (e) { return e.c !== answer.c && passesGrade(e, opts.cap); }), rand);
    var options = [{ c: answer.c, hun: answer.hun, eum: answer.eum }];
    var used = {};
    used[answer.hun + answer.eum] = 1;
    for (var i = 0; i < others.length && options.length < 4; i++) {
      var o = others[i], k = o.hun + o.eum;
      if (used[k]) continue;
      used[k] = 1;
      options.push({ c: o.c, hun: o.hun, eum: o.eum });
    }
    options = shuffle(options, rand);
    var idx = 0;
    options.forEach(function (o, i) { if (o.c === answer.c) idx = i; });
    return {
      type: "combo",
      char: answer.c,
      formula: formulaOf(answer),
      comps: answer.comps.map(function (c) { return c[0]; }),
      roles: answer.comps.map(function (c) { return { c: c[0], role: c[1] }; }),
      hunEum: answer.hun + " " + answer.eum,
      options: options,
      answer: idx,
      story: answer.story,
      tip: answer.tip
    };
  }

  /* ---------- ④ 동음이의어 문맥 ---------- */
  function homophoneQuestion(i) {
    var src = (DATA.homophones || [])[i % (DATA.homophones || []).length];
    if (!src) return null;
    return {
      type: "context", word: src.word, sentence: src.sentence,
      options: src.options.slice(), answer: src.answer, why: src.why
    };
  }
  function homophones() { return (DATA.homophones || []).slice(); }

  /* ---------- 이야기 카드 ---------- */
  function stories() { return (DATA.stories || []).slice(); }
  function storyFor(c) {
    var list = DATA.stories || [];
    for (var i = 0; i < list.length; i++) if (list[i].char === c || list[i].tag === c) return list[i];
    return null;
  }

  /* ---------- 게임용 자료 ---------- */
  /* 부수 합체 게임: 목표 한자와 조각들(정답 부품 + 방해 부품) */
  function comboGameRound(seed, opts) {
    opts = opts || {};
    var rand = rng(seed == null ? 11 : seed);
    var pool = comboPool(opts.cap);
    /* 2026-12-07 학습 동선 — 방금 본 마인드맵의 글자만으로 연습할 수 있다(#34565).
       2026-12-24 사용자 지시 — "게임을 하면 배운(방금 학습한) 단원의 문제가 나와야 되는데
       다른 단원의 게임 문제가 나온다. 배운 단원의 문제들 안에서 게임 문제를 만들어야 된다."
       → 글자 목록(chars)을 주면 그 글자 안에서만 문제를 낸다. 없으면 다른 단원으로 넓히지 않고 null. */
    var want = null;
    if (opts.chars && opts.chars.length) {
      want = {};
      opts.chars.forEach(function (c) { want[c] = 1; });
      pool = pool.filter(function (d) { return want[d.c]; });
    }
    if (!pool.length) return null;
    var target = pool[Math.floor(rand() * pool.length)];
    var need = target.comps.map(function (c) { return c[0]; });
    var decoys = ALL.filter(function (e) {
      return need.indexOf(e.c) < 0 && e.kind === "basic";
    });
    /* 방해 부품도 그 단원 글자에서 먼저 고른다 — 모자랄 때만 다른 글자로 채운다 */
    var wantN = Math.max(3, 7 - need.length);
    if (want) {
      var inUnit = decoys.filter(function (e) { return want[e.c]; });
      if (inUnit.length >= wantN) decoys = inUnit;
    }
    decoys = shuffle(decoys, rand).slice(0, wantN);
    var tiles = shuffle(need.map(function (c) { return { c: c, ok: true }; })
      .concat(decoys.map(function (e) { return { c: e.c, ok: false }; })), rand);
    return {
      target: target.c, hun: target.hun, eum: target.eum,
      formula: formulaOf(target), need: need, tiles: tiles,
      answer: target
    };
  }

  /* 한자어 짝짓기 게임: 서로 다른 한자어 N쌍 */
  function matchPairs(seed, n) {
    var rand = rng(seed == null ? 23 : seed);
    n = n || 6;
    var pool = shuffle(WORD_LIST, rand).slice(0, n);
    return pool.map(function (w) {
      return { hanja: w.hanja, read: w.read, mean: w.mean, parts: splitWord(w.hanja) };
    });
  }

  /* ---------- 한자어 짝짓기 6쌍 줄긋기 · 글자 수 맞춤 시간 (2026-12-06) ----------
     한 판 = 왼쪽 한자어 6장 ↔ 오른쪽 뜻 6장(카드 12장). 판마다 그 12장의 글자 수로
     제한시간을 새로 계산한다 — 긴 한자어·긴 뜻이 많은 판은 조금 더, 짧은 판은 더 촉박하게.
     기본 9초 + 글자당 0.15초, 12~24초 사이, 시계 상한 30초. */
  var MATCH_TIME = { base: 9, perChar: 0.15, min: 12, max: 24, cap: 30, perBoard: 6 };

  /* 카드에 실제로 보이는 글자 수 — 왼쪽은 한자어 + 읽기, 오른쪽은 뜻 */
  function pairChars(p) {
    return String((p && p.hanja) || "").length + String((p && p.read) || "").length
      + String((p && p.mean) || "").length;
  }

  function matchChars(pairs) {
    var n = 0;
    (pairs || []).forEach(function (p) { n += pairChars(p); });
    return n;
  }

  function matchSec(chars) {
    var t = MATCH_TIME;
    var raw = t.base + t.perChar * Math.max(0, Number(chars) || 0);
    var lo = Math.min(t.min, t.cap), hi = Math.max(lo, Math.min(t.max, t.cap));
    return Math.round((Math.max(lo, Math.min(hi, raw)) + 1e-9) * 10) / 10;   /* 0.15 배수의 부동소수 오차 보정 */
  }

  /* 한 판에 쓸 6쌍 — 글자 수와 시간까지 함께 준다 */
  function matchBoard(pairs) {
    var list = (pairs || []).map(function (p) {
      return { hanja: p.hanja, read: p.read, mean: p.mean, parts: p.parts || splitWord(p.hanja) };
    });
    var chars = matchChars(list);
    return { pairs: list, chars: chars, sec: matchSec(chars) };
  }

  /* 전체 한자어를 섞은 덱 — 게임이 앞에서부터 6쌍씩 꺼내 쓰고, 다 쓰면 다시 섞는다.
     chars 를 주면 그 글자가 든 한자어만으로 덱을 만든다(마인드맵 → 한자어 한짝 동선, 2026-12-07). */
  function matchDeck(seed, chars) {
    var list = WORD_LIST;
    /* 2026-12-24 사용자 지시 — 글자 목록(chars)을 주면 그 글자가 든 한자어만으로 덱을 만든다.
       모자라도 다른 단원·전체 한자어로 넓히지 않는다(게임 화면이 모자라다고 안내한다). */
    if (chars && chars.length) {
      var set = {};
      chars.forEach(function (c) { set[c] = 1; });
      list = WORD_LIST.filter(function (w) { return w.keys.some(function (c) { return set[c]; }); });
    }
    return shuffle(list, rng(seed == null ? 23 : seed)).map(function (w) {
      return { hanja: w.hanja, read: w.read, mean: w.mean, parts: splitWord(w.hanja) };
    });
  }

  /* ---------- 원장님 정리 자료 묶음 (2026-12-06) ----------
     비슷한 글자 · 헷갈리는 말 · 한 글자 여러 뜻 · 소리글자 모음 · 81칸 주제 묶음.
     글자 카드와 달리 '읽고 비교하는 사전'이라 급수·주제 필터를 걸지 않는다. */
  function lookalike() { return (DATA.lookalike || []).slice(); }
  function lookalikeGroup(id) {
    var list = DATA.lookalike || [];
    for (var i = 0; i < list.length; i++) if (list[i].id === id) return list[i];
    return null;
  }
  function traps() { return (DATA.traps || []).slice(); }
  function trap(id) {
    var list = DATA.traps || [];
    for (var i = 0; i < list.length; i++) if (list[i].id === id) return list[i];
    return null;
  }
  function multiSenses() { return (DATA.multi || []).slice(); }
  function multiSense(id) {
    var list = DATA.multi || [];
    for (var i = 0; i < list.length; i++) if (list[i].id === id) return list[i];
    return null;
  }
  function soundheads() { return (DATA.soundheads || []).slice(); }
  function soundhead(c) {
    var list = DATA.soundheads || [];
    for (var i = 0; i < list.length; i++) if (list[i].c === c) return list[i];
    return null;
  }
  function soundheadCount(c) {
    var h = soundhead(c);
    if (!h) return 0;
    var n = 0;
    h.groups.forEach(function (g) { n += g.items.length; });
    return n;
  }
  function packs() { return (DATA.packs || []).slice(); }
  function pack(id) {
    var list = DATA.packs || [];
    for (var i = 0; i < list.length; i++) if (list[i].id === id) return list[i];
    return null;
  }
  /* 사전 한 칸의 글자 — 앱의 글자면 그 기록, 아니면 훈음만(자료에 적힌 것) */
  function noteOf(c, notes) {
    if (BY_CHAR[c]) return [BY_CHAR[c].hun, BY_CHAR[c].eum];
    if (notes && notes[c]) return notes[c].split(" ");
    var g = glossOf(c);
    return (g[0] === "?") ? ["", ""] : g;
  }
  function dictCounts() {
    return { like: (DATA.lookalike || []).length, trap: (DATA.traps || []).length,
      multi: (DATA.multi || []).length, head: (DATA.soundheads || []).length, pack: (DATA.packs || []).length };
  }

  /* ---------- 학년 · 학기 · 누적오답 (2026-12-07 #34055 학기별 보관) ----------
     오답에는 틀린 당시의 학년·학기('중2' + '1' → '중2-1')를 찍고, 시작 누적오답은
     '지금 학기 + 같은 학년의 뒤 학기 + 학기 미지정(공통)'만 낸다. 이전 학기·다른 학년 오답은
     기록을 남긴 채 보관하고, 선생님 설정에서 이어 풀기를 켜면 함께 낸다.
     학기 코드 순서(rank) = 학년번호×10 + 학기 → 중1-1=11 < 중1-2=12 < 중2-1=21 < … < 고1-2=42 */
  var GRADES = [
    { v: "", label: "공통", sub: "학년 미지정" },
    { v: "초1", label: "초1" }, { v: "초2", label: "초2" }, { v: "초3", label: "초3" },
    { v: "초4", label: "초4" }, { v: "초5", label: "초5" }, { v: "초6", label: "초6" },
    { v: "중1", label: "중1" }, { v: "중2", label: "중2" }, { v: "중3", label: "중3" },
    { v: "고1", label: "고1" }, { v: "고2", label: "고2" }, { v: "고3", label: "고3" }
  ];
  function gradeOptions() { return GRADES.slice(); }
  function normGrade(v) {
    var s = String(v === undefined || v === null ? "" : v).trim();
    if (!s) return "";
    for (var i = 0; i < GRADES.length; i++) if (GRADES[i].v === s) return s;
    return "";
  }
  function gradeLabel(v) {
    var s = normGrade(v);
    if (!s) return "공통";
    for (var i = 0; i < GRADES.length; i++) if (GRADES[i].v === s) return GRADES[i].label;
    return s;
  }

  var SCHOOL_BASE = { "초": -6, "중": 0, "고": 3 };
  var STAGE_RE = /([초중고])\s*([1-6])\s*(?:[-–]\s*([12])(?![0-9]))?/;

  function normSemester(v) {
    var s = String(v === undefined || v === null ? "" : v).trim();
    return (s === "1" || s === "2") ? s : "";
  }
  function semesterLabel(v) { var s = normSemester(v); return s ? s + "학기" : "학기 미정"; }
  function stageParts(text) {
    var m = String(text || "").match(STAGE_RE);
    if (!m) return null;
    var grade = m[1] + m[2];
    var semester = m[3] ? m[3] : "";
    return { grade: grade, semester: semester,
             stage: semester ? grade + "-" + semester : grade,
             rank: (SCHOOL_BASE[m[1]] + Number(m[2])) * 10 + (semester ? Number(semester) : 0) };
  }
  function termRank(text) { var p = stageParts(text); return p ? p.rank : null; }
  /* '중2' + '1' → '중2-1', 학기 미정이면 '중2' */
  function stageOf(grade, semester) {
    var g = normGrade(grade);
    if (!g) return "";
    var s = normSemester(semester);
    return s ? g + "-" + s : g;
  }
  function stageName(grade, semester) { return stageOf(grade, semester) || "공통"; }

  /* 이 학기의 오답을 지금 내도 되는가 — 같은 학년(같은 학기·뒤 학기)·학기 미지정이면 true */
  function keepStage(itemStage, studentStage, carry) {
    if (carry) return true;
    var a = stageParts(itemStage), b = stageParts(studentStage);
    if (!a || !b) return true;
    if (a.grade !== b.grade) return false;
    if (!a.semester || !b.semester) return true;
    return a.semester >= b.semester;
  }

  /* ---------- 누적오답 복습 문제 (글자 → 훈음 4지선다) ----------
     시작 누적오답·마무리 오답 테스트는 교과서 단원이 아니라 '틀린 글자' 자체를 다시 냅니다.
     조합식(combo)과 같은 모양(options·answer·hunEum)으로 돌려줘 화면이 같은 방식으로 그립니다. */
  function reviewQuestion(chars, seed, opts) {
    opts = opts || {};
    var rand = rng(seed == null ? 31 : seed);
    var pool = (chars || []).map(function (x) { return typeof x === "string" ? x : (x && x.c); })
      .filter(function (c) { return !!BY_CHAR[c]; });
    if (!pool.length) return null;
    var answer = pool[Math.floor(rand() * pool.length)];
    var e = BY_CHAR[answer];
    var others = shuffle(ALL.filter(function (o) { return o.c !== answer && passesGrade(o, opts.cap); }), rand);
    var options = [{ c: e.c, hun: e.hun, eum: e.eum }];
    var used = {}, uniq = 0;
    used[e.hun + e.eum] = 1;
    for (var i = 0; i < others.length && options.length < 4; i++) {
      var o = others[i], k = o.hun + o.eum;
      if (used[k]) continue;
      used[k] = 1;
      options.push({ c: o.c, hun: o.hun, eum: o.eum });
    }
    options = shuffle(options, rand);
    var idx = 0;
    options.forEach(function (o, i) { if (o.c === answer) idx = i; });
    return {
      type: "review", char: answer, hunEum: e.hun + " " + e.eum,
      formula: formulaOf(e), story: e.story, tip: e.tip,
      options: options, answer: idx
    };
  }

  /* ---------- 요약 ---------- */
  function summary() {
    return {
      basics: basics().length,
      derived: derived().length,
      words: WORD_LIST.length,
      maps: (function () {
        var m = {}; derived().forEach(function (d) { if (d.map) m[d.map] = (m[d.map] || 0) + 1; });
        return Object.keys(m).length;
      })(),
      stories: (DATA.stories || []).length,
      homophones: (DATA.homophones || []).length,
      lookalike: (DATA.lookalike || []).length,
      traps: (DATA.traps || []).length,
      packs: (DATA.packs || []).length,
      soundheads: (DATA.soundheads || []).length
    };
  }

  global.HanjaCore = {
    data: DATA,
    entry: entry, all: all, basics: basics, derived: derived,
    passesGrade: passesGrade, gradeCounts: gradeCounts, list: list,
    branchesOf: branchesOf, mindmap: mindmap, isSoundCenter: isSoundCenter, soundCenters: soundCenters,
    linkOfChar: linkOfChar, parentOf: parentOf, lineageTree: lineageTree, mindLayout: mindLayout,
    originOf: originOf, hubChildren: hubChildren,
    glossOf: glossOf, splitWord: splitWord, word: word, words: words, wordsFor: wordsFor,
    wordCount: wordCount, wordGroups: wordGroups, hasWordGroups: hasWordGroups,
    formulaOf: formulaOf, comboQuestion: comboQuestion, comboGameRound: comboGameRound,
    homophoneQuestion: homophoneQuestion, homophones: homophones,
    stories: stories, storyFor: storyFor, matchPairs: matchPairs,
    MATCH_TIME: MATCH_TIME, pairChars: pairChars, matchChars: matchChars, matchSec: matchSec,
    matchBoard: matchBoard, matchDeck: matchDeck,
    lookalike: lookalike, lookalikeGroup: lookalikeGroup, traps: traps, trap: trap,
    multiSenses: multiSenses, multiSense: multiSense, soundheads: soundheads, soundhead: soundhead,
    soundheadCount: soundheadCount, packs: packs, pack: pack, noteOf: noteOf, dictCounts: dictCounts,
    gradeOptions: gradeOptions, normGrade: normGrade, gradeLabel: gradeLabel,
    normSemester: normSemester, semesterLabel: semesterLabel, stageParts: stageParts,
    termRank: termRank, stageOf: stageOf, stageName: stageName, keepStage: keepStage,
    reviewQuestion: reviewQuestion,
    shuffle: shuffle, rng: rng, summary: summary
  };
})(typeof window !== "undefined" ? window : this);
