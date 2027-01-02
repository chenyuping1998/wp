"""What stirs beside the board: scene/stir_{mg,fg,sfg}.{webp,json}, scene/critters.{webp,json}, src/game/sceneStir.json.

    python -X utf8 design/build_scene_stir.py [out.png]       (with a picture it only draws the sheet)

2027-01-01 (「繼續加強背景動態效果」). The torches' fires were ten dots high with specks of ink round them, one scrap of flame lay
over five candles, the light on the stones was one picture getting stronger and weaker, the bat and the rat were two
drawings each. Here, all in the plates' own dots and colours, twelve drawings to a loop:
  fire    every torch, brazier and candle has its own; `flare` is the same fire taller, for the moments the game cheers
  light   the stones round a fire, each one step of its own ramp brighter, as far as the fire reaches in that drawing
  lamp    somebody passes at the far end of the right-hand passage with a lamp: the light runs over its arches
  ring    the drop's rings on the puddle;  splash  the lava where the fall comes down;  crystal  the glow going round in them
  fish    what lives in the lava jumps;  ghost  what lives in the boss's hall passes;  bat, rat, spider  drawn to be seen
Only the strips left and right of the board are worth anything (plate x 0-93 and 380-512 at 16:9, the logo over y < 58 left).
BackgroundLife.svelte plays it. Drawn from the plates, which it never changes, so it can be run again.
"""
import json
import sys
from pathlib import Path

import numpy as np
from PIL import Image
from scipy import ndimage as nd

sys.path.insert(0, str(Path(__file__).resolve().parent))
from pixel_kit import art, colour, fill, ink, lay, oval, page, poly, replaced  # noqa: E402

APP = Path(__file__).resolve().parents[1]
SCENE = APP / 'static/assets/sprites/lootKnight/scene'
N = 12
turn = lambda f, n=N: 2 * np.pi * f / n


def noise(shape, sigma, seed):
    a = nd.gaussian_filter(np.random.default_rng(seed).normal(size=shape), sigma, mode='wrap')
    order = a.ravel().argsort().argsort().reshape(shape)
    return order / order.size


def dabs(a, least):
    """nothing smaller than `least` dots"""
    lab, n = nd.label(a[..., 3] > 0, np.ones((3, 3)))
    for i, size in enumerate(nd.sum(a[..., 3] > 0, lab, range(1, n + 1)), 1):
        if size < least:
            a[lab == i] = 0
    return a


# ── fires ───────────────────────────────────────────────────────────────────
def fire(wide, tall, seed, room=None):
    """twelve drawings of a flame standing on the middle of its lowest row"""
    w, h = room or (wide + 9, tall + 7)
    speed = max(2, round(tall / 7))
    loop = speed * N
    rough = noise((loop, w), (2.2 if tall > 16 else 1.4, 1.5 if wide > 8 else 0.9), seed)
    y, x = np.mgrid[0:h, 0:w]
    u = (h - 1 - y) / tall
    out = []
    for f in range(N):
        # the tongue leans, and the lean runs up it
        lean = (np.sin(turn(f) - u * 3.2) * 1.1 + np.sin(2 * turn(f) - u * 4.5 + seed) * 0.6) * wide * 0.16 * np.clip(u, 0, 1.2)
        reach = 1 + 0.1 * np.sin(turn(f) * 2 + seed) + 0.07 * np.sin(turn(f) * 3 + 2 * seed)
        v = u / reach
        half = wide / 2 * np.clip(2.05 * np.clip(v + 0.1, 0, 2) ** 0.55 * np.clip(1 - v, 0, 1) ** 1.25, 0, 1)
        off = np.abs(x - (w - 1) / 2 - lean)
        body = 1 - off / np.maximum(half, 0.01)
        lick = (rough[(y + speed * f) % loop, x] - 0.5) * (0.35 + 1.5 * np.clip(v, 0, 1))
        heat = np.where((half > 0.35) & (v < 1.02), body + lick * 0.8, -1)
        # a lick that has let go
        heat = np.maximum(heat, np.where((v >= 0.82) & (v < 1.16) & (off < wide * 0.2), (rough[(y + speed * f) % loop, x] - 0.83) * 3, -1))
        core = heat - np.abs(v - 0.16) * 1.15
        a = page(w, h)
        fill(a, heat > 0.02, 'R')
        fill(a, heat > 0.2, 'O')
        fill(a, core > 0.14, 'g')
        fill(a, core > 0.36, 'G')
        fill(a, core > 0.64, 'I')
        out.append(dabs(a, 3))
    return out


