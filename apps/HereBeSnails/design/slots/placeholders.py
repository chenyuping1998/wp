"""Greybox pictures: flat shapes in the page's inks, at the exact size each slot asks for, labelled where that helps.

They hold the place of the painted art, so layout, motion and hit areas can be judged before it is there. Nothing here is
meant to be looked at for its own sake.
"""
from __future__ import annotations

import math
import random
from pathlib import Path

from PIL import Image, ImageDraw, ImageFilter, ImageFont

FONT = Path(__file__).resolve().parents[2] / "static/fonts/JosefinSans-700.ttf"
INK, PAGE, WHITE, RED, BLUE, GREEN, YELLOW, ORANGE, LEATHER = "#2a1d16", "#f0e2c0", "#faf3e3", "#c8402a", "#2f5a9e", "#3f8f7a", "#e8b93e", "#dd7a2b", "#3b2a1e"
#: main ink of a symbol, and of the beast that fears it
COLOURS = {"h1": RED, "h2": YELLOW, "m1": WHITE, "m2": GREEN, "l1": ORANGE, "l2": BLUE, "wild": YELLOW, "empty": WHITE, "ink": INK}
FEARS = {"dragon": "l2", "hare": "l1", "cat": "m2", "snail": "m1", "lion": "h1", "owl": "h2"}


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
def object_on(p, name, cx, cy, k, turn=0.0):
    """a sword, a lantern, a salt cellar, a herring, a carrot, a bucket: `k` = half the height"""
    c, sn = math.cos(turn), math.sin(turn)
    q = lambda *pts: [(cx + (x * c - y * sn) * k, cy + (x * sn + y * c) * k) for x, y in pts]
    fill = COLOURS[name]
    if name == "h1":
        p.poly(q((-.13, .35), (-.13, -.8), (0, -.98), (.13, -.8), (.13, .35)), WHITE)
        p.poly(q((-.42, .35), (.42, .35), (.42, .5), (-.42, .5)), fill)
        p.poly(q((-.09, .5), (.09, .5), (.09, .8), (-.09, .8)), LEATHER)
        p.poly(q((-.16, .8), (.16, .8), (.16, .97), (-.16, .97)), fill)
    elif name == "h2":
        p.poly(q((-.16, -.95), (.16, -.95), (.16, -.72), (-.16, -.72)), LEATHER)
        p.poly(q((-.45, -.5), (0, -.8), (.45, -.5)), LEATHER)
        p.poly(q((-.4, -.5), (.4, -.5), (.48, .7), (-.48, .7)), fill)
        p.poly(q((-.13, .5), (0, -.2), (.13, .5)), ORANGE)
        p.poly(q((-.56, .7), (.56, .7), (.56, .92), (-.56, .92)), LEATHER)
    elif name == "m1":
        p.poly(q((-.5, -.35), (.5, -.35), (.72, .3), (.5, .9), (-.5, .9), (-.72, .3)), fill)
        p.poly(q((-.68, .14), (.68, .14), (.7, .42), (-.7, .42)), GREEN)
        p.poly(q((-.55, -.35), (-.2, -.72), (.2, -.72), (.55, -.35)), GREEN)
        p.poly(q((-.12, -.72), (.12, -.72), (.12, -.95), (-.12, -.95)), GREEN)
    elif name == "m2":
        p.poly(q((-.95, .02), (-.6, -.36), (.15, -.42), (.55, -.08), (.95, -.42), (.88, .06), (.95, .5), (.55, .16), (.1, .46), (-.6, .38)), fill)
        p.poly(q((-.62, .2), (.1, .2), (.45, .1), (.1, .42), (-.55, .34)), WHITE, width=3)
        x, y = q((-.62, -.06))[0]
        p.oval(x - .1 * k, y - .1 * k, x + .1 * k, y + .1 * k, WHITE)
    elif name == "l1":
        for dx in (-.22, 0, .22):
            p.poly(q((dx * .4 - .07, -.35), (dx - .1, -.92), (dx + .12, -.95), (dx * .4 + .07, -.35)), GREEN, width=4)
        p.poly(q((-.36, -.42), (.36, -.42), (.26, .1), (0, .97), (-.26, .1)), fill)
    else:
        p.poly(q((-.62, -.45), (.62, -.45), (.44, .85), (-.44, .85)), fill)
        p.poly(q((-.59, -.18), (.59, -.18), (.56, .02), (-.56, .02)), LEATHER)
        p.poly(q((-.46, -.62), (0, -.85), (.46, -.62), (.62, -.45), (-.62, -.45)), WHITE)


