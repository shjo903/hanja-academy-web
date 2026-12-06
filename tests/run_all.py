# -*- coding: utf-8 -*-
"""한자끝판왕 전체 검사 실행.

    python3 tests/run_all.py            # 데이터 + 로직 + 화면(스크린샷 포함)
    python3 tests/run_all.py --no-ui    # 브라우저 없이 데이터·로직만
"""
import os
import sys
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
APP = os.path.dirname(HERE)
sys.path.insert(0, HERE)
sys.path.insert(0, APP)

if __name__ == "__main__":
    suite = unittest.TestLoader()
    mods = ["test_data", "test_core"]
    if "--no-ui" not in sys.argv:
        mods.append("test_ui")
    total = unittest.TestSuite()
    for m in mods:
        total.addTests(suite.loadTestsFromName(m))
    result = unittest.TextTestRunner(verbosity=2).run(total)
    print("\n스크린샷:", os.path.join(APP, "screens"))
    sys.exit(0 if result.wasSuccessful() else 1)
