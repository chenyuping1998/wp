"""The win lines' drawings: the flying crescent, the cut it leaves in the board, the blow on a cell, the loot and its tag.

    python design/build_line_cut.py            writes static/assets/sprites/lootKnight/fx/line/line_cut.{webp,json}
    python design/build_line_cut.py --sheet P  also saves an enlarged contact sheet at P (not part of the game)

12-25 (使用者：「得分的線演繹要再精緻一點」). Everything is drawn on the board's own dot grid (1 pixel here = 3.5 board
units), in the game's palette, one drawing per frame and per direction, so nothing is ever rotated, stretched or blended
on screen. src/components/WinLines.svelte plays them on two layers (src/game/celLayer.ts).

    crescent  K<h><c>        7 headings (0, 15 .. 90 degrees; the others are mirrored), 3 cels in a loop
              Kw<h><1-3>     the wake it leaves: thinner, darker
              Kx<h><0-3>     it breaks up past the last cell
    cut       F / U / D      the stretch between two symbols: level, a row up, a row down (never over a symbol)
              ..k0-7         it opens left to right behind the crescent, white-hot at the point
              ..<metal>c0-3  it cools; h holds; g0-5 a light runs along it; o0-4 it drains away to the right
    blow      S0 / S1        two strokes, crossing ways, 9 cels
    loot      <metal>0-7     a coin turning over; L1-L4 0-3 a cut stone of the paying gem
    tag       T<metal>l/m/r  the amount's plate, P<metal>1-3 the heap of coins on it

Crescent, opening cut and blow exist twice: K gold-hot (the knight), B violet-hot (the boss, free games).
"""
import argparse
import json
import math
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
from PIL import Image

OUT = Path(__file__).resolve().parents[1] / 'static/assets/sprites/lootKnight/fx/line'

rgb = lambda h: (int(h[1:3], 16), int(h[3:5], 16), int(h[5:7], 16), 255)
INK, INK2, SLATE = rgb('#151321'), rgb('#1e2234'), rgb('#2c3148')
STONE = [rgb('#a0918a'), rgb('#747486'), rgb('#535870')]
BONE = rgb('#fff0d2')
NONE = (0, 0, 0, 0)

#        hottest .. coldest: core, light, body, edge, last
HEAT = {
    'K': [BONE, rgb('#ffce73'), rgb('#e6a64b'), rgb('#b87b39'), rgb('#825331'), rgb('#ed713e')],
    'B': [rgb('#f8eaff'), rgb('#c790ff'), rgb('#8c4fd2'), rgb('#562b60'), rgb('#38203c'), rgb('#7e4488')],
}
#         light, body, shade, deep
METAL = {
    'g': [rgb('#ffce73'), rgb('#e6a64b'), rgb('#b87b39'), rgb('#825331')],
    's': [rgb('#fff0d2'), rgb('#a3b7c9'), rgb('#637796'), rgb('#3a425e')],
    'c': [rgb('#f3b98b'), rgb('#d38c6c'), rgb('#ad6552'), rgb('#681d36')],
}
#        light, body, shade, deep
GEM = {
    'L1': [rgb('#f3b98b'), rgb('#d34242'), rgb('#9c263d'), rgb('#681d36')],
    'L2': [rgb('#fff0d2'), rgb('#a3b7c9'), rgb('#637796'), rgb('#293c65')],
    'L3': [rgb('#e7d8bc'), rgb('#7da17f'), rgb('#507471'), rgb('#304c49')],
    'L4': [rgb('#fff0d2'), rgb('#a469a4'), rgb('#7e4488'), rgb('#38203c')],
}


def hashed(*key):
    """0..1, the same for the same key on every run"""
    x = 2166136261
    for k in key:
        x = ((x ^ (int(k) & 0xffff)) * 16777619) & 0xffffffff
    x ^= x >> 13
    x = (x * 1274126177) & 0xffffffff
    return ((x ^ (x >> 16)) & 0xffff) / 65535


def smooth(a, b, x):
    t = min(1.0, max(0.0, (x - a) / (b - a)))
    return t * t * (3 - 2 * t)


