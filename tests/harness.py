# -*- coding: utf-8 -*-
"""한자끝판왕 테스트 도구.

- quickjs: DOM 없이 데이터·핵심 로직·저장 로직을 실제 JS로 실행해 검사한다.
- playwright: 실제 화면을 폰(390×844)·태블릿 가로(1180×820)로 띄워 조작·스크린샷을 확인한다.
"""
import functools
import http.server
import json
import os
import socketserver
import threading

import quickjs

HERE = os.path.dirname(os.path.abspath(__file__))
APP = os.path.dirname(HERE)
SCREENS = os.path.join(APP, "screens")

JS_FILES = [
    "data/basics.js",
    "data/derived.js",
    "data/words.js",
    "data/plus.js",
    "data/collections.js",
    "data/soundheads.js",
    "data/packs.js",
    "data/extras.js",
    "data/word_en.js",
    "data/senses.js",
    "js/core.js",
    "js/pictograms.js",
    "data/doodles.js",
    "js/store.js",
    "data/taxonomy.js",
    "js/tax.js",
    "js/scenes.js",
]

STUB = """
var window = this;
var __ls = {};
var localStorage = {
  getItem: function (k) { return Object.prototype.hasOwnProperty.call(__ls, k) ? __ls[k] : null; },
  setItem: function (k, v) { __ls[k] = String(v); },
  removeItem: function (k) { delete __ls[k]; }
};
"""


def make_ctx():
    """데이터와 로직을 올린 새 JS 실행 문맥(테스트마다 독립)."""
    ctx = quickjs.Context()
    ctx.eval(STUB)
    for rel in JS_FILES:
        with open(os.path.join(APP, rel), encoding="utf-8") as f:
            ctx.eval(f.read())
    return ctx


def js(ctx, expr):
    return ctx.eval(expr)


def j(ctx, expr):
    return json.loads(ctx.eval("JSON.stringify(" + expr + ")"))
