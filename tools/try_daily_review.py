import json
from playwright.sync_api import sync_playwright

APP = "file:///workspace/work/hanja-academy-web/index.html"
OUT = "/workspace/downloads/eng-hanja-review"
errors = []

SEED = """() => {
  const t = new Date();
  const pad = (n) => String(n).padStart(2, '0');
  const ymd = (d) => d.getFullYear() + '-' + pad(d.getMonth() + 1) + '-' + pad(d.getDate());
  const today = ymd(t);
  const y2 = ymd(new Date(t.getTime() - 2 * 86400000));
  const due = (grade, level) => ({level: level, due: y2, right: 2, wrong: 3, last: y2, grade});
  const data = {
    v: 1, learned: {'休':y2,'沐':y2,'林':y2,'森':y2,'酒':y2},
    attempts: {'休': due('중2',0), '沐': due('중2',1), '林': due('중2',0), '森': due('중2',2), '酒': due('중1',1)},
    wrong: {'休':3,'沐':2,'林':2,'森':2,'酒':4}, days: {}, dayWrong: {}, startDay: '', finalDay: '',
    streak: 3, lastDay: today,
    settings: {cap:'all', theme:'all', kind:'basic', role:'all', grade:'중2', carryGrade:false}
  };
  localStorage.clear();
  localStorage.setItem('hanja.v1', JSON.stringify(data));
}"""

with sync_playwright() as p:
    b = p.chromium.launch(args=["--no-sandbox", "--allow-file-access-from-files"])
    ctx = b.new_context(viewport={"width":390,"height":844}, device_scale_factor=2, is_mobile=True, has_touch=True)
    pg = ctx.new_page()
    pg.on("pageerror", lambda e: errors.append("pageerror:" + str(e)))
    pg.goto(APP); pg.evaluate(SEED); pg.reload(); pg.wait_for_timeout(700)
    print("HOME:", pg.inner_text("#app")[:200].replace("\n"," | "))
    pg.evaluate("location.hash='#/review'"); pg.wait_for_timeout(500)
    print("REVIEW:", pg.inner_text("#app")[:420].replace("\n"," | "))
    pg.screenshot(path=OUT + "/hanja-review-setting.png")
    pg.evaluate("location.hash='#/'"); pg.wait_for_timeout(400)
    pg.evaluate("location.hash='#/quiz/combo'"); pg.wait_for_timeout(500)
    print("GATE:", pg.inner_text("#app")[:300].replace("\n"," | "))
    pg.screenshot(path=OUT + "/hanja-start-review.png")
    if pg.query_selector("[data-act='reviewbegin']"):
        pg.click("[data-act='reviewbegin']"); pg.wait_for_timeout(300)
    pg.screenshot(path=OUT + "/hanja-review-question.png")
    for guard in range(30):
        st = pg.evaluate("() => { const r=window.__hanjaUI.review; if(!r) return null; if(r.phase==='done') return 'done'; if(r.phase==='intro') return 'intro'; return {i:r.i, ans:r.q.answer, answered:r.answered}; }")
        if st is None or st == 'done': break
        if st == 'intro': pg.click("[data-act='reviewbegin']"); pg.wait_for_timeout(150); continue
        if st["answered"]: pg.click("[data-act='reviewnext']"); pg.wait_for_timeout(180); continue
        pg.click(f"[data-act='reviewopt'][data-i='{st['ans']}']"); pg.wait_for_timeout(220)
    pg.wait_for_timeout(300)
    if pg.query_selector("[data-act='reviewdone']"):
        pg.click("[data-act='reviewdone']"); pg.wait_for_timeout(400)
    print("AFTER:", pg.inner_text("#app")[:160].replace("\n"," | "))
    print("quiz mode:", pg.evaluate("() => window.__hanjaUI.quiz && window.__hanjaUI.quiz.mode"))
    print("errors:", errors[:6])
    b.close()
