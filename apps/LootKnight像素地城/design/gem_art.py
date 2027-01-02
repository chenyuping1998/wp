"""The four low symbols and their drawn acts: cut stones in gold mounts, on the native grid (12-26; the stones gem3d.py).

They were one flat colour each with a stroke of light, on over half of the board, and their acts moved that picture about
(Stake: "don't meet visual quality standards"). Now every drawing is the stone itself in another position: it leaves its
mount, turns in the light, facet by facet, and comes back.

    L1 ruby      springs out of its claws, spins once, tips its table to the eye and flashes, drops back in
    L2 sapphire  a drop: tumbles head over heels like a tossed coin and lands point up
    L3 emerald   turns three-quarters round and comes apart into its three layers, light between them, and snaps shut
    L4 amethyst  the druse strains, its crystals shoot out one after another, and draw back

    python design/gem_art.py            -> symbols/L1..L4.png and the 27 drawings of each into symbolFrames/, then
    python design/cels/pack_symbol_frames.py
"""

import sys
from pathlib import Path

import numpy as np
from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parent))
from gem3d import brilliant, crystal, cut, drop, placed, slab, step_cut  # noqa: E402
from pixel_kit import METALS, colour, emboss, fill, lay, oval, page, poly, shifted, show  # noqa: E402

GEMS = ('L1', 'L2', 'L3', 'L4')
C = 70  # the act's canvas; the 42 dot symbol sits at (14, 14)
M = 14
FOOT = M + 41  # what the mounts stand on


# ── mounts ─────────────────────────────────────────────────────────────────────────────────────────────────────────
def bar(points, thick):
    """a bent bar as a mask: the polyline `points`, `thick` dots wide"""
    y, x = np.mgrid[0:C, 0:C] + 0.5
    out = np.zeros((C, C), bool)
    for (x0, y0), (x1, y1) in zip(points, points[1:]):
        dx, dy = x1 - x0, y1 - y0
        t = np.clip(((x - x0) * dx + (y - y0) * dy) / max(1e-6, dx * dx + dy * dy), 0, 1)
        out |= np.hypot(x - x0 - t * dx, y - y0 - t * dy) <= thick / 2
    return out


def gold(where, face=2):
    out = page(C, C)
    emboss(out, where, 'gold', face)
    return out


def edged(piece):
    """a line of ink between a piece and what is behind it"""
    solid = piece[..., 3] > 0
    around = shifted(solid, 1, 0) | shifted(solid, -1, 0) | shifted(solid, 0, 1) | shifted(solid, 0, -1)
    piece[around & ~solid] = colour('K')
    return piece


def foot(cx=None, half=8, low=None, high=5):
    cx, low = M + 21 if cx is None else cx, FOOT if low is None else low  # (read when called: build_symbol_stops.py widens the canvas)
    base = poly((C, C), [(cx - half, low), (cx - half, low - 2), (cx - half + 2, low - high), (cx + half - 2, low - high), (cx + half, low - 2), (cx + half, low)])
    out = gold(base)
    y, x = np.mgrid[0:C, 0:C]
    fill(out, base & (y == low - 2), 'w')
    return out