def candle(seed):
    """a small still flame that nods: 5 x 9, its foot the middle of the last row"""
    shapes = {
        0: '..O..\n..O..\n..g..\n.OgO.\n.gGg.\n.gIg.\n.OGO.\n..d..',
        1: '.O...\n.O...\n.Og..\n.OgO.\n.gGg.\n.gIg.\n.OGO.\n..d..',
        2: '...O.\n...O.\n..gO.\n.OgO.\n.gGg.\n.gIg.\n.OGO.\n..d..',
        3: '.....\n..O..\n.OgO.\n.OgO.\n.gGg.\n.gIg.\n.OGO.\n..d..',
        4: '..O..\n.....\n..O..\n.OgO.\n.gGg.\n.gIg.\n.OGO.\n..d..',
    }
    runs = [[0, 0, 1, 1, 3, 0, 0, 2, 2, 0, 4, 3], [3, 0, 0, 2, 0, 0, 4, 3, 0, 1, 1, 0], [0, 2, 2, 0, 3, 3, 0, 0, 1, 0, 0, 4]]
    return [art(shapes[k]) for k in np.roll(runs[seed % 3], seed * 5)]


# ── light ───────────────────────────────────────────────────────────────────
UP = {'825331': 'b87b39', 'b87b39': 'e6a64b', 'e6a64b': 'ffce73', 'ad6552': 'd38c6c', 'd38c6c': 'f3b98b', 'ed713e': 'e6a64b', 'd34242': 'ed713e', '9c263d': 'd34242',
      '681d36': '9c263d', '562b60': '7e4488', '7e4488': 'ad6552', '38203c': '562b60', '2c3148': '3a425e', '3a425e': '535870', '535870': '747486', '747486': 'a0918a', '293c65': '3a425e', '405988': '637796',
      'a469a4': 'd38c6c', 'a0918a': 'd4c4a9', '637796': 'a0918a'}
rgb = lambda c: tuple(int(c[i:i + 2], 16) for i in (0, 2, 4))


GLASS = {'38203c': '562b60', '562b60': '7e4488', '7e4488': 'a469a4', 'a469a4': 'd38c6c'}


def brighter(plate, table=UP):
    out = plate.copy()
    for a, b in table.items():
        out[(plate[..., :3] == rgb(a)).all(-1)] = (*rgb(b), 255)
    return out


def light(plate, far, seed, near=0.5, play=0.1, n=N, table=UP):
    """`far` = how far from the fire, 1 where its light ends; (drawings cut to what changes, the corner)"""
    h, w = far.shape
    lit = brighter(plate, table)
    twice = brighter(lit, table)
    grain = noise((h, w), 1.6, seed) * 0.5 + noise((h, w), 5, seed + 1) * 0.5
    changes = (lit != plate).any(-1)
    flick = [np.sin(turn(f, n) + seed) * 0.5 + np.sin(turn(f, n) * 3 + 1.7 * seed) * 0.55 + np.sin(turn(f, n) * 5 + seed * 0.7) * 0.3 for f in range(n)]
    out = []
    for f in range(n):
        reach = near + play * flick[f]
        v = far + (grain - 0.5) * 0.5
        a = page(w, h)
        one = changes & (v < reach)
        a[one] = lit[one]
        two = changes & (v < reach - 0.3)
        a[two] = twice[two]
        out.append(dabs(a, 4))
    return cut(out)


def cut(drawings):
    """all drawings cut to the box any of them needs"""
    any_ = np.any([d[..., 3] > 0 for d in drawings], 0)
    ys, xs = np.nonzero(any_)
    x0, y0, x1, y1 = xs.min(), ys.min(), xs.max() + 1, ys.max() + 1
    return [d[y0:y1, x0:x1] for d in drawings], int(x0), int(y0)


def away(shape, x, y, rx, ry):
    Y, X = np.mgrid[0:shape[0], 0:shape[1]]
    return np.hypot((X - x) / rx, (Y - y) / np.where(Y < y, ry * 1.25, ry))


def lamp(plate):
    """a lamp goes by far down the passage: its light comes up the arches one after the other, and goes"""
    h, w = plate.shape[:2]
    Y, X = np.mgrid[0:h, 0:w]
    inside = (X > 412) & (X < 508) & (Y < 118)
    depth = np.hypot((X - 451) / 1.0, (Y - 133) / 1.35)
    lit, twice = brighter(plate), brighter(brighter(plate))
    grain = (noise((h, w), 2, 31) - 0.5) * 13
    # where it is near, the stones are the colour the torches give them
    warm = twice.copy()
    for a_, b_ in (('747486', 'ad6552'), ('a0918a', 'd38c6c'), ('535870', '825331'), ('637796', 'ad6552'), ('d4c4a9', 'f3b98b')):
        warm[(lit[..., :3] == rgb(a_)).all(-1)] = (*rgb(b_), 255)
    out = []
    for f in range(14):
        p = f / 13
        ring = 12 + 84 * p ** 0.85
        band = 20 * np.sin(np.pi * np.clip(p * 0.94 + 0.03, 0, 1)) ** 0.6
        off = np.abs(depth + grain - ring)
        a = page(w, h)
        one = inside & (off < band) & (lit != plate).any(-1)
        a[one] = lit[one]
        two = one & (off < band * 0.5)
        a[two] = warm[two]
        out.append(dabs(a, 5))
    return cut(out)


