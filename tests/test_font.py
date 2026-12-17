# -*- coding: utf-8 -*-
"""한자끝판왕 — 한자 글꼴(Yuji Syuku) 검사 (2026-12-17).

원장님 지시: "한자 표시 폰트를 전부 Yuji Syuku(단정한 서예 붓글씨)로".

화면마다 한자가 담긴 요소를 전부 훑어서
  1) 글꼴이 YujiSyuku(또는 그 대체 HanjaFallback)인지,
  2) 두 글꼴 파일이 실제로 내려와 쓰였는지,
  3) 콘솔 오류가 없는지
를 본다. 새 화면을 만들면서 글꼴 지정을 빠뜨리면 여기서 걸린다.

실행:  LD_LIBRARY_PATH=/workspace/.pwlibs/root/usr/lib/x86_64-linux-gnu:/workspace/work/tamsa-mobile-check/libs \
       python3 tests/test_font.py
"""
import functools
import http.server
import os
import socketserver
import sys
import threading

from playwright.sync_api import sync_playwright

HERE = os.path.dirname(os.path.abspath(__file__))
APP = os.path.dirname(HERE)
PORT = 8837
CHROME = os.environ.get("CHROME_BIN", "/workspace/.cache/ms-playwright/chromium-1255/chrome-linux64/chrome")
fails = []


def ok(name, cond, extra=""):
    print(("PASS " if cond else "FAIL ") + name + (("  — " + str(extra)) if extra and not cond else ""))
    if not cond:
        fails.append(name)


class Q(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a):
        pass


HANJA_SCAN = """() => {
  const isHan = ch => { const c = ch.codePointAt(0); return (c>=0x3400&&c<=0x9FFF)||(c>=0xF900&&c<=0xFAFF); };
  const out = []; let n = 0;
  for (const el of document.querySelectorAll('body *')) {
    if (el.children.length) continue;
    const t = (el.textContent||'').trim();
    if (!t || ![...t].some(isHan)) continue;
    const s = getComputedStyle(el);
    if (s.display==='none' || s.visibility==='hidden' || !el.getBoundingClientRect().width) continue;
    n++;
    if (!s.fontFamily.includes('YujiSyuku') && !s.fontFamily.includes('HanjaFallback'))
      out.push({cls:(el.className||'').toString().slice(0,50), txt:t.slice(0,20), fam:s.fontFamily.slice(0,70)});
  }
  return {n, bad: out};
}"""


def main():
    socketserver.TCPServer.allow_reuse_address = True
    httpd = socketserver.TCPServer(("127.0.0.1", PORT), functools.partial(Q, directory=APP))
    threading.Thread(target=httpd.serve_forever, daemon=True).start()
    errors = []
    try:
        with sync_playwright() as p:
            b = p.chromium.launch(executable_path=CHROME, args=["--no-sandbox"])
            pg = b.new_page(viewport={"width": 1024, "height": 768})
            pg.on("console", lambda m: m.type == "error" and errors.append(m.text))
            pg.goto(f"http://127.0.0.1:{PORT}/", wait_until="load")
            pg.wait_for_timeout(900)
            fonts = pg.evaluate("[...document.fonts].map(f=>f.family+':'+f.status)")
            ok("YujiSyuku 글꼴이 쓰였다", "YujiSyuku:loaded" in fonts, fonts)

            for route in ("#/", "#/char/" + "醉", "#/dict/like", "#/packs"):
                pg.goto(f"http://127.0.0.1:{PORT}/{route}")
                pg.wait_for_timeout(800)
                r = pg.evaluate(HANJA_SCAN)
                ok(f"{route} 한자 {r['n']}개 모두 Yuji", not r["bad"], r["bad"][:4])
            # 대체 글꼴 — Yuji 에 없는 한자(說·畵)가 있는 화면에서 실제로 내려오는지
            pg.goto(f"http://127.0.0.1:{PORT}/#/dict/like")
            pg.wait_for_timeout(1200)
            ok("대체 글꼴 파일도 내려왔다",
               "HanjaFallback:loaded" in pg.evaluate("[...document.fonts].map(f=>f.family+':'+f.status)"))
            # 고딕으로 바꾸면 한자까지 고딕(서랍 기능이 살아 있는지)
            pg.goto(f"http://127.0.0.1:{PORT}/#/tax")
            pg.wait_for_timeout(900)
            pg.evaluate("document.body.classList.add('gothic')")
            fam = pg.evaluate("getComputedStyle(document.querySelector('.hz .hc')).fontFamily")
            ok("고딕 전환은 그대로 동작", "YujiSyuku" not in fam, fam)
            b.close()
    finally:
        httpd.shutdown()
    ok("콘솔 오류 없음", not errors, errors[:3])
    print("실패", len(fails))
    sys.exit(0 if not fails else 1)


if __name__ == "__main__":
    main()
