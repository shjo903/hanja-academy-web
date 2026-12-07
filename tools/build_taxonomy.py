# -*- coding: utf-8 -*-
"""3대 분류 원본 → 앱 데이터(data/taxonomy.js) 생성기.

    python3 tools/build_taxonomy.py

- tools/taxonomy_data.py 의 주제·글자표 + tools/pool.json(기존 183자 자료·한자어)
  + tools/words_extra.json(gemini 보충 한자어) 를 합친다.
- 읽기(음)는 글자표의 음을 이어 붙여 만든다(두음법칙·속음 예외표 적용).
- 급수는 2급까지만 남긴다(1급·특급 제외).
"""
import json
import os
import sys
from collections import Counter

HERE = os.path.dirname(os.path.abspath(__file__))
APP = os.path.dirname(HERE)
sys.path.insert(0, HERE)
import taxonomy_data as T  # noqa: E402

OVERRIDE = {"毛": "flesh", "黑": "punish", "匕": "food", "數": "number",
            "省": "head", "广": "earth", "厂": "earth", "尸": "person",
            "症": "illness", "敗": "stick", "虫": "bug", "蟲": "bug"}

# 통째로 읽는 말(속음) — 글자 음을 이어 붙이면 틀리는 것만 적는다.
VARIANT = {"虫": "蟲", "蟲": "虫", "靑": "青", "青": "靑"}

# 자료가 비어 있는 기본자의 손글씨 한자어 (검수에서 빠진 것 보충)
MANUAL_WORDS = {
    "不": [["不安", "불안", "마음이 놓이지 않음", "시험을 앞두고 마음이 불안해요."],
           ["不足", "부족", "모자람", "잠이 부족하면 하루 종일 피곤해요."],
           ["不便", "불편", "편하지 않음", "다리에 깁스를 해서 걷기가 불편해요."],
           ["不正", "부정", "바르지 못함", "시험에서 부정한 방법을 쓰면 안 돼요."],
           ["不利", "불리", "이롭지 않음", "비가 오면 우리 팀에 불리한 경기가 돼요."]],
    "甲": [["甲板", "갑판", "배 위의 넓은 바닥", "배 갑판에서 바람을 맞았어요."],
           ["甲殼", "갑각", "단단한 겉껍질", "게와 새우는 갑각으로 몸을 보호해요."],
           ["甲午", "갑오", "육십갑자의 서른한째", "갑오년에 큰 개혁이 있었어요."]],
    "蜜": [["蜂蜜", "봉밀", "꿀벌이 모은 꿀", "따뜻한 물에 봉밀을 타서 마셨어요."],
           ["蜜月", "밀월", "결혼 직후의 달콤한 시기", "두 사람은 밀월여행을 떠났어요."],
           ["蜜柑", "밀감", "귤의 한 가지", "겨울 간식으로 밀감을 즐겨 먹어요."],
           ["蜜蠟", "밀랍", "꿀벌이 만든 왁스", "밀랍으로 초를 만들었어요."]],
    "頁": [["頁面", "혈면", "책장의 면", "책의 혈면을 넘기며 읽었어요."]],
}

WORD_READ = {
    "六月": "유월", "十月": "시월", "五六月": "오뉴월", "不實": "부실", "不足": "부족",
    "不正": "부정", "不當": "부당", "不注意": "부주의", "不順": "불순", "不安": "불안",
    "女子": "여자", "老人": "노인", "樂園": "낙원", "樂器": "악기", "樂譜": "악보",
    "十六": "십육", "六十": "육십", "十五": "십오",
    "快樂": "쾌락", "樂觀": "낙관", "音樂": "음악", "樂器": "악기",
    "金氏": "김씨", "車馬": "거마", "便安": "편안", "大便": "대변", "小便": "소변",
    "說得": "설득", "反省": "반성", "比率": "비율", "率先": "솔선", "率直": "솔직",
    "敗北": "패배", "北韓": "북한", "洞窟": "동굴", "洞察": "통찰",
    "住宅": "주택", "宅地": "택지", "家長": "가장", "復習": "복습", "反復": "반복",
    "讀書": "독서", "句讀": "구두", "白髮": "백발", "白色": "백색", "六月": "유월", "無聊": "무료", "金曜日": "금요일",
    "土曜日": "토요일", "日曜日": "일요일", "月曜日": "월요일", "水曜日": "수요일",
    "木曜日": "목요일", "火曜日": "화요일", "往年": "왕년", "分析": "분석",
}

