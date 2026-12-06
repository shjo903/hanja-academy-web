# -*- coding: utf-8 -*-
"""부품 칩 배치 진단 — 오른쪽 법선 준수 · 칩 겹침 · 노드/줄 침범을 글자별로 센다."""
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "tests"))
from harness import make_ctx, j  # noqa: E402

ctx = make_ctx()
centers = j(ctx, "HanjaCore.all().filter(function(e){return HanjaCore.hubChildren(e.c,'all').length>0}).map(function(e){return e.c})")
print("centers:", len(centers))


def rect_pt_dist(b, px, py):
    dx = max(b["x"] - b["w"] / 2 - px, 0, px - (b["x"] + b["w"] / 2))
    dy = max(b["y"] - b["h"] / 2 - py, 0, py - (b["y"] + b["h"] / 2))
    return (dx * dx + dy * dy) ** 0.5


def rect_seg_dist(b, x1, y1, x2, y2):
    return min(rect_pt_dist(b, x1 + (x2 - x1) * i / 40, y1 + (y2 - y1) * i / 40) for i in range(41))


def box_gap(a, b):
    """두 상자 사이의 여백(겹치면 음수)."""
    dx = max(a["x"] - a["w"] / 2 - (b["x"] + b["w"] / 2), b["x"] - b["w"] / 2 - (a["x"] + a["w"] / 2))
    dy = max(a["y"] - a["h"] / 2 - (b["y"] + b["h"] / 2), b["y"] - b["h"] / 2 - (a["y"] + a["h"] / 2))
    return max(dx, dy)


bad_side = bad_ov = bad_node = bad_line = bad_edge = 0
total = 0
for c in centers:
    for reveal in (False, True):
        expr = "HanjaCore.mindLayout('%s','all',%s)" % (c, "function(){return true}" if reveal else "undefined")
        lay = j(ctx, expr)
        links = {l["owner"]: l for l in lay["links"]}
        labs = lay["labels"]
        total += len(labs)
        errs = []
        for lb in labs:
            L = links[lb["owner"]]
            dx, dy = L["x2"] - L["x1"], L["y2"] - L["y1"]
            D = (dx * dx + dy * dy) ** 0.5 or 1
            ux, uy = dx / D, dy / D
            side = (lb["x"] - L["x1"]) * (-uy) + (lb["y"] - L["y1"]) * ux
            if side <= 0.3:
                bad_side += 1
                errs.append("side %s(%s)=%.2f" % (lb["owner"], lb["c"], side))
            if lb["x"] - lb["w"] / 2 < -0.01 or lb["x"] + lb["w"] / 2 > 100.01 or lb["y"] - lb["h"] / 2 < -0.01 or lb["y"] + lb["h"] / 2 > 100.01:
                bad_edge += 1
                errs.append("edge %s(%s)" % (lb["owner"], lb["c"]))
            for nd in lay["nodes"]:
                if rect_pt_dist(lb, nd["x"], nd["y"]) < nd["half"] - 0.05:
                    bad_node += 1
                    errs.append("node %s over %s" % (lb["owner"], nd["c"]))
            for L2 in lay["links"]:
                if L2["owner"] == lb["owner"]:
                    continue
                if rect_seg_dist(lb, L2["x1"], L2["y1"], L2["x2"], L2["y2"]) < 0.14:
                    bad_line += 1
                    errs.append("line %s over %s" % (lb["owner"], L2["owner"]))
        for i in range(len(labs)):
            for k in range(i + 1, len(labs)):
                g = box_gap(labs[i], labs[k])
                if g < -0.05:
                    bad_ov += 1
                    errs.append("OVERLAP %s(%s)·%s(%s) gap=%.2f" % (
                        labs[i]["owner"], labs[i]["c"], labs[k]["owner"], labs[k]["c"], g))
                elif g < 0.4:
                    errs.append("tight %s(%s)·%s(%s) gap=%.2f" % (
                        labs[i]["owner"], labs[i]["c"], labs[k]["owner"], labs[k]["c"], g))
        if errs:
            print(("reveal " if reveal else "hidden ") + c + ": " + " | ".join(errs))

print("labels=%d side=%d overlap=%d node=%d line=%d edge=%d" % (total, bad_side, bad_ov, bad_node, bad_line, bad_edge))
