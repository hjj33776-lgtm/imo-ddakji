#!/usr/bin/env python3
"""이모딱지 리액션 세트 — 36종 렌더."""
from __future__ import annotations

import json
import math
import pathlib
import sys

import art
from art import (Cv, INK, BODY, BODY_SHADE, WHITE, BLUSH, CORAL, MINT, SUN, SKY, TEAR,
                 LIGHT, OUT, face, draw_body, arm, paw_front, thumb, spark, puff, tears, sweat,
                 heart_pts, star_pts, sparkle_pts, drop_pts, mix, blob_pts, scale_pts)

ROOT = pathlib.Path(__file__).resolve().parent
OUTDIR = ROOT / "art_out"
CX, CY, RX, RY = 512, 410, 208, 186
TXT_Y = 872


def label(cv, txt, size=118, y=TXT_Y, fill=INK):
    """스티커 아래 이름 — 밝은 배경에도 어두운 배경에도 읽히게 흰 테두리."""
    w = cv.d.textlength  # noqa: B018  (placeholder to keep linters quiet)
    f = art.ImageFont.truetype(str(art.F_XB), int(cv.s(size)))
    track = 0.02
    total = sum(f.getlength(ch) for ch in txt) + track * size * cv.ss * (len(txt) - 1)
    maxw = 880 * cv.ss
    if total > maxw:
        k = maxw / total
        size = size * k
        f = art.ImageFont.truetype(str(art.F_XB), int(cv.s(size)))
    cv.text((CX, y), txt, size, fill, stroke=WHITE, sw=size * 0.095, font=f, track=track)


def base(cv, eyes="dot", mouth="smile", blush=True, brow=None, look=(0, 0),
         arms=("down", "down"), accent=BODY, rx=RX, ry=RY, cy=CY, blush_strong=False, sprout=True):
    a_l, a_r = arms
    draw_body(cv, CX, cy, rx, ry, sprout=sprout)
    ends = {}
    for side, kind in ((-1, a_l), (1, a_r)):
        if not kind:
            continue
        if kind.startswith("front:"):
            ends[side] = paw_front(cv, side, kind.split(":")[1], accent=accent, cy=cy)
        else:
            ends[side] = arm(cv, side, kind, accent=accent, cy=cy)
    face(cv, CX, cy - 26, 1.0, eyes=eyes, mouth=mouth, blush=blush, brow=brow, look=look,
         blush_strong=blush_strong)
    return ends


def front_arm(cv, side, kind, accent=BODY):
    return arm(cv, side, kind, accent=accent)


# ── 개별 스티커 ───────────────────────────────────────────────────────────
def s_gomawo(cv):
    base(cv, eyes="happy", mouth="cat", arms=("front:clasp", "front:clasp"))
    cv.poly(heart_pts(760, 236, 52, rot=0.12), CORAL)
    cv.poly(heart_pts(806, 320, 28, rot=-0.2), mix(CORAL, WHITE, 0.25))
    spark(cv, 300, 250, 30, SUN)


def s_saranghae(cv):
    base(cv, eyes="love", mouth="grin", arms=("front:clasp", "front:clasp"), blush_strong=True)
    cv.poly(heart_pts(512, 560, 62), CORAL)
    for x, y, r, rot in ((300, 258, 30, -0.3), (742, 228, 22, 0.3), (768, 300, 15, 0.1)):
        cv.poly(heart_pts(x, y, r, rot=rot), mix(CORAL, WHITE, 0.18))


def s_mianhae(cv):
    base(cv, eyes="sad", mouth="frown", brow="sad", arms=("front:clasp", "front:clasp"))
    sweat(cv, 706, 268, 1.15)
    sweat(cv, 762, 352, 0.8)


def s_joa(cv):
    base(cv, eyes="happy", mouth="grin", arms=("up", "up"))
    cv.poly(heart_pts(268, 214, 26, rot=-0.2), CORAL)
    cv.poly(heart_pts(756, 206, 32, rot=0.2), SUN)
    spark(cv, 512, 176, 26, MINT)