# 검수에서도 남은 다중 음·틀린 표기 손질
FIX_WORD = {"陶醉": "陶醉"}

BAD_WORDS = {"頁數", "金頁", "落頁", "床臺", "野狼", "焚掠", "六甲", "六根", "六方", "六個",
             "夕食", "夕飯", "今夕", "前夕", "夕刊", "廟宇", "屋宇", "宇內"}

L_HEAD = set("ㅑㅕㅛㅠㅣ")
VOWELS = set("ㅏㅐㅑㅒㅓㅔㅕㅖㅗㅘㅙㅚㅛㅜㅝㅞㅟㅠㅡㅢㅣ")


def dueum(syl):
    """첫소리 두음법칙: 呂→여, 老→노, 六→육."""
    if len(syl) != 1 or not ("가" <= syl <= "힣"):
        return syl
    code = ord(syl) - 0xAC00
    cho, jung, jong = code // 588, (code % 588) // 28, code % 28
    if cho == 5:                      # ㄹ
        if jung in (2, 6, 12, 17, 20):  # ㅑㅕㅛㅠㅣ
            cho = 11                  # ㅇ
        else:
            cho = 2                   # ㄴ
    elif cho == 2:                    # ㄴ
        if jung in (2, 6, 12, 17, 20):
            cho = 11
    return chr(0xAC00 + cho * 588 + jung * 28 + jong)


def load_pool():
    p = json.load(open(os.path.join(HERE, "pool.json")))
    words, meta = {}, {}
    for c, rec in p["chars"].items():
        meta[c] = rec
        words.setdefault(c, []).extend(rec.get("words") or [])
    for c, ws in p["words"].items():
        words.setdefault(c, []).extend(ws)
    return words, meta


