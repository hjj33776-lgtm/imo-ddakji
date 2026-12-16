#!/usr/bin/env python3
"""이모딱지 빌드 — 폰트 서브셋 + index.html 주입 + PWA 파일 생성."""
from __future__ import annotations

import datetime
import json
import pathlib
import re
import subprocess

from fontTools import subset
from fontTools.ttLib import TTFont

ROOT = pathlib.Path(__file__).resolve().parent
FONTS_SRC = ROOT.parents[1] / "fonts"
VER = "20261216a"

WEIGHTS = {400: "Pretendard-Regular.ttf", 600: "Pretendard-SemiBold.ttf", 800: "Pretendard-ExtraBold.ttf"}
EXTRA = " ·—…‘’“”《》〈〉×＋－→←↑↓✓★☆♥₩%()[]{}<>/\\|@#&*+=~^$:;,.!?'\"0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz"


def collect_text() -> str:
    parts = []
    for name in ("index.src.html", "assets/app.css", "assets/app.js", "data/stickers.json"):
        parts.append((ROOT / name).read_text(encoding="utf-8"))
    return "".join(parts) + EXTRA


def build_fonts():
    out = ROOT / "assets" / "fonts"
    out.mkdir(parents=True, exist_ok=True)
    text = collect_text()
    chars = sorted(set(text))
    for weight, fname in WEIGHTS.items():
        dst = out / f"pretendard-{weight}.woff2"
        opts = subset.Options()
        opts.flavor = "woff2"
        opts.desubroutinize = True
        opts.layout_features = ["*"]
        opts.name_IDs = ["*"]
        opts.notdef_outline = True
        opts.recalc_bounds = True
        font = TTFont(FONTS_SRC / fname)
        sub = subset.Subsetter(options=opts)
        sub.populate(text="".join(chars))
        sub.subset(font)
        font.flavor = "woff2"
        font.save(str(dst))
        print(f"  {dst.name}: {dst.stat().st_size/1024:.1f}KB / {len(chars)}자")


def build_html(stickers: list[dict]):
    src = (ROOT / "index.src.html").read_text(encoding="utf-8")
    data = json.dumps(stickers, ensure_ascii=False, separators=(",", ":"))
    if "__STICKERS_JSON__" not in src:
        raise SystemExit("index.src.html에 __STICKERS_JSON__ 자리표시자가 없습니다")
    html = src.replace("__STICKERS_JSON__", data).replace("__VER__", VER)
    (ROOT / "index.html").write_text(html, encoding="utf-8")
    return html


def build_sw(stickers: list[dict]):
    files = ["./", "./index.html", "./manifest.webmanifest",
             f"./assets/app.css?v={VER}", f"./assets/app.js?v={VER}",
             "./assets/favicon.svg", "./assets/icon-192.png", "./assets/icon-512.png",
             "./assets/apple-touch-icon.png", "./assets/og.png",
             "./assets/fonts/pretendard-400.woff2", "./assets/fonts/pretendard-600.woff2",
             "./assets/fonts/pretendard-800.woff2"]
    for s in stickers:
        files.append("./" + s["src"])
        if s.get("srcDark"):
            files.append("./" + s["srcDark"])
    js = f"""/* 이모딱지 서비스 워커 — 앱 화면과 스티커 그림을 기기에 저장해 오프라인에서도 연다.
   기록(즐겨찾기·최근 사용)은 localStorage에만 있고, 이 워커는 그것을 읽거나 보내지 않는다. */
const CACHE = 'imo-ddakji-{VER}';
const CORE = {json.dumps(files[:12], ensure_ascii=False)};
const STICKERS = {json.dumps(files[12:], ensure_ascii=False)};

self.addEventListener('install', e => {{
  e.waitUntil((async () => {{
    const c = await caches.open(CACHE);
    await Promise.all(CORE.map(u => c.add(u).catch(() => {{}})));
    // 스티커는 8장씩 끊어 담는다(한 번에 다 받으면 실패 지점이 커진다)
    for (let i = 0; i < STICKERS.length; i += 8) {{
      await Promise.all(STICKERS.slice(i, i + 8).map(u => c.add(u).catch(() => {{}})));
    }}
    await self.skipWaiting();
  }})());
}});

self.addEventListener('activate', e => {{
  e.waitUntil(
    caches.keys()
      .then(keys => Promise.all(keys
        .filter(k => k !== CACHE && k.indexOf('imo-ddakji') === 0)
        .map(k => caches.delete(k))))
      .then(() => self.clients.claim())
  );
}});

self.addEventListener('fetch', e => {{
  const req = e.request;
  if (req.method !== 'GET') return;
  const url = new URL(req.url);
  if (url.origin !== location.origin) return;   // 외부 요청은 건드리지 않는다
  if (req.mode === 'navigate') {{
    e.respondWith(
      fetch(req).then(r => {{
        if (r && r.ok && r.type === 'basic') {{
          const copy = r.clone();
          caches.open(CACHE).then(c => c.put('./index.html', copy)).catch(() => {{}});
        }}
        return r;
      }}).catch(() => caches.match('./index.html').then(r => r || caches.match('./')))
    );
    return;
  }}
  e.respondWith(
    caches.match(req, {{ ignoreSearch: true }}).then(hit => hit || fetch(req).then(r => {{
      if (r && r.status === 200 && r.type === 'basic') {{
        const copy = r.clone();
        caches.open(CACHE).then(c => c.put(req, copy)).catch(() => {{}});
      }}
      return r;
    }}).catch(() => hit))
  );
}});

self.addEventListener('message', e => {{
  if (e.data === 'skipWaiting') self.skipWaiting();
}});
"""
    (ROOT / "sw.js").write_text(js, encoding="utf-8")


