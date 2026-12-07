import os,sys
APP=os.path.dirname(os.path.dirname(os.path.abspath(__file__))); sys.path.insert(0, os.path.join(APP,"tests"))
import test_ui as T
from playwright.sync_api import sync_playwright
from urllib.parse import quote
OUT=os.path.join(APP,"screens","live"); os.makedirs(OUT,exist_ok=True)
BASE="https://hanja-academy-web.vercel.app/"
with sync_playwright() as p:
    kw={"args":["--no-sandbox","--disable-gpu"],"env":dict(os.environ,LD_LIBRARY_PATH=T.find_libs())}
    ch=T.find_chrome()
    if ch: kw["executable_path"]=ch
    b=p.chromium.launch(**kw)
    ctx=b.new_context(viewport={"width":390,"height":844},device_scale_factor=2); pg=ctx.new_page()
    errs=[]; pg.on("pageerror", lambda e: errs.append(str(e)))
    pg.goto(BASE, wait_until="networkidle"); pg.wait_for_timeout(800)
    pg.screenshot(path=os.path.join(OUT,"live_home_phone.png"))
    pg.click('[data-act="show2"]'); pg.wait_for_timeout(600)
    pg.screenshot(path=os.path.join(OUT,"live_two_phone.png"))
    pg.click('[data-act="track"][data-v="kid"]'); pg.wait_for_timeout(600)
    pg.screenshot(path=os.path.join(OUT,"live_kid_phone.png"))
    pg.goto(BASE+"#/char/"+quote("醉"), wait_until="networkidle"); pg.wait_for_timeout(700)
    pg.click('.wnode[data-w="滿醉"]'); pg.wait_for_timeout(500)
    pg.screenshot(path=os.path.join(OUT,"live_mindmap_phone.png"))
    print("errors",errs[:3])
    b.close()
