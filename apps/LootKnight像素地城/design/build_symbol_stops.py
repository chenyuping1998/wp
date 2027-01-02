"""What every symbol does when its reel stops: 36 drawings of each at 30 a second (2027-01-01).

Until now a landing was the act's 13 drawings, one of them up for a third of a second, and the picture of the moment
moved and turned as a whole by the game: small, and its dots came off the grid. This is the first thing anybody sees of
the game (使用者：「評審主要進來最先看到這一塊，必須做的流暢自然生動有趣，獎圖動作要大」), so each object is taken
apart here and acts with its own parts, on the dot grid, the whole motion in the drawings:

    H1 sword     wrenched left and right, flies out of the stone, turns head over heels and stabs back into it
    H2 helmet    somersaults, its plume after it, lands, and somebody inside looks left and right and ducks
    H3 book      leaps open and leafs through its pages in the air, claps shut
    H4 flask     fizzes, shoots its cork, rocks with what is in it, catches the cork
    H5 bag       leaps, and its coins fountain out and drop round it
    L1 ruby      springs from its claws spinning, tips its table to the eye, drops and bounces
    L2 sapphire  tossed high, two turns head over heels
    L3 emerald   spins up, comes apart in three, snaps together
    L4 amethyst  hops, and its crystals punch out one after the other

Time, in drawings (one beat of the music is 13.6): 0-4 touchdown, ~13 the top of the leap, 27 it comes down (all of them,
on the second beat), 35 at rest. The source drawings are design/cels/symbol_frames.* and design/gem_art.py.

and what they do when they pay (34 drawings, `WIN_DRAWS`) and now and then on a standing board (30, `IDLE_DRAWS`).

    python design/build_symbol_stops.py [preview.png [codes [s|w|d]]]
-> static/assets/sprites/lootKnight/symbolFrames/stop_frames.{webp,json}: hh<code>s01..s36, w01..w34, d01..d30 on a 116 x 116 canvas round
   the 42 x 42 symbol, trimmed. src/game/symbolFrameAct.ts plays them.
"""

import json
import math
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
from PIL import Image
from scipy.ndimage import label

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import gem_art  # noqa: E402
from pixel_kit import colour, replaced  # noqa: E402

N, PAD = 116, 23  # the canvas; a 70 x 70 stored drawing sits PAD in from its corner
COUNT = 36
DOWN = 27
GROUND = PAD + 55
STORE = HERE / 'cels/symbol_frames'
OUT = HERE.parent / 'static/assets/sprites/lootKnight/symbolFrames/stop_frames.webp'
INK = np.array((0x15, 0x13, 0x21, 255), np.uint8)

_sheet = np.asarray(Image.open(STORE.with_suffix('.webp')).convert('RGBA'))
_frames = json.loads(STORE.with_suffix('.json').read_text(encoding='utf-8'))['frames']


def hexed(text):
    return np.array([int(text[i:i + 2], 16) for i in (0, 2, 4)] + [255], np.uint8)


def stored(name):
    f = _frames['hh' + name]['frame']
    out = np.zeros((N, N, 4), np.uint8)
    out[PAD:PAD + f['h'], PAD:PAD + f['w']] = _sheet[f['y']:f['y'] + f['h'], f['x']:f['x'] + f['w']]
    return out


# ── moving dots about ──────────────────────────────────────────────────────────────────────────────────────────────
def over(below, piece):
    solid = piece[..., 3] > 0
    below[solid] = piece[solid]
    return below


def moved(art, dx, dy):
    dx, dy = int(round(dx)), int(round(dy))
    out = np.zeros_like(art)
    out[max(0, dy):N + min(0, dy), max(0, dx):N + min(0, dx)] = art[max(0, -dy):N - max(0, dy), max(0, -dx):N - max(0, dx)]
    return out


def ring(art, ink=INK):
    solid = art[..., 3] > 0
    near = np.zeros_like(solid)
    near[1:] |= solid[:-1]
    near[:-1] |= solid[1:]
    near[:, 1:] |= solid[:, :-1]
    near[:, :-1] |= solid[:, 1:]
    out = art.copy()
    out[near & ~solid] = ink
    return out


def twice(art):
    """Scale2x: dots doubled, staircases smoothed, no new colours"""
    p = np.pad(art, ((1, 1), (1, 1), (0, 0)))
    e, b, d, f, h = p[1:-1, 1:-1], p[:-2, 1:-1], p[1:-1, :-2], p[1:-1, 2:], p[2:, 1:-1]
    same = lambda u, v: (u == v).all(-1, keepdims=True)  # noqa: E731
    open_ = ~same(b, h) & ~same(d, f)
    out = np.empty((art.shape[0] * 2, art.shape[1] * 2, 4), np.uint8)
    out[::2, ::2] = np.where(open_ & same(d, b), d, e)
    out[::2, 1::2] = np.where(open_ & same(b, f), f, e)
    out[1::2, ::2] = np.where(open_ & same(d, h), d, e)
    out[1::2, 1::2] = np.where(open_ & same(h, f), f, e)
    return out


_big = {}


def turned(art, degrees, pivot, sx=1.0, sy=1.0, skew=0.0, to=None):
    """Turned clockwise about `pivot` after being scaled and skewed there, the pivot ending up on `to`; sampled from an
    eightfold Scale2x, so the edges stay clean."""
    to = to or pivot
    if abs(degrees) < 0.5 and abs(sx - 1) < 0.01 and abs(sy - 1) < 0.01 and abs(skew) < 0.01:
        return moved(art, to[0] - pivot[0], to[1] - pivot[1])
    key = art.tobytes()
    if key not in _big:
        _big[key] = twice(twice(twice(art)))
    big = _big[key]
    a = math.radians(degrees)
    y, x = np.mgrid[0:N, 0:N] + 0.5
    x, y = x - to[0], y - to[1]
    u, v = x * math.cos(a) + y * math.sin(a), -x * math.sin(a) + y * math.cos(a)
    v = v / sy
    u = u / sx - skew * v
    ix, iy = np.floor((u + pivot[0]) * 8).astype(int), np.floor((v + pivot[1]) * 8).astype(int)
    ok = (ix >= 0) & (iy >= 0) & (ix < N * 8) & (iy < N * 8)
    out = np.zeros_like(art)
    out[ok] = big[iy[ok], ix[ok]]
    out[out[..., 3] == 0] = 0
    return out


def squash(art, k, low=GROUND, middle=None):
    """pressed flat by k (below 0: stretched), standing where it stands"""
    if abs(k) < 0.015:
        return art
    xs = np.nonzero(art[..., 3].any(0))[0]
    middle = (xs.min() + xs.max() + 1) / 2 if middle is None else middle
    return turned(art, 0, (middle, low), 1 + 0.62 * k, 1 - k)


# ── time ───────────────────────────────────────────────────────────────────────────────────────────────────────────
def ramp(t, a, b):
    x = min(1.0, max(0.0, (t - a) / (b - a)))
    return x * x * (3 - 2 * x)


def line(t, a, b):
    return min(1.0, max(0.0, (t - a) / (b - a)))


def arc(t, a, b):
    """a leap: 0 at both ends, 1 at the top"""
    x = (t - a) / (b - a)
    return 0.0 if x <= 0 or x >= 1 else 4 * x * (1 - x)


def hang(t, a, b):
    """a leap that hangs at the top longer than it should"""
    return 1 - (1 - arc(t, a, b)) ** 1.7


