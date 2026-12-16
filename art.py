#!/usr/bin/env python3
"""이모딱지 — 리액션 스티커 드로잉 엔진.

1024 공간에 그리고 SS배 슈퍼샘플 후 LANCZOS로 줄인다.
외부 이미지·폰트 리소스 0 (Pretendard 로컬 TTF만 사용).
"""
from __future__ import annotations

import math
import pathlib

from PIL import Image, ImageChops, ImageDraw, ImageFilter, ImageFont

ROOT = pathlib.Path(__file__).resolve().parent
FONT_DIR = ROOT.parents[1] / "fonts"
F_XB = FONT_DIR / "Pretendard-ExtraBold.ttf"
F_B = FONT_DIR / "Pretendard-Bold.ttf"

SIZE = 1024
SS = 2

# ── 팔레트 ────────────────────────────────────────────────────────────────
INK = (42, 33, 24, 255)          # 따뜻한 먹색 윤곽
BODY = (255, 246, 229, 255)      # 찹쌀 크림
BODY_SHADE = (255, 233, 199, 255)
WHITE = (255, 255, 255, 255)
BLUSH = (255, 164, 143, 255)
CORAL = (255, 107, 87, 255)
MINT = (108, 226, 192, 255)
SUN = (255, 210, 77, 255)
SKY = (126, 197, 255, 255)
TEAR = (140, 200, 255, 255)
LIGHT = (255, 252, 245, 255)

OUT = 26          # 윤곽 두께(1024 공간)


def mix(c1, c2, t):
    return tuple(int(a + (b - a) * t) for a, b in zip(c1, c2))


class Cv:
    """1024 좌표계 드로잉 캔버스."""

    def __init__(self, size=SIZE, ss=SS):
        self.size = size
        self.ss = ss
        self.px = size * ss
        self.img = Image.new("RGBA", (self.px, self.px), (0, 0, 0, 0))
        self.d = ImageDraw.Draw(self.img)

    # ── 좌표
    def p(self, x, y):
        return (x * self.ss, y * self.ss)

    def s(self, v):
        return v * self.ss

    # ── 기본 도형
    def poly(self, pts, fill):
        self.d.polygon([self.p(x, y) for x, y in pts], fill=fill)

    def ellipse(self, cx, cy, rx, ry, fill, rot=0.0, n=96):
        c, s = math.cos(rot), math.sin(rot)
        pts = []
        for i in range(n):
            a = 2 * math.pi * i / n
            x, y = rx * math.cos(a), ry * math.sin(a)
            pts.append((cx + x * c - y * s, cy + x * s + y * c))
        self.poly(pts, fill)

    def circle(self, cx, cy, r, fill):
        self.ellipse(cx, cy, r, r, fill)

    def ring(self, cx, cy, rx, ry, w, color, a0=0, a1=360, rot=0.0, n=None):
        span = abs(a1 - a0)
        n = n or max(24, int(span / 2))
        c, s = math.cos(rot), math.sin(rot)
        pts = []
        for i in range(n + 1):
            a = math.radians(a0 + (a1 - a0) * i / n)
            x, y = rx * math.cos(a), ry * math.sin(a)
            pts.append((cx + x * c - y * s, cy + x * s + y * c))
        self.stroke(pts, w, color)

    def stroke(self, pts, w, color, closed=False):
        P = [self.p(x, y) for x, y in pts]
        if closed:
            P = P + [P[0]]
        W = max(1, int(round(self.s(w))))
        self.d.line(P, fill=color, width=W, joint="curve")
        r = W / 2.0
        for (x, y) in P:
            self.d.ellipse([x - r, y - r, x + r, y + r], fill=color)

    def capsule(self, p0, p1, w, color, outline=None, ow=None):
        if outline:
            self.stroke([p0, p1], w + 2 * (ow or OUT), outline)
        self.stroke([p0, p1], w, color)

    def rrect(self, x0, y0, x1, y1, r, fill, rot=0.0, cx=None, cy=None):
        cx = (x0 + x1) / 2 if cx is None else cx
        cy = (y0 + y1) / 2 if cy is None else cy
        c, s = math.cos(rot), math.sin(rot)
        w, h = (x1 - x0) / 2, (y1 - y0) / 2
        r = min(r, w, h)
        pts = []
        corners = [(w - r, h - r, 0), (-(w - r), h - r, 90), (-(w - r), -(h - r), 180), (w - r, -(h - r), 270)]
        for ox, oy, a0 in corners:
            for i in range(13):
                a = math.radians(a0 + 90 * i / 12)
                x, y = ox + r * math.cos(a), oy + r * math.sin(a)
                pts.append((cx + x * c - y * s, cy + x * s + y * c))
        self.poly(pts, fill)

    def text(self, xy, txt, size, fill, stroke=None, sw=0, anchor="mm", font=None, track=0.0):
        f = font or ImageFont.truetype(str(F_XB), int(self.s(size)))
        x, y = self.p(xy[0], xy[1])
        if track:
            total = sum(f.getlength(ch) for ch in txt) + track * size * self.ss * (len(txt) - 1)
            cx = x - total / 2
            for ch in txt:
                self.d.text((cx, y), ch, font=f, fill=fill, anchor="lm",
                            stroke_width=int(self.s(sw)) if stroke else 0,
                            stroke_fill=stroke)
                cx += f.getlength(ch) + track * size * self.ss
            return
        self.d.text((x, y), txt, font=f, fill=fill, anchor=anchor,
                    stroke_width=int(self.s(sw)) if stroke else 0, stroke_fill=stroke)

    def save(self, path, size=None):
        size = size or self.size
        out = self.img.resize((size, size), Image.LANCZOS)
        out.save(path, optimize=True)
        return path