def s_silheo(cv):
    base(cv, eyes="annoyed", mouth="flat", brow="flat", arms=("down", "down"))
    for sx, ss in ((-1, 1), (1, 0.82)):
        x, y = 512 + sx * 300, 240
        cv.capsule((x - 26 * ss, y - 26 * ss), (x + 26 * ss, y + 26 * ss), 12 * ss, CORAL)
        cv.capsule((x - 26 * ss, y + 26 * ss), (x + 26 * ss, y - 26 * ss), 12 * ss, CORAL)


def s_seulpeo(cv):
    base(cv, eyes="sad", mouth="frown", brow="sad", arms=("down", "down"))
    tears(cv, CX, CY - 26, 1.0)
    cv.poly(drop_pts(700, 470, 12), TEAR)


def s_hwana(cv):
    base(cv, eyes="annoyed", mouth="open", brow="angry", arms=("down", "down"))
    for sx in (-1, 1):
        x = CX + sx * 152
        for dy in (-18, 26):
            cv.capsule((x - 24, 190 + dy - 18), (x + 20, 190 + dy + 16), 10, CORAL)


def s_jollyeo(cv):
    base(cv, eyes="sleep", mouth="o", arms=("down", "down"))
    for i, (dx, dy, sc) in enumerate(((700, 216, 1.0), (760, 168, 0.78), (806, 128, 0.6))):
        cv.text((dx, dy), "Z", 74 * sc, mix(SKY, INK, 0.15))


def s_unggyeo(cv):
    base(cv, eyes="happy", mouth="grin", arms=("down", "down"), blush_strong=True)
    tears(cv, CX, CY - 26, 0.8, both=True)
    cv.text((742, 190), "ㅋ", 70, mix(SKY, INK, 0.1))
    cv.text((806, 150), "ㅋ", 58, mix(SKY, INK, 0.1))


def s_gamdong(cv):
    base(cv, eyes="sparkle", mouth="cat", arms=("front:clasp", "front:clasp"))
    tears(cv, CX, CY - 10, 0.75)
    spark(cv, 296, 232, 30, SUN)
    spark(cv, 736, 214, 24, SUN)
    spark(cv, 790, 300, 16, MINT)


def s_bukkeo(cv):
    base(cv, eyes="dot", mouth="wavy", look=(-9, 4), arms=("front:cheek", "front:cheek"), blush_strong=True)


def s_simsim(cv):
    base(cv, eyes="up", mouth="flat", arms=("down", "down"))
    cv.text((742, 214), "···", 62, mix(INK, WHITE, 0.45))


def s_hwaiting(cv):
    base(cv, eyes="dot", mouth="open", brow="angry", arms=("down", "fist_up"))
    spark(cv, 742, 168, 38, SUN)
    spark(cv, 806, 236, 22, CORAL)
    cv.capsule((300, 214), (262, 250), 12, CORAL)
    cv.capsule((278, 196), (232, 216), 12, CORAL)


def s_ungwonhae(cv):
    base(cv, eyes="happy", mouth="open", arms=("up", "up"))
    # 응원 폼폼
    for cx0, col in ((206, CORAL), (818, MINT)):
        for dx, dy, r in ((0, 0, 34), (-24, 16, 24), (24, 16, 24), (0, -26, 26), (-22, -18, 18), (22, -18, 18)):
            cv.circle(cx0 + dx, 250 + dy, r, col)
        cv.circle(cx0, 250, 12, mix(col, WHITE, 0.5))


def s_choegoya(cv):
    base(cv, eyes="star", mouth="grin", arms=("fist_up", "fist_up"))
    cv.poly(star_pts(756, 190, 44), SUN)
    cv.poly(star_pts(300, 214, 30), mix(SUN, WHITE, 0.3))