def claws(kind, spread=0.0):
    """(behind the stone, in front of it): the gold that holds it; `spread`: the claws opened, 0..1"""
    cx, s = M + 21, spread
    behind, front = page(C, C), page(C, C)
    if kind == 'L1':
        lay(behind, edged(foot(half=7, high=4)), 0, 0)
        for side in (-1, 1):
            arm = bar([(cx + side * 3, FOOT - 4), (cx + side * (9 + 1.5 * s), FOOT - 9), (cx + side * (14.5 + 3.5 * s), FOOT - 18 + s)], 3.0)
            lay(front, edged(gold(arm)), 0, 0)
        lay(front, edged(gold(bar([(cx, FOOT - 4), (cx, FOOT - 8 + 2 * s)], 3.6))), 0, 0)
    elif kind == 'L2':
        lay(behind, edged(foot(half=7, high=4)), 0, 0)
        y = np.mgrid[0:C, 0:C][0]
        cup = oval((C, C), cx, FOOT - 11, 12 + s, 8) & (y >= FOOT - 8)
        lay(front, edged(gold(cup)), 0, 0)
        for side in (-1, 1):
            lay(front, edged(gold(bar([(cx + side * 9, FOOT - 7), (cx + side * (13 + 2 * s), FOOT - 11), (cx + side * (13.5 + 3 * s), FOOT - 15)], 3.0))), 0, 0)
    elif kind == 'L3':
        lay(behind, edged(foot(half=9, high=4)), 0, 0)
        for side in (-1, 1):
            lay(front, edged(gold(bar([(cx + side * 4, FOOT - 3), (cx + side * (11 + 3 * s), FOOT - 6), (cx + side * (14 + 4 * s), FOOT - 11)], 3.0))), 0, 0)
        lay(front, edged(gold(poly((C, C), [(cx - 5, FOOT - 3), (cx - 5, FOOT - 6), (cx + 5, FOOT - 6), (cx + 5, FOOT - 3)]))), 0, 0)
    else:
        rock = poly((C, C), [(cx - 17, FOOT), (cx - 18, FOOT - 4), (cx - 13, FOOT - 8), (cx - 5, FOOT - 9), (cx + 4, FOOT - 8), (cx + 12, FOOT - 9), (cx + 18, FOOT - 5), (cx + 17, FOOT)])
        stone_ = page(C, C)
        emboss(stone_, rock, 'stone', 3)
        for points, letter in ((((-17, 0), (-18, -4), (-13, -8), (-11, -4), (-12, 0)), 'r'), (((-5, -9), (4, -8), (2, -5), (-6, -4)), 'E'), (((4, -8), (12, -9), (9, -4), (2, -5)), 'D'), (((9, -4), (18, -5), (17, 0), (8, 0)), 'd'), (((-12, 0), (-11, -4), (-6, -4), (-4, 0)), 'D')):
            fill(stone_, poly((C, C), [(cx + a, FOOT + b) for a, b in points]) & rock, letter)
        lay(front, edged(stone_), 0, 0)
        lay(front, edged(gold(poly((C, C), [(cx - 18, FOOT + 1), (cx - 18, FOOT - 2), (cx + 18, FOOT - 2), (cx + 18, FOOT + 1)]))), 0, 0)
    return behind, front


# ── stones ─────────────────────────────────────────────────────────────────────────────────────────────────────────
SOLIDS = {'L1': brilliant(19.0, 11.0, 9.0, 21.0), 'L2': drop(), 'L3': step_cut(28, 34)}
REST = {'L1': dict(yaw=6, pitch=15, at=(21, 16)), 'L2': dict(yaw=8, pitch=12, at=(21, 21)), 'L3': dict(yaw=-15, pitch=11, at=(21, 19))}
STONE = {'L1': 'ruby', 'L2': 'sapphire', 'L3': 'emerald', 'L4': 'amethyst'}
# foot on the rock, lean to the right and to the eye, length, thickness; far ones first
CRYSTALS = (((-9, 8, -5), (-38, -6), 20, 5.0), ((9, 8, -5), (36, -6), 18, 5.0), ((3, 8, -3), (9, -4), 24, 5.6), ((-4, 9, 1), (-9, 5), 32, 7.2), ((8, 10, 4), (20, 12), 17, 5.0), ((-10, 11, 5), (-26, 14), 12, 4.2))


def stone(code, lift=0.0, dx=0.0, lit=0.0, lengths=None, scale=(1, 1, 1), **turn):
    out = page(C, C)
    if code == 'L4':
        facets = []
        for i, (at, lean, length, radius) in enumerate(CRYSTALS):
            facets += crystal(at, lean, length * (lengths[i] if lengths else 1), radius, phase=10 + 25 * i)
        cut(out, placed(facets, yaw=turn.get('yaw', 0), pitch=8, roll=turn.get('roll', 0)), STONE[code], (M + 21 + dx, M + 25 - lift), lit)
        return out
    rest = {**REST[code], **turn}
    at = rest.pop('at')
    cut(out, placed(SOLIDS[code], scale=scale, **rest), STONE[code], (M + at[0] + dx, M + at[1] - lift), lit)
    return out


