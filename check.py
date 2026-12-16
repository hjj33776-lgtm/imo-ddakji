#!/usr/bin/env python3
"""이모딱지 검수 — 로컬/라이브 공통.

python3 check.py            # 로컬 index.html
python3 check.py --live     # https://imo.pickteller.com/
"""
from __future__ import annotations

import functools
import http.server
import json
import os
import pathlib
import socketserver
import sys
import threading

os.environ.setdefault("PLAYWRIGHT_BROWSERS_PATH", "/workspace/.pw-browsers")
os.environ.setdefault("LD_LIBRARY_PATH", "/workspace/.libs/root/usr/lib/x86_64-linux-gnu")
os.environ.setdefault("TMPDIR", "/workspace/tmp/pw")
from playwright.sync_api import sync_playwright  # noqa: E402

ROOT = pathlib.Path(__file__).resolve().parent
PORT = 8941
LIVE = "https://imo.pickteller.com/"
OUT = ROOT / "screenshots"

PASS, FAIL = [], []


def ok(name, cond, detail=""):
    (PASS if cond else FAIL).append((name, detail))
    if not cond:
        print(f"  ✗ {name} {detail}")


class Quiet(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a):
        pass


class Server(socketserver.TCPServer):
    allow_reuse_address = True


def serve():
    httpd = Server(("127.0.0.1", PORT), functools.partial(Quiet, directory=str(ROOT)))
    threading.Thread(target=httpd.serve_forever, daemon=True).start()
    return httpd


WIDTHS = [320, 360, 390, 412, 768, 1280, 1440]


