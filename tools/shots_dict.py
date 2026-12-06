# -*- coding: utf-8 -*-
"""보고용 스크린샷 — 2026-12-06 원장님 정리 자료(비슷한 글자·헷갈리는 말·소리글자·81칸) 반영분.
폰 390×844 · 데스크톱 1440×900 두 크기로 찍어 screens/ 에 남긴다.
사용: python3 tools/shots_dict.py
"""
import functools
import http.server
import os
import socketserver
import sys
import threading
from urllib.parse import quote

HERE = os.path.dirname(os.path.abspath(__file__))
APP = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(APP, "tests"))

import test_ui as T  # noqa: E402
from playwright.sync_api import sync_playwright  # noqa: E402

PORT = 8821
SCREENS = os.path.join(APP, "screens")


def main():
    os.makedirs(SCREENS, exist_ok=True)
    handler = functools.partial(T._Quiet, directory=APP)
    socketserver.TCPServer.allow_reuse_address = True
    srv = socketserver.TCPServer(("127.0.0.1", PORT), handler)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    with sync_playwright() as p:
        kwargs = {"args": ["--no-sandbox", "--disable-dev-shm-usage", "--disable-gpu"],
                  "env": dict(os.environ, LD_LIBRARY_PATH=T.find_libs())}
        chrome = T.find_chrome()
        if chrome:
            kwargs["executable_path"] = chrome
        b = p.chromium.launch(**kwargs)

        def grab(w, h, path, name, act=None):
            ctx = b.new_context(viewport={"width": w, "height": h}, device_scale_factor=2)
            pg = ctx.new_page()
            errs = []
            pg.on("pageerror", lambda e: errs.append(str(e)))
            pg.goto("http://127.0.0.1:%d/index.html%s" % (PORT, path), wait_until="networkidle")
            pg.wait_for_timeout(400)
            if act:
                act(pg)
                pg.wait_for_timeout(450)
            pg.evaluate("window.scrollTo(0,0)")
            pg.wait_for_timeout(150)
            pg.screenshot(path=os.path.join(SCREENS, name + ".png"), full_page=True)
            print(name, "errors:", errs)
            ctx.close()

        # 홈 · 사전 네 갈래
        grab(390, 844, "#/", "50_dict_home_phone", lambda pg: pg.click('[data-act=kind][data-v=like]'))
        grab(1440, 900, "#/", "50b_dict_home_desktop", lambda pg: pg.click('[data-act=kind][data-v=like]'))
        # 비슷한 글자 — 목록과 상세(持·特·待·侍)
        grab(390, 844, "#/dict/like", "51_dict_like_phone")
        grab(390, 844, "#/dict/like/ji", "52_dict_like_detail_phone")
        grab(390, 844, "#/dict/like/myeong", "52b_dict_like_myeong_phone")
        grab(1440, 900, "#/dict/like", "51b_dict_like_desktop")
        # 헷갈리는 말
        grab(390, 844, "#/dict/trap", "53_dict_trap_phone")
        grab(390, 844, "#/dict/trap/cheongmun", "53b_dict_trap_cheongmun_phone")
        grab(390, 844, "#/dict/trap/sa", "53c_dict_trap_multi_phone")
        grab(1440, 900, "#/dict/trap/cheongmun", "53d_dict_trap_desktop")
        # 소리글자 모음
        grab(390, 844, "#/dict/head", "54_dict_head_phone")
        grab(390, 844, "#/dict/head/" + quote("可"), "54b_dict_head_ga2_phone")
        grab(390, 844, "#/dict/head/" + quote("叚"), "54c_dict_head_ga_phone")
        grab(1440, 900, "#/dict/head/" + quote("工"), "54d_dict_head_desktop")
        # 81칸 주제 묶음
        grab(390, 844, "#/dict/pack", "55_dict_pack_phone")
        grab(390, 844, "#/dict/pack/" + quote("81칸 벌레충"), "55b_dict_pack_chung_phone",
             lambda pg: pg.click('.pcell[data-c="蟲"]'))
        grab(390, 844, "#/dict/pack/" + quote("81칸 고기육"), "55c_dict_pack_yuk_phone",
             lambda pg: pg.click('.pcell[data-c="腦"]'))
        grab(1440, 900, "#/dict/pack/" + quote("81칸 물 수"), "55d_dict_pack_desktop")
        # 새로 더한 글자 카드(원장님 썰)
        for ch, name in [("肉", "56_char_meat_phone"), ("病", "56b_char_byeong_phone"),
                         ("醫", "56c_char_ui_phone"), ("習", "56d_char_seup_phone"),
                         ("雇", "56e_char_go_phone"), ("鳥", "56f_char_jo_phone")]:
            grab(390, 844, "#/char/" + quote(ch), name)
        grab(1440, 900, "#/char/" + quote("醫"), "56g_char_ui_desktop")
        # 이야기 카드(블로그에서 옮긴 썰)
        grab(390, 844, "#/stories", "57_stories_material_phone")
        b.close()
    srv.shutdown()


if __name__ == "__main__":
    main()