SIZE = {"h1": .92, "h2": .92, "m1": .86, "m2": .86, "l1": .78, "l2": .78}


def symbol(w, h, name):
    p = Pad(w, h)
    object_on(p, name, w / 2, h / 2, w / 2 * SIZE[name], .7 if name == "h1" else 0)
    return p.done()


def wild_on(p, cx, cy, k, tilt=0):
    p.box(cx - k, cy - k, cx + k, cy + k, YELLOW, BLUE, k * .1, k * .08)
    p.text(cx + tilt, cy - k * .14, "W", k * 1.45, RED, INK)
    p.box(cx - k * .92, cy + k * .5, cx + k * .92, cy + k * .92, WHITE, INK, k * .04)
    p.text(cx, cy + k * .735, "WILD", k * .42, INK)


def wild(w, h, big=False):
    p = Pad(w, h)
    wild_on(p, w / 2, h / 2, w * .47)
    return p.done()


def act(w, h, name, f):
    p = Pad(w, h)
    turn = [0, 0, -.12, -.2, .16, .26, .12, .04][f]
    lift = [0, 0, .02, .05, -.06, -.08, -.03, 0][f]
    if name == "wild":
        wild_on(p, w / 2, h * (.5 + lift * .5), w * .4 * (1 + abs(turn) * .3), turn * w * .1)
    else:
        object_on(p, name, w / 2, h * (.5 + lift), w * .4 * SIZE[name], turn + (.7 if name == "h1" else 0))
    return p.done()


def cell(w, h, rgb):
    p = Pad(w, h, rgb)
    p.box(w * .03, h * .03, w * .97, h * .97, None, (42, 29, 22, 70), 2)
    return p.done()


# ── beasts ─────────────────────────────────────────────────────────────────────────────────────────────
def beast(w, h, name):
    """looks to the left; the floor is the canvas floor"""
    p = Pad(w, h)
    rgb = COLOURS[FEARS[name]]
    m = w / 480
    q = lambda *pts: [(x * m, y * m) for x, y in pts]
    body = {"dragon": (150, 170, 400, 470), "hare": (170, 190, 370, 474), "cat": (140, 190, 380, 474), "snail": (150, 110, 450, 440), "lion": (130, 190, 400, 474), "owl": (110, 150, 390, 474)}[name]
    if name == "dragon": p.poly(q((380, 420), (470, 330), (450, 440), (380, 470)), rgb)
    if name == "hare": p.poly(q((150, 120), (130, 6), (180, 100)), rgb); p.poly(q((210, 116), (226, 0), (250, 110)), rgb)
    if name == "cat": p.poly(q((370, 440), (430, 150), (450, 160), (400, 474)), rgb)
    if name == "snail": p.poly(q((40, 474), (40, 300), (120, 300), (150, 420), (460, 440), (460, 474)), "#e9dcc0")
    p.oval(*[v * m for v in body], rgb)
    if name == "snail":
        for r in (110, 72, 34): p.oval((300 - r) * m, (275 - r) * m, (300 + r) * m, (275 + r) * m, None, GREEN, 9 * m)
    if name == "lion": p.poly([(170 * m + 118 * m * k * math.cos(a * math.pi / 9), 160 * m + 118 * m * k * math.sin(a * math.pi / 9)) for a in range(18) for k in [1.12 if a % 2 else .94]], ORANGE)
    head = {"snail": (30, 170, 160, 330)}.get(name, (70, 80, 270, 260))
    p.oval(*[v * m for v in head], "#f4e6c6" if name in ("snail", "cat", "lion", "owl") else rgb)
    if name in ("lion", "owl"): p.poly(q((110, 76), (100, 14), (140, 48), (170, 4), (200, 48), (240, 14), (230, 76)), YELLOW)
    x0, y0, x1, y1 = head
    ey, ex = (y0 * .56 + y1 * .44) * m, [(x0 * .72 + x1 * .28) * m, (x0 * .38 + x1 * .62) * m]
    for x in ex:
        p.oval(x - 13 * m, ey - 13 * m, x + 13 * m, ey + 13 * m, INK)
    p.text((body[0] + body[2]) / 2 * m, (body[3] - 40) * m, name.upper(), 46 * m, INK if rgb != BLUE else WHITE)
    return p.done()