def keyed(t, points):
    """through (time, value) points, eased between them"""
    for (a, u), (b, v) in zip(points, points[1:]):
        if t <= b:
            return u + (v - u) * ramp(t, a, b)
    return points[-1][1]


#: touchdown, and how flat it is pressed in each drawing of it
TOUCH = [(0, 0.10), (1, 0.24), (2, 0.14), (3.2, -0.07), (4.6, 0.0)]


def drops(out, t, at, where, seeds, letters, floor=GROUND - 1, pull=0.5):
    """little pieces thrown up at `at` from `where`: (sideways, up, size) each"""
    for i, (vx, vy, size) in enumerate(seeds):
        age = t - at - (i % 3) * 0.3
        if age <= 0:
            continue
        x, y = where[0] + vx * age, where[1] - vy * age + pull * age * age
        if y > floor:
            continue
        x, y = int(round(x)), int(round(y))
        if not 2 <= y < N - 2 or not 2 <= x < N - 3:
            continue
        out[y - 1:y + 1, x:x + 2] = hexed(letters[i % len(letters)])
        if size > 1:
            out[y - 2:y, x:x + 3] = hexed(letters[i % len(letters)])
    return out


# ── H1, the sword in the stone ─────────────────────────────────────────────────────────────────────────────────────
def sword(t):
    art, rest = stored('H1a08'), stored('H1a00')
    gap = PAD + 41
    blade, stone = art.copy(), art.copy()
    blade[gap:] = 0
    stone[:gap] = 0
    middle = PAD + 34.5
    tip = PAD + 37
    home = 14  # from where the drawing holds it to where it is stuck in the stone
    if t < 5:
        return squash(rest, keyed(t, TOUCH))
    # wrenched, further each time
    if t < 10:
        lean = keyed(t, [(4.6, 0), (6, -13), (8, 15), (9, 15), (10, 3)])
        up = keyed(t, [(4.6, 0), (6, 0), (8, 3), (9, 4), (10, 8)])
        piece = turned(blade, lean, (middle, tip), to=(middle, tip + home - up))
        piece[GROUND - 9:] = 0
        out = over(piece, squash(stone, 0.12 * abs(lean) / 15))
        return drops(out, t, 7.4, (middle, GROUND - 9), [(1.9, 1.9, 2), (-1.5, 2.3, 1), (2.7, 1.3, 1)], ('747486', 'a0918a'))
    # out, over, and down again
    if t < DOWN:
        height = keyed(t, [(10, -6), (12.5, 8), (16, 14), (20, 13), (23, 9)]) if t < 23 else 9 - 23 * line(t, 23, DOWN) ** 1.6
        spin = 360 * (0.10 * line(t, 11, 13) + 0.90 * ramp(t, 11.5, 23.5))
        centre = (middle, PAD + 20)
        swing = 5 * math.sin(math.pi * line(t, 11, 23))
        fall = line(t, 23.5, DOWN)
        piece = turned(blade, spin, centre, 1 - 0.08 * fall, 1 + 0.1 * fall, to=(middle + swing, PAD + 20 - height))
        piece[GROUND - 7:] = 0
        out = over(piece, squash(stone, keyed(t, [(10, -0.1), (11.5, 0.16), (13, -0.06), (14.5, 0)])))
        return drops(out, t, 9.6, (middle, GROUND - 9), [(1.2, 3.2, 2), (-1.5, 2.9, 2), (2.1, 2.4, 1)], ('747486', 'a0918a', 'd4c4a9'))
    # home, with a thud, and it quivers
    after = t - DOWN
    quiver = 9 * math.exp(-after / 2.6) * math.cos(after * 2.0)
    sink = keyed(after, [(0, 4), (1.5, 3), (3.5, -1), (5, 0)])
    piece = turned(blade, quiver, (middle, tip), to=(middle, tip + home + sink))
    piece[GROUND - 9:] = 0
    out = over(piece, squash(stone, keyed(after, [(0, 0.3), (1, 0.22), (2.6, -0.08), (4, 0)])))
    if after >= 7.5:
        return rest
    return drops(out, t, DOWN - 0.6, (middle, GROUND - 8), [(2.0, 2.6, 2), (-2.1, 2.5, 2), (2.9, 1.7, 1), (-3.0, 1.8, 1)], ('747486', 'a0918a', 'd4c4a9'))


# ── H2, the helmet ─────────────────────────────────────────────────────────────────────────────────────────────────
PLUME = [hexed(c) for c in ('d34242', '9c263d', '681d36', 'ed713e', 'd38c6c')]


def helmet_parts():
    art = stored('H2a00')
    red = np.zeros((N, N), bool)
    for c in PLUME:
        red |= (art == c).all(-1)
    red[PAD + 34:] = False
    red[:, :PAD + 32] = False
    plume, shell = art.copy(), art.copy()
    plume[~red] = 0
    # the plume's own edge goes with it
    near = ring(ring(plume))[..., 3] > 0
    edge = near & ~red & (art[..., :3].astype(int).sum(-1) < 160) & (np.mgrid[0:N, 0:N][0] < PAD + 33)
    shell[red | edge] = 0
    parts, n = label(shell[..., 3] > 0)
    for i in range(1, n + 1):
        if (parts == i).sum() < 12:
            shell[parts == i] = 0
    return shell, plume


def helmet(t):
    shell, plume = helmet_parts()
    flat, rest = stored('H2a10'), stored('H2a00')
    base = (PAD + 35, PAD + 25)
    middle = (PAD + 33, PAD + 39)

    def whole(eyes=None, wag=0.0, grow=1.0):
        """`eyes`: (sideways, height) of somebody in there; `wag`: the plume's swing"""
        out = ring(turned(plume, wag, base, 1, grow))
        head = shell.copy()
        if eyes:
            dx, tall = eyes
            for x in (PAD + 26, PAD + 31):
                top = PAD + 41 - tall // 2
                for yy in range(top, top + tall):
                    for xx in (x + dx, x + dx + 1):
                        if (head[yy, xx] == INK).all():
                            head[yy, xx] = hexed('fff0d2')
        return over(out, head)

    if t < 2:
        return squash(flat, 0.06 if t < 1 else 0.16)
    if t < 5:
        return squash(whole(wag=keyed(t, [(2, 26), (4, -16), (5, 4)])), keyed(t, [(2, 0.16), (3.4, -0.08), (4.6, 0.0)]))
    if t < 7.5:
        return squash(whole(wag=-12 * ramp(t, 5, 7)), 0.3 * ramp(t, 4.6, 6.8))
    if t < 19:
        # over it goes, backwards, the plume dragging behind
        spin = -360 * (0.15 * line(t, 7.5, 18.6) + 0.85 * ramp(t, 8, 18.2))
        up = 18 * hang(t, 7.4, 19)
        stretch = -0.12 * max(0, 1 - (t - 7.5) / 2.5) - 0.1 * ramp(t, 16.5, 19)
        body = squash(whole(wag=keyed(t, [(7.5, 34), (12, 24), (16, 16), (19, -30)])), stretch)
        return turned(body, spin, middle, to=(middle[0], middle[1] - up))
    if t < 21:
        return squash(flat, keyed(t, [(19, 0.12), (20, 0.2), (21, 0.02)]))
    # who goes there
    after = t - 21
    wag = 24 * math.exp(-after / 3.4) * math.cos(after * 1.25)
    eyes = None
    if after >= 0.9:
        look = -1 if after < 5 else 3 if after < 9.6 else 0
        tall = 1 if after < 1.6 or 4.4 <= after < 5.4 or after >= 10.6 else 5
        eyes = (look if not 4.4 <= after < 5.4 else 0, tall)
    lean = keyed(after, [(0, 0), (2, -9), (4.3, -9), (6.4, 10), (9, 10), (11.5, 0)])
    body = squash(whole(eyes, wag), keyed(after, [(0, -0.12), (2, 0.04), (4, 0), (5, 0.1), (6.4, -0.03), (9.6, 0), (11, 0.14), (12.6, -0.04), (14, 0)]))
    if after >= 14:
        return rest
    return turned(body, lean, (middle[0], GROUND - 2))


