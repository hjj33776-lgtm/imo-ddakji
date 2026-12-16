#!/usr/bin/env python3
"""이모딱지 웹 자산 빌드 — 스티커 webp, 아이콘, OG, 파비콘, 데이터.

- 리액션 36종: art_out/*.png (직접 그림)
- 코지 데스크 버디 18종: digital_assets/products/05_cozy_desk_stickers/stickers
- 모노 데스크 18종(라이트+다크): 06_mono_desk_stickers/stickers_light|dark
"""
from __future__ import annotations

import json
import pathlib
import shutil

from PIL import Image, ImageDraw, ImageFont

ROOT = pathlib.Path(__file__).resolve().parent
ASSETS = ROOT / "assets"
STK = ASSETS / "stickers"
PRODUCTS = ROOT.parent / "digital_assets" / "products"
F_XB = ROOT.parents[1] / "fonts" / "Pretendard-ExtraBold.ttf"
F_B = ROOT.parents[1] / "fonts" / "Pretendard-Bold.ttf"
F_SB = ROOT.parents[1] / "fonts" / "Pretendard-SemiBold.ttf"

WEB = 480
Q = 88
INK = (42, 33, 24, 255)
CREAM = (255, 246, 229, 255)
CORAL = (255, 107, 87, 255)
MINT = (108, 226, 192, 255)
SUN = (255, 210, 77, 255)
DEEP = (36, 27, 20, 255)
PAPER = (247, 243, 236, 255)


def webp(src: pathlib.Path, dst: pathlib.Path, size=WEB):
    im = Image.open(src).convert("RGBA")
    if im.size != (size, size):
        im = im.resize((size, size), Image.LANCZOS)
    dst.parent.mkdir(parents=True, exist_ok=True)
    im.save(dst, "WEBP", quality=Q, method=4)
    return dst


# ── 코지 데스크 버디 (05) 큐레이션 18종 ───────────────────────────────────
COZY = [
    ("c_good_morning", "good_morning", "좋은 아침", "아침 인사 상쾌 start morning"),
    ("c_coffee_first", "coffee_first", "커피부터", "커피 모닝 카페 coffee"),
    ("c_plan_today", "plan_the_day", "오늘 계획", "계획 할일 일정 plan todo"),
    ("c_focus", "focus_time", "집중", "집중 업무 노트북 focus work"),
    ("c_deadline", "deadline", "마감", "마감 데드라인 deadline"),
    ("c_inbox_zero", "inbox_zero", "받은편지함 0", "메일 정리 inbox mail"),
    ("c_shipped", "shipped", "발송 완료", "발송 배송 완료 shipped done"),
    ("c_coffee_break", "coffee_break", "커피 브레이크", "휴식 커피 break coffee"),
    ("c_lunch", "lunch_time", "점심시간", "점심 밥 lunch food"),
    ("c_nap", "power_nap", "낮잠", "낮잠 졸림 nap sleep"),
    ("c_walk", "walk_time", "산책", "산책 걷기 walk"),
    ("c_done", "done", "끝!", "완료 끝 done finish"),
    ("c_minute", "need_a_minute", "잠깐만", "잠깐 기다림 wait"),
    ("c_nope", "nope", "안 돼", "거절 안돼 no nope"),
    ("c_yes", "yes", "좋아!", "좋아 승낙 yes ok"),
    ("c_thanks", "thank_you", "고마워요", "감사 고마워 thanks"),
    ("c_sorry", "sorry", "미안해요", "사과 미안 sorry"),
    ("c_goodnight", "good_night", "잘 자요", "잘자 굿나잇 night"),
]