# ── plates, badges, bars ──────────────────────────────────────────────────────────────────────────────────────────
def frame(w, h):
    p = Pad(w, h)
    p.box(4, 4, w - 4, h - 4, LEATHER, INK, 6, 24)
    p.box(16, 20, w - 16, h - 20, None, WHITE, 3, 16)
    p.d.rectangle([80, 100, (w - 40) * 2, (h - 50) * 2], fill=(0, 0, 0, 0))
    p.box(36, 46, w - 36, h - 46, None, RED, 5)
    return p.done()


def plate(w, h, rgb, rim):
    p = Pad(w, h)
    m = min(w, h) * .13
    p.box(2, 2, w - 2, h - 2, rim, INK, 5, m * .8)
    p.box(m, m, w - m, h - m, rgb, INK, 3, m * .4)
    return p.done()


def panel(w, h, rim=LEATHER, field=None):
    p = Pad(w, h)
    p.box(3, 3, w - 3, h - 3, rim, INK, 6, 24)
    if field:
        l, t, r, b = field
        p.box(l, t, w - r, h - b, PAGE, INK, 4, 4)
        return p.done()
    p.box(34, 34, w - 34, h - 34, PAGE, INK, 4, 10)
    p.box(52, 52, w - 52, h - 52, None, RED, 4, 6)
    p.box(64, 64, w - 64, h - 64, None, INK, 2, 4)
    return p.done()


def hp_frame(w, h, boss=False):
    p = Pad(w, h)
    p.box(2, 2, w - 2, h - 2, LEATHER, YELLOW if boss else INK, 6, 16)
    p.box(12, 14, w - 12, h - 14, INK, None, 1, 6)
    return p.done()


def box(w, h, rgb):
    p = Pad(w, h)
    p.box(1, 1, w - 1, h - 1, rgb, INK, 3, 6)
    return p.done()


def disc(w, h, rgb):
    p = Pad(w, h)
    p.oval(2, 2, w - 2, h - 2, rgb, INK, w * .05)
    return p.done()


def ring(w, h, rgb):
    p = Pad(w, h)
    p.oval(4, 4, w - 4, h - 4, (240, 226, 192, 235), INK, w * .03)
    p.oval(w * .05, h * .05, w * .95, h * .95, None, rgb, w * .07)
    return p.done()


def pill(w, h, rgb):
    p = Pad(w, h)
    p.box(1, 1, w - 1, h - 1, rgb, INK, max(1, min(w, h) * .06), min(w, h) / 2 - 1)
    return p.done()


def badge(w, h, rgb, label):
    p = Pad(w, h)
    p.poly([(w / 2 + w * (.48 if i % 2 else .44) * math.cos(i * math.pi / 16), h / 2 + h * (.48 if i % 2 else .44) * math.sin(i * math.pi / 16)) for i in range(32)], rgb)
    p.oval(w * .14, h * .14, w * .86, h * .86, None, WHITE, w * .015)
    for i, word in enumerate(label.split()):
        p.text(w / 2, h * (.42 + .18 * i), word, h * .15, WHITE, INK)
    return p.done()


def ink_print(w, h):
    p = Pad(w, h)
    p.oval(w * .04, h * .04, w * .96, h * .96, PAGE, INK, w * .06)
    p.oval(w * .14, h * .14, w * .86, h * .86, None, INK, w * .018)
    return p.done()