# ── 도형 헬퍼 ─────────────────────────────────────────────────────────────
def heart_pts(cx, cy, r, rot=0.0, n=120):
    pts = []
    c, s = math.cos(rot), math.sin(rot)
    for i in range(n):
        t = 2 * math.pi * i / n
        x = 16 * math.sin(t) ** 3
        y = -(13 * math.cos(t) - 5 * math.cos(2 * t) - 2 * math.cos(3 * t) - math.cos(4 * t))
        x, y = x / 16 * r, y / 16 * r
        pts.append((cx + x * c - y * s, cy + x * s + y * c))
    return pts


def star_pts(cx, cy, r, inner=0.44, n=5, rot=-90.0):
    pts = []
    for i in range(n * 2):
        a = math.radians(rot + i * 180.0 / n)
        rad = r if i % 2 == 0 else r * inner
        pts.append((cx + rad * math.cos(a), cy + rad * math.sin(a)))
    return pts


def sparkle_pts(cx, cy, r, k=0.20):
    pts = []
    for i in range(8):
        a = math.radians(i * 45 - 90)
        rad = r if i % 2 == 0 else r * k
        pts.append((cx + rad * math.cos(a), cy + rad * math.sin(a)))
    return pts


def drop_pts(cx, cy, r, rot=0.0, sharp=1.7):
    """윗부분이 뾰족한 물방울."""
    pts = []
    for i in range(40):
        a = math.radians(-90 + 360 * i / 40)
        rr = r * (1.0 + 0.0 * math.sin(a))
        pts.append((rr * math.cos(a), r + rr * math.sin(a)))
    top = (0.0, r - r * sharp)
    body = [(x, y) for x, y in pts if y > r - r * 0.9]
    poly = [top] + body[3:] + body[:3][::-1][:0]
    # 단순화: 뾰족한 꼭지 + 원
    poly = [top] + [(r * math.cos(math.radians(a)), r + r * math.sin(math.radians(a)))
                    for a in range(-58, 240, 6)]
    c, s = math.cos(rot), math.sin(rot)
    return [(cx + x * c - y * s, cy + x * s + y * c) for x, y in poly]


