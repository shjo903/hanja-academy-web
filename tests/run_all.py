# -*- coding: utf-8 -*-
"""한자끝판왕 전체 검사 실행.

    python3 tests/run_all.py            # 데이터 + 로직 + 해설 규칙 + 화면(스크린샷 포함)
    python3 tests/run_all.py --no-ui    # 브라우저 없이 데이터·로직만
"""
import os
import subprocess
import sys
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
APP = os.path.dirname(HERE)
sys.path.insert(0, HERE)
sys.path.insert(0, APP)

if __name__ == "__main__":
    suite = unittest.TestLoader()
    mods = ["test_data", "test_core", "test_taxonomy", "test_daily_review"]
    if "--no-ui" not in sys.argv:
        mods += ["test_ui", "test_taxonomy_ui"]
    total = unittest.TestSuite()
    for m in mods:
        total.addTests(suite.loadTestsFromName(m))
    result = unittest.TextTestRunner(verbosity=2).run(total)
    print("\n스크린샷:", os.path.join(APP, "screens"))
    # 해설 위치·체류 시간 검사(2026-12-06) — 단순 스크립트라 따로 실행한다
    extra = subprocess.run([sys.executable, os.path.join(HERE, "test_explain.py")], cwd=HERE)
    # 체험 등록 + 인쇄(2026-12-09) — 실브라우저 스크립트라 따로 실행한다
    trial = subprocess.run([sys.executable, os.path.join(HERE, "test_trial_print.py")], cwd=HERE)
    # 세븐 파스텔 UI 표준(2026-12-16) — 실브라우저 1024·390 검사
    seven = subprocess.run([sys.executable, os.path.join(HERE, "test_seven.py")], cwd=HERE)
    # 게임 화면 3D 파스텔 스킨(2026-12-16 원장님 #86175·#86180)
    game3d = subprocess.run([sys.executable, os.path.join(HERE, "test_game3d.py")], cwd=HERE)
    # 한자 글꼴 Yuji Syuku(2026-12-17) — 화면마다 한자 요소가 모두 이 글꼴인지
    font = subprocess.run([sys.executable, os.path.join(HERE, "test_font.py")], cwd=HERE)
    # 단원 카드 영어끝판왕식 통일(2026-12-24) — 주제·글자·트랙 목록 카드
    unit_card = subprocess.run([sys.executable, os.path.join(HERE, "test_unit_card_20261224.py")], cwd=HERE)
    # 게임 문항 출처 전수 검사(2026-12-24) — 전 주제·전 지도 글자
    unit_src = subprocess.run([sys.executable, os.path.join(HERE, "test_game_unit_source_20261224.py")], cwd=HERE)
    sys.exit(0 if result.wasSuccessful() and extra.returncode == 0 and trial.returncode == 0
             and seven.returncode == 0 and game3d.returncode == 0 and font.returncode == 0
             and unit_card.returncode == 0 and unit_src.returncode == 0 else 1)