def tally(w, h, n):
    p = Pad(w, h)
    if n == 1:
        p.line([(w * .55, h * .06), (w * .45, h * .94)], INK, w * .3)
        return p.done()
    for i in range(4): p.line([(w * (.2 + .2 * i), h * .08), (w * (.18 + .2 * i), h * .92)], INK, w * .055)
    p.line([(w * .04, h * .8), (w * .96, h * .2)], INK, w * .055)
    return p.done()


def ladder(w, h):
    p = Pad(w, h)
    p.box(4, 4, w - 4, h - 4, BLUE, INK, 6, 20)
    for i in range(12):
        y = h * .045 + i * h * .0765
        p.box(w * .1, y, w * .9, y + h * .064, PAGE, INK, 3, 6)
    return p.done()


def bar(w, h, kind, lit=False):
    p = Pad(w, h)
    if kind == "console":
        p.box(1, 1, w - 1, h - 1, LEATHER, INK, 4, 26); p.box(9, 9, w - 9, h - 9, None, WHITE, 2.5, 19); p.box(15, 15, w - 15, h - 15, None, RED, 2, 14)
    elif kind == "plate":
        p.box(1, 1, w - 1, h - 1, "#7a553a" if lit else "#5c4130", INK, 5, 34); p.box(20, 20, w - 20, h - 20, INK, YELLOW if lit else WHITE, 4, 20)
    elif kind in ("round", "round_on"):
        face = {(0, 0): "#5c4130", (0, 1): GREEN, (1, 0): RED, (1, 1): "#e0573c"}[(int(kind == "round_on"), int(lit))]
        p.oval(2, 2, w - 3, h - 3, face, INK, 5); p.oval(12, 12, w - 13, h - 13, None, WHITE, 6)
    elif kind == "spin":
        p.oval(7, 5, w - 7, h - 5, "#a93320", INK, 6); p.oval(52, 50, w - 52, h - 50, None, WHITE, 8); p.oval(84, 84, w - 84, h - 84, "#e0573c" if lit else RED, INK, 4)
    elif kind == "buy":
        p.box(1, 194, w - 1, 446, "#e0573c" if lit else RED, INK, 5, 20); p.box(20, 214, w - 20, 426, "#fff0b8" if lit else PAGE, INK, 4, 8)
    elif kind.startswith("tile"):
        p.box(1, 1, w - 1, h - 1, {"tile": "#5c4130", "tile_hover": GREEN, "tile_sel": YELLOW}[kind], INK, 4, 16); p.box(7, 7, w - 7, h - 7, None, WHITE, 1.5, 11)
    elif kind == "cta":
        p.box(1, 1, w - 1, h - 1, "#e0573c" if lit else RED, INK, 4, 18); p.box(7, 7, w - 7, h - 7, None, WHITE, 1.5, 13)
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


def word(w, h, label):
    p = Pad(w, h)
    p.text(w / 2, h * .54, label, h * .42, RED, WHITE)
    return p.done()


def logo(w, h):
    p = Pad(w, h)
    p.box(60, 130, w - 60, h - 40, PAGE, INK, 10, 40)
    p.box(90, 160, w - 90, h - 70, None, RED, 8, 24)
    p.text(w / 2, 300, "HERE BE", 190, INK)
    p.text(w / 2, 560, "SNAILS", 270, RED, INK)
    p.oval(w / 2 - 110, 10, w / 2 + 110, 210, WHITE, INK, 10); p.oval(w / 2 - 55, 65, w / 2 + 55, 160, None, GREEN, 12)
    return p.done()


# ── effects ──────────────────────────────────────────────────────────────────────────────────────────────────────
def burst(w, h, n, rgb):
    p = Pad(w, h)
    pts = [(w / 2 + w * (.48 if i % 2 else (.16 if n < 6 else .36)) * math.cos(i * math.pi / n), h / 2 + h * (.48 if i % 2 else (.16 if n < 6 else .36)) * math.sin(i * math.pi / n)) for i in range(n * 2)]
    p.poly(pts, rgb, INK, 3)
    return p.done()


