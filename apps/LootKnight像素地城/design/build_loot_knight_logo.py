"""The logotype, drawn on the dot grid from the game's own letters (lk_display_face.py): LOOT in chiselled gold with a ruby
set in it, KNIGHT on a ribbon of the knight's red cape, a sword run down through both.

12-26: the old one was the 5x7 text face blown up in one flat yellow.

One drawing, three sizes, none of them another one enlarged:
    hud/logo.png          the corner of the game            (1 step)
    hud/logo_big.png      the opening page, the rules       (2 steps)
    hud/logo_{sword,loot,ribbon}.png    the big one in its three layers, same canvas: the opening page puts it together
`compose(4)` is what the cover is built from.

    python design/build_loot_knight_logo.py [preview.png]
"""

import sys
from pathlib import Path

import numpy as np
from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parent))
from lk_display_face import RAMPS, ROUND, chisel, grow, mask, paint  # noqa: E402

HUD = Path(__file__).resolve().parents[1] / 'static/assets/sprites/lootKnight/hud'
INK = '151321'


def rgb(code):
    return (*bytes.fromhex(code), 255)


class Page:
    """a canvas in steps: `s` dots to the unit the logo is laid out in"""

    def __init__(self, w, h, s):
        self.w, self.h, self.s = w * s, h * s, s
        self.art = np.zeros((self.h, self.w, 4), np.uint8)

    def inside(self, points):
        """the dots whose centre lies in a polygon (in units)"""
        s = self.s
        y, x = np.mgrid[0:self.h, 0:self.w] + 0.5
        inside = np.zeros((self.h, self.w), bool)
        for (x0, y0), (x1, y1) in zip(points, [*points[1:], points[0]]):
            x0, y0, x1, y1 = x0 * s, y0 * s, x1 * s, y1 * s
            if y0 != y1:
                crosses = (y0 <= y) != (y1 <= y)
                inside ^= crosses & (x < x0 + (y - y0) * (x1 - x0) / (y1 - y0))
        return inside

    def round(self, cx, cy, rx, ry):
        s = self.s
        y, x = np.mgrid[0:self.h, 0:self.w] + 0.5
        return ((x - cx * s) / (rx * s)) ** 2 + ((y - cy * s) / (ry * s)) ** 2 <= 1

    def fill(self, where, colour):
        self.art[where] = rgb(colour)

    def metal(self, where, ramp, bevel=1):
        """a chiselled piece of metal"""
        ys, xs = np.nonzero(where)
        box = slice(ys.min(), ys.max() + 1), slice(xs.min(), xs.max() + 1)
        steps = chisel(where[box], bevel, ys.max() - ys.min() + 1)
        piece = paint(steps, ramp)
        spot = self.art[box]
        spot[steps > 0] = piece[steps > 0]

    def lay(self, piece, x, y):
        """an RGBA piece with its corner on a dot"""
        h, w = piece.shape[:2]
        spot = self.art[y:y + h, x:x + w]
        shown = piece[..., 3] > 0
        spot[shown] = piece[shown]

    def ink(self, edge=1, drop=0):
        """an outline round everything drawn so far, and what falls under it"""
        solid = self.art[..., 3] > 0
        ring = solid
        for _ in range(edge):
            ring = grow(ring, ROUND)
        under = ring.copy()
        for k in range(1, drop + 1):
            under |= grow(ring, [(0, k)])
        self.art[under & ~solid] = rgb(INK)
        return self


W, H = 124, 82
CX = 62


