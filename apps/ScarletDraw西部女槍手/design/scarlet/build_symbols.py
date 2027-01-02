"""SCARLET DRAW symbols (2027-01-01): finished pictures cut into parts -> reel stills + Spine 4.2 rigs.

  static/assets/sprites/scarlet/symbols/<n>.webp         384 px reel still
  static/assets/spines/scarletSymbols/<n>/<n>.{json,atlas,png}   win / land / idle / win_loop / tease

The still IS the rig's rest pose (it is composited from the same parts), so the hand-over from the reel cannot jump.
Every symbol plays its own scene on a win, has its own landing and its own small idle:
  H1 two revolvers   spread, then fire in turn, kick back along the barrel; bow and ribbon tails whip
  H2 marshal badge   crouches, leaps off its leather and turns over twice (it has a back, with a pin), slaps home
  H3 red hat         winds up, is tossed, somersaults with its brim flapping, lands brim first; chin cord trails
  H4 boot            heel planted, the toe taps three times, the shaft sways; then it jumps and stomps, folding at the ankle
  W  cameo           she fires twice straight up, then the medal flips like a coin; hair / braid trails
  S  pocket watch    the lid snaps shut, springs open, the hands race to high noon, the case rings and the lid chatters
  A  saunters from foot to foot, shoulders behind the hips, jumps and turns
  K  kicks its leg out twice, from a bent knee                Q  cracks its rope like a whip and rolls once
  J  swings wide on its hook, its tail a beat behind
  10 the hat pops off, turns over in the air and lands back; the spur spins, the figures bump
Anything soft (ribbon, cord, rope, hair, bandana, hat brim, boot shaft, the leather of the letters) is a mesh on a short chain of
bones, see SOFT; a chain is driven by one movement, each link a few hundredths of a second after the one before.
usage: python design/scarlet/build_symbols.py [names] [--preview]
"""
import json
import math
import sys

import cv2
import numpy as np
from PIL import Image, ImageDraw

from common import APP, SPR, PREV, src, resize, save, trim

S, FPS, PAD = 384, 30, 3
RIGS = APP / "static/assets/spines/scarletSymbols"
FULL = 1254


# ------------------------------------------------------------ time helpers
def clamp(v, a=0., b=1.): return max(a, min(b, v))
def seg(t, a, b): return clamp((t - a) / (b - a))
def ease(t): t = clamp(t); return t * t * (3 - 2 * t)
def eout(t): return 1 - (1 - clamp(t)) ** 2
def ein(t): return clamp(t) ** 2
def bell(t, a, b): return math.sin(math.pi * seg(t, a, b))
def hop(t, a, b, h): f = seg(t, a, b); return h * 4 * f * (1 - f)
def ring(t, a, amp, hz, k): return amp * math.sin((t - a) * 2 * math.pi * hz) * math.exp(-(t - a) * k) if t > a else 0.
def kick(t, a, rise=.035, fall=5.5):
    """0 -> 1 in `rise`, then decays: a recoil"""
    return 0. if t < a else ((t - a) / rise if t < a + rise else math.exp(-(t - a - rise) * fall))
def sq(k): return 1 + k, 1 - k


# ------------------------------------------------------------ cutting
def hsv(a):
    h = cv2.cvtColor(np.ascontiguousarray(a[..., :3]), cv2.COLOR_RGB2HSV).astype(np.float32)
    return h[..., 0] * 2, h[..., 1] / 255, h[..., 2] / 255


def poly(*pts):
    m = Image.new("L", (FULL, FULL), 0)
    ImageDraw.Draw(m).polygon([tuple(p) for p in pts], fill=255)
    return np.asarray(m) > 0


def disc(cx, cy, r):
    y, x = np.mgrid[0:FULL, 0:FULL]
    return np.hypot(x - cx, y - cy) < r


def big(m, n=1):
    k, lab, st, _ = cv2.connectedComponentsWithStats(m.astype(np.uint8))
    order = np.argsort(-st[1:, 4])[:n] + 1
    return np.isin(lab, order)


def close(m, k): return cv2.morphologyEx(m.astype(np.uint8), cv2.MORPH_CLOSE, np.ones((k, k), np.uint8)) > 0
def opened(m, k): return cv2.morphologyEx(m.astype(np.uint8), cv2.MORPH_OPEN, np.ones((k, k), np.uint8)) > 0
def grow(m, k): return cv2.dilate(m.astype(np.uint8), np.ones((k, k), np.uint8)) > 0


def solid(m):
    """fill enclosed holes"""
    f = m.astype(np.uint8)
    ff = np.pad(f, 1)
    cv2.floodFill(ff, None, (0, 0), 2)
    return m | (ff[1:-1, 1:-1] == 0)


def take(a, m, soft=1.6):
    o = a.copy()
    k = cv2.GaussianBlur(grow(m, 3).astype(np.float32), (0, 0), soft)
    o[..., 3] = (a[..., 3] * k).astype(np.uint8)
    return o


def drop(a, m, fill=None, rim=9):
    """the picture without part m; `fill` = bool area that stays solid under it, painted from its surroundings"""
    o = a.copy()
    h = grow(m, rim)
    if fill is None:
        o[h, 3] = 0
        return o
    p = cv2.inpaint(np.ascontiguousarray(a[..., :3]), (h | (a[..., 3] < 40)).astype(np.uint8) * 255, 9, cv2.INPAINT_TELEA)
    o[h & fill, :3] = cv2.GaussianBlur(p, (0, 0), 5)[h & fill]
    o[h & fill, 3] = 255
    o[h & ~fill, 3] = 0
    return o


def square(code):
    im = src(code)
    c = Image.new("RGBA", (max(im.size), max(im.size)), (0, 0, 0, 0))
    c.paste(im, (0, 0))
    return np.asarray(resize(c, FULL, FULL) if c.size[0] != FULL else c).copy()


def ellipse(cx, cy, a, b, deg):
    y, x = np.mgrid[0:FULL, 0:FULL]
    c, d = math.cos(math.radians(deg)), math.sin(math.radians(deg))
    u, w = (x - cx) * c + (y - cy) * d, -(x - cx) * d + (y - cy) * c
    return (u / a) ** 2 + (w / b) ** 2 < 1


def plain_back(a, c, half, rim=14):
    """the other side of a stamped badge: the same outline, plain hammered metal, a pin across it"""
    al = np.maximum(a[..., 3], 255 * solid(close(a[..., 3] > 128, 25)) * (cv2.erode((solid(close(a[..., 3] > 128, 25))).astype(np.uint8), np.ones((9, 9))) > 0)).astype(np.float32) / 255
    rgb = a[..., :3].astype(np.float32)
    k = cv2.GaussianBlur(al, (0, 0), 46) + 1e-4
    flat = np.stack([cv2.GaussianBlur(rgb[..., i] * al, (0, 0), 46) / k for i in range(3)], -1)
    gold = np.array([196., 138., 58.]) if rgb[al > .5][:, 0].mean() > rgb[al > .5][:, 2].mean() * 1.1 else np.array([150., 152., 158.])
    y, x = np.mgrid[0:FULL, 0:FULL]
    light = np.clip(1.08 - .42 * ((x - c[0]) * .6 + (y - c[1]) * .8) / 620, .55, 1.5)[..., None]
    grain = cv2.GaussianBlur(np.random.default_rng(3).normal(0, 1, (FULL, FULL)).astype(np.float32), (0, 0), 9)[..., None] * 90
    flat = flat * .3 + gold * .62 * light + grain
    edge = al - cv2.GaussianBlur(cv2.erode(al, np.ones((3, 3)), iterations=rim), (0, 0), 3)
    out = flat * (1 - np.clip(edge, 0, 1)[..., None]) + rgb * np.clip(edge, 0, 1)[..., None]
    im = Image.fromarray(np.dstack([np.clip(out, 0, 255), a[..., 3]]).astype(np.uint8))
    d = ImageDraw.Draw(im)
    m = tuple(int(q) for q in gold * .42)
    lit = tuple(int(min(255, q * 1.25)) for q in gold)
    if rim > 30:                                 # a round medal: a turned groove inside the rope
        for q, col in ((0, m), (5, lit)):
            d.ellipse((c[0] - 400 + q, c[1] - 400 + q, c[0] + 400 + q, c[1] + 400 + q), outline=col + (255,), width=6)
    d.rounded_rectangle((c[0] - half, c[1] - 20, c[0] + half, c[1] + 26), 22, fill=m + (255,))
    d.rounded_rectangle((c[0] - half + 6, c[1] - 20, c[0] + half - 6, c[1] + 4), 12, fill=lit + (255,))
    for q in (-1, 1):
        d.ellipse((c[0] + q * half - 40, c[1] - 40, c[0] + q * half + 40, c[1] + 40), fill=m + (255,))
        d.ellipse((c[0] + q * half - 32, c[1] - 36, c[0] + q * half + 24, c[1] + 20), fill=lit + (255,))
    o = np.asarray(im).copy()
    o[..., 3] = (al * 255).astype(np.uint8)
    return o


HINGE, LEAN = (461, 463), 20      # the watch lid turns about this line (degrees up to the right)