def win_frame(w, h):
    p = Pad(w, h)
    p.box(5, 5, w - 5, h - 5, None, YELLOW, 14, 18); p.box(4, 4, w - 4, h - 4, None, INK, 3, 20)
    return p.done()


def splash(w, h, name, f):
    p = Pad(w, h)
    rnd = random.Random(f"{name}{f}")
    spread = [0, .16, .27, .38, .45][f]
    for i in range(9):
        a, r = i * math.tau / 9 + rnd.random() * .5, spread * (0.7 + .6 * rnd.random())
        k = min(w, h) * [0, .17, .15, .09, .045][f]
        x, y = w / 2 + w * r * math.cos(a), h / 2 + h * r * math.sin(a)
        p.oval(x - k, y - k, x + k, y + k, COLOURS[name], INK, 3)
    return p.done()


def arrow(w, h, rgb):
    p = Pad(w, h)
    p.poly([(6, h * .3), (w * .58, h * .3), (w * .58, 6), (w - 6, h / 2), (w * .58, h - 6), (w * .58, h * .7), (6, h * .7)], rgb)
    return p.done()


def quill(w, h):
    """the tip is the lower left corner: it turns about it"""
    p = Pad(w, h)
    p.poly([(8, h - 8), (90, h - 190), (w * .34, h * .4), (w * .9, 10), (w * .82, h * .36), (w * .5, h * .66), (130, h - 160)], WHITE, INK, 8)
    p.line([(8, h - 8), (w * .86, 40)], LEATHER, 8)
    return p.done()


def soft(w, h, value):
    small = Image.new("L", (120, max(1, int(120 * h / w))))
    small.putdata([int(255 * max(0, min(1, value((x + .5) / small.width * 2 - 1, (y + .5) / small.height * 2 - 1)))) for y in range(small.height) for x in range(small.width)])
    out = Image.new("RGBA", (w, h), "#ffffff")
    out.putalpha(small.resize((w, h), Image.BICUBIC))
    return out


def glow(w, h):
    return soft(w, h, lambda x, y: (1 - min(1, math.hypot(x, y))) ** 2)


def halo(w, h):
    return soft(w, h, lambda x, y: min(1, (1 - max(abs(x), abs(y))) / .16) ** 2)


def vignette(w, h):
    im = soft(w, h, lambda x, y: max(0, math.hypot(x, y) - .72) * 1.1)
    dark = Image.new("RGBA", (w, h), "#2a1d16")
    dark.putalpha(im.getchannel("A"))
    return dark


# ── pages ────────────────────────────────────────────────────────────────────────────────────────────────────────
def page(w, h, scene):
    paper, edge, desk = {
        "mg": ("#d9c79c", "#a98f63", "#4a3526"), "headcount": ("#d3cda0", "#8f9a68", "#3d4a35"), "gilt": ("#c3b283", "#5a6a8c", "#24304a"),
        "win": ("#e8c76a", "#c8402a", "#4a3526"), "leaf": ("#e6d7b0", "#b79a68", "#e6d7b0"), "leaf_gilt": ("#e8c76a", "#b8862a", "#e8c76a"),
    }[scene]
    im = Image.new("RGB", (w, h), desk)
    d = ImageDraw.Draw(im)
    m = min(w, h) * (.02 if not scene.startswith("leaf") else 0)
    d.rectangle([m, m, w - m, h - m * 2], fill=paper)
    if w > h and not scene.startswith("leaf"): d.rectangle([w / 2 - 3, m, w / 2 + 3, h - m * 2], fill=edge)
    for y in range(int(h * .12), int(h * .9), int(h * .035)): d.line([w * .05, y, w * .95, y], fill=edge, width=1)
    for i in range(14):
        x = w * (i + .5) / 14
        d.ellipse([x - 16, m + 4, x + 16, m + 36], fill=edge)
    im = im.filter(ImageFilter.GaussianBlur(1.2))
    return im.convert("RGBA")