class Cel:
    """one drawing; (0, 0) is its anchor, pixels are addressed by their centre relative to it"""

    def __init__(self, w, h, cx=None, cy=None):
        self.px = np.zeros((h, w, 4), np.uint8)
        self.cx = w // 2 if cx is None else cx
        self.cy = h // 2 if cy is None else cy

    def dot(self, x, y, colour, over=True):
        i, j = int(round(x)) + self.cx, int(round(y)) + self.cy
        if 0 <= i < self.px.shape[1] and 0 <= j < self.px.shape[0] and (over or not self.px[j, i, 3]):
            self.px[j, i] = colour

    def each(self):
        for j in range(self.px.shape[0]):
            for i in range(self.px.shape[1]):
                yield i - self.cx, j - self.cy

    def outline(self, colour, corners=False):
        """a one-dot edge round everything drawn so far"""
        solid = self.px[..., 3] > 0
        near = np.zeros_like(solid)
        near[1:] |= solid[:-1]; near[:-1] |= solid[1:]; near[:, 1:] |= solid[:, :-1]; near[:, :-1] |= solid[:, 1:]
        if corners:
            near[1:, 1:] |= solid[:-1, :-1]; near[:-1, :-1] |= solid[1:, 1:]
            near[1:, :-1] |= solid[:-1, 1:]; near[:-1, 1:] |= solid[1:, :-1]
        self.px[near & ~solid] = colour


cels: dict[str, Cel] = {}

# ── the crescent ────────────────────────────────────────────────────────────────────────────────────────────────────
HALF = 20.0  # horn to horn 40 dots: a cell is 42 high
SIZE = 78


def lead(y):
    """its front, swept back to the horns"""
    return 11.0 - 27.0 * (abs(y) / HALF) ** 2.15


def thick(y):
    return 8.6 * (1 - (abs(y) / HALF) ** 1.55)


def crescent(heat, angle, cel, kind='full', step=0):
    out = Cel(SIZE, SIZE)
    c, s = math.cos(math.radians(angle)), math.sin(math.radians(angle))
    core, light, body, edge, last, ember = heat
    for i, j in out.each():
        # rows of the shape are counted from the axis, so the two halves mirror each other
        x, y = i * c + j * s, -i * s + j * c
        ay = abs(y)
        if ay > HALF:
            continue
        d = lead(y) - x
        t = thick(y)
        colour = None
        if kind == 'full':
            if -0.5 <= d < max(1.0, t):
                r = d / max(1.0, t)
                colour = core if d < 1.7 + 0.8 * (1 - ay / HALF) else light if r < 0.5 else body if r < 0.8 else edge
            # a second, finer edge behind the first
            elif ay < 14.5 and t + 2.2 <= d < t + 3.4:
                if hashed(int((y + 40) / 3), cel, 5) > 0.2:
                    colour = body if ay < 8 else edge
            elif ay < 13 and d >= t + 4.6:
                # speed lines: a few, uneven, the long ones near the axis
                for n, at in enumerate((-10.4, -5.2, -1.9, 2.6, 6.3, 11.6)):
                    if abs(y - at) < 0.55 and hashed(n, cel, 7) > 0.18:
                        start = t + 4.6 + 6 * hashed(n, cel, 1)
                        length = (4 + 17 * hashed(n, cel, 2)) * (1 - 0.6 * ay / 13)
                        if start <= d < start + length:
                            q = (d - start) / length
                            colour = body if q < 0.34 else edge if q < 0.7 else last
        elif kind == 'wake':
            part = [0.62, 0.36, 0.0][step - 1]
            if ay < HALF * [0.97, 0.92, 0.84][step - 1] and -0.5 <= d < max([1.6, 1.2, 0.75][step - 1], t * part):
                if step == 1:
                    colour = body if d < 1.4 else edge
                elif step == 2:
                    colour = edge if d < 1.2 else last
                elif hashed(int((y + 40) / 2.5), 3) > 0.35:
                    colour = last
        elif kind == 'break':
            # it splits into four shards which slip apart and thin out
            shard = int((y + HALF) / (2 * HALF / 4))
            middle = -HALF + (shard + 0.5) * (2 * HALF / 4)
            slip = (step + 1) * (1.6 + 2.2 * hashed(shard, 8))
            d2 = lead(y) + slip - x
            keep = [0.86, 0.66, 0.44, 0.24][step]
            if abs(y - middle) < (HALF / 4) * keep and -0.5 <= d2 < max(0.8, t * [0.7, 0.45, 0.22, 0.0][step]):
                colour = [core, light, body, edge][step] if d2 < 1.2 else [light, body, edge, last][step]
        if colour:
            out.dot(i, j, colour)
    return out