# ── water and lava ──────────────────────────────────────────────────────────
def rings(plate):
    """the drop comes down at 413,238 of the base game's plate: two rings go out over the puddle and lie down"""
    out = []
    h, w = 24, 74
    Y, X = np.mgrid[0:h, 0:w]
    for f in range(12):
        a = page(w, h)
        for late, strong in ((0, 1), (3, 0.7)):
            p = (f - late) / 8
            if not 0 <= p <= 1:
                continue
            r = 2 + 30 * p ** 0.7
            d = np.hypot((X - 37), (Y - 9) * 3.1) - r
            on = np.abs(d) < (1.3 if p < 0.5 else 0.8)
            # the far side is the brighter one, and the ring opens as it goes
            gaps = noise((h, w), (0.7, 2.5), 5 + late)
            on &= gaps > p * 0.75 - 0.1
            fill(a, on, 'S' if p < 0.35 * strong + 0.1 else 's' if p < 0.7 else 'B')
        if f < 4:
            # the crown of the splash
            for k, (sx, sy) in enumerate(((-3, 0), (3, 0), (0, 1))):
                t = (f + 1) / 4
                x, y = 37 + round(sx * t * 1.6), 8 - round(7 * 4 * t * (1 - t) * (0.7 + 0.3 * sy))
                if 0 <= y < h:
                    a[y, x] = colour('Q' if f < 2 else 'S')
        out.append(a)
    return out


def splash(wide, seed):
    """where the fall comes down: drops thrown up on short arcs, foam along the foot"""
    rng = np.random.default_rng(seed)
    drops = [(rng.uniform(0.12, 0.88), rng.uniform(-9, 9), rng.uniform(6, 17), rng.integers(0, N), rng.integers(5, 9)) for _ in range(9)]
    h, w = 24, wide + 22
    boil = noise((5, N * 4, w), (0.6, 2, 1.4), seed)
    out = []
    for f in range(N):
        a = page(w, h)
        for x in range(w):
            edge = 1 - ((x - w / 2) / (wide / 2 + 4)) ** 2
            if edge <= 0:
                continue
            top = round(4.2 * edge * (0.25 + boil[2, (4 * f) % (N * 4), x]))
            for k in range(top):
                a[h - 1 - k, x] = colour('I' if k == top - 1 and top > 2 else 'G' if k >= top - 2 else 'g')
        for at, sx, up, start, life in drops:
            t = ((f - start) % N) / life
            if t >= 1:
                continue
            x, y = round(11 + at * wide + sx * t), round(h - 4 - up * 4 * t * (1 - t))
            if 0 <= x < w - 1 and 0 <= y < h - 1:
                c = 'I' if t < 0.3 else 'G' if t < 0.6 else 'O'
                a[y, x] = colour(c)
                if t < 0.55:
                    a[y + 1, x] = colour('G' if t < 0.3 else 'g')
        out.append(a)
    return out


def crystals(plate, boxes, seed):
    """the glow rises through the crystals from the root, holds at the tips and is gone again"""
    h, w = plate.shape[:2]
    Y, X = np.mgrid[0:h, 0:w]
    warm = np.any([(plate[..., :3] == rgb(c)).all(-1) for c in ('ed713e', 'e6a64b', 'd34242', 'ad6552', 'd38c6c', 'ffce73', '9c263d')], 0)
    lit, twice = brighter(plate), brighter(brighter(plate))
    out = []
    for f in range(N):
        a = page(w, h)
        for k, points in enumerate(boxes):
            where = poly((h, w), points) & warm
            ys = np.nonzero(where)[0]
            v = (ys.max() - Y) / max(1, ys.max() - ys.min())
            p = ((f + 5 * k) % N) / N
            front = np.clip(p * 2.4, 0, 1.3)
            back = np.clip(p * 2.4 - 1.25, 0, 1.3)
            on = where & (v + 0.12 * np.sin(X * 0.9) < front) & (v + 0.12 * np.sin(X * 0.7) >= back)
            a[on] = lit[on]
            tip = on & (np.abs(v - (front + back) / 2) < 0.16)
            a[tip] = twice[tip]
        out.append(a)
    return cut(out)


