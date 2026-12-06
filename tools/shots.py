# -*- coding: utf-8 -*-
"""보고용 스크린샷 생성 — screens/ 에 폰(390×844)·태블릿 가로(1180×820) 화면을 저장한다.
사용: python3 tools/shots.py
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

import test_ui as T  # noqa: E402  (조용한 서버 핸들러·크롬 경로를 그대로 쓴다)
from playwright.sync_api import sync_playwright  # noqa: E402

PORT = 8820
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
            pg.evaluate("window.scrollTo(0,0)")   # 붙박이 머리가 화면 가운데 찍히지 않게
            pg.wait_for_timeout(150)
            pg.screenshot(path=os.path.join(SCREENS, name + ".png"), full_page=True)
            print(name, "errors:", errs)
            ctx.close()

        grab(390, 844, "#/", "01_home_phone")
        grab(390, 844, "#/char/" + quote("木"), "02_char_mok_phone")
        grab(390, 844, "#/char/" + quote("休"), "02b_char_hu_phone")
        grab(390, 844, "#/char/" + quote("木"), "03_char_panel_phone",
             lambda pg: (pg.click('.node[data-c="沐"]'), pg.wait_for_timeout(400)))
        grab(390, 844, "#/quiz/combo", "04_quiz_combo_phone",
             lambda pg: (pg.click("[data-act=showparts]"), pg.wait_for_timeout(300)))
        grab(390, 844, "#/quiz/words", "05_quiz_words_phone")
        grab(390, 844, "#/quiz/context", "06_quiz_ctx_phone")
        grab(390, 844, "#/games", "07_games_phone")
        grab(390, 844, "#/game/combo", "08_game_combo_phone")
        grab(390, 844, "#/game/match", "09_game_match_phone")
        grab(390, 844, "#/stories", "10_stories_phone")
        grab(390, 844, "#/review", "11_review_phone")
        grab(390, 844, "#/", "15_sound_tab_phone", lambda pg: pg.click('[data-act=kind][data-v=sound]'))
        grab(390, 844, "#/", "17_grade8_phone", lambda pg: pg.click('[data-act=grade][data-v="8"]'))
        grab(1180, 820, "#/", "12_home_tablet")
        grab(1180, 820, "#/char/" + quote("靑"), "13_char_cheong_tablet")
        grab(1180, 820, "#/quiz/combo", "14_quiz_tablet")
        # 다단계·정N각형 마인드맵 (폰·태블릿)
        grab(390, 844, "#/char/" + quote("足"), "18_char_jok_phone")
        grab(1180, 820, "#/char/" + quote("足"), "18b_char_jok_tablet")
        grab(390, 844, "#/char/" + quote("木"), "19_char_mok_mind_phone")
        grab(1180, 820, "#/char/" + quote("木"), "19b_char_mok_mind_tablet")
        grab(390, 844, "#/char/" + quote("靑"), "20_char_cheong_phone")
        grab(1180, 820, "#/char/" + quote("靑"), "20b_char_cheong_tablet")
        grab(390, 844, "#/char/" + quote("酒"), "21_char_jiu_hub_phone")
        grab(1180, 820, "#/char/" + quote("酒"), "21b_char_jiu_hub_tablet")
        grab(390, 844, "#/char/" + quote("足"), "22_char_jok_reveal_phone",
             lambda pg: (pg.click('.node[data-c="路"]'), pg.wait_for_timeout(350)))
        grab(390, 844, "#/char/" + quote("酒"), "23_fun_panel_phone",
             lambda pg: (pg.click('.node[data-c="醉"]'), pg.wait_for_timeout(250),
                         pg.click('.node[data-c="醉"]'), pg.wait_for_timeout(450)))
        # 2026-12-05 피드백: 줄 옆 부품 칩 · 한자어 클릭 공개
        grab(390, 844, "#/char/" + quote("木"), "24_mind_labels_mok_phone")
        grab(390, 844, "#/char/" + quote("足"), "25_mind_labels_jok_phone")
        grab(390, 844, "#/char/" + quote("酒"), "26_word_hidden_phone",
             lambda pg: (pg.click('.node[data-c="醉"]'), pg.wait_for_timeout(250),
                         pg.click('.node[data-c="醉"]'), pg.wait_for_timeout(450)))
        grab(390, 844, "#/char/" + quote("酒"), "27_word_reveal_phone",
             lambda pg: (pg.click('.node[data-c="醉"]'), pg.wait_for_timeout(250),
                         pg.click('.node[data-c="醉"]'), pg.wait_for_timeout(450),
                         pg.click('.wcard[data-h="醉客"]'), pg.wait_for_timeout(350)))
        grab(1180, 820, "#/char/" + quote("酒"), "28_word_reveal_tablet",
             lambda pg: (pg.click('.node[data-c="醉"]'), pg.wait_for_timeout(250),
                         pg.click('.node[data-c="醉"]'), pg.wait_for_timeout(450),
                         pg.click('[data-act=wordall]'), pg.wait_for_timeout(350)))
        # 2026-12-05 피드백: 醉 한자어를 빈출 우선(마취·만취·자아도취·취중진담)으로 바꾼 뒤 — 첫 낱자어(麻醉)를 펼친 화면
        grab(390, 844, "#/char/" + quote("酒"), "29_word_reveal_anesthesia_phone",
             lambda pg: (pg.click('.node[data-c="醉"]'), pg.wait_for_timeout(250),
                         pg.click('.node[data-c="醉"]'), pg.wait_for_timeout(450),
                         pg.click('.wcard[data-h="麻醉"]'), pg.wait_for_timeout(350)))
        # 2026-12-05 22:53 피드백: 교과서 어휘 우선(蜂은 蜂起부터 · 水는 水分부터)
        # 2026-12-05 23:07 피드백: 마인드맵 아래 상세 패널 하나로 정리(접힘 설명 없음)
        grab(390, 844, "#/char/" + quote("蜂"), "30_char_bee_phone")
        grab(390, 844, "#/char/" + quote("水"), "31_char_water_phone")
        # 깔끔해진 글자 화면 + 졸라맨 낙서(木·酒·醉)
        grab(390, 844, "#/char/" + quote("木"), "34_simple_mok_phone")
        grab(390, 844, "#/char/" + quote("醉"), "35_simple_zui_phone")
        grab(1180, 820, "#/char/" + quote("木"), "36_simple_mok_tablet")

        # 2026-12-05 23:37 피드백: 한자어 옆 영단어 + 🔊(중국어·일본어), 원글자도 영단어 + 🔊
        grab(390, 844, "#/char/" + quote("酒"), "38_word_speech_phone",
             lambda pg: (pg.click('.node[data-c="醉"]'), pg.wait_for_timeout(250),
                         pg.click('.node[data-c="醉"]'), pg.wait_for_timeout(450),
                         pg.click('.wcard[data-h="麻醉"]'), pg.wait_for_timeout(350)))
        grab(1180, 820, "#/char/" + quote("酒"), "39_word_speech_tablet",
             lambda pg: (pg.click('.node[data-c="醉"]'), pg.wait_for_timeout(250),
                         pg.click('.node[data-c="醉"]'), pg.wait_for_timeout(450),
                         pg.click('.wcard[data-h="麻醉"]'), pg.wait_for_timeout(350)))
        grab(390, 844, "#/char/" + quote("醉"), "40_char_speech_phone")
        grab(390, 844, "#/char/" + quote("木"), "41_char_speech_mok_phone")

        # 2026-12-06 사용자 지시: 원글자 여러 뜻(훈)+영단어, 세 언어 소리 버튼 신호등 색(중빨·일노·영초)
        grab(390, 844, "#/char/" + quote("日"), "42_char_senses_phone")
        grab(1180, 820, "#/char/" + quote("日"), "42b_char_senses_tablet")
        grab(390, 844, "#/char/" + quote("金"), "43_char_senses_three_phone")
        grab(390, 844, "#/char/" + quote("酒"), "44_char_senses_panel_phone",
             lambda pg: (pg.click('.node[data-c="醉"]'), pg.wait_for_timeout(250),
                         pg.click('.node[data-c="醉"]'), pg.wait_for_timeout(450)))
        grab(390, 844, "#/char/" + quote("足"), "45_char_senses_jok_phone")
        grab(390, 844, "#/char/" + quote("火"), "46_char_senses_none_phone")

        # 이야기 카드 중 새로 넣은 교과서 어휘 썰 두 장만 카드 단위로 크게
        ctxs = b.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=2)
        pgs = ctxs.new_page()
        pgs.goto("http://127.0.0.1:%d/index.html#/stories" % PORT, wait_until="networkidle")
        pgs.wait_for_timeout(400)
        items = pgs.query_selector_all(".sitem")
        for idx, name in [(len(items) - 2, "32_story_bee_phone"), (len(items) - 1, "33_story_rain_phone")]:
            items[idx].screenshot(path=os.path.join(SCREENS, name + ".png"))
            print(name, "captured")
        ctxs.close()
        b.close()
    srv.shutdown()


if __name__ == "__main__":
    main()