def sword(s):
    p = Page(W, H, s)
    # the blade: a lit half, a shaded half, the groove down the middle
    top, neck, tip = 14, 70, 80
    blade = p.inside([(CX - 5, top), (CX + 5, top), (CX + 5, neck), (CX, tip), (CX - 5, neck)])
    p.fill(blade, 'a3b7c9')
    x = (np.mgrid[0:p.h, 0:p.w][1] + 0.5) / s
    y = (np.mgrid[0:p.h, 0:p.w][0] + 0.5) / s
    p.fill(blade & (x > CX), '637796')
    p.fill(blade & (x < CX - 3), 'fff0d2')
    p.fill(blade & (x > CX + 4), '405988')
    p.fill(blade & (abs(x - CX) < 1) & (y < neck - 4), '405988')
    # the grip, the guard with its drooping ends, the pommel with its stone
    grip = p.inside([(CX - 2.5, 7), (CX + 2.5, 7), (CX + 3, 13), (CX - 3, 13)])
    p.fill(grip, '825331')
    p.fill(grip & (x < CX - 1), 'ad6552')
    p.fill(grip & (np.floor((y + x * 0.5) * 0.7) % 2 == 0), '681d36')
    guard = p.inside([(CX - 17, 11), (CX - 4, 12), (CX - 4, 10.5), (CX + 4, 10.5), (CX + 4, 12), (CX + 17, 11), (CX + 19, 14), (CX + 16, 17.5), (CX + 6, 16),
                      (CX + 4, 18), (CX - 4, 18), (CX - 6, 16), (CX - 16, 17.5), (CX - 19, 14)])
    p.metal(guard, 'gold', s)
    p.fill(p.round(CX, 14.2, 2.2, 2.2), '681d36')
    p.fill(p.round(CX, 14, 1.6, 1.6), 'd34242')
    p.fill(p.round(CX - 0.6, 13.4, 0.55, 0.55), 'fff0d2')
    p.metal(p.round(CX, 4.6, 4.3, 4.0), 'gold', s)
    p.fill(p.round(CX, 4.6, 2.5, 2.3), '681d36')
    p.fill(p.round(CX - 0.2, 4.4, 1.9, 1.7), 'd34242')
    p.fill(p.round(CX - 0.8, 3.7, 0.7, 0.6), 'ffce73')
    return p.ink(s)


def loot(s):
    p = Page(W, H, s)
    letters = mask('LOOT', 2 * s, 3)
    letters = letters[:28 * s]
    x0, y0 = round(CX * s - letters.shape[1] / 2), 19 * s
    p.lay(paint(chisel(letters, 2 * s), 'gold'), x0, y0)
    # a ruby in the second O: cut like the one on the reels
    o = x0 + mask('LO', 2 * s, 3).shape[1] + 3 * 2 * s
    ox, oy = (o + 12 * s) / s, 19 + 14
    p.ink(2 * s if s == 1 else 3, 2 * s)
    face = p.inside([(ox - 3, oy - 9), (ox + 3, oy - 9), (ox + 4, oy - 7), (ox + 4, oy + 5), (ox, oy + 10), (ox - 4, oy + 5), (ox - 4, oy - 7)])
    p.fill(face, '9c263d')
    p.fill(p.inside([(ox - 4, oy - 7), (ox - 3, oy - 9), (ox + 3, oy - 9), (ox + 4, oy - 7), (ox + 2, oy - 4), (ox - 2, oy - 4)]), 'ed713e')
    p.fill(p.inside([(ox - 4, oy - 7), (ox - 2, oy - 4), (ox - 2, oy + 3), (ox - 4, oy + 5)]), 'd34242')
    p.fill(p.inside([(ox + 4, oy - 7), (ox + 2, oy - 4), (ox + 2, oy + 3), (ox + 4, oy + 5)]), '681d36')
    p.fill(p.inside([(ox - 2, oy - 4), (ox + 2, oy - 4), (ox + 2, oy + 3), (ox - 2, oy + 3)]), 'd34242')
    p.fill(p.inside([(ox - 1.5, oy - 3), (ox - 0.5, oy - 3), (ox - 0.5, oy), (ox - 1.5, oy)]), 'fff0d2')
    p.fill(p.inside([(ox - 4, oy + 5), (ox - 2, oy + 3), (ox + 2, oy + 3), (ox + 4, oy + 5), (ox, oy + 10)]), '681d36')
    p.fill(p.inside([(ox - 2, oy + 3), (ox + 1, oy + 3), (ox, oy + 9)]), '9c263d')
    return p


