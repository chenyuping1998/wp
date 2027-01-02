"""Brick Hogs: INTERIM pictures, drawn by code so the game can be played before the real art is in.

    python design/build_interim_art.py [contact sheet folder]

Everything here is a stand-in with the final sizes, keys, anchors and frame counts (the art order sheet lists them).
A real drawing replaces a file of the same name; src/game/assetsPigs.ts and symbolMotion.ts are written here too.
One texel per art px, only design/palette_pigs.json's colours, outlines in ink.
"""
import json
import math
import random
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

APP = Path(__file__).resolve().parents[1]
OUT = APP / 'static/assets/sprites/brickHogs'
PAL = json.loads((APP / 'design/palette_pigs.json').read_text(encoding='utf-8'))
FONT = str(APP / 'static/fonts/BrickHogsPixels.ttf')
C = {k: tuple(int(v[i:i + 2], 16) for i in (1, 3, 5)) for k, v in PAL.items()}
INK = 'ink0'


class Pen:
    """Flat shapes with an ink outline and a shaded lower right edge, through one affine pose."""

    def __init__(self, w, h, ox, oy, pose=None):
        self.im = Image.new('RGBA', (w, h))
        self.o = (ox, oy)
        self.p = {'sx': 1, 'sy': 1, 'lean': 0, 'dx': 0, 'dy': 0, **(pose or {})}

    def at(self, x, y):
        p = self.p
        y *= p['sy']
        x = x * p['sx'] + p['lean'] * (-y / 150)
        return self.o[0] + x + p['dx'], self.o[1] + y + p['dy']

    def poly(self, pts, fill, shade=None, line=True):
        pts = [self.at(*q) for q in pts]
        m = Image.new('L', self.im.size)
        ImageDraw.Draw(m).polygon(pts, fill=255)
        self._ink(m, fill, shade, line)

    def _ink(self, m, fill, shade, line):
        if line:
            self.im.paste(C[INK] + (255,), (0, 0), m.filter(ImageFilter.MaxFilter(3)))
        self.im.paste(C[fill] + (255,), (0, 0), m)
        if shade:
            a = np.asarray(m) > 0
            k = 3
            inner = np.zeros_like(a)
            inner[:-k, :-k] = a[k:, k:]
            self.im.paste(C[shade] + (255,), (0, 0), Image.fromarray(((a & ~inner) * 255).astype(np.uint8)))

    def oval(self, x, y, rx, ry, fill, shade=None, turn=0, line=True):
        n = 40
        c, s = math.cos(turn), math.sin(turn)
        pts = []
        for i in range(n):
            a = 2 * math.pi * i / n
            u, v = rx * math.cos(a), ry * math.sin(a)
            pts.append((x + u * c - v * s, y + u * s + v * c))
        self.poly(pts, fill, shade, line)

    def box(self, x0, y0, x1, y1, fill, shade=None, line=True):
        self.poly([(x0, y0), (x1, y0), (x1, y1), (x0, y1)], fill, shade, line)

    def limb(self, pts, w, fill, shade=None):
        """a thick bent line"""
        m = Image.new('L', self.im.size)
        d = ImageDraw.Draw(m)
        q = [self.at(*p) for p in pts]
        d.line(q, fill=255, width=int(w), joint='curve')
        for x, y in q:
            d.ellipse((x - w / 2, y - w / 2, x + w / 2, y + w / 2), fill=255)
        self._ink(m, fill, shade, True)

    def line(self, pts, fill, w=1):
        ImageDraw.Draw(self.im).line([self.at(*p) for p in pts], fill=C[fill] + (255,), width=w)

    def dot(self, x, y, r, fill):
        x, y = self.at(x, y)
        ImageDraw.Draw(self.im).ellipse((x - r, y - r, x + r, y + r), fill=C[fill] + (255,))


def hard(im):
    """alpha 0 or 255"""
    a = np.asarray(im.convert('RGBA')).copy()
    a[..., 3] = np.where(a[..., 3] > 127, 255, 0)
    a[a[..., 3] == 0] = 0
    return Image.fromarray(a)


def save(im, name):
    p = OUT / name
    p.parent.mkdir(parents=True, exist_ok=True)
    im = hard(im)
    im.save(p, **({'lossless': True, 'exact': True, 'quality': 100} if p.suffix == '.webp' else {}))
    return im


def sheet(frames, name, width=2040):
    """frames: [(key, image, anchor px)] -> <name>.webp + .json"""
    x = y = row = 0
    place = []
    for key, im, (ax, ay) in frames:
        im = hard(im)
        b = im.getbbox() or (0, 0, 1, 1)
        im = im.crop(b)
        if x and x + im.width > width:
            x, y, row = 0, y + row + 2, 0
        place.append((key, im, x, y, (ax - b[0]) / im.width, (ay - b[1]) / im.height))
        x += im.width + 2
        row = max(row, im.height)
    W = max(x0 + im.width for _, im, x0, *_ in place)
    H = max(y0 + im.height for _, im, _, y0, *_ in place)
    big = Image.new('RGBA', (W, H))
    doc = {}
    for key, im, x0, y0, ax, ay in place:
        big.paste(im, (x0, y0))
        w, h = im.size
        doc[key] = {'frame': {'x': x0, 'y': y0, 'w': w, 'h': h}, 'rotated': False, 'trimmed': False,
                    'spriteSourceSize': {'x': 0, 'y': 0, 'w': w, 'h': h}, 'sourceSize': {'w': w, 'h': h}, 'anchor': {'x': ax, 'y': ay}}
    save(big, f'{name}.webp')
    (OUT / f'{name}.json').write_text(json.dumps({'frames': doc, 'meta': {'image': Path(name).name + '.webp', 'size': {'w': W, 'h': H}, 'scale': '1'}}), encoding='utf-8')
    return {k: (im, (round(ax * im.width), round(ay * im.height))) for k, im, _, _, ax, ay in place}