# ── creatures ───────────────────────────────────────────────────────────────
def bat(size):
    """six drawings of one wingbeat; the wings fold on the way up"""
    out = []
    w, h = (15, 11) if size == 0 else (27, 19) if size == 1 else (45, 31)
    cx, cy, k = w // 2, h // 2, (w - 3) / 2
    for f in range(6):
        beat = np.cos(turn(f, 6))               # 1 up, -1 down
        fold = 0.76 + 0.24 * abs(beat) if f < 4 else 0.62
        a = page(w, h)
        for side in (-1, 1):
            tip = (cx + side * k * fold, cy - beat * k * 0.52)
            elbow = (cx + side * k * 0.45 * fold, cy - beat * k * 0.34 - k * 0.14)
            drop = k * 0.34
            wing = [(cx, cy - k * 0.1), elbow, tip, (cx + side * k * 0.78 * fold, cy - beat * k * 0.26 + drop * 0.7), (cx + side * k * 0.55 * fold, cy - beat * k * 0.16 + drop * 0.35),
                    (cx + side * k * 0.32 * fold, cy + drop * 1.05), (cx, cy + k * 0.16)]
            m = poly((h, w), wing)
            fill(a, m, 'P')
            if size:
                fill(a, m & ~nd.binary_erosion(m, np.ones((3, 3))) & (np.mgrid[0:h, 0:w][0] < cy - beat * k * 0.2), 'v')
                # the fingers
                for end in (wing[3], wing[5]):
                    for t in np.linspace(0, 1, 30):
                        x, y = elbow[0] + (end[0] - elbow[0]) * t, elbow[1] + (end[1] - elbow[1]) * t
                        xi, yi = int(x), int(y)
                        if 0 <= xi < w and 0 <= yi < h and m[yi, xi]:
                            a[yi, xi] = colour('p')
        by = cy + round(beat * k * 0.07)
        r = max(1.4, k * 0.17)
        fill(a, oval((h, w), cx + 0.5, by + 0.5, r, r * 1.45), 'p')
        if size:
            fill(a, oval((h, w), cx + 0.5, by - r * 0.5, r * 1.05, r), 'P')
            for side in (-1, 1):
                ear = poly((h, w), [(cx + 0.5 + side * r * 0.25, by - r), (cx + 0.5 + side * r * 1.1, by - r * 2.3), (cx + 0.5 + side * r * 1.15, by - r * 0.6)])
                fill(a, ear, 'P')
                a[int(by - r * 0.5), cx + side * max(1, round(r * 0.45))] = colour('G')
        else:
            a[by - 1, cx - 1] = a[by - 1, cx + 1] = colour('g')
        out.append(ink(a))
    return out


def rat():
    """ten drawings of the run, eight of the sniffing; it looks to the right, 27 x 15"""
    out = []
    w, h = 29, 16

    def one(run, lift, leg, tail, up=0, nose=0):
        a = page(w, h)
        foot = h - 2
        hump = oval((h, w), 13.5, foot - 4.6 + lift, 6.2, 3.9)
        fill(a, hump, 'D')
        fill(a, hump & oval((h, w), 12.5, foot - 6.4 + lift, 5, 2.4), 'e')
        fill(a, hump & oval((h, w), 14, foot - 2.0 + lift, 5, 1.8), 'd')
        hx, hy = 20 - up * 0.2, foot - 4.4 + lift - up
        head = oval((h, w), hx, hy, 3.4, 2.6) | poly((h, w), [(hx, hy - 1.8), (hx + 6, hy + 0.9 - nose), (hx + 5, hy + 2 - nose), (hx, hy + 2.4)])
        fill(a, head, 'e')
        fill(a, head & (np.mgrid[0:h, 0:w][0] > hy + 0.6), 'D')
        ear = oval((h, w), hx - 1.6, hy - 2.7, 1.7, 1.8)
        fill(a, ear, 'E')
        put = lambda x, y, c: 0 <= int(x) < w and 0 <= int(y) < h and a.__setitem__((int(y), int(x)), colour(c))
        put(hx - 1.6, hy - 2.7, 'A')
        put(hx + 1.6, hy - 0.6, 'G')
        put(hx + 6, hy + 1.2 - nose, 'A')
        for x, y in leg:
            put(x, foot, 'A'); put(x, foot - 1, 'D')
            if y:
                put(x, foot, 'd'); a[foot, int(x)] = 0; put(x + 1, foot - 1, 'A')
        a = ink(a)
        last = (8, foot - 4 + lift)
        for i in range(8):
            x, y = 7 - i, foot - 3.2 + lift + tail(i)
            put(x, y, 'A' if i < 6 else 'a')
        return a

    for f in range(10):
        p = turn(f, 10)
        lift = -max(0, np.sin(p)) * 1.6
        front, back = 18 + 3.2 * np.cos(p), 9.5 - 3.2 * np.cos(p)
        legs = [(front, np.sin(p) > 0.3), (front - 2, np.sin(p + 0.8) > 0.3), (back, np.sin(p + 0.4) > 0.5), (back + 2, np.sin(p + 1.2) > 0.5)]
        out.append(one(True, lift, legs, lambda i, p=p: -0.5 * i + 1.6 * np.sin(i * 0.8 - p)))
    for f in range(8):
        up = [0, 1, 2, 2, 2, 2, 1, 0][f]
        out.append(one(False, 0, [(18, 0), (16, 0), (10, 0), (12, 0)], lambda i, f=f: 1.2 * np.sin(i * 0.7 - turn(f, 8)) - 0.1 * i, up, [0, 0, 1, 0, 1, 0, 0, 0][f]))
    return out


def spider():
    """six drawings: the legs draw in and reach out"""
    out = []
    w, h = 15, 12
    for f in range(6):
        reach = np.sin(turn(f, 6))
        a = page(w, h)
        for side in (-1, 1):
            for k in range(4):
                bend = (k - 1.5) * 1.9
                spread = 1 + 0.16 * reach * (-1) ** k
                knee, foot = (7 + side * 3.4 * spread, 5.5 + bend * 0.75 - 1.6), (7 + side * 6 * spread, 6.5 + bend * 1.35)
                for (x0, y0), (x1, y1) in (((7, 6), knee), (knee, foot)):
                    for t in np.linspace(0, 1, 14):
                        x, y = round(x0 + (x1 - x0) * t), round(y0 + (y1 - y0) * t)
                        if 0 <= x < w and 0 <= y < h:
                            a[y, x] = colour('K')
        fill(a, oval((h, w), 7.5, 4.9, 2.9, 2.9), 'K')
        fill(a, oval((h, w), 6.8, 4.1, 1.5, 1.4), 'P')
        fill(a, oval((h, w), 7.5, 8.3, 1.9, 1.6), 'K')
        a[9, 6] = a[9, 8] = colour('R')
        out.append(a)
    return out