def ribbon(s):
    p = Page(W, H, s)
    y = (np.mgrid[0:p.h, 0:p.w][0] + 0.5) / s
    x = (np.mgrid[0:p.h, 0:p.w][1] + 0.5) / s
    top, foot = 50, 71
    # the tails, behind and lower
    for side in (-1, 1):
        def X(v):
            return CX + side * v
        tail = p.inside([(X(42), top + 5), (X(59), top + 5), (X(54), top + 14), (X(59), foot + 5), (X(42), foot + 5)])
        p.fill(tail, '9c263d')
        p.fill(tail & (y > foot + 2), '681d36')
        p.fill(tail & (y < top + 6.01), 'd34242')
        p.fill(tail & (abs(y - (top + 8.5)) < 0.5), 'b87b39')
        p.fill(tail & (abs(y - (foot + 1.5)) < 0.5), 'b87b39')
        fold = p.inside([(X(42), foot), (X(49), foot), (X(42), foot + 5)])
        p.fill(fold, '38203c')
    p.ink(s)
    # the panel: cloth in flat folds, a gold cord above and below
    panel = p.inside([(CX - 50, top), (CX + 50, top), (CX + 50, foot), (CX - 50, foot)])
    cloth = Page(W, H, s)
    cloth.fill(panel, 'd34242')
    # it is drawn tight over the middle and falls into folds towards both ends
    checker = (np.floor(x * s) + np.floor(y * s)) % 2 == 0
    for side in (-1, 1):
        def F(a, b, c, d):
            """a fold from a..b at the top edge to c..d at the foot, counted in from the end"""
            return p.inside([(CX + side * (50 - a), top), (CX + side * (50 - b), top), (CX + side * (50 - d), foot), (CX + side * (50 - c), foot)])
        cloth.fill(F(0, 3, 0, 1), 'ed713e')
        cloth.fill(F(5, 9, 2, 4), '9c263d')
        cloth.fill(F(9, 10, 4, 5) & checker, '9c263d')
        cloth.fill(F(14, 16, 7, 8), '9c263d')
    cloth.fill(panel & (y < top + 1), 'ed713e')
    cloth.fill(panel & (y > foot - 2), '681d36')
    cloth.fill(panel & (abs(y - (top + 2.5)) < 0.5), 'ffce73')
    cloth.fill(panel & (abs(y - (foot - 2.5)) < 0.5), 'e6a64b')
    cloth.ink(s, s)
    p.lay(cloth.art, 0, 0)
    # the letters: bone, with a hard shadow
    m = mask('KNIGHT', s, 5)[:14 * s]
    x0, y0 = round(CX * s - m.shape[1] / 2), (top + 3) * s + (1 if s == 1 else s)
    big = np.zeros((p.h, p.w), bool)
    big[y0:y0 + m.shape[0], x0:x0 + m.shape[1]] = m
    ring = grow(big, ROUND)
    if s > 1:
        ring = grow(ring, [(0, 0), (1, 0), (-1, 0), (0, 1), (0, -1)])
    for k in range(1, s + 1):
        ring |= grow(ring, [(0, k)])
    p.fill(ring, INK)
    ramp = ('d38c6c', 'd4c4a9', 'e7d8bc', 'e7d8bc', 'fff0d2', 'fff0d2', 'fff0d2')
    p.lay(paint(chisel(m, s), ramp), x0, y0)
    return p


def compose(s):
    page = Page(W, H, s)
    for layer in (sword(s), loot(s), ribbon(s)):
        page.lay(layer.art, 0, 0)
    return page.art


def save(art, name):
    path = HUD / name
    Image.fromarray(art).save(path, optimize=True)
    print(path.name, art.shape[1], 'x', art.shape[0], len({tuple(c) for c in art[art[..., 3] > 0][:, :3]}), 'colours')


if __name__ == '__main__':
    small, big = compose(1), compose(2)
    if len(sys.argv) > 1:
        page = Image.new('RGB', (W * 2 * 3 + 20 + W * 3, H * 2 * 3), (58, 66, 94))
        for art, at, z in ((big, (0, 0), 3), (small, (W * 6 + 20, 0), 3)):
            im = Image.fromarray(art)
            im = im.resize((im.width * z, im.height * z), Image.NEAREST)
            page.paste(im, at, im)
        page.save(sys.argv[1])
    else:
        save(small, 'logo.png')
        save(big, 'logo_big.png')
        for name, layer in (('sword', sword(2)), ('loot', loot(2)), ('ribbon', ribbon(2))):
            save(layer.art, f'logo_{name}.png')