# Each cutter returns parts back to front: (name, RGBA array on the 1254 canvas, pivot xy, parent or None)
def cut_h1():
    a = square("E-H1")
    H, Sa, V = hsv(a)
    al = a[..., 3] > 20
    red = ((H < 12) | (H > 338)) & (Sa > .62) & al & poly((480, 285), (760, 285), (850, 560), (850, 1110), (390, 1110), (390, 560))
    rib = solid(close(big(opened(red, 5), 1), 15))
    upL = poly((0, 0), (615, 0), (615, 405), (490, 452), (430, 428), (270, 440), (0, 440))
    dnR = poly((615, 405), (740, 452), (800, 428), (960, 440), (1254, 440), (1254, 1254), (615, 1254))
    A = upL | dnR
    bare = drop(a, rib, al & poly((440, 300), (790, 300), (790, 640), (440, 640)))
    gA, gB = take(bare, A & (bare[..., 3] > 0)), take(bare, ~A & (bare[..., 3] > 0))
    tl = rib & poly((380, 690), (560, 640), (604, 700), (600, 1110), (380, 1110))
    tr = rib & poly((616, 700), (660, 640), (830, 760), (850, 1110), (616, 1110))
    knot = rib & ~(tl & poly((0, 720), (1254, 720), (1254, 1254), (0, 1254))) & ~(tr & poly((0, 720), (1254, 720), (1254, 1254), (0, 1254)))
    return [("gun_b", gB, (615, 560), None), ("gun_a", gA, (615, 560), None),
            ("tail_l", take(a, tl), (575, 690), None), ("tail_r", take(a, tr), (660, 690), None), ("knot", take(a, knot), (620, 580), None)]


def cut_h2():
    a = square("E-H2")
    H, Sa, V = hsv(a)
    al = a[..., 3] > 20
    redd = ((H < 12) | (H > 340)) & (Sa > .5)
    star = poly((620, 90), (770, 350), (1100, 340), (1180, 420), (930, 640), (1180, 900), (1060, 960), (770, 900), (620, 1215),
                (470, 900), (170, 960), (60, 880), (330, 640), (60, 400), (150, 330), (470, 350)) | disc(620, 75, 68)
    for p in ((125, 375), (1113, 372), (128, 898), (1112, 898), (620, 1170)):
        star |= disc(p[0], p[1], 66)
    star = solid(opened(star & al & ~(redd & (V < .72)), 5))
    star = big(star, 1)
    L = trim(Image.fromarray(square("E-H2-parts")[714:1230, 30:545]))
    left = al & ~star
    ys, xs = np.where(left)
    w, h = xs.max() - xs.min() + 14, ys.max() - ys.min() + 14
    back = Image.new("RGBA", (FULL, FULL), (0, 0, 0, 0))
    back.paste(resize(L, w, h), (int(xs.min()) - 7, int(ys.min()) - 7))
    st = take(a, star)
    return [("leather", np.asarray(back).copy(), (620, 620), None), ("star_back", plain_back(st, (620, 620), 190), (620, 620), "star"), ("star", st, (620, 620), None)]


def cut_h3():
    a = square("E-H3")
    al = a[..., 3] > 20
    cord = al & (poly((400, 800), (560, 798), (700, 800), (812, 690), (868, 618), (940, 618), (940, 900), (700, 1254), (450, 1254)))
    hat = drop(a, cord)
    return [("cord", take(a, cord), (655, 715), "hat"), ("hat", hat, (610, 620), None)]