def blob_pts(cx, cy, rx, ry, n=2.9, npts=200):
    pts = []
    for i in range(npts):
        t = 2 * math.pi * i / npts
        ct, st = math.cos(t), math.sin(t)
        x = rx * math.copysign(abs(ct) ** (2 / n), ct)
        y = ry * math.copysign(abs(st) ** (2 / n), st)
        pts.append((cx + x, cy + y))
    return pts


def scale_pts(pts, cx, cy, k):
    return [(cx + (x - cx) * k, cy + (y - cy) * k) for x, y in pts]


# ── 얼굴 ──────────────────────────────────────────────────────────────────
def face(cv, cx, cy, s=1.0, eyes="dot", mouth="smile", blush=True, brow=None,
         look=(0.0, 0.0), blush_strong=False, mouth_w=1.0):
    ex = 58 * s          # 눈 간격의 절반
    ey = cy
    eye_r = 15.5 * s
    lx, ly = look

    def eye_dot(x, y, r=1.0):
        cv.ellipse(x, y, eye_r * r, eye_r * 1.12 * r, INK)

    if eyes == "dot":
        eye_dot(cx - ex + lx, ey + ly)
        eye_dot(cx + ex + lx, ey + ly)
    elif eyes == "wide":
        for sx in (-1, 1):
            cv.ellipse(cx + sx * ex + lx, ey + ly, eye_r * 1.30, eye_r * 1.42, INK)
            cv.circle(cx + sx * ex + lx - 4 * s, ey + ly - 6 * s, eye_r * 0.42, WHITE)
    elif eyes == "happy":
        for sx in (-1, 1):
            cv.ring(cx + sx * ex, ey + 4 * s, eye_r * 1.15, eye_r * 1.0, 7.4 * s, INK, 200, 340)
    elif eyes == "closed":
        for sx in (-1, 1):
            cv.ring(cx + sx * ex, ey - 2 * s, eye_r * 1.05, eye_r * 0.8, 7.0 * s, INK, 20, 160)
    elif eyes == "sleep":
        for sx in (-1, 1):
            cv.ring(cx + sx * ex, ey, eye_r * 1.1, eye_r * 0.9, 6.6 * s, INK, 10, 170)
    elif eyes == "love":
        for sx in (-1, 1):
            cv.poly(heart_pts(cx + sx * ex, ey + 2 * s, eye_r * 1.55), CORAL)
    elif eyes == "star":
        for sx in (-1, 1):
            cv.poly(star_pts(cx + sx * ex, ey, eye_r * 1.9, 0.42), SUN)
            cv.poly(star_pts(cx + sx * ex, ey, eye_r * 1.9, 0.42), None) if False else None
    elif eyes == "sparkle":
        for sx in (-1, 1):
            cv.ellipse(cx + sx * ex + lx, ey + ly, eye_r * 1.05, eye_r * 1.1, INK)
            cv.poly(sparkle_pts(cx + sx * ex - 5 * s, ey - 6 * s, eye_r * 0.85), WHITE)
    elif eyes == "wink":
        eye_dot(cx - ex + lx, ey + ly)
        cv.ring(cx + ex, ey + 4 * s, eye_r * 1.15, eye_r * 1.0, 7.4 * s, INK, 200, 340)
    elif eyes == "annoyed":
        for sx in (-1, 1):
            cv.ellipse(cx + sx * ex, ey + 3 * s, eye_r * 1.15, eye_r * 0.62, INK)
    elif eyes == "sad":
        for sx in (-1, 1):
            cv.ellipse(cx + sx * ex + lx, ey + ly + 3 * s, eye_r * 0.95, eye_r * 0.95, INK)
            cv.circle(cx + sx * ex - 4 * s, ey - 4 * s, eye_r * 0.34, WHITE)
    elif eyes == "x":
        for sx in (-1, 1):
            for a in (38, -38):
                cv.capsule((cx + sx * ex - 14 * s * math.cos(math.radians(a)), ey - 14 * s * math.sin(math.radians(a))),
                           (cx + sx * ex + 14 * s * math.cos(math.radians(a)), ey + 14 * s * math.sin(math.radians(a))),
                           7.5 * s, INK)
    elif eyes == "up":
        for sx in (-1, 1):
            cv.ellipse(cx + sx * ex, ey - 6 * s, eye_r * 0.95, eye_r * 1.05, INK)

    if brow == "angry":
        for sx in (-1, 1):
            cv.capsule((cx + sx * ex - 20 * s, ey - 42 * s), (cx + sx * ex + 17 * s, ey - 30 * s), 9.5 * s, INK)
    elif brow == "sad":
        for sx in (-1, 1):
            cv.capsule((cx + sx * ex - 18 * s, ey - 32 * s), (cx + sx * ex + 16 * s, ey - 42 * s), 8.5 * s, INK)
    elif brow == "flat":
        for sx in (-1, 1):
            cv.capsule((cx + sx * ex - 17 * s, ey - 36 * s), (cx + sx * ex + 17 * s, ey - 36 * s), 8.0 * s, INK)
    elif brow == "up":
        for sx in (-1, 1):
            cv.ring(cx + sx * ex, ey - 40 * s, 17 * s, 12 * s, 7.0 * s, INK, 195, 345)

    my = cy + 60 * s
    if mouth == "smile":
        cv.ring(cx, my - 8 * s, 26 * s * mouth_w, 20 * s, 7.6 * s, INK, 20, 160)
    elif mouth == "grin":
        pts = [(cx - 30 * s * mouth_w, my - 10 * s)] + \
              [(cx + 30 * s * mouth_w * math.cos(math.radians(a)), my - 10 * s + 26 * s * math.sin(math.radians(a)))
               for a in range(180, 361, 12)]
        cv.poly(pts, INK)
        cv.ellipse(cx, my + 14 * s, 15 * s, 8 * s, mix(BLUSH, CORAL, 0.35))
    elif mouth == "open":
        cv.ellipse(cx, my, 30 * s, 34 * s, INK)
        cv.ellipse(cx, my + 16 * s, 17 * s, 11 * s, BLUSH)
    elif mouth == "cat":
        cv.ring(cx - 13 * s, my - 4 * s, 12 * s, 9 * s, 6.6 * s, INK, 0, 150)
        cv.ring(cx + 13 * s, my - 4 * s, 12 * s, 9 * s, 6.6 * s, INK, 30, 180)
    elif mouth == "flat":
        cv.capsule((cx - 20 * s, my), (cx + 20 * s, my), 6.8 * s, INK)
    elif mouth == "frown":
        cv.ring(cx, my + 14 * s, 24 * s, 18 * s, 7.4 * s, INK, 200, 340)
    elif mouth == "o":
        cv.ellipse(cx, my, 15 * s, 18 * s, INK)
    elif mouth == "wavy":
        pts = []
        for i in range(24):
            t = i / 23
            pts.append((cx - 26 * s + 52 * s * t, my + 5 * s * math.sin(t * math.pi * 2.6)))
        cv.stroke(pts, 6.6 * s, INK)
    elif mouth == "smirk":
        cv.ring(cx + 4 * s, my - 6 * s, 26 * s, 16 * s, 7.2 * s, INK, 10, 130)

    if blush:
        a = 92 if blush_strong else 66
        col = (BLUSH[0], BLUSH[1], BLUSH[2], a)
        for sx in (-1, 1):
            cv.ellipse(cx + sx * (ex + 26 * s), cy + 34 * s, 27 * s, 17 * s, col)
        if blush_strong:
            for sx in (-1, 1):
                for i in range(3):
                    x = cx + sx * (ex + 26 * s) + (i - 1) * 13 * s
                    cv.capsule((x - 3 * s, cy + 40 * s), (x + 5 * s, cy + 26 * s), 4.2 * s,
                               (246, 128, 112, 220))


