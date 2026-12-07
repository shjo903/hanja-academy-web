import functools, http.server, os, socketserver, sys, threading
APP=os.path.dirname(os.path.dirname(os.path.abspath(__file__))); sys.path.insert(0, os.path.join(APP,"tests"))
import test_ui as T
from playwright.sync_api import sync_playwright
from urllib.parse import quote
PORT=8855
handler=functools.partial(T._Quiet, directory=APP)
socketserver.TCPServer.allow_reuse_address=True
srv=socketserver.TCPServer(("127.0.0.1",PORT),handler); threading.Thread(target=srv.serve_forever,daemon=True).start()
OUT=os.path.join(APP,"screens","dev"); BASE="http://127.0.0.1:%d/index.html"%PORT
with sync_playwright() as p:
    kw={"args":["--no-sandbox","--disable-gpu"],"env":dict(os.environ,LD_LIBRARY_PATH=T.find_libs())}
    ch=T.find_chrome()
    if ch: kw["executable_path"]=ch
    b=p.chromium.launch(**kw)
    def shot(w,h,path,hash_="",actions=None,full=False):
        ctx=b.new_context(viewport={"width":w,"height":h},device_scale_factor=2); pg=ctx.new_page()
        pg.goto(BASE+hash_, wait_until="networkidle"); pg.wait_for_timeout(400)
        if actions: actions(pg)
        pg.wait_for_timeout(400)
        pg.screenshot(path=os.path.join(OUT,path), full_page=full)
        ctx.close()
    shot(390,844,"kid2.png","",lambda pg:(pg.click('[data-act="track"][data-v="kid"]'),pg.wait_for_timeout(400)))
    shot(390,844,"drawer2.png","",lambda pg:(pg.click('[data-act="drawer"]'),pg.wait_for_timeout(400)))
    shot(390,844,"wood.png","#/char/"+quote("木"),None,True)
    shot(390,844,"print.png","#/print")
    shot(1180,820,"tablet2.png","")
    b.close()
srv.shutdown()