def crescents(tone):
    heat = HEAT[tone]
    for h in range(7):
        for k in range(3):
            cels[f'{tone}{h}{k}'] = crescent(heat, 15 * h, k)
        for step in (1, 2, 3):
            cels[f'{tone}w{h}{step}'] = crescent(heat, 15 * h, 0, 'wake', step)
        for step in range(4):
            cels[f'{tone}x{h}{step}'] = crescent(heat, 15 * h, 0, 'break', step)


# ── the cut ─────────────────────────────────────────────────────────────────────────────────────────────────────────
#: dots from one cell's centre to the next one's, and how far from a centre the cut stays clear of the symbol
STEP = {'F': (64, 0), 'U': (64, -42), 'D': (64, 42)}
CLEAR = {'F': 15.0, 'U': 17.0, 'D': 17.0}


def cut_frame(way):
    dx, dy = STEP[way]
    whole = math.hypot(dx, dy)
    return (dx / whole, dy / whole), whole - 2 * CLEAR[way]


def cut_canvas(way):
    (ux, uy), length = cut_frame(way)
    w = 2 * math.ceil(abs(ux) * length / 2 + 7) + 1
    h = 2 * math.ceil(abs(uy) * length / 2 + 9) + 1
    return Cel(w, h)


def blade(u):
    """half the cut's width at u (0..1): a long point behind, a short one in front, like a blade's own track"""
    return 0.42 + 1.08 * smooth(0.02, 0.42, u) * (1 - smooth(0.6, 0.98, u))


def bow(u):
    """a cut is never quite straight: its middle rises by a dot"""
    return 0.42 - 1.05 * math.sin(math.pi * min(1.0, max(0.0, u)))


def cut_mask(way, to=1.0, extra=0.0, since=0.0):
    """(i, j) -> (u, across) for the dots of the cut opened as far as `to`, drained as far as `since`"""
    cel = cut_canvas(way)
    (ux, uy), length = cut_frame(way)
    inside = {}
    for i, j in cel.each():
        along = i * ux + j * uy + length / 2
        u = along / length
        if not since <= u <= to or along < -0.2 or along > length + 0.2:
            continue
        across = -i * uy + j * ux - bow(u)
        width = blade(u)
        if to < 1:
            # the point of the blade: eight dots long
            width = min(width + extra, 0.45 + (to - u) * length * 0.24)
        elif extra:
            width = min(width + extra, 0.45 + (1 - u) * length * 0.24)
        if since > 0:
            width = min(width, 0.45 + (u - since) * length * 0.16)
        if abs(across) <= width:
            inside[(i, j)] = (u, across)
    return cel, inside


CHIPS = {way: [(0.12 + 0.76 * hashed(n, 21, ord(way)), 1 if n % 2 else -1, hashed(n, 22, ord(way)), hashed(n, 23, ord(way))) for n in range(9)] for way in STEP}


def chips(cel, way, heat, head):
    """splinters of the board, thrown off where the point has passed; `head`: how far it is, in cels (8 = whole)"""
    (ux, uy), length = cut_frame(way)
    for n, (u, side, a, b) in enumerate(CHIPS[way]):
        age = head - u * 8
        if age < 0 or age > 4.5:
            continue
        x = (u - 0.5) * length * ux + (0.7 + 1.2 * a) * age
        y = (u - 0.5) * length * uy + side * 2.2 + (side * (0.9 + 0.9 * b) - 0.55) * age + 0.3 * age * age
        colour = heat[5] if n % 3 == 0 and age < 2 else STONE[min(2, int(age / 1.6))]
        cel.dot(x, y, colour)
        if age < 2.2:
            cel.dot(x + 1, y, colour)


