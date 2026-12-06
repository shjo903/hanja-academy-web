"""한자끝판왕 · 🀄 한자어 한짝(6쌍 줄긋기 · 글자 수 맞춤 타임어택) 실제 화면 검증

   python3 tools/verify_match_line.py
   - 좌 6장 ↔ 우 6장, 차례로 눌러야 초록 선이 그어지는지
   - 틀리면 빨간 흔들림 + 시간 1초·점수 5점 감점
   - 6쌍을 다 이으면 다음 판이 깔리고 그 판 글자 수로 시간이 다시 계산되는지
   - 시간이 다 되면 결과 화면(끝낸 판 수)으로 넘어가는지
   - 화면 캡처: downloads/hanja-deploy/match_line_phone.png, match_line_tablet.png
"""
import os
from playwright.sync_api import sync_playwright

APP = "file:///workspace/work/hanja-academy-web/index.html"
OUT = "/workspace/downloads/hanja-deploy"
errors = []
results = []


def check(name, cond, extra=""):
    results.append((name, bool(cond), extra))
    print(("PASS " if cond else "FAIL ") + name + ("  — " + str(extra) if extra else ""))


def main():
    os.makedirs(OUT, exist_ok=True)
    with sync_playwright() as p:
        b = p.chromium.launch(args=["--no-sandbox", "--allow-file-access-from-files"])
        ctx = b.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=2,
                            is_mobile=True, has_touch=True)
        pg = ctx.new_page()
        pg.on("pageerror", lambda e: errors.append("pageerror: " + str(e)))
        pg.on("console", lambda m: errors.append("console: " + m.text) if m.type == "error" else None)
        pg.goto(APP + "#/game/match")
        pg.wait_for_timeout(900)

        st = pg.evaluate("document.getElementById('gameRoot').__st2")
        check("왼쪽 한자어 6장", len(st["left"]) == 6, [x["hanja"] for x in st["left"]])
        check("오른쪽 뜻 6장", len(st["right"]) == 6, [x["mean"] for x in st["right"]])
        check("같은 줄에 같은 짝 없음", all(st["left"][i]["pair"] != st["right"][i]["pair"] for i in range(6)))
        info = pg.inner_text(".gtop .info")
        check("한 줄 머리에 판·글자 수·시간", "1판" in info and "자" in info and "초" in info, info)
        want = max(12, min(24, round(9 + 0.15 * st["chars"] + 1e-9, 1)))
        check("판 시간 = 9 + 0.15 × 글자수", abs(st["boardMs"] / 1000.0 - want) < 0.051,
              "%s자 → %s초 (기대 %s)" % (st["chars"], st["boardMs"] / 1000.0, want))
        t0 = pg.inner_text("#gmTime")
        pg.wait_for_timeout(420)
        check("0.1초 타이머가 줄어든다", float(pg.inner_text("#gmTime")) < float(t0),
              "%s → %s" % (t0, pg.inner_text("#gmTime")))

        # 정답 한 쌍
        pair0 = st["left"][0]["pair"]
        ri = [i for i, x in enumerate(st["right"]) if x["pair"] == pair0][0]
        pg.click('#gameRoot [data-mm="a"][data-mi="0"]')
        pg.wait_for_timeout(120)
        check("한 장만 고르면 선 없음", pg.eval_on_selector_all("#gameRoot .mzl-line", "e=>e.length") == 0)
        pg.click('#gameRoot [data-mm="b"][data-mi="%d"]' % ri)
        pg.wait_for_timeout(280)
        check("정답 = 두 장 초록 + 초록 선 1줄",
              pg.eval_on_selector_all("#gameRoot .mm.on", "e=>e.length") == 2 and
              pg.eval_on_selector_all("#gameRoot .mzl-line", "e=>e.length") == 1,
              [pg.eval_on_selector_all("#gameRoot .mm.on", "e=>e.length"),
               pg.eval_on_selector_all("#gameRoot .mzl-line", "e=>e.length")])
        check("짝 1쌍 = 10점", pg.inner_text("#gmScore") == "10", pg.inner_text("#gmScore"))
        check("맞힌 카드는 다시 못 누름",
              pg.eval_on_selector('#gameRoot [data-mm="a"][data-mi="0"]', "e=>e.disabled") is True)
        pg.screenshot(path=os.path.join(OUT, "match_line_phone.png"))

        # 오답
        li = [i for i, x in enumerate(st["left"]) if x["pair"] != pair0][0]
        bad = [i for i, x in enumerate(st["right"]) if x["pair"] != st["left"][li]["pair"]][0]
        before = float(pg.inner_text("#gmTime"))
        pg.click('#gameRoot [data-mm="a"][data-mi="%d"]' % li)
        pg.wait_for_timeout(100)
        pg.click('#gameRoot [data-mm="b"][data-mi="%d"]' % bad)
        pg.wait_for_timeout(120)
        check("오답 = 빨간 흔들림 2장", pg.eval_on_selector_all("#gameRoot .mm.bad", "e=>e.length") == 2)
        check("오답 = 시간 −1초", before - float(pg.inner_text("#gmTime")) >= 0.8,
              "%.2f → %.2f" % (before, float(pg.inner_text("#gmTime"))))
        check("오답 = 점수 −5", pg.inner_text("#gmScore") == "5", pg.inner_text("#gmScore"))
        pg.wait_for_timeout(420)
        check("오답 뒤 다시 고를 수 있음", pg.eval_on_selector_all("#gameRoot .mm.on", "e=>e.length") == 2)

        # 남은 5쌍 → 다음 판
        for x in st["left"]:
            if x["pair"] == pair0:
                continue
            lix = [i for i, y in enumerate(st["left"]) if y["pair"] == x["pair"]][0]
            rix = [i for i, y in enumerate(st["right"]) if y["pair"] == x["pair"]][0]
            pg.click('#gameRoot [data-mm="a"][data-mi="%d"]' % lix)
            pg.click('#gameRoot [data-mm="b"][data-mi="%d"]' % rix)
            pg.wait_for_timeout(150)
        pg.wait_for_timeout(1200)
        st2 = pg.evaluate("document.getElementById('gameRoot').__st2")
        check("6쌍 완성 → 2판", st2["boardNo"] == 2 and st2["boards"] == 1, [st2["boardNo"], st2["boards"]])
        check("새 판도 6쌍 · 선 초기화",
              len(st2["left"]) == 6 and len(st2["links"]) == 0, [len(st2["left"]), len(st2["links"])])
        check("앞 판과 다른 한자어",
              not ({x["hanja"] for x in st2["left"]} & {x["hanja"] for x in st["left"]}))
        want2 = max(12, min(24, round(9 + 0.15 * st2["chars"] + 1e-9, 1)))
        check("새 판도 글자 수 맞춤 시간", abs(st2["boardMs"] / 1000.0 - want2) < 0.051,
              "%s자 → %s초" % (st2["chars"], st2["boardMs"] / 1000.0))
        check("판 완성 보너스", st2["score"] > 20, st2["score"])
        pg.screenshot(path=os.path.join(OUT, "match_line_board2_phone.png"))

        # 시간 종료 → 결과
        pg.evaluate("document.getElementById('gameRoot').__st2.leftMs = 240")
        pg.wait_for_timeout(700)
        res = pg.query_selector("#gameRoot .gresult")
        check("시간 종료 → 결과 화면", res is not None)
        if res:
            txt = pg.inner_text("#gameRoot .gresult")
            check("결과 = 끝낸 판 수", "판" in txt and "쌍" in txt, txt[:90].replace("\n", " "))
            pg.screenshot(path=os.path.join(OUT, "match_line_result_phone.png"))
        pg.click('[data-gact="again"]')
        pg.wait_for_timeout(500)
        st3 = pg.evaluate("document.getElementById('gameRoot').__st2")
        check("한 번 더 = 새 6쌍", len(st3["left"]) == 6 and st3["boards"] == 0, [len(st3["left"]), st3["boards"]])

        # 태블릿 가로
        ctx2 = b.new_context(viewport={"width": 1180, "height": 820})
        pg2 = ctx2.new_page()
        pg2.on("pageerror", lambda e: errors.append("tablet pageerror: " + str(e)))
        pg2.goto(APP + "#/game/match")
        pg2.wait_for_timeout(800)
        s2 = pg2.evaluate("document.getElementById('gameRoot').__st2")
        for x in s2["left"][:3]:
            lix = [i for i, y in enumerate(s2["left"]) if y["pair"] == x["pair"]][0]
            rix = [i for i, y in enumerate(s2["right"]) if y["pair"] == x["pair"]][0]
            pg2.click('#gameRoot [data-mm="a"][data-mi="%d"]' % lix)
            pg2.click('#gameRoot [data-mm="b"][data-mi="%d"]' % rix)
            pg2.wait_for_timeout(150)
        check("태블릿 가로 넘침 없음", pg2.evaluate("document.documentElement.scrollWidth") <= 1181,
              pg2.evaluate("document.documentElement.scrollWidth"))
        pg2.screenshot(path=os.path.join(OUT, "match_line_tablet.png"))

        check("콘솔·페이지 오류 없음", not errors, errors[:4])
        b.close()

    ok = sum(1 for _, o, _ in results if o)
    print("\n결과: %d / %d 통과" % (ok, len(results)))
    for n, o, d in results:
        if not o:
            print("  실패:", n, d)
    return 0 if ok == len(results) else 1


if __name__ == "__main__":
    raise SystemExit(main())
