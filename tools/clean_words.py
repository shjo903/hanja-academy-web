# -*- coding: utf-8 -*-
"""한자어 검수 — gemini 로 '지금도 쓰는 말인지'와 '정확한 읽기'를 받아 걸러 낸다.

  python3 tools/clean_words.py [--workers 5]

결과: tools/words_clean.json  {"글자": [[한자어, 읽기, 뜻, 특징], …]}
  · 실제로 안 쓰는 말(일본식·틀린 표기·지어낸 말)은 뺀다.
  · 읽기는 gemini 값을 쓴다(樂 快樂=쾌락, 樂觀=낙관 같은 다중 음 대응).
"""
import json
import os
import re
import sys
import time
import urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
APP = os.path.dirname(HERE)
OUT = os.path.join(HERE, "words_clean.json")
KEY = open("/workspace/.config/pickle/gemini_api_key").read().strip()
URL = "https://generativelanguage.googleapis.com/v1beta/models/gemini-flash-lite-latest:generateContent"

PROMPT = """아래 한자어들이 오늘날 한국어에서 실제로 쓰이는 말인지 판단해라.
- 실제로 쓰는 말이면 그 말의 한국어 읽기를 적는다(예: 快樂 → 쾌락, 樂園 → 낙원, 六月 → 유월).
- 사전에 없거나, 일본식이거나, 표기가 틀렸거나, 지어낸 말이면 빈 문자열("")을 적는다.
- 다른 설명 없이 JSON 하나만 출력한다. 형식: {"한자어":"읽기", ...}

한자어: {words}
"""


def call(prompt, tries=5):
    body = json.dumps({"contents": [{"parts": [{"text": prompt}]}],
                       "generationConfig": {"temperature": 0, "responseMimeType": "application/json"}}).encode()
    for i in range(tries):
        try:
            req = urllib.request.Request(URL, data=body, headers={
                "Content-Type": "application/json", "x-goog-api-key": KEY})
            out = json.loads(urllib.request.urlopen(req, timeout=120).read().decode())
            txt = out["candidates"][0]["content"]["parts"][0]["text"]
            try:
                return json.loads(txt)
            except Exception:  # noqa: BLE001
                a, b = txt.find("{"), txt.rfind("}")
                return json.loads(txt[a:b + 1])
        except Exception as e:  # noqa: BLE001
            print("retry", i, e, file=sys.stderr)
            time.sleep(2 + 2 * i)
    return {}


def main():
    s = open(os.path.join(APP, "data", "taxonomy.js"), encoding="utf-8").read()
    d = json.loads(s[s.index("=") + 1:].strip().rstrip(";"))
    chars = [c for c in d["chars"] if c.get("w")]
    workers = 5
    if "--workers" in sys.argv:
        workers = int(sys.argv[sys.argv.index("--workers") + 1])

    # 25글자씩(≈125단어) 묶음
    batches = [chars[i:i + 25] for i in range(0, len(chars), 25)]
    lock = __import__("threading").Lock()
    import concurrent.futures as cf

    def work(batch):
        words = []
        for ch in batch:
            for w in ch["w"]:
                if w[0] not in words:
                    words.append(w[0])
        got = call(PROMPT.replace("{words}", ", ".join(words)))
        n = 0
        with lock:
            for ch in batch:
                keep = []
                for w in ch["w"]:
                    rd = got.get(w[0], None)
                    if rd is None:
                        keep.append(w)          # 판단이 없으면 그대로 둔다
                        continue
                    rd = str(rd).strip()
                    if not rd or len(rd) != len(w[0]):
                        continue                # 안 쓰는 말·읽기 불일치 → 뺀다
                    keep.append([w[0], rd, w[2], w[3] if len(w) > 3 else ""])
                if keep:
                    cache[ch["c"]] = keep
                    n += 1
            json.dump(cache, open(OUT, "w"), ensure_ascii=False, indent=0)
            print("batch", batch[0]["c"], "kept chars", n, "/", len(batch), flush=True)

    cache = json.load(open(OUT)) if os.path.exists(OUT) else {}
    todo = [b for b in batches if b[0]["c"] not in cache]
    print("batches", len(batches), "todo", len(todo), flush=True)
    with cf.ThreadPoolExecutor(max_workers=workers) as ex:
        list(ex.map(work, todo))
    print("chars", len(cache))


if __name__ == "__main__":
    main()