def fish():
    """the lava's own: one leap in fourteen drawings, 64 x 62, out at the right, in at the left"""
    out = []
    w, h = 66, 62
    for f in range(14):
        p = (f + 0.35) / 13.4
        x, y = 56 - 46 * p, h - 4 - 46 * 4 * p * (1 - p)
        ang = np.arctan2(-46 * 4 * (1 - 2 * p), -46)
        a = page(w, h)
        Y, X = np.mgrid[0:h, 0:w] + 0.5
        u = (X - x) * np.cos(ang) + (Y - y) * np.sin(ang)
        v = -(X - x) * np.sin(ang) + (Y - y) * np.cos(ang)
        bend = 1.6 * np.sin(f * 1.5) * (u / 8) ** 2 * np.sign(-u)
        v = v - np.where(u < 0, bend, 0)
        body = (u / 8.2) ** 2 + (v / (3.7 * np.clip(1.15 - 0.05 * np.maximum(0, -u), 0.4, 1.15))) ** 2 < 1
        tail = (u < -6) & (u > -13) & (np.abs(v) < (-u - 5) * 0.62) & ~((u < -10.2) & (np.abs(v) < (-u - 10) * 0.9))
        fin = (u > -3) & (u < 3.5) & (v > 2.4) & (v < 5.6 - np.abs(u) * 0.5) if np.cos(ang) < 0 else (u > -3) & (u < 3.5) & (v < -2.4) & (v > -5.6 + np.abs(u) * 0.5)
        fill(a, tail | fin, 'R')
        # dark on top, so that it is seen before the lava
        fill(a, body, 'P')
        belly = v if np.cos(ang) < 0 else -v
        fill(a, body & (belly < 0.9), 'M')
        fill(a, body & (belly < -0.9), 'O')
        fill(a, body & (belly < -2.2), 'G')
        fill(a, body & (np.abs((u + 2) % 4.5) < 1.1) & (u < 3) & (belly > -1), 'p')
        eye = np.argmin(np.hypot(u - 5, v - (1 if np.cos(ang) < 0 else -1)))
        a = ink(a)
        a.reshape(-1, 4)[eye] = colour('I')
        # below the lava there is nothing to see
        a[h - 4:] = 0
        # what it takes up with it, and where it went in
        rng = np.random.default_rng(77)
        for k in range(8):
            start = 0 if k < 4 else 11.2
            t = (f - start) / 5.5
            if 0 <= t < 1:
                sx = (rng.uniform(-10, 10))
                px, py = round((54 if k < 4 else 10) + sx * t), round(h - 5 - (8 + 2 * (k % 4)) * 4 * t * (1 - t))
                if 0 <= px < w and 0 <= py < h:
                    a[py, px] = colour('G' if t < 0.5 else 'O')
            else:
                rng.uniform()
        out.append(a)
    return out


def ghost():
    """twelve drawings of it floating, looking to the right: a hood with a face in its shadow, thin below"""
    out = []
    w, h = 38, 46
    Y, X = np.mgrid[0:h, 0:w] + 0.5
    grain = noise((h, w), (2.4, 0.9), 12)
    for f in range(N):
        p = turn(f)
        down = np.clip((Y - 14) / 28, 0, 1)
        sway = 2.6 * np.sin(p - Y / 7) * down - 9 * down ** 1.5
        x = X - 21 - sway
        half = np.where(Y < 13, np.sqrt(np.clip(1 - ((Y - 13) / 10.5) ** 2, 0, 1)) * 9.4, 9.4 + 1.5 * np.sin((Y - 13) / 7) - 5.5 * down ** 2)
        hem = 38 + 3.4 * np.sin(x * 0.8 + p) + 1.8 * np.sin(x * 1.7 - 2 * p)
        body = (np.abs(x) < half) & (Y < hem) & (Y > 2.5)
        reach = 1.4 * np.sin(p + 1)
        arm = [oval((h, w), 29 + reach, 22 + 1.4 * np.sin(p), 4.5, 2.4), oval((h, w), 33 + reach, 23 + 1.4 * np.sin(p), 2.4, 2)]
        a = page(w, h)
        fill(a, body, 'v')
        fill(a, body & (x < -half + 4 + 2 * grain), 'P')
        fill(a, body & (x > half * 0.25) & (x < half - 1.5) & (Y > 20), 'V')
        folds = body & (Y > 21) & (np.abs(np.sin(x * 0.62 + 0.5 * np.sin(p + Y / 9))) < 0.2)
        fill(a, folds, 'P')
        fill(a, body & (Y < 7.5) & (x > -4) & (x < 5.5) & (Y > 3.6), 'V')
        # the hood's opening, and two lights in it
        face = ((X - 24.5) / 5.7) ** 2 + ((Y - 13.2) / 6.6) ** 2 < 1
        rim = nd.binary_dilation(face) & ~face & body
        fill(a, rim, 'V')
        fill(a, face & body, 'p')
        fill(a, face & body & (((X - 25.2) / 4.6) ** 2 + ((Y - 13.8) / 5.4) ** 2 < 1), 'K')
        if f != 8:
            for ex in (22.5, 27.5):
                fill(a, oval((h, w), ex, 12.6, 1.5, 1.9), 'S')
                a[12, int(ex)] = colour('I')
        else:
            a[12, 21:24] = a[12, 26:29] = colour('s')
        fill(a, arm[0], 'v')
        fill(a, arm[0] & (Y < 21.4 + 1.4 * np.sin(p)), 'V')
        fill(a, arm[1], 'q')
        whole = a[..., 3] > 0
        edge = whole & ~nd.binary_erosion(whole) & (Y < 27) & ~arm[1]
        fill(a, edge, 'p')
        gone = whole & (Y > 27) & (grain < (Y - 27) / 15)
        a[gone] = 0
        gone = whole & (Y > 33) & ((X.astype(int) + Y.astype(int)) % 2 == 0)
        a[gone] = 0
        out.append(dabs(a, 2) if f else a)
    return out