# ── 몸·팔 ─────────────────────────────────────────────────────────────────
def body_poly(cx=512, cy=432, rx=206, ry=186, n=2.85):
    return blob_pts(cx, cy, rx, ry, n)


def leaf_pts(x0, y0, L, W, rot=0.0, curve=0.7, n=36):
    """잎사귀 — 뾰족한 양끝, 가운데가 볼록한 렌즈 모양."""
    pts = []
    for i in range(n + 1):
        t = i / n
        pts.append((t, -W * (math.sin(math.pi * t) ** curve)))
    for i in range(n + 1):
        t = 1 - i / n
        pts.append((t, W * (math.sin(math.pi * t) ** curve) * 0.92))
    c, sn = math.cos(rot), math.sin(rot)
    return [(x0 + (u * L) * c - v * sn, y0 + (u * L) * sn + v * c) for u, v in pts]


def _shade(cv, inner_pts, top=(255, 252, 243), bot=(255, 228, 193), hi=125):
    """몸통 안쪽에만 세로 그라데이션 + 좌상단 하이라이트(알파 마스크로만 합성)."""
    px, k = cv.px, cv.ss
    mask = Image.new("L", (px, px), 0)
    ImageDraw.Draw(mask).polygon([(x * k, y * k) for x, y in inner_pts], fill=255)
    mask = mask.filter(ImageFilter.GaussianBlur(1.4 * k))

    band = Image.new("RGBA", (1, 256))
    for i in range(256):
        t = i / 255
        band.putpixel((0, i), tuple(int(a + (b - a) * (t ** 1.1)) for a, b in zip(top, bot)) + (255,))
    grad = band.resize((px, px))

    xs = [q[0] for q in inner_pts]
    ys = [q[1] for q in inner_pts]
    x0, x1, y0, y1 = min(xs), max(xs), min(ys), max(ys)
    w, h = x1 - x0, y1 - y0
    hlm = Image.new("L", (px, px), 0)
    ImageDraw.Draw(hlm).ellipse([(x0 + w * 0.12) * k, (y0 + h * 0.08) * k,
                                 (x0 + w * 0.50) * k, (y0 + h * 0.42) * k], fill=hi)
    hlm = hlm.filter(ImageFilter.GaussianBlur(26 * k))
    hlm = ImageChops.multiply(hlm, mask)

    light = Image.new("RGBA", (px, px), (255, 255, 255, 255))
    layer = Image.composite(light, grad, hlm)
    out = Image.new("RGBA", (px, px), (0, 0, 0, 0))
    out.paste(layer, (0, 0), mask)
    cv.img = Image.alpha_composite(cv.img, out)
    cv.d = ImageDraw.Draw(cv.img)