def run(base: str, live: bool):
    with sync_playwright() as p:
        b = p.chromium.launch(args=["--force-color-profile=srgb"])

        # ── 1. 레이아웃 전수 ─────────────────────────────
        print("\n[1] 레이아웃", "라이브" if live else "로컬")
        for w in WIDTHS:
            ctx = b.new_context(viewport={"width": w, "height": 900}, locale="ko-KR",
                                is_mobile=w < 700, has_touch=w < 700, device_scale_factor=1)
            pg = ctx.new_page()
            errs = []
            pg.on("console", lambda m: errs.append(m.text) if m.type == "error" else None)
            pg.on("pageerror", lambda e: errs.append(str(e)))
            ext = []
            origin = base.split("/index.html")[0]
            pg.on("request", lambda r: ext.append(r.url) if not r.url.startswith(origin) and not r.url.startswith("data:") else None)
            pg.goto(base, wait_until="load")
            pg.wait_for_timeout(700)
            sw = pg.evaluate("document.documentElement.scrollWidth")
            iw = pg.evaluate("window.innerWidth")
            ok(f"{w}px 문서 가로 넘침 0", sw <= iw + 1, f"{sw}>{iw}")
            # 넘치는 요소 검사
            over = pg.evaluate("""() => {
              const out = [];
              const iw = innerWidth;
              document.querySelectorAll('body *').forEach(el => {
                const cs = getComputedStyle(el);
                if (cs.position === 'fixed' || cs.display === 'none' || cs.visibility === 'hidden') return;
                const r = el.getBoundingClientRect();
                if (r.width < 1 || r.height < 1) return;
                if (r.right > iw + 1.5 || r.left < -1.5) {
                  // 가로 스크롤 컨테이너 내부는 제외
                  let n = el.parentElement, inScroll = false;
                  while (n && n !== document.body) {
                    const s = getComputedStyle(n);
                    if (s.overflowX === 'auto' || s.overflowX === 'scroll') { inScroll = true; break; }
                    n = n.parentElement;
                  }
                  if (!inScroll) out.push(el.className + '|' + Math.round(r.left) + ',' + Math.round(r.right));
                }
              });
              return out.slice(0, 6);
            }""")
            ok(f"{w}px 요소 넘침 0", len(over) == 0, str(over))
            ok(f"{w}px 콘솔 에러 0", len(errs) == 0, str(errs[:2]))
            if not live:
                ok(f"{w}px 외부 요청 0", len(ext) == 0, str(ext[:3]))
            # 히어로·칩·카드 존재
            ok(f"{w}px 카드 {72}장", pg.eval_on_selector_all(".stk", "els => els.length") == 72,
               str(pg.eval_on_selector_all(".stk", "els => els.length")))
            ok(f"{w}px 칩 7개", pg.eval_on_selector_all(".chip", "els => els.length") == 7)
            # 잘림: 카드 안 이미지가 카드 밖으로?
            cut = pg.evaluate("""() => {
              const bad = [];
              document.querySelectorAll('.stk').forEach(c => {
                const cr = c.getBoundingClientRect(), m = c.querySelector('.stk-media');
                if (!m) return;
                const mr = m.getBoundingClientRect();
                if (mr.right > cr.right + 1 || mr.left < cr.left - 1) bad.push(c.dataset.id);
              });
              return bad;
            }""")
            ok(f"{w}px 카드 이미지 잘림 0", len(cut) == 0, str(cut[:4]))
            # 히어로 텍스트가 히어로 밖으로 나가지 않는지
            hb = pg.evaluate("""() => {
              const h = document.querySelector('.hero h1'), w = document.querySelector('.hero-in');
              if (!h || !w) return 1;
              const hr = h.getBoundingClientRect(), wr = w.getBoundingClientRect();
              return (hr.right <= wr.right + 1 && hr.left >= wr.left - 1) ? 0 : 1;
            }""")
            ok(f"{w}px 히어로 제목 정렬", hb == 0)
            pg.screenshot(path=str(OUT / f"chk-{w}.png"), full_page=False)
            ctx.close()

        # ── 2. 기능 ──────────────────────────────────────
        print("\n[2] 기능")
        ctx = b.new_context(viewport={"width": 1280, "height": 900}, locale="ko-KR",
                            permissions=["clipboard-read", "clipboard-write"], accept_downloads=True)
        pg = ctx.new_page()
        errs = []
        pg.on("pageerror", lambda e: errs.append(str(e)))
        pg.goto(base, wait_until="load")
        pg.wait_for_timeout(800)

        # 칩 필터
        pg.click('.chip[data-cat="cheer"]')
        pg.wait_for_timeout(200)
        n = pg.eval_on_selector_all(".stk", "els => els.length")
        ok("칩 ‘응원’ 필터 8종", n == 8, str(n))
        ok("칩 선택 표시", pg.get_attribute('.chip[data-cat="cheer"]', "aria-selected") == "true")
        pg.click('.chip[data-cat="all"]')
        pg.wait_for_timeout(200)

        # 검색
        pg.fill("#search", "회의")
        pg.wait_for_timeout(320)
        n = pg.eval_on_selector_all(".stk", "els => els.length")
        ok("검색 ‘회의’ 1종", n == 1, str(n))
        pg.fill("#search", "없는검색어zz")
        pg.wait_for_timeout(320)
        ok("검색 결과 없음 안내", pg.is_visible("#empty"))
        ok("결과 없음 카드 0", pg.eval_on_selector_all(".stk", "els => els.length") == 0)
        pg.fill("#search", "")
        pg.wait_for_timeout(320)
        ok("검색 초기화 72종", pg.eval_on_selector_all(".stk", "els => els.length") == 72)

        # 복사
        pg.click('.stk[data-id="gomawo"] .stk-btn')
        pg.wait_for_timeout(700)
        clip = pg.evaluate("""async () => {
          try {
            const items = await navigator.clipboard.read();
            const types = [];
            let size = 0;
            for (const it of items) { types.push(...it.types); if (it.types.includes('image/png')) {
              const b = await it.getType('image/png'); size = b.size; } }
            return { types, size };
          } catch (e) { return { error: String(e) }; }
        }""")
        ok("클립보드에 image/png", "image/png" in (clip.get("types") or []), json.dumps(clip))
        ok("클립보드 PNG 크기>5KB", (clip.get("size") or 0) > 5000, str(clip.get("size")))
        ok("복사 토스트", pg.is_visible("#toast") and "복사했어요" in pg.inner_text("#toastTxt"),
           pg.inner_text("#toastTxt")[:40])
        ok("최근 쓴 스티커 노출", pg.is_visible("#recentBlock"))
        ok("최근 1개", pg.eval_on_selector_all("#recentRow .mini", "els => els.length") == 1)

        # 저장(다운로드)
        with pg.expect_download(timeout=15000) as dl:
            pg.click('.stk[data-id="hwaiting"] .stk-save')
        d = dl.value
        path = d.path()
        data = pathlib.Path(path).read_bytes() if path else b""
        ok("PNG 다운로드 파일명", "이모딱지" in (d.suggested_filename or "") and d.suggested_filename.endswith(".png"),
           d.suggested_filename)
        ok("다운로드 PNG 시그니처", data[:8] == b"\x89PNG\r\n\x1a\n", str(data[:8]))
        if data:
            from PIL import Image
            im = Image.open(pathlib.Path(path))
            ok("PNG 480×480", im.size == (480, 480), str(im.size))
            ok("PNG 투명 배경", im.mode == "RGBA" and im.getextrema()[3][0] == 0, im.mode)

        # 배경을 짙게 해도 저장 PNG는 투명 (복사·저장은 항상 투명, 배경은 미리보기 전용)
        pg.click('.bar .bgseg button[data-bg="dark"]')
        pg.wait_for_timeout(200)
        with pg.expect_download(timeout=15000) as dl2:
            pg.click('.stk[data-id="gomawo"] .stk-save')
        path2 = dl2.value.path()
        if path2:
            from PIL import Image
            im2 = Image.open(pathlib.Path(path2))
            ok("짙은 배경에서도 저장은 투명 PNG", im2.mode == "RGBA" and im2.getextrema()[3][0] == 0, im2.mode)
        pg.click('.bar .bgseg button[data-bg="transparent"]')
        pg.wait_for_timeout(200)

        # 터치 영역
        sz = pg.eval_on_selector('.stk-fav', "el => { const r = el.getBoundingClientRect(); return Math.round(Math.min(r.width, r.height)); }")
        ok("즐겨찾기 버튼 32px 이상", sz >= 32, str(sz))

        # 즐겨찾기
        pg.click('.stk[data-id="joa"] .stk-fav')
        pg.wait_for_timeout(250)
        ok("즐겨찾기 눌림", pg.get_attribute('.stk[data-id="joa"] .stk-fav', "aria-pressed") == "true")
        ok("즐겨찾기 트레이", pg.is_visible("#favBlock"))
        fav_ids = pg.evaluate("JSON.parse(localStorage.getItem('imoddakji:fav'))")
        ok("즐겨찾기 저장", fav_ids == ["joa"], str(fav_ids))

        # 배경 전환 + 모노 다크 변형
        pg.click('.bar .bgseg button[data-bg="dark"]')
        pg.wait_for_timeout(300)
        ok("배경 data-bg=dark", pg.get_attribute("body", "data-bg") == "dark")
        src = pg.get_attribute('.stk[data-id="m_i02_clock"] img', "src")
        ok("모노 스티커 다크 변형 사용", src.endswith("_d.webp"), src)
        pg.click('.bar .bgseg button[data-bg="white"]')
        pg.wait_for_timeout(250)
        src = pg.get_attribute('.stk[data-id="m_i02_clock"] img', "src")
        ok("밝은 배경에서 라이트 변형", src.endswith("clock.webp"), src)
        pg.click('.bar .bgseg button[data-bg="transparent"]')

        # 테마
        pg.click("#themeBtn")
        pg.wait_for_timeout(250)
        ok("다크 테마 전환", pg.get_attribute("html", "data-theme") == "dark")
        pg.screenshot(path=str(OUT / "chk-dark.png"))
        pg.click("#themeBtn")
        pg.wait_for_timeout(200)

        # 새로고침 후 유지
        pg.reload(wait_until="load")
        pg.wait_for_timeout(800)
        ok("새로고침 후 즐겨찾기 유지", pg.is_visible("#favBlock"))
        ok("새로고침 후 최근 유지", pg.is_visible("#recentBlock"))

        # 상세 보기 (롱프레스)
        pg.eval_on_selector('.stk[data-id="saranghae"]', "el => el.scrollIntoView({block:'center'})")
        pg.wait_for_timeout(400)
        box = pg.eval_on_selector('.stk[data-id="saranghae"] .stk-btn', "el => { const r = el.getBoundingClientRect(); return {x: r.x + r.width/2, y: r.y + r.height/2}; }")
        pg.mouse.move(box["x"], box["y"])
        pg.mouse.down()
        pg.wait_for_timeout(700)
        pg.mouse.up()
        pg.wait_for_timeout(350)
        ok("길게 눌러 상세 열림", pg.eval_on_selector("#detail", "el => el.open === true"))
        ok("상세 이름", "사랑해" in pg.inner_text("#detailName"))
        pg.screenshot(path=str(OUT / "chk-detail.png"))

        # 상세 창에서 복사 → 창 안에 결과 안내(토스트는 최상위 레이어에 가림)
        pg.click("#detailCopy")
        pg.wait_for_timeout(600)
        ok("상세 창 안 복사 안내", pg.is_visible("#detailStatus") and "복사했어요" in pg.inner_text("#detailStatus"),
           pg.inner_text("#detailStatus")[:40])
        ok("상세 창 안내 시 토스트는 숨김", not pg.is_visible("#toast") or not pg.is_visible("#toastTxt"))
        # 상세 창에서 배경을 바꾸면 모노 이미지도 다크 변형으로 바뀐다
        pg.keyboard.press("Escape")
        pg.wait_for_timeout(200)
        pg.click('.stk[data-id="m_i02_clock"] .stk-btn', modifiers=["Shift"])
        pg.wait_for_timeout(150)
        pg.eval_on_selector('.stk[data-id="m_i02_clock"]', "el => el.scrollIntoView({block:'center'})")
        pg.wait_for_timeout(300)
        b2 = pg.eval_on_selector('.stk[data-id="m_i02_clock"] .stk-btn', "el => { const r = el.getBoundingClientRect(); return {x: r.x + r.width/2, y: r.y + r.height/2}; }")
        pg.mouse.move(b2["x"], b2["y"]); pg.mouse.down(); pg.wait_for_timeout(650); pg.mouse.up()
        pg.wait_for_timeout(350)
        if pg.eval_on_selector("#detail", "el => el.open === true"):
            pg.click('#detail .bgseg button[data-bg="dark"]')
            pg.wait_for_timeout(250)
            dsrc = pg.get_attribute("#detailImg", "src")
            ok("상세 창 배경 전환 시 다크 변형", dsrc.endswith("_d.webp"), dsrc)
            pg.click('#detail .bgseg button[data-bg="transparent"]')
            pg.wait_for_timeout(150)
        else:
            ok("상세 창 배경 전환 시 다크 변형", False, "상세가 열리지 않음")
        pg.keyboard.press("Escape")
        pg.wait_for_timeout(250)
        ok("Esc로 상세 닫힘", pg.eval_on_selector("#detail", "el => el.open === false"))

        # 칩 키보드: 선택해도 포커스가 칩에 남는다
        pg.focus('.chip[data-cat="all"]')
        pg.keyboard.press("ArrowRight")
        pg.wait_for_timeout(200)
        foc = pg.evaluate("document.activeElement && document.activeElement.dataset ? document.activeElement.dataset.cat : null")
        ok("방향키로 칩 이동", foc == "reaction", str(foc))
        sel = pg.get_attribute('.chip[data-cat="reaction"]', "aria-selected")
        ok("방향키 이동 후 필터 적용", sel == "true")
        pg.click('.chip[data-cat="all"]')
        pg.wait_for_timeout(200)

        # 텍스트 확대(200%) 가로 넘침
        pg.evaluate("document.documentElement.style.fontSize='20px'")
        pg.wait_for_timeout(200)
        sw = pg.evaluate("document.documentElement.scrollWidth")
        ok("글자 20px에서도 넘침 0", sw <= 1281, str(sw))
        pg.evaluate("document.documentElement.style.fontSize=''")

        # 접근성 기본
        ok("모든 이미지 alt", pg.evaluate("""() => Array.from(document.images).every(i => i.hasAttribute('alt'))"""))
        ok("버튼 이름 있음", pg.evaluate("""() => Array.from(document.querySelectorAll('button')).every(b => (b.getAttribute('aria-label')||b.textContent||'').trim().length > 0)"""))
        ok("한 페이지 h1 1개", pg.eval_on_selector_all("h1", "els => els.length") == 1)
        ok("언어 ko", pg.get_attribute("html", "lang") == "ko")
        ok("폰트 로드(자체 호스팅)", pg.evaluate("""() => document.fonts.check('700 16px "Pretendard Variable"')"""))

        # PWA 파일
        root = base.split("/index.html")[0].rstrip("/")
        for f in ("manifest.webmanifest", "sw.js", "assets/icon-192.png", "assets/og.png",
                  "assets/fonts/pretendard-800.woff2", "robots.txt", "sitemap.xml"):
            r = pg.request.get(root + "/" + f)
            ok(f"{f} 200", r.status == 200, str(r.status))
        man = json.loads(pg.request.get(root + "/manifest.webmanifest").text())
        ok("manifest 이름", "이모딱지" in man.get("name", ""))
        ok("manifest 아이콘 4종", len(man.get("icons", [])) == 4, str(len(man.get("icons", []))))

        # 서비스워커 + 오프라인
        pg.wait_for_timeout(1800)
        sw_ready = pg.evaluate("""async () => {
          if (!('serviceWorker' in navigator)) return 'none';
          const r = await navigator.serviceWorker.getRegistration();
          return r ? (r.active ? 'active' : 'waiting') : 'none';
        }""")
        ok("서비스워커 등록", sw_ready in ("active", "waiting"), str(sw_ready))
        cached = pg.evaluate("""async () => {
          const names = await caches.keys();
          let n = 0;
          for (const nm of names) { const c = await caches.open(nm); n += (await c.keys()).length; }
          return { names, n };
        }""")
        ok("스티커 캐시 60개 이상", cached.get("n", 0) >= 60, json.dumps(cached)[:120])
        pg.wait_for_timeout(1200)
        off_txt = pg.inner_text("#offlineState")
        ok("오프라인 준비 상태 표시", "오프라인" in off_txt, off_txt)

        if not live:
            ctx.set_offline(True)
            pg2 = ctx.new_page()
            pg2.goto(base, wait_until="load")
            pg2.wait_for_timeout(900)
            ok("오프라인에서도 열림", pg2.eval_on_selector_all(".stk", "els => els.length") == 72)
            ok("오프라인 스티커 그림 로드", pg2.evaluate("""() => {
              const im = document.querySelector('.stk[data-id="gomawo"] img');
              return im && im.complete && im.naturalWidth > 100;
            }"""))
            ctx.set_offline(False)

        ok("기능 중 페이지 에러 0", len(errs) == 0, str(errs[:2]))
        ctx.close()
        share_checks(b, base)
        fix_checks(b, base)
        b.close()