def drawing(code, spread=0.0, sink=0, **how):
    """the stone in (or over) its mount; `sink`: the mount pressed into the ground by whole dots"""
    behind, front = claws(code, spread)
    out = page(C, C)
    lay(out, behind, 0, 0)
    lay(out, edged(stone(code, **how)), 0, 0)
    lay(out, front, 0, 0)
    return squash(out, 1 + 0.02 * sink, 1 - 0.024 * sink) if sink else out


def opened(apart, lift, yaw, pitch=12.0, light=0, lit=0.0):
    """the emerald in its three layers, `apart` dots from one another along its own axis; `light` between them, 0..3"""
    out = page(C, C)
    layers = ((slab(1.0, 0.45, 0.0, -9.0, 28, 34), -1), (slab(0.84, 1.0, 4.0, 0.0, 28, 34), 0), (slab(0.62, 0.84, 6.5, 4.0, 28, 34), 1))
    where = (M + 21, M + 19 - lift)
    for facets, side in layers:
        if side >= 0 and light:
            glow = slab(0.40 + 0.06 * light, 0.40 + 0.06 * light, side * apart - apart * 0.5 + 1.2, side * apart - apart * 0.5 - 1.2, 28, 34)
            lay(out, placed_on(glow, yaw, pitch, where, ('dcf5bd', 'fff0d2') if light > 1 else ('9add7f', 'dcf5bd')), 0, 0)
        moved = [[(x, y, z + side * apart) for x, y, z in facet] for facet in facets]
        lay(out, edged(placed_on(moved, yaw, pitch, where, 'emerald', lit)), 0, 0)
    return out


def placed_on(facets, yaw, pitch, where, ramp, lit=0.0):
    out = page(C, C)
    cut(out, placed(facets, yaw=yaw, pitch=pitch), ramp, where, lit)
    return out


def mounted(code, piece, spread=0.0):
    behind, front = claws(code, spread)
    return lay(lay(behind, piece, 0, 0), front, 0, 0)


def squash(art, sx, sy):
    """whole-dot squash and stretch about the middle of the feet"""
    ys, xs = np.nonzero(art[..., 3])
    low, middle = ys.max() + 1, (xs.min() + xs.max() + 1) / 2
    Y, X = np.mgrid[0:C, 0:C] + 0.5
    iy, ix = np.floor(low + (Y - low) / sy).astype(int), np.floor(middle + (X - middle) / sx).astype(int)
    ok = (iy >= 0) & (iy < C) & (ix >= 0) & (ix < C)
    out = page(C, C)
    out[ok] = art[iy[ok], ix[ok]]
    return out


def gem(code):
    """the resting art, 42 x 42"""
    return Image.fromarray(drawing(code)[M:M + 42, M:M + 42])


# ── the acts: 1-2 winding up, 3 off the ground, 4-8 up, p1-p8 what goes on up there, 9-10 down, 11 lands, 12-13 settles ─
def ruby():
    """a facet passes every 45 degrees: 14 a drawing reads as a quick, even spin"""
    turn = lambda k: 6 + 14 * k  # noqa: E731
    act = [
        drawing('L1', sink=2), drawing('L1', sink=6, yaw=-10, pitch=11),
        drawing('L1', 0.7, lift=4, yaw=turn(1), pitch=18, scale=(0.94, 1.1, 0.94)),
        drawing('L1', 1, lift=9, yaw=turn(2), pitch=23), drawing('L1', 1, lift=11, yaw=turn(3), pitch=30),
        drawing('L1', 1, lift=12, yaw=turn(4), pitch=39), drawing('L1', 1, lift=12, yaw=turn(5), pitch=49),
        drawing('L1', 1, lift=11, yaw=turn(6), pitch=59, lit=0.2),
        drawing('L1', 1, lift=9, yaw=turn(15), pitch=38), drawing('L1', 0.6, lift=4, yaw=turn(16), pitch=23, scale=(0.96, 1.08, 0.96)),
        drawing('L1', sink=7, pitch=14), drawing('L1', lift=1), drawing('L1', sink=1),
    ]
    flash = (0.4, 0.5, 0.25, 0.08, 0.0, 0.0, 0.0, 0.0)
    pitches, lifts = (67, 73, 76, 76, 74, 69, 61, 50), (11, 10, 10, 10, 10, 11, 11, 11)
    up = [drawing('L1', 1, lift=lifts[i], yaw=turn(7 + i), pitch=pitches[i], lit=flash[i]) for i in range(8)]
    idle = [drawing('L1', yaw=6 + 45 * k / 10) for k in range(1, 10)] + [drawing('L1')]
    return act, idle, up