# ── H3, the spell book ─────────────────────────────────────────────────────────────────────────────────────────────
def open_book():
    art = stored('H3a08')
    for y in range(PAD + 24):
        for x in range(PAD + 23, PAD + 47):
            if y < PAD + 17 + (6 * (1 - abs(x - PAD - 34.5) / 12)):
                art[y, x] = 0
    return art


def leaf(out, k):
    """a page on its way over, k 0 (lying on the right) .. 1 (on the left)"""
    a = math.pi * k
    spine_top, spine_low = np.array((PAD + 34.5, PAD + 24.0)), np.array((PAD + 34.5, PAD + 41.0))
    reach = np.array((13.0 * math.cos(a), -5.5 - 10.5 * math.sin(a)))
    bend = np.array((6.0 * math.cos(a) + 3.6 * math.sin(a), -2.5 - 7.5 * math.sin(a)))  # it trails what turns it
    lit, shade, words = (hexed(c) for c in (('fff0d2', 'e7d8bc', 'd38c6c') if k < 0.5 else ('e7d8bc', 'd4c4a9', 'd38c6c')))
    cells = {}
    for s in np.linspace(0, 1, 60):
        side = 2 * s * (1 - s) * bend + s * s * reach
        for v in np.linspace(0, 1, 70):
            p = spine_top + (spine_low - spine_top) * v + side
            line_ = s > 0.16 and s < 0.86 and int(v * 19) % 3 == 1 and 0.06 < v < 0.94
            cells[(int(p[1]), int(p[0]))] = words if line_ else (lit if s > 0.45 else shade)
    page = np.zeros((N, N, 4), np.uint8)
    for (y, x), c in cells.items():
        page[y, x] = c
    return over(out, ring(page, hexed('825331')))


def book(t):
    rest = stored('H3a00')
    if t < 5:
        return squash(rest, keyed(t, TOUCH))
    middle = (PAD + 34, PAD + 36)
    if t < 7:
        return squash(stored('H3a02'), 0.2 * ramp(t, 4.6, 6.4))
    if t < DOWN:
        up = 14 * (ramp(t, 6.8, 11.5) - line(t, 23, DOWN) ** 1.8) + 2.2 * math.sin((t - 12) * 0.75) * ramp(t, 11, 13) * (1 - ramp(t, 21, 23))
        steps = [(8, 'a03'), (9, 'a04'), (10, 'a05'), (11.9, 'a06')]
        name = next((n for end, n in steps if t < end), None)
        if name:
            art = stored('H3' + name)
        elif t < 24:
            art = open_book()
            # four of them, each on its way before the last one is down
            for begin in (17.6, 15.6, 13.6, 11.6):
                k = ramp(t, begin, begin + 4.6) * 0.75 + 0.25 * line(t, begin, begin + 4.6)
                if 0.02 < k < 0.98:
                    art = leaf(art, k)
        else:
            art = stored('H3a11')
        tilt = keyed(t, [(6.8, 0), (9, 13), (12, 5), (15, -9), (18.5, 9), (21.5, -7), (24, 4), (DOWN, 0)])
        return turned(art, tilt, middle, to=(middle[0], middle[1] - up))
    after = t - DOWN
    if after < 2:
        return squash(stored('H3a12'), 0.05 if after < 1 else 0.14)
    hop = 4 * arc(after, 2, 5.4)
    return moved(squash(stored('H3a13') if after < 4 else rest, keyed(after, [(2, -0.1), (4.4, 0), (5.4, 0.1), (7, 0)])), 0, -hop)


# ── H4, the flask ──────────────────────────────────────────────────────────────────────────────────────────────────
REDS = [hexed(c) for c in ('d34242', '9c263d', '681d36', 'ed713e', 'd38c6c', 'f3b98b')]


def flask_parts():
    art = stored('H4a08')
    cork, glass = art.copy(), art.copy()
    cork[PAD + 14:] = 0
    glass[:PAD + 14] = 0
    solid = glass[..., 3] > 0
    inner = solid.copy()
    for _ in range(3):
        inner[1:-1, 1:-1] &= inner[:-2, 1:-1] & inner[2:, 1:-1] & inner[1:-1, :-2] & inner[1:-1, 2:]
    inner[:PAD + 28] = False
    return glass, cork, inner


def filled(glass, inner, slope=0.0, wave=0.0, phase=0.0, level=0.0, bubbles=()):
    """the flask with its surface tilted by `slope` dots a dot, in ripples of `wave` dots"""
    red = np.zeros((N, N), bool)
    for c in REDS:
        red |= (glass == c).all(-1)
    cream = (glass == hexed('fff0d2')).all(-1)
    out = glass.copy()
    ys, xs = np.nonzero(inner)
    for y, x in zip(ys, xs):
        from_middle = x + 0.5 - (PAD + 34.5)
        top = PAD + 34 - level + slope * from_middle + wave * math.sin(from_middle * 0.55 + phase)
        if cream[y, x] and y < PAD + 37:
            continue
        if y + 0.5 > top:
            if y + 0.5 < top + 1:
                out[y, x] = hexed('ed713e')
            elif y + 0.5 < top + 4:
                out[y, x] = hexed('d34242')
            elif not red[y, x]:
                out[y, x] = hexed('9c263d')
        elif red[y, x]:
            out[y, x] = hexed('637796' if from_middle > 7 else 'a3b7c9')
    for x, y, size in bubbles:
        x, y = int(x), int(y)
        if inner[y, x]:
            out[y:y + size, x:x + size] = hexed('f3b98b')
    return out


