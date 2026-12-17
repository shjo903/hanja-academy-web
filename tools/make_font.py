# -*- coding: utf-8 -*-
"""한자 글씨체(assets/fonts/hanja-brush.woff2) 만들기 — 2026-12-07.

2026-12-17 부터 앱의 한자 글꼴은 Yuji Syuku 다 — tools/make_font_yuji.py 를 쓴다.
이 스크립트는 옛 굵은 명조(Noto Serif CJK KR Black)본이 다시 필요할 때만 쓰는 기록용이다.

원장님 지시(#34485): "한자 표시 폰트를 지금보다 더 굵고 힘 있는 서예(붓글씨/해서체·궁서/명조 계열) 느낌으로".

- 원본: Noto Serif CJK KR Black (OFL, 24MB) — 굵은 명조(해서) 계열이라 노안에도 획이 또렷하다.
- 앱에 나오는 한자(대략 2,100자)만 골라 woff2 로 담는다(약 450KB).
- 한글은 담지 않는다. CSS 의 unicode-range 로 한자에만 걸리므로 한글·영문은 기존 글꼴을 쓴다.

준비: pip install fonttools brotli
실행:
    python3 tools/make_font.py                 # 원본이 없으면 내려받아 만든다
    python3 tools/make_font.py --src /path/NotoSerifCJKkr-Black.otf
"""
import glob
import os
import re
import subprocess
import sys
import urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
APP = os.path.dirname(HERE)
OUT = os.path.join(APP, "assets", "fonts", "hanja-brush.woff2")
CACHE = os.path.join(APP, "..", "..", "tmp", "NotoSerifCJKkr-Black.otf")
SRC_URL = "https://raw.githubusercontent.com/notofonts/noto-cjk/main/Serif/OTF/Korean/NotoSerifCJKkr-Black.otf"

CJK = ((0x3400, 0x9FFF), (0xF900, 0xFAFF), (0x3000, 0x303F), (0xFF00, 0xFFEF))


def charset():
    chars = set()
    for p in glob.glob(os.path.join(APP, "data", "*.js")) + glob.glob(os.path.join(APP, "js", "*.js")):
        with open(p, encoding="utf-8") as f:
            for ch in f.read():
                o = ord(ch)
                if any(a <= o <= b for a, b in CJK):
                    chars.add(ch)
    return "".join(sorted(chars))


def main():
    src = None
    if "--src" in sys.argv:
        src = sys.argv[sys.argv.index("--src") + 1]
    if not src:
        if os.path.exists(CACHE):
            src = CACHE
        else:
            os.makedirs(os.path.dirname(CACHE), exist_ok=True)
            print("내려받는 중:", SRC_URL)
            urllib.request.urlretrieve(SRC_URL, CACHE)
            src = CACHE
    text = charset()
    txt = os.path.join(os.path.dirname(CACHE), "hanja-charset.txt")
    with open(txt, "w", encoding="utf-8") as f:
        f.write(text)
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    subprocess.check_call([sys.executable, "-m", "fontTools.subset", src,
                           "--text-file=" + txt, "--flavor=woff2",
                           "--layout-features=", "--no-hinting", "--desubroutinize",
                           "--output-file=" + OUT])
    print("만들었다:", OUT, os.path.getsize(OUT) // 1024, "KB ·", len(text), "자")


if __name__ == "__main__":
    main()