def draw_body(cv, cx=512, cy=432, rx=206, ry=186, fill=BODY, outline=INK, shadow=True, sprout=True):
    pts = body_poly(cx, cy, rx, ry)
    if sprout:
        top = cy - ry
        cv.capsule((cx, top + 30), (cx - 3, top - 26), 12, outline)
        left = leaf_pts(cx - 4, top - 22, 62, 21, rot=math.radians(-160), curve=0.62)
        right = leaf_pts(cx - 2, top - 25, 66, 22, rot=math.radians(-22), curve=0.62)
        for pts_l, col in ((left, MINT), (right, mix(MINT, SUN, 0.22))):
            cv.poly(scale_pts(pts_l, cx, top - 24, 1.06), outline)
            cv.poly(scale_pts(pts_l, cx, top - 24, 0.90), col)
        cv.circle(cx - 3, top - 26, 9, mix(MINT, WHITE, 0.35))
    cv.poly(pts, outline)
    inner = scale_pts(pts, cx, cy, 0.945)
    cv.poly(inner, fill)
    if shadow:
        _shade(cv, inner)


def mitt(cv, x, y, r=30, accent=BODY, rot=0.0, ow=OUT):
    cv.ellipse(x, y, r * 1.08, r, INK, rot=rot)
    cv.ellipse(x, y, r * 1.08 - ow / 2, r - ow / 2, accent, rot=rot)


