# -*- coding: utf-8 -*-
"""한자 글씨체를 Yuji Syuku(단정한 서예 붓글씨)로 만든다 — 2026-12-17.

원장님 지시: "한자끝판왕 앱 폰트를 Yuji Syuku 로 전부 바꿔라".
샘플 4종(`work/hanja_fonts_test/`) 가운데 `2_YujiSyuku_단정서예.ttf` 를 고르셨다.

만드는 것 두 개 — 둘 다 `assets/fonts/` 에 넣는다.
  1) yuji-syuku.woff2      — Yuji Syuku 에서 이 앱에 나오는 글자만 골라 담은 것(약 1.2MB).
                             CSS unicode-range 로 한자에만 걸리므로 한글·영문은 원래 글꼴 그대로.
  2) hanja-fallback.woff2  — Yuji Syuku(일본 서체)에 아예 없는 한자 76자를 Noto Serif CJK KR
                             Regular 로 담은 것(약 20KB). 說·內·歲·稅·戶·畵 와 부수 모양
                             亻·扌·氵·辶·艹·忄 따위. 이 글자만 두 번째 글꼴로 넘어간다.

글꼴 파일은 Google Fonts 에서 매번 받지 않고 앱 안에 넣는다 —
  · 설치형(PWA)·태블릿에서 인터넷이 끊겨도 한자가 그대로 보인다.
  · 첫 화면에서 바깥 도메인(gstatic)을 기다리지 않는다.

준비: pip install fonttools brotli
실행:
    python3 tools/make_font_yuji.py
    python3 tools/make_font_yuji.py --src /path/YujiSyuku-Regular.ttf --fallback-src /path/NotoSerifCJKkr-Regular.ttf
"""
import glob
import os
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
APP = os.path.dirname(HERE)
FONTS = os.path.join(APP, "assets", "fonts")
OUT_MAIN = os.path.join(FONTS, "yuji-syuku.woff2")
OUT_FALLBACK = os.path.join(FONTS, "hanja-fallback.woff2")
TMP = os.path.join(APP, "tmp", "font")

# 원본 후보 — 앞에서부터 있는 것을 쓴다.
SRC_CANDIDATES = [
    os.path.join(APP, "..", "hanja_fonts_test", "2_YujiSyuku_단정서예.ttf"),
    os.path.join(APP, "..", "..", "fonts", "YujiSyuku-Regular.ttf"),
]
FALLBACK_CANDIDATES = [
    "/usr/share/fonts/pickle-hwp/NotoSerifCJKkr-Regular.ttf",
    os.path.join(APP, "..", "..", "tmp", "NotoSerifCJKkr-Black.otf"),
]

CJK = ((0x3400, 0x9FFF), (0xF900, 0xFAFF), (0x3000, 0x303F), (0xFF00, 0xFFEF))


def pick(arg, candidates, what):
    if arg:
        return arg
    for p in candidates:
        if os.path.exists(p):
            return os.path.abspath(p)
    sys.exit(what + " 원본을 찾지 못했다: " + " / ".join(candidates))


def charset():
    """앱(data/*.js + js/*.js)에 실제로 나오는 CJK 글자 전부."""
    chars = set()
    for p in glob.glob(os.path.join(APP, "data", "*.js")) + glob.glob(os.path.join(APP, "js", "*.js")):
        with open(p, encoding="utf-8") as f:
            for ch in f.read():
                o = ord(ch)
                if any(a <= o <= b for a, b in CJK):
                    chars.add(ch)
    return "".join(sorted(chars))


def subset(src, text, out):
    os.makedirs(os.path.dirname(out), exist_ok=True)
    os.makedirs(TMP, exist_ok=True)
    txt = os.path.join(TMP, os.path.basename(out) + ".txt")
    with open(txt, "w", encoding="utf-8") as f:
        f.write(text)
    subprocess.check_call([sys.executable, "-m", "fontTools.subset", src,
                           "--text-file=" + txt, "--flavor=woff2",
                           "--layout-features=", "--no-hinting", "--desubroutinize",
                           "--output-file=" + out])
    return os.path.getsize(out)


def main():
    src = pick(sys.argv[sys.argv.index("--src") + 1] if "--src" in sys.argv else None,
               SRC_CANDIDATES, "Yuji Syuku")
    fb_src = pick(sys.argv[sys.argv.index("--fallback-src") + 1] if "--fallback-src" in sys.argv else None,
                  FALLBACK_CANDIDATES, "Noto Serif CJK KR")

    from fontTools.ttLib import TTFont
    text = charset()
    main_cmap = TTFont(src).getBestCmap()
    have = "".join(c for c in text if ord(c) in main_cmap)
    missing = "".join(c for c in text if ord(c) not in main_cmap)

    size_main = subset(src, have, OUT_MAIN)
    size_fb = 0
    if missing:
        fb_cmap = TTFont(fb_src).getBestCmap()
        still = "".join(c for c in missing if ord(c) not in fb_cmap)
        size_fb = subset(fb_src, "".join(c for c in missing if ord(c) in fb_cmap), OUT_FALLBACK)
        print("대체 글꼴로 넘어가는 글자", len(missing), "자:", missing)
        if still:
            print("!! 두 글꼴 모두에 없어 시스템 글꼴로 그려지는 글자:", still)
    print("Yuji Syuku:", OUT_MAIN, size_main // 1024, "KB ·", len(have), "자")
    if size_fb:
        print("대체:", OUT_FALLBACK, size_fb // 1024, "KB ·", len(missing), "자")


if __name__ == "__main__":
    main()