def steam(seed):
    """off the cauldron: three ribbons that wind up and thin out, twelve drawings to the loop"""
    w, h = 40, 54
    out = []
    for f in range(N):
        a = page(w, h)
        for k, (foot, high, wind) in enumerate(((11, 42, 5.2), (20, 52, 6.4), (29, 38, 4.8))):
            for up in range(high):
                v = up / high
                # the ribbon is broken into pieces that go up
                if (up / 15 - f / N + k * 0.37) % 1 > 0.74 - 0.3 * v:
                    continue
                x = foot + (0.8 + 4.2 * v) * np.sin(up / wind - turn(f) + k * 2 + seed)
                wide = 3 if 0.12 < v < 0.5 else 2 if v < 0.8 else 1
                for d in range(wide):
                    px = round(x) + d - wide // 2
                    if 0 <= px < w and not (v > 0.62 and (px + up) % 2):
                        a[h - 1 - up, px] = colour('V' if d == 0 and v < 0.6 else 'v' if v < 0.75 else 'P')
        out.append(a)
    return out


# ── the scenes ──────────────────────────────────────────────────────────────
def scenes():
    """{sheet: [(name, place, drawings)]}"""
    plate = lambda s, n='base': np.array(Image.open(SCENE / s / f'{n}.png').convert('RGBA'))
    mg, fg, sfg = plate('mg'), plate('fg'), plate('sfg')
    size = mg.shape[:2]
    out = {'mg': [], 'fg': [], 'sfg': [], 'critters': []}

    def put(sheet, name, drawings, x=None, y=None, **more):
        if x is None:
            drawings, x, y = drawings
        # (one that is played once is as long as there is something on it)
        if 'fps' not in more:
            drawings = [d for d in drawings if d.any()]
        assert all(d.any() for d in drawings), f'{sheet} {name}: an empty drawing'
        if name.endswith('light'):
            # the drawing with the most light in it: what a flare holds
            more['bright'] = int(np.argmax([(d[..., 3] > 0).sum() for d in drawings]))
        out[sheet].append((name, drawings, {'x': int(x), 'y': int(y), **more}))

    def flame(sheet, x, y, wide, tall, seed, fps=12, name='fire'):
        """its foot at x, y"""
        room = (wide + 9, round(tall * 1.42) + 5)
        low, high = fire(wide, tall, seed, room), fire(round(wide * 1.12), round(tall * 1.38), seed, room)
        at = dict(x=x - (room[0] - 1) // 2, y=y - room[1] + 1, fps=fps, phase=seed * 5 % N, emberX=int(x), emberY=int(y - tall * 0.8))
        put(sheet, name, low + high, **at)

    # the base game: two torches
    put('mg', 'light', light(mg, away(size, 37, 92, 62, 74), 3), fps=8)
    put('mg', 'light', light(mg, np.where(np.mgrid[0:size[0], 0:size[1]][1] > 378, away(size, 401, 92, 44, 66), 9), 8), fps=8)
    flame('mg', 37, 103, 12, 21, 1)
    flame('mg', 401, 103, 12, 21, 2)
    put('mg', 'lamp', lamp(mg))
    put('mg', 'ring', rings(mg), 413 - 37, 238 - 9)
    # the free games: the lava lights the left wall, the braziers their pillars
    Y, X = np.mgrid[0:size[0], 0:size[1]]
    fall = np.min([away(size, x, y, 34, 44) for x, y in ((36, 75), (40, 120), (44, 165), (56, 205), (70, 232))], 0)
    put('fg', 'light', light(fg, np.where(X < 100, fall, 9), 5, 0.52, 0.09), fps=7)
    put('fg', 'light', light(fg, np.where(X > 378, np.minimum(away(size, 393, 176, 34, 50), away(size, 452, 180, 30, 46)), 9), 6, 0.52, 0.09), fps=7)
    flame('fg', 117, 187, 21, 24, 3)
    flame('fg', 393, 193, 21, 24, 4)
    put('fg', 'crystal', crystals(fg, [[(60, 145), (84, 145), (84, 170), (60, 170)], [(2, 176), (38, 176), (38, 212), (2, 212)]], 1), fps=7)
    put('fg', 'splash', splash(20, 2), 58 - 21, 229 - 23, fps=12)
    # the boss's hall: the alcoves' torches, five candles on either side
    put('sfg', 'light', light(sfg, np.where(X < 62, away(size, 28, 108, 40, 80), 9), 4), fps=8)
    put('sfg', 'light', light(sfg, np.where(X > 452, away(size, 484, 108, 40, 80), 9), 9), fps=8)
    flame('sfg', 28, 119, 13, 23, 5)
    flame('sfg', 484, 119, 13, 23, 6)
    cream = np.any([(sfg[..., :3] == rgb(c)).all(-1) for c in ('fff0d2', 'e7d8bc', 'd4c4a9')], 0)
    lab, n = nd.label(cream & (Y > 136) & (Y < 164) & (((X > 78) & (X < 128)) | ((X > 367) & (X < 418))), np.ones((3, 3)))
    k = 0
    for i in range(1, n + 1):
        ys, xs = np.nonzero(lab == i)
        if len(ys) < 12:
            continue
        put('sfg', 'candle', candle(k), round((xs.min() + xs.max()) / 2) - 2, ys.min() - 9, fps=9)
        k += 1
    print(k, 'candles')
    put('sfg', 'steam', steam(3), 447 - 20, 178 - 52, fps=8)
    put('sfg', 'ghost', ghost(), 0, 0, fps=8)
    for i in range(3):
        put('critters', f'bat{i}', bat(i), 0, 0)
    put('critters', 'rat', rat(), 0, 0)
    put('critters', 'spider', spider(), 0, 0)
    put('fg', 'fish', fish(), 88 - 66, 244 - 58)
    # upright: what the board and the logo leave open is above and below the board
    port = {s: plate(s, 'base_portrait') for s in ('mg', 'fg', 'sfg')}
    tall = port['mg'].shape[:2]
    PY, PX = np.mgrid[0:tall[0], 0:tall[1]]
    put('mg', 'p_light', light(port['mg'], np.where(PX < 72, np.minimum(away(tall, 2, 90, 56, 90), away(tall, 0, 170, 50, 60)), 9), 2), fps=8)
    put('fg', 'p_light', light(port['fg'], np.minimum(away(tall, 62, 212, 70, 84), away(tall, 10, 325, 62, 46)), 3, 0.52, 0.09), fps=7)
    flame('fg', 62, 223, 21, 24, 7, name='p_fire')
    # the window of the hall: inside its stone arch, in its own violets
    pane = poly(tall, [(95, 150), (95, 92), (103, 72), (116, 58), (130, 50), (144, 58), (157, 72), (166, 92), (166, 150)])
    put('sfg', 'p_light', light(port['sfg'], np.where(pane, away(tall, 130, 88, 48, 66), 9), 7, 0.55, 0.14, table=GLASS), fps=5)
    return out, {'mg': mg, 'fg': fg, 'sfg': sfg}, port


def sheet_of(cels, widest=1020):
    order = sorted(range(len(cels)), key=lambda i: (-cels[i].shape[0], -cels[i].shape[1]))
    spots, px, py, row = {}, 0, 0, 0
    for i in order:
        h, w = cels[i].shape[:2]
        if px + w > widest:
            px, py, row = 0, py + row + 1, 0
        spots[i] = (px, py)
        px, row = px + w + 1, max(row, h)
    im = Image.new('RGBA', (max(spots[i][0] + cels[i].shape[1] for i in order), py + row))
    for i in order:
        im.paste(Image.fromarray(cels[i]), spots[i])
    return im, spots


def retire(places):
    """what these replace, out of the older sheets (scene/<s>/life_*.webp, sceneLife.json); nothing to do the second time"""
    for key, plan in places.items():
        if not key.endswith(('_land', '_port')) or not plan['sheet']:
            continue
        candles = lambda it: key == 'sfg_land' and it['y'] == 135
        stay = [it for it in plan['items'] if it['type'] != 'glow' and 'emberX' not in it and not candles(it)]
        if len(stay) == len(plan['items']):
            continue
        file = SCENE / plan['sheet']
        if not stay:
            # an empty sheet is no sheet
            file.with_suffix('.webp').unlink(); file.with_suffix('.json').unlink()
            plan.update(sheet=None, items=[])
            print(key, 'has nothing left')
            continue
        meta = json.loads(file.with_suffix('.json').read_text('utf-8'))
        art_ = Image.open(file.with_suffix('.webp')).convert('RGBA')
        names = list(meta['frames'])
        keep = sorted({k for it in stay for k in it['frames']})
        cels = []
        for k in keep:
            b = meta['frames'][names[k]]['frame']
            cels.append(np.array(art_.crop((b['x'], b['y'], b['x'] + b['w'], b['y'] + b['h']))))
        im, spots = sheet_of(cels)
        meta['frames'] = {names[k]: {**meta['frames'][names[k]], 'frame': {'x': spots[i][0], 'y': spots[i][1], 'w': cels[i].shape[1], 'h': cels[i].shape[0]}} for i, k in enumerate(keep)}
        meta['meta']['size'] = {'w': im.width, 'h': im.height}
        if 'animations' in meta:
            meta['animations'] = {a: [n for n in v if n in meta['frames']] for a, v in meta['animations'].items()}
        for it in stay:
            it['frames'] = [keep.index(k) for k in it['frames']]
        plan['items'] = stay
        replaced(file.with_suffix('.webp'), lambda p, im=im: im.save(p, 'WEBP', lossless=True, quality=100, method=6, exact=True))
        replaced(file.with_suffix('.json'), lambda p, meta=meta: p.write_text(json.dumps(meta), 'utf-8'))
        print(key, len(names), '->', len(keep))
    places.pop('critters', None)


def main():
    made, plates, port = scenes()
    if len(sys.argv) > 1:
        shots = []
        for f in (0, 2, 4):
            for s, p in plates.items():
                im = Image.fromarray(p.copy())
                for name, d, at in made[s]:
                    if name in ('ghost',) or name.startswith('p_'):
                        continue
                    k = (f + at.get('phase', 0)) % N if 'fps' in at else {'fish': 3 + f, 'lamp': 4 + 2 * f, 'ring': 1 + 2 * f}[name]
                    im.alpha_composite(Image.fromarray(d[k]), (max(0, at['x']), max(0, at['y'])))
                left, right = im.crop((0, 40, 128, 262)), im.crop((372, 0, 512, 250))
                shots.append((left, right))
        o = Image.new('RGB', (274 * 2 * 3, 250 * 2 * 3))
        for i, (a, b) in enumerate(shots):
            x, y = i % 3 * 548, i // 3 * 500
            o.paste(a.convert('RGB').resize((256, 444), 0), (x, y)); o.paste(b.convert('RGB').resize((280, 500), 0), (x + 260, y))
        o.save(sys.argv[1])
        c = Image.new('RGB', (1500, 900), (58, 66, 94)); x = y = row = 0
        for name, d, at in made['critters'] + [m for s in ('mg', 'fg', 'sfg') for m in made[s] if m[0] in ('ghost', 'fish', 'fire', 'candle', 'steam')]:
            for cel in d:
                im = Image.fromarray(cel); im = im.resize((im.width * 2, im.height * 2), 0)
                if x + im.width > 1500:
                    x, y, row = 0, y + row + 4, 0
                c.paste(im, (x, y), im); x += im.width + 4; row = max(row, im.height)
        c.save(sys.argv[1].replace('.png', '_cels.png'))
        return
    places = {}
    for sheet, things in made.items():
        cels, seen, items = [], {}, []
        for name, drawings, at in things:
            index = []
            for d in drawings:
                key = (d.shape, d.tobytes())
                if key not in seen:
                    seen[key] = len(cels)
                    cels.append(np.ascontiguousarray(d))
                index.append(seen[key])
            items.append({'name': name, 'frames': index, **at})
        im, spots = sheet_of(cels)
        file = SCENE / ('critters' if sheet == 'critters' else f'stir_{sheet}')
        frames = {}
        for i, cel in enumerate(cels):
            box = {'w': cel.shape[1], 'h': cel.shape[0]}
            frames[f'{file.name}_{i:03d}'] = {'frame': {'x': spots[i][0], 'y': spots[i][1], **box}, 'rotated': False, 'trimmed': False, 'spriteSourceSize': {'x': 0, 'y': 0, **box}, 'sourceSize': box, 'anchor': {'x': 0, 'y': 0}}
        meta = {'frames': frames, 'meta': {'image': f'{file.name}.webp', 'format': 'RGBA8888', 'size': {'w': im.width, 'h': im.height}, 'scale': '1', 'source': 'design/build_scene_stir.py'}}
        replaced(file.with_suffix('.webp'), lambda p, im=im: im.save(p, 'WEBP', lossless=True, quality=100, method=6, exact=True))
        replaced(file.with_suffix('.json'), lambda p, meta=meta: p.write_text(json.dumps(meta, separators=(',', ':')), 'utf-8'))
        places[sheet] = items
        print(sheet, len(cels), 'drawings', im.size, file.with_suffix('.webp').stat().st_size // 1024, 'KB')
    older = APP / 'src/game/sceneLife.json'
    life = json.loads(older.read_text('utf-8'))
    retire(life)
    replaced(older, lambda p: p.write_text(json.dumps(life, indent=1), 'utf-8'))
    lines = ',\n'.join(f'\t"{k}": [\n' + ',\n'.join('\t\t' + json.dumps(i) for i in v) + '\n\t]' for k, v in places.items())
    replaced(APP / 'src/game/sceneStir.json', lambda p: p.write_text('{\n' + lines + '\n}\n', 'utf-8'))


if __name__ == '__main__':
    main()