# ── 모노 데스크 (06) 큐레이션 18종 ────────────────────────────────────────
MONO = [
    ("i01_calendar", "달력", "달력 일정 calendar schedule"),
    ("i02_clock", "시계", "시계 시간 clock time"),
    ("i04_checklist", "체크리스트", "체크리스트 할일 checklist todo"),
    ("i05_notepad", "메모", "메모 노트 note memo"),
    ("i06_pencil", "연필", "연필 글쓰기 pencil write"),
    ("i09_inbox", "받은편지함", "받은편지함 메일 inbox mail"),
    ("i14_coffee", "커피", "커피 카페 coffee"),
    ("i15_plant", "화분", "화분 식물 plant"),
    ("i19_chart", "차트", "차트 그래프 성장 chart graph"),
    ("w01_to_do", "TO DO", "할일 투두 todo"),
    ("w02_done", "DONE", "완료 끝 done"),
    ("w03_focus", "FOCUS", "집중 focus"),
    ("w05_payday", "PAYDAY", "월급 입금 payday money"),
    ("w06_deadline", "DEADLINE", "마감 deadline"),
    ("w07_deep_work", "DEEP WORK", "몰입 딥워크 deep work"),
    ("m01_check", "체크", "체크 확인 check"),
    ("m02_double_check", "확인 완료", "확인 완료 double check"),
    ("m07_asterisk", "포인트", "중요 포인트 asterisk"),
]


def build_stickers() -> list[dict]:
    out: list[dict] = []
    import stickers as st

    if STK.exists():
        shutil.rmtree(STK)
    STK.mkdir(parents=True)

    for pack, sid, ko, tags, _fn in st.STICKERS:
        src = ROOT / "art_out" / f"{sid}.png"
        webp(src, STK / f"{sid}.webp")
        out.append({"id": sid, "ko": ko, "pack": pack, "tags": tags,
                    "src": f"assets/stickers/{sid}.webp"})

    cozy_dir = PRODUCTS / "05_cozy_desk_stickers" / "stickers"
    for sid, slug, ko, tags in COZY:
        hits = sorted(cozy_dir.glob(f"*_{slug}.png"))
        if not hits:
            raise SystemExit(f"코지 스티커 없음: {slug}")
        src = hits[0]
        webp(src, STK / f"{sid}.webp")
        out.append({"id": sid, "ko": ko, "pack": "cozy", "tags": tags,
                    "src": f"assets/stickers/{sid}.webp"})

    light = PRODUCTS / "06_mono_desk_stickers" / "stickers_light"
    dark = PRODUCTS / "06_mono_desk_stickers" / "stickers_dark"
    for slug, ko, tags in MONO:
        sid = f"m_{slug}"
        webp(light / f"{slug}.png", STK / f"{sid}.webp")
        webp(dark / f"{slug}.png", STK / f"{sid}_d.webp")
        out.append({"id": sid, "ko": ko, "pack": "mono", "tags": tags,
                    "src": f"assets/stickers/{sid}.webp",
                    "srcDark": f"assets/stickers/{sid}_d.webp"})

    return out


