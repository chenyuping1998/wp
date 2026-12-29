"""Greybox pictures: flat grey shapes at the exact size each slot asks for, labelled where that helps.

They hold the place of the painted art, so layout, motion and hit areas can be judged before it is there. Nothing here is
meant to be looked at for its own sake.
"""
from __future__ import annotations

import math
import random
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

from slots import DRAWN, WALL

FONT = Path(__file__).resolve().parents[2] / "static/fonts/JosefinSans-700.ttf"
INK, DEEP, DARK, MID, SOFT, PALE, WHITE = "#1f2427", "#16191b", "#46535a", "#7d8a90", "#a9b4b9", "#e2e6e8", "#f6f8f9"
ACTION, ACTION_LIT = "#35708f", "#4b8bac"
SPRITES = Path(__file__).resolve().parents[2] / "static/assets/sprites/lake"


class Pad:
    """A drawing board at twice the size; every number in the slot's own pixels."""

    def __init__(self, w, h, fill=(0, 0, 0, 0)):
        self.w, self.h = w, h
        self.im = Image.new("RGBA", (w * 2, h * 2), fill)
        self.d = ImageDraw.Draw(self.im)

    def at(self, points):
        return [(x * 2, y * 2) for x, y in points]

    def box(self, x0, y0, x1, y1, fill=None, line=INK, width=5, r=0):
        self.d.rounded_rectangle([x0 * 2, y0 * 2, x1 * 2, y1 * 2], r * 2, fill=fill, outline=line, width=int(width * 2))

    def oval(self, x0, y0, x1, y1, fill=None, line=INK, width=5):
        self.d.ellipse([x0 * 2, y0 * 2, x1 * 2, y1 * 2], fill=fill, outline=line, width=int(width * 2))

    def poly(self, points, fill, line=INK, width=6):
        self.d.polygon(self.at(points), fill=fill)
        self.d.line(self.at([*points, points[0], points[1]]), fill=line, width=int(width * 2), joint="curve")

    def line(self, points, fill=INK, width=8):
        self.d.line(self.at(points), fill=fill, width=int(width * 2), joint="curve")

    def text(self, x, y, words, px, fill=INK, edge=None):
        self.d.text((x * 2, y * 2), words, font=ImageFont.truetype(str(FONT), int(px * 2)), fill=fill, anchor="mm", stroke_width=int(px * 0.12) if edge else 0, stroke_fill=edge)

    def done(self):
        # premultiplied while it shrinks: no dark fringe
        return self.im.convert("RGBa").resize((self.w, self.h), Image.LANCZOS).convert("RGBA")


# ── symbols ──────────────────────────────────────────────────────────────────────────────────────────────────────
#: how dark each one is: no two of them alike
TONES = {"H1": "#3d484e", "H2": "#4f5c63", "H3": "#616f76", "H4": "#737f86", "H5": "#858f95", "L1": "#98a1a6", "L2": "#a3abb0", "L3": "#aeb6ba", "L4": "#b8bfc3", "L5": "#c3c9cc", "B": "#f6f8f9", "J": "#5d6a70", "S": "#262d31"}


def symbol(w, h, name):
    p = Pad(w, h)
    if name == "J":
        # a paper bag of screws, its top folded over: the number goes on its label
        p.poly([(w * .2, h * .1), (w * .8, h * .1), (w * .88, h * .92), (w * .12, h * .92)], TONES[name], INK, 10)
        p.poly([(w * .2, h * .1), (w * .8, h * .1), (w * .83, h * .27), (w * .17, h * .27)], MID, INK, 9)
        p.box(w * .2, h * .42, w * .8, h * .8, WHITE, INK, 6, 8)
    else:
        high = name[0] == "H"
        m = w * (.1 if high else .17)
        p.box(m, m, w - m, h - m, TONES[name], INK, 9 if high else 6, 60 if high else 30)
        p.text(w / 2, h * .54, name, h * (.4 if high else .34), WHITE if high else INK)
    return p.done()


#: how far an act has gone in each of its drawings: 1 and 8 are the resting picture, 5 is the furthest
ACT = {2: .3, 3: .6, 4: .85, 5: 1, 6: -.35, 7: .15}