def main():
    pool_words, pool_meta = load_pool()
    extra = {}
    xp = os.path.join(HERE, "words_extra.json")
    if os.path.exists(xp):
        extra = json.load(open(xp))
    cleaned = {}
    cp = os.path.join(HERE, "words_clean.json")
    if os.path.exists(cp):
        cleaned = json.load(open(cp))

    # ---- 글자표: 첫 등장 주제를 갖고, 부수·5급 이상은 '1 기본' ----
    order, seen = [], {}
    for tid, items in T.CHARS.items():
        for (c, h, e, g) in items:
            th = OVERRIDE.get(c, tid)
            if c in seen:
                continue
            seen[c] = {"c": c, "h": h, "e": e, "g": g, "th": th}
            order.append(c)
    # OVERRIDE 로 옮긴 글자는 그 주제의 목록에 다시 넣는다
    for c, th in OVERRIDE.items():
        if c in seen:
            seen[c]["th"] = th
    rad = set(x for l in T.RADICALS.values() for x in l)
    theme_of = {t["id"]: t for t in T.THEMES}
    for c, r in seen.items():
        r["gr"] = theme_of[r["th"]]["g"]
        r["rad"] = 1 if c in rad else 0
        r["sub"] = 1 if (r["rad"] or r["g"] >= 5) else 2

    # ---- 글자 음 지도 ----
    eum = {c: r["e"] for c, r in seen.items()}
    # 자료에만 있는 낱자(한자어에 등장)도 음을 알면 읽기를 만들 수 있다
    for c, m in pool_meta.items():
        eum.setdefault(c, m.get("eum") or "")
    rp = os.path.join(HERE, "read_extra.json")
    if os.path.exists(rp):
        for c, v in json.load(open(rp)).items():
            eum.setdefault(c, v)

    def read(hanja):
        if hanja in WORD_READ:
            return WORD_READ[hanja]
        out = []
        for i, ch in enumerate(hanja):
            if not ("\u4e00" <= ch <= "\u9fff"):
                return ""
            s = eum.get(ch)
            if not s or len(s) != 1:
                return ""
            out.append(dueum(s) if i == 0 else s)
        return "".join(out)

    # ---- 한자어: 기존 자료 → 보충 자료 순 ----
    def clean(ws, c):
        out, got = [], set()
        for w in ws:
            if not isinstance(w, (list, tuple)) or len(w) < 3:
                continue
            h, mean = FIX_WORD.get(str(w[0]).strip(), str(w[0]).strip()), str(w[2] if isinstance(w, (list, tuple)) and len(w) > 2 else "").strip()
            note = str(w[3]).strip() if len(w) > 3 else ""
            if not h or not mean or h in got or h in BAD_WORDS:
                continue
            # 그 글자(또는 같은 글자의 옛 모양)가 반드시 들어 있어야 한다
            if c not in h and not (VARIANT.get(c) and VARIANT[c] in h):
                continue
            if not (2 <= len(h) <= 4):
                continue
            rd = w[1] if len(w) > 1 else ""
            if rd and rd != read(h):
                pass  # 기존 자료의 읽기를 그대로 믿는다
            rd = rd or read(h)
            if not rd or len(rd) != len(h):
                continue
            got.add(h)
            out.append([h, rd, mean[:26], note[:60]])
        return out

    chars = []
    missing = 0
    for c in order:
        r = seen[c]
        if cleaned.get(c):
            # 검수(clean_words.py)를 마친 말은 그 읽기·목록을 그대로 믿는다
            ws = [[w[0], WORD_READ.get(w[0], w[1]), w[2], w[3] if len(w) > 3 else ""]
                  for w in cleaned[c] if w[0] not in BAD_WORDS]
        else:
            ws = clean(list(pool_words.get(c, [])), c)
        if not cleaned.get(c) or len(ws) < 3:
            for w in extra.get(c, []):
                try:
                    ws += clean([[w[0], "", w[1], w[2] if len(w) > 2 else ""]], c)
                except Exception:  # noqa: BLE001
                    pass
        for w in MANUAL_WORDS.get(c, []):
            if not any(x[0] == w[0] for x in ws):
                ws.append(list(w) + ([""] if len(w) < 4 else []))
        # 겹침 제거 후 6개까지
        out, got = [], set()
        for w in ws:
            if w[0] in got:
                continue
            got.add(w[0])
            out.append(w)
        if len(out) < 3:
            missing += 1
        rec = {"c": c, "h": r["h"], "e": r["e"], "g": r["g"], "gr": r["gr"],
               "th": r["th"], "s": r["sub"], "r": r["rad"], "w": out[:6]}
        m = pool_meta.get(c)
        if m:
            for k, kk in (("pic", "p"), ("story", "y"), ("tip", "t"), ("shape", "sh")):
                if m.get(k):
                    rec[kk] = m[k]
        chars.append(rec)

    TTHEMES = []
    for t in T.THEMES:
        tt = dict(t)
        if tt["id"] == "number":
            tt["meta"] = 1          # 31주제 밖의 '수(數)' 묶음(자연 맨 끝에 따로 보여 준다)
        TTHEMES.append(tt)
    data = {
        "groups": T.GROUPS,
        "themes": [dict(t, count=sum(1 for r in chars if r["th"] == t["id"])) for t in TTHEMES],
        "radicals": sorted(rad),
        "chars": chars,
    }
    body = json.dumps(data, ensure_ascii=False, separators=(",", ":"))
    out = os.path.join(APP, "data", "taxonomy.js")
    with open(out, "w", encoding="utf-8") as f:
        f.write("/* 한자끝판왕 · 3대 분류(자연·인간·생활) 31주제 자료 (2026-12-08)\n"
                "   tools/build_taxonomy.py 가 tools/taxonomy_data.py 로 만든다 — 직접 고치지 말고 생성기를 고친다.\n"
                "   c 글자 · h 훈 · e 음 · g 급수 · gr 대분류 · th 주제 · s 소분류(1 기본/2 확장) · r 부수\n"
                "   w 한자어 [한자어, 읽기, 뜻, 특징] */\n")
        f.write("window.HANJA_TAXONOMY=" + body + ";\n")
    print("chars", len(chars), "words", sum(len(r["w"]) for r in chars), "missing(<3 words)", missing)
    print("grades", sorted(Counter(r["g"] for r in chars).items()))
    print("themes", {t["id"]: t["count"] for t in data["themes"]})
    low = [t["id"] for t in data["themes"] if t["count"] < 12]
    print("thin themes", low)
    print("out", out, os.path.getsize(out) // 1024, "KB")


if __name__ == "__main__":
    main()
