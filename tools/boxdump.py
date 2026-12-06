# -*- coding: utf-8 -*-
"""마인드맵 노드·라벨 상자 덤프(겹침 디버깅). 사용: python3 tools/boxdump.py 日 [木 ...]"""
import functools
import http.server
import os
import socketserver
import sys
import threading
from urllib.parse import quote

APP = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(APP, "tests"))
import test_ui as T  # noqa: E402
from playwright.sync_api import sync_playwright  # noqa: E402

PORT = 8831
handler = functools.partial(T._Quiet, directory=APP)
socketserver.TCPServer.allow_reuse_address = True
srv = socketserver.TCPServer(("127.0.0.1", PORT), handler)
threading.Thread(target=srv.serve_forever, daemon=True).start()

chars = sys.argv[1:] or ["日"]
with sync_playwright() as p:
    kwargs = {"args": ["--no-sandbox", "--disable-dev-shm-usage", "--disable-gpu"],
              "env": dict(os.environ, LD_LIBRARY_PATH=T.find_libs())}
    ch = T.find_chrome()
    if ch:
        kwargs["executable_path"] = ch
    b = p.chromium.launch(**kwargs)
    ctx = b.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=2)
    pg = ctx.new_page()
    for c in chars:
        pg.goto("http://127.0.0.1:%d/index.html#/char/%s" % (PORT, quote(c)), wait_until="networkidle")
        pg.wait_for_timeout(300)
        info = pg.evaluate("""() => {
          var m = document.querySelector('.mind').getBoundingClientRect();
          var out = {mind: [m.x, m.y, m.width, m.height], nodes: [], labels: []};
          document.querySelectorAll('.node:not(.center)').forEach(function (e) {
            var r = e.getBoundingClientRect();
            out.nodes.push({c: e.getAttribute('data-c'), x: Math.round(r.x-m.x), y: Math.round(r.y-m.y), w: Math.round(r.width), h: Math.round(r.height)});
          });
          document.querySelectorAll('.plabel').forEach(function (e) {
            var r = e.getBoundingClientRect();
            out.labels.push({o: e.getAttribute('data-owner'), t: e.textContent.trim(), x: Math.round(r.x-m.x), y: Math.round(r.y-m.y), w: Math.round(r.width), h: Math.round(r.height)});
          });
          return out;
        }""")
        print("==", c, "mind", info["mind"])
        for n in info["nodes"]:
            print("  node ", n)
        for l in info["labels"]:
            print("  label", l)
    b.close()
srv.shutdown()