def s_chukhahae(cv):
    base(cv, eyes="happy", mouth="open", arms=("up", "up"))
    # 파티 모자
    hat = [(CX - 84, CY - RY + 16), (CX + 78, CY - RY + 16), (CX + 10, CY - RY - 128)]
    cv.poly(hat, INK)
    cv.poly(scale_pts(hat, CX, CY - RY + 16, 0.9), CORAL)
    cv.circle(CX + 10, CY - RY - 128, 20, SUN)
    cv.capsule((CX - 92, CY - RY + 12), (CX + 86, CY - RY + 12), 16, MINT)
    import random
    rnd = random.Random(7)
    for _ in range(16):
        x, y = rnd.uniform(180, 844), rnd.uniform(150, 560)
        if abs(x - CX) < 190 and abs(y - CY) < 170:
            continue
        cv.rrect(x - 9, y - 5, x + 9, y + 5, 4, [CORAL, MINT, SUN, SKY][rnd.randrange(4)],
                 rot=rnd.uniform(-1, 1))


def s_sugohesseo(cv):
    base(cv, eyes="happy", mouth="smile", arms=("down", "up"))
    # 엄지척
    thumb(cv, 512 + RX + 22, CY - RY * 0.58)
    sweat(cv, 300, 250, 0.85)
    spark(cv, 742, 190, 26, SUN)


def s_jalhaesseo(cv):
    base(cv, eyes="happy", mouth="grin", arms=("up", "up"))
    cv.poly(star_pts(CX, 168, 40, 0.44), SUN)
    cv.poly(star_pts(280, 240, 22), MINT)
    cv.poly(star_pts(750, 226, 28), CORAL)


def s_himnae(cv):
    base(cv, eyes="dot", mouth="cat", brow="up", arms=("down", "fist_up"))
    spark(cv, 748, 160, 40, SUN)
    cv.capsule((300, 240), (256, 196), 11, SUN)
    cv.capsule((286, 268), (232, 250), 11, SUN)


def s_jjang(cv):
    base(cv, eyes="wink", mouth="grin", arms=("down", "up"))
    thumb(cv, 512 + RX + 22, CY - RY * 0.58, 1.05)
    cv.poly(star_pts(300, 220, 42, 0.42), SUN)
    cv.text((300, 220), "짱", 46, INK)


def s_bapmeokja(cv):
    base(cv, eyes="happy", mouth="grin", arms=("front:hold", "front:hold"))
    # 밥그릇
    bx, by = 512, 588
    cv.ellipse(bx, by, 118, 30, INK)
    cv.ellipse(bx, by, 108, 24, WHITE)
    cv.poly([(bx - 116, by + 2), (bx + 116, by + 2), (bx + 92, by + 88), (bx - 92, by + 88)], INK)
    cv.poly([(bx - 100, by + 4), (bx + 100, by + 4), (bx + 78, by + 76), (bx - 78, by + 76)], WHITE)
    cv.ellipse(bx, by + 4, 96, 20, mix(SUN, WHITE, 0.10))
    cv.capsule((bx + 40, by - 10), (bx + 126, by - 78), 10, INK)
    cv.capsule((bx + 10, by - 14), (bx + 92, by - 88), 10, INK)


def s_baegopa(cv):
    base(cv, eyes="sad", mouth="wavy", brow="sad", arms=("down", "down"))
    bx, by = 512, 606
    cv.ellipse(bx, by, 116, 32, INK)
    cv.ellipse(bx, by, 106, 25, WHITE)
    cv.poly([(bx - 112, by + 2), (bx + 112, by + 2), (bx + 86, by + 78), (bx - 86, by + 78)], INK)
    cv.poly([(bx - 98, by + 4), (bx + 98, by + 4), (bx + 74, by + 68), (bx - 74, by + 68)], WHITE)
    cv.ellipse(bx, by, 96, 20, (240, 231, 214, 255))
    cv.poly(drop_pts(660, 520, 13, rot=0.5), TEAR)
    cv.text((740, 236), "···", 54, mix(INK, WHITE, 0.4))