def flask(t):
    glass, cork, inner = flask_parts()
    rest = stored('H4a00')
    if t < 4:
        return squash(rest, keyed(t, TOUCH))
    if t < 9:
        # it comes to the boil
        boil = ramp(t, 4, 8)
        shiver = round(1.6 * boil * math.sin(t * 2.9))
        art = rest.copy()
        bubbles = [(PAD + 24 + (i * 7) % 20, PAD + 51 - ((t - 4) * 3.4 + i * 4.3) % 16, 1 + i % 2) for i in range(7)]
        body = filled(art, inner, 0, 1.3 * boil, t * 1.7, 1.5 * boil, bubbles)
        out = moved(squash(body, 0.24 * boil), shiver, 0)
        return moved(out, 0, 0)
    middle = (PAD + 34.5, GROUND - 1)
    shot = 8.9
    # the flask: kicked down, leaps, rocks from side to side; what is in it stays level, and overshoots
    lean = keyed(t, [(9, 0), (11, -6), (14, 19), (18, -17), (21.5, 13), (24.5, -7), (DOWN, 0)])
    lag = keyed(t, [(9, 0), (12.4, -6), (15.6, 19), (19.4, -17), (23, 13), (26, -7), (29, 0)])
    press = keyed(t, [(8.8, 0.34), (10.2, 0.26), (12, -0.14), (14, 0), (DOWN - 0.4, -0.04), (DOWN + 0.6, 0.24), (DOWN + 2.4, -0.1), (DOWN + 4, 0.04), (DOWN + 6, 0)])
    hop = 10 * arc(t, 10.4, 17) + 7 * arc(t, 17, 22)
    slope = -math.tan(math.radians(lean)) + 1.1 * math.tan(math.radians(lean - lag))
    bubbles = [(PAD + 25 + (i * 5) % 19, PAD + 51 - (t * 2.4 + i * 4.3) % 17, 1 + i % 2) for i in range(6)]
    if t >= 33.5:
        return rest
    body = filled(glass, inner, slope, 0.8 * (1 - ramp(t, 22, 31)), t * 1.3, 0, bubbles if t < 30 else ())
    body = turned(squash(body, press), lean, middle, to=(middle[0], middle[1] - hop))
    out = np.zeros((N, N, 4), np.uint8)
    # the cork: up out of the cell turning over, falls, and the neck is there
    seat = (PAD + 34.5, PAD + 19 + 1)
    top = (PAD + 34.5, PAD + 10)
    if t < DOWN:
        x = line(t, shot, DOWN)
        height = 23 * (1 - (2 * x - 1) ** 2) ** 0.8
        lift, twist = height, 540 * x
        place = (seat[0] + 4 * math.sin(math.pi * x), seat[1] - 1 - lift)
    else:
        after = t - DOWN
        sunk = keyed(after, [(0, 5), (1, 4), (2.4, -2), (4, 0.5), (6, 0)])
        twist, place = 540, (seat[0], seat[1] + sunk)
    stopper = turned(cork, twist - 540, top, to=place)
    out = over(out, stopper) if t >= DOWN - 1 else out
    out = over(out, body)
    if t < DOWN - 1:
        out = over(out, stopper)
    # what came out with it
    return drops(out, t, shot, (PAD + 34, PAD + 18), [(0.6, 4.2, 2), (-0.9, 3.8, 2), (1.5, 3.3, 2), (-1.6, 3.0, 1), (0.1, 4.8, 1)], ('d34242', 'ed713e', 'd34242'), floor=PAD + 47)


# ── H5, the bag of coins ───────────────────────────────────────────────────────────────────────────────────────────
def coin(wide):
    """a coin turning: 7, 5, 3 or 1 dots wide"""
    rows = {7: ('.ggGG..', 'gLLgGG.', 'gLggGGb', 'ggggGGb', '.GGGbb.'), 5: ('.gGG.', 'gLgGb', 'gLgGb', 'ggGGb', '.Gbb.'), 3: ('.G.', 'LgG', 'LgG', 'gGb', '.b.'), 1: ('G', 'L', 'L', 'G', 'b')}[wide]
    key = {'g': 'ffce73', 'L': 'fff0d2', 'G': 'e6a64b', 'b': 'b87b39'}
    out = np.zeros((7, wide + 2, 4), np.uint8)
    for y, row in enumerate(rows):
        for x, c in enumerate(row):
            if c != '.':
                out[y + 1, x + 1] = hexed(key[c])
    solid = out[..., 3] > 0
    near = np.zeros_like(solid)
    near[1:] |= solid[:-1]; near[:-1] |= solid[1:]; near[:, 1:] |= solid[:, :-1]; near[:, :-1] |= solid[:, 1:]  # noqa: E702
    out[near & ~solid] = INK
    return out


def stamp(out, piece, cx, cy):
    h, w = piece.shape[:2]
    x, y = int(round(cx - w / 2)), int(round(cy - h / 2))
    for j in range(h):
        for i in range(w):
            if piece[j, i, 3] and 0 <= y + j < N and 0 <= x + i < N:
                out[y + j, x + i] = piece[j, i]
    return out


#: when it leaves the bag, sideways and up (dots a drawing), its turn
COINS = [(9.4, -0.2, 3.9, 0), (9.8, 1.5, 3.3, 2), (10.0, -1.6, 3.4, 1), (10.6, 0.3, 4.3, 3), (10.8, -1.9, 2.8, 0), (11.6, 1.8, 2.9, 2), (12.2, -0.4, 4.0, 1), (12.8, 1.3, 3.2, 0), (13.4, -1.3, 3.3, 3)]


def poured(t, coins, mouth_of, press_of):
    """the coins in the air: (behind the bag, in front of it)"""
    behind, front = np.zeros((N, N, 4), np.uint8), np.zeros((N, N, 4), np.uint8)
    for i, (leaves, vx, vy, turn) in enumerate(coins):
        age = t - leaves
        if age <= 0:
            continue
        mouth = mouth_of(leaves)
        x, y = PAD + 34.5 + vx * age, mouth - vy * age + 0.34 * age * age
        if abs(vx) < 1:
            # straight up: the bag catches these
            if vy - 0.68 * age < 0 and y > mouth_of(t) + 2 + 16 * max(0, press_of(t)):
                continue
        floor = GROUND - 4 + (i % 3)
        land = (vy + math.sqrt(vy * vy + 4 * 0.34 * (floor - mouth))) / (2 * 0.34)
        if age > land:
            # one bounce, then it is off
            since = age - land
            if since > 6:
                continue
            y = floor - 6 * arc(since, 0, 6)
            x += vx * 0.3 * since
        wide = (7, 5, 3, 1, 3, 5)[int(age * 1.1 + turn) % 6]
        stamp(behind if vy - 0.68 * age > 0 or abs(vx) < 1 else front, coin(wide), x, y)
    return behind, front


def bag(t):
    rest = stored('H5a00')
    middle = (PAD + 34.5, GROUND)
    press = keyed(t, [*TOUCH[:-1], (4.4, 0.0), (7, 0.34), (8, 0.3), (9.6, -0.2), (13, -0.02), (16.4, -0.1), (17.6, 0.34), (19, 0.2), (21, -0.1), (23, 0.07), (24.4, 0.14), (25.6, -0.08), (DOWN, -0.03), (28, 0.22), (29.6, -0.08), (31.4, 0.04), (33, 0)])
    hop = 16 * arc(t, 8.2, 17) + 7 * arc(t, 24.6, 27.6)
    lean = keyed(t, [(8, 0), (11, -9), (16, 5), (17.4, 0), (20, 6), (23, -6), (26, 4), (29, 0)])
    # its belly goes on after it has stopped
    jelly = 1.8 * math.exp(-max(0, t - 17) / 4) * math.sin((t - 17) * 1.7) if t > 17 else 0
    body = squash(rest, press)
    if abs(jelly) > 0.3:
        rows = np.zeros_like(body)
        for y in range(N):
            rows[y] = np.roll(body[y], int(round(jelly * math.sin((y - PAD - 20) / 6))), 0)
        body = rows
    body = turned(body, lean, middle, to=(middle[0], middle[1] - hop))
    if t >= 34:
        return rest
    behind, front = poured(t, COINS, lambda u: PAD + 20 - 16 * arc(u, 8.2, 17), lambda u: press)
    return over(over(behind, body), front)