def sapphire():
    """a coin's toss: head over heels once, slowest at the top"""
    act = [
        drawing('L2', sink=2), drawing('L2', sink=6, roll=-7),
        drawing('L2', 0.7, lift=5, roll=16, scale=(0.95, 1.08, 0.95)),
        drawing('L2', 1, lift=11, roll=52, yaw=18), drawing('L2', 1, lift=14, roll=92, yaw=28),
        drawing('L2', 1, lift=15, roll=130, yaw=38), drawing('L2', 1, lift=15, roll=164, yaw=48), drawing('L2', 1, lift=16, roll=193, yaw=58, lit=0.2),
        drawing('L2', 1, lift=12, roll=350, yaw=130), drawing('L2', 0.6, lift=5, roll=358, scale=(0.95, 1.08, 0.95)),
        drawing('L2', sink=7), drawing('L2', lift=1, roll=7), drawing('L2', roll=-4),
    ]
    rolls, lights = (216, 236, 254, 271, 287, 303, 320, 336), (0.35, 0.45, 0.3, 0.12, 0, 0, 0, 0)
    up = [drawing('L2', 1, lift=16 - (i > 5), roll=rolls[i], yaw=66 + 8 * i, lit=lights[i]) for i in range(8)]
    idle = [drawing('L2', yaw=8 + 45 * k / 10, roll=(2, 4, 5, 4, 2, -1, -3, -3, -1)[k - 1]) for k in range(1, 10)] + [drawing('L2')]
    return act, idle, up


def emerald():
    act = [
        drawing('L3', sink=2), drawing('L3', sink=6, yaw=-4),
        drawing('L3', 0.6, lift=5, yaw=-24, scale=(0.96, 1.06, 1)),
        drawing('L3', 1, lift=9, yaw=-36, pitch=12), drawing('L3', 1, lift=11, yaw=-45, pitch=13),
        mounted('L3', opened(3, 11, -50, 13, 1), 1), mounted('L3', opened(6, 11, -53, 14, 1), 1), mounted('L3', opened(9, 11, -55, 14, 2, 0.08), 1),
        mounted('L3', opened(6, 10, -46, 13, 1), 1), drawing('L3', 0.6, lift=6, yaw=-26, lit=0.2),
        drawing('L3', sink=7, yaw=-15), drawing('L3', lift=1), drawing('L3', sink=1),
    ]
    aparts, lights = (11, 12, 12.6, 13, 13, 12.4, 11.4, 9), (3, 3, 2, 3, 3, 2, 2, 1)
    up = [mounted('L3', opened(aparts[i], 11, -55 - (0, 1, 2, 3, 3, 1, -2, -5)[i], 14, lights[i], 0.1 * (lights[i] == 3)), 1) for i in range(8)]
    idle = [drawing('L3', yaw=-15 + d) for d in (3, 9, 16, 23, 28, 28, 22, 13, 5)] + [drawing('L3')]
    return act, idle, up