def cuts(tone):
    core, light, body, edge, last, ember = HEAT[tone]
    for way in STEP:
        (ux, uy), length = cut_frame(way)
        for k in range(8):
            to = (k + 1) / 8
            cel, inside = cut_mask(way, to if k < 7 else 0.9999, 0.75)
            for (i, j), (u, across) in inside.items():
                behind = (to - u) * length
                cel.dot(i, j, core if behind < 14 or abs(across) < 0.62 else light if behind < 30 else body)
            # the heat round it: bright at the point, further back it breaks up into embers
            solid = cel.px[..., 3] > 0
            cel.outline(light)
            for (i, j) in list(cel.each()):
                a, b = j + cel.cy, i + cel.cx
                if cel.px[a, b, 3] and not solid[a, b]:
                    behind = (to - (i * ux + j * uy + length / 2) / length) * length
                    if behind > 26 and hashed(i, j, 4) < 0.45:
                        cel.px[a, b] = NONE
                    elif behind > 9:
                        cel.px[a, b] = ember
            chips(cel, way, HEAT[tone], k + 1)
            cels[f'{way}{tone}k{k}'] = cel


def metal_cut(way, metal, glint=None, drained=None):
    light, body, shade, deep = METAL[metal]
    cel, inside = cut_mask(way, 1.0, 0.0, drained or 0.0)
    _, length = cut_frame(way)
    for (i, j), (u, across) in inside.items():
        top, bottom = (i, j - 1) not in inside, (i, j + 1) not in inside
        colour = body if top and bottom else light if top else shade if bottom else body
        if glint is not None:
            far = abs(u - glint) * length
            if far < 3.2:
                colour = BONE
            elif far < 6.5 and not bottom:
                colour = light if colour != light else BONE
        cel.dot(i, j, colour)
    # the groove it lies in
    cel.outline(INK)
    return cel


def cooled(tone, metal):
    core, light, body, edge, last, ember = HEAT[tone]
    m = METAL[metal]
    for way in STEP:
        for k in range(4):
            cel, inside = cut_mask(way, 1.0, 0.0)
            for (i, j), (u, across) in inside.items():
                top, bottom = (i, j - 1) not in inside, (i, j + 1) not in inside
                rest = m[1] if top and bottom else m[0] if top else m[2] if bottom else m[1]
                colour = [core, light if not (top or bottom) else core, m[0] if not bottom else body, rest][k]
                cel.dot(i, j, colour)
            cel.outline([light, ember, edge, last][k])
            if k > 1:  # the groove shows as the glow goes down, from both ends
                (ux, uy), length = cut_frame(way)
                for (i, j) in list(cel.each()):
                    a, b = j + cel.cy, i + cel.cx
                    if tuple(cel.px[a, b]) in (edge, last) and (i, j) not in inside:
                        u = (i * ux + j * uy + length / 2) / length
                        if abs(u - 0.5) > (0.28 if k == 2 else 0.12) or hashed(i, j, k) > (0.7 if k == 2 else 0.35):
                            cel.px[a, b] = INK
            chips(cel, way, HEAT[tone], 9 + k)
            cels[f'{way}{tone}{metal}c{k}'] = cel


def metals(metal):
    for way in STEP:
        cels[f'{way}{metal}h'] = metal_cut(way, metal)
        for k in range(6):
            cels[f'{way}{metal}g{k}'] = metal_cut(way, metal, glint=-0.02 + k * 0.208)
        for k in range(5):
            cels[f'{way}{metal}o{k}'] = metal_cut(way, metal, drained=[0.16, 0.36, 0.56, 0.74, 0.88][k])


