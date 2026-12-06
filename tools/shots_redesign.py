# -*- coding: utf-8 -*-
"""전·후 비교 스크린샷 — 같은 화면을 예전 빌드(tmp/hanja_before)와 지금 빌드에서 찍어 나란히 붙인다.

사용:
    python3 tools/shots_redesign.py            # downloads/hanja-redesign/ 에 저장
"""
import functools
import http.server
import os
import socketserver
import sys
import threading

HERE = os.path.dirname(os.path.abspath(__file__))
APP = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(APP, "tests"))
import test_ui as T  # noqa: E402
from playwright.sync_api import sync_playwright  # noqa: E402

WS = os.path.dirname(os.path.dirname(APP))          # /workspace
OUT = os.path.join(WS, "downloads", "hanja-redesign")
BEFORE = "/workspace/tmp/hanja_before"
PORT_A, PORT_B = 8871, 8872

SHOTS = [
    # (이름, 지금 화면, 예전 화면, 폰/태블릿)
    ("01_char_jok_mindmap", "#/char/%E8%B6%B3", "#/char/%E8%B6%B3", "phone"),
    ("02_char_juu_head", "#/char/%E9%85%92", "#/char/%E9%85%92", "phone"),
    ("03_game_combo", "#/game/combo", "#/game/combo", "phone"),
    ("03b_game_combo_map", "#/game/combo?c=%E8%B6%B3", None, "phone"),
    ("04_game_match", "#/game/match", "#/game/match", "phone"),
    ("05_char_mok_mindmap", "#/char/%E6%9C%A8", "#/char/%E6%9C%A8", "phone"),
    ("06_char_juu_tablet", "#/char/%E9%85%92", "#/char/%E9%85%92", "tablet"),
]


def serve(directory, port):
    handler = functools.partial(T._Quiet, directory=directory)
    socketserver.TCPServer.allow_reuse_address = True
    srv = socketserver.TCPServer(("127.0.0.1", port), handler)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    return srv


def main():
    os.makedirs(OUT, exist_ok=True)
    serve(APP, PORT_A)
    before = os.path.isdir(BEFORE)
    if before:
        serve(BEFORE, PORT_B)
    with sync_playwright() as p:
        kwargs = {"args": ["--no-sandbox", "--disable-dev-shm-usage", "--disable-gpu"],
                  "env": dict(os.environ, LD_LIBRARY_PATH=T.find_libs())}
        ch = T.find_chrome()
        if ch:
            kwargs["executable_path"] = ch
        b = p.chromium.launch(**kwargs)

        def grab(port, path, name, size):
            w, h = (390, 844) if size == "phone" else (1180, 820)
            ctx = b.new_context(viewport={"width": w, "height": h}, device_scale_factor=2)
            pg = ctx.new_page()
            pg.goto("http://127.0.0.1:%d/index.html%s" % (port, path), wait_until="networkidle")
            pg.wait_for_timeout(700)
            pg.screenshot(path=os.path.join(OUT, name + ".png"), full_page=True)
            ctx.close()

        for name, path, old_path, size in SHOTS:
            grab(PORT_A, path, "after_" + name, size)
            if before and old_path:
                grab(PORT_B, old_path, "before_" + name, size)
            print("shot", name)
        b.close()


if __name__ == "__main__":
    main()