def piece(w, h, rgb, name, n=0):
    """a scene's thing or something that comes down over a big win: just enough shape to tell what it will be"""
    p = Pad(w, h)
    q = lambda *pts: [(w * x, h * y) for x, y in pts]
    if name == "barrel":
        p.poly(q((.14, .04), (.86, .04), (.94, .5), (.86, .97), (.14, .97), (.06, .5)), rgb)
        for y in (.24, .74): p.line(q((.08, y), (.92, y)), "#8b8f8c", 14)
        p.box(w * .84, h * .84, w * .95, h * .92, YELLOW, INK, 4)
    elif name.startswith("drip"):
        if name == "drip3":
            for a in (-60, -25, 25, 60): p.line([(w / 2, h * .96), (w * (.5 + .5 * math.sin(math.radians(a))), h * (.96 - .4 * math.cos(math.radians(a))))], rgb, 8)
        else:
            p.poly(q((.5, .06), (.78, .6), (.5, .94), (.22, .6)), rgb, INK, 4)
    elif name.startswith("beans"):
        for x in (.12, .5, .88): p.line(q((.5, .03), (x, .98)), "#8a5a34", 9)
        for i in range(6): p.oval(w * (.2 + .34 * (i % 2)), h * (.16 + .13 * i), w * (.48 + .34 * (i % 2)), h * (.27 + .13 * i), rgb, INK, 3)
    elif name.startswith("moth"):
        y = .3 if name.endswith("up") else .74
        p.poly(q((.5, .52), (.12, y - .2), (.06, y + .14)), rgb, INK, 4)
        p.poly(q((.52, .52), (.62, y - .24), (.3, y - .22)), YELLOW, INK, 4)
        p.oval(w * .3, h * .46, w * .86, h * .58, INK, None, 1)
    elif name == "slice":
        p.oval(w * .1, h * .1, w * .9, h * .9, rgb, INK, 5)
        for a in range(0, 360, 60): p.line([(w / 2, h / 2), (w * (.5 + .26 * math.cos(math.radians(a + n * 13))), h * (.5 + .26 * math.sin(math.radians(a + n * 13))))], YELLOW, 6)
    elif name == "strip":
        p.poly(q((.1, .36), (.4, .24), (.64, .4), (.92, .26), (.9, .56), (.62, .7), (.38, .56), (.12, .68)), rgb, INK, 5)
    elif name == "salt":
        for i in range(2 + n % 3): p.poly(q(*[(.5 + .22 * math.cos(i * 2.4) + .13 * math.cos(k * math.pi / 2 + i), .5 + .22 * math.sin(i * 2.4) + .13 * math.sin(k * math.pi / 2 + i)) for k in range(4)]), rgb, INK, 4)
    elif name == "leaf":
        p.poly(q((.5, .06), (.62, .3), (.92, .34), (.72, .56), (.78, .9), (.5, .74), (.22, .9), (.28, .56), (.08, .34), (.38, .3)), rgb if n < 3 else ORANGE, INK, 5)
    elif name == "flake":
        p.poly([(w * (.5 + (.3 + .14 * math.sin(k * 2.7 + n)) * math.cos(k * math.pi / 4)), h * (.5 + (.3 + .14 * math.sin(k * 2.7 + n)) * math.sin(k * math.pi / 4))) for k in range(8)], rgb, INK, 5)
    else:
        p.oval(3, 3, w - 3, h - 3, rgb, INK, 4)
    return p.done()


def card(w, h, name):
    p = Pad(w, h, {"salted": "#c6dcd6", "wounded": "#eccdbd", "headcount": "#d3cda0", "gilt": "#e8c76a", "royalheadcount": "#3f8f7a", "royalgilt": "#2f5a9e"}[name])
    p.box(8, 8, w - 8, h - 8, None, INK, 5)
    mark = {"salted": "m1", "wounded": "l1", "headcount": "h1", "gilt": "h2", "royalheadcount": "h1", "royalgilt": "h2"}[name]
    for i in range(2 if name.startswith("royal") else 1):
        object_on(p, mark, w * (.6 + (.28 * (i - .5) if name.startswith("royal") else 0)), h * .5, h * .4)
    return p.done()
