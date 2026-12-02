#!/usr/bin/env python3
"""Build the Headlines app's page (headlines/index.html) from the gallery's index.html.

Headlines is the gallery's code with its own stories, defaults and settings (window.SS_THEME), living at
…/gallery-approach/headlines/. The site's publish workflow runs this before every deploy, so the page always
matches the gallery's current code. Standard library only.

Usage: python3 scripts/build_headlines_page.py
"""
import json, re
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
HL = REPO / 'headlines'


def defaults(cfg):
    museum = ['paintings', 'photography', 'landmarks', 'posters', 'science', 'space', 'cartoons', 'video']
    return {
        'slideSeconds': 15,
        'shuffle': True,                 # one topic at a time, a few stories each
        'fxMode': 'subtle',
        'personalOn': False,
        'weights': {'living': 0, 'generative': -1, **{'hl_' + s['id']: 2 for s in cfg['sources']}},
        'genres': {**{g: False for g in museum}, 'x': False},
        'flight': {'strip': 'off'},
        'hl': {'maxAge': 72, 'text': True},
    }


def theme(cfg):
    t = {'id': 'headlines', 'store': 'hl:', 'root': '../', 'assets': '', 'sw': '../sw.js', 'brand': ['Head', 'lines'],
         'timers': [10, 15, 20, 30, 45, 60, 120, 300], 'runWord': 'Now', 'board': [],
         'defaults': defaults(cfg),
         'hl': {'topics': cfg['topics'], 'sources': [{k: s[k] for k in ('id', 'name', 'topic', 'home') if k in s} for s in cfg['sources']]}}
    return '<script>window.SS_THEME = ' + json.dumps(t, ensure_ascii=False, separators=(',', ':')) + ';</script>\n'


def page(src, cfg):
    s = src
    s = s.replace('<title>Gallery Approach</title>', '<title>Headlines</title>')
    s = re.sub(r'<meta name="description" content="[^"]*">', '<meta name="description" content="A revolving magazine of the latest stories: men\'s style, women\'s fashion, watches, tech, Hacker News, cars and science.">', s)
    s = s.replace('content="Gallery">', 'content="Headlines">')
    s = s.replace('href="assets/icons/icon-192.png"', 'href="icons/icon-192.png"').replace('href="assets/icons/icon-180.png"', 'href="icons/icon-180.png"')
    s = s.replace('<link rel="stylesheet" href="css/app.css">', '<link rel="stylesheet" href="../css/app.css">\n<link rel="stylesheet" href="theme.css">')
    s = s.replace('<div class="boot-mark">Gallery <em>Approach</em></div><div class="boot-sub">hanging the first picture…</div>',
                  '<div class="boot-mark">Head<em>lines</em></div><div class="boot-sub">gathering the latest stories…</div>')
    s = s.replace('<script src="js/core.js"></script>', theme(cfg) + '<script src="js/core.js"></script>')
    s = re.sub(r'<script src="js/([\w.]+)"></script>', lambda m: f'<script src="../js/{m.group(1)}"></script>', s)
    s = s.replace('<script src="../js/main.js"></script>', '<script src="js/hl.js"></script>\n<script src="../js/main.js"></script>')
    for need in ('SS_THEME', 'js/hl.js', 'theme.css', '../js/core.js', 'Head<em>lines</em>', 'icons/icon-192.png'):
        assert need in s, need
    return s


def manifest():
    m = {'name': 'Headlines', 'short_name': 'Headlines', 'description': 'A revolving magazine of the latest stories.',
         'start_url': './', 'scope': './', 'display': 'fullscreen', 'orientation': 'any', 'background_color': '#0b0c0f', 'theme_color': '#0b0c0f',
         'icons': [{'src': 'icons/icon-192.png', 'sizes': '192x192', 'type': 'image/png', 'purpose': 'any maskable'},
                   {'src': 'icons/icon-512.png', 'sizes': '512x512', 'type': 'image/png', 'purpose': 'any maskable'}]}
    return json.dumps(m, indent=2) + '\n'


def main():
    cfg = json.loads((HL / 'sources.json').read_text())
    src = (REPO / 'index.html').read_text()
    (HL / 'index.html').write_text(page(src, cfg))
    (HL / 'manifest.webmanifest').write_text(manifest())
    print(f"headlines/index.html: {len(cfg['topics'])} topics, {len(cfg['sources'])} publications")


if __name__ == '__main__':
    main()