ANDROID_UA = ("Mozilla/5.0 (Linux; Android 14; Pixel 8) AppleWebKit/537.36 "
              "(KHTML, like Gecko) Chrome/131.0.0.0 Mobile Safari/537.36")

SHARE_STUB = r"""
(() => {
  window.__shareCalls = [];
  Object.defineProperty(navigator, 'canShare', {
    configurable: true,
    value: (data) => !!(data && data.files && data.files.length > 0 && data.files[0].type === 'image/png')
  });
  Object.defineProperty(navigator, 'share', {
    configurable: true,
    value: (data) => {
      const f = data && data.files && data.files[0];
      window.__shareCalls.push({ count: data.files ? data.files.length : 0,
        name: f ? f.name : '', type: f ? f.type : '', size: f ? f.size : 0 });
      return Promise.resolve();
    }
  });
})();
"""

SHARE_ABORT_STUB = r"""
(() => {
  window.__shareCalls = 0;
  Object.defineProperty(navigator, 'canShare', { configurable: true, value: () => true });
  Object.defineProperty(navigator, 'share', {
    configurable: true,
    value: () => {
      window.__shareCalls++;
      return Promise.reject(new DOMException('Share canceled', 'AbortError'));
    }
  });
})();
"""

SHARE_NONE_STUB = r"""
(() => {
  Object.defineProperty(navigator, 'canShare', { configurable: true, value: undefined });
  Object.defineProperty(navigator, 'share', { configurable: true, value: undefined });
})();
"""