def arm(cv, side, kind="down", accent=BODY, width=64, cy=None):
    """몸 앞에 그리는 팔 — 몸통 옆에서 나와 손(미트)으로 끝난다."""
    cx, rx, ry = 512, 206, 186
    cy = 416 if cy is None else cy
    sx = side
    geo = {
        "down": ((rx - 26, ry * 0.34), (rx + 2, ry * 0.86)),
        "out": ((rx - 40, ry * 0.02), (rx + 40, ry * 0.26)),
        "up": ((rx - 44, -ry * 0.20), (rx + 22, -ry * 0.70)),
        "fist_up": ((rx - 46, -ry * 0.26), (rx + 14, -ry * 0.88)),
    }.get(kind, ((rx - 56, ry * 0.24), (rx + 4, ry * 0.66)))
    (r0x, r0y), (r1x, r1y) = geo
    root = (cx + sx * r0x, cy + r0y)
    end = (cx + sx * r1x, cy + r1y)
    cv.capsule(root, end, width, accent, outline=INK, ow=OUT / 2)
    return end


def paw_front(cv, side, kind="clasp", accent=BODY, cy=None):
    """몸 앞쪽 손 — 손을 모으거나 볼을 짚는다."""
    cx, rx, ry = 512, 206, 186
    cy = 416 if cy is None else cy
    sx = side
    if kind == "clasp":
        pos = (cx + sx * 56, cy + ry * 0.90)
        cv.capsule((cx + sx * 118, cy + ry * 0.52), pos, 48, accent, outline=INK, ow=OUT / 2)
    elif kind == "cheek":
        pos = (cx + sx * 104, cy - ry * 0.02)
        cv.capsule((cx + sx * (rx - 6), cy + ry * 0.44), pos, 44, accent, outline=INK, ow=OUT / 2)
    elif kind == "hold":
        pos = (cx + sx * (rx - 6), cy + ry * 0.42)
        cv.capsule((cx + sx * (rx - 40), cy + ry * 0.12), pos, 48, accent, outline=INK, ow=OUT / 2)
    elif kind == "palm":
        pos = (cx + sx * 172, cy + ry * 0.06)
        cv.capsule((cx + sx * (rx - 20), cy + ry * 0.30), pos, 44, accent, outline=INK, ow=OUT / 2)
        cv.rrect(pos[0] - 54, pos[1] - 92, pos[0] + 54, pos[1] + 42, 34, INK)
        cv.rrect(pos[0] - 45, pos[1] - 83, pos[0] + 45, pos[1] + 33, 28, accent)
    return pos


def thumb(cv, x, y, s=1.0, accent=BODY):
    """손 위로 치켜든 엄지 — 손등 미트 + 엄지 캡슐."""
    cv.capsule((x - 2 * s, y - 4 * s), (x + 8 * s, y - 46 * s), 22 * s, accent, outline=INK, ow=OUT / 2)
    cv.circle(x + 9 * s, y - 50 * s, 12 * s, INK)
    cv.circle(x + 9 * s, y - 50 * s, 12 * s - OUT / 2, accent)


def spark(cv, x, y, r=34, color=SUN, n=1):
    cv.poly(sparkle_pts(x, y, r), color)


def puff(cv, x, y, r, color=(255, 255, 255, 235)):
    cv.circle(x, y, r, color)
    cv.circle(x + r * 0.9, y - r * 0.5, r * 0.72, color)
    cv.circle(x - r * 0.8, y - r * 0.35, r * 0.62, color)


def tears(cv, cx, cy, s=1.0, both=True):
    for sx in ([-1, 1] if both else [1]):
        x = cx + sx * 58 * s
        cv.poly(drop_pts(x, cy + 78 * s, 15 * s), TEAR)
        cv.poly(drop_pts(x + sx * 8 * s, cy + 118 * s, 10 * s), TEAR)


def sweat(cv, x, y, s=1.0):
    cv.poly(drop_pts(x, y, 21 * s, rot=math.radians(18)), (208, 236, 255, 255))