def words(text, size, fill, rim=INK, k=1, low=None):
    f = ImageFont.truetype(FONT, size)
    b = f.getbbox(text)
    w, h = b[2] - b[0], b[3] - b[1]
    m = Image.new('1', (w, h))
    d = ImageDraw.Draw(m)
    d.fontmode = '1'
    d.text((-b[0], -b[1]), text, fill=1, font=f)
    m = m.convert('L').resize((w * k, h * k), 0)
    im = Image.new('RGBA', (m.width + 4, m.height + 5))
    fat = Image.new('L', im.size)
    fat.paste(m, (2, 2))
    under = Image.new('L', im.size)
    under.paste(m, (2, 3))
    im.paste(C[rim] + (255,), (0, 0), Image.fromarray(np.maximum(np.asarray(fat.filter(ImageFilter.MaxFilter(5))), np.asarray(under.filter(ImageFilter.MaxFilter(5))))))
    im.paste(C[fill] + (255,), (0, 0), fat)
    if low:
        cut = np.asarray(fat).copy()
        cut[:2 + m.height // 2] = 0
        im.paste(C[low] + (255,), (0, 0), Image.fromarray(cut))
    return im


# ── symbols ───────────────────────────────────────────────────────────────
CELL = (64, 42)


def obj(draw):
    """an object on its 64x42 cell, its centre at (32, 21)"""
    pen = Pen(64, 42, 32, 21)
    draw(pen)
    return hard(pen.im)


def cauldron(p):
    p.limb([(-11, 15), (-13, 18)], 4, 'iron0')
    p.limb([(11, 15), (13, 18)], 4, 'iron0')
    p.oval(0, 5, 18, 12, 'iron1', 'iron0')
    p.oval(0, -4, 18, 5, 'iron2')
    p.oval(0, -4, 14, 3, 'brick1', line=False)
    p.oval(-5, -5, 4, 2, 'straw2', line=False)
    p.oval(5, -4, 3, 2, 'grass2', line=False)
    p.limb([(8, -6), (18, -17)], 3, 'wood2', 'wood1')
    p.line([(-12, 2), (-12, 8)], 'white', 2)


def weathercock(p):
    p.limb([(0, 2), (0, 18)], 3, 'iron1', 'iron0')
    p.box(-15, 9, 15, 11, 'iron2', None)
    p.poly([(15, 6), (21, 10), (15, 14)], 'straw1')
    p.poly([(-7, 2), (-18, -10), (-14, -14), (-6, -6)], 'brick1', 'brick0')
    p.oval(0, -2, 10, 7, 'straw2', 'straw1')
    p.limb([(7, -6), (9, -12)], 7, 'straw2', 'straw1')
    p.poly([(5, -15), (7, -20), (9, -16), (12, -19), (12, -14)], 'brick1')
    p.poly([(13, -13), (18, -11), (13, -9)], 'straw1')
    p.dot(10, -12, 1, INK)


def bellows(p):
    p.poly([(-16, -16), (10, -12), (18, 0), (10, 12), (-16, 16), (-10, 0)], 'wood2', 'wood1')
    p.poly([(-12, -7), (9, -5), (13, 0), (9, 5), (-12, 7), (-8, 0)], 'brick1', 'brick0')
    for x in (-5, 1, 7):
        p.line([(x, -6), (x + 2, 0), (x, 6)], INK)
    p.box(18, -3, 26, 3, 'iron1', 'iron0')
    p.limb([(-16, -14), (-23, -16)], 4, 'wood2')
    p.limb([(-16, 14), (-23, 16)], 4, 'wood2')


def lantern(p):
    p.limb([(-7, -13), (0, -18), (7, -13)], 2, 'iron1')
    p.poly([(-8, -12), (8, -12), (11, -7), (-11, -7)], 'brick1', 'brick0')
    p.box(-9, -7, 9, 12, 'straw2', 'straw1')
    p.oval(0, 3, 4, 7, 'moon1', line=False)
    p.line([(-4, -7), (-4, 12)], INK)
    p.line([(4, -7), (4, 12)], INK)
    p.box(-11, 12, 11, 17, 'brick1', 'brick0')


def basket(p):
    for x, y, c in ((-9, -5, 'brick1'), (1, -8, 'grass2'), (10, -5, 'brick1')):
        p.oval(x, y, 7, 6, c, 'brick0' if c == 'brick1' else 'grass1')
        p.line([(x, y - 6), (x + 2, y - 9)], 'wood0', 2)
    p.poly([(-20, -2), (20, -2), (15, 16), (-15, 16)], 'wood2', 'wood1')
    for y in (4, 10):
        p.line([(-17, y), (17, y)], 'wood0')
    for x in (-10, -3, 4, 11):
        p.line([(x, 0), (x, 14)], 'wood0')


def acorn(p):
    p.oval(0, 5, 10, 13, 'wood2', 'wood1')
    p.poly([(-14, -3), (-11, -12), (0, -15), (11, -12), (14, -3), (0, 0)], 'wood1', 'wood0')
    p.limb([(0, -15), (3, -19)], 3, 'wood0')
    p.line([(-5, 3), (-5, 9)], 'paper2', 2)


def turnip(p):
    for a in (-10, 0, 10):
        p.limb([(0, -6), (a, -17)], 5, 'grass2', 'grass1')
    p.poly([(-14, -3), (-10, -9), (10, -9), (14, -3), (9, 9), (0, 19), (-9, 9)], 'pig2', 'paper1')
    p.poly([(-14, -3), (-10, -9), (10, -9), (14, -3), (0, 0)], 'pig0', line=False)


def mushroom(p):
    p.poly([(-6, 0), (6, 0), (8, 17), (-8, 17)], 'paper2', 'paper1')
    p.poly([(-18, 2), (-15, -9), (-6, -16), (6, -16), (15, -9), (18, 2)], 'blue1', 'blue0')
    for x, y, r in ((-8, -6, 3), (3, -11, 2), (9, -3, 3)):
        p.dot(x, y, r, 'white')


def clover(p):
    p.limb([(0, 2), (4, 18)], 3, 'grass1', 'grass0')
    for a in range(4):
        t = math.pi / 4 + a * math.pi / 2
        p.oval(9 * math.cos(t), -3 + 9 * math.sin(t), 8, 8, 'grass2', 'grass1')
    p.dot(0, -3, 2, 'grass0')


def book(p):
    p.poly([(-24, -12), (0, -8), (24, -12), (24, 13), (0, 18), (-24, 13)], 'brick1', 'brick0')
    p.poly([(-21, -14), (0, -10), (0, 14), (-21, 10)], 'paper2', 'paper1')
    p.poly([(21, -14), (0, -10), (0, 14), (21, 10)], 'paper2', 'paper1')
    p.poly([(4, 8), (4, -2), (9, -8), (14, -3), (14, 6)], 'brick1')
    for y in (-7, -3, 1, 5):
        p.line([(-17, y), (-5, y + 2)], 'paper0')


OBJECTS = {'H1': cauldron, 'H2': weathercock, 'H3': bellows, 'H4': lantern, 'H5': basket,
           'L1': acorn, 'L2': turnip, 'L3': mushroom, 'L4': clover, 'S': book}


# the houses: 1 straw, 2 wood, 3 brick
def house(tier, chimney=0):
    def draw(p):
        wall, roof, low = [('straw2', 'straw1', 'straw1'), ('wood2', 'wood1', 'wood1'), ('brick1', 'brick0', 'brick0')][tier - 1]
        if tier == 3:
            for i in range(min(3, 1 + chimney)):
                x = 10 - i * 11
                p.box(x, -20, x + 6, -6, 'brick2', 'brick1')
        p.box(-16, -5, 16, 18, wall, low)
        if tier == 1:
            for x in range(-13, 15, 4):
                p.line([(x, -3), (x + (x // 4) % 2, 16)], 'straw0')
        elif tier == 2:
            for y in (1, 7, 13):
                p.line([(-15, y), (15, y)], 'wood0')
        else:
            for i, y in enumerate((0, 5, 10, 15)):
                p.line([(-15, y), (15, y)], 'mortar')
                for x in range(-12 + (i % 2) * 4, 15, 8):
                    p.line([(x, y), (x, y + 4)], 'mortar')
        p.poly([(-21, -4), (-9, -17), (9, -17), (21, -4)], roof if tier != 3 else 'blue0', 'wood0' if tier == 2 else None)
        if tier == 1:
            for x in range(-16, 18, 5):
                p.line([(x // 2, -16), (x, -5)], 'straw2')
        p.box(-5, 5, 5, 18, 'wood0')
        p.dot(3, 12, 1, 'straw2')
        p.box(8, 3, 13, 9, 'moon1')
        p.box(-13, 3, -8, 9, 'moon1')
    return draw


def plate(c0, c1, edge):
    """a cell-sized paper card"""
    im = Image.new('RGBA', CELL, C[INK] + (255,))
    d = ImageDraw.Draw(im)
    d.rectangle((1, 1, 62, 40), fill=C[edge] + (255,))
    d.rectangle((2, 2, 61, 39), fill=C[c0] + (255,))
    d.rectangle((2, 27, 61, 39), fill=C[c1] + (255,))
    return im


def wild_tag(im):
    w = words('WILD', 13, 'straw2')
    im.alpha_composite(w, (63 - w.width, 41 - w.height))
    return im


def bend(im, sx, sy, turn, foot):
    """squash about the foot line and turn about the middle, nearest px"""
    w, h = im.size
    big = Image.new('RGBA', (w * 2, h * 2))
    big.paste(im, (w // 2, h // 2))
    cx, cy = w, h // 2 + foot
    t = math.radians(turn)
    c, s = math.cos(t), math.sin(t)
    my = h
    # output -> input
    a = (c / sx, s / sx, cx - c / sx * cx - s / sx * my, -s / sy, c / sy, cy + (-cy) / sy * 1 + 0)
    # squash about (cx, cy) after turning about (cx, my)
    def inv(x, y):
        x, y = cx + (x - cx) / sx, cy + (y - cy) / sy
        dx, dy = x - cx, y - my
        return cx + c * dx + s * dy, my - s * dx + c * dy
    x0, y0 = inv(0, 0)
    x1, y1 = inv(1, 0)
    x2, y2 = inv(0, 1)
    del a
    return big.transform(big.size, Image.AFFINE, (x1 - x0, x2 - x0, x0, y1 - y0, y2 - y0, y0), Image.NEAREST)


def motion():
    """symbolMotion.ts + symbols/motion: a landing (39 drawings), a win (48) and an idle (36) for every object"""
    frames, rows, seen = [], {}, {}
    ease = lambda u: u * u * (3 - 2 * u)

    def row(name, im, sx, sy, turn, dx, dy):
        key = (name, round(sx, 2), round(sy, 2), round(turn))
        if key not in seen:
            b = bend(im, sx, sy, turn, 39)
            bb = b.getbbox()
            k = f'bh{name}m{len(frames)}'
            frames.append((k, b, (64, 42)))
            seen[key] = (k[2:], bb[2] - bb[0], bb[3] - bb[1], 64 - bb[0], 42 - bb[1])
        return [*seen[key], dx, dy]

    for name, fn in OBJECTS.items():
        im = obj(fn)
        sway = {'H2': 26, 'H4': 22, 'L4': 30, 'L1': 16}.get(name, 12)
        land = []
        for i in range(39):
            if i < 3:
                s = (0.72, 0.84, 0.96)[i]
                land.append(row(name, im, 2 - s, s, 0, 0, 0))
            elif i < 23:
                u = (i - 2) / 21
                up = 4 * u * (1 - u)
                land.append(row(name, im, 1 - 0.06 * up, 1 + 0.08 * up, sway * math.sin(u * 2 * math.pi) * 0.8, 0, -round(12 * up)))
            else:
                u = (i - 23) / 15
                s = 1 - 0.3 * math.exp(-4 * u) * math.cos(u * 9)
                land.append(row(name, im, 2 - s if u < 1 else 1, s if u < 1 else 1, 0 if u >= 1 else sway * 0.4 * math.sin(u * 12) * (1 - u), 0, 0))
        win = [row(name, im, 1, 1, 0, 0, 0)]
        for i in range(1, 48):
            t = i / 30
            if t < 1.267:
                u = (t % 0.507) / 0.507
                n = int(t / 0.507)
                up = 4 * u * (1 - u)
                s = 1 + 0.12 * up - (0.24 * (1 - u / 0.12) if u < 0.12 else 0) - (0.2 * (u - 0.9) / 0.1 if u > 0.9 else 0)
                win.append(row(name, im, 2 - s, s, (1 if n % 2 == 0 else -1) * sway * math.sin(u * math.pi), 0, -round(13 * up)))
            else:
                u = (t - 1.267) / 0.3
                s = 1 - 0.26 * math.exp(-4 * u) * math.cos(u * 8)
                win.append(row(name, im, 2 - s, s, 0, 0, 0) if u < 1 else row(name, im, 1, 1, 0, 0, 0))
        idle = [row(name, im, 1 + 0.04 * math.sin(u * 2 * math.pi) * (1 - u), 1 - 0.05 * math.sin(u * 2 * math.pi) * (1 - u), sway * 0.6 * ease(min(1, u * 3)) * math.sin(u * 4 * math.pi) * (1 - u), 0, 0)
                for u in (i / 35 for i in range(36))]
        # an act passes no more than 10 px a drawing
        for act in (land, win):
            for i in range(1, len(act)):
                act[i][6] = max(act[i - 1][6] - 10, min(act[i - 1][6] + 10, act[i][6]))
        land[-1] = row(name, im, 1, 1, 0, 0, 0)
        win[-1] = row(name, im, 1, 1, 0, 0, 0)
        idle[-1] = row(name, im, 1, 1, 0, 0, 0)
        rows |= {f'{name}_d': land, f'{name}_w': win, f'{name}_j': idle}

    sheet(frames, 'symbols/motion')
    body = '\n'.join(f"\t{k}: [{', '.join('[' + repr(r[0]) + ', ' + ', '.join(str(int(v)) for v in r[1:]) + ']' for r in v)}]," for k, v in rows.items())
    (APP / 'src/game/symbolMotion.ts').write_text(
        '/** Written by design/build_interim_art.py: do not edit.\n'
        ' *  <symbol>_<w win | d reel stop | j idle>: one row per 1/30 s: key without "bh", width, height, anchor x, anchor y, offset x, offset y (art px). */\n'
        'export type MotionRow = readonly [string, number, number, number, number, number, number];\n'
        f'export const SYMBOL_MOTION: Record<string, readonly MotionRow[]> = {{\n{body}\n}};\n', encoding='utf-8', newline='\n')


HOUSE_ACTS = {'build': 12, 'shake': 8, 'fall': 14, 'win': 16}


def houses():
    """houses/houses: bhHouse<tier>_still0, _build, _shake, _fall, _win, _chimney1.., each a whole cell or more, anchored on the cell's centre"""
    frames = []
    for tier in (1, 2, 3):
        card = plate('grass2', 'grass1', 'paper1')
        art = obj(house(tier))

        def put(b, extra=None):
            im = Image.new('RGBA', (128, 84))
            im.alpha_composite(card, (32, 21))
            im.alpha_composite(b if b.size == (128, 84) else b)
            if extra:
                extra(im)
            tag = words('WILD', 13, 'straw2')
            im.alpha_composite(tag, (32 + 63 - tag.width, 21 + 41 - tag.height))
            return im

        add = lambda act, i, im: frames.append((f'bhHouse{tier}_{act}{i}', im, (64, 42)))
        still = bend(art, 1, 1, 0, 39)
        add('still', 0, put(still))
        for c in (1, 2):
            if tier == 3:
                add('chimney', c, put(bend(obj(house(3, c)), 1, 1, 0, 39)))
        # a pop-up page: folds up out of the card, over its height, and settles
        for i, (sx, sy) in enumerate([(1.1, .08), (1.12, .2), (1.1, .42), (1.02, .7), (.94, 1.0), (.9, 1.18), (.94, 1.12), (1.04, .94), (1.08, .88), (1.02, .98), (.99, 1.03), (1, 1)]):
            add('build', i, put(bend(art, sx, sy, 0, 39)))
        # the wind comes from the right: it leans left, back, left
        for i, t in enumerate((-4, -8, -11, -9, -11, -7, 3, 0)):
            add('shake', i, put(bend(art, 1, 1 - abs(t) * .006, t, 39)))
        rnd = random.Random(tier)
        a = np.asarray(art)
        ys, xs = np.nonzero(a[..., 3])
        bw, bh = ((3, 7), (11, 4), (6, 4))[tier - 1]
        cells = sorted({(x // bw, y // bh) for x, y in zip(xs, ys)})
        speed = {c: (-rnd.uniform(1.6, 4.4), rnd.uniform(-2.6, .4), rnd.uniform(0, 3)) for c in cells}
        for i in range(HOUSE_ACTS['fall']):
            im = Image.new('RGBA', (128, 84))
            for (cx, cy) in cells:
                vx, vy, late = speed[(cx, cy)]
                t = max(0, i - late)
                if t > 10:
                    continue
                piece = art.crop((cx * bw, cy * bh, cx * bw + bw, cy * bh + bh))
                if t:
                    piece = piece.rotate(rnd.choice((0, 90, 180)), expand=True)
                x = round(32 + cx * bw + vx * t)
                y = round(21 + cy * bh + vy * t + .22 * t * t)
                if -8 < x < 128 and -8 < y < 84:
                    im.alpha_composite(piece, (max(0, x), max(0, y)))
            add('fall', i, im)
        for i in range(HOUSE_ACTS['win']):
            u = i / HOUSE_ACTS['win']
            s = 1 + .1 * math.sin(u * 4 * math.pi) * (1 - u)
            add('win', i, put(bend(art, 2 - s, s, 5 * math.sin(u * 4 * math.pi) * (1 - u), 39)))
    sheet(frames, 'houses/houses')


def cards():
    for name, c in (('high', ('sky2', 'paper2', 'straw1')), ('low', ('paper2', 'paper1', 'paper0')), ('scatter', ('wolf2', 'wolf1', 'straw2'))):
        save(plate(*c).crop((1, 1, 63, 41)), f'cards/{name}.png')
    for name, fn in OBJECTS.items():
        save(obj(fn), f'symbols/{name}.png')
    w = plate('grass2', 'grass1', 'straw2')
    w.alpha_composite(obj(house(3)))
    save(wild_tag(w), 'symbols/W.png')
    for t, n in ((1, 'straw'), (2, 'wood'), (3, 'brick')):
        w = plate('grass2', 'grass1', 'paper1')
        w.alpha_composite(obj(house(t)))
        save(wild_tag(w), f'symbols/{n}.png')


# ── figures ───────────────────────────────────────────────────────────────
BOX = (240, 230, 120, 212)


def pig(who, **q):
    """1 the sleepy one, 2 the bookish one, 3 the bricklayer. 150 px tall on both feet, looking right"""
    f = {'aL': 0, 'aR': 0, 'blink': 0, 'mouth': 0, 'head': 0, 'hop': 0, 'sy': 1, 'lean': 0, 'step': 0, **q}
    p = Pen(*BOX, {'sy': f['sy'], 'sx': 1 + (1 - f['sy']) * .5, 'lean': f['lean'], 'dy': -f['hop']})
    cloth, dark = (('blue1', 'blue0'), ('grass2', 'grass1'), ('brick1', 'brick0'))[who - 1]
    # tail
    p.limb([(-34, -52), (-43, -56), (-42, -64), (-36, -62)], 4, 'pig1', 'pig0')
    # the far arm
    arm = lambda sx, a, n: [(sx, -76), (sx + n * 20 * math.cos(a), -76 + 20 * math.sin(a)), (sx + n * 34 * math.cos(a + .25 * (1 if a > 0 else -1)), -76 + 34 * math.sin(a + .25 * (1 if a > 0 else -1)))]
    down = math.radians(62)
    a = down - f['aL'] * math.radians(140)
    far = arm(-24, a, -1)
    p.limb(far, 15, 'pig1', 'pig0')
    p.oval(*far[-1], 8, 8, 'pig1', 'pig0')
    for s in (-1, 1):
        k = f['step'] * s
        p.limb([(s * 15, -28), (s * 16 + k, -10)], 21, 'pig1', 'pig0')
        p.poly([(s * 16 - 13 + k, -13), (s * 16 + 9 + k, -13), (s * 16 + 17 + k, -4), (s * 16 + 17 + k, 0), (s * 16 - 13 + k, 0)], 'wood1', 'wood0')
    p.oval(0, -56, 36, 35, 'pig1', 'pig0')
    # clothes
    p.poly([(-35, -60), (35, -60), (36, -46), (28, -28), (14, -22), (-14, -22), (-28, -28), (-36, -46)], cloth, dark)
    if who == 1:
        p.box(-16, -78, 20, -52, 'blue1', 'blue0')
        p.limb([(-16, -76), (-22, -86)], 5, 'blue1')
        p.limb([(20, -76), (24, -86)], 5, 'blue1')
        p.dot(-12, -73, 2, 'straw2')
        p.dot(16, -73, 2, 'straw2')
        p.box(-22, -44, -10, -32, 'straw1')
    elif who == 2:
        p.poly([(-34, -62), (-28, -84), (-6, -88), (4, -60)], 'grass2', 'grass1')
        p.poly([(34, -62), (30, -84), (14, -88), (4, -60)], 'grass2', 'grass1')
        p.poly([(-4, -86), (16, -86), (8, -80)], 'brick1')
        p.dot(4, -52, 2, 'straw2')
        p.dot(4, -40, 2, 'straw2')
    else:
        p.poly([(-26, -72), (30, -72), (32, -28), (-24, -28)], 'paper1', 'paper0')
        p.box(-4, -50, 20, -36, 'paper2', 'paper1')
        p.limb([(-22, -84), (8, -80), (28, -84)], 9, 'brick1', 'brick0')
    # head
    h = f['head']
    hx, hy = 5 + h, -112 + abs(h) * .3
    p.poly([(hx - 30, hy - 14), (hx - 30, hy - 36), (hx - 8, hy - 26)], 'pig1', 'pig0')
    p.oval(hx, hy, 34, 29, 'pig1', 'pig0')
    p.poly([(hx + 8, hy - 26), (hx + 28, hy - 37), (hx + 27, hy - 14)], 'pig1', 'pig0')
    p.oval(hx + 27, hy + 4, 14, 11, 'pig2', 'pig1')
    p.oval(hx + 24, hy + 4, 2, 4, 'pig0', line=False)
    p.oval(hx + 33, hy + 4, 2, 4, 'pig0', line=False)
    p.oval(hx - 9, hy + 9, 6, 4, 'pig0', line=False)
    for ex in (-1, 17):
        if f['blink'] == 2:
            p.line([(hx + ex - 4, hy - 5), (hx + ex + 4, hy - 5)], INK, 2)
        else:
            r = 6 if f['blink'] == 0 else 3
            p.oval(hx + ex, hy - 6, 5, r, 'white')
            p.dot(hx + ex + 1, hy - 5, 2, INK)
    if who == 1 and f['blink'] == 0:
        for ex in (-1, 17):   # heavy lids
            p.box(hx + ex - 5, hy - 13, hx + ex + 5, hy - 8, 'pig1', line=False)
            p.line([(hx + ex - 5, hy - 7), (hx + ex + 5, hy - 7)], INK)
    if f['mouth'] == 1:
        p.poly([(hx + 4, hy + 15), (hx + 24, hy + 17), (hx + 14, hy + 26)], 'brick0')
    elif f['mouth'] == 2:
        p.line([(hx + 6, hy + 22), (hx + 13, hy + 18), (hx + 20, hy + 22)], INK, 2)
    else:
        p.line([(hx + 5, hy + 16), (hx + 12, hy + 20), (hx + 20, hy + 18)], INK, 2)
    if who == 1:
        p.poly([(hx - 40, hy - 19), (hx + 34, hy - 23), (hx + 32, hy - 29), (hx - 38, hy - 26)], 'straw2', 'straw1')
        p.poly([(hx - 22, hy - 26), (hx - 14, hy - 41), (hx + 12, hy - 42), (hx + 20, hy - 28)], 'straw2', 'straw1')
        p.line([(hx - 20, hy - 29), (hx + 18, hy - 31)], 'brick1', 3)
        p.line([(hx + 18, hy + 18), (hx + 34, hy + 24)], 'straw1', 2)
    elif who == 2:
        for ex in (-1, 17):
            p.line([(hx + ex + 8 * math.cos(t * math.pi / 8), hy - 6 + 8 * math.sin(t * math.pi / 8)) for t in range(17)], INK, 2)
        p.poly([(hx - 30, hy - 22), (hx - 22, hy - 38), (hx + 8, hy - 41), (hx + 22, hy - 28), (hx - 2, hy - 24)], 'wolf2', 'wolf1')
        p.limb([(hx - 32, hy - 2), (hx - 14, hy - 14)], 4, 'straw2', 'straw1')
    else:
        p.poly([(hx - 32, hy - 20), (hx - 2, hy - 42), (hx + 30, hy - 24)], 'paper2', 'paper1')
        p.poly([(hx - 34, hy - 18), (hx + 32, hy - 22), (hx + 30, hy - 29), (hx - 30, hy - 26)], 'paper1', 'paper0')
        for x in (-16, -4, 8):
            p.line([(hx + x, hy - 24), (hx + x + 8, hy - 25)], 'iron1')
    # the near arm, and what it holds
    b = down - f['aR'] * math.radians(140)
    near = arm(26, b, 1)
    p.limb(near, 15, cloth if who == 2 else 'pig1', dark if who == 2 else 'pig0')
    hxy = near[-1]
    if who == 3:
        p.limb([hxy, (hxy[0] + 9, hxy[1] - 12)], 4, 'wood2', 'wood1')
        p.poly([(hxy[0] + 4, hxy[1] - 12), (hxy[0] + 18, hxy[1] - 12), (hxy[0] + 12, hxy[1] - 27)], 'iron2', 'iron1')
    p.oval(*hxy, 8, 8, 'pig1', 'pig0')
    return p.im


def wolf(**q):
    """170 px tall, looking left"""
    f = {'arm': 0, 'puff': 0, 'mouth': 0, 'blink': 0, 'lean': 0, 'sy': 1, 'head': 0, 'hop': 0, **q}
    w, hh, ox, oy = BOX
    p = Pen(w, hh, ox, oy, {'sy': f['sy'], 'sx': 1 + (1 - f['sy']) * .5, 'lean': f['lean'], 'dy': -f['hop']})
    p.limb([(26, -50), (48, -46), (56, -28), (50, -16)], 17, 'wolf1', 'wolf0')
    p.oval(51, -15, 8, 9, 'wolf3', 'wolf2')
    a = math.radians(66) - f['arm'] * math.radians(150)
    arm = lambda sx, n: [(sx, -98), (sx + n * 24 * math.cos(a), -98 + 24 * math.sin(a)), (sx + n * 44 * math.cos(a), -98 + 44 * math.sin(a))]
    far = arm(22, 1)
    p.limb(far, 13, 'wolf1', 'wolf0')
    p.oval(*far[-1], 8, 7, 'wolf1', 'wolf0')
    for s in (-1, 1):
        p.limb([(s * 13, -46), (s * 20, -26), (s * 15, -8)], 15, 'wolf2', 'wolf1')
        p.oval(s * 15 - 6, -5, 14, 5, 'wolf2', 'wolf1')
    g = 1 + .45 * f['puff']
    p.oval(0, -78, 27 * g, 40 + 5 * f['puff'], 'wolf2', 'wolf1')
    p.oval(-6, -72, 17 * g, 28 + 4 * f['puff'], 'wolf3', line=False)
    p.poly([(-26, -56), (26, -56), (24, -36), (4, -28), (-4, -28), (-22, -36)], 'wood1', 'wood0')
    p.box(-4, -46, 8, -36, 'brick1')
    h = f['head']
    x, y = -4 + h, -134
    p.poly([(x - 4, y - 18), (x + 2, y - 42), (x + 14, y - 20)], 'wolf1', 'wolf0')
    p.poly([(x + 10, y - 18), (x + 24, y - 40), (x + 28, y - 12)], 'wolf2', 'wolf1')
    p.oval(x + 4, y, 27, 24, 'wolf2', 'wolf1')
    if f['mouth'] == 1:     # blowing: a round mouth at the end of a short snout
        p.poly([(x - 10, y - 10), (x - 40, y - 4), (x - 44, y + 6), (x - 38, y + 14), (x - 8, y + 18)], 'wolf3', 'wolf2')
        p.oval(x - 43, y + 5, 4, 7, 'brick0')
    elif f['mouth'] == 2:   # jaws open
        p.poly([(x - 6, y - 10), (x - 48, y - 12), (x - 48, y - 3), (x - 8, y + 6)], 'wolf3', 'wolf2')
        p.poly([(x - 8, y + 6), (x - 40, y + 14), (x - 34, y + 22), (x - 4, y + 18)], 'wolf3', 'wolf2')
        p.poly([(x - 8, y + 4), (x - 40, y - 1), (x - 34, y + 13)], 'brick0')
        for t in (-38, -28, -18):
            p.poly([(x + t, y - 2), (x + t + 5, y - 1), (x + t + 2, y + 5)], 'white', line=False)
    else:
        p.poly([(x - 6, y - 10), (x - 46, y - 2), (x - 48, y + 6), (x - 40, y + 12), (x - 4, y + 18)], 'wolf3', 'wolf2')
        p.line([(x - 42, y + 7), (x - 20, y + 10), (x - 10, y + 6)], INK, 2)
        p.poly([(x - 30, y + 9), (x - 25, y + 9), (x - 28, y + 15)], 'white', line=False)
    p.oval(x - 46, y - 3 - (8 if f['mouth'] == 2 else 0), 5, 4, 'ink1')
    if f['puff'] > .3:
        p.oval(x - 12, y + 10, 13 * f['puff'] + 4, 11 * f['puff'] + 4, 'wolf3', 'wolf2')
    for ex in (-10, 6):
        if f['blink'] == 2:
            p.line([(x + ex - 4, y - 8), (x + ex + 4, y - 8)], INK, 2)
        else:
            p.oval(x + ex, y - 8, 5, 5 if f['blink'] == 0 else 2, 'moon1')
            p.dot(x + ex - 2, y - 7, 1, INK)
    p.line([(x - 17, y - 18), (x - 5, y - 13)], INK, 3)
    p.line([(x + 12, y - 17), (x + 2, y - 13)], INK, 3)
    near = arm(-24, -1)
    p.limb(near, 13, 'wolf2', 'wolf1')
    p.oval(*near[-1], 8, 7, 'wolf2', 'wolf1')
    return p.im


def tween(keys, n):
    """keys: [(u, {pose})] -> n poses, eased between"""
    out = []
    names = {k for _, d in keys for k in d}
    for i in range(n):
        u = i / (n - 1)
        j = max(k for k in range(len(keys)) if keys[k][0] <= u + 1e-9)
        a, b = keys[j], keys[min(j + 1, len(keys) - 1)]
        t = 0 if b[0] == a[0] else (u - a[0]) / (b[0] - a[0])
        t = t * t * (3 - 2 * t)
        d = {}
        for k in names:
            base = 1 if k == 'sy' else 0
            x, y = a[1].get(k, base), b[1].get(k, base)
            d[k] = (x if t < .5 else y) if k in ('blink', 'mouth') else x + (y - x) * t
        out.append(d)
    return out


CREW = {
    'idle_blink': [{}, {'blink': 1}, {'blink': 2}],
    'watch': tween([(0, {}), (.4, {'sy': .94, 'lean': -4}), (1, {'lean': 10, 'aR': .45, 'aL': .2, 'head': 4})], 12),
    'command': tween([(0, {}), (.25, {'aR': 1, 'sy': .95, 'lean': -10, 'head': -3}), (.4, {'aR': .1, 'lean': 16, 'sy': .93, 'mouth': 1}), (.6, {'aR': .6, 'lean': 4, 'mouth': 1}), (1, {})], 16),
    'upgrade': tween([(0, {}), (.2, {'sy': .9}), (.45, {'aR': 1.1, 'aL': 1, 'hop': 10, 'sy': 1.03, 'mouth': 1}), (.6, {'aR': 1, 'aL': .9, 'sy': .93, 'mouth': 1}), (.8, {'aR': 1, 'aL': .9, 'mouth': 1}), (1, {})], 16),
    'win_small': tween([(0, {}), (.25, {'sy': .93, 'aR': .3}), (.5, {'aR': .95, 'hop': 4, 'mouth': 1, 'head': 3}), (.75, {'aR': .8, 'mouth': 1, 'head': -2}), (1, {})], 15),
    'win_big': tween([(0, {}), (.15, {'sy': .88}), (.35, {'aR': 1.15, 'aL': 1.1, 'hop': 14, 'sy': 1.04, 'mouth': 1}), (.5, {'aR': 1, 'aL': 1, 'sy': .9, 'mouth': 1, 'lean': 6}), (.7, {'aR': 1.15, 'aL': 1.1, 'hop': 12, 'mouth': 1, 'lean': -6}), (.85, {'sy': .92, 'aR': .6, 'aL': .6, 'mouth': 1}), (1, {})], 16),
    'win_big_low': tween([(0, {}), (.2, {'sy': .9}), (.45, {'aR': .5, 'aL': .5, 'mouth': 1, 'lean': 8, 'head': 4}), (.7, {'aR': .5, 'aL': .5, 'mouth': 1, 'lean': -8, 'head': -4}), (1, {})], 15),
    'sigh': tween([(0, {}), (.25, {'sy': 1.02, 'head': -2}), (.55, {'sy': .92, 'lean': 6, 'head': 6, 'blink': 2, 'mouth': 2}), (.8, {'sy': .93, 'head': 4, 'mouth': 2, 'blink': 1}), (1, {})], 15),
    'flourish': tween([(0, {}), (.2, {'aR': .5, 'head': -4}), (.45, {'aR': .9, 'lean': -6, 'head': -5, 'blink': 2}), (.7, {'aR': .5, 'aL': .5, 'lean': 6, 'head': 5, 'mouth': 1}), (1, {})], 15),
}
WOLF = {
    'idle': tween([(0, {}), (.5, {'sy': .985, 'head': -1}), (.9, {'blink': 2}), (1, {})], 8),
    # a long breath in: the belly and the cheeks fill, he leans back
    'inhale': tween([(0, {}), (.2, {'sy': .96, 'lean': 4, 'mouth': 2}), (1, {'puff': 1, 'lean': -20, 'arm': .35, 'mouth': 2, 'head': 6, 'sy': 1.03})], 14),
    'blow': tween([(0, {'puff': 1, 'lean': -20, 'arm': .35, 'mouth': 1, 'head': 6, 'sy': 1.03}), (.15, {'puff': 1, 'lean': 18, 'mouth': 1, 'head': -8, 'sy': .97, 'arm': .1}), (.8, {'puff': .45, 'lean': 22, 'mouth': 1, 'head': -9, 'sy': .95}), (1, {'puff': 0, 'lean': 10, 'mouth': 0, 'sy': .96})], 16),
    # out of breath: something is still standing
    'huffed': tween([(0, {'lean': 10, 'sy': .96}), (.3, {'sy': .88, 'lean': 16, 'mouth': 2, 'blink': 1, 'head': -4}), (.6, {'sy': .93, 'lean': 12, 'mouth': 2, 'blink': 2}), (.8, {'sy': .9, 'lean': 10, 'mouth': 2, 'blink': 1}), (1, {})], 16),
    # everything fell
    'laugh': tween([(0, {'lean': 10}), (.25, {'mouth': 2, 'lean': -8, 'arm': .5, 'hop': 4}), (.5, {'mouth': 2, 'sy': .94, 'arm': .4}), (.75, {'mouth': 2, 'lean': -8, 'arm': .5, 'hop': 4}), (1, {})], 16),
    'howl': tween([(0, {}), (.3, {'sy': .93, 'lean': 6}), (.6, {'lean': -24, 'mouth': 2, 'blink': 2, 'head': 8, 'arm': .6}), (.85, {'lean': -24, 'mouth': 2, 'blink': 2, 'head': 8, 'arm': .6}), (1, {})], 18),
}


# ── scenes ────────────────────────────────────────────────────────────────
SKY = {
    'mg': (('sky0', 'sky1', 'sky2'), ('grass0', 'grass1', 'grass2'), None),
    'fg': (('night1', 'wolf2', 'mortar'), ('grass0', 'grass1', 'grass1'), 'moon0'),
    'sfg': (('brick0', 'brick2', 'mortar'), ('wood0', 'wood1', 'wood2'), 'moon1'),
    'mfg': (('night0', 'wolf0', 'wolf1'), ('night0', 'night1', 'night2'), 'moon1'),
    'load': (('sky0', 'sky1', 'sky2'), ('grass0', 'grass1', 'grass2'), None),
}


def tree_crown(dark=False):
    p = Pen(110, 92, 55, 50)
    a, b = ('grass1', 'grass0') if not dark else ('night2', 'night1')
    for x, y, r in ((-28, 10, 24), (26, 12, 24), (0, -12, 30), (0, 16, 26)):
        p.oval(x, y, r, r * .9, a, b)
    for x, y in ((-20, 2), (14, -18), (24, 16), (-4, 22)):
        p.dot(x, y, 4, 'brick1' if not dark else 'wolf3')
    return p.im


def sails(i):
    p = Pen(100, 100, 50, 50)
    for k in range(4):
        t = math.radians(i * 15 + k * 90)
        c, s = math.cos(t), math.sin(t)
        q = lambda u, v: (u * c - v * s, u * s + v * c)
        p.limb([(0, 0), q(44, 0)], 3, 'wood1')
        p.poly([q(12, 1), q(44, 1), q(44, 13), q(12, 11)], 'paper2', 'paper1')
        for u in (20, 28, 36):
            p.line([q(u, 2), q(u, 11)], 'paper0')
    p.oval(0, 0, 5, 5, 'brick1')
    return p.im


def scene(name, w, h):
    (s0, s1, s2), (g0, g1, g2), moon = SKY[name]
    p = Pen(w, h, 0, 0)
    d = ImageDraw.Draw(p.im)
    port = h > w
    hor = round(h * (.62 if port else .66))
    d.rectangle((0, 0, w, h), fill=C[s2] + (255,))
    # torn paper bands of sky
    for c, base in ((s1, .46), (s0, .24)):
        pts = [(x, h * base * (.8 if port else 1) + 7 * math.sin(x / 31 + base * 9) + 3 * math.sin(x / 9)) for x in range(0, w + 4, 4)]
        d.polygon([(0, 0), *[(x, y + 3) for x, y in pts], (w, 0)], fill=C['paper2' if name in ('mg', 'load') else s2] + (255,))
        d.polygon([(0, 0), *pts, (w, 0)], fill=C[c] + (255,))
    if moon:
        r = 46 if name == 'mfg' else 26
        x, y = (w * .9, h * .17) if not port else (w * .8, h * .1)
        p.oval(x, y, r, r, moon)
        for dx, dy, q in ((-.4, -.2, .2), (.2, .35, .15), (.3, -.35, .12)):
            p.oval(x + dx * r, y + dy * r, q * r, q * r, 'paper1', line=False)
    else:
        for x, y in ((.12, .1), (.88, .08), (.55, .14)):
            for k, (dx, dy, r) in enumerate(((-16, 4, 12), (0, -2, 16), (17, 4, 11))):
                p.oval(w * x + dx, h * y + dy, r, r * .7, 'white', line=False)
    # cut-paper hills, each with a pale edge
    for c, y, a, f in ((g0, hor - 34, 16, 70), (g1, hor - 8, 11, 48), (g2, hor + 22, 7, 90)):
        pts = [(x, y + a * math.sin(x / f + y)) for x in range(0, w + 4, 4)]
        d.polygon([(0, h), *[(x, v - 3) for x, v in pts], (w, h)], fill=C['paper2' if name in ('mg', 'load') else g1] + (255,))
        d.polygon([(0, h), *pts, (w, h)], fill=C[c] + (255,))
    # the tree's trunk (left), the mill (right): their crown and sails move (Background.svelte)
    ty = hor + 30
    tx = w * (.1 if not port else .14)
    p.poly([(tx - 8, ty), (tx - 5, ty - 80), (tx + 6, ty - 80), (tx + 10, ty)], 'wood1', 'wood0')
    mx = w * (.915 if not port else .87)
    p.poly([(mx - 26, ty + 4), (mx - 16, ty - 92), (mx + 16, ty - 92), (mx + 26, ty + 4)], 'paper2' if name != 'mfg' else 'wolf3', 'paper1' if name != 'mfg' else 'wolf2')
    p.poly([(mx - 21, ty - 90), (mx, ty - 114), (mx + 21, ty - 90)], 'brick1', 'brick0')
    p.box(mx - 7, ty - 24, mx + 7, ty + 3, 'wood0')
    p.box(mx - 5, ty - 62, mx + 5, ty - 50, 'moon1' if moon else 'sky0')
    # a fence on both sides, clear of the middle
    for x0, x1 in ((0, w * .2), (w * .8, w)):
        for x in range(int(x0) + 4, int(x1), 15):
            p.poly([(x, hor + 50), (x, hor + 28), (x + 4, hor + 23), (x + 8, hor + 28), (x + 8, hor + 50)], 'white' if name in ('mg', 'load') else 'wolf3', 'paper1' if name in ('mg', 'load') else 'wolf2')
        p.box(x0, hor + 32, x1, hor + 35, 'paper2' if name in ('mg', 'load') else 'wolf3')
    if port:
        d.polygon([(0, h * .8), (w, h * .77), (w, h), (0, h)], fill=C[g1] + (255,))
    if port or name == 'load':   # no moving parts on these: the picture carries them
        cr, sa = tree_crown(name == 'mfg'), sails(1)
        p.im.alpha_composite(cr, (max(0, int(tx - 55)), int(ty - 150)))
        x0 = int(mx - 50)
        cut = sa.crop((0, 0, min(100, w - x0), 100))
        p.im.alpha_composite(cut, (x0, int(ty - 146)))
    return p.im


def scenes():
    for name in SKY:
        save(scene(name, 512, 300), f'scene/{name}.png')
        save(scene(name, 292, 512), f'scene/{name}_port.png')
    sheet([(f'bhSails{i}', sails(i), (50, 50)) for i in range(6)], 'scene/sails')
    save(tree_crown(), 'scene/crown.png')
    save(tree_crown(True), 'scene/crown_night.png')


# ── frame, plates, words ──────────────────────────────────────────────────
def frame():
    """a cloth-bound book cover: 358x250, opening 320x210 at (19, 20)"""
    im = Image.new('RGBA', (358, 250), C[INK] + (255,))
    d = ImageDraw.Draw(im)
    for i, c in ((1, 'brick0'), (2, 'brick1'), (3, 'brick2'), (4, 'brick1'), (12, 'brick0'), (13, 'paper0'), (14, 'paper2'), (16, 'paper1'), (17, 'paper0'), (18, INK)):
        d.rectangle((i, i, 357 - i, 249 - i), fill=C[c] + (255,))
    for x in range(10, 350, 8):   # stitches
        for y in (8, 241):
            d.rectangle((x, y, x + 3, y), fill=C['straw2'] + (255,))
    for y in range(10, 242, 8):
        for x in (8, 349):
            d.rectangle((x, y, x, y + 3), fill=C['straw2'] + (255,))
    for cx, sx in ((0, 1), (357, -1)):   # metal corners
        for cy, sy in ((0, 1), (249, -1)):
            d.polygon([(cx, cy), (cx + sx * 24, cy), (cx, cy + sy * 24)], fill=C[INK] + (255,))
            d.polygon([(cx + sx, cy + sy), (cx + sx * 21, cy + sy), (cx + sx, cy + sy * 21)], fill=C['straw1'] + (255,))
            d.polygon([(cx + sx * 3, cy + sy * 3), (cx + sx * 15, cy + sy * 3), (cx + sx * 3, cy + sy * 15)], fill=C['straw2'] + (255,))
    im.paste((0, 0, 0, 0), (19, 20, 339, 230))
    return im


def panel(w, h, rim, face, hi=None, thick=3):
    im = Image.new('RGBA', (w, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.rounded_rectangle((0, 0, w - 1, h - 1), 3, fill=C[INK] + (255,))
    d.rounded_rectangle((1, 1, w - 2, h - 2), 2, fill=C[rim] + (255,))
    d.rectangle((thick, thick, w - 1 - thick, h - 1 - thick), fill=C[INK] + (255,))
    d.rectangle((thick + 1, thick + 1, w - 2 - thick, h - 2 - thick), fill=C[face] + (255,))
    if hi:
        d.line((thick + 1, thick + 1, w - 2 - thick, thick + 1), fill=C[hi] + (255,))
    return im


def ui():
    save(frame(), 'ui/frame.png')
    save(panel(207, 60, 'straw2', 'brick0', 'brick1', 4), 'ui/win_plate.png')
    save(panel(190, 120, 'straw2', 'wood0', 'wood1', 4), 'ui/result.png')
    save(panel(56, 64, 'straw2', 'wood0', 'wood1'), 'ui/spins.png')
    save(panel(56, 40, 'straw2', 'brick0', 'brick1'), 'ui/mult.png')
    for name, t, size, k in (('big_win', 'BIG WIN', 33, 1), ('super_win', 'SUPER WIN', 33, 1), ('mega_win', 'MEGA WIN', 33, 1), ('max_win', 'MAX WIN', 33, 1),
                             ('straw_night', 'STRAW NIGHT', 33, 1), ('brick_night', 'BRICK NIGHT', 33, 1), ('wolf_moon', 'WOLF MOON', 33, 1)):
        fill, low = {'brick_night': ('brick2', 'brick1'), 'wolf_moon': ('moon1', 'wolf3')}.get(name, ('straw2', 'straw1'))
        save(words(t, size, fill, k=k, low=low), f'ui/word_{name}.png')
    a, b = words('BRICK', 39, 'brick2', k=1, low='brick1'), words('HOGS', 39, 'pig2', k=1, low='pig1')
    logo = Image.new('RGBA', (120, 69))
    logo.alpha_composite(a, ((120 - a.width) // 2, 2))
    logo.alpha_composite(b, ((120 - b.width) // 2, 36))
    save(logo, 'ui/logo.png')
    # menu pictures
    def group(tiers, moon=False, w=92):
        im = Image.new('RGBA', (w, 72))
        p = Pen(w, 72, 0, 0)
        if moon:
            p.oval(w / 2, 28, 26, 26, 'moon1', 'moon0')
        im.alpha_composite(p.im)
        n = len(tiers)
        for i, t in enumerate(tiers):
            im.alpha_composite(obj(house(t)), (round((w - 64) * (i / max(1, n - 1) if n > 1 else .5)), 28 - (i % 2) * 9))
        return im
    save(group([1, 3], w=84), 'ui/buy_bonus.png')
    save(group([3, 3, 3]), 'ui/buy_super.png')
    save(group([3, 3, 3, 3], True), 'ui/buy_mega.png')
    save(group([1, 2], w=84), 'ui/buy_building_day.png')
    p = Pen(76, 70, 0, 0)
    for x, y in ((20, 46), (52, 24)):
        p.oval(x, y, 11, 9, 'wolf2', 'wolf1')
        for k in (-10, -3, 4, 11):
            p.oval(x + k, y - 13 + abs(k) * .4, 3, 5, 'wolf2', 'wolf1')
    save(p.im, 'ui/buy_wolf_tracks.png')
    big = lambda im: im.resize((96, 96), 0)
    for name, rim, face, hi in (('frame_panel', 'paper1', 'ink1', 'wood0'), ('frame_card', 'paper0', 'wood0', 'wood1'), ('frame_card_top', 'straw1', 'wood0', 'wood1'), ('frame_card_lit', 'straw2', 'wood1', 'wood2'),
                                ('btn_main', 'brick0', 'brick1', 'brick2'), ('btn_main_lit', 'brick1', 'brick2', 'mortar'), ('btn_steel', 'paper0', 'wood1', 'wood2'), ('btn_steel_lit', 'paper1', 'wood2', 'paper0')):
        save(big(panel(24, 24, rim, face, hi)), f'ui/kit/{name}.png')
    save(panel(330, 151, 'paper1', 'wood0', 'wood1', 4).resize((1320, 604), 0), 'ui/kit/message.png')


def registry():
    sprites = {}
    for k in OBJECTS:
        sprites[k] = f'symbols/{k}.png'
    sprites |= {'W': 'symbols/W.png', 'HouseStraw': 'symbols/straw.png', 'HouseWood': 'symbols/wood.png', 'HouseBrick': 'symbols/brick.png',
                'CardHigh': 'cards/high.png', 'CardLow': 'cards/low.png', 'CardScatter': 'cards/scatter.png'}
    lines = []
    url = lambda p: f"new URL('../../assets/sprites/brickHogs/{p}', import.meta.url).href"
    one = lambda k, p, pre='false', t='sprite': lines.append(f"\tbh{k}: {{ type: '{t}', src: {url(p)}, preload: {pre} }},")
    for k, p in sprites.items():
        one(k, p)
    one('Motion', 'symbols/motion.json', t='sprites')
    one('Houses', 'houses/houses.json', t='sprites')
    one('WolfSheet', 'cast/wolf.json', t='sprites')
    pascal = lambda s: ''.join(w.capitalize() for w in s.split('_'))
    for who in (1, 2, 3):
        for clip in CREW:
            one(f'P{who}{pascal(clip)}', f'cast/p{who}_{clip}.json', t='spriteSheet')
        one(f'P{who}Still', f'cast/p{who}_still.png')
    for n in SKY:
        pre = 'true' if n == 'load' else 'false'
        one(f'Scene{n.capitalize()}', f'scene/{n}.png', pre)
        one(f'Scene{n.capitalize()}Port', f'scene/{n}_port.png', pre)
    one('SailsSheet', 'scene/sails.json', t='sprites')
    one('SceneCrown', 'scene/crown.png')
    one('SceneCrownNight', 'scene/crown_night.png')
    one('FxSheet', 'scene/fx.json', t='sprites')
    for k, p, pre in (('Frame', 'frame', 'false'), ('Logo', 'logo', 'true'), ('Result', 'result', 'false'), ('WinPlate', 'win_plate', 'false'), ('Spins', 'spins', 'false'), ('Mult', 'mult', 'false'),
                      *((f'Word{pascal(n)}', f'word_{n}', 'false') for n in ('big_win', 'super_win', 'mega_win', 'max_win', 'straw_night', 'brick_night', 'wolf_moon')),
                      ('BuyWolfTracks', 'buy_wolf_tracks', 'false'), ('BuyBuildingDay', 'buy_building_day', 'false'), ('BuyBonus', 'buy_bonus', 'false'), ('BuySuper', 'buy_super', 'false'), ('BuyMega', 'buy_mega', 'false')):
        one(k, f'ui/{p}.png', pre)
    for n in ('frame_panel', 'frame_card', 'frame_card_top', 'frame_card_lit', 'btn_main', 'btn_main_lit', 'btn_steel', 'btn_steel_lit', 'message'):
        one(pascal(n), f'ui/kit/{n}.png')
    (APP / 'src/game/assetsPigs.ts').write_text('/** Written by design/build_interim_art.py: do not edit. 1 art px = 1 texel, drawn at whole multiples. */\nexport default {\n' + '\n'.join(lines) + '\n} as const;\n', encoding='utf-8', newline='\n')
    (APP / 'src/game/actSheets.ts').write_text(
        '/** Written by design/build_interim_art.py: drawings of each act. bhHouse<tier>_<act><n> on the cell\'s centre, bhWolf_<clip><n> on his feet. */\n'
        f"export const HOUSE_FRAMES = {{ {', '.join(f'{k}: {v}' for k, v in HOUSE_ACTS.items())} }} as const;\n"
        f"export const WOLF_FRAMES = {{ {', '.join(f'{k}: {len(v)}' for k, v in WOLF.items())} }} as const;\n"
        'export type HouseAct = keyof typeof HOUSE_FRAMES;\nexport type WolfClip = keyof typeof WOLF_FRAMES;\n', encoding='utf-8', newline='\n')


def contact(folder):
    im = Image.new('RGBA', (1500, 1000), C['grass1'] + (255,))
    x = y = row = 0
    for f in ['ui/frame.png', 'scene/mg.png', 'scene/mfg.png', 'ui/logo.png', *[f'symbols/{k}.png' for k in (*OBJECTS, 'W', 'straw', 'wood', 'brick')], 'cards/high.png', 'cards/low.png', 'cards/scatter.png',
              *[f'cast/p{i}_still.png' for i in (1, 2, 3)], 'ui/word_straw_night.png', 'ui/word_mega_win.png', 'ui/buy_bonus.png', 'ui/buy_super.png', 'ui/buy_mega.png', 'ui/buy_wolf_tracks.png', 'ui/win_plate.png', 'ui/kit/btn_main.png', 'ui/kit/frame_panel.png']:
        i = Image.open(OUT / f).convert('RGBA')
        if x + i.width > 1500:
            x, y, row = 0, y + row + 6, 0
        im.alpha_composite(i, (x, y))
        x += i.width + 6
        row = max(row, i.height)
    x, y = 0, y + row + 4
    for q in ({}, WOLF['inhale'][-1], WOLF['blow'][6], WOLF['huffed'][6]):
        im.alpha_composite(hard(wolf(**q)).crop((10, 20, 230, 225)), (x, min(y, 790)))
        x += 200
    for who, clip, i in ((1, 'command', 5), (2, 'win_big', 5), (3, 'sigh', 8)):
        im.alpha_composite(hard(pig(who, **CREW[clip][i])).crop((20, 20, 220, 225)), (x, min(y, 790)))
        x += 180
    im.save(Path(folder) / 'interim.png')


def crew(who):
    _, _, ox, oy = BOX
    for clip, poses in CREW.items():
        sheet([(f'p{who}_{clip}_{i:02d}', pig(who, **q), (ox, oy)) for i, q in enumerate(poses)], f'cast/p{who}_{clip}')
    still = hard(pig(who))
    save(still.crop(still.getbbox()), f'cast/p{who}_still.png')


def villain():
    _, _, ox, oy = BOX
    sheet([(f'bhWolf_{clip}{i}', wolf(**q), (ox, oy)) for clip, poses in WOLF.items() for i, q in enumerate(poses)], 'cast/wolf')


if __name__ == '__main__':
    # every part on its own core; --only a,b: just those
    from concurrent.futures import ProcessPoolExecutor
    only = next((a[7:].split(',') for a in sys.argv if a.startswith('--only=')), None)
    sys.argv = [a for a in sys.argv if not a.startswith('--only=')]
    jobs = {'cards': (cards,), 'motion': (motion,), 'houses': (houses,), 'scenes': (scenes,), 'ui': (ui,), 'registry': (registry,), 'wolf': (villain,),
            'p1': (crew, 1), 'p2': (crew, 2), 'p3': (crew, 3)}
    with ProcessPoolExecutor(6) as pool:
        for job in [pool.submit(*v) for k, v in jobs.items() if not only or k in only]:
            job.result()
    if len(sys.argv) > 1:
        contact(sys.argv[1])
    print('interim art written')
