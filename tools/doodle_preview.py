# -*- coding: utf-8 -*-
"""낙서 그림(SVG) 미리보기 — data/doodles.js 의 모든 장면을 한 장에 늘어놓고 캡처한다.
사용: python3 tools/doodle_preview.py [출력이름]
"""
import json
import os
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
APP = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(APP, "tests"))
import test_ui as T  # noqa: E402
from playwright.sync_api import sync_playwright  # noqa: E402

SCREENS = os.path.join(APP, "screens")


def main():
    name = sys.argv[1] if len(sys.argv) > 1 else "doodles_all"
    only = sys.argv[2] if len(sys.argv) > 2 else ""
    cols = 3 if only else 6
    os.makedirs(SCREENS, exist_ok=True)
    with open(os.path.join(APP, "data", "doodles.js"), encoding="utf-8") as f:
        src = f.read()
    html = """<!doctype html><meta charset="utf-8"><style>
body{margin:0;background:#FDF8F0;font-family:sans-serif;color:#4A3B35}
.grid{display:grid;grid-template-columns:repeat(%d,1fr);gap:12px;padding:16px}
.cell{background:#fff;border:1px solid #EADDC9;border-radius:12px;padding:8px;text-align:center}
.cell b{font-family:serif;font-size:22px;display:block}
.doodle-svg{color:#8C5A1E;max-width:100%%;height:auto}
</style><div class="grid" id="g"></div>
<script>""" % cols + src + """</script>
<script>
var g=document.getElementById('g');
var ONLY=%s;
Object.keys(window.HANJA_DOODLE).forEach(function(k){
  if (ONLY.length && ONLY.indexOf(k)<0) return;
  var d=document.createElement('div'); d.className='cell';
  d.innerHTML='<b>'+k+'</b>'+window.renderDoodle(k,ONLY.length?320:150);
  g.appendChild(d);
});
</script>""" % json.dumps(list(only))
    tmp = os.path.join(tempfile.gettempdir(), "doodle_preview.html")
    with open(tmp, "w", encoding="utf-8") as f:
        f.write(html)
    with sync_playwright() as pw:
        env = dict(os.environ)
        libs = T.find_libs()
        if libs:
            env["LD_LIBRARY_PATH"] = libs
        kw = {"args": ["--no-sandbox", "--disable-dev-shm-usage", "--disable-gpu"], "env": env}
        ch = T.find_chrome()
        if ch:
            kw["executable_path"] = ch
        b = pw.chromium.launch(**kw)
        ctx = b.new_context(viewport={"width": 1180, "height": 1400}, device_scale_factor=2)
        pg = ctx.new_page()
        errs = []
        pg.on("pageerror", lambda e: errs.append(str(e)))
        pg.goto("file://" + tmp)
        pg.wait_for_timeout(400)
        count = pg.evaluate("Object.keys(window.HANJA_DOODLE).length")
        pg.screenshot(path=os.path.join(SCREENS, name + ".png"), full_page=True)
        print("doodles:", count, "errors:", errs, "->", os.path.join(SCREENS, name + ".png"))
        b.close()


if __name__ == "__main__":
    main()