def cut_h4():
    a = square("E-H4")
    wheel = disc(1135, 818, 150) & poly((1000, 600), (1254, 600), (1254, 1060), (1090, 1060), (1030, 930), (1000, 860))
    arm = poly((960, 840), (1030, 835), (1095, 795), (1150, 800), (1160, 840), (1120, 868), (1070, 880), (1010, 950), (960, 960))
    boot = drop(a, wheel & ~arm, None, 1)
    boot[~big(boot[..., 3] > 0), 3] = 0
    p = square("E-H4-parts")[880:1150, 940:1215]
    r = trim(Image.fromarray(p))
    r = resize(r, 206 * r.width / max(r.size), 206 * r.height / max(r.size))
    w = Image.new("RGBA", (FULL, FULL), (0, 0, 0, 0))
    w.paste(r, (1135 - r.width // 2, 818 - r.height // 2))
    return [("boot", boot, (830, 1215), None), ("rowel", np.asarray(w).copy(), (1135, 818), "boot")]


def cut_w(who):
    a = square("E-W-" + who)
    H, Sa, V = hsv(a)
    cx, cy, r = (622, 622, 500) if who == "scarlett" else (622, 628, 462)
    inside = disc(cx, cy, r)
    cream = inside & (V > .70) & (Sa < .46) & (H > 15) & (H < 65)
    if who == "delilah":
        cream = inside & (V > .74) & (Sa < .30) & (H > 12) & (H < 75)
    cream = close(opened(cream, 3), 5)
    cream = np.isin(*(lambda k, lab, st, c: (lab, [i for i in range(1, k) if st[i, 4] > 900]))(*cv2.connectedComponentsWithStats(cream.astype(np.uint8))))
    gun = poly((780, 380), (1060, 360), (1060, 1040), (800, 1040), (825, 800)) if who == "scarlett" else poly((270, 310), (345, 310), (352, 640), (420, 760), (428, 960), (420, 1070), (320, 1040))
    hair = poly((120, 560), (430, 520), (520, 640), (520, 860), (300, 1080), (120, 1080)) if who == "scarlett" else poly((690, 600), (880, 600), (880, 1100), (700, 1100), (735, 860))
    g, hr = cream & gun, cream & hair & ~gun
    hd = cream & ~gun
    face = drop(a, cream, inside, 35)
    f = cv2.GaussianBlur(face[..., :3], (0, 0), 7)
    face[grow(cream, 35) & inside, :3] = f[grow(cream, 35) & inside]
    top = hd & ~hr
    hair_in = hd & grow(hr, 25) if who == "scarlett" else hr
    hp = (500, 640) if who == "scarlett" else (775, 690)
    gp = (880, 980) if who == "scarlett" else (380, 1000)
    return [("medal_back", plain_back(face, (cx, cy), 200, 48), (cx, cy), "medal"), ("medal", face, (cx, cy), None), ("gun", take(a, g, 1.2), gp, "medal"), ("hair", take(a, hair_in, 1.2), hp, "head"),
            ("head", take(a, top, 1.2), (640, 860), "medal")]


def cut_s():
    a = square("E-S")
    H, Sa, V = hsv(a)
    al = a[..., 3] > 20
    hand = poly((655, 440), (700, 440), (712, 660), (712, 730), (640, 730), (640, 660))
    scarf = al & ((H < 14) | (H > 338)) & (Sa > .55) & poly((40, 560), (300, 540), (300, 800), (480, 1254), (0, 1254))
    scarf |= al & ((Sa > .2) & ((H < 24) | (H > 330))) & poly((40, 860), (200, 850), (300, 900), (480, 1254), (0, 1254))
    scarf = big(solid(close(scarf, 13)), 1)
    chain = al & poly((985, 440), (1030, 405), (1100, 480), (1254, 700), (1200, 1000), (960, 1090), (940, 1050), (1020, 1010), (1050, 830), (1075, 700), (1060, 600))
    k = cv2.connectedComponentsWithStats((chain & (Sa < 2)).astype(np.uint8))
    face = drop(a, hand, al, 15)
    # clean dial under the hand: each row takes the paper beside it
    for y in range(428, 745):
        l, r = face[y, 618:632, :3].mean(0), face[y, 728:742, :3].mean(0)
        x = np.arange(632, 728)
        t = ((x - 632) / 96)[:, None]
        face[y, 632:728, :3] = np.clip(l * (1 - t) + r * t + np.random.default_rng(y).normal(0, 1.5, (96, 1)), 0, 255)
    # the twelve o'clock mark the hand covered
    im = Image.fromarray(face)
    ImageDraw.Draw(im).rectangle((673, 462, 686, 512), fill=(92, 52, 28, 255))
    face = np.asarray(im).copy()
    face = drop(face, scarf & poly((0, 860), (1254, 860), (1254, 1254), (0, 1254)))
    lid = al & ellipse(458, 272, 410, 262, -28) & poly((60, 0), (860, 0), (860, 330), (590, 420), (560, 455), (380, 520), (330, 560), (60, 560))
    lid_img = take(a, big(lid, 1), 1.2)
    face = drop(face, lid & ~poly((300, 470), (620, 395), (640, 470), (360, 560)), None, 7)
    face = drop(face, chain & poly((1060, 470), (1254, 470), (1254, 1060), (960, 1090), (1060, 900)))
    def sheet_hand(box, length):
        p = trim(Image.fromarray(square("E-S-parts")[box[1]:box[3], box[0]:box[2]]))
        k = length / p.height
        p = resize(p, p.width * k * 1.15, length)
        c = Image.new("RGBA", (FULL, FULL), (0, 0, 0, 0))
        hub = p.width / 2
        c.paste(p, (round(680 - hub), round(697 - (p.height - hub * .95))))
        return np.asarray(c).copy()
    return [("chain", take(a, chain), (1030, 420), "watch"), ("watch", face, (680, 700), None),
            ("hour", sheet_hand((1100, 140, 1160, 310), 165), (680, 697), "dial"), ("minute", sheet_hand((940, 20, 1010, 320), 275), (680, 697), "dial"),
            ("lid", lid_img, HINGE, "watch"), ("scarf", take(a, scarf), (215, 850), "watch")]


def cut_k():
    a = square("E-L2")
    al = a[..., 3] > 20
    leg = poly((470, 560), (700, 500), (760, 560), (1254, 1000), (1254, 1254), (600, 1254), (600, 1060), (645, 1010), (496, 770))
    joint = disc(590, 640, 92)
    return [("leg", take(a, al & (leg | joint)), (590, 640), "glyph"), ("glyph", take(a, big(al & (~leg | joint), 1)), (330, 1175), None)]


def cut_q():
    a = square("E-L3")
    al = a[..., 3] > 20
    H, Sa, V = hsv(a)
    rope = al & poly((680, 940), (712, 895), (770, 900), (830, 975), (960, 1030), (1060, 1015), (1240, 1060), (1240, 1254), (1040, 1254), (960, 1150), (820, 1110), (700, 1010))
    b = drop(a, rope, al & solid(disc(590, 595, 600)) & disc(587, 595, 552), 9)
    # dark mouth of the grommet, then leather
    im = Image.fromarray(b)
    d = ImageDraw.Draw(im)
    d.ellipse((665, 893, 757, 985), fill=(38, 16, 10, 255))
    return [("glyph", np.asarray(im).copy(), (590, 595), None), ("rope", take(a, rope), (722, 938), "glyph")]


def cut_j():
    a = square("E-L4")
    al = a[..., 3] > 20
    br = al & (poly((600, 0), (815, 0), (815, 108), (600, 108)) | poly((686, 60), (738, 60), (738, 150), (728, 180), (696, 180), (686, 150)))
    j = take(a, al & ~br)
    # the ring runs on behind the hook
    im = Image.fromarray(j)
    ImageDraw.Draw(im).arc((628, 130, 792, 300), 235, 305, fill=(150, 98, 30, 255), width=24)
    return [("glyph", np.asarray(im).copy(), (712, 132), None), ("hook", take(a, br), (712, 60), None)]


def cut_10():
    a = square("E-L5")
    k = FULL / max(src("E-L5").size)
    def P(*pts): return poly(*[(x * k, y * k) for x, y in pts])
    al = a[..., 3] > 20
    H, Sa, V = hsv(a)
    hat = al & P((470, 0), (1280, 0), (1280, 720), (1190, 700), (1130, 560), (1060, 700), (1030, 560), (1060, 420), (960, 350), (880, 300), (800, 270), (700, 282), (600, 300), (530, 290), (470, 200))
    wheel = al & disc(1170 * k, 1040 * k, 98 * k) & ~P((1060, 1000), (1150, 1020), (1165, 1060), (1060, 1090))
    one = al & P((0, 0), (460, 200), (462, 960), (540, 960), (545, 1254), (0, 1254))
    body = drop(a, hat, None, 7)
    # the top of the 0 that the hat hid: its own lower half turned over
    yy, xx = np.mgrid[0:FULL, 0:FULL]
    cx, cy, rx, ry = 815 * k, 695 * k, 352 * k, 440 * k
    ell = ((xx - cx) / rx) ** 2 + ((yy - cy) / ry) ** 2 < 1
    need = ell & grow(hat, 9) & (yy < cy)
    sx = np.clip(np.where(xx > cx, 2 * cx - xx, xx), 0, FULL - 1).astype(int)
    sy = np.clip(2 * cy - yy, 0, FULL - 1).astype(int)
    body[need] = a[sy, sx][need]
    body = drop(body, wheel, None, 5)
    w = take(a, wheel)
    return [("zero", take(body, ~one & (body[..., 3] > 0)), (815 * k, 1130 * k), None), ("one", take(body, one & (body[..., 3] > 0)), (300 * k, 1115 * k), None),
            ("rowel", w, (1170 * k, 1040 * k), "zero"), ("hat", take(a, hat), (860 * k, 270 * k), "zero")]


CUT = {"h1": cut_h1, "h2": cut_h2, "h3": cut_h3, "h4": cut_h4, "w": lambda: cut_w("scarlett"), "w_delilah": lambda: cut_w("delilah"),
       "s": cut_s, "l1": lambda: [("glyph", square("E-L1"), (620, 1180), None)], "l2": cut_k, "l3": cut_q, "l4": cut_j, "l5": cut_10}
FILL = {"l1": .84, "l2": .84, "l3": .84, "l4": .88, "l5": .88}
# muzzles: (bone, parent, x, y, direction of fire in degrees, y up)
FIRE = {"h1": [("fire_a", "gun_a", 45, 75, 149), ("fire_b", "gun_b", 1195, 75, 31)], "w": [("fire_a", "gun", 1000, 380, 78)],
        "w_delilah": [("fire_a", "gun", 328, 322, 90)]}
GLOW = {"h1": "ff9a4a", "h2": "ffc24a", "h3": "ff6a3a", "h4": "ff7a3a", "w": "ffb24a", "w_delilah": "ffe0a0", "s": "ffcf6a"}


# ------------------------------------------------------------ what bends: "<symbol>:<part>" -> [(bone, pivot, parent, share of a point)]
def ss(t): t = np.clip(t, 0, 1); return t * t * (3 - 2 * t)


def along(*pts, band=90.):
    """a chain of bones at pts[0..-2], pointing at the next; a point belongs to the last link whose start it has passed"""
    pts = np.array(pts, float)
    out = []
    for i in range(len(pts) - 1):
        d = pts[i + 1] - pts[i]
        if i:
            d = d / np.hypot(*d) + (pts[i] - pts[i - 1]) / np.hypot(*(pts[i] - pts[i - 1]))
        d = d / np.hypot(*d)
        out.append((str(i + 1), tuple(pts[i]), str(i) if i else None, lambda P, o=pts[i], d=d: ss(((P - o) @ d + band * .35) / band)))
    return out


def side(name, piv, f): return (name, piv, None, f)


def up(*ys, x=620., band=260.):
    """the leather of a letter: links stacked upwards, the feet stay put"""
    return [(str(i + 1), (x, y), str(i) if i else None, lambda P, y=y: ss((y + band * .4 - P[:, 1]) / band)) for i, y in enumerate(ys)]


SOFT = {
    "h1:tail_l": along((575, 690), (545, 800), (500, 905), (460, 1010), band=80),
    "h1:tail_r": along((660, 690), (700, 800), (735, 920), (765, 1070), band=80),
    "h1:knot": [side("l", (580, 585), lambda P: ss((560 - P[:, 0]) / 110) * ss((P[:, 1] - 520) / 60)), side("r", (665, 585), lambda P: ss((P[:, 0] - 690) / 110) * ss((P[:, 1] - 520) / 60))],
    "h3:hat": [side("l", (330, 560), lambda P: ss((360 - P[:, 0]) / 300)), side("r", (880, 480), lambda P: ss((P[:, 0] - 860) / 300)), side("top", (600, 400), lambda P: ss((400 - P[:, 1]) / 320))],
    "h3:cord": [("1", (650, 800), None, lambda P: ss((P[:, 1] - 790) / 150)), ("2", (588, 970), "1", lambda P: ss((P[:, 1] - 930) / 90)), ("3", (588, 1080), "2", lambda P: ss((P[:, 1] - 1060) / 80))],
    "h4:boot": [("1", (760, 840), None, lambda P: ss((880 - P[:, 1]) / 230) * ss((P[:, 0] - 380) / 120)), ("2", (760, 560), "1", lambda P: ss((620 - P[:, 1]) / 240)),
                ("3", (760, 280), "2", lambda P: ss((340 - P[:, 1]) / 220)), side("toe", (430, 1165), lambda P: ss((500 - P[:, 0]) / 200) * ss((P[:, 1] - 880) / 90))],
    "w:hair": along((500, 620), (400, 740), (300, 850), (190, 960), band=130), "w_delilah:hair": along((775, 690), (800, 800), (810, 910), (815, 1060), band=110),
    "s:scarf": [("1", (215, 850), None, lambda P: ss((P[:, 1] - 830) / 120)), ("2", (230, 990), "1", lambda P: ss((P[:, 1] - 960) / 120)), ("3", (240, 1100), "2", lambda P: ss((P[:, 1] - 1090) / 110))],
    "s:chain": [("1", (1060, 430), None, lambda P: ss(1 - np.abs(P[:, 1] - 745) / 330)), ("2", (1150, 740), "1", lambda P: ss(1 - np.abs(P[:, 1] - 800) / 200) * .6)],
    "l1:glyph": up(900, 560), "l2:glyph": up(860, 480, x=330), "l2:leg": [("1", (850, 900), None, lambda P: ss(((P - [850, 900]) @ np.array([.707, .707]) + 80) / 180))],
    "l3:glyph": up(760, 430, x=590), "l3:rope": along((722, 938), (840, 1005), (950, 1065), (1060, 1100), (1240, 1160), band=100),
    "l4:glyph": [("1", (712, 430), None, lambda P: ss((P[:, 1] - 330) / 260)), ("2", (690, 760), "1", lambda P: ss((P[:, 1] - 660) / 260)), ("3", (560, 1000), "2", lambda P: ss((640 - P[:, 0]) / 240) * ss((P[:, 1] - 640) / 160))],
    "l5:zero": up(820, x=800), "l5:one": up(820, x=300),
    "l5:hat": [side("l", (620, 240), lambda P: ss((640 - P[:, 0]) / 190)), ("t1", (1050, 430), None, lambda P: ss((P[:, 1] - 400) / 130) * ss((P[:, 0] - 930) / 90)), ("t2", (1100, 540), "t1", lambda P: ss((P[:, 1] - 530) / 110) * ss((P[:, 0] - 930) / 90))],
}
# what shows its back when it turns over
FRONT = {"h2": ("star",), "w": ("medal", "gun", "hair", "head"), "w_delilah": ("medal", "gun", "hair", "head")}


# ------------------------------------------------------------ acts: {bone: dict(x,y,r,sx,sy,sh)}, 'whole', 'fire_a': age
def v(x=0., y=0., r=0., s=None, sh=0., k=None):
    sx, sy = s or (sq(k) if k is not None else (1, 1))
    return (x, y, r, sx, sy, sh)


def chain(name, f, t, n=3, lag=.045, grow_=1.15, first=1.):
    """every link does what the one before it did, a moment later and a little wider"""
    return {f"{name}.{i + 1}": v(r=f(max(0., t - lag * (i + 1))) * first * grow_ ** i) for i in range(n)}


def hang(t, a, b, h):
    """a leap that stays up: quick off the ground, slow over the top"""
    f = abs(2 * seg(t, a, b) - 1)
    return h * (1 - f ** 2.7)


def drum(t, *beats, amp=.1, d=.16):
    """squash on every beat, with a smaller stretch after"""
    return sum(amp * bell(t, b, b + d) - amp * .42 * bell(t, b + d, b + d * 2.1) for b in beats)


def win_h1(t):
    shots = {"gun_a": (.24, .86), "gun_b": (.52, 1.10)}
    al = sorted(shots["gun_a"] + shots["gun_b"])
    o = {}
    spread = bell(t, .0, .24) * 9 - 7 * bell(t, 1.24, 1.5) + ring(t, 1.5, 3, 5, 9)          # open like scissors, close with a clack at the end
    for g, (ang, sgn) in {"gun_a": (149, 1), "gun_b": (31, -1)}.items():
        k = sum(kick(t, s, .035, 6.5) for s in shots[g])
        other = sum(kick(t, s, .05, 8) for q, r in shots.items() if q != g for s in r)
        o[g] = v(-math.cos(math.radians(ang)) * 32 * k, -math.sin(math.radians(ang)) * 32 * k, -sgn * (21 * k - 3.5 * other) + sgn * spread)
    whip = lambda u: sum(ring(u, s, 25, 2.5, 3.6) for s in al) + 9 * bell(u, 0, .24)
    o |= chain("tail_l", whip, t) | chain("tail_r", lambda u: .85 * whip(u - .02) + 4 * math.sin(u * 9) * bell(u, .2, 1.6), t)
    flap = sum(ring(t, s + .02, 1, 4.6, 7) for s in al)
    o["knot.l"], o["knot.r"] = v(r=-20 * flap), v(r=20 * flap)
    o["knot"] = v(k=.07 * sum(kick(t, s, .04, 9) for s in al))
    jolt = sum(kick(t, s, .03, 9) for s in al)
    lean = sum((1 if s in shots["gun_a"] else -1) * kick(t, s, .05, 6) for s in al)
    z = 1 + .17 * ease(seg(t, 0, .2)) * (1 - ease(seg(t, 1.35, 1.65))) - .05 * bell(t, .0, .12)
    o["whole"] = v(x=3 * lean, y=-7 * jolt, r=-2.4 * lean, s=(z * (1 + .03 * jolt), z * (1 - .03 * jolt)))
    o["fire_a"] = [t - s for s in shots["gun_a"]]
    o["fire_b"] = [t - s for s in shots["gun_b"]]
    return o


def win_h2(t):
    o = {}
    if t < .2:
        f = ease(seg(t, 0, .2))
        st, turn = v(y=-9 * f, r=-9 * f, k=.13 * f), 1
    elif t < 1.05:
        f = seg(t, .2, 1.05)
        u = ease(f) * .55 + f * .45
        g = 1 + .46 * (1 - abs(2 * f - 1) ** 2.4)
        turn = math.cos(4 * math.pi * u)
        st = v(y=hang(t, .2, 1.05, 84), r=-9 * (1 - ease(seg(t, .2, .36))) + 15 * math.sin(2 * math.pi * f), s=(turn * g, g * (1 + .05 * bell(t, .2, .36))))
        o["_glint"] = .34 * math.exp(-((abs(turn) - .72) / .16) ** 2)        # the lamp slides over the metal as it comes round
    else:
        st, turn = v(r=ring(t, 1.05, 13, 3.6, 5), k=.24 * bell(t, 1.05, 1.2) - .09 * bell(t, 1.2, 1.38) + .04 * bell(t, 1.38, 1.5)), 1
    return o | {"star": st, "_turn": turn, "leather": v(r=ring(t, 1.06, -7, 4, 5) + 3 * bell(t, .0, .24), k=-.07 * bell(t, .18, .42) + .14 * bell(t, 1.05, 1.24) - .05 * bell(t, 1.24, 1.4)),
                "whole": v(y=-5 * bell(t, 1.05, 1.2), s=(1 + .11 * bell(t, .1, 1.5),) * 2)}


def win_h3(t):
    o = {}
    w = ease(seg(t, 0, .2))
    if t < .22:
        h = v(x=-10 * w, y=-13 * w, r=-9 * w, k=.18 * w)
    elif t < 1.08:
        f = seg(t, .22, 1.08)
        u = .45 * f + .55 * ease(f)
        z = 1 + .12 * math.sin(math.pi * f)
        st = .15 * bell(t, .22, .42) + .1 * bell(t, .9, 1.08)               # long as it leaves and as it comes down
        h = v(x=22 * math.sin(math.pi * 2 * f) * .5 - 10 * (1 - seg(t, .22, .34)), y=hang(t, .22, 1.08, 138) - 13 * (1 - seg(t, .22, .28)), r=-9 * (1 - seg(t, .22, .3)) - 360 * u, s=(z * (1 - st), z * (1 + st)))
    else:
        h = v(r=ring(t, 1.08, 13, 3, 4.6), k=.27 * bell(t, 1.08, 1.22) - .1 * bell(t, 1.22, 1.4) + .04 * bell(t, 1.4, 1.52))
    flap = 15 * w * (t < .22) - 24 * bell(t, .2, .5) + 17 * bell(t, .5, 1.0) - 30 * bell(t, 1.06, 1.26) + ring(t, 1.26, 9, 4.5, 6)
    o["hat.l"], o["hat.r"] = v(r=flap), v(r=-flap * .9)
    o["hat.top"] = v(r=ring(t, 1.1, -9, 3.6, 5) + 7 * bell(t, .2, .6), s=(1, 1 - .12 * bell(t, 1.08, 1.24) + .05 * bell(t, .3, .9)))
    trail = lambda u: 15 * bell(u, .0, .22) - 34 * bell(u, .2, .62) + 30 * bell(u, .6, 1.1) + ring(u, 1.1, 32, 2.4, 3.4)
    return {"hat": h, "cord": v(s=(1, 1 + .16 * bell(t, .2, .55) - .12 * bell(t, .8, 1.08)))} | o | chain("cord", trail, t, 3, .05, 1.1, .62)


def win_h4(t):
    taps = (.10, .34, .58)
    o = {}
    toe = sum(-26 * bell(t, a, a + .2) + 5 * bell(t, a + .19, a + .27) for a in taps)          # heel down, the sole slaps
    sway = lambda u: sum((1 if i % 2 else -1) * 5.5 * bell(u, a - .05, a + .26) for i, a in enumerate(taps))
    crouch = bell(t, .74, .9)
    air = .86 < t < 1.22
    y = hang(t, .86, 1.22, 104) if air else 0
    r = -18 * bell(t, .86, 1.2) + 5 * crouch
    k = .11 * crouch + .24 * bell(t, 1.22, 1.35) - .09 * bell(t, 1.35, 1.52) + .03 * bell(t, 1.52, 1.62)
    k += sum(.035 * bell(t, a + .2, a + .27) for a in taps) - .1 * bell(t, .86, 1.0)
    fold = lambda u: 8 * bell(u, .74, .92) - 12 * bell(u, .88, 1.16) + ring(u, 1.22, 13, 3.1, 4.4)
    bend = lambda u: sway(u) + fold(u)
    o |= {f"boot.{i + 1}": v(r=bend(max(0, t - .035 * i)) * (.8 + .25 * i)) for i in range(3)}
    o["boot.toe"] = v(r=toe + 22 * bell(t, .88, 1.2) - 14 * bell(t, 1.24, 1.42))
    spin = -1440 * eout(seg(t, .08, 1.55)) - 360 * ease(seg(t, .9, 1.5))
    return {"boot": v(0, y, r, k=k), "rowel": v(r=spin), "whole": v(s=(1 + .1 * bell(t, .0, 1.55),) * 2)} | o


def win_w(t, side_=1):
    shots = (.22, .52)
    k = sum(kick(t, s, .035, 7) for s in shots)
    wave = lambda u: -side_ * (-7 * bell(u, .02, .22) + sum(ring(u, s, 13, 2.4, 3.6) for s in shots) + 24 * bell(u, .84, 1.2) - 15 * bell(u, 1.12, 1.42) + ring(u, 1.38, 10, 3, 5))
    o = {"gun": v(y=-21 * k, r=-side_ * 11 * k), "head": v(y=-4 * k, r=side_ * 6 * k - side_ * 4 * bell(t, .03, .22) + side_ * 3 * bell(t, .6, .84), k=.02 * k)}
    o["hair"] = v(r=wave(t) * .35)
    o |= chain("hair", wave, t, 3, .05, 1.1, .8)
    turn = 1.
    if t < .84:
        z = (1 + .1 * ease(seg(t, 0, .2)) - .04 * bell(t, .0, .14))
        c = ease(seg(t, .7, .84))
        p = sq(.11 * c)
        z = 1 + (z - 1) * (1 - c)
        o["whole"] = v(y=-8 * k - 8 * c, r=side_ * 1.8 * k, s=(z * p[0], z * p[1]))
    elif t < 1.36:
        f = seg(t, .84, 1.36)
        g = 1 + .28 * math.sin(math.pi * f)
        turn = math.cos(2 * math.pi * (.5 * f + .5 * ease(f)))
        o["whole"] = v(y=hang(t, .84, 1.36, 98), r=7 * side_ * math.sin(2 * math.pi * f), s=(turn * g, g * (1 + .07 * bell(t, .84, 1.0))))
        o["_glint"] = .26 * math.exp(-((abs(turn) - .7) / .17) ** 2)
    else:
        o["whole"] = v(r=ring(t, 1.36, 7, 3.8, 7), k=.19 * bell(t, 1.36, 1.48) - .06 * bell(t, 1.48, 1.6))
    o["_turn"] = turn
    o["fire_a"] = [t - s for s in shots]
    return o


def lid(c):
    """0 = open as drawn, 1 = shut over the dial (it passes edge-on on the way)"""
    f = math.cos(math.pi * clamp(c, -.12, 1.0)) if c > 0 else 1 + .12 * -c
    sy = f if f >= 0 else f * 1.66
    return v(x=(59 if f < 0 else 0) * .3 * ease(-f), s=(1 + .1 * ease(c), sy if abs(sy) > .02 else .02), sh=-11 * ease(c) * (f < 0))


def win_s(t):
    shut = ease(seg(t, .02, .13)) * (1 - eout(seg(t, .17, .31)))             # clap, and it springs open again
    bounce = -ring(t, .31, 1.0, 5.5, 8) * .5
    f = ease(seg(t, .16, 1.0))
    buzz = bell(t, 1.0, 1.5)
    sh = buzz * math.sin(t * 2 * math.pi * 15)
    sw = 17 * math.sin(2 * math.pi * (t - .1) / .72) * bell(t, .12, 1.0)
    pop = hang(t, .17, .5, 30)
    chatter = .13 * buzz * abs(math.sin(t * 2 * math.pi * 7.5))
    wave = lambda u: -17 * math.sin(2 * math.pi * (u - .1) / .72) * bell(u, .1, 1.1) + 13 * bell(u, 1.0, 1.55) * math.sin(u * 17)
    return {"minute": v(r=-1080 * f), "hour": v(r=-360 * f), "lid": lid(shut if shut > .001 else (bounce if t < .9 else 0) + chatter),
            "watch": v(x=4 * sh, r=sw + 7 * sh, y=pop - 8 * bell(t, .02, .17) + 16 * bell(t, 1.0, 1.2), k=.09 * bell(t, .03, .19) - .07 * bell(t, .18, .34) + .09 * bell(t, .5, .64) - .05 * bell(t, 1.0, 1.12)),
            "chain.1": v(x=14 * math.sin(2 * math.pi * (t - .15) / .46) * bell(t, .1, 1.6)), "chain.2": v(x=11 * math.sin(2 * math.pi * (t - .24) / .46) * bell(t, .15, 1.65)),
            "whole": v(s=(1 + .16 * bell(t, .1, 1.6) + .05 * bell(t, .98, 1.16),) * 2)} | chain("scarf", wave, t, 3, .05, 1.1, .8)


def foot(w, r):
    """turn a letter about its left (r<0: leans left) or right foot instead of the middle of its base"""
    th = math.radians(r)
    px = (w if r < 0 else -w)          # clockwise -> stands on the right foot
    return px - px * math.cos(th), -px * math.sin(th)


def win_a(t):
    steps = (.06, .30, .54)
    lean = lambda u: sum((1 if i % 2 else -1) * bell(u, a, a + .24) for i, a in enumerate(steps))
    r = 17 * lean(t)
    x, y = foot(125, r)
    late = lambda u: -13 * lean(u - .05)                                       # shoulders follow the hips
    crouch = bell(t, .76, .92)
    k = .15 * crouch + sum(.05 * bell(t, a + .2, a + .29) for a in steps)
    o = {"glyph.1": v(r=late(t)), "glyph.2": v(r=late(t - .04) * .9 + ring(t, 1.3, 7, 3.6, 5))}
    if .9 < t < 1.3:
        f = seg(t, .9, 1.3)
        turn = math.cos(2 * math.pi * (.4 * f + .6 * ease(f)))
        return {"glyph": v(y=hang(t, .9, 1.3, 112), s=(turn, 1.1 + .06 * bell(t, .9, 1.02)))} | o
    k += .25 * bell(t, 1.3, 1.44) - .09 * bell(t, 1.44, 1.58)
    return {"glyph": v(x, y, r, k=k)} | o


def win_k(t):
    a, b = bell(t, .16, .46), bell(t, .56, 1.0)
    wind = bell(t, .0, .18) + bell(t, .44, .6)
    lean = 9 * (a + b) - 6 * wind
    knee = 34 * wind - 30 * (bell(t, .2, .4) + 1.2 * bell(t, .62, .92)) + ring(t, 1.0, 10, 4, 6)     # bent first, then it snaps straight and past
    y = hang(t, .6, .96, 60)
    spine = lambda u: 9 * (bell(u, .14, .46) + bell(u, .54, 1.0)) - 6 * bell(u, .0, .18) + ring(u, .99, -8, 3.4, 5)
    return {"glyph": v(y=y, r=lean, k=.13 * bell(t, .0, .16) + .1 * bell(t, .46, .58) + .23 * bell(t, .98, 1.12) - .08 * bell(t, 1.12, 1.3)),
            "glyph.1": v(r=spine(t - .03) * .7), "glyph.2": v(r=spine(t - .07) * .9),
            "leg": v(r=40 * a ** .6 + 66 * b ** .6 - 12 * wind + ring(t, 1.0, 8, 4, 7)), "leg.1": v(r=-knee)}


def win_q(t):
    f = ease(seg(t, .62, 1.2)) * .6 + seg(t, .62, 1.2) * .4
    crack = lambda u: 46 * math.sin(2 * math.pi * seg(u, .05, .58) * 1.6) * bell(u, .03, .66) + 30 * bell(u, .6, 1.2) + ring(u, 1.2, 34, 2.8, 4)
    k = .16 * bell(t, .48, .64) + .22 * bell(t, 1.2, 1.34) - .07 * bell(t, 1.34, 1.48) - .08 * bell(t, .62, .8)
    sway = lambda u: -8 * math.sin(2 * math.pi * seg(u, .05, .58) * 1.6) * bell(u, .03, .6) + ring(u, 1.2, 7, 3.4, 5)
    o = {"rope": v(r=crack(t) * .5)} | {f"rope.{i + 1}": v(r=crack(max(0, t - .038 * (i + 1))) * (.42 + .16 * i)) for i in range(4)}
    return {"glyph": v(y=hang(t, .62, 1.2, 78) - 160 * k, r=-360 * f + ring(t, 1.2, 8, 3.4, 6), k=k), "glyph.1": v(r=sway(t)), "glyph.2": v(r=sway(t - .04))} | o


def win_j(t):
    sw = lambda u: 58 * math.sin(2 * math.pi * (u - .02) / .74) * bell(u, 0, 1.7) ** .6 * math.exp(-max(0, u - .7) * 1.1) if u > 0 else 0.
    r = sw(t)
    o = {f"glyph.{i + 1}": v(r=(sw(t - .05 * (i + 1)) - sw(t - .05 * i)) * .85) for i in range(3)}    # the tail is still going the other way
    return {"glyph": v(r=r, s=(1 - .03 * bell(t, .1, .9), 1 + .08 * bell(t, .1, .9))), "hook": v(r=-r * .07), "whole": v(s=(1 + .09 * bell(t, .0, 1.5),) * 2)} | o


def win_10(t):
    f = seg(t, .16, .96)
    hat = (v(x=12 * math.sin(math.pi * f), y=hang(t, .16, .96, 124), r=-360 * (.4 * f + .6 * ease(f)), s=(1 - .1 * bell(t, .16, .36), 1 + .12 * bell(t, .16, .36))) if .16 < t < .96
           else v(y=-9 * bell(t, .02, .18), r=ring(t, .96, 12, 3.4, 5), k=.16 * bell(t, .02, .18) + .26 * bell(t, .96, 1.08) - .09 * bell(t, 1.08, 1.22)))
    bump = bell(t, 1.14, 1.3)
    tail = lambda u: -30 * bell(u, .16, .55) + 34 * bell(u, .5, 1.0) + ring(u, .98, 26, 2.8, 4)
    nod = lambda u: 6 * bell(u, .0, .2) - 5 * bell(u, .2, .5) + ring(u, .97, 7, 3.4, 5) - 7 * bell(u, 1.14, 1.34)
    return {"hat": hat, "hat.l": v(r=22 * bell(t, .18, .5) - 16 * bell(t, .5, .94) + ring(t, .97, 16, 4, 6)), "hat.t1": v(r=tail(t - .03)), "hat.t2": v(r=tail(t - .09) * 1.15),
            "zero": v(x=-9 * bump, r=3.5 * bump, k=.11 * bell(t, .02, .18) - .05 * bell(t, .18, .34) + .14 * bell(t, .96, 1.1) - .05 * bell(t, 1.1, 1.24)), "zero.1": v(r=nod(t)),
            "one": v(y=hang(t, .5, .82, 50) + hang(t, 1.14, 1.4, 26), r=9 * bell(t, .5, .82) + 8 * bump, k=.1 * bell(t, .4, .5) + .18 * bell(t, .82, .93) + .12 * bell(t, 1.4, 1.5)),
            "one.1": v(r=-9 * bell(t, .42, .66) + ring(t, .82, 11, 3.8, 6) + 8 * bell(t, 1.16, 1.4)), "rowel": v(r=-1080 * eout(seg(t, .1, 1.5)))}


WIN = {"h1": win_h1, "h2": win_h2, "h3": win_h3, "h4": win_h4, "w": win_w, "w_delilah": lambda t: win_w(t, -1), "s": win_s, "l1": win_a, "l2": win_k,
       "l3": win_q, "l4": win_j, "l5": win_10}
# landing: the card's own weight (squash, hop, tilt) + what hangs on it arrives late
LAND = {"h1": (.18, 24, -7), "h2": (.14, 18, 9), "h3": (.2, 50, 14), "h4": (.16, 40, -10), "w": (.17, 30, 8), "w_delilah": (.17, 30, -8), "s": (.14, 16, 11),
        "l1": (.18, 34, -10), "l2": (.18, 36, 9), "l3": (.17, 32, -14), "l4": (.11, 0, 0), "l5": (.18, 28, 6)}


def land(n, t):
    k, h, tilt = LAND[n]
    w = v(y=hang(t, .13, .40, h) + hop(t, .40, .54, h * .18), r=tilt * bell(t, .13, .42) - tilt * .35 * bell(t, .42, .6),
          k=k * bell(t, 0, .15) - .07 * bell(t, .14, .28) + k * .7 * bell(t, .39, .52))
    still = 1 - ease(seg(t, .5, .7))
    wave = lambda u: ring(u, .05, 1, 2.7, 4.2) * still
    bend = lambda a, name, m, lag=.05: {f"{name}.{i + 1}": v(r=a * wave(max(0, t - lag * (i + 1))) * 1.12 ** i) for i in range(m)}
    o = {"whole": w}
    o.update({
        "h1": {"gun_a": v(r=-9 * bell(t, .1, .42) + 6 * bell(t, 0, .12)), "gun_b": v(r=9 * bell(t, .1, .42) - 6 * bell(t, 0, .12)), "knot.l": v(r=-18 * wave(t)), "knot.r": v(r=18 * wave(t))} | bend(24, "tail_l", 3) | bend(27, "tail_r", 3),
        "h2": {"star": v(y=26 * bell(t, .1, .42), r=-24 * bell(t, .1, .42), k=.12 * bell(t, .42, .54)), "leather": v(k=.06 * bell(t, .42, .56))},
        "h3": {"hat.l": v(r=-26 * bell(t, .0, .16) + 20 * bell(t, .14, .4) - 14 * bell(t, .4, .56)), "hat.r": v(r=24 * bell(t, .0, .16) - 18 * bell(t, .14, .4) + 13 * bell(t, .4, .56)), "hat.top": v(s=(1, 1 - .1 * bell(t, .0, .16)))} | bend(26, "cord", 3),
        "h4": {"rowel": v(r=-360 * eout(seg(t, .05, .68))), "boot.toe": v(r=-20 * bell(t, .14, .4))} | bend(13, "boot", 3, .035),
        "w": {"head": v(r=5 * wave(t)), "gun": v(r=-8 * wave(t))} | bend(17, "hair", 3),
        "w_delilah": {"head": v(r=-5 * wave(t)), "gun": v(r=8 * wave(t))} | bend(-18, "hair", 3),
        "s": {"lid": lid(.42 * bell(t, .0, .2) + .16 * bell(t, .38, .54)), "minute": v(r=34 * wave(t)), "chain.1": v(x=15 * wave(t))} | bend(25, "scarf", 3),
        "l1": bend(13, "glyph", 2, .035), "l2": {"leg": v(r=28 * bell(t, .12, .44)), "leg.1": v(r=-26 * bell(t, .08, .3) + 14 * bell(t, .3, .5))} | bend(-10, "glyph", 2, .035),
        "l3": {"rope": v(r=18 * wave(t))} | bend(20, "rope", 4, .035) | bend(-8, "glyph", 2, .035),
        "l4": {"glyph": v(r=30 * wave(t))} | bend(15, "glyph", 3, .05),
        "l5": {"hat": v(y=42 * bell(t, .11, .42), r=-19 * bell(t, .11, .42), k=.14 * bell(t, .42, .54)), "hat.l": v(r=20 * wave(t)), "hat.t1": v(r=26 * wave(t)), "hat.t2": v(r=30 * wave(max(0, t - .05))), "rowel": v(r=-360 * eout(seg(t, .05, .68))),
               "one.1": v(r=11 * wave(t)), "zero.1": v(r=-7 * wave(t))},
    }.get(n, {}))
    return o


def idle(n, t, d=2.4):
    """one small thing it does when nobody is playing: a wind-up, the act, a settle"""
    e = math.sin(math.pi * clamp(t / d)) ** 2
    w = 2 * math.pi * t / d
    s2 = math.sin(w * 2) * e
    flow = lambda a, name, m, hz=2, lag=.09: {f"{name}.{i + 1}": v(r=a * math.sin(w * hz - lag * hz * (i + 1) * 2.6) * e * 1.15 ** i) for i in range(m)}
    taps = bell(t, .5, .75) + bell(t, .95, 1.2) + bell(t, 1.4, 1.65)
    return {
        "h1": {"gun_a": v(r=6 * s2), "gun_b": v(r=-6 * s2), "knot.l": v(r=-9 * s2), "knot.r": v(r=9 * s2)} | flow(11, "tail_l", 3) | flow(12, "tail_r", 3),
        "h2": {"star": v(y=12 * bell(t, .5, 1.7), r=14 * math.sin(w * 2) * e, k=.06 * bell(t, .3, .6) + .09 * bell(t, 1.7, 1.9)), "leather": v(r=-3 * s2)},
        "h3": {"hat": v(y=11 * bell(t, .5, 1.5) , r=-12 * bell(t, .45, 1.55), k=.07 * bell(t, .25, .55) + .08 * bell(t, 1.5, 1.7)), "hat.l": v(r=9 * s2), "hat.r": v(r=-8 * s2)} | flow(-13, "cord", 3),     # tips itself: howdy
        "h4": {"boot.toe": v(r=-22 * taps), "rowel": v(r=-360 * ease(seg(t, .4, 2.1)))} | flow(3.6, "boot", 3),
        "w": {"head": v(r=4 * s2), "gun": v(r=-9 * bell(t, .6, 1.5), y=5 * bell(t, .6, 1.5))} | flow(8, "hair", 3),
        "w_delilah": {"head": v(r=-4 * s2), "gun": v(r=7 * bell(t, .6, 1.5), y=5 * bell(t, .6, 1.5))} | flow(-8, "hair", 3),
        "s": {"lid": lid(ease(seg(t, .35, .8)) * (1 - ease(seg(t, 1.15, 1.45))) + .1 * bell(t, 1.45, 1.65)), "minute": v(r=-360 * ease(seg(t, .5, 2.0))), "hour": v(r=-30 * bell(t, .3, 2.1)), "chain.1": v(x=6 * s2),
              "watch": v(r=5 * s2, k=.04 * bell(t, .74, .92))} | flow(9, "scarf", 3),
        "l1": {"glyph": v(*foot(125, 7 * s2), 7 * s2)} | flow(-5, "glyph", 2),
        "l2": {"leg": v(r=17 * (bell(t, .5, .85) + bell(t, 1.1, 1.45))), "leg.1": v(r=-22 * (bell(t, .42, .7) + bell(t, 1.02, 1.3)) + 10 * (bell(t, .66, .9) + bell(t, 1.26, 1.5)))} | flow(3, "glyph", 2),
        "l3": {"rope": v(r=9 * math.sin(w * 3) * e)} | flow(13, "rope", 4, 3, .05) | flow(2.5, "glyph", 2),
        "l4": {"glyph": v(r=14 * s2)} | flow(-6, "glyph", 3),
        "l5": {"hat": v(y=20 * bell(t, .5, 1.3), r=-14 * bell(t, .5, 1.3), k=.08 * bell(t, .3, .55) + .09 * bell(t, 1.3, 1.5)), "hat.t1": v(r=12 * s2), "hat.t2": v(r=14 * math.sin(w * 2 - .6) * e), "one.1": v(r=-4 * s2), "rowel": v(r=-180 * ease(seg(t, .6, 2.0)) * 2)},
    }[n]


def loop(n, t, d=1.6):
    up_ = (1 - math.cos(2 * math.pi * t / d)) / 2
    o = dict(idle(n, t / d * 2.4))
    o["whole"] = v(y=7 * up_, s=(1 + .07 * up_,) * 2)
    return o


def tease(n, t, d=1.5):
    e = math.sin(math.pi * clamp(t / d))
    o = dict(idle(n, t / d * 2.4))
    if n == "s":
        o["lid"] = lid(.14 * e * abs(math.sin(t * 2 * math.pi * 4)))          # waiting for the next one: it cannot keep its lid still
    o["whole"] = v(y=4 * e, r=4 * math.sin(t * 2 * math.pi * 6) * e, s=(1 + .06 * e,) * 2)
    return o


ANIMS = {"win": (lambda n, t: WIN[n](t), 1.7), "land": (land, .7), "idle": (idle, 2.4), "win_loop": (loop, 1.6), "tease": (tease, 1.5)}


# ------------------------------------------------------------ rig
def r4(x): return round(float(x), 3)


def pack(items):
    W = 768
    x = y = shelf = PAD
    pos = {}
    for n, im in sorted(items.items(), key=lambda kv: -kv[1].height):
        if x + im.width + PAD > W:
            x, y, shelf = PAD, y + shelf + PAD, 0
        pos[n] = (x, y, im.width, im.height)
        x += im.width + PAD
        shelf = max(shelf, im.height)
    page = Image.new("RGBA", (max(p[0] + p[2] for p in pos.values()) + PAD, y + shelf + PAD), (0, 0, 0, 0))
    for n, im in items.items():
        page.paste(im, pos[n][:2])
    return page, pos


def soft_mesh(im, corner, bones, src_of, step=26):
    """a grid over the picture, every point shared between the part's own bone (the first) and its chain"""
    a = np.asarray(im)[..., 3]
    H, W = a.shape
    nx, ny = max(1, round(W / step)), max(1, round(H / step))
    xs, ys = np.linspace(0, W, nx + 1), np.linspace(0, H, ny + 1)
    use, tri, pts = {}, [], []

    def idx(i, j):
        if (i, j) not in use:
            use[i, j] = len(pts)
            pts.append((xs[i], ys[j]))
        return use[i, j]
    for j in range(ny):
        for i in range(nx):
            if a[max(0, int(ys[j]) - 1): int(math.ceil(ys[j + 1])) + 1, max(0, int(xs[i]) - 1): int(math.ceil(xs[i + 1])) + 1].max() > 6:
                q = [idx(i, j), idx(i + 1, j), idx(i + 1, j + 1), idx(i, j + 1)]
                tri += [q[0], q[1], q[2], q[0], q[2], q[3]]
    pts = np.array(pts)
    P = pts + np.array(corner)
    left, ws = np.ones(len(P)), []
    for _, _, wf in bones[:0:-1]:                # the tip of the chain first: each link takes its share of what is left
        w = np.clip(wf(src_of(P)), 0, 1) * left
        left = left - w
        ws.append(w)
    ws = [left] + ws[::-1]
    out = []
    for i, p in enumerate(P):
        e = [(b, p[0] - c[0], c[1] - p[1], w[i]) for (b, c, _), w in zip(bones, ws) if w[i] > .004]
        tot = sum(q[3] for q in e)
        out += [len(e)] + [z for b, x, y, w in e for z in (b, r4(x), r4(y), r4(w / tot))]
    return {"type": "mesh", "uvs": [r4(z) for p in pts for z in (p[0] / W, p[1] / H)], "triangles": tri, "vertices": out, "hull": 4, "width": W, "height": H}


DIAL = .84      # the watch face is seen a little from above


def build(n, preview):
    parts = CUT[n]()
    flat = Image.new("RGBA", (FULL, FULL), (0, 0, 0, 0))
    for _, a, _, _ in parts:
        flat.alpha_composite(Image.fromarray(a))
    al = np.asarray(flat)[..., 3] > 16
    ys, xs = np.where(al)
    x0, y0, x1, y1 = xs.min(), ys.min(), xs.max() + 1, ys.max() + 1
    k = S * FILL.get(n, .97) / max(x1 - x0, y1 - y0)
    ox, oy = S / 2 - (x0 + x1) / 2 * k, S / 2 - (y0 + y1) / 2 * k
    def sp(p): return p[0] * k + ox, p[1] * k + oy                      # source px -> still px
    imgs, info = {}, {}
    still = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    for name, a, piv, par in parts:
        im = Image.fromarray(a)
        b = im.getbbox()
        b = (max(0, b[0] - 4), max(0, b[1] - 4), min(FULL, b[2] + 4), min(FULL, b[3] + 4))
        # resample on the still's own pixel grid
        L, T = math.floor(b[0] * k + ox), math.floor(b[1] * k + oy)
        R, B = math.ceil(b[2] * k + ox), math.ceil(b[3] * k + oy)
        box = ((L - ox) / k, (T - oy) / k, (R - ox) / k, (B - oy) / k)
        pad = 40
        big_ = Image.new("RGBA", (FULL + 2 * pad, FULL + 2 * pad), (0, 0, 0, 0))
        big_.paste(im, (pad, pad))
        c = big_.convert("RGBa").resize((R - L, B - T), Image.LANCZOS, box=tuple(q + pad for q in box)).convert("RGBA")
        imgs[name] = c
        info[name] = (L, T, R, B, sp(piv), par)
        tmp = Image.new("RGBA", (S + 200, S + 200), (0, 0, 0, 0))
        tmp.paste(c, (L + 100, T + 100))
        still.alpha_composite(tmp.crop((100, 100, 100 + S, 100 + S)))
    save(still, f"symbols/{n}.webp", 93)
    fires = FIRE.get(n, [])
    if fires:
        sh = Image.open(SPR / "fx/muzzle.webp").convert("RGBA")
        for i, c in enumerate((2, 3, 4, 6, 8)):
            f = sh.crop((c % 4 * 256, c // 4 * 256, c % 4 * 256 + 256, c // 4 * 256 + 256))
            imgs[f"fire{i}"] = resize(f.crop((10, 18, 250, 218)), 130, 108)
    page, pos = pack(imgs)
    out = RIGS / n
    out.mkdir(parents=True, exist_ok=True)
    page.save(out / f"{n}.png")
    (out / f"{n}.atlas").write_text("\n".join([f"{n}.png", f"size:{page.width},{page.height}", "filter:Linear,Linear", "pma:false"] + [q for m, p in pos.items() for q in (m, "bounds:%d,%d,%d,%d" % p)]) + "\n", encoding="utf-8", newline="\n")

    cy = S / 2 if n[0] in "wsh" and n not in ("h3", "h4", "s") else S * .94
    if n in ("s", "l4"):
        cy = S * .2 if n == "s" else S * .1
    bones = [{"name": "root"}, {"name": "pivot", "parent": "root", "y": r4(S / 2 - cy)}, {"name": "art", "parent": "pivot", "y": r4(cy - S / 2)}]
    at = {"art": (S / 2, S / 2)}
    todo = list(info)
    if n == "s":
        at["dial"] = info["minute"][4]
    def add(name):
        if any(b["name"] == name for b in bones):
            return
        L, T, R, B, p, par = info[name]
        par = par or "art"
        if par == "dial":
            add("watch")
            if not any(b["name"] == "dial" for b in bones):
                q, d = at["watch"], at["dial"]
                bones.append({"name": "dial", "parent": "watch", "x": r4(d[0] - q[0]), "y": r4(q[1] - d[1]), "scaleY": DIAL})
        elif par != "art":
            add(par)
        q = at[par]
        at[name] = p
        bones.append({"name": name, "parent": par, "x": r4(p[0] - q[0]), "y": r4(q[1] - p[1])})
    for name in todo:
        add(name)
    soft = {}
    for name in todo:
        soft[name] = []
        for bn, (px, py), par, wf in SOFT.get(f"{n}:{name}", []):
            full_, up = f"{name}.{bn}", f"{name}.{par}" if par else name
            q, p = at[up], sp((px, py))
            at[full_] = p
            bones.append({"name": full_, "parent": up, "x": r4(p[0] - q[0]), "y": r4(q[1] - p[1])})
            soft[name].append((full_, wf))
    if "lid" in info:
        next(b for b in bones if b["name"] == "lid")["rotation"] = LEAN
    slots, skin = [], {}
    flashes = []
    num = {b["name"]: i for i, b in enumerate(bones)}
    for name in todo:
        L, T, R, B, p, par = info[name]
        sy = 1 / DIAL if par == "dial" else 1
        if soft[name]:
            att = soft_mesh(imgs[name], (L, T), [(num[name], at[name], None)] + [(num[b], at[b], wf) for b, wf in soft[name]], lambda P: (P - [ox, oy]) / k)
        else:
            x, y = (L + R) / 2 - p[0], (p[1] - (T + B) / 2) * sy
            att = {"width": R - L, "height": r4((B - T) * sy), "x": r4(x), "y": r4(y)}
            if name == "lid":
                c_, s_ = math.cos(math.radians(LEAN)), math.sin(math.radians(LEAN))
                att.update(x=r4(x * c_ + y * s_), y=r4(-x * s_ + y * c_), rotation=-LEAN)
        slots.append({"name": name, "bone": name, "attachment": name} | ({"color": "ffffff00"} if name.endswith("_back") else {}))
        skin[name] = {name: att}
        if name.endswith("_back"):
            continue
        flashes.append({"name": name + "_lit", "bone": name, "color": "ffe2b000", "attachment": name, "blend": "additive"})
        skin[name + "_lit"] = {name: dict(att)}
    slots += flashes
    for fb, par, fx, fy, ang in fires:
        q, p = at[par], sp((fx, fy))
        bones.append({"name": fb, "parent": par, "x": r4(p[0] - q[0]), "y": r4(q[1] - p[1]), "rotation": ang - 180})
        for i in range(5):
            slots.append({"name": f"{fb}_{i}", "bone": fb, "color": "ffffff00", "attachment": f"fire{i}"})
            w, h = (156, 130) if i < 3 else (176, 147)
            skin[f"{fb}_{i}"] = {f"fire{i}": {"width": w, "height": h, "x": r4(-w / 2 + w * .085), "y": 0}}
    anims = {}
    for an, (fn, dur) in ANIMS.items():
        N = round(dur * FPS)
        ch = {b: {"rotate": [], "translate": [], "scale": [], "shear": []} for b in ["pivot"] + [q for q in todo if not q.endswith("_back")] + [b for q in soft.values() for b, _ in q]}
        sl = {s["name"]: [] for s in slots if s.get("color") or s["name"] + "_back" in info or s["name"] in FRONT.get(n, ())}
        for fi in range(N + 1):
            t = fi / FPS
            tt = round(t, 4)
            act = fn(n, min(t, dur))
            home = 1 - ease(seg(t, dur - .14, dur)) if an in ("win", "land") else (0 if fi in (0, N) else 1)
            for b, c in ch.items():
                x, y, r, sx, sy, sh = act.get("whole" if b == "pivot" else b, v())
                if an == "win":
                    full = round(r / 360) * 360 if abs(r) > 180 else 0
                    r = full + (r - full) * home
                elif fi == N and abs(r) > 180:
                    r = round(r / 360) * 360
                else:
                    r *= home
                x, y, sh, sx, sy = x * home, y * home, sh * home, 1 + (sx - 1) * home, 1 + (sy - 1) * home
                c["rotate"].append((tt, r)); c["translate"].append((tt, x, y)); c["scale"].append((tt, sx, sy)); c["shear"].append((tt, 0, sh))
            if abs(turn := act.get("_turn", 1.)) < .07:            # never thinner than the metal itself
                who_ = "star" if n == "h2" else "whole"
                x, y, r, sx, sy, sh = act[who_]
                act[who_] = (x, y, r, math.copysign(.07, turn) * sy, sy, sh)
            over = set(act) - set(ch) - {"whole", "fire_a", "fire_b", "_turn", "_glint"}
            if over:
                raise SystemExit(f"{n} {an}: no bone {over}")
            turn = act.get("_turn", 1.)               # cos of a flip: below zero you see the back, and the light leaves it edge-on
            glint = act.get("_glint", 0.)
            lit = .20 * bell(t, .06, .42) if an == "win" else .12 * bell(t, .02, .26) if an == "land" else 0
            for s in sl:
                if s in FRONT.get(n, ()) or s.endswith("_back"):
                    shade = round(255 * (.5 + .5 * min(1, abs(turn) * 1.35)))
                    sl[s].append((tt, "%02x%02x%02x%s" % (shade, shade, shade, "ff" if (turn < 0) == s.endswith("_back") else "00")))
                elif s.endswith("_lit"):
                    on = s[:-4] not in FRONT.get(n, ()) or turn >= 0
                    sl[s].append((tt, "ffe2b0%02x" % round(on * clamp(glint * (s[:-4] in FRONT.get(n, ())) + lit * (.4 if s[:-4] in ("head", "hair", "gun", "watch") else 1)) * 255)))
                else:
                    fb, i = s.rsplit("_", 1)
                    i = int(i)
                    a = 0.
                    if an == "win":
                        for age in act.get(fb, []):
                            a0, a1 = ((0, .034), (.034, .067), (.067, .11), (.11, .18), (.18, .42))[i]
                            if a0 <= age < a1 - 1e-6:
                                a = 1 if i < 4 else 1 - (age - a0) / (a1 - a0)
                    sl[s].append((tt, "ffffff%02x" % round(a * 255)))
        def thin(rows, rest, eps):
            """drop keys a straight line already gives"""
            if all(all(abs(q - r) < eps for q, r in zip(row[1:], rest)) for row in rows):
                return None
            keep = [rows[0]]
            i = 0
            while i < len(rows) - 1:
                j = i + 1
                while j + 1 < len(rows) and j - i < 12:
                    a, b = rows[i], rows[j + 1]
                    if all(all(abs(a[c] + (b[c] - a[c]) * (rows[m][0] - a[0]) / (b[0] - a[0]) - rows[m][c]) < eps for c in range(1, len(a))) for m in range(i + 1, j + 1)):
                        j += 1
                    else:
                        break
                keep.append(rows[j])
                i = j
            return keep
        bo = {}
        for b, c in ch.items():
            d = {}
            for kind, rest, eps in (("rotate", (0,), .12 if "." not in b else .25), ("translate", (0, 0), .12), ("scale", (1, 1), .0012), ("shear", (0, 0), .12)):
                th = thin(c[kind], rest, eps)
                if th:
                    d[kind] = [({"time": q[0], "value": r4(q[1])} if kind == "rotate" else {"time": q[0], "x": r4(q[1]), "y": r4(q[2])}) for q in th]
            if d:
                bo[b] = d
        so = {}
        for s, rows in sl.items():
            rest = next(q for q in slots if q["name"] == s).get("color", "ffffffff")
            if any(q[1] != rest and (q[1][6:] != "00" or rest[6:] != "00") for q in rows):
                step = s in FRONT.get(n, ()) or s.endswith("_back")
                keep = [q for i, q in enumerate(rows) if i in (0, len(rows) - 1) or q[1] != rows[i - 1][1] or q[1] != rows[i + 1][1]]
                so[s] = {"rgba": [{"time": q[0], "color": q[1]} | ({"curve": "stepped"} if step else {}) for q in keep]}
        if "pivot" not in bo or not any(q[-1]["time"] >= round(dur, 4) - .001 for q in bo["pivot"].values()):
            bo.setdefault("pivot", {})["translate"] = [{"time": 0, "x": 0, "y": 0}, {"time": round(dur, 4), "x": 0, "y": 0}]
        anims[an] = {"bones": bo, "slots": so}
    doc = {"skeleton": {"hash": n, "spine": "4.2.74", "x": -S / 2, "y": -S / 2, "width": S, "height": S, "fps": FPS},
           "bones": bones, "slots": slots, "skins": [{"name": "default", "attachments": skin}], "animations": anims}
    (out / f"{n}.json").write_text(json.dumps(doc, separators=(",", ":")), encoding="utf-8")
    print(f"{n}: {todo} page {page.width}x{page.height}, {(out / f'{n}.json').stat().st_size // 1024} KB")
    if preview:
        sheet(n, doc, imgs)


# ------------------------------------------------------------ contact sheet (same transforms, composited with PIL)
def samp(tl, t):
    if not tl:
        return None
    ks = [q for q in tl[0] if q != "time"]
    for a, b in zip(tl, tl[1:]):
        if t <= b["time"]:
            f = (t - a["time"]) / max(1e-6, b["time"] - a["time"])
            return [a[q] + (b[q] - a[q]) * f for q in ks]
    return [tl[-1][q] for q in ks]


def frame(doc, imgs, an, t, C=560):
    A = doc["animations"][an]
    W = {}
    for b in doc["bones"]:
        tl = A["bones"].get(b["name"], {})
        r = (samp(tl.get("rotate"), t) or [0])[0] + b.get("rotation", 0)
        tx, ty = samp(tl.get("translate"), t) or (0, 0)
        sx, sy = samp(tl.get("scale"), t) or (1, 1)
        sh = (samp(tl.get("shear"), t) or (0, 0))[1]
        sy *= b.get("scaleY", 1)
        a, c = math.radians(r), math.radians(r + 90 + sh)
        M = np.array([[math.cos(a) * sx, math.cos(c) * sy, b.get("x", 0) + tx], [math.sin(a) * sx, math.sin(c) * sy, b.get("y", 0) + ty], [0, 0, 1]])
        W[b["name"]] = W[b["parent"]] @ M if "parent" in b else M
    cv = np.zeros((C, C, 3), np.float32) + np.array([.30, .20, .16], np.float32)
    for s in doc["slots"]:
        col = s.get("color", "ffffffff")
        tl = A["slots"].get(s["name"], {}).get("rgba")
        if tl:
            col = [q for q in tl if q["time"] <= t + 1e-4][-1]["color"]
        al = int(col[6:], 16) / 255
        if al < .01:
            continue
        att = doc["skins"][0]["attachments"][s["name"]][s["attachment"]]
        im = imgs[s["attachment"]]
        tint = np.array([int(col[i:i + 2], 16) / 255 for i in (0, 2, 4)], np.float32)
        V0 = np.array([[1, 0, C / 2], [0, -1, C * .58], [0, 0, 1]])
        if att.get("type") == "mesh":
            vs, i, dst = att["vertices"], 0, []
            while i < len(vs):
                q = np.zeros(3)
                for j in range(vs[i]):
                    b, x, y, w = vs[i + 1 + j * 4: i + 5 + j * 4]
                    q += W[doc["bones"][b]["name"]] @ np.array([x, y, 1]) * w
                dst.append((V0 @ q)[:2])
                i += 1 + vs[i] * 4
            paint_mesh(cv, np.asarray(im, np.float32) / 255, np.array(att["uvs"]).reshape(-1, 2) * [im.width, im.height], np.array(dst), np.array(att["triangles"]).reshape(-1, 3), al, tint, bool(s.get("blend")))
            continue
        L = np.array([[att["width"] / im.width, 0, att["x"] - att["width"] / 2], [0, -att["height"] / im.height, att["y"] + att["height"] / 2], [0, 0, 1]])
        g = math.radians(att.get("rotation", 0))
        g = np.array([[math.cos(g), -math.sin(g), att["x"]], [math.sin(g), math.cos(g), att["y"]], [0, 0, 1]]) @ np.array([[1, 0, -att["x"]], [0, 1, -att["y"]], [0, 0, 1]])
        V = V0 @ W[s["bone"]] @ g @ L
        if abs(np.linalg.det(V)) < 1e-3:
            continue
        arr = np.asarray(im.transform((C, C), Image.AFFINE, tuple(np.linalg.inv(V)[:2].ravel()), Image.BILINEAR), np.float32) / 255
        a = arr[..., 3:] * al
        if s.get("blend"):
            cv += arr[..., :3] * a * np.array([1, .89, .69], np.float32)
        else:
            cv *= 1 - a
            cv += arr[..., :3] * tint * a
    return Image.fromarray((np.clip(cv, 0, 1) * 255).astype(np.uint8))


def paint_mesh(cv, tex, uv, dst, tris, al, tint, add):
    H, W = cv.shape[:2]
    mx, my = np.full((H, W), -9, np.float32), np.full((H, W), -9, np.float32)
    for t in tris:
        p, q = dst[t], uv[t]
        x0, y0 = np.maximum(np.floor(p.min(0)).astype(int), 0)
        x1, y1 = np.minimum(np.ceil(p.max(0)).astype(int) + 1, (W, H))
        d = (p[1, 1] - p[2, 1]) * (p[0, 0] - p[2, 0]) + (p[2, 0] - p[1, 0]) * (p[0, 1] - p[2, 1])
        if x1 <= x0 or y1 <= y0 or abs(d) < 1e-6:
            continue
        gx, gy = np.meshgrid(np.arange(x0, x1) + .5, np.arange(y0, y1) + .5)
        a = ((p[1, 1] - p[2, 1]) * (gx - p[2, 0]) + (p[2, 0] - p[1, 0]) * (gy - p[2, 1])) / d
        b = ((p[2, 1] - p[0, 1]) * (gx - p[2, 0]) + (p[0, 0] - p[2, 0]) * (gy - p[2, 1])) / d
        c = 1 - a - b
        k = (a >= -1e-3) & (b >= -1e-3) & (c >= -1e-3)
        mx[y0:y1, x0:x1][k] = (a * q[0, 0] + b * q[1, 0] + c * q[2, 0])[k] - .5
        my[y0:y1, x0:x1][k] = (a * q[0, 1] + b * q[1, 1] + c * q[2, 1])[k] - .5
    s = cv2.remap(tex, mx, my, cv2.INTER_LINEAR, borderValue=(0, 0, 0, 0))
    a = s[..., 3:] * al
    if not add:
        cv *= 1 - a
    cv += s[..., :3] * tint * a


def sheet(n, doc, imgs):
    T = [0, .1, .17, .23, .3, .37, .43, .5, .57, .63, .7, .77, .83, .9, .97, 1.03, 1.1, 1.17, 1.23, 1.3, 1.37, 1.43, 1.5, 1.6]
    rows = [("win", T), ("land", [.05, .12, .2, .27, .34, .42, .5, .6]), ("idle", [.3, .6, .8, 1., 1.3, 1.6, 1.9, 2.1])]
    c = 215
    I = Image.new("RGB", (c * 8, c * 5))
    x = y = 0
    for an, ts in rows:
        for t in ts:
            I.paste(frame(doc, imgs, an, t).resize((c, c), Image.LANCZOS), (x % 8 * c, x // 8 * c))
            x += 1
    PREV.mkdir(parents=True, exist_ok=True)
    I.save(PREV / f"sym_{n}.jpg", quality=86)


if __name__ == "__main__":
    only = [a for a in sys.argv[1:] if not a.startswith("--")]
    for n in CUT:
        if not only or n in only:
            build(n, "--preview" in sys.argv)
