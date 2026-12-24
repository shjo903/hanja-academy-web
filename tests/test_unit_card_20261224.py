# -*- coding: utf-8 -*-
"""🎨 주제·글자·트랙 목록 카드 — 영어끝판왕식 통일 (2026-12-24 원장님 지시).

  원장님: "카드 디자인은 영어가 좋네 수학과 다른 과목들 영어처럼 바꿔줘"
  기준: work/english-academy-web/assets/grammar.css .gg-chap (천일문 문법 단원 카드)
    · 왼쪽 쪽빛(블루베리) 세로 띠(border-left 5px · border-radius 4px 18px 18px 18px)
    · 연한 번호 박스(01·02… / 글자 목록은 그 글자) · 진한 제목 + 부제
    · 오른쪽 알약 — 시작 / N% / 완료 · 익힘 · 사용 중
  (화면 실측은 Playwright 검증 — downloads/unit-cards-20261224/)

  python3 tests/test_unit_card_20261224.py
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
APP = os.path.dirname(HERE)
fails = []


def ok(name, cond, extra=""):
    print(("PASS " if cond else "FAIL ") + name + (("  — " + str(extra)) if extra and not cond else ""))
    if not cond:
        fails.append(name)


def read(p):
    return open(os.path.join(APP, p), encoding="utf-8").read()


css = read("assets/pastel.css")
js = read("js/ui.js")
idx = read("index.html")

ok("1 왼쪽 쪽빛 세로 띠 (5px · 4px 18px 18px 18px)",
   "border-left: 5px solid #4C6EF5 !important" in css and
   "border-radius: 4px 18px 18px 18px !important" in css)
ok("2 연한 번호 박스 (#ECEFFF 바탕 · #3450C8 글자)",
   "background: #ECEFFF !important; color: #3450C8 !important" in css)
ok("3 오른쪽 알약 (.cg-go · 완료 초록)", "body.cg-home #courseGrid .cg-go {" in css and
   ".cg-go.done { background: #EFF8EC; color: #2B7A3D; }" in css)
ok("4 예전 보라→남색 그라데이션 이모지 박스 제거",
   "linear-gradient(155deg, #A5B4FC 0%, #6366F1 100%)" not in css)
ok("5 글자 목록 번호 박스는 한자 글꼴 그대로 (.ic.badge)",
   "body.cg-home #courseGrid:not(.cg-grid) > .mrow .ic.badge {" in css and "var(--hanja-font, inherit)" in css)
ok("6 제목·부제 줄바꿈 허용 (글자 잘림 없음)",
   "white-space: normal; word-break: keep-all; overflow-wrap: anywhere" in css)
ok("7 ui.js — 주제(01…)·트랙(01·02) 번호 박스 · 오른쪽 알약",
   "function ucPad2(n)" in js and "icon: esc(ucPad2(si + 1)), ic2: \"ucno\"" in js and
   "icon: \"01\", ic2: \"ucno\"" in js and "extra: '<span class=\"cg-go'" in js)
ok("8 글자 목록 알약 — 익힘/시작 (S.isLearned)", "S.isLearned(r.c)" in js and "'익힘' : '시작'" in js)
ok("9 주제 알약 — 학습한 글자 비율 N% / 완료", "var pct = total ? Math.round(learned * 100 / total) : 0;" in js)
ok("10 캐시버스터 갱신", "assets/pastel.css?v=20261224uc" in idx and "js/ui.js?v=20261224ud" in idx)

print("\n=== 단원 카드 영어식 통일 : %s ===" % ("전부 통과" if not fails else "실패 %d" % len(fails)))
sys.exit(0 if not fails else 1)