def amethyst():
    """main crystal first, then the ones round it"""
    def grown(k, left, right, back, front, corner, **how):
        # in CRYSTALS' order: far left, far right, back, main, right front, left front
        return drawing('L4', lengths=(left, right, back, k, front, corner), **how)
    act = [
        drawing('L4', sink=2), grown(0.72, 0.7, 0.7, 0.7, 0.7, 0.7, sink=6),
        grown(1.12, 0.7, 0.7, 0.8, 0.7, 0.7), grown(1.36, 0.95, 0.75, 1.05, 0.75, 0.8),
        grown(1.30, 1.35, 0.95, 1.25, 0.85, 1.05), grown(1.26, 1.5, 1.35, 1.22, 1.1, 1.35),
        grown(1.24, 1.42, 1.52, 1.16, 1.45, 1.6, lit=0.1), grown(1.26, 1.38, 1.44, 1.2, 1.55, 1.5, lit=0.25),
        grown(1.1, 1.2, 1.2, 1.05, 1.2, 1.2), grown(0.86, 0.9, 0.9, 0.86, 0.85, 0.8),
        grown(0.8, 0.8, 0.8, 0.8, 0.8, 0.8, sink=6), grown(1.05, 1.05, 1.05, 1.03, 1.05, 1.05), drawing('L4', sink=1),
    ]
    up = []
    for i in range(8):
        wave = [0.07 * np.sin(2 * np.pi * (i / 8 + j / 6)) for j in range(6)]
        lengths = [a + b for a, b in zip((1.42, 1.46, 1.2, 1.28, 1.5, 1.52), wave)]
        up.append(drawing('L4', lengths=lengths, yaw=(1, 2, 3, 3, 3, 2, 1, 0)[i], lit=(0.4, 0.3, 0.14, 0.05, 0.05, 0.1, 0.05, 0)[i]))
    glow = [(1.0, 1.0, 1.0, 1.05, 1.0, 1.0), (1.0, 1.0, 1.0, 1.1, 1.0, 1.05), (1.05, 1.0, 1.05, 1.12, 1.0, 1.15), (1.15, 1.0, 1.1, 1.1, 1.0, 1.2), (1.2, 1.05, 1.12, 1.06, 1.05, 1.12),
            (1.12, 1.15, 1.08, 1.02, 1.15, 1.05), (1.05, 1.2, 1.04, 1.0, 1.2, 1.0), (1.0, 1.14, 1.0, 1.0, 1.12, 1.0), (1.0, 1.05, 1.0, 1.0, 1.05, 1.0)]
    idle = [drawing('L4', lengths=lengths) for lengths in glow] + [drawing('L4')]
    return act, idle, up


ACTS = {'L1': ruby, 'L2': sapphire, 'L3': emerald, 'L4': amethyst}


def frames(code):
    """('a00' the resting art, 'a01'..'a13' the act, 'i01'..'i10' the idle, 'p01'..'p08' while it is up), 70 x 70"""
    act, idle, up = ACTS[code]()
    yield 'a00', Image.fromarray(drawing(code))
    for kind, drawings in (('a', act), ('i', idle), ('p', up)):
        for index, art in enumerate(drawings, 1):
            yield f'{kind}{index:02d}', Image.fromarray(art)


if __name__ == '__main__':
    if len(sys.argv) > 2 and sys.argv[1] == 'rest':
        show([np.asarray(gem(code)) for code in GEMS], sys.argv[2], 8, 200, '1e2234')
    elif len(sys.argv) > 2 and sys.argv[1] == 'acts':
        order = [f'a{i:02d}' for i in range(9)] + [f'p{i:02d}' for i in range(1, 9)] + [f'a{i:02d}' for i in range(9, 14)]
        rows = []
        for code in GEMS:
            made = dict(frames(code))
            rows += [np.asarray(made[name]) for name in (order if len(sys.argv) < 4 else [f'i{i:02d}' for i in range(1, 11)])]
        show(rows, sys.argv[2], 2, (C + 4) * (11 if len(sys.argv) < 4 else 10) + 8, '1e2234')
    else:
        art = Path(__file__).resolve().parents[1] / 'static/assets/sprites/lootKnight'
        for code in GEMS:
            gem(code).save(art / f'symbols/{code}.png')
            for name, picture in frames(code):
                if name != 'a00':
                    picture.save(art / f'symbolFrames/{code}_{name}.webp', lossless=True, exact=True)
        print('gems drawn: now run design/cels/pack_symbol_frames.py')
