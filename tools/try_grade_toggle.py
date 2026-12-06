from playwright.sync_api import sync_playwright

APP = "file:///workspace/work/hanja-academy-web/index.html"
errors = []
SEED = """() => {
  const due = (grade) => ({level:0, due:'2026-12-05', right:1, wrong:2, last:'2026-12-03', grade});
  localStorage.clear();
  localStorage.setItem('hanja.v1', JSON.stringify({
    v:1, learned:{}, attempts:{'休':due('중2'),'沐':due('중2'),'林':due('중2'),'森':due('중2')},
    wrong:{'休':2}, days:{}, dayWrong:{}, startDay:'', finalDay:'', streak:1, lastDay:'2026-12-06',
    settings:{cap:'all', theme:'all', kind:'basic', role:'all', grade:'중2', carryGrade:false}
  }));
}"""
with sync_playwright() as p:
    b = p.chromium.launch(args=["--no-sandbox", "--allow-file-access-from-files"])
    ctx = b.new_context(viewport={"width":390,"height":844}, device_scale_factor=2, is_mobile=True, has_touch=True)
    pg = ctx.new_page()
    pg.on("pageerror", lambda e: errors.append(str(e)))
    pg.goto(APP); pg.evaluate(SEED); pg.reload(); pg.wait_for_timeout(500)
    pg.evaluate("location.hash='#/review'"); pg.wait_for_timeout(400)
    def state():
        return pg.evaluate("() => { const s=window.HanjaStore; return {due:s.dueList().length, arch:s.archivedCount(), grade:s.settings().grade, carry:s.settings().carryGrade}; }")
    print("중2:", state())
    pg.click("[data-act='sgrade'][data-v='중3']"); pg.wait_for_timeout(400)
    print("중3:", state())
    pg.click("[data-act='carry']"); pg.wait_for_timeout(400)
    print("중3+이어풀기:", state())
    pg.click("[data-act='sgrade'][data-v='']"); pg.wait_for_timeout(400)
    print("공통:", state())
    print("errors:", errors[:5])
    b.close()