def share_checks(b, base: str):
    """Web Share 파일 공유 분기 — 지원·취소(AbortError)·미지원 폴백."""
    print("\n[3] 카톡·앱 보내기(Web Share)")

    # A. 지원 환경 + 안드로이드 UA: 카드·상세 버튼 호출, 모바일 복사 안내·토스트 액션
    ctx = b.new_context(viewport={"width": 390, "height": 844}, locale="ko-KR",
                        user_agent=ANDROID_UA, is_mobile=True, has_touch=True,
                        permissions=["clipboard-read", "clipboard-write"], accept_downloads=True)
    ctx.add_init_script(SHARE_STUB)
    pg = ctx.new_page()
    errs = []
    pg.on("console", lambda m: errs.append(m.text) if m.type == "error" else None)
    pg.on("pageerror", lambda e: errs.append(str(e)))
    pg.goto(base, wait_until="load")
    pg.wait_for_timeout(800)
    ok("카드 공유 버튼 72개", pg.eval_on_selector_all(".stk-share", "els => els.length") == 72,
       str(pg.eval_on_selector_all(".stk-share", "els => els.length")))
    ok("공유 지원 환경에서 카드 공유 버튼 노출", pg.is_visible('.stk[data-id="gomawo"] .stk-share'))
    ok("상세 창 공유 버튼 활성(지원 환경)", not pg.eval_on_selector("#detailShare", "el => el.hidden")
       and "카톡·앱으로 보내기" in pg.inner_text("#detailShare"))
    sw = pg.evaluate("document.documentElement.scrollWidth")
    ok("공유 버튼 노출 390px 가로 넘침 0", sw <= 391, str(sw))
    outside = pg.evaluate("""() => {
      const bad = [];
      document.querySelectorAll('.stk').forEach(c => {
        const b = c.querySelector('.stk-share'); if (!b || b.hidden) return;
        const cr = c.getBoundingClientRect(), br = b.getBoundingClientRect();
        if (br.left < cr.left - 1 || br.right > cr.right + 1 || br.top < cr.top - 1 || br.bottom > cr.bottom + 1)
          bad.push(c.dataset.id);
      });
      return bad;
    }""")
    ok("카드 공유 버튼이 카드 밖으로 넘침 0", len(outside) == 0, str(outside[:5]))

    # 카드 공유 버튼 → navigator.share({files:[File]})
    pg.click('.stk[data-id="gomawo"] .stk-share')
    pg.wait_for_timeout(800)
    calls = pg.evaluate("window.__shareCalls")
    ok("카드 공유 버튼이 navigator.share 호출", len(calls) == 1 and calls[0]["count"] == 1, json.dumps(calls))
    if calls:
        ok("공유 파일 image/png", calls[0]["type"] == "image/png", str(calls[0]))
        ok("공유 파일명 이모딱지 PNG", "이모딱지" in calls[0]["name"] and calls[0]["name"].endswith(".png"), calls[0]["name"])
        ok("공유 파일 크기 > 5KB", calls[0]["size"] > 5000, str(calls[0]["size"]))

    # 상세 창 공유 버튼
    pg.evaluate("window.__imo.openDetail(window.__imo.data[0])")
    pg.wait_for_timeout(200)
    ok("상세 창 공유 버튼 보임", pg.is_visible("#detailShare"))
    pg.click("#detailShare")
    pg.wait_for_timeout(800)
    calls2 = pg.evaluate("window.__shareCalls")
    ok("상세 창 공유 버튼이 navigator.share 호출", len(calls2) == 2, str(len(calls2)))
    pg.keyboard.press("Escape")
    pg.wait_for_timeout(300)

    # 모바일 복사 완료 안내 + 토스트 액션
    pg.click('.stk[data-id="gomawo"] .stk-btn')
    pg.wait_for_timeout(1000)
    toast_txt = pg.inner_text("#toastTxt")
    ok("모바일 복사 안내 현실화", "복사했어요" in toast_txt and "카톡·앱으로 보내기" in toast_txt
       and "키보드 클립보드" in toast_txt, toast_txt[:120])
    tb = pg.evaluate("""() => {
      const t = document.querySelector('#toast').getBoundingClientRect();
      const bs = [...document.querySelectorAll('#toastActs button')].map(b => b.getBoundingClientRect());
      let overlap = false;
      for (let i = 0; i < bs.length; i++) for (let j = i + 1; j < bs.length; j++) {
        const a = bs[i], b = bs[j];
        if (!(a.right <= b.left + 0.5 || b.right <= a.left + 0.5 || a.bottom <= b.top + 0.5 || b.bottom <= a.top + 0.5)) overlap = true;
      }
      return { left: t.left, right: t.right, width: t.width, vw: innerWidth, sw: document.documentElement.scrollWidth, overlap };
    }""")
    ok("모바일 복사 토스트 폭·넘침 정상", tb["width"] >= 300 and tb["left"] >= -1 and tb["right"] <= tb["vw"] + 1
       and tb["sw"] <= tb["vw"] + 1 and not tb["overlap"], json.dumps(tb))
    acts = pg.eval_on_selector_all("#toastActs button", "els => els.map(e => e.textContent.trim())")
    ok("복사 성공 토스트에 공유 버튼", "카톡·앱으로 보내기" in acts, str(acts))
    ok("복사 성공 토스트에 PNG 저장 버튼", "PNG 저장" in acts, str(acts))
    if "카톡·앱으로 보내기" in acts:
        pg.locator("#toastActs button", has_text="카톡·앱으로 보내기").click()
        pg.wait_for_timeout(800)
        calls3 = pg.evaluate("window.__shareCalls")
        ok("복사 토스트 공유 버튼이 navigator.share 호출", len(calls3) == 3, str(len(calls3)))
    ok("공유 흐름 중 페이지 에러 0", len(errs) == 0, str(errs[:2]))
    ctx.close()

    # B. AbortError(공유창 닫기)는 아무 안내 없이 무시
    ctx = b.new_context(viewport={"width": 390, "height": 844}, locale="ko-KR",
                        user_agent=ANDROID_UA, is_mobile=True, has_touch=True)
    ctx.add_init_script(SHARE_ABORT_STUB)
    pg = ctx.new_page()
    errs = []
    pg.on("pageerror", lambda e: errs.append(str(e)))
    pg.goto(base, wait_until="load")
    pg.wait_for_timeout(700)
    pg.click('.stk[data-id="gomawo"] .stk-share')
    pg.wait_for_timeout(900)
    ok("AbortError도 navigator.share까지 호출", pg.evaluate("window.__shareCalls") == 1)
    ok("AbortError는 안내 없음", pg.evaluate("!document.querySelector('#toast').classList.contains('show')"))
    ok("AbortError 페이지 에러 0", len(errs) == 0, str(errs[:2]))
    ctx.close()

    # C. 미지원 환경: 버튼 클릭 시 PNG 저장/이미지 열기로 폴백
    ctx = b.new_context(viewport={"width": 390, "height": 844}, locale="ko-KR",
                        user_agent=ANDROID_UA, is_mobile=True, has_touch=True, accept_downloads=True)
    ctx.add_init_script(SHARE_NONE_STUB)
    pg = ctx.new_page()
    errs = []
    pg.on("pageerror", lambda e: errs.append(str(e)))
    pg.goto(base, wait_until="load")
    pg.wait_for_timeout(700)
    ok("공유 미지원 안드로이드에서도 공유 버튼 노출", pg.is_visible('.stk[data-id="gomawo"] .stk-share'))
    with pg.expect_download(timeout=15000) as dl:
        pg.click('.stk[data-id="gomawo"] .stk-share')
    d = dl.value
    ok("미지원 시 카드 공유 → PNG 다운로드 폴백", "이모딱지" in (d.suggested_filename or "")
       and (d.suggested_filename or "").endswith(".png"), d.suggested_filename)
    pg.wait_for_timeout(500)
    ok("미지원 폴백 안내 문구", "지원하지 않아 PNG" in pg.inner_text("#toastTxt"), pg.inner_text("#toastTxt")[:100])
    pg.evaluate("window.__imo.openDetail(window.__imo.data[0])")
    pg.wait_for_timeout(200)
    with pg.expect_download(timeout=15000) as dl2:
        pg.click("#detailShare")
    d2 = dl2.value
    ok("미지원 시 상세 공유 → PNG 다운로드 폴백", "이모딱지" in (d2.suggested_filename or "")
       and (d2.suggested_filename or "").endswith(".png"), d2.suggested_filename)
    ok("미지원 폴백 페이지 에러 0", len(errs) == 0, str(errs[:2]))
    ctx.close()