# ── the stones ─────────────────────────────────────────────────────────────────────────────────────────────────────
def gems_at(t, code):
    """(the stone's drawing function is gem_art's, on this canvas)"""
    g = gem_art
    touch = max(0, round(6.5 * keyed(t, [(0, 0.4), (1, 1.0), (2, 0.5), (3, 0)]))) if t < 4 else 0
    crouch = round(7 * ramp(t, 3.6, 6.4)) if 4 <= t < 7 else 0
    settle = round(keyed(t, [(DOWN, 7), (DOWN + 1, 8), (DOWN + 2.2, 2), (DOWN + 3, 0)])) if DOWN <= t < DOWN + 3 else 0
    bounce = 7 * arc(t, DOWN + 2.4, DOWN + 5.6) + 2 * arc(t, DOWN + 5.6, DOWN + 8)
    spread = 0.9 * ramp(t, 6.5, 8.5) * (1 - ramp(t, DOWN - 2, DOWN)) + 0.35 * arc(t, DOWN + 2.4, DOWN + 5.6)
    sink = touch or crouch or settle
    fly = 7 <= t < DOWN
    if code == 'L4':
        # the druse: crystals punched out one after the other, all trembling at their longest, drawn in with a clap
        order = (1, 3, 2, 0, 4, 5)
        lengths = []
        for i in range(6):
            begin = 7.5 + 1.5 * order[i]
            k = 0.62 + 0.38 * (1 - ramp(t, 4, 6.4)) if t < begin else keyed(t, [(begin, 0.62), (begin + 2.2, 1.5 if i == 3 else 1.8), (begin + 4, 1.28 if i == 3 else 1.5), (begin + 6, 1.36 if i == 3 else 1.6), (23, 1.32 if i == 3 else 1.55), (26, 0.7), (28, 0.62), (30, 1.16), (32, 0.95), (34, 1.0)])
            lengths.append(k)
        hop = 7 * arc(t, 7, 12.5)
        roll = keyed(t, [(7, 0), (10, -7), (14, 6), (18, -5), (22, 4), (26, 0)])
        art = g.drawing('L4', sink=sink, lengths=lengths, roll=roll, yaw=keyed(t, [(7, 0), (16, 22), (26, 0)]), lit=0.28 * arc(t, 15, 25))
        return moved(art, 0, -hop)
    if not fly:
        rock = {'L2': 15, 'L1': 0, 'L3': 0}[code] * math.exp(-(t - DOWN) / 3) * math.sin((t - DOWN) * 1.5) if t >= DOWN else 0
        turn = {'roll': rock} if code == 'L2' else {}
        return g.drawing(code, spread, sink=sink, lift=bounce, **turn)
    x = line(t, 7, DOWN)
    stretch = max(0, 1 - (t - 7) / 2.4) + line(t, DOWN - 2.5, DOWN)
    long = (1 - 0.1 * stretch, 1 + 0.16 * stretch, 1 - 0.1 * stretch)
    if code == 'L1':
        lift = 20 * hang(t, 6.8, DOWN)
        pitch = 15 + 62 * ramp(t, 9, 15) * (1 - ramp(t, 19.5, 25.5))
        return g.drawing('L1', spread, lift=lift, yaw=6 + 720 * (0.3 * x + 0.7 * ramp(x, 0, 1)), pitch=pitch, scale=long, lit=0.3 * arc(t, 13, 20))
    if code == 'L2':
        lift = 20 * hang(t, 6.8, DOWN)
        return g.drawing('L2', spread, lift=lift, dx=5 * math.sin(2 * math.pi * x), roll=720 * (0.45 * x + 0.55 * ramp(x, 0, 1)), yaw=8 + 180 * x, lit=0.3 * arc(t, 13, 20))
    lift = 12 * hang(t, 6.8, DOWN)
    yaw = -15 - 360 * (0.35 * x + 0.65 * ramp(x, 0, 1))
    apart = 17 * ramp(t, 10, 13.5) * (1 - line(t, 20.5, 23) ** 2)
    if apart < 0.8:
        return g.drawing('L3', spread, lift=lift, yaw=yaw, scale=long)
    return g.mounted('L3', g.opened(apart, lift, yaw, 13, min(3, 1 + int(apart / 5)), 0.1), spread)


DRAWS = {'H1': sword, 'H2': helmet, 'H3': book, 'H4': flask, 'H5': bag, **{code: (lambda t, code=code: gems_at(t, code)) for code in gem_art.GEMS}}


# ── paying: the same parts, twice the show ─────────────────────────────────────────────────────────────────────────
# 34 drawings. 0 the blow strikes, 7 the payoff (half a beat), 13.5 the next beat, 27 down again, 34 at rest. How the
# whole picture leaps and grows meanwhile is src/game/symbolWinMotion.ts; here is what the object does.
WIN_COUNT = 34


def trail(out, centre, near, far, a0, a1, letters=('fff0d2', 'd4c4a9', 'a3b7c9')):
    """the sweep a blade leaves between two angles (degrees, 0 up, clockwise), thin where it began"""
    if abs(a1 - a0) < 8:
        return out
    y, x = np.mgrid[0:N, 0:N] + 0.5
    dx, dy = x - centre[0], y - centre[1]
    radius, angle = np.hypot(dx, dy), np.degrees(np.arctan2(dx, -dy))
    along = np.mod((angle - a0) * np.sign(a1 - a0), 360) / abs(a1 - a0)
    width = (far - near) * np.clip(along, 0, 1) ** 1.3
    here = (along <= 1) & (radius <= far) & (radius >= far - width) & (out[..., 3] == 0)
    tone = np.clip(((far - radius) / np.maximum(width, 1) * len(letters)).astype(int), 0, len(letters) - 1)
    for i, letter in enumerate(letters):
        out[here & (tone == i)] = hexed(letter)
    return out


def sword_win(t):
    art, rest = stored('H1a08'), stored('H1a00')
    gap, middle, tip, home = PAD + 41, PAD + 34.5, PAD + 37, 14
    blade, stone = art.copy(), art.copy()
    blade[gap:], stone[:gap] = 0, 0
    if t >= 33:
        return rest
    if t < 3:
        lean = keyed(t, [(0, 0), (1, -14), (2, 15), (3, 4)])
        piece = turned(blade, lean, (middle, tip), to=(middle, tip + home - 2 * t))
        piece[GROUND - 9:] = 0
        return over(piece, squash(stone, 0.1))
    if t < 27:
        # two cuts, one this way, one back, each after a breath held high; then it is driven home
        angle = lambda u: keyed(u, [(3, 0), (6, -34), (7.4, -46), (11.6, 360), (13.4, 372), (15.2, 380), (19.4, -26), (21.4, -12), (23.4, 0)])  # noqa: E731
        up = keyed(t, [(3, -6), (6.5, 8), (21, 8), (23.6, 14)]) if t < 23.6 else 14 - 30 * line(t, 23.6, 27) ** 1.5
        grip = (middle, PAD + 15.5)
        at = (middle, PAD + 16 - up)
        out = turned(blade, angle(t), grip, to=at)
        if 7.4 < t < 13 or 15.2 < t < 21:
            a, b = angle(t - 1.9) + 180, angle(t) + 180
            trail(out, at, 6, 21, b - max(-150, min(150, b - a)), b)
        out[GROUND - 7:] = 0
        over(out, squash(stone, keyed(t, [(3, -0.1), (4.5, 0.14), (6, 0)])))
        return drops(out, t, 2.6, (middle, GROUND - 9), [(1.2, 3.2, 2), (-1.5, 2.9, 2), (2.1, 2.4, 1), (-2.3, 2.0, 1)], ('747486', 'a0918a', 'd4c4a9'))
    after = t - 27
    piece = turned(blade, 9 * math.exp(-after / 2) * math.cos(after * 2.0), (middle, tip), to=(middle, tip + home + keyed(after, [(0, 4), (2, 3), (4, 0)])))
    piece[GROUND - 9:] = 0
    out = over(piece, squash(stone, keyed(after, [(0, 0.3), (1, 0.2), (3, 0)])))
    return drops(out, t, 26.4, (middle, GROUND - 8), [(2.0, 2.6, 2), (-2.1, 2.5, 2), (2.9, 1.7, 1), (-3.0, 1.8, 1)], ('747486', 'a0918a', 'd4c4a9'))


