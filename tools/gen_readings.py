# -*- coding: utf-8 -*-
"""한자어에 등장하지만 분류표에 없는 낱자의 음을 채운다(읽기 계산용)."""
import json
import os
import time
import urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
KEY = open("/workspace/.config/pickle/gemini_api_key").read().strip()
URL = "https://generativelanguage.googleapis.com/v1beta/models/gemini-flash-lite-latest:generateContent"
OUT = os.path.join(HERE, "read_extra.json")


def call(chars, tries=6):
    p = ("다음 한자들의 한국어 음(한 글자)을 JSON으로 답해라. "
         "예: {\"世\":\"세\",\"界\":\"계\"}. 설명 없이 JSON만.\n" + chars)
    body = json.dumps({"contents": [{"parts": [{"text": p}]}],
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
            print("retry", i, e)
            time.sleep(2 + 2 * i)
    return {}


def main():
    chars = open(os.path.join(HERE, "read_chars.txt")).read().strip()
    cur = json.load(open(OUT)) if os.path.exists(OUT) else {}
    todo = [c for c in chars if c not in cur]
    for i in range(0, len(todo), 120):
        d = call("".join(todo[i:i + 120]))
        ok = 0
        for k, v in d.items():
            if isinstance(v, str) and len(v) == 1 and "가" <= v <= "힣":
                cur[k] = v
                ok += 1
        json.dump(cur, open(OUT, "w"), ensure_ascii=False, indent=0)
        print(i, ok, "/", len(d), "total", len(cur), flush=True)


if __name__ == "__main__":
    main()
