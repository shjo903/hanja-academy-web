# -*- coding: utf-8 -*-
"""한자끝판왕 · 오답 해설 위치·체류 시간·자동 넘김 (2026-12-06)

사용자 지시
  "빈칸의 경우 틀렸을 때 설명이 밑에 있으니 잘 안 읽게 되고 너무 빨리 넘어감.
   단어들을 밀어내고 문제 아래서 설명하고 보는 시간도 조금 늘려 줘 /
   자동넘김 안 되는 것도 있고 해설 볼 때도 자동 넘김되어야 됨"

화면을 만들지 않고 소스 순서·상수로 확인한다(실제 화면은 tests/test_ui.py 가 브라우저로 본다).

실행: python3 tests/test_explain.py
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
APP = os.path.dirname(HERE)
R = []


def check(name, ok, detail=""):
    R.append((name, bool(ok), str(detail)))
    print(("  [PASS] " if ok else "  [FAIL] ") + name + (("  — " + str(detail)[:220]) if detail else ""))


def read(rel):
    return open(os.path.join(APP, rel), encoding="utf-8").read()


def before(text, a, b):
    ia, ib = text.find(a), text.find(b)
    return ia >= 0 and ib >= 0 and ia < ib


def view(src, name, nxt):
    return src[src.index("function " + name + "("):src.index("function " + nxt + "(")]


def test_ui_source():
    print("\n[1] 해설은 문제 바로 아래 · 보기 단추를 밀어낸다")
    ui = read("js/ui.js")

    combo = view(ui, "viewCombo", "comboResult")
    check("② 조합식: 해설(fb)이 보기(opts) 앞", before(combo, "      fb +", "'<div class=\"opts\">'"))
    check("② 조합식: 해설이 문제(qtext) 뒤", before(combo, 'class="qtext"', "      fb +"))

    ctx = view(ui, "viewCtx", "viewStories")
    check("④ 문맥: 해설이 보기(ctxopts) 앞", before(ctx, "      fb +", "'<div class=\"ctxopts\">'"))
    check("④ 문맥: 해설이 문제(qtext) 뒤", before(ctx, '소리는 같은데', "      fb +"))

    check("③ 한자어: 해설에 자동 넘김 줄", "quizAutoHtml()" in view(ui, "viewWords", "wordsResult"))
    check("해설 클래스 qfb(크게)", 'class="fb qfb ' in ui and 'class="fb ok qfb"' in ui)


def test_auto():
    print("\n[2] 정답 확인·오답 해설 자동 넘김")
    ui = read("js/ui.js")
    check("정답 4초 · 오답 해설 11초 상수", "QUIZ_AUTO_OK_MS = 4000" in ui and "QUIZ_AUTO_EXPLAIN_MS = 11000" in ui)
    check("카운트다운 함수", "function armQuizAuto(" in ui and "quizAuto.token" in ui)
    check("조합식: 답 뒤 자동 넘김", "armQuizAuto(ok ? QUIZ_AUTO_OK_MS : QUIZ_AUTO_EXPLAIN_MS" in ui)
    check("문맥: 답 뒤 자동 넘김", "armQuizAuto(cok ? QUIZ_AUTO_OK_MS : QUIZ_AUTO_EXPLAIN_MS" in ui)
    check("한자어: 다 놓으면 자동 넘김", "armQuizAuto(6000" in ui)
    check("화면을 떠나면 타이머 정리", "function route() {\n    clearQuizAuto();" in ui)
    check("[다음]을 먼저 누르면 정리", ui.count("clearQuizAuto(); q.i++") >= 3, ui.count("clearQuizAuto(); q.i++"))

    css = read("assets/app.css")
    check("해설 크게 CSS(.fb.qfb)", ".fb.qfb" in css and ".fb.qfb b" in css and ".qauto" in css)


def test_game():
    print("\n[3] 부수 합체 게임 — 틀리면 정답 식, 맞히면 완성 글자를 2.4초 보여 준다")
    g = read("js/games.js")
    check("틀린 뒤 정답 조합식 공개", "❌ \" + esc(d.formula) + \" = \" + esc(d.target)" in g)
    check("체류 2.4초(2초 이상)", "}, 2400);" in g and "}, 2400);" in g.split("st.lock = true;")[1])
    check("완성 글자 결과 칸", 'class=\"slot result' in g and '" done"' in g)
    check("부품 개수 문구 제거", "· 부품 \" + d.need.length" not in g)
    css = read("assets/app.css")
    check("결과 칸 CSS(.eqline .slot.result)", ".eqline .slot.result" in css)
    check("한 줄 수식(.eqline)", ".eqline{display:flex" in css)


def main():
    print("=" * 60)
    print(" 한자끝판왕 · 해설 위치·체류 시간·자동 넘김 테스트")
    print("=" * 60)
    for fn in (test_ui_source, test_auto, test_game):
        fn()
    ok = sum(1 for _, o, _ in R if o)
    print("\n" + "=" * 60)
    print(" 결과: %d / %d 통과" % (ok, len(R)))
    for name, passed, detail in R:
        if not passed:
            print("  실패:", name, detail)
    print("=" * 60)
    return 0 if ok == len(R) and R else 1


if __name__ == "__main__":
    sys.exit(main())