def s_coffee(cv):
    base(cv, eyes="happy", mouth="cat", arms=("front:clasp", "front:clasp"))
    bx, by = 512, 578
    cv.ring(bx + 100, by - 10, 40, 40, 26, INK, 292, 68)
    cv.ring(bx + 100, by - 10, 40, 40, 12, WHITE, 292, 68)
    cv.rrect(bx - 96, by - 78, bx + 96, by + 70, 28, INK)
    cv.rrect(bx - 84, by - 66, bx + 84, by + 58, 22, WHITE)
    cv.rrect(bx - 72, by - 56, bx + 72, by - 32, 12, mix(BLUSH, WHITE, 0.3))
    for dx in (-34, 0, 34):
        pts = [(bx + dx + 8 * math.sin(i / 3 * math.pi), by - 96 - i * 12) for i in range(5)]
        cv.stroke(pts, 8, (216, 196, 172, 255))


def s_jalja(cv):
    base(cv, eyes="sleep", mouth="o", arms=("down", "down"))
    # 달
    cv.circle(296, 232, 62, WHITE)
    cv.ring(296, 232, 52, 52, 30, SUN, 55, 300, rot=math.radians(18))
    cv.circle(276, 226, 34, (0, 0, 0, 0)) if False else None
    cv.poly(star_pts(742, 208, 26), SUN)
    cv.poly(star_pts(796, 276, 16), mix(SUN, WHITE, 0.2))
    for i, (dx, dy, sc) in enumerate(((688, 190, 1.0), (742, 148, 0.76), (786, 112, 0.56))):
        cv.text((dx, dy), "Z", 70 * sc, mix(SKY, INK, 0.12))


def s_achim(cv):
    base(cv, eyes="happy", mouth="grin", arms=("up", "up"))
    cv.circle(296, 224, 66, WHITE)
    cv.circle(296, 224, 58, SUN)
    for i in range(8):
        a = math.radians(i * 45 - 90)
        cv.capsule((300 + 74 * math.cos(a), 226 + 74 * math.sin(a)),
                   (300 + 100 * math.cos(a), 226 + 100 * math.sin(a)), 11, SUN)


def s_toegeun(cv):
    base(cv, eyes="happy", mouth="grin", arms=("out", "up"))
    # 가방
    bx, by = 748, 500
    cv.rrect(bx - 52, by - 40, bx + 52, by + 56, 18, CORAL)
    cv.ring(bx, by - 40, 30, 26, 9, INK, 190, 350)
    # 속도선
    for i, y in enumerate((330, 380, 430)):
        cv.capsule((150 + i * 10, y), (250 - i * 14, y), 10, mix(INK, WHITE, 0.55))


def s_jumal(cv):
    base(cv, eyes="dot", mouth="grin", arms=("down", "down"))
    # 선글라스
    cv.rrect(388, 372, 480, 424, 20, INK)
    cv.rrect(544, 372, 636, 424, 20, INK)
    cv.capsule((480, 390), (544, 390), 8, INK)
    cv.capsule((372, 386), (388, 388), 9, INK)
    cv.capsule((636, 388), (652, 386), 9, INK)
    cv.poly(sparkle_pts(424, 392, 15), WHITE)
    spark(cv, 760, 208, 30, SUN)


def s_saengil(cv):
    base(cv, eyes="happy", mouth="open", arms=("down", "down"))
    # 케이크
    bx, by = 512, 600
    cv.rrect(bx - 116, by - 44, bx + 116, by + 66, 20, INK)
    cv.rrect(bx - 106, by - 34, bx + 106, by + 56, 16, WHITE)
    # 분홍 프로스팅 물결
    pts = [(bx - 106, by - 34)]
    for i in range(9):
        x = bx - 106 + 26.5 * i
        pts.append((x + 13, by - 6))
        pts.append((x + 26.5, by - 34))
    pts.append((bx + 106, by - 34))
    cv.poly(pts, mix(BLUSH, WHITE, 0.15))
    for dx in (-40, 0, 40):
        cv.capsule((bx + dx, by - 34), (bx + dx, by - 86), 11, mix(SKY, WHITE, 0.35))
        cv.poly(drop_pts(bx + dx, by - 106, 14), SUN)
    cv.poly(star_pts(300, 232, 24), SUN)


