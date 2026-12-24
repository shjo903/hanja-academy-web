# -*- coding: utf-8 -*-
"""실사이트(hanja-academy-web.vercel.app) — 게임 문제가 그 단원(주제·지도) 글자 안에서만 나오는지 검증 (2026-12-24)

원장님: "게임을 하면 배운(방금 학습한) 단원의 문제가 나와야 되는데 다른 단원의 게임 문제가 나온다.
        배운 단원의 문제들 안에서 게임 문제를 만들어야 된다."
스크린샷: /workspace/downloads/game-unit-source-20261224/hanja/
실행: python3 tools/verify_game_unit_live_20261224.py
"""
import os
import time
import urllib.request
import urllib.parse

os.environ["LD_LIBRARY_PATH"] = "/workspace/work/academy-nav-check/libs-extra:/workspace/work/tamsa-mobile-check/libs"
from playwright.sync_api import sync_playwright

BASE = "https://hanja-academy-web.vercel.app/"
OUT = "/workspace/downloads/game-unit-source-20261224/hanja"
os.makedirs(OUT, exist_ok=True)
CHROME = os.environ.get("CHROME_BIN", "/workspace/.cache/ms-playwright/chromium-1255/chrome-linux64/chrome")


def fetch(path):
    req = urllib.request.Request(BASE + path, headers={"Cache-Control": "no-cache", "User-Agent": "Mozilla/5.0"})
    return urllib.request.urlopen(req, timeout=25).read().decode("utf-8")


html = fetch("index.html?x=%d" % int(time.time()))
print("index — core/store/ui/games v=20261224ud:",
      all(("js/%s.js?v=20261224ud" % n) in html for n in ("core", "store", "ui", "games")))
c = fetch("js/core.js?v=20261224ud")
print("core.js — 전체 풀 fallback 제거:", ("if (sub.length) pool = sub;" not in c) and ("if (sub.length >= 6) list = sub;" not in c))

with sync_playwright() as p:
    b = p.chromium.launch(executable_path=CHROME, args=["--disable-dev-shm-usage", "--no-sandbox"])
    ctx = b.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=2, is_mobile=True, has_touch=True)
    pg = ctx.new_page()
    errs = []
    pg.on("pageerror", lambda e: errs.append(str(e)))
    pg.goto(BASE + "#/games", wait_until="load")
    pg.wait_for_timeout(1600)
    print("게임 목록 단원:", pg.inner_text(".shell.home .sec h3"))
    print("게임 카드:", pg.eval_on_selector_all(".gamecard", "els=>els.map(e=>e.getAttribute('data-go'))"))
    pg.screenshot(path=os.path.join(OUT, "live-01-games-current-theme.png"))
    pg.evaluate("document.querySelector(\".gamecard[data-go*='match']\").click()")
    pg.wait_for_timeout(1400)
    st = pg.evaluate("document.getElementById('gameRoot') && document.getElementById('gameRoot').__st2 ? document.getElementById('gameRoot').__st2.left.map(function(x){return x.hanja;}) : null")
    bad = pg.evaluate("""(function(st){
      var sky=window.HanjaTax.list({theme:'sky',cap:'all',track:'',sub:'all',group:'',show2:true,pins:{},kind:'basic'}).map(function(r){return r.c;});
      var allowed={}; window.HanjaCore.words().forEach(function(w){ if(w.keys.some(function(c){return sky.indexOf(c)>=0;})) allowed[w.hanja]=1; });
      return (st||[]).filter(function(h){return !allowed[h];});
    })""", st)
    print("천체 한자어 한짝:", st, "| 천체 밖:", bad)
    pg.screenshot(path=os.path.join(OUT, "live-02-match-sky.png"))
    pg.goto(BASE + "#/", wait_until="load")
    pg.wait_for_timeout(1200)
    pg.evaluate("document.querySelector('[data-act=\"mini-themes\"]').click()")
    pg.wait_for_timeout(700)
    pg.evaluate("document.querySelector('[data-act=\"mini-theme\"]').click()")
    pg.wait_for_timeout(800)
    row = pg.evaluate("(function(){var r=document.querySelector('.flowrow'); return r?r.innerText.replace(/\\n/g,' | '):null;})()")
    print("주제 글자 목록 게임 줄:", row)
    pg.screenshot(path=os.path.join(OUT, "live-03-theme-flow-row.png"))
    pg.goto(BASE + "#/game/match?c=" + urllib.parse.quote("足"), wait_until="load")
    pg.wait_for_timeout(1300)
    st2 = pg.evaluate("document.getElementById('gameRoot') && document.getElementById('gameRoot').__st2 ? document.getElementById('gameRoot').__st2.left.map(function(x){return x.hanja;}) : null")
    bad2 = pg.evaluate("""(function(st){
      var map=window.HanjaCore.hubChildren('足','all').map(function(k){return k.c;}); map.push('足');
      var allowed={}; window.HanjaCore.words().forEach(function(w){ if(w.keys.some(function(c){return map.indexOf(c)>=0;})) allowed[w.hanja]=1; });
      return (st||[]).filter(function(h){return !allowed[h];});
    })""", st2)
    print("足 지도 한자어 한짝:", st2, "| 지도 밖:", bad2)
    pg.screenshot(path=os.path.join(OUT, "live-04-match-foot-map.png"))
    print("오류:", errs[:3])
    b.close()