CHIP_WIDTHS = [320, 360, 375, 390, 412, 480, 600, 720, 768, 820, 900, 1000,
               1024, 1100, 1180, 1200, 1280, 1366, 1440]


def _lum(p):
    return 0.2126 * p[0] + 0.7152 * p[1] + 0.0722 * p[2]


def fix_checks(b, base: str):
    """다크투명 시인성(6조합) · 카드 버튼/이미지 겹침 0 · 필터 칩 잘림 0."""
    print("\n[4] 카드 버튼 겹침 0")
    overlap_js = r"""() => {
      const bad = [];
      const inter = (a, b) => !(a.right <= b.left + 0.5 || b.right <= a.left + 0.5 || a.bottom <= b.top + 0.5 || b.bottom <= a.top + 0.5);
      document.querySelectorAll('.stk').forEach(c => {
        const cr = c.getBoundingClientRect();
        const m = c.querySelector('.stk-media').getBoundingClientRect();
        const n = c.querySelector('.stk-name');
        const nr = n ? n.getBoundingClientRect() : null;
        const foot = c.querySelector('.stk-foot');
        if (!foot) { bad.push(c.dataset.id + ':no-foot'); return; }
        const fr = foot.getBoundingClientRect();
        const btns = [...c.querySelectorAll('.stk-foot button')].filter(b => !b.hidden && b.offsetParent !== null);
        if (btns.length < 2) bad.push(c.dataset.id + ':btns' + btns.length);
        const boxes = btns.map(b => ({ r: b.getBoundingClientRect(), cl: b.className }));
        boxes.forEach(({ r, cl }) => {
          if (inter(r, m)) bad.push(c.dataset.id + ':' + cl + ':media');
          if (nr && inter(r, nr)) bad.push(c.dataset.id + ':' + cl + ':name');
          if (r.top < fr.top - 0.5 || r.bottom > fr.bottom + 0.5) bad.push(c.dataset.id + ':' + cl + ':foot');
          if (r.left < cr.left - 0.5 || r.right > cr.right + 0.5 || r.top < cr.top - 0.5 || r.bottom > cr.bottom + 0.5) bad.push(c.dataset.id + ':' + cl + ':outside');
          if (r.height < 31.5 || r.width < 28) bad.push(c.dataset.id + ':' + cl + ':size' + Math.round(r.width) + 'x' + Math.round(r.height));
        });
        for (let i = 0; i < boxes.length; i++) for (let j = i + 1; j < boxes.length; j++) {
          if (inter(boxes[i].r, boxes[j].r)) bad.push(c.dataset.id + ':btn-overlap');
        }
        if (fr.top < m.bottom - 0.5) bad.push(c.dataset.id + ':foot-over-media');
        if (nr && fr.top < nr.bottom - 0.5) bad.push(c.dataset.id + ':foot-over-name');
      });
      return bad.slice(0, 8);
    }"""
    for w in (320, 390, 768, 1280, 1440):
        mobile = w < 700
        kw = {"user_agent": ANDROID_UA} if mobile else {}
        ctx = b.new_context(viewport={"width": w, "height": 900}, locale="ko-KR",
                            is_mobile=mobile, has_touch=mobile, device_scale_factor=1, **kw)
        ctx.add_init_script(SHARE_STUB)   # 공유 버튼까지 포함해 3버튼 모두 검사
        pg = ctx.new_page()
        pg.goto(base, wait_until="load")
        pg.wait_for_timeout(600)
        bad = pg.evaluate(overlap_js)
        ok(f"{w}px 카드 버튼이 스티커·이름에 겹침 0", len(bad) == 0, str(bad))
        pg.eval_on_selector("#sec-mono", "el => el.scrollIntoView({block:'start'})")
        pg.wait_for_timeout(300)
        if w in (390, 1280):
            pg.screenshot(path=str(OUT / f"fix-cards-{w}.png"))
        ctx.close()

    print("\n[5] 필터 칩 잘림 0")
    for w in CHIP_WIDTHS:
        ctx = b.new_context(viewport={"width": w, "height": 900}, locale="ko-KR",
                            is_mobile=w < 700, has_touch=w < 700, device_scale_factor=1)
        pg = ctx.new_page()
        pg.goto(base, wait_until="load")
        pg.wait_for_timeout(450)
        res = pg.evaluate(r"""() => {
          const chips = document.querySelector('#chips');
          const bar = document.querySelector('.bar');
          const cr = chips.getBoundingClientRect();
          const br = bar.getBoundingClientRect();
          const out = { bad: [], cs: chips.scrollWidth, cc: chips.clientWidth,
                        sw: document.documentElement.scrollWidth, iw: innerWidth, n: chips.querySelectorAll('.chip').length };
          if (chips.scrollWidth > chips.clientWidth + 1) out.bad.push('chips-scroll');
          chips.querySelectorAll('.chip').forEach(ch => {
            const r = ch.getBoundingClientRect();
            if (r.width < 20 || r.height < 20) out.bad.push(ch.dataset.cat + ':zero');
            if (r.left < cr.left - 1 || r.right > cr.right + 1) out.bad.push(ch.dataset.cat + ':clip');
            if (r.left < -1 || r.right > innerWidth + 1) out.bad.push(ch.dataset.cat + ':vw');
            if (r.top < br.top - 1 || r.bottom > br.bottom + 1) out.bad.push(ch.dataset.cat + ':bar');
            if (ch.scrollWidth > ch.clientWidth + 1) out.bad.push(ch.dataset.cat + ':textcut');
            const range = document.createRange(); range.selectNodeContents(ch);
            const tr = range.getBoundingClientRect();
            if (tr.right > r.right + 0.5 || tr.left < r.left - 0.5) out.bad.push(ch.dataset.cat + ':textout');
          });
          return out;
        }""")
        ok(f"{w}px 필터 칩 7개 잘림 0", res["n"] == 7 and len(res["bad"]) == 0 and res["sw"] <= res["iw"] + 1,
           f'{res["bad"]} {res}')
        if w in (390, 1000, 1280):
            pg.eval_on_selector("#pick", "el => el.scrollIntoView()")
            pg.wait_for_timeout(250)
            pg.screenshot(path=str(OUT / f"fix-chips-{w}.png"))
        ctx.close()

    print("\n[6] 6가지 테마×배경 시인성(모노 데스크)")
    ctx = b.new_context(viewport={"width": 1280, "height": 900}, locale="ko-KR", device_scale_factor=1)
    pg = ctx.new_page()
    errs = []
    pg.on("pageerror", lambda e: errs.append(str(e)))
    pg.goto(base, wait_until="load")
    pg.wait_for_timeout(600)
    combos = [("light", "transparent"), ("light", "white"), ("light", "dark"),
              ("dark", "transparent"), ("dark", "white"), ("dark", "dark")]
    from PIL import Image
    for th, bg in combos:
        if pg.get_attribute("html", "data-theme") != th:
            pg.click("#themeBtn")
            pg.wait_for_timeout(200)
        pg.click(f'.bar .bgseg button[data-bg="{bg}"]')
        pg.wait_for_timeout(250)
        ok(f"{th}/{bg} 테마·배경 적용", pg.get_attribute("html", "data-theme") == th
           and pg.get_attribute("body", "data-bg") == bg)
        expect_dark = bg == "dark" or (bg == "transparent" and th == "dark")
        pg.eval_on_selector('.stk[data-id="m_i02_clock"]', "el => el.scrollIntoView({block:'center'})")
        pg.wait_for_timeout(250)
        pg.wait_for_function("""() => { const i = document.querySelector('.stk[data-id="m_i02_clock"] img');
          return i && i.complete && i.naturalWidth > 50; }""")
        src = pg.get_attribute('.stk[data-id="m_i02_clock"] img', "src")
        ok(f"{th}/{bg} 모노 선 색 일치", src.endswith("_d.webp") == expect_dark, src)
        shot = OUT / f"fix-{th}-{bg}.png"
        pg.locator('.stk[data-id="m_i02_clock"] .stk-media').screenshot(path=str(shot))
        im = Image.open(shot).convert("RGB")
        px = sorted(_lum(p) for p in im.getdata())
        n = len(px)
        med, p2, p98 = px[n // 2], px[int(n * 0.02)], px[int(n * 0.98)]
        if expect_dark:
            good = med < 90 and p98 > 170 and p98 - p2 > 120
            ok(f"{th}/{bg} 어두운 배경+밝은 선 대비", good, f"med={med:.0f} p2={p2:.0f} p98={p98:.0f}")
        else:
            good = med > 200 and p2 < 90 and p98 - p2 > 120
            ok(f"{th}/{bg} 밝은 배경+검은 선 대비", good, f"med={med:.0f} p2={p2:.0f} p98={p98:.0f}")
        bcol = pg.eval_on_selector('.stk[data-id="m_i02_clock"] .stk-media', "el => getComputedStyle(el).backgroundColor")
        exp_col = {"transparent": "rgb(30, 36, 48)" if th == "dark" else "rgb(255, 255, 255)",
                   "white": "rgb(247, 243, 236)" if th == "dark" else "rgb(255, 255, 255)",
                   "dark": "rgb(26, 20, 16)"}[bg]
        ok(f"{th}/{bg} 체크보드/배경색", bcol == exp_col, f"{bcol} != {exp_col}")
        pg.evaluate("window.__imo.openDetail(window.__imo.data.find(s => s.id === 'm_i02_clock'))")
        pg.wait_for_timeout(250)
        dsrc = pg.get_attribute("#detailImg", "src")
        ok(f"{th}/{bg} 상세 창 모노 선 색 일치", dsrc.endswith("_d.webp") == expect_dark, dsrc)
        if bg == "transparent":
            dst = pg.eval_on_selector(".detail-stage", "el => getComputedStyle(el).backgroundColor")
            exp_dst = "rgb(30, 36, 48)" if th == "dark" else "rgb(255, 255, 255)"
            ok(f"{th}/{bg} 상세 창 체크보드 배경색", dst == exp_dst, f"{dst} != {exp_dst}")
        pg.keyboard.press("Escape")
        pg.wait_for_timeout(200)
    ok("테마×배경 중 페이지 에러 0", len(errs) == 0, str(errs[:2]))
    ctx.close()


def main():
    live = "--live" in sys.argv
    base = LIVE if live else f"http://127.0.0.1:{PORT}/index.html"
    httpd = None if live else serve()
    try:
        run(base, live)
    finally:
        if httpd:
            httpd.shutdown()
    print(f"\n{PASS and len(PASS)} PASS / {len(FAIL)} FAIL")
    for name, detail in FAIL:
        print(f"  FAIL {name} {detail}")
    return 1 if FAIL else 0


if __name__ == "__main__":
    sys.exit(main())