def s_hwagin(cv):
    base(cv, eyes="dot", mouth="smile", arms=("front:clasp", "front:clasp"))
    for w, col in ((34, WHITE), (18, MINT)):
        cv.stroke([(628, 306), (692, 372), (836, 176)], w, col)


def s_wallyo(cv):
    base(cv, eyes="happy", mouth="cat", arms=("up", "up"))
    for w, col in ((34, WHITE), (18, MINT)):
        cv.stroke([(624, 308), (688, 374), (832, 178)], w, col)
    spark(cv, 596, 236, 24, SUN)


def s_hoeuijung(cv):
    base(cv, eyes="dot", mouth="flat", arms=("down", "down"))
    cv.ring(CX, 346, 148, 116, 15, INK, 186, 354)
    cv.rrect(CX - 176, 300, CX - 134, 386, 22, INK)
    cv.rrect(CX + 134, 300, CX + 176, 386, 22, INK)
    cv.capsule((CX + 158, 380), (CX + 118, 444), 13, INK)
    cv.circle(CX + 114, 452, 15, INK)


def s_jipjung(cv):
    base(cv, eyes="dot", mouth="flat", arms=("down", "down"))
    # 안경
    for sx in (-1, 1):
        cv.ring(CX + sx * 58, CY - 26, 34, 33, 8, INK)
    cv.capsule((CX - 24, CY - 28), (CX + 24, CY - 28), 7, INK)
    # 노트북
    cv.rrect(CX - 124, 548, CX + 124, 592, 12, INK)
    cv.rrect(CX - 112, 556, CX + 112, 584, 8, (226, 236, 244, 255))
    cv.poly([(CX - 156, 592), (CX + 156, 592), (CX + 176, 622), (CX - 176, 622)], INK)
    cv.poly([(CX - 142, 594), (CX + 142, 594), (CX + 156, 614), (CX - 156, 614)], (206, 218, 230, 255))
    cv.poly(sparkle_pts(CX, 560, 12), MINT)


def s_geuphae(cv):
    base(cv, eyes="wide", mouth="o", brow="sad", arms=("out", "out"))
    sweat(cv, 700, 250, 1.25)
    sweat(cv, 760, 330, 0.9)
    cv.text((300, 210), "!", 96, CORAL)
    cv.text((248, 250), "!", 76, CORAL)


def s_yageun(cv):
    base(cv, eyes="annoyed", mouth="flat", arms=("down", "down"))
    for sx in (-1, 1):
        cv.ring(CX + sx * 58, CY - 10, 26, 10, 5, mix(INK, WHITE, 0.35), 190, 350)
    cv.rrect(CX - 118, 552, CX + 118, 594, 12, INK)
    cv.rrect(CX - 106, 560, CX + 106, 586, 8, (226, 236, 244, 255))
    cv.poly([(CX - 150, 594), (CX + 150, 594), (CX + 170, 622), (CX - 170, 622)], INK)
    cv.poly([(CX - 136, 596), (CX + 136, 596), (CX + 150, 614), (CX - 150, 614)], (206, 218, 230, 255))
    cv.ring(760, 214, 34, 34, 22, SUN, 60, 290)


def s_kaltoe(cv):
    base(cv, eyes="happy", mouth="grin", arms=("out", "up"))
    cv.circle(292, 232, 74, WHITE)
    cv.ring(292, 232, 62, 62, 12, INK)
    cv.capsule((292, 232), (292, 190), 10, INK)
    cv.capsule((292, 232), (328, 248), 10, INK)
    for i, y in enumerate((330, 380)):
        cv.capsule((150, y), (240 - i * 12, y), 10, mix(INK, WHITE, 0.55))


def s_jamkkanman(cv):
    base(cv, eyes="dot", mouth="flat", brow="up", arms=("down", "front:palm"))
    fx, fy = 512 + 172, CY + RY * 0.06
    for dx in (-26, 0, 26):
        cv.capsule((fx + dx, fy - 74), (fx + dx, fy + 10), 6, INK)