def act(w, h, name, f):
    """one drawing of an act: the resting picture at 80 % in the middle, with one plain change that can be told from the next one. What the real
    one does is in art/ORDERS.md 2.1; what carries a number keeps the place of it"""
    a, size = ACT[f], round(w * .8)
    still = (Image.open(SPRITES / f"symbols/{name.lower()}.webp").convert("RGBA") if name in DRAWN else symbol(512, 512, name)).resize((size, size), Image.LANCZOS)
    out = Image.new("RGBA", (w, h))
    m = (w - size) // 2

    def put(im, dx=0, dy=0, sx=1.0, sy=1.0, turn=0.0):
        im = im.resize((max(1, round(im.width * sx)), max(1, round(im.height * sy))), Image.LANCZOS)
        if turn: im = im.rotate(turn, Image.BICUBIC, expand=True)
        out.alpha_composite(im, (max(0, round(w / 2 + dx - im.width / 2)), max(0, round(h / 2 + dy - im.height / 2))))

    def split(at, dy_up=0.0, dy_down=0.0, turn_up=0.0):
        """the picture in two along a level line"""
        y = round(size * at)
        for box, dy, turn in (((0, y, size, size), dy_down, 0), ((0, 0, size, y), dy_up, turn_up)):
            part = still.crop(box)
            if turn: part = part.rotate(turn, Image.BICUBIC, expand=True)
            out.alpha_composite(part, (max(0, m - (part.width - size) // 2), max(0, m + box[1] + round(dy) - (part.height - (box[3] - box[1])) // 2)))

    if name == "H1": split(.52, -8 * a, 34 * a)                           # the jaw
    elif name == "H2": put(still, sx=1 - .55 * a if a > 0 else 1 - .5 * a)  # shut, and thrown open
    elif name == "H3": put(still, dx=16 * a, turn=-34 * a)                # the short arm sweeps round
    elif name == "H4": put(still, dy=14 * a, sx=1 + .22 * a, sy=1 - .3 * a)  # screwed in to the end, and up again
    elif name == "H5": split(.46, -28 * a, 0, 16 * a)                     # the upper two fly off
    elif name == "J": put(still, sx=1 + .24 * max(.12, a if a > 0 else 1.05), sy=1 + .2 * max(.12, a if a > 0 else 1.05), turn=(-3, 3)[f % 2])  # fuller and fuller
    elif name == "S": put(still, dy=-10 * a, sx=1 - .16 * a, sy=1 + .05 * a)  # the instructions are thrown open and fall shut
    else: put(still, sx=1 + .05 * a, sy=1 - .07 * a, turn=2 * a)           # the part warps
    return out


def cell(w, h, tone):
    p = Pad(w, h, tone)
    return p.done()


def cabinet_art(w, h, **_):
    """the wall over the board, and what the cabinet is printed on: final pictures, painted from art/s8 by cabinet_art.py and never by this"""
    raise SystemExit("a picture of the cabinet is missing: run design/slots/cabinet_art.py first")


def area(w, h):
    """three cells by three: how far a bag reaches"""
    p = Pad(w, h)
    p.box(6, 6, w - 6, h - 6, (53, 112, 143, 46), ACTION, 8, 30)
    return p.done()


def burst_bag(w, h):
    p = Pad(w, h)
    p.poly([(w / 2 + w * (.48 if i % 2 else .33) * math.cos(i * math.pi / 9), h / 2 + h * (.48 if i % 2 else .33) * math.sin(i * math.pi / 9)) for i in range(18)], TONES["J"], INK, 9)
    p.poly([(w / 2 + w * (.3 if i % 2 else .2) * math.cos(i * math.pi / 7), h / 2 + h * (.3 if i % 2 else .2) * math.sin(i * math.pi / 7)) for i in range(14)], INK, INK, 4)
    return p.done()


def loose(w, h, name, n):
    """small things in the air: a screw, a dowel, each from three sides"""
    p = Pad(w, h)
    c, k = w / 2, w / 160
    if name == "screw":
        p.poly([(c - 9 * k, 40 * k), (c + 9 * k, 40 * k), (c + 9 * k, 122 * k), (c, 148 * k), (c - 9 * k, 122 * k)], SOFT, INK, 5 * k)
        for y in range(56, 122, 16): p.line([(c - 12 * k, (y + 5) * k), (c + 12 * k, (y - 5) * k)], INK, 4 * k)
        p.oval(c - 28 * k, 14 * k, c + 28 * k, 46 * k, MID, INK, 6 * k)
    else:
        p.box(c - 19 * k, 26 * k, c + 19 * k, 134 * k, PALE, INK, 6 * k, 14 * k)
        for x in (-7, 7): p.line([(c + x * k, 44 * k), (c + x * k, 118 * k)], MID, 4 * k)
    p.im = p.im.rotate([0, 38, -52][n - 1], Image.BICUBIC)
    return p.done()


# ── plates, badges, bars ──────────────────────────────────────────────────────────────────────────────────────────
def frame(w, h):
    p = Pad(w, h)
    p.box(4, 4, w - 4, h - 4, DARK, INK, 6, 24)
    p.box(16, 20, w - 16, h - 20, None, SOFT, 3, 16)
    p.d.rectangle([80, 100, (w - 40) * 2, (h - 50) * 2], fill=(0, 0, 0, 0))
    p.box(36, 46, w - 36, h - 46, None, INK, 5)
    return p.done()


def plate(w, h, tone, rim):
    p = Pad(w, h)
    m = min(w, h) * .13
    p.box(2, 2, w - 2, h - 2, rim, INK, 5, m * .8)
    p.box(m, m, w - m, h - m, tone, INK, 3, m * .4)
    return p.done()


def panel(w, h, rim=DARK, room=None):
    p = Pad(w, h)
    p.box(3, 3, w - 3, h - 3, rim, INK, 6, 24)
    if room:
        l, t, r, b = room
        p.box(l - 30, t - 30, w - r + 30, h - b + 30, PALE, INK, 4, 4)
        return p.done()
    p.box(34, 34, w - 34, h - 34, PALE, INK, 4, 10)
    p.box(56, 56, w - 56, h - 56, None, MID, 3, 6)
    return p.done()


def disc(w, h, tone):
    p = Pad(w, h)
    p.oval(2, 2, w - 2, h - 2, tone, INK, w * .05)
    return p.done()


def pill(w, h, tone):
    p = Pad(w, h)
    p.box(1, 1, w - 1, h - 1, tone, INK, max(1, min(w, h) * .06), min(w, h) / 2 - 1)
    return p.done()


def bar(w, h, kind, lit=False):
    p = Pad(w, h)
    if kind == "console":
        p.box(1, 1, w - 1, h - 1, "#2f373b", INK, 4, 26); p.box(9, 9, w - 9, h - 9, None, SOFT, 2.5, 19)
    elif kind == "plate":
        p.box(1, 1, w - 1, h - 1, MID if lit else DARK, INK, 5, 34); p.box(20, 20, w - 20, h - 20, DEEP, WHITE if lit else SOFT, 4, 20)
    elif kind in ("round", "round_on"):
        face = {(0, 0): DARK, (0, 1): "#64727a", (1, 0): "#1e2529", (1, 1): "#323c41"}[(int(kind == "round_on"), int(lit))]
        p.oval(2, 2, w - 3, h - 3, face, INK, 5); p.oval(12, 12, w - 13, h - 13, None, WHITE if lit or kind == "round_on" else SOFT, 6)
    elif kind == "spin":
        p.oval(7, 5, w - 7, h - 5, "#24516a", INK, 6); p.oval(52, 50, w - 52, h - 50, None, WHITE, 8); p.oval(84, 84, w - 84, h - 84, ACTION_LIT if lit else ACTION, INK, 4)
    elif kind == "buy":
        p.box(1, 194, w - 1, 446, ACTION_LIT if lit else ACTION, INK, 5, 20); p.box(20, 214, w - 20, 426, WHITE if lit else PALE, INK, 4, 8)
    elif kind.startswith("tile"):
        p.box(1, 1, w - 1, h - 1, {"tile": DARK, "tile_hover": "#64727a", "tile_sel": PALE}[kind], INK, 4, 16); p.box(7, 7, w - 7, h - 7, None, MID if kind == "tile_sel" else SOFT, 1.5, 11)
    elif kind == "cta":
        p.box(1, 1, w - 1, h - 1, ACTION_LIT if lit else "#2c617d", INK, 4, 18); p.box(7, 7, w - 7, h - 7, None, WHITE, 1.5, 13)
    return p.done()


def icon(w, h, name):
    p = Pad(w, h)
    c, d = w / 2, p.d

    def line(points, width=26):
        for col, extra in ((INK, 14), (WHITE, 0)):
            pts = p.at(points); d.line(pts, fill=col, width=int((width + extra) * 2), joint="curve")
            for x, y in (pts[0], pts[-1]):
                r = width + extra; d.ellipse([x - r, y - r, x + r, y + r], fill=col)

    def shape(points):
        p.poly(points, WHITE, INK, 8)

    def arc(r, a0=0, a1=360, width=24):
        d.arc([(c - r - 7) * 2, (c - r - 7) * 2, (c + r + 7) * 2, (c + r + 7) * 2], a0, a1, fill=INK, width=(width + 14) * 2)
        d.arc([(c - r) * 2, (c - r) * 2, (c + r) * 2, (c + r) * 2], a0 + 1, a1 - 1, fill=WHITE, width=width * 2)

    if name == "menu": [line([(50, y), (206, y)]) for y in (70, 128, 186)]
    elif name == "close": line([(62, 62), (194, 194)], 30); line([(194, 62), (62, 194)], 30)
    elif name == "minus": line([(52, 128), (204, 128)], 34)
    elif name == "plus": line([(52, 128), (204, 128)], 34); line([(128, 52), (128, 204)], 34); p.line([(60, 128), (196, 128)], WHITE, 34)
    elif name in ("auto", "spin", "replay"):
        arc(80, 200, 340); arc(80, 20, 160); shape([(196, 60), (222, 128), (160, 112)]); shape([(60, 196), (34, 128), (96, 144)])
        if name != "spin": shape([(108, 92), (108, 164), (168, 128)])
    elif name == "turbo": shape([(150, 26), (70, 144), (122, 144), (104, 230), (188, 104), (134, 104)])
    elif name == "turbo2": [shape([(150 + x, 36), (84 + x, 144), (124 + x, 144), (108 + x, 220), (178 + x, 110), (136 + x, 110)]) for x in (-46, 40)]
    elif name == "info": arc(88); p.oval(112, 62, 144, 94, WHITE, INK, 6); line([(128, 124), (128, 184)])
    elif name == "paytable": shape([(28, 60), (120, 76), (120, 204), (28, 188)]); shape([(228, 60), (136, 76), (136, 204), (228, 188)])
    elif name == "settings":
        for i in range(8):
            a = i * math.pi / 4; line([(c + 60 * math.cos(a), c + 60 * math.sin(a)), (c + 88 * math.cos(a), c + 88 * math.sin(a))], 30)
        p.oval(52, 52, 204, 204, WHITE, INK, 8); p.oval(98, 98, 158, 158, INK)
    elif name == "sound":
        shape([(30, 96), (76, 96), (124, 50), (124, 206), (76, 160), (30, 160)])
        for r in (54, 90): d.arc([(128 - r) * 2, (128 - r) * 2, (128 + r) * 2, (128 + r) * 2], -45, 45, fill=WHITE, width=32)
    elif name == "music": line([(98, 190), (98, 62), (196, 44), (196, 168)], 18); p.oval(52, 164, 110, 212, WHITE, INK, 7); p.oval(150, 144, 208, 192, WHITE, INK, 7)
    elif name == "play": shape([(74, 40), (74, 216), (214, 128)])
    elif name == "infinity":
        for x in (78, 178): p.oval(x - 52, 76, x + 52, 180, None, INK, 36)
        for x in (78, 178): p.oval(x - 45, 83, x + 45, 173, None, WHITE, 22)
    return p.done()


def logo(w, h):
    """a box where the lettering will be: the name itself comes from src/game/gameName.ts and is written nowhere in the art"""
    p = Pad(w, h)
    p.box(12, 12, w - 12, h - 12, PALE, INK, 10, 40)
    p.box(36, 36, w - 36, h - 36, None, MID, 5, 24)
    p.text(w / 2, h * .54, "LOGO", h * .5, DARK)
    return p.done()


# ── effects ──────────────────────────────────────────────────────────────────────────────────────────────────────
def burst(w, h, n, tone):
    p = Pad(w, h)
    pts = [(w / 2 + w * (.48 if i % 2 else (.16 if n < 6 else .36)) * math.cos(i * math.pi / n), h / 2 + h * (.48 if i % 2 else (.16 if n < 6 else .36)) * math.sin(i * math.pi / n)) for i in range(n * 2)]
    p.poly(pts, tone, INK, 3)
    return p.done()


def win_frame(w, h):
    p = Pad(w, h)
    p.box(5, 5, w - 5, h - 5, None, WHITE, 14, 18)
    return p.done()


def splash(w, h, seed, f):
    p = Pad(w, h)
    rnd = random.Random(seed)
    spread = [0, .16, .27, .38, .45][f]
    for i in range(9):
        a, r = i * math.tau / 9 + rnd.random() * .5, spread * (0.7 + .6 * rnd.random())
        k = min(w, h) * [0, .17, .15, .09, .045][f]
        x, y = w / 2 + w * r * math.cos(a), h / 2 + h * r * math.sin(a)
        p.oval(x - k, y - k, x + k, y + k, WHITE, SOFT, 3)
    return p.done()


def soft(w, h, value):
    small = Image.new("L", (120, max(1, int(120 * h / w))))
    small.putdata([int(255 * max(0, min(1, value((x + .5) / small.width * 2 - 1, (y + .5) / small.height * 2 - 1)))) for y in range(small.height) for x in range(small.width)])
    out = Image.new("RGBA", (w, h), "#ffffff")
    out.putalpha(small.resize((w, h), Image.BICUBIC))
    return out


def halo(w, h):
    return soft(w, h, lambda x, y: min(1, (1 - max(abs(x), abs(y))) / .16) ** 2)


def vignette(w, h):
    im = soft(w, h, lambda x, y: max(0, math.hypot(x, y) - .72) * 1.1)
    dark = Image.new("RGBA", (w, h), DEEP)
    dark.putalpha(im.getchannel("A"))
    return dark


# ── backdrops, people, cards ─────────────────────────────────────────────────────────────────────────────────────
def page(w, h, scene):
    """an empty room: a wall, a skirting board, a floor; after dark in the features. What moves in it are pictures of their own (thing())"""
    wall, floor = {"mg": ("#dfe4e6", "#b3bdc1"), "hold": ("#b4bec2", "#87939a"), "big": ("#a3aeb3", "#77848a")}.get(scene, ("#c9d1d4", "#a3aeb3"))
    p = Pad(w // 2, h // 2, wall)
    W, H = w / 2, h / 2
    line = H * .8
    p.box(-10, line, W + 10, H + 10, floor, None, 0)
    p.box(-10, line - H * .02, W + 10, line, SOFT, MID, 1.5)
    return p.im.convert("RGB").resize((w, h), Image.LANCZOS).convert("RGBA")


def wall_part(w, h, part):
    """what TALLER THAN THE DOOR scrolls past, over the wall of page(scene="big"): the ceiling with the loft and the open roof over it, the
    sky, the crack in the ceiling; and the floor by itself"""
    p = Pad(w, h, (0, 0, 0, 0) if part == "crack" else "#c9d1d4")
    if part == "floor":
        p.box(-10, h * .1, w + 10, h + 10, "#77848a", None, 0)
        p.box(-10, -10, w + 10, h * .1, SOFT, MID, 3)
    elif part == "sky":
        pass  # one flat colour, so that it goes on into itself: clouds and sun are things of their own
    elif part == "roof":
        # from below: the ceiling and its lath, the loft, the roof with a hole in it
        slab, eaves = h * .88, h * .42
        p.box(-10, eaves, w + 10, slab, "#5d6a70", None, 0)
        for i in range(13): p.line([(w * i / 12, eaves), (w * i / 12 + w * .03, slab)], DARK, 7)
        for i in range(12): p.box(w * i / 12 - 4, eaves - h * (.05 if i % 2 else .02), w * (i + 1) / 12 + 4, eaves + h * .05, MID if i % 2 else SOFT, DARK, 4, 6)
        p.box(-10, slab, w + 10, h + 10, PALE, DARK, 6)
        p.box(-10, h * .965, w + 10, h + 10, SOFT, MID, 3)
    else:
        for x0, way in ((.12, 1), (.88, -1), (.5, 1)):
            points = [(w * (x0 + way * .025 * i), h * (.995 - .11 * ((i * 7) % 4) / 4 - (.01 if i % 2 else 0))) for i in range(6)]
            p.line(points, INK, 9)
    return p.done()


def thing(w, h, name):
    """what moves behind the board: one grey thing each, its size and the point it hangs from as src/game/sceneArt.ts has them"""
    p = Pad(w, h)
    q = lambda *pts: [(w * x, h * y) for x, y in pts]
    if name == "day_lamp":
        p.line(q((.5, 0), (.5, .72)), DARK, 5)
        p.d.pieslice([w * .1, h * .7 * 2, w * 1.9, h * 1.27 * 2], 180, 360, fill=MID, outline=INK, width=8)
        p.line(q((.05, .985), (.95, .985)), INK, 5)
    elif name == "day_picture":
        p.box(4, 4, w - 4, h - 4, WHITE, DARK, 9)
        p.poly(q((.09, .86), (.32, .5), (.55, .74), (.72, .56), (.91, .86)), SOFT, SOFT, 1)
    elif name == "day_window":
        # the rod, the casing, four openings that are holes
        p.box(w * .1, h * .05, w * .9, h - 3, WHITE, INK, 5)
        for x in (.17, .53):
            for y in (.11, .55): p.d.rectangle([w * x * 2, h * y * 2, w * (x + .3) * 2, h * (y + .38) * 2], fill=(0, 0, 0, 0), outline=INK, width=8)
        p.box(4, h * .015, w - 4, h * .04, DARK, INK, 3, 5)
    elif name.startswith("day_curtain"):
        # gathered between the same two points; the foot is blown further each time, and lifted
        n = int(name[-1]) - 1
        x0, x1, blown, up = .06, .58, .17 * n, .07 * n * n / 2
        steps = [i / 12 for i in range(13)]
        side = lambda x, k: [(x + blown * v * v, v * (.97 - up * k)) for v in steps]
        left, right = side(x0, 0), side(x1, 1)
        hem = [(left[-1][0] + (right[-1][0] - left[-1][0]) * i / 12, left[-1][1] + (right[-1][1] - left[-1][1]) * i / 12 - .02 + .02 * math.cos(i / 12 * math.tau * 3)) for i in range(13)]
        p.poly(q(*left, *hem, *right[::-1]), WHITE, INK, 4)
        for i in (1, 2, 3): p.line(q(*[(x0 + (x1 - x0) * i / 4 + blown * v * v, v * .9) for v in steps[1:]]), SOFT, 5)
    elif name == "day_standlamp":
        # on its head: the shade is the foot, the foot is on top
        p.line(q((.5, .04), (.5, .76)), DARK, 11)
        p.box(w * .16, 3, w * .84, h * .045, DARK, INK, 5, 9)
        p.poly(q((.34, .76), (.66, .76), (.97, .992), (.03, .992)), MID, INK, 6)
    elif name == "day_pot":
        p.poly(q((.12, .12), (.88, .12), (.76, .98), (.24, .98)), MID, INK, 6)
        p.box(w * .05, 4, w * .95, h * .24, SOFT, INK, 5, 4)
    elif name == "day_leaves":
        for x, y, r in ((.18, .1, .15), (.12, .38, .13), (.5, .16, .13), (.36, .52, .12)):
            p.line(q((.8, 1), ((.8 + x) / 2 + .1, y + (1 - y) * .45), (x, y)), DARK, 6)
            dx, dy = (.8 - x) * .55, (1 - y) * .3
            p.poly(q((x - .1, y - .05), (x + r * .3, y - .06), (x + dx * .7 + .05, y + dy * .55), (x + dx, y + dy), (x + dx * .3 - .06, y + dy * .75)), SOFT, INK, 4)
    elif name == "night_window":
        p.box(3, 3, w - 3, h - 3, SOFT, INK, 5)
        for x in (.09, .54): p.d.rectangle([w * x * 2, h * .06 * 2, w * (x + .37) * 2, h * .94 * 2], fill=(0, 0, 0, 0), outline=INK, width=8)
    elif name == "night_block":
        block = WALL["block"]
        p.box(3, 3, w - 3, h + 20, DARK, INK, 5)
        for x in block["columns"]:
            for y in block["rows"]: p.box(w * x - 22, h * y - 29, w * x + 22, h * y + 29, DEEP, INK, 3)
    elif name.startswith("night_lit"):
        p.box(1, 1, w - 1, h - 1, WHITE, INK, 3)
        if name.endswith("1"): p.box(w * .55, 3, w - 3, h - 3, SOFT, None, 0)
        else: p.poly(q((.3, .7), (.7, .7), (.62, .95), (.38, .95)), INK, INK, 1)
    elif name in ("night_moon", "dawn_sun"):
        p.oval(3, 3, w - 3, h - 3, WHITE, MID, 4)
        if name == "night_moon":
            for x, y, r in ((.36, .4, .13), (.62, .62, .1)): p.oval(w * (x - r), h * (y - r), w * (x + r), h * (y + r), PALE, None, 0)
    elif "cloud" in name:
        p.box(3, h * .34, w - 3, h - 3, PALE, MID, 4, h * .3)
        p.box(w * .22, 3, w * .7, h * .8, PALE, MID, 4, h * .3)
        p.box(w * .1, h * .42, w * .9, h * .88, PALE, None, 0, h * .2)
    elif name.endswith("_light"):
        # a slanting patch in one flat tone, parted by the bar of the window it falls through
        for x in (.02, .52): p.poly(q((x + .14, .02), (x + .46, .02), (x + .32, .98), (x, .98)), WHITE, WHITE, 1)
    else:
        n = int(name[-1])
        rnd = random.Random(n)
        k = 4 + n % 3
        p.poly([(w * (.5 + (.3 + .14 * rnd.random()) * math.cos(i * math.tau / k + n)), h * (.5 + (.3 + .14 * rnd.random()) * math.sin(i * math.tau / k + n))) for i in range(k)], WHITE, MID, 4)
    return p.done()


def low_wall(w, h, scene):
    """the front of an upright page, in front of the lead, all of it opaque: from above the birch rail, the wall the cabinet stands
    against (the same colour as on a wide page: the one behind the lead is darkened in the game), the skirting board just under the
    board's frame, the floor. As wide as the page: a cell is .1523 of it (src/game/pageLayout.ts LOW)"""
    wall, floor = {"mg": ("#dfe4e6", "#b3bdc1"), "hold": ("#b4bec2", "#87939a"), "big": ("#a3aeb3", "#77848a")}[scene]
    p = Pad(w, h, wall)
    rail, line = w * .1523 * .15, w * 1.004
    p.box(-10, -10, w + 10, rail, WHITE, None, 0)
    p.box(-10, rail * .68, w + 10, rail, SOFT, None, 0)
    p.box(-10, line, w + 10, line + w * .036, SOFT, MID, 2)
    p.box(-10, line + w * .036, w + 10, h + 10, floor, None, 0)
    return p.im.convert("RGB").resize((w, h), Image.LANCZOS).convert("RGBA")


def person(w, h, name):
    """looks to the right; the feet are on the lower edge, the height of the slot is that of the man of the house. Both have the sizes of
    research/cast.md. `host`: tall and thin, a long neck, round glasses, a folded sheet under his arm. `neighbour`: .82 as high and wide,
    a sleeping mask pushed up, a large board upright in both hands"""
    p = Pad(w, h)
    q = lambda *pts: [(w * x, h * y) for x, y in pts]
    if name == "host":
        for x in (.36, .52): p.poly(q((x, .56), (x + .13, .56), (x + .12, .96), (x + .02, .96)), MID, INK, 7)
        for x in (.34, .53): p.box(w * x, h * .955, w * (x + .17), h * .997, INK, INK, 4, 14)
        p.poly(q((.62, .27), (.7, .28), (.81, .5), (.77, .57), (.7, .56), (.62, .36)), DARK, INK, 7)
        p.box(w * .45, h * .13, w * .56, h * .27, PALE, INK, 7)
        p.poly(q((.33, .255), (.44, .235), (.57, .235), (.68, .255), (.7, .58), (.31, .58)), DARK, INK, 8)
        p.box(w * .188, h * .33, w * .37, h * .47, WHITE, INK, 7, 4)
        p.poly(q((.33, .26), (.4, .28), (.42, .53), (.32, .54), (.29, .36)), DARK, INK, 7)
        p.oval(w * .39, h * .004, w * .63, h * .165, PALE, INK, 8)
        p.poly(q((.62, .075), (.665, .098), (.62, .112)), PALE, INK, 6)
        for x in (.485, .59): p.oval(w * x - 26, h * .072 - 26, w * x + 26, h * .072 + 26, WHITE, INK, 7)
        words, y, ink = "HOST", .45, WHITE
    else:
        for x in (.3, .52): p.box(w * x, h * .8, w * (x + .18), h * .997, INK, INK, 4, 14)
        p.poly(q((.2, .4), (.36, .355), (.64, .355), (.8, .4), (.965, .7), (.9, .78), (.84, .95), (.16, .95), (.1, .78), (.035, .7)), MID, INK, 8)
        p.oval(w * .33, h * .184, w * .67, h * .384, PALE, INK, 8)
        p.poly(q((.66, .28), (.71, .305), (.66, .32)), PALE, INK, 6)
        p.box(w * .325, h * .2, w * .675, h * .24, INK, INK, 4, 12)
        for x in (.5, .6): p.line(q((x - .035, .278), (x + .035, .278)), INK, 7)
        p.poly(q((.1, .42), (.78, .42), (.78, .47), (.9, .47), (.9, .9), (.1, .9)), WHITE, INK, 9)
        for x in (.16, .84):
            for y in (.5, .86): p.oval(w * x - 9, h * y - 9, w * x + 9, h * y + 9, DARK, INK, 3)
        for x in (.045, .835): p.box(w * x, h * .6, w * (x + .12), h * .67, PALE, INK, 6, 16)
        words, y, ink = "NEIGHBOUR", .68, INK
    p.text(w / 2, h * y, words, 44, ink)
    return p.done()

# ── the instruction sheet ────────────────────────────────────────────────────────────────────────────────────────
def fold(w, h, lit, plain=False):
    """one face of folded paper, creased at both sides"""
    p = Pad(w, h, WHITE if lit else PALE)
    p.box(-20, -20, 6, h + 20, MID, None, 0)
    p.box(w - 6, -20, w + 20, h + 20, SOFT if lit else MID, None, 0)
    for y in () if plain else (.2, .5, .8):
        p.box(w * .3, h * y - w * .16, w * .7, h * y + w * .16, None, SOFT if lit else MID, 5, 4)
        p.line([(w * .5, h * y - w * .16), (w * .5, h * y + w * .16)], SOFT if lit else MID, 5)
    return p.done()


def half(w, h, upper):
    """half of the sheet: a border on three sides, the crease on the fourth"""
    p = Pad(w, h)
    p.box(3, 3 if upper else -40, w - 3, h + 40 if upper else h - 3, WHITE, INK, 5, 10)
    y = h - 3 if upper else 3
    p.line([(5, y), (w - 5, y)], SOFT, 6)
    return p.done()


#: the walls on the pictures of the rules and the cards: the numbers of all six reels, and which of them are to be seen. cabinet_art.py paints them
def wall(nums, first, last, state="main", **more): return {"nums": (nums + [None] * 6)[:6], "from": first, "to": last, "state": state, **more}


_ = None
RULES = {
    ("intro", 1): wall([2], 0, 0), ("intro", 2): wall([_, 2, 3, 4], 1, 3), ("intro", 3): wall([2, _, 3], 0, 2, gap=(1,)),
    ("hold", 1): wall([_, 2, 3], 0, 2, "hold"), ("hold", 2): wall([_, 2, 1, 3], 1, 3, "hold", quiet=(2,)), ("hold", 3): wall([_, 2, 3, 2, 4], 1, 4, "hold"),
    ("big", 1): wall([2, 1, 1, 1, 1, 1], 0, 5, "grow"), ("big", 2): wall([_, 3, 2], 1, 2, "grow"), ("big", 3): wall([_, 5, 3, 2, 4], 1, 4, "grow"),
}
CARDS = {
    "tipoff": wall([], 0, 3), "twologs": wall([_, 2, _, 3], 0, 3), "holdstill": wall([2, _, 3, 2], 0, 3, "hold"),
    "thisbig": wall([3, 1, 2, 1, 1, 2], 0, 5, "grow"), "endtoend": wall([2, 3, 2, 4, 10, 3], 0, 5), "evenbigger": wall([5, 3, 2, 4, 1, 2], 0, 5, "grow"),
}


def wall_cell(name, row):
    """px a reel is wide on the picture that shows this wall"""
    n = row["to"] + 1 - row["from"]
    return min(118, 720 * .9 / n) if name in CARDS else min(400 / 2.7, 680 * .94 / n)


def wall_on(p, name, row):
    """a row of reels under their places on the wall, in the middle of the picture"""
    cell, n = wall_cell(name, row), row["to"] + 1 - row["from"]
    x0, base = (p.w - cell * n) / 2, (p.h - cell * 2.62) / 2 + cell * 1.66
    with Image.open(Path(__file__).resolve().parent / f"walls/{name}.webp") as im:
        p.im.alpha_composite(im.convert("RGBA"), (round(p.w - im.width / 2), max(0, round((base - 1.75 * cell) * 2))), (0, max(0, -round((base - 1.75 * cell) * 2))))
    p.box(x0 - 5, base, x0 + cell * n + 5, base + cell * .12, DARK, INK, 3, 3)
    for i in range(n):
        x = x0 + i * cell
        p.box(x + cell * .06, base + cell * .17, x + cell * .94, base + cell * .95, WHITE if row["nums"][row["from"] + i] else SOFT, INK, 3, 4)


def rule(w, h, card, n):
    p = Pad(w, h)
    wall_on(p, f"{card}_{n}", RULES[(card, n)])
    p.text(w / 2, h * .8, f"{card.upper()} {n}", h * .12, INK, WHITE)
    return p.done()


def card(w, h, name):
    p = Pad(w, h, {"tipoff": "#dfe5e7", "twologs": "#d2d9dc", "holdstill": "#c3ccd0", "thisbig": "#b3bdc1", "endtoend": "#a3aeb3", "evenbigger": "#93a0a6"}[name])
    wall_on(p, name, CARDS[name])
    return p.done()