def build_meta():
    manifest = {
        "name": "이모딱지 — 누르면 바로 붙는 무료 이모티콘",
        "short_name": "이모딱지",
        "description": "무료 이모티콘·스티커 72종을 클릭 한 번에 복사해 카톡·노션·메일에 붙여넣는 웹앱. 즐겨찾기·최근 사용·투명 PNG 저장·오프라인 지원.",
        "lang": "ko",
        "dir": "ltr",
        "start_url": "./",
        "scope": "./",
        "display": "standalone",
        "display_override": ["standalone", "minimal-ui"],
        "orientation": "any",
        "background_color": "#F7F3EC",
        "theme_color": "#241B14",
        "categories": ["utilities", "productivity", "social"],
        "icons": [
            {"src": "assets/icon-192.png", "sizes": "192x192", "type": "image/png", "purpose": "any"},
            {"src": "assets/icon-512.png", "sizes": "512x512", "type": "image/png", "purpose": "any"},
            {"src": "assets/icon-maskable-512.png", "sizes": "512x512", "type": "image/png", "purpose": "maskable"},
            {"src": "assets/favicon.svg", "sizes": "any", "type": "image/svg+xml", "purpose": "any"}
        ],
        "shortcuts": [
            {"name": "스티커 고르기", "short_name": "스티커", "url": "./#pick", "icons": [{"src": "assets/icon-192.png", "sizes": "192x192"}]},
            {"name": "붙이는 방법", "short_name": "사용법", "url": "./#how", "icons": [{"src": "assets/icon-192.png", "sizes": "192x192"}]}
        ]
    }
    (ROOT / "manifest.webmanifest").write_text(json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8")

    (ROOT / "robots.txt").write_text("User-agent: *\nAllow: /\n\nSitemap: https://hjj33776-lgtm.github.io/imo-ddakji/sitemap.xml\n", encoding="utf-8")
    today = datetime.date.today().isoformat()
    (ROOT / "sitemap.xml").write_text(
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
        '  <url>\n    <loc>https://hjj33776-lgtm.github.io/imo-ddakji/</loc>\n'
        f'    <lastmod>{today}</lastmod>\n    <changefreq>weekly</changefreq>\n    <priority>1.0</priority>\n'
        '  </url>\n</urlset>\n', encoding="utf-8")
    (ROOT / ".nojekyll").write_text("", encoding="utf-8")


if __name__ == "__main__":
    data = json.loads((ROOT / "data" / "stickers.json").read_text(encoding="utf-8"))
    print("폰트 서브셋")
    build_fonts()
    build_html(data)
    build_sw(data)
    build_meta()
    size = (ROOT / "index.html").stat().st_size
    print(f"index.html {size/1024:.1f}KB · 스티커 {len(data)}종 · VER {VER}")