# ── the blow on a cell ──────────────────────────────────────────────────────────────────────────────────────────────
def blow(tone, side):
    core, light, body, edge, last, ember = HEAT[tone]
    a = math.radians(-36 if side == 0 else 36)
    c, s = math.cos(a), math.sin(a)
    #        half length, half width
    lens = [(15, 3.6), (27, 3.1), (31, 1.9), (33, 1.0), (34, 0.6), (35, 0.5)]
    bits = []
    for n in range(13):
        way = 1 if n % 2 else -1
        out = 1.5 + 3.0 * hashed(n, 31, side)
        bits.append((
            (hashed(n, 32, side) - 0.5) * 26,  # where on the stroke
            way * out * -s + 0.9 + 1.5 * hashed(n, 33, side),
            way * out * c * 0.9 - 1.3 - 1.4 * hashed(n, 34, side),
            n,
        ))
    for k in range(9):
        cel = Cel(83, 71)
        under = Cel(83, 71)
        if k < len(lens):
            half, wide = lens[k]
            for i, j in cel.each():
                u, v = i * c + j * s, -i * s + j * c
                q = 1 - (u / half) ** 2
                if q <= 0:
                    continue
                w = wide * q ** 0.8 + (0.35 if q > 0.04 else 0)
                if k == 3 and abs(u) < 4 or k == 4 and abs(u) < half * 0.42 or k == 5 and (abs(u) < half * 0.62 or hashed(int(u + 60) // 3, side) < 0.35):
                    continue
                if abs(v) <= w:
                    inner = abs(v) <= w - 1.05
                    cel.dot(i, j, [core, core if inner else light, core if inner else light, light, body, edge][k])
            if k in (1, 2):
                cel.outline(ember if k == 1 else body)
        if k:
            age = k - 0.4
            for along, vx, vy, n in bits:
                if hashed(n, 35, side) * 9 + 4.2 < k:
                    continue
                x = along * c + vx * age * 1.25
                y = along * s + vy * age * 1.25 + 0.42 * age * age
                hot = n % 3 != 0
                ramp = [light, light, body, body, edge, edge, last, last, last] if hot else [STONE[0], STONE[0], STONE[1], STONE[1], STONE[1], STONE[2], STONE[2], STONE[2], STONE[2]]
                under.dot(x, y, ramp[k])
                if k < 4:
                    under.dot(x + (1 if vx > 0 else -1), y, ramp[k])
                if k < 3 and n % 2:
                    under.dot(x, y + 1, ramp[k + 1])
        free = cel.px[..., 3] == 0
        cel.px[free] = under.px[free]
        cels[f'{tone}S{side}{k}'] = cel


# ── loot ────────────────────────────────────────────────────────────────────────────────────────────────────────────
def coin(metal, k):
    """a coin turning over: a raised rim, a sword on one face and a crown's three points on the other"""
    light, body, shade, deep = METAL[metal]
    half = [5.5, 4.6, 3.3, 1.7, 0.6, 1.7, 3.3, 4.6][k]
    back = k > 4
    cel = Cel(15, 15)
    inside = {(i, j) for i, j in cel.each() if (i / (half + 0.05)) ** 2 + (j / 5.55) ** 2 <= 1}
    for i, j in inside:
        gap = [(i - 1, j) in inside, (i + 1, j) in inside, (i, j - 1) in inside, (i, j + 1) in inside]
        if not all(gap):
            colour = shade if (not gap[1] or not gap[3]) else light if (not gap[0] and j < 1) or (not gap[2] and i < 1) else shade
        else:
            colour = body
            if half > 3 and abs(i) < half - 1.6 and abs(j) < 4:
                colour = light if i + j < 0 else body
        cel.dot(i, j, colour)
    if half > 4:
        if back:
            for i, j in ((-2, -1), (0, -2), (2, -1), (-2, 0), (-1, 0), (0, 0), (1, 0), (2, 0), (-2, 1), (-1, 1), (0, 1), (1, 1), (2, 1)):
                cel.dot(i, j, shade)
        else:
            for i, j in ((0, -3), (0, -2), (0, -1), (0, 0), (-1, 1), (0, 1), (1, 1), (0, 2)):
                cel.dot(i, j, shade)
        cel.dot(-3, -2, BONE); cel.dot(-2, -3, BONE)
    elif half > 3:
        for j in range(-2, 3):
            cel.dot(0, j, shade)
        cel.dot(-2, -2, BONE)
    elif half > 1:
        for j in range(-3, 4):
            cel.dot(0, j, light if j < 1 else body)
    else:
        for j in range(-5, 6):
            cel.dot(0, j, light if j < 0 else body)
    cel.outline(INK)
    return cel


def stone(name, k):
    """a cut stone tumbling: face, turned, edge, turned the other way"""
    light, body, shade, deep = GEM[name]
    rows = {
        0: [(-2, 2), (-3, 3), (-4, 4), (-4, 4), (-3, 3), (-2, 2), (-1, 1), (0, 0)],
        1: [(-1, 2), (-2, 3), (-3, 3), (-3, 3), (-2, 3), (-1, 2), (0, 1), (0, 0)],
        2: [(-1, 1), (-1, 1), (-2, 2), (-2, 2), (-1, 1), (-1, 1), (0, 0), (0, 0)],
        3: [(-2, 1), (-3, 2), (-3, 3), (-3, 3), (-3, 2), (-2, 1), (-1, 0), (0, 0)],
    }[k]
    cel = Cel(15, 15)
    for r, (a, b) in enumerate(rows):
        for i in range(a, b + 1):
            j = r - 4
            if r < 2:
                colour = light if i < (a + b) / 2 else body
            elif r == 2:
                colour = light if i == a else body
            else:
                colour = body if i < (a + b) / 2 - 0.4 else shade if i < b else deep
            cel.dot(i, j, colour)
    cel.dot(rows[1][0] + 1, -3, BONE)
    cel.outline(INK)
    return cel


def loot():
    for metal in METAL:
        for k in range(8):
            cels[f'{metal}{k}'] = coin(metal, k)
    for name in GEM:
        for k in range(4):
            cels[f'{name}{k}'] = stone(name, k)


# ── the amount's tag ────────────────────────────────────────────────────────────────────────────────────────────────
TAG_H = 17
CAP_L, CAP_R = 20, 7


def tag(metal):
    """a riveted plate in three pieces: the left end (where the heap lies), a stretch of the middle, the right end"""
    light, body, shade, deep = METAL[metal]

    def column(cel, x, from_edge):
        """`from_edge`: columns in from the plate's end (0 outermost)"""
        chamfer = max(0, 3 - from_edge)
        for r in range(TAG_H):
            up, down = r - chamfer, TAG_H - 1 - chamfer - r
            if up < 0 or down < 0:
                continue
            depth = min(up, down, from_edge)
            top = up <= down
            if depth == 0:
                colour = INK
            elif depth == 1:
                colour = light if top and (up == 1 or from_edge == 1) else body if up > 1 and from_edge == 1 and r < TAG_H // 2 else shade
            elif depth == 2:
                colour = INK
            else:
                colour = SLATE if r < TAG_H // 2 + 1 else INK2
            cel.px[r, x] = colour

    left = Cel(CAP_L, TAG_H, 0, TAG_H // 2)
    for x in range(CAP_L):
        column(left, x, x)
    middle = Cel(4, TAG_H, 0, TAG_H // 2)
    for x in range(4):
        column(middle, x, 99)
    right = Cel(CAP_R, TAG_H, 0, TAG_H // 2)
    for x in range(CAP_R):
        column(right, x, CAP_R - 1 - x)
    for r in (3, TAG_H - 4):
        right.px[r, CAP_R - 4] = body
    cels[f'T{metal}l'], cels[f'T{metal}m'], cels[f'T{metal}r'] = left, middle, right


def lying(cel, metal, x, y, w=11):
    """a coin lying flat, seen from a little above"""
    light, body, shade, deep = METAL[metal]
    half = w / 2
    for j in range(-2, 4):
        for i in range(-w // 2, w // 2 + 1):
            top = (i / half) ** 2 + (j / 2.4) ** 2 <= 1
            under = (i / half) ** 2 + ((j - 2) / 2.4) ** 2 <= 1
            if top:
                rim = (abs(i) + 1) / half
                inner = (i / (half - 1.6)) ** 2 + (j / 1.3) ** 2 <= 1
                cel.dot(x + i, y + j, light if (j < 0 or not inner) and i < 2 else body)
            elif under:
                cel.dot(x + i, y + j, deep if (x + i) % 2 else shade)


def heap(metal, n):
    """the heap on the tag: one coin, a pile, a heap with one coin stood against it"""
    cel = Cel(27, 25, 13, 24)
    if n >= 3:
        up = coin(metal, 1)
        for i, j in up.each():
            p = up.px[j + up.cy, i + up.cx]
            if p[3]:
                cel.dot(i + 5, j - 12, tuple(p))
    lying(cel, metal, -5, -4)
    if n >= 2:
        lying(cel, metal, 5, -4)
        lying(cel, metal, -4, -7)
    if n >= 3:
        lying(cel, metal, 4, -7)
        lying(cel, metal, -4, -10)
    solid = cel.px[..., 3].copy()
    cel.outline(INK)
    return cel


def tags():
    for metal in METAL:
        tag(metal)
        for n in (1, 2, 3):
            cels[f'P{metal}{n}'] = heap(metal, n)


# ── packing ─────────────────────────────────────────────────────────────────────────────────────────────────────────
def pack(width=1024):
    """trimmed drawings in shelves; the untrimmed size and the anchor go with each"""
    items = []
    seen = {}
    frames = {}
    for name, cel in cels.items():
        ys, xs = np.nonzero(cel.px[..., 3])
        x0, x1, y0, y1 = xs.min(), xs.max() + 1, ys.min(), ys.max() + 1
        items.append((name, cel, x0, y0, cel.px[y0:y1, x0:x1]))
    items.sort(key=lambda it: (-it[4].shape[0], -it[4].shape[1]))
    x = y = shelf = 0
    places = []
    for name, cel, x0, y0, art in items:
        h, w = art.shape[:2]
        same = seen.get((art.tobytes(), art.shape))
        if same is None:
            if x + w + 1 > width:
                x, y, shelf = 0, y + shelf + 1, 0
            same = (x, y)
            seen[(art.tobytes(), art.shape)] = same
            places.append((x, y, art))
            x += w + 1
            shelf = max(shelf, h)
        H, W = cel.px.shape[:2]
        frames['lkCut' + name] = {
            'frame': {'x': int(same[0]), 'y': int(same[1]), 'w': int(w), 'h': int(h)},
            'rotated': False, 'trimmed': True,
            'spriteSourceSize': {'x': int(x0), 'y': int(y0), 'w': int(w), 'h': int(h)},
            'sourceSize': {'w': int(W), 'h': int(H)},
            'anchor': {'x': (cel.cx + 0.5) / W, 'y': (cel.cy + 0.5) / H},
        }
    sheet = np.zeros((y + shelf, width, 4), np.uint8)
    for px, py, art in places:
        sheet[py:py + art.shape[0], px:px + art.shape[1]] = art
    return sheet, frames


def contact(path, scale=4):
    names = list(cels)
    W = 1600
    rows, x, y, tall = [], 4, 4, 0
    for name in names:
        h, w = cels[name].px.shape[0] * scale, cels[name].px.shape[1] * scale
        if x + w > W:
            x, y, tall = 4, y + tall + 6, 0
        rows.append((name, x, y))
        x += w + 6
        tall = max(tall, h)
    sheet = Image.new('RGBA', (W, y + tall + 4), (30, 32, 46, 255))
    for name, px, py in rows:
        art = Image.fromarray(cels[name].px)
        art = art.resize((art.width * scale, art.height * scale), Image.NEAREST)
        sheet.alpha_composite(art, (px, py))
    sheet.convert('RGB').save(path)


def draw(job):
    name, args = job
    cels.clear()
    globals()[name](*args)
    return cels


def main():
    ask = argparse.ArgumentParser()
    ask.add_argument('--sheet')
    ask.add_argument('--only', default='')
    ask.add_argument('--jobs', default='', help='with --sheet: only these functions, e.g. cuts:K,metals:g')
    args = ask.parse_args()
    jobs = [(name, (tone,)) for tone in HEAT for name in ('crescents', 'cuts')]
    jobs += [('cooled', (tone, metal)) for tone in HEAT for metal in METAL]
    jobs += [('blow', (tone, side)) for tone in HEAT for side in (0, 1)]
    jobs += [('metals', (metal,)) for metal in METAL] + [('loot', ()), ('tags', ())]
    if args.jobs:
        jobs = [job for job in jobs if ':'.join([job[0], *map(str, job[1])]) in args.jobs.split(',')]
    drawn: dict[str, Cel] = {}
    with ProcessPoolExecutor(max_workers=8) as pool:
        for part in pool.map(draw, jobs):
            drawn.update(part)
    cels.clear()
    cels.update(drawn)
    if args.sheet:
        if args.only:
            for name in [n for n in cels if not n.startswith(tuple(args.only.split(',')))]:
                del cels[name]
        contact(args.sheet)
        return
    sheet, frames = pack()
    OUT.mkdir(parents=True, exist_ok=True)
    Image.fromarray(sheet).save(OUT / 'line_cut.webp', lossless=True, exact=True, method=6)
    data = {'frames': frames, 'meta': {'image': 'line_cut.webp', 'format': 'RGBA8888', 'size': {'w': sheet.shape[1], 'h': sheet.shape[0]}, 'scale': '1', 'source': 'design/build_line_cut.py'}}
    (OUT / 'line_cut.json').write_text(json.dumps(data, separators=(',', ':')), encoding='utf-8')
    print(len(frames), 'drawings,', sheet.shape[1], 'x', sheet.shape[0], (OUT / 'line_cut.webp').stat().st_size, 'bytes')


if __name__ == '__main__':
    main()