# ── 아이콘 ───────────────────────────────────────────────────────────────
def draw_mark(size=1024, bg=True, corner=230):
    im = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    s = size / 1024
    if bg:
        d.rounded_rectangle([0, 0, size, size], radius=int(corner * s), fill=DEEP)
        # 네온 링
        d.rounded_rectangle([int(10 * s), int(10 * s), size - int(10 * s), size - int(10 * s)],
                            radius=int(corner * s * 0.94), outline=(255, 138, 118, 70), width=int(6 * s))
    # 스티커(스퀘어) — 살짝 기울여 붙인 느낌
    w, h = int(560 * s), int(520 * s)
    x0, y0 = (size - w) // 2, int(232 * s)
    d.rounded_rectangle([x0, y0, x0 + w, y0 + h], radius=int(120 * s), fill=CREAM)
    d.rounded_rectangle([x0, y0, x0 + w, y0 + h], radius=int(120 * s), outline=INK, width=int(30 * s))
    # 접힌 모서리
    d.polygon([(x0 + w - int(150 * s), y0 + h), (x0 + w, y0 + h - int(150 * s)), (x0 + w, y0 + h)],
              fill=(255, 214, 190, 255))
    # 얼굴
    cx, cy = size // 2, y0 + int(230 * s)
    r = int(34 * s)
    d.ellipse([cx - int(96 * s) - r, cy - r, cx - int(96 * s) + r, cy + r], fill=INK)
    d.ellipse([cx + int(96 * s) - r, cy - r, cx + int(96 * s) + r, cy + r], fill=INK)
    d.arc([cx - int(70 * s), cy + int(20 * s), cx + int(70 * s), cy + int(120 * s)], 20, 160,
          fill=INK, width=int(26 * s))
    for sx in (-1, 1):
        bx = cx + sx * int(170 * s)
        d.ellipse([bx - int(34 * s), cy + int(40 * s), bx + int(34 * s), cy + int(86 * s)],
                  fill=(255, 164, 143, 210))
    # 새싹
    d.line([(cx, y0 - int(8 * s)), (cx, y0 - int(96 * s))], fill=INK, width=int(22 * s))
    for sx, col in ((-1, MINT), (1, (255, 224, 150, 255))):
        d.ellipse([cx + (sx * int(86 * s)) - int(56 * s), y0 - int(168 * s),
                   cx + (sx * int(86 * s)) + int(56 * s), y0 - int(88 * s)], fill=col,
                  outline=INK, width=int(16 * s))
    return im


def build_icons():
    ASSETS.mkdir(exist_ok=True)
    mark = draw_mark(1024)
    mark.resize((512, 512), Image.LANCZOS).save(ASSETS / "icon-512.png", optimize=True)
    mark.resize((192, 192), Image.LANCZOS).save(ASSETS / "icon-192.png", optimize=True)
    mark.resize((180, 180), Image.LANCZOS).save(ASSETS / "apple-touch-icon.png", optimize=True)

    # maskable: 여백 두고 배경 꽉 채움
    m = Image.new("RGBA", (1024, 1024), DEEP)
    inner = draw_mark(760, bg=False)
    m.alpha_composite(inner, (132, 132))
    m.resize((512, 512), Image.LANCZOS).save(ASSETS / "icon-maskable-512.png", optimize=True)

    (ASSETS / "favicon.svg").write_text(FAVICON, encoding="utf-8")


FAVICON = """<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 64 64" role="img" aria-label="이모딱지">
<defs>
<linearGradient id="bg" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#2C211A"/><stop offset="1" stop-color="#141009"/></linearGradient>
<linearGradient id="st" x1="0" y1="0" x2=".3" y2="1"><stop offset="0" stop-color="#FFFAF0"/><stop offset="1" stop-color="#FFE6C4"/></linearGradient>
</defs>
<rect width="64" height="64" rx="15" fill="url(#bg)"/>
<rect x=".9" y=".9" width="62.2" height="62.2" rx="14.2" fill="none" stroke="#FF8A76" stroke-opacity=".45"/>
<rect x="12" y="16" width="40" height="38" rx="11" fill="url(#st)" stroke="#2A2118" stroke-width="2.6"/>
<path d="M42 54h10V44z" fill="#FFD6BE"/>
<path d="M32 15V8" stroke="#2A2118" stroke-width="2.2" stroke-linecap="round"/>
<ellipse cx="25" cy="8" rx="5" ry="3.6" fill="#6CE2C0" stroke="#2A2118" stroke-width="1.6" transform="rotate(-18 25 8)"/>
<ellipse cx="39" cy="8" rx="5" ry="3.6" fill="#FFE096" stroke="#2A2118" stroke-width="1.6" transform="rotate(18 39 8)"/>
<circle cx="26" cy="33" r="2.9" fill="#2A2118"/><circle cx="38" cy="33" r="2.9" fill="#2A2118"/>
<path d="M28.5 39a4.2 4.2 0 0 0 7 0" stroke="#2A2118" stroke-width="2.2" stroke-linecap="round" fill="none"/>
<ellipse cx="21" cy="38" rx="3" ry="2" fill="#FFA48F" opacity=".75"/>
<ellipse cx="43" cy="38" rx="3" ry="2" fill="#FFA48F" opacity=".75"/>
</svg>
"""