def helmet_win(t):
    """it laughs: the jaw going, the eyes two arches, the plume thrown about"""
    shell, plume = helmet_parts()
    rest = stored('H2a00')
    base, middle = (PAD + 35, PAD + 25), (PAD + 33, PAD + 39)
    if t >= 33:
        return rest
    ha = 0.5 - 0.5 * math.cos(2 * math.pi * (t - 6) / 4.2) if 6 <= t < 27 else 0
    wag = 30 * math.sin((t - 2) * 2 * math.pi / 8.4) * ramp(t, 0, 5) * (1 - ramp(t, 27, 33))
    out = ring(turned(plume, wag, base, 1, 1 + 0.12 * ha))
    head = shell.copy()
    dark = (shell == INK).all(-1)
    shape = ((0, 1), (1, 0), (2, 0), (3, 1)) if 6 <= t < 27 else ((1, 0), (1, 1), (1, 2), (1, 3), (2, 0), (2, 1), (2, 2), (2, 3)) if 2 <= t < 30 else ()
    top = PAD + 39
    for x in (PAD + 25, PAD + 31):
        for dx, dy in shape:
            for thick in range(2 if 6 <= t < 27 else 1):
                if dark[top + dy + thick, x + dx]:
                    head[top + dy + thick, x + dx] = hexed('fff0d2')
    over(out, head)
    k = keyed(t, [(0, 0.22), (2, 0.3), (5, -0.14), (6, -0.1)]) if t < 6 else -0.16 + 0.34 * ha if t < 27 else keyed(t, [(27, 0.3), (29, -0.08), (31, 0.04), (33, 0)])
    nod = (11 * math.sin((t - 6) * 2 * math.pi / 16.8) if 6 <= t < 27 else 0) * (1 - ramp(t, 24, 27))
    return turned(squash(out, k), nod, (middle[0], GROUND - 2), to=(middle[0], GROUND - 2 - 4 * (1 - ha if 6 <= t < 27 else 0)))


def rune():
    """the sign out of the book, as in the old eighth drawing"""
    art = stored('H3a08')
    book_, out = open_book(), np.zeros((N, N, 4), np.uint8)
    lifted = (art[..., 3] > 0) & (book_[..., 3] == 0)
    out[lifted] = art[lifted]
    return out


def book_win(t):
    rest, middle = stored('H3a00'), (PAD + 34, PAD + 36)
    if t >= 32:
        return rest
    for end, name in ((1, 'a02'), (2, 'a03'), (3, 'a04'), (4, 'a05'), (5.5, 'a06')):
        if t < end:
            return stored('H3' + name)
    if t < 25:
        art = open_book()
        for i in range(10):
            begin = 20.4 - 1.7 * i
            k = line(t, begin, begin + 4)
            if 0.02 < k < 0.98:
                art = leaf(art, k)
        out = np.zeros((N, N, 4), np.uint8)
        grow = keyed(t, [(5.5, 0.3), (8, 1.25), (10, 1.1), (21.5, 1.15), (24.6, 0.2)])
        high = keyed(t, [(5.5, -14), (8.5, 7), (10.5, 4), (13.5, 7), (17, 4), (20.5, 7), (24.6, -14)])
        turn = 1 if t < 9 or t > 21 else abs(math.cos((t - 9) * math.pi / 6))  # it spins about its own axis
        sign = turned(rune(), 0, (PAD + 35, PAD + 21), grow * max(0.16, turn), grow, to=(PAD + 35, PAD + 21 - high))
        return over(over(out, sign), art)
    if t < 27:
        return stored('H3a11')
    return squash(stored('H3a12'), 0.08) if t < 29 else stored('H3a13')


SPRAY = [(4 + 0.62 * i, (0.35 + 0.85 * ((i * 7) % 5) / 4) * (1 if i % 2 else -1), 4.3 + 0.9 * ((i * 3) % 4) / 3, 2 if i % 3 else 1) for i in range(30)]


def flask_win(t):
    glass, cork, inner = flask_parts()
    rest = stored('H4a00')
    if t >= 32.5:
        return rest
    if t < 3:
        k = ramp(t, 0, 3)
        return moved(squash(filled(rest.copy(), inner, 0, 1.4, t * 2, 2), 0.26 * k), 1.6 * math.sin(t * 3), 0)
    lean = 15 * math.sin((t - 3) * 2 * math.pi / 12) * ramp(t, 3, 7) * (1 - ramp(t, 23, 27))
    lag = 15 * math.sin((t - 4.8) * 2 * math.pi / 12) * ramp(t, 4, 9) * (1 - ramp(t, 24, 28))
    press = keyed(t, [(3, 0.34), (5, -0.16), (7, 0.06), (9, 0)]) if t < 9 else 0.05 * math.sin(t * 1.9) if t < 25 else keyed(t, [(25, 0), (26.6, 0), (27.4, 0.26), (29, -0.1), (31, 0.03), (32.5, 0)])
    bubbles = [(PAD + 23 + (i * 5) % 23, PAD + 51 - (t * 3.1 + i * 3.1) % 18, 1 + i % 2) for i in range(9)]
    level = 2 * ramp(t, 3, 6) * (1 - ramp(t, 20, 26))
    body = filled(glass, inner, -math.tan(math.radians(lean)) + 1.2 * math.tan(math.radians(lean - lag)), 1.2 * (1 - ramp(t, 24, 30)), t * 1.9, level, bubbles)
    middle = (PAD + 34.5, GROUND - 1)
    body = turned(squash(body, press), lean, middle)
    mouth = (middle[0] + 34 * math.sin(math.radians(lean)), GROUND - 34 * (1 - press) * math.cos(math.radians(lean)))
    out = np.zeros((N, N, 4), np.uint8)
    for i, (leaves, vx, vy, size) in enumerate(SPRAY):
        age = t - leaves
        if age <= 0 or leaves > 22:
            continue
        x, y = mouth[0] + vx * age, mouth[1] - vy * age + 0.42 * age * age
        if y > mouth[1] + 20 or not 4 < x < N - 5 or y < 4:
            continue
        x, y = int(round(x)), int(round(y))
        out[y - 1:y + size, x:x + size + 1] = hexed(('d34242', 'ed713e', 'd34242', 'f3b98b')[i % 4])
    top, seat = (PAD + 34.5, PAD + 10), (PAD + 34.5, PAD + 20)
    x = line(t, 3, 26.6)
    if t < 26.6:
        lift, twist = 31 * (1 - (2 * x - 1) ** 2) ** 0.7, 1080 * x
        stopper = turned(cork, twist, top, to=(seat[0] + 5 * math.sin(2 * math.pi * x), seat[1] - 1 - lift))
        return over(over(out, body), stopper)
    stopper = turned(cork, 0, top, to=(seat[0], seat[1] + keyed(t, [(26.6, 4), (28.4, 3), (30, 0)])))
    return over(over(out, stopper), body)