STICKERS = [
    ("reaction", "gomawo", "고마워", "감사 고마워 thanks thank you", s_gomawo),
    ("reaction", "saranghae", "사랑해", "사랑 애정 love heart", s_saranghae),
    ("reaction", "mianhae", "미안해", "사과 미안 sorry", s_mianhae),
    ("reaction", "joa", "좋아", "좋아 좋다 like good", s_joa),
    ("reaction", "silheo", "싫어", "싫어 거부 no dislike", s_silheo),
    ("reaction", "seulpeo", "슬퍼", "슬픔 눈물 sad", s_seulpeo),
    ("reaction", "hwana", "화나", "화남 짜증 angry", s_hwana),
    ("reaction", "jollyeo", "졸려", "졸림 잠 sleepy", s_jollyeo),
    ("reaction", "unggyeo", "웃겨", "웃음 웃기다 lol funny", s_unggyeo),
    ("reaction", "gamdong", "감동", "감동 눈물 touched", s_gamdong),
    ("reaction", "bukkeo", "부끄", "부끄러움 수줍 shy blush", s_bukkeo),
    ("reaction", "simsim", "심심", "심심 지루 bored", s_simsim),
    ("cheer", "hwaiting", "화이팅", "응원 힘내 화이팅 fighting", s_hwaiting),
    ("cheer", "ungwonhae", "응원해", "응원 cheer", s_ungwonhae),
    ("cheer", "choegoya", "최고야", "최고 칭찬 best", s_choegoya),
    ("cheer", "chukhahae", "축하해", "축하 congrats party", s_chukhahae),
    ("cheer", "sugohesseo", "수고했어", "수고 격려 thanks work", s_sugohesseo),
    ("cheer", "jalhaesseo", "잘했어", "칭찬 잘했어 good job", s_jalhaesseo),
    ("cheer", "himnae", "힘내", "응원 힘내 cheer up", s_himnae),
    ("cheer", "jjang", "짱", "짱 최고 awesome", s_jjang),
    ("daily", "bapmeokja", "밥먹자", "밥 점심 저녁 식사 lunch", s_bapmeokja),
    ("daily", "baegopa", "배고파", "배고픔 hungry food", s_baegopa),
    ("daily", "coffee", "커피타임", "커피 카페 coffee break", s_coffee),
    ("daily", "jalja", "잘자", "잘자 굿나잇 night sleep", s_jalja),
    ("daily", "achim", "좋은아침", "아침 인사 morning", s_achim),
    ("daily", "toegeun", "퇴근", "퇴근 칼퇴 일과 후", s_toegeun),
    ("daily", "jumal", "주말", "주말 쉼 weekend", s_jumal),
    ("daily", "saengil", "생일축하", "생일 축하 birthday", s_saengil),
    ("work", "hwagin", "확인", "확인 체크 ok check", s_hwagin),
    ("work", "wallyo", "완료", "완료 끝 done finish", s_wallyo),
    ("work", "hoeuijung", "회의중", "회의 미팅 meeting", s_hoeuijung),
    ("work", "jipjung", "집중", "집중 업무 focus work", s_jipjung),
    ("work", "geuphae", "급해", "급함 급해 urgent", s_geuphae),
    ("work", "yageun", "야근", "야근 overtime work", s_yageun),
    ("work", "kaltoe", "칼퇴", "칼퇴 퇴근 leave work", s_kaltoe),
    ("work", "jamkkanman", "잠깐만", "잠깐 기다려 wait", s_jamkkanman),
]


def render(only=None, size=512):
    OUTDIR.mkdir(exist_ok=True)
    meta = []
    for pack, sid, ko, tags, fn in STICKERS:
        if only and sid not in only:
            continue
        cv = Cv()
        fn(cv)
        label(cv, ko, 112)
        path = OUTDIR / f"{sid}.png"
        cv.save(path, size)
        meta.append({"id": sid, "ko": ko, "pack": pack, "tags": tags})
    return meta


if __name__ == "__main__":
    only = set(sys.argv[1:]) or None
    m = render(only)
    print(f"렌더 {len(m)}종 → {OUTDIR}")