# ── OG 이미지 ─────────────────────────────────────────────────────────────
def build_og(stickers: list[dict]):
    W, H = 1200, 630
    im = Image.new("RGBA", (W, H), PAPER)
    d = ImageDraw.Draw(im)
    # 배경 격자 + 오브
    for x in range(0, W, 48):
        d.line([(x, 0), (x, H)], fill=(0, 0, 0, 8))
    for y in range(0, H, 48):
        d.line([(0, y), (W, y)], fill=(0, 0, 0, 8))
    glow = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    ImageDraw.Draw(glow).ellipse([720, -140, 1300, 420], fill=(255, 138, 118, 46))
    ImageDraw.Draw(glow).ellipse([-160, 380, 460, 860], fill=(108, 226, 192, 38))
    im.alpha_composite(glow)

    # 좌측 텍스트
    f_brand = ImageFont.truetype(str(F_XB), 40)
    f_h1 = ImageFont.truetype(str(F_XB), 84)
    f_sub = ImageFont.truetype(str(F_SB), 30)
    f_chip = ImageFont.truetype(str(F_B), 24)

    d.text((82, 92), "이모딱지", font=f_brand, fill=INK)
    bw = d.textlength("이모딱지", font=f_brand)
    d.text((82 + bw + 12, 104), "IMO DDAKJI", font=ImageFont.truetype(str(F_B), 19), fill=(120, 104, 88, 255))
    d.text((82, 168), "누르면 복사,", font=f_h1, fill=INK)
    d.text((82, 262), "붙이면 끝", font=f_h1, fill=CORAL[:3] + (255,))
    d.text((84, 382), "무료 72종 · 클릭 1번 복사 · 로그인 없음 · 오프라인", font=f_sub, fill=(70, 58, 46, 255))
    # 칩
    x = 84
    for label, col in (("카톡", CORAL), ("노션", (90, 120, 200)), ("PC·모바일", MINT)):
        w = d.textlength(label, font=f_chip) + 40
        d.rounded_rectangle([x, 452, x + w, 502], radius=25, fill=(255, 255, 255, 255), outline=(42, 33, 24, 255), width=2)
        d.text((x + 20, 464), label, font=f_chip, fill=(42, 33, 24, 255))
        x += w + 14

    # 우측 스티커 팬
    picks = ["gomawo", "hwaiting", "joa", "coffee"]
    pos = [(700, 92, -9), (876, 158, 7), (716, 320, 6), (900, 360, -7)]
    for sid, (px, py, ang) in zip(picks, pos):
        card = Image.new("RGBA", (300, 300), (0, 0, 0, 0))
        cd = ImageDraw.Draw(card)
        cd.rounded_rectangle([4, 4, 296, 296], radius=46, fill=(255, 255, 255, 235))
        cd.rounded_rectangle([4, 4, 296, 296], radius=46, outline=(42, 33, 24, 26), width=2)
        st = Image.open(ROOT / "art_out" / f"{sid}.png").convert("RGBA").resize((250, 250), Image.LANCZOS)
        card.alpha_composite(st, (25, 25))
        card = card.rotate(ang, resample=Image.BICUBIC, expand=False)
        im.alpha_composite(card, (px, py))

    im.convert("RGB").save(ASSETS / "og.png", optimize=True)


if __name__ == "__main__":
    data = build_stickers()
    build_icons()
    build_og(data)
    (ROOT / "data").mkdir(exist_ok=True)
    (ROOT / "data" / "stickers.json").write_text(
        json.dumps(data, ensure_ascii=False, indent=1), encoding="utf-8")
    total = sum(p.stat().st_size for p in STK.glob("*.webp"))
    print(f"스티커 {len(data)}종 · webp {total/1048576:.2f}MB · 평균 {total/len(data)/1024:.1f}KB")