JACKPOT = [(2.5 + 0.62 * i, (0.25 + 1.55 * ((i * 5) % 7) / 6) * (1 if i % 2 else -1), 3.3 + 1.1 * ((i * 3) % 5) / 4, i % 6) for i in range(30)]


def bag_win(t):
    rest = stored('H5a00')
    if t >= 33:
        return rest
    throb = 0.12 * math.sin((t - 4) * 2 * math.pi / 4.5)
    press = keyed(t, [(0, 0.2), (1.6, 0.3), (4, -0.16)]) if t < 4 else (-0.05 + throb) if t < 25 else keyed(t, [(25, -0.05 + 0.12 * math.sin(21 * 2 * math.pi / 4.5)), (27.6, 0.28), (29.4, -0.08), (31, 0.04), (33, 0)])
    wide = 1 + 0.08 * math.sin((t - 4) * 2 * math.pi / 4.5 + 1.2) if 4 <= t < 25 else 1
    body = turned(squash(rest, press), 0, (PAD + 34.5, GROUND), wide, 1)
    behind, front = poured(t, JACKPOT, lambda u: PAD + 19, lambda u: press)
    return over(over(behind, body), front)


def gems_win(t, code):
    g = gem_art
    if t < 2.4:
        return g.drawing(code, sink=round(7 * ramp(t, 0, 1.6)), **({'lengths': [1 - 0.3 * ramp(t, 0, 2)] * 6} if code == 'L4' else {}))
    down = round(keyed(t, [(27, 7), (28.2, 7), (30, 0)])) if t >= 27 else 0
    if t >= 27 and code != 'L4':
        return g.drawing(code, sink=down, lift=5 * arc(t, 29.4, 33))
    x = line(t, 2.4, 27)
    spread = ramp(t, 2, 4) * (1 - ramp(t, 25, 27))
    lit = 0.16 + 0.26 * math.exp(-((t - 7) % 13.6) / 3) if t >= 7 else 0
    if code == 'L1':
        lift = 15 * keyed(t, [(2.4, 0.1), (7, 1), (23.5, 1), (27, 0)])
        size = keyed(t, [(2.4, 1), (7, 1.24), (10, 1.14), (13.5, 1.22), (23, 1.14), (27, 1)])
        return g.drawing('L1', spread, lift=lift, yaw=6 + 1440 * (0.5 * x + 0.5 * ramp(x, 0, 1)), pitch=15 + 60 * math.sin(math.pi * line(t, 4, 14)) + 60 * math.sin(math.pi * line(t, 14, 25)), scale=(size,) * 3, lit=lit)
    if code == 'L2':
        lift = 15 * keyed(t, [(2.4, 0.1), (7, 1), (23.5, 1), (27, 0)])
        size = keyed(t, [(2.4, 1), (7, 1.2), (23, 1.14), (27, 1)])
        return g.drawing('L2', spread, lift=lift, dx=6 * math.sin(3 * 2 * math.pi * x), roll=1440 * (0.5 * x + 0.5 * ramp(x, 0, 1)), yaw=8 + 360 * x, scale=(size,) * 3, lit=lit)
    if code == 'L3':
        lift = 13 * keyed(t, [(2.4, 0.1), (6, 1), (24, 1), (27, 0)])
        yaw = -15 - 720 * (0.5 * x + 0.5 * ramp(x, 0, 1))
        apart = 17 * ramp(t, 4.5, 7.5) * (1 - 0.86 * math.sin(math.pi * line(t, 10.5, 15)) ** 2) * (1 - line(t, 22, 25) ** 2)
        if apart < 0.8:
            return g.drawing('L3', spread, lift=lift, yaw=yaw)
        return g.mounted('L3', g.opened(apart, lift, yaw, 13, min(3, 1 + int(apart / 5)), lit * 0.6), spread)
    # the druse, in waves out from the middle, one on each half beat
    far = (0.9, 1.0, 0.45, 0.0, 0.7, 0.85)
    lengths = []
    for i in range(6):
        beat = (t - 4 - 1.6 * far[i]) / 6.8
        pulse = math.exp(-(beat % 1) * 2.4) if 0 <= beat and t < 25 else 0
        lengths.append(keyed(t, [(2.4, 0.7), (6, 1.5 if i == 3 else 1.62), (23.5, 1.5 if i == 3 else 1.62), (27, 0.64), (28.4, 0.64), (30.4, 1.1), (33, 1)]) + 0.34 * pulse * ramp(t, 3, 5) * (1 - ramp(t, 22, 25)))
    return g.drawing('L4', sink=down, lengths=lengths, yaw=30 * math.sin(math.pi * 2 * x) if t < 27 else 0, lit=lit if t < 27 else 0)


WIN_DRAWS = {'H1': sword_win, 'H2': helmet_win, 'H3': book_win, 'H4': flask_win, 'H5': bag_win, **{code: (lambda t, code=code: gems_win(t, code)) for code in gem_art.GEMS}}


# ── standing on the board: now and then one of them cannot help itself ─────────────────────────────────────────────
# 30 drawings, a second. Smaller than a landing and never the same thing, starting and ending on the resting art.
IDLE_COUNT = 30


def sword_idle(t):
    """tries itself: eases out a hand's breadth, turns a little, slides home"""
    if t < 1 or t >= 29:
        return stored('H1a00')
    art, gap, middle, tip = stored('H1a08'), PAD + 41, PAD + 34.5, PAD + 37
    blade, stone = art.copy(), art.copy()
    blade[gap:], stone[:gap] = 0, 0
    up = keyed(t, [(1, 0), (4, -1), (11, 10), (17, 11), (20.5, -3), (22.5, 1), (24, 0)])
    lean = 7 * math.sin((t - 4) * 1.05) * ramp(t, 4, 8) * (1 - ramp(t, 14, 19))
    piece = turned(blade, lean, (middle, tip), to=(middle, tip + 14 - up))
    piece[GROUND - 9:] = 0
    return over(piece, squash(stone, keyed(t, [(19.4, 0), (20.6, 0.18), (22.4, -0.05), (24, 0)])))


