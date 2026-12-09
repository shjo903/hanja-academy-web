# -*- coding: utf-8 -*-
"""한자끝판왕 · 수업 시작 누적오답 · 마무리 오답 테스트 · 새 학년 오답 보관 검사 (2026-12-06)

사용자 지시(#33624·#33660 1번 확정)를 그대로 확인합니다.
- 오답에는 틀린 당시의 학년이 찍히고, 시작 누적오답은 '지금 학년 + 공통'만 낸다.
- 이전 학년 오답은 기록을 남긴 채 자동 보관하고, 선생님이 이어 풀기를 켜면 함께 낸다.
- 그날 틀린 글자는 마무리 오답 테스트로 한 번 더, 시작·마무리는 하루 한 번.
"""
import os
import sys
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
APP = os.path.dirname(HERE)
sys.path.insert(0, HERE)
from harness import make_ctx, js, j  # noqa: E402


class DailyReviewTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.ctx = make_ctx()

    def setUp(self):
        self.ctx.eval("HanjaStore.reset()")

    # ---------- 학년 ----------
    def test_grade_labels(self):
        self.assertEqual(js(self.ctx, "HanjaCore.normGrade('중2')"), "중2")
        self.assertEqual(js(self.ctx, "HanjaCore.normGrade('중9')"), "")
        self.assertEqual(js(self.ctx, "HanjaCore.normGrade('')"), "")
        self.assertEqual(js(self.ctx, "HanjaCore.gradeLabel('')"), "공통")
        self.assertEqual(js(self.ctx, "HanjaCore.gradeLabel('고3')"), "고3")
        self.assertEqual(js(self.ctx, "HanjaCore.gradeOptions().length"), 13)

    # ---------- 오답에 학년 찍기 ----------
    def test_record_stamps_grade(self):
        self.ctx.eval("HanjaStore.settings({grade:'중2'}); HanjaStore.record('休', false)")
        self.assertEqual(js(self.ctx, "HanjaStore.load().attempts['休'].grade"), "중2")
        # 학년을 올린 뒤 다시 틀리면 새 학년으로 갱신
        self.ctx.eval("HanjaStore.settings({grade:'중3'}); HanjaStore.record('休', false)")
        self.assertEqual(js(self.ctx, "HanjaStore.load().attempts['休'].grade"), "중3")

    # ---------- 시작 누적오답 학년 필터 ----------
    def _seed(self):
        # 오늘(2026-12-06) 기준으로 어제·그제가 예정일이 되도록 due 를 직접 넣는다.
        self.ctx.eval("""
        (function () {
          var s = HanjaStore.load();
          var t = HanjaStore.today();
          s.attempts = {
            '休': {level:0, due:'2020-01-01', right:1, wrong:2, last:t, grade:'중2'},
            '沐': {level:1, due:'2020-01-01', right:1, wrong:1, last:t, grade:'중2'},
            '林': {level:0, due:'2020-01-01', right:1, wrong:1, last:t, grade:'중1'},
            '森': {level:0, due:'2020-01-01', right:1, wrong:1, last:t, grade:''},
            '酒': {level:0, due:'2999-01-01', right:1, wrong:1, last:t, grade:'중2'}
          };
          s.settings.grade = '중2';
          s.settings.carryGrade = false;
          HanjaStore.save();
        })()
        """)

    def test_due_list_grade_filter(self):
        self._seed()
        due = {x["c"] for x in j(self.ctx, "HanjaStore.dueList()")}
        self.assertEqual(due, {"休", "沐", "森"}, "같은 학년 + 공통만, 예정일이 지난 것만")

    def test_carry_grade(self):
        self._seed()
        self.assertEqual(js(self.ctx, "HanjaStore.archivedCount()"), 1)
        self.ctx.eval("HanjaStore.settings({carryGrade:true})")
        due = {x["c"] for x in j(self.ctx, "HanjaStore.dueList()")}
        self.assertIn("林", due, "이전 학년 이어 풀기 ON 이면 함께 낸다")
        self.assertEqual(js(self.ctx, "HanjaStore.archivedCount()"), 0)

    def test_grade_up_archives_previous(self):
        self._seed()
        self.ctx.eval("HanjaStore.settings({grade:'중3'})")
        due = {x["c"] for x in j(self.ctx, "HanjaStore.dueList()")}
        self.assertEqual(due, {"森"}, "중2 오답은 보관되고 공통만 남는다")
        self.assertEqual(js(self.ctx, "HanjaStore.archivedCount()"), 4, "중2 3개 + 중1 1개")
        # 기록은 그대로 남아 있다
        self.assertEqual(js(self.ctx, "Object.keys(HanjaStore.load().attempts).length"), 5)

    # ---------- 마무리 오답 테스트 재료 ----------
    def test_today_wrongs(self):
        self._seed()
        self.ctx.eval("""
        (function () {
          /* 오늘 틀린 기록을 그날 장부에 직접 넣는다 — 休(중2)는 지금 학년, 林(중1)은 이전 학년 */
          var s = HanjaStore.load(), t = HanjaStore.today();
          s.dayWrong[t] = {'休': 2, '林': 1};
          HanjaStore.save();
        })()
        """)
        got = {x["c"]: x["n"] for x in j(self.ctx, "HanjaStore.todayWrongs()")}
        self.assertEqual(got.get("休"), 2)
        self.assertNotIn("林", got, "이전 학년(중1) 글자는 시작·마무리에서 보관")
        self.ctx.eval("HanjaStore.settings({carryGrade:true})")
        got2 = {x["c"] for x in j(self.ctx, "HanjaStore.todayWrongs()")}
        self.assertIn("林", got2)

    def test_day_wrong_pruned(self):
        self.ctx.eval("""
        (function () {
          var s = HanjaStore.load();
          s.dayWrong['2000-01-01'] = {'休': 1};
          HanjaStore.save();
          HanjaStore.record('沐', false);
        })()
        """)
        keys = j(self.ctx, "Object.keys(HanjaStore.load().dayWrong)")
        self.assertNotIn("2000-01-01", keys, "7일이 지난 기록은 덜어 낸다")

    # ---------- 하루 한 번 ----------
    def test_once_per_day(self):
        self.assertFalse(js(self.ctx, "HanjaStore.startDone()"))
        self.ctx.eval("HanjaStore.markStartDone()")
        self.assertTrue(js(self.ctx, "HanjaStore.startDone()"))
        self.assertFalse(js(self.ctx, "HanjaStore.finalDone()"))
        self.ctx.eval("HanjaStore.markFinalDone()")
        self.assertTrue(js(self.ctx, "HanjaStore.finalDone()"))

    # ---------- 복습 문제 ----------
    def test_review_question(self):
        q = j(self.ctx, "HanjaCore.reviewQuestion(['休','沐','林','森'], 7, {})")
        self.assertEqual(q["type"], "review")
        self.assertIn(q["char"], {"休", "沐", "林", "森"})
        self.assertEqual(len(q["options"]), 4)
        self.assertEqual(q["options"][q["answer"]]["c"], q["char"])
        self.assertTrue(q["hunEum"])
        # 보기 훈음은 서로 다르다
        labels = [o["hun"] + o["eum"] for o in q["options"]]
        self.assertEqual(len(set(labels)), 4)
        # 글자가 없으면 None
        self.assertEqual(js(self.ctx, "HanjaCore.reviewQuestion([], 1, {}) === null"), True)

    # ---------- 학기별 보관 (2026-12-07 #34055) ----------
    def test_term_stage(self):
        self.assertEqual(js(self.ctx, "HanjaCore.termRank('중1-1')"), 11)
        self.assertEqual(js(self.ctx, "HanjaCore.termRank('중1-2')"), 12)
        self.assertEqual(js(self.ctx, "HanjaCore.termRank('중2-1')"), 21)
        self.assertEqual(js(self.ctx, "HanjaCore.termRank('고1-2')"), 42)
        self.assertEqual(js(self.ctx, "HanjaCore.termRank('중2')"), 20)
        self.assertEqual(js(self.ctx, "HanjaCore.stageOf('중2','1')"), "중2-1")
        self.assertEqual(js(self.ctx, "HanjaCore.stageOf('중2','')"), "중2")
        self.assertEqual(js(self.ctx, "HanjaCore.stageName('중2','2')"), "중2-2")
        self.assertEqual(js(self.ctx, "HanjaCore.stageName('','2')"), "공통")
        self.assertEqual(js(self.ctx, "HanjaCore.normSemester('9')"), "")
        # 같은 학년의 지난 학기만 보관한다
        self.assertFalse(js(self.ctx, "HanjaCore.keepStage('중2-1','중2-2',false)"))
        self.assertTrue(js(self.ctx, "HanjaCore.keepStage('중2-2','중2-2',false)"))
        self.assertFalse(js(self.ctx, "HanjaCore.keepStage('중3-1','중2-2',false)"))
        self.assertTrue(js(self.ctx, "HanjaCore.keepStage('중2-1','중2',false)"))
        self.assertTrue(js(self.ctx, "HanjaCore.keepStage('중2-1','중2-2',true)"))

    def _seed_terms(self):
        self.ctx.eval("""
        (function () {
          var s = HanjaStore.load();
          var t = HanjaStore.today();
          s.attempts = {
            '休': {level:0, due:'2020-01-01', right:1, wrong:2, last:t, grade:'중2', semester:'1'},
            '沐': {level:1, due:'2020-01-01', right:1, wrong:1, last:t, grade:'중2', semester:'2'},
            '林': {level:0, due:'2020-01-01', right:1, wrong:1, last:t, grade:'중1', semester:'1'},
            '森': {level:0, due:'2020-01-01', right:1, wrong:1, last:t, grade:'', semester:''},
            '酒': {level:0, due:'2999-01-01', right:1, wrong:1, last:t, grade:'중2', semester:'2'}
          };
          s.settings.grade = '중2';
          s.settings.semester = '2';
          s.settings.carryGrade = false;
          HanjaStore.save();
        })()
        """)

    def test_semester_filter(self):
        self._seed_terms()
        due = {x["c"] for x in j(self.ctx, "HanjaStore.dueList()")}
        self.assertEqual(due, {"沐", "森"}, "같은 학기(중2-2) + 공통만")
        self.assertEqual(js(self.ctx, "HanjaStore.currentStage()"), "중2-2")
        rows = {r["stage"]: r for r in j(self.ctx, "HanjaStore.byTerm()")}
        self.assertEqual(rows["중2-1"]["archived"], 1, "이전 학기(중2-1)는 보관")
        self.assertEqual(rows["중1-1"]["archived"], 1, "다른 학년은 보관")
        self.assertEqual(rows["중2-2"]["archived"], 0)
        self.assertEqual(js(self.ctx, "HanjaStore.archivedCount()"), 2)
        self.ctx.eval("HanjaStore.settings({carryGrade:true})")
        self.assertEqual(js(self.ctx, "HanjaStore.archivedCount()"), 0)
        self.assertEqual(len(j(self.ctx, "HanjaStore.dueList()")), 4, "이어 풀기면 예정일 지난 네 글자 모두")

    def test_semester_stamped(self):
        self.ctx.eval("HanjaStore.settings({grade:'중2', semester:'1'}); HanjaStore.record('佳', false)")
        self.assertEqual(js(self.ctx, "HanjaStore.load().attempts['佳'].semester"), "1")
        self.ctx.eval("HanjaStore.settings({semester:'2'}); HanjaStore.record('佳', false)")
        self.assertEqual(js(self.ctx, "HanjaStore.load().attempts['佳'].semester"), "2")
        s = j(self.ctx, "HanjaStore.settings()")
        self.assertEqual((s["grade"], s["semester"]), ("중2", "2"))

    # ---------- 복습 규칙 통일 (2026-12-07 #34370) ----------
    def test_review_intervals_14_days(self):
        self.assertEqual(j(self.ctx, "HanjaStore.INTERVALS"), [1, 3, 7, 14])
        self.assertEqual(js(self.ctx, "HanjaStore.WRONG_GAP"), 7)

    def test_review_wrong_adds_next_week(self):
        """누적오답(복습)에서 틀리면 통과로 치지 않고 그다음 주(+7일)에 한 번 더."""
        self.ctx.eval("""
        (function () {
          var s = HanjaStore.load();
          s.attempts = {'休': {level:2, due:HanjaStore.today(), right:3, wrong:0, last:HanjaStore.today(), grade:'', semester:''}};
          HanjaStore.save();
          HanjaStore.record('休', false, {review:true});
        })()
        """)
        a = j(self.ctx, "HanjaStore.load().attempts['休']")
        self.assertEqual(a["level"], 2, "틀린 회차는 통과로 치지 않는다")
        self.assertEqual(a["due"], js(self.ctx, "HanjaStore.plusDays(HanjaStore.today(),7)"))
        self.assertFalse(a.get("done", False))
        # 퀴즈에서 새로 틀린 글자는 그대로 다음 날부터
        self.ctx.eval("HanjaStore.record('沐', false)")
        b = j(self.ctx, "HanjaStore.load().attempts['沐']")
        self.assertEqual(b["due"], js(self.ctx, "HanjaStore.plusDays(HanjaStore.today(),1)"))

    def test_four_passes_graduate(self):
        self.ctx.eval("HanjaStore.learn('木')")
        dues = []
        for _ in range(4):
            self.ctx.eval("HanjaStore.record('木', true)")
            a = j(self.ctx, "HanjaStore.load().attempts['木']")
            dues.append(a["due"])
        expect = [js(self.ctx, "HanjaStore.plusDays(HanjaStore.today(),%d)" % n) for n in (3, 7, 14)]
        self.assertEqual(dues[:3], expect)
        self.assertEqual(dues[3], "", "1·3·7·14 네 번을 통과하면 복습 예정에서 빠진다")
        self.assertTrue(js(self.ctx, "HanjaStore.load().attempts['木'].done"))
        self.assertEqual(j(self.ctx, "HanjaStore.dueList('2999-01-01')"), [])

    def test_review_no_count_cap(self):
        """시작 누적오답·마무리 오답 테스트 개수 제한 없음(ui 상한 0)."""
        ui = open(os.path.join(APP, "js", "ui.js"), encoding="utf-8").read()
        self.assertIn("var REVIEW_MAX_START = 0;", ui)
        self.assertIn("var REVIEW_MAX_FINAL = 0;", ui)
        self.assertIn("var list = cap > 0 ? src.slice(0, cap) : src.slice();", ui)
        self.assertIn("r.round = (r.round || 1) + 1;", ui, "마무리 테스트는 다 맞을 때까지 다시 낸다")

    # ---------- 저장 ----------
    def test_settings_persist_grade(self):
        self.ctx.eval("HanjaStore.settings({grade:'초5', carryGrade:true})")
        s = j(self.ctx, "HanjaStore.settings()")
        self.assertEqual((s["grade"], s["carryGrade"]), ("초5", True))
        raw = js(self.ctx, "localStorage.getItem('hanja.v1')")
        self.assertIn('"grade":"초5"', raw)
        self.assertIn('"carryGrade":true', raw)

    # ---------- 화면 공간 · 스크롤 (#33898) ----------
    def test_space_rules(self):
        ui = open(os.path.join(APP, "js", "ui.js"), encoding="utf-8").read()
        self.assertIn("function nextView() { explainClose(); window.scrollTo(0, 0); render(); }", ui)
        self.assertEqual(ui.count("nextView();"), 6, "다음 문제·다음 단계 이동 6곳")
        self.assertNotIn("회의자)와 소리를 빌린", ui, "하단 안내 줄 제거")
        self.assertNotIn("💡 같은 글자도 쓰임에 따라", ui)
        self.assertNotIn("낱자 풀이와 뜻은 답을 고른 뒤에", ui)
        # ①~⑤ 단계 선택은 홈에 그대로 남아 있다
        for go in ("#/char/", "#/quiz/combo", "#/quiz/words", "#/quiz/context", "#/games"):
            self.assertIn(go, ui)
        self.assertIn("5단계 학습 루프", ui)

    # ---------- 화면 연결 ----------
    def test_ui_source(self):
        ui = open(os.path.join(APP, "js", "ui.js"), encoding="utf-8").read()
        css = open(os.path.join(APP, "assets", "app.css"), encoding="utf-8").read()
        html = open(os.path.join(APP, "index.html"), encoding="utf-8").read()
        self.assertIn("function gateStart(", ui)
        self.assertIn("function gateFinal(", ui)
        self.assertEqual(ui.count("if (gateStart()) return;"), 3, "조합식·한자어·문맥 세 퀴즈 모두")
        self.assertIn("gateFinal(function () { showComboResult(); })", ui)
        self.assertIn("gateFinal(function () { showWordsResult(); })", ui)
        self.assertIn("gateFinal(function () { showCtxResult(); })", ui)
        self.assertIn("function reviewSettingsCard(", ui)
        self.assertIn('data-act="sgrade"', ui)
        self.assertIn('data-act="ssemester"', ui)
        self.assertIn('data-act="carry"', ui)
        self.assertIn("이전 학기(학년) 오답 이어 풀기", ui)
        self.assertIn('data-act="reviewstart"', ui)
        self.assertIn('data-act="reviewbegin"', ui)
        self.assertIn('data-act="reviewdone"', ui)
        self.assertIn(".rrow", css)
        self.assertIn("js/store.js?v=", html)


if __name__ == "__main__":
    unittest.main(verbosity=2)
