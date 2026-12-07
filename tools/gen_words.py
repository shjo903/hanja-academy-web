# -*- coding: utf-8 -*-
"""한자어 채우기 — 원장님 자료에 없는 글자의 한자어를 gemini-flash-lite 로 받아 캐시한다.

  python3 tools/gen_words.py [--limit N]

결과: tools/words_extra.json  {"글자": [["한자어","뜻","특징·예문"], …]}
읽기(음)는 여기서 받지 않고 tools/build_taxonomy.py 가 글자표로 직접 만든다(음운 변동은 예외표).
"""
import json
import os
import re
import sys
import time
import urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
CACHE = os.path.join(HERE, "words_extra.json")
KEY = open("/workspace/.config/pickle/gemini_api_key").read().strip()
URL = "https://generativelanguage.googleapis.com/v1beta/models/gemini-flash-lite-latest:generateContent"

PROMPT = """한국어 교과서·신문·실생활에 실제로 쓰는 한자어를 고른다.
아래 글자마다, 그 글자가 반드시 들어간 2~4글자 한자어를 5개씩 골라라.
가장 중요한 규칙: 한자어는 반드시 **한자로만** 적는다. 한글로 적으면 무효다.
  좋은 예: 讀書, 化石, 石油, 滿足, 溫度, 食堂 / 나쁜 예: 독서, 화석, 석유 (한글이라 무효)
조건:
- 한국어 사전에 올라 있고 요즘도 쓰는 말만. 일본식 한자어·지나치게 어려운 말·사자성어는 빼고, 그래도 5개를 채운다.
- 초·중·고 교과서에 나올 만한 말을 먼저 고른다.
- 각 항목: [한자어, 짧은 뜻, 그 단어의 특징이나 예문 한 줄]. 뜻은 15자 안팎, 특징·예문은 40자 안팎.
- 설명은 자연스러운 한국어로 쓴다(오타·영문 섞임 금지).
- 다른 글자는 쓰지 말고 아래 JSON 형식만 출력한다.
형식: {"글자": [["한자어","뜻","특징·예문"], ...], ...}

글자(훈 음): {chars}
"""

CJK = re.compile(r"^[\u4e00-\u9fff]{2,4}$")
LATIN = re.compile(r"[A-Za-z]")


def valid(c, w):
    """한자로만 적혔고, 그 글자가 들어 있고, 뜻이 있는 말만 남긴다."""
    if not isinstance(w, (list, tuple)) or len(w) < 2:
        return None
    h = str(w[0]).strip()
    mean = str(w[1]).strip()
    note = str(w[2]).strip() if len(w) > 2 else ""
    if not CJK.fullmatch(h) or c not in h or not mean or len(mean) > 34:
        return None
    if LATIN.search(mean) or LATIN.search(note):
        note = ""
    return [h, mean[:30], note[:70]]


def call(prompt, tries=4):
    body = json.dumps({
        "contents": [{"parts": [{"text": prompt}]}],
        "generationConfig": {"temperature": 0.2, "responseMimeType": "application/json"},
    }).encode()
    for i in range(tries):
        try:
            req = urllib.request.Request(URL, data=body, headers={
                "Content-Type": "application/json", "x-goog-api-key": KEY})
            with urllib.request.urlopen(req, timeout=120) as r:
                out = json.loads(r.read().decode())
            txt = out["candidates"][0]["content"]["parts"][0]["text"]
            txt = re.sub(r"^```(json)?|```$", "", txt.strip(), flags=re.M).strip()
            try:
                return json.loads(txt)
            except Exception:  # noqa: BLE001
                a, b = txt.find("{"), txt.rfind("}")
                if a >= 0 and b > a:
                    return json.loads(txt[a:b + 1])
                raise
        except Exception as e:  # noqa: BLE001
            print("  retry", i + 1, e, file=sys.stderr)
            time.sleep(2 + 3 * i)
    return {}


def main():
    sys.path.insert(0, HERE)
    import taxonomy_data as T

    meta = {}
    for th, items in T.CHARS.items():
        for (c, h, e, g) in items:
            meta.setdefault(c, (h, e, th, g))
    pool = json.load(open(os.path.join(HERE, "pool.json")))
    have = {}
    for c, rec in pool["chars"].items():
        for w in rec.get("words", []):
            have.setdefault(c, set()).add(w[0])
    for c, ws in pool["words"].items():
        for w in ws:
            have.setdefault(c, set()).add(w[0])
    cache = json.load(open(CACHE)) if os.path.exists(CACHE) else {}
    # 예전 실행에서 한글로 적힌 말이 섞였을 수 있으니 매번 다시 걸러 낸다
    fixed = {}
    for c, ws in cache.items():
        keep = [x for x in (valid(c, w) for w in ws) if x]
        if len(keep) >= 3:
            fixed[c] = keep[:6]
    cache = fixed

    need = [c for c in meta if len(have.get(c, ())) < 3 and c not in cache]
    # 이미 3개 이상 있는 글자도 특징 설명이 없으니 2개만 더 받아 두면 마인드맵이 풍성해진다
    limit = None
    if "--limit" in sys.argv:
        limit = int(sys.argv[sys.argv.index("--limit") + 1])
    if limit:
        need = need[:limit]
    workers = 4
    if "--workers" in sys.argv:
        workers = int(sys.argv[sys.argv.index("--workers") + 1])
    print("need", len(need), flush=True)
    B = 24
    batches = [need[i:i + B] for i in range(0, len(need), B)]
    lock = __import__("threading").Lock()
    import concurrent.futures as cf

    def work(batch):
        chars = ", ".join("%s(%s %s)" % (c, meta[c][0], meta[c][1]) for c in batch)
        got = call(PROMPT.replace("{chars}", chars))
        n = 0
        with lock:
            for c in batch:
                clean = [x for x in (valid(c, w) for w in (got.get(c) or [])) if x]
                # 같은 말이 두 번, 이미 캐시에 있던 말은 뺀다
                seen, keep = set(), []
                for h, mean, note in (cache.get(c) or []) + clean:
                    if h in seen:
                        continue
                    seen.add(h)
                    keep.append([h, mean, note])
                if len(keep) < 3:
                    continue          # 3개를 못 채우면 다음 실행에서 다시 받는다
                cache[c] = keep[:6]
                n += 1
            json.dump(cache, open(CACHE, "w"), ensure_ascii=False, indent=0)
            print("batch", batch[0], "saved", n, "/", len(batch), "/ cache", len(cache), flush=True)

    with cf.ThreadPoolExecutor(max_workers=workers) as ex:
        list(ex.map(work, batches))
    print("cache chars", len(cache))


if __name__ == "__main__":
    main()