def helmet_idle(t):
    """two eyes come up in the dark, look round, and blink"""
    if t < 1 or t >= 29:
        return stored('H2a00')
    shell, plume = helmet_parts()
    out = ring(turned(plume, 15 * math.sin(t * 0.62) * ramp(t, 1, 6) * (1 - ramp(t, 21, 29)), (PAD + 35, PAD + 25)))
    head = shell.copy()
    tall = 0 if t < 4 or t >= 26 else 1 if t < 5 or 13 <= t < 14.5 or t >= 25 else 5
    look = -1 if t < 13 else 3
    for x in (PAD + 26, PAD + 31):
        for yy in range(PAD + 41 - tall // 2, PAD + 41 - tall // 2 + tall):
            for xx in (x + look, x + look + 1):
                if (head[yy, xx] == INK).all():
                    head[yy, xx] = hexed('fff0d2')
    body = squash(over(out, head), keyed(t, [(1, 0), (3, 0.08), (5, -0.07), (8, 0), (13, 0.07), (15, -0.03), (17, 0), (24, 0), (26, 0.08), (28, 0)]))
    return turned(body, keyed(t, [(3, 0), (7, -7), (12, -7), (16, 8), (23, 8), (27, 0)]), (PAD + 33, GROUND - 2))


def book_idle(t):
    """opens a crack, has a page turned, shuts"""
    if t < 1 or t >= 29:
        return stored('H3a00')
    for end, name in ((3, 'a02'), (5, 'a03'), (7, 'a05'), (8.5, 'a06')):
        if t < end:
            return moved(stored('H3' + name), 0, -round(5 * ramp(t, 2, 8)))
    if t < 21:
        art = open_book()
        for begin in (14.4, 11.6, 8.8):
            k = line(t, begin, begin + 5)
            if 0.02 < k < 0.98:
                art = leaf(art, k)
        return moved(art, 0, -5 - 1.5 * math.sin(t * 0.6))
    if t < 23.5:
        return moved(stored('H3a11'), 0, -3 if t < 22.5 else -1)
    return stored('H3a12') if t < 25.5 else stored('H3a13')


def flask_idle(t):
    """rocks on its round bottom, what is in it lagging behind, bubbles coming up"""
    if t < 1 or t >= 29:
        return stored('H4a00')
    _, _, inner = flask_parts()
    swing = ramp(t, 1, 6) * (1 - ramp(t, 18, 28))
    lean, lag = 13 * math.sin((t - 1) * 0.68) * swing, 13 * math.sin((t - 3) * 0.68) * swing
    bubbles = [(PAD + 24 + (i * 7) % 20, PAD + 51 - (t * 1.7 + i * 4.3) % 17, 1 + i % 2) for i in range(5)]
    body = filled(stored('H4a00'), inner, -math.tan(math.radians(lean)) + 1.2 * math.tan(math.radians(lean - lag)), 0.8 * swing, t, 0, bubbles)
    return turned(body, lean, (PAD + 34.5, GROUND - 1))


def bag_idle(t):
    """a hop, a coin out of its mouth and back in"""
    if t < 1 or t >= 29:
        return stored('H5a00')
    press = keyed(t, [(1, 0), (4, 0.2), (6, -0.14), (9, 0), (11, 0.18), (13, -0.08), (15, 0.03), (19, 0), (20.5, 0.14), (22.5, -0.07), (25, 0)])
    behind, _ = poured(t, [(6, 0.0, 4.0, 0), (7, 0.25, 3.5, 2)], lambda u: PAD + 19, lambda u: press)
    return over(behind, moved(squash(stored('H5a00'), press), 0, -6 * arc(t, 5.4, 10.4)))


def gems_idle(t, code):
    g = gem_art
    if t < 1 or t >= 29:
        return g.drawing(code)
    if code == 'L4':
        order = (0, 5, 3, 2, 1, 4)
        return g.drawing('L4', lengths=[1 + 0.5 * math.exp(-max(0, t - 3 - 2.6 * order.index(i)) / 4) * ramp(t, 2 + 2.6 * order.index(i), 4 + 2.6 * order.index(i)) * (1 - ramp(t, 22, 28)) for i in range(6)])
    up = keyed(t, [(1, 0), (3, 0), (8, 1), (20, 1), (24, 0), (25.4, 0.16), (27, 0)])
    spread = 0.7 * keyed(t, [(2, 0), (5, 1), (21, 1), (24, 0)])
    sink = round(3 * arc(t, 0.6, 4)) if t < 4 else 0
    if code == 'L1':
        return g.drawing('L1', spread, sink=sink, lift=7 * up, yaw=6 + 360 * ramp(t, 4, 24), pitch=15 + 14 * up)
    if code == 'L2':
        return g.drawing('L2', spread, sink=sink, lift=6 * up, yaw=8 + 360 * ramp(t, 4, 24), roll=16 * math.sin((t - 4) * 0.62) * up)
    return g.drawing('L3', spread, sink=sink, lift=6 * up, yaw=-15 + 360 * ramp(t, 3, 24))


IDLE_DRAWS = {'H1': sword_idle, 'H2': helmet_idle, 'H3': book_idle, 'H4': flask_idle, 'H5': bag_idle, **{code: (lambda t, code=code: gems_idle(t, code)) for code in gem_art.GEMS}}
ACTS = {'s': (DRAWS, COUNT), 'w': (WIN_DRAWS, WIN_COUNT), 'd': (IDLE_DRAWS, IDLE_COUNT)}


def widened():
    """gem_art draws on this file's canvas"""
    gem_art.C, gem_art.M = N, PAD + 14
    gem_art.FOOT = gem_art.M + 41


def act(code, kind='s'):
    widened()
    draws, count = ACTS[kind]
    return [ring(draws[code](float(i))) for i in range(count)]


def every(code):
    return {f'hh{code}{kind}{i:02d}': art for kind in ACTS for i, art in enumerate(act(code, kind), 1)}


def packed(named, width=1024, gap=1):
    """trimmed and laid in rows, tallest first"""
    boxes = {}
    for name, art in named.items():
        ys, xs = np.nonzero(art[..., 3])
        boxes[name] = (xs.min(), ys.min(), xs.max() + 1, ys.max() + 1)
    places, x, y, row = {}, 0, 0, 0
    for name in sorted(boxes, key=lambda n: -(boxes[n][3] - boxes[n][1])):
        x0, y0, x1, y1 = boxes[name]
        w, h = x1 - x0 + gap, y1 - y0 + gap
        if x + w > width:
            x, y, row = 0, y + row, 0
        places[name] = (x, y)
        x, row = x + w, max(row, h)
    sheet = np.zeros((y + row, width, 4), np.uint8)
    frames = {}
    for name, art in named.items():
        (x0, y0, x1, y1), (px, py) = boxes[name], places[name]
        w, h = int(x1 - x0), int(y1 - y0)
        sheet[py:py + h, px:px + w] = art[y0:y1, x0:x1]
        frames[name] = {'frame': {'x': int(px), 'y': int(py), 'w': w, 'h': h}, 'rotated': False, 'trimmed': True,
                        'spriteSourceSize': {'x': int(x0), 'y': int(y0), 'w': w, 'h': h}, 'sourceSize': {'w': N, 'h': N}}
    return Image.fromarray(sheet), frames


def main():
    with ProcessPoolExecutor(6) as pool:
        named = {name: art for made in pool.map(every, DRAWS) for name, art in made.items()}
    sheet, frames = packed(named)
    replaced(OUT, lambda to: sheet.save(to, lossless=True, exact=True, quality=100, method=6))
    text = json.dumps({'frames': frames, 'meta': {'image': OUT.name, 'format': 'RGBA8888', 'size': {'w': sheet.width, 'h': sheet.height}, 'scale': '1'}}, separators=(',', ':'))
    replaced(OUT.with_suffix('.json'), lambda to: to.write_text(text, encoding='utf-8'))
    print(f'{OUT.name}: {len(named)} drawings, {sheet.width}x{sheet.height}, {OUT.stat().st_size // 1024} KB')


def preview(path, codes, kind='s', z=2, cols=12):
    rows = []
    for code in codes:
        arts = act(code, kind)
        arts += [np.zeros_like(arts[0])] * (-len(arts) % cols)
        for a in range(0, len(arts), cols):
            rows.append(np.concatenate([x[2:88, 18:98] for x in arts[a:a + cols]], 1))
    art = np.concatenate(rows)
    back = np.empty_like(art)
    back[:] = (44, 49, 72, 255)
    over(back, art)
    Image.fromarray(back).convert('RGB').resize((back.shape[1] * z, back.shape[0] * z), 0).save(path)


if __name__ == '__main__':
    if len(sys.argv) > 1:
        preview(sys.argv[1], sys.argv[2].split(',') if len(sys.argv) > 2 else list(DRAWS), sys.argv[3] if len(sys.argv) > 3 else 's')
    else:
        main()
