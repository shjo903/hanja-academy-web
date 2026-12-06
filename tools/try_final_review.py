import json
from playwright.sync_api import sync_playwright

APP = "file:///workspace/work/hanja-academy-web/index.html"
OUT = "/workspace/downloads/eng-hanja-review"
errors = []

SEED = """() => {
  const t = new Date();
  const pad = (n) => String(n).padStart(2, '0');
  const today = t.getFullYear() + '-' + pad(t.getMonth() + 1) + '-' + pad(t.getDate());
  localStorage.clear();
  localStorage.setItem('hanja.v1', JSON.stringify({
    v:1, learned:{}, attempts:{}, wrong:{}, days:{}, dayWrong:{}, startDay: today, finalDay:'',
    streak:1, lastDay: today,
    settings:{cap:'all', theme:'all', kind:'basic', role:'all', grade:'중2', carryGrade:false}
  }));
}"""

with sync_playwright() as p:
    b = p.chromium.launch(args=["--no-sandbox", "--allow-file-access-from-files"])
    ctx = b.new_context(viewport={"width":390,"height":844}, device_scale_factor=2, is_mobile=True, has_touch=True)
    pg = ctx.new_page()
    pg.on("pageerror", lambda e: errors.append("pageerror:" + str(e)))
    pg.goto(APP); pg.evaluate(SEED); pg.reload(); pg.wait_for_timeout(600)
    pg.evaluate("location.hash='#/quiz/combo'"); pg.wait_for_timeout(500)
    print("start gate?", "누적 오답" in pg.inner_text("#app"))
    miss = True
    for guard in range(40):
        st = pg.evaluate("""() => {
          const ui = window.__hanjaUI;
          if (ui.review) return {review:true, kind:ui.review.kind, phase:ui.review.phase};
          const q = ui.quiz; if (!q) return null;
          if (q.i >= q.total) return {end:true};
          return {i:q.i, total:q.total, ans:q.q.answer, answered:q.answered};
        }""")
        if st is None: break
        if st.get("review"):
            break
        if st.get("end"):
            break
        if st["answered"]:
            pg.click("[data-act='combonext']"); pg.wait_for_timeout(220)
            continue
        pick = (st["ans"] + 1) % 4 if miss else st["ans"]
        miss = False
        pg.click(f"[data-act='comboopt'][data-i='{pick}']"); pg.wait_for_timeout(260)
    pg.wait_for_timeout(500)
    print("LAYER:", pg.inner_text("#app")[:420].replace("\n"," | "))
    if pg.query_selector("[data-act='reviewbegin']"):
        pg.click("[data-act='reviewbegin']"); pg.wait_for_timeout(350)
    pg.screenshot(path=OUT + "/hanja-final-review.png")
    for guard in range(40):
        st = pg.evaluate("() => { const r=window.__hanjaUI.review; if(!r) return null; if(r.phase==='done') return 'done'; if(r.phase==='intro') return 'intro'; return {ans:r.q.answer, answered:r.answered}; }")
        if st is None or st == 'done': break
        if st == 'intro': pg.click("[data-act='reviewbegin']"); pg.wait_for_timeout(150); continue
        if st["answered"]: pg.click("[data-act='reviewnext']"); pg.wait_for_timeout(200); continue
        pg.click(f"[data-act='reviewopt'][data-i='{st['ans']}']"); pg.wait_for_timeout(240)
    pg.wait_for_timeout(300)
    print("FINAL RESULT:", pg.inner_text("#app")[:240].replace("\n"," | "))
    if pg.query_selector("[data-act='reviewdone']"):
        pg.click("[data-act='reviewdone']"); pg.wait_for_timeout(400)
    print("COMBO RESULT:", pg.inner_text("#app")[:240].replace("\n"," | "))
    print("errors:", errors[:6])
    b.close()
