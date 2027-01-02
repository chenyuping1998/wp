"""The bar's and the menus' own art, on the dot grid (12-26, Stake: "standard fonts, emoji icons or gradient fills").

They were flat boxes with a thin line round them, plain discs, and icons made of round-capped strokes. Now: stone tablets
bound in gold with a ruby at each corner, enamel shields, a ribbon of the knight's cape, parchment, and icons set dot by dot.

    python design/build_ui_kit.py [preview.png]

  static/.../ui/kit.webp + .json    everything, one small atlas (assets.ts lkUiKit); plates.ts cuts a plate to any size from
                                    it: corners as they are, edges and face repeated, never stretched
  static/.../ui/pl_*.png            the same plates for the menus' border-image
"""

import json
import math
import sys
from pathlib import Path

import numpy as np
from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parent))
from pixel_kit import METALS, art, ball, bits, colour, emboss, fill, flipped, grown, image, ink, lay, lit, oval, page, poly, replaced, shifted, show, sink  # noqa: E402

OUT = Path(__file__).resolve().parents[1] / 'static/assets/sprites/lootKnight/ui'
KIT = {}
PLATES = {}   # name: (corner across, corner down), for plates.ts and the css


def kit(name, piece, corner=None):
    KIT[name] = piece
    if corner:
        PLATES[name] = corner
    return piece


# ── plates ─────────────────────────────────────────────────────────────────────────────────────────────────────────
def rings(w, h, letters, cut=2):
    """a box from the outside in, a dot a letter: 'light/dark' pairs, the first for the top and left, the second for the
    bottom and right. `cut`: how far its corners are cut off"""
    out = page(w, h)
    y, x = np.mgrid[0:h, 0:w]
    for i, pair in enumerate(letters):
        light, dark = pair if len(pair) == 2 else pair * 2
        inside = (x >= i) & (x < w - i) & (y >= i) & (y < h - i)
        c = max(0, cut - i * 0.42)
        near = np.minimum(x - i, w - 1 - i - x) + np.minimum(y - i, h - 1 - i - y)
        inside &= near >= c
        fill(out, inside, dark)
        fill(out, inside & ((x + y) * 1.0 < (w + h) / 2 + (x - y) * (0 if w == h else (w - h) / (w + h))), light)
        if w != h:  # the light follows the edges, not the diagonal
            half = np.minimum(y - i, x - i) <= np.minimum(h - 1 - i - y, w - 1 - i - x)
            fill(out, inside & half, light)
            fill(out, inside & ~half, dark)
    return out


def flecks(piece, letter, light, seed=3, share=0.05, inset=8):
    """a worn face: single dots and pairs, the same on every tile"""
    h, w = piece.shape[:2]
    rng = np.random.default_rng(seed)
    face = (piece == colour(letter)).all(-1)
    dots = rng.random((h, w)) < share
    dots |= shifted(dots & (rng.random((h, w)) < 0.5), 1, 0)
    y, x = np.mgrid[0:h, 0:w]
    fill(piece, face & dots & (x >= inset) & (x < w - inset) & (y >= inset) & (y < h - inset), light)
    return piece


def corner_cap(size, boss, arm, metal='gold', stone='ruby'):
    """the clasp of a corner (top left): a boss with a cut stone in it, an arm along each edge. (mask, stone's place)"""
    c = boss + 1
    where = oval((size, size), c, c, boss)
    where |= poly((size, size), [(c, 1), (size - 4, 1), (size, 1 + arm / 2), (size - 4, 1 + arm), (c, 1 + arm)])
    where |= poly((size, size), [(1, c), (1, size - 4), (1 + arm / 2, size), (1 + arm, size - 4), (1 + arm, c)])
    return where, metal, stone, c, boss * 0.52


def clasped(piece, cap):
    """a cap on every corner; each is lit from the upper left, not mirrored"""
    h, w = piece.shape[:2]
    where, metal, stone, c, r = cap
    n = where.shape[0]
    for right in (0, 1):
        for low in (0, 1):
            mask = where[:, ::-1] if right else where
            mask = mask[::-1] if low else mask
            out = emboss(page(n, n), mask, metal)
            if stone:
                x, y = (n - c if right else c), (n - c if low else c)
                fill(out, oval((n, n), x, y, r + 1.1), METALS[metal][0])
                ball(out, x, y, r, METALS[stone][1:], glint='I')
            lay(piece, ink(out), w - n if right else 0, h - n if low else 0)
    return piece


def plates():
    # the tablet: stone bound in gold, a ruby clasp at each corner
    slab = rings(64, 64, ['K', 'Gw', 'gW', 'Ww', 'K', 'eD', 'Dd', 'K', 'k'], 3)
    kit('pl_panel', clasped(flecks(slab, 'k', 'd', 5, 0.045, 9), corner_cap(23, 6, 5)), (24, 24))
    # a card of the same, in iron, and the one in the light
    card = rings(48, 48, ['K', 'ED', 'ed', 'K', 'dk', 'k'], 3)
    kit('pl_card', clasped(flecks(card, 'k', 'd', 9, 0.04, 6), corner_cap(13, 3, 3, 'iron', None)), (16, 16))
    card = rings(48, 48, ['K', 'IW', 'Gw', 'K', 'Dd', 'd'], 3)
    kit('pl_card_lit', clasped(flecks(card, 'd', 'D', 9, 0.05, 6), corner_cap(13, 3, 3, 'gold', None)), (16, 16))
    # a hollow for figures and pictures
    kit('pl_well', rings(24, 24, ['K', 'kD', 'Kd', 'K'], 2), (8, 8))
    kit('pl_well_lit', rings(24, 24, ['K', 'GW', 'Kd', 'k'], 2), (8, 8))
    # buttons: a gold bar and a stone one, at rest, under the pointer, pressed
    for name, letters, stud in (
        ('gold', ['K', 'Iw', 'Gw', 'GW', 'g'], 'W'), ('gold_lit', ['K', 'II', 'IW', 'Ig', 'G'], 'g'), ('gold_down', ['K', 'wW', 'wW', 'Wg', 'W'], 'w'),
        ('stone', ['K', 'Ek', 'ed', 'eD', 'D'], 'd'), ('stone_lit', ['K', 'Sd', 'EB', 'sB', 'B'], 'b'), ('stone_down', ['K', 'kD', 'kD', 'dD', 'd'], 'k'),
        ('off', ['K', 'Dk', 'dk', 'd', 'd'], 'k'),
    ):
        bar = rings(32, 24, letters, 3)
        for x in (5, 26):
            for y in (5, 18):
                fill(bar, poly(bar.shape[:2], [(x, y), (x + 1, y), (x + 1, y + 1), (x, y + 1)]), stud)
        kit(f'pl_{name}', bar, (10, 9))
    # parchment: a torn edge, a darker rim, stains
    kit('pl_paper', parchment(64, 64), (20, 20))
    # the ribbon: the cape's cloth, a gold cord along it, a tail folded back at each end
    kit('pl_ribbon', ribbon(66, 24), (26, 0))
    # the console: a ledge of stone, gold above and below, capped with shields
    kit('pl_console', console(120, 41), (44, 18))
    # the tag an amount stands on: a dark board in a rope of gold
    kit('pl_tag', rope_board(48, 32), (12, 12))
    # the grey of a track and its fill
    kit('pl_track', rings(12, 9, ['K', 'kd', 'k'], 1), (4, 4))
    kit('pl_track_fill', rings(8, 5, ['GW', 'g'], 0), (2, 2))


def parchment(w, h):
    rng = np.random.default_rng(11)
    out = page(w, h)
    y, x = np.mgrid[0:h, 0:w]
    # the edge wanders by a dot or two, the same where the plate is repeated
    wave = np.round(0.9 + 0.8 * np.sin(np.arange(64) * 2 * np.pi / 16 * 1 + 0.6) + 0.6 * np.sin(np.arange(64) * 2 * np.pi / 8 + 2)).astype(int)
    left, right = wave[y % 16], w - 1 - wave[(y + 7) % 16]
    top, foot = wave[(x + 3) % 16], h - 1 - wave[(x + 11) % 16]
    sheet = (x >= left) & (x <= right) & (y >= top) & (y <= foot)
    near = np.minimum(np.minimum(x - left, right - x), np.minimum(y - top, foot - y))
    corner = np.minimum(x, w - 1 - x) + np.minimum(y, h - 1 - y)
    sheet &= corner > 4
    near = np.minimum(near, corner - 5)
    fill(out, sheet, 'Q')
    checker = (x + y) % 2 == 0
    fill(out, sheet & (near < 5) & checker, 'q')
    fill(out, sheet & (near < 3), 'q')
    fill(out, sheet & (near < 1), 'A')
    fill(out, sheet & (near == 1) & checker, 'A')
    stains = (rng.random((h, w)) < 0.02) & (near > 6)
    fill(out, stains & sheet, 'q')
    fill(out, sheet & (near >= 1) & (near < 2) & (y < h / 2) & ~checker, 'I')
    return ink(out)


def ribbon(w, h):
    out = page(w, h)
    top, foot, ends = 1, h - 6, 14
    for side in (0, 1):
        tail = page(ends + 6, h - 6)
        th, tw = tail.shape[:2]
        shape = poly((th, tw), [(0, 0), (tw, 0), (tw, th), (0, th), (6, th / 2)])
        fill(tail, shape, 'M')
        yy = np.mgrid[0:th, 0:tw][0]
        fill(tail, shape & (yy < 2), 'R')
        fill(tail, shape & (yy >= th - 3), 'm')
        fill(tail, shape & (yy == 3), 'W')
        fill(tail, shape & (yy == th - 4), 'w')
        ink(tail)
        fold = poly((h, w), [(ends - 1, foot), (ends + 7, foot), (ends + 7, h - 1)])
        if side:
            tail = flipped(tail)
            lay(out, tail, w - tw, 5)
            fill(out, fold[:, ::-1], 'p')
        else:
            lay(out, tail, 0, 5)
            fill(out, fold, 'p')
    y, x = np.mgrid[0:h, 0:w]
    cloth = (x >= ends) & (x < w - ends) & (y >= top) & (y < foot)
    fill(out, cloth, 'R')
    fill(out, cloth & (y == top), 'O')
    fill(out, cloth & (y == top + 2), 'G')
    fill(out, cloth & (y == foot - 3), 'g')
    fill(out, cloth & (y >= foot - 2), 'm')
    # folds at both ends only: the middle is repeated
    for a, b, c, d, letter in ((0, 2, 0, 1, 'O'), (4, 7, 2, 4, 'M'), (9, 10, 6, 7, 'M')):
        for side in (0, 1):
            band = poly((h, w), [(ends + a, top + 3), (ends + b, top + 3), (ends + d, foot - 3), (ends + c, foot - 3)])
            fill(out, (band[:, ::-1] if side else band) & cloth & (y > top + 2) & (y < foot - 3), letter)
    edge = page(w, h)
    fill(edge, cloth, 'K')
    line = grown(cloth) & ~cloth
    fill(out, line, 'K')
    return out


def shield(size, metal_rim='gold', enamel='pmMRO', studs=8):
    """a round shield seen from the front: a rim with studs, an enamelled dome"""
    out = page(size, size)
    c = size / 2
    r = c - 1
    y, x = np.mgrid[0:size, 0:size] + 0.5
    nx, ny = (x - c) / r, (y - c) / r
    d = np.hypot(nx, ny)
    towards = (-0.6 * nx - 0.8 * ny) / np.maximum(d, 1e-6)
    ring = METALS[metal_rim]
    width = 5.0 / r if size > 40 else 2.6 / r
    disc = d <= 1
    # the rim: a tube, lit on its outer slope above, on its inner one below
    across = (1 - d) / width  # 0 outside .. 1 inside
    slope = np.cos(np.clip(across, 0, 1) * np.pi)
    light = 0.5 + 0.42 * towards * slope + 0.12 * (1 - np.abs(across - 0.5) * 2)
    lit(out, disc & (across <= 1), np.clip(light, 0, 0.999), ring, 0.25 if size > 40 else 0)
    inner = disc & (across > 1)
    fill(out, inner & (across < 1 + 1.15 / (width * r)), 'K')
    face = inner & (across >= 1 + 1.15 / (width * r))
    k = 1 - width - 1.2 / r
    fx, fy = nx / k, ny / k
    nz = np.sqrt(np.clip(1.25 - fx * fx - fy * fy, 0, 2))
    shade = (-0.45 * fx - 0.62 * fy + 0.62 * nz) * 0.62 + 0.24
    lit(out, face, np.clip(shade, 0, 0.999), enamel, 0.7 if size > 40 else 0.4)
    for i in range(studs):
        a = (i + 0.5) / studs * 2 * np.pi
        px, py = int(round(c + np.cos(a) * r * (1 - width / 2) - 1.5)), int(round(c + np.sin(a) * r * (1 - width / 2) - 1.5))
        lay(out, art('KKKKK\nKIGgK\nKGgWK\nKgWwK\nKKKKK', **({} if metal_rim == 'gold' else {'I': 'I', 'G': 'S', 'g': 's', 'W': 'B', 'w': 'b'})), px - 1, py - 1)
    return out
def console(w, h):
    out = rings(w, h, ['K', 'Gw', 'gW', 'Ww', 'K', 'eD', 'Dd', 'K', 'd'], 5)
    flecks(out, 'd', 'D', 4, 0.05, 9)
    y, x = np.mgrid[0:h, 0:w]
    # a chased line of gold inside the frame
    line = ((y == 10) | (y == h - 11)) & (x >= 34) & (x < w - 34) & (x % 4 != 3)
    fill(out, line & (y == 10), 'k')
    fill(out, line & (y == h - 11), 'e')
    for side in (0, 1):
        cap = page(34, h)
        shape = poly((h, 34), [(0, 6), (6, 0), (22, 0), (30, 8), (26, 14), (33, h / 2), (26, h - 14), (30, h - 8), (22, h), (6, h), (0, h - 6)])
        emboss(cap, shape & (np.mgrid[0:h, 0:34][1] >= 1) & (np.mgrid[0:h, 0:34][0] >= 1) & (np.mgrid[0:h, 0:34][0] < h - 1), 'iron')
        inner = poly((h, 34), [(4, 8), (8, 4), (20, 4), (25, 9), (21, 14), (27, h / 2), (21, h - 14), (25, h - 9), (20, h - 4), (8, h - 4), (4, h - 8)])
        sink(cap, inner, 'stone', 2)
        ink(cap)
        if side:
            mirrored = flipped(cap)
            # the light again from the left
            base = page(34, h)
            solid = mirrored[..., 3] > 0
            iron = solid & ~(mirrored == colour('K')).all(-1)
            ring_ = iron & ~inner[:, ::-1]
            emboss(base, ring_, 'iron')
            sink(base, inner[:, ::-1], 'stone', 2)
            keep = base[..., 3] > 0
            mirrored[keep] = base[keep]
            lay(out, mirrored, w - 34, 0)
        else:
            lay(out, cap, 0, 0)
    return out


def rope_board(w, h):
    out = rings(w, h, ['K', 'g', 'g', 'K', 'kd', 'k'], 3)
    y, x = np.mgrid[0:h, 0:w]
    gold = (out == colour('g')).all(-1)
    twist = (x + y) % 4
    fill(out, gold & (twist == 0), 'I')
    fill(out, gold & (twist == 1), 'G')
    fill(out, gold & (twist == 3), 'w')
    return out


# ── buttons ────────────────────────────────────────────────────────────────────────────────────────────────────────
def arrows(size, turn, letter='I', shade='q', play=False, count=2, sweep=2.15):
    """the turning arrows of the spin button, one drawing for each step of the turn"""
    n = 4
    big = np.zeros((size * n, size * n), bool)
    c = size * n / 2
    y, x = np.mgrid[0:size * n, 0:size * n] + 0.5
    r = np.hypot(x - c, y - c) / n
    a = np.arctan2(y - c, x - c)
    R = size * 0.36
    for i in range(count):
        head = turn + i * 2 * np.pi / count
        back = np.mod(a - head, 2 * np.pi)          # 0 at the head, growing backwards along the turn
        width = size * 0.115 * (1.05 - 0.62 * np.clip(back / sweep, 0, 1))
        big |= (back > 0.16) & (back < sweep) & (np.abs(r - R) < width)
        # the head
        tip, base = head - 0.42, head + 0.34
        for_ = [(c + np.cos(tip) * R * n, c + np.sin(tip) * R * n), (c + np.cos(base) * (R + size * 0.235) * n, c + np.sin(base) * (R + size * 0.235) * n),
                (c + np.cos(base) * (R - size * 0.235) * n, c + np.sin(base) * (R - size * 0.235) * n)]
        big |= poly((size * n, size * n), for_)
    small = big.reshape(size, n, size, n).mean((1, 3)) > 0.5
    if play:
        small |= poly((size, size), [(size * 0.42, size * 0.34), (size * 0.66, size / 2), (size * 0.42, size * 0.66)])
    out = page(size, size)
    fill(out, small, letter)
    fill(out, small & (~shifted(small, 0, -1) | ~shifted(small, -1, 0)), shade)
    edge = page(size, size)
    fill(edge, grown(small, True) | shifted(grown(small, True), 0, 1), 'K')
    return lay(edge, out, 0, 0)


STEPS = 12


def buttons():
    big = 55
    kit('sb_shield', shield(big))
    kit('sb_shield_lit', shield(big, 'gold', 'mMROg'))
    kit('sb_shield_down', shield(big, 'gold', 'KpmMR'))
    kit('sb_shield_off', shield(big, 'iron', 'KkdDe'))
    # anticlockwise, as the rules' texts call them; half a turn is the whole of it (two arrows)
    for i in range(STEPS):
        kit(f'sb_arrows_{i:02d}', arrows(33, -math.pi * i / STEPS))
    kit('sb_arrows_play', arrows(33, 0, play=True))
    kit('sb_arrows_off', arrows(33, 0, 'E', 'e'))
    kit('sb_replay', arrows(33, -0.6, play=True, count=1, sweep=4.6))
    # the small ones: a dark dome, the sign on it in bone; switched on, the red enamel of the shield and a gold rim
    small = 23
    kit('dk_disc', shield(small, 'iron', 'KkdD', 0))
    kit('dk_disc_lit', shield(small, 'gold', 'kdDe', 0))
    kit('dk_disc_down', shield(small, 'iron', 'KKkd', 0))
    kit('dk_disc_on', shield(small, 'gold', 'KpmMR', 0))
    turning = '''
.....KKKKK.KK.
...KKIIIIIKIIK
..KIIIIIIIIIIK
.KIIIqKKKKIIIK
.KIIqK..KIIIIK
KIIqK.KK.KKKKK
KIIqK.KIK.....
KIIqK.KIIK....
KIIqK.KIIK.KKK
KIIqK.KIK.KIIK
.KIIqKKK.KIIqK
.KIIIqKKKIIIqK
..KqIIIIIIIqK.
...KKqqqqqKK..
.....KKKKK....'''
    kit('ic_auto', art(turning))
    kit('ic_auto_lit', art(turning, I='G', q='g'))
    kit('ic_bolt', art("""
....KKKKKK
...KIIIIGK
...KIIGGK.
..KIIGGK..
..KIGGKKKK
.KIIGGGGgK
.KKKKIGgK.
...KIGgK..
..KIGgK...
..KIgK....
.KIgK.....
.KgK......
.KK......."""))
    kit('ic_bolt_off', art("""
....KKKKKK
...KIIIIqK
...KIIIIK.
..KIIIqK..
..KIIqKKKK
.KIIIIIIqK
.KKKKIIqK.
...KIIqK..
..KIIqK...
..KIqK....
.KIqK.....
.KqK......
.KK......."""))
    buy_tile()
    buy_sign()


def buy_tile():
    """the buy control: a treasure niche; the bar puts the game's own chest in it and opens it"""
    for name, letters, face, glow in (('bt_tile', ['K', 'Gw', 'gW', 'Ww', 'K', 'eD', 'Dd', 'K', 'p'], 'p', 'PvP'), ('bt_tile_lit', ['K', 'IW', 'Ig', 'GW', 'K', 'SB', 'sD', 'K', 'm'], 'm', 'MOR')):
        tile = rings(50, 50, letters, 4)
        inner = (tile == colour(face)).all(-1)
        y, x = np.mgrid[0:50, 0:50] + 0.5
        # light standing in the niche: flat steps with a dithered seam
        d = np.hypot((x - 25) / 1.15, (y - 29))
        checker = (np.floor(x) + np.floor(y)) % 2 == 0
        dim, bright, mid = glow
        fill(tile, inner & ((d < 17) | ((d < 19.5) & checker)), dim)
        fill(tile, inner & ((d < 11) | ((d < 13.5) & checker)), mid)
        fill(tile, inner & (y > 38), 'k')
        fill(tile, inner & (y > 38) & (y < 40), 'e')
        fill(tile, inner & (y > 40) & (np.floor(x / 9 + np.floor((y - 40) / 3) * 0.5) % 2 == 0) & (np.floor(y) % 3 != 0), 'd')
        kit(name, clasped(tile, corner_cap(13, 4, 4, 'gold', 'ruby')))


def buy_sign():
    """the strip of cloth across its foot; the bar writes BUY BONUS on it"""
    for name, face, top, low in (('bt_sign', 'R', 'O', 'm'), ('bt_sign_lit', 'O', 'I', 'M')):
        piece = page(63, 17)
        y, x = np.mgrid[0:17, 0:63]
        fill(piece, (y >= 4) & ((x < 6) | (x > 56)) & ~((np.abs(y - 10) < 2) & ((x < 2) | (x > 60))), 'K')
        fill(piece, (y >= 5) & (y < 16) & (((x > 0) & (x < 5)) | ((x > 57) & (x < 62))) & ~((np.abs(y - 10) < 3) & ((x < 3) | (x > 59))), 'm')
        fill(piece, (x >= 2) & (x < 61) & (y < 15), 'K')
        cloth = (x >= 3) & (x < 60) & (y >= 1) & (y < 14)
        fill(piece, cloth, face)
        fill(piece, cloth & (y == 1), top)
        fill(piece, cloth & (y == 12), 'g')
        fill(piece, cloth & (y == 13), low)
        kit(name, piece)


# ── icons ──────────────────────────────────────────────────────────────────────────────────────────────────────────
def icons():
    # the notice board's list: a gilt stud and a line, three times
    row = 'KKKKK.KKKKKKKKKKKKK\nKGGgKKIIIIIIIIIIIqK\nKGggKKIIIIIIIIIIIqK\nKgWWKKqqqqqqqqqqqrK\nKKKKK.KKKKKKKKKKKKK'
    for name, swap in (('', {}), ('_lit', {'I': 'G', 'q': 'g', 'r': 'W', 'G': 'I', 'g': 'G', 'W': 'g'})):
        menu = page(19, 17)
        for y in (0, 6, 12):
            lay(menu, art(row, **swap), 0, y)
        kit(f'ic_menu{name}', menu)
    cross = """
.KKK.......KKK.
KIIIK.....KIIIK
KIIIIK...KIIIqK
.KIIIIK.KIIIqK.
..KIIIIKIIIqK..
...KIIIIIIqK...
....KIIIIqK....
....KIIIIIK....
...KIIIqIIIK...
..KIIIqKqIIIK..
.KIIIqK.KqIIIK.
KIIIqK...KqIIIK
KIIqK.....KqIqK
.KKK.......KKK."""
    kit('ic_close', art(cross))
    kit('ic_close_lit', art(cross, I='G', q='g'))
    up = """
......KK......
.....KIIK.....
....KIIIIK....
...KIIIIIqK...
..KIIIqqIIqK..
.KIIIqKKqIIqK.
KIIIqK..KqIIqK
KIIqK....KqIqK
.KKK......KKK."""
    for name, swap in (('', {}), ('_lit', {'I': 'G', 'q': 'g'}), ('_off', {'I': 'e', 'q': 'D'})):
        kit(f'ic_up{name}', art(up, **swap))
        kit(f'ic_down{name}', ink_of_flip(up, swap))
    left = """
.....KKK
....KIIK
...KIIIK
..KIIIqK
.KIIIqK.
KIIIqK..
KIIIqK..
.KIIIqK.
..KIIIqK
...KIIqK
....KqqK
.....KKK"""
    for name, swap in (('', {}), ('_lit', {'I': 'G', 'q': 'g'}), ('_off', {'I': 'e', 'q': 'D'})):
        kit(f'ic_left{name}', art(left, **swap))
        kit(f'ic_right{name}', flipped(art(left, **swap)))
    # an open book: how to play
    kit('ic_info', art("""
.KKKKKKK.KKKKKKK.
KIIIIIIQKIIIIIIqK
KIaaaaIQKIaaaaIqK
KIIIIIIQKIIIIIIqK
KIaaaaIQKIaaaaIqK
KIIIIIIQKIIIIIIqK
KIaaaaIQKIaaaaIqK
KIIIIIIQKIIIIIIqK
KIaaIIIQKIaaaIIqK
KIIIIIIQKIIIIIIqK
KqqqqqqQKqqqqqqqK
KMMMMMMMKMMMMMMmK
.KKKKKKKRKKKKKKK.
........K........"""))
    # a crown over a gem: what the symbols pay
    kit('ic_pays', art("""
.K......K......K.
KGK....KGK....KGK
KgGK..KGGgK..KGgK
KgGGKKGGGGgKKGggK
KgGGGGGGGGGggGggK
KgGGGGGRRGGGggggK
KgGgGGRROMGggWggK
KgGGGGRRRMGggggWK
KWgGGGGMMGggggWWK
.KKKKKKKKKKKKKKK.
.KGGGGGGGgggggWK.
.KgWWWWWWWWWwwwK.
..KKKKKKKKKKKKK.."""))
    # a cog: settings
    kit('ic_gear', art("""
......KKKKK......
..KK..KISsK..KK..
.KSSKKKSSsKKKSsK.
.KSSSSSSSSSssssK.
..KSSSSSSSSsssK..
..KKSSSKKKssSKK..
KKKSSSK...KssBKKK
KSSSSK.....KsssBK
KSSSSK.....KsssBK
KSsSSK.....KssBBK
KKKSsSK...KsBBKKK
..KKssSKKKsBBKK..
..KssssssssBBBK..
.KsssssssBBBBBBK.
.KsBKKKsssKKKBBK.
..KK..KsBBK..KK..
......KKKKK......"""))
    # a hunting horn: the effects; a lute: the music
    horn = """
..............KKK
.............KGgK
...KKK......KGGgK
..KqIIKKKK.KIGggK
.KqIIIIIIIKIIggWK
.KqIIqqqIIIIIggWK
.KqIK.KKqqqIIggWK
.KqIIK..KKaqIgWWK
..KqIIK.KRKaqgWWK
..KaqIIKKRKKaaWWK
...KaqIIIIqKKKWwK
....KaaqqqaK.KWwK
.....KKaaaK...KwK
.......KKK.....K."""
    kit('ic_horn', art(horn))
    kit('ic_horn_off', art(horn, I='E', q='e', a='D', G='E', g='e', W='D', w='d', R='D'))
    lute = """
............KKKK.
...........KaaWWK
..........KwKaaKK
.........KqwKKK..
........KqwK.....
....KKKKqwK......
...KccAqwKK......
..KcAAAwAAaK.....
.KcAAAAKKAaaK....
.KcAAAKkkKAaK....
.KcAAAKkkKaaK....
.KAAwwKKKaawK....
.KAAAAAaaaawK....
..KAAaaaaawK.....
...KKaawwKK......
.....KKKK........"""
    kit('ic_lute', art(lute))
    kit('ic_lute_off', art(lute, c='E', A='e', a='D', w='d', q='E', W='D'))
    kit('ic_plus', art("""
....KKKK....
...KIIqK....
...KIIqK....
KKKKIIqKKKK.
KIIIIIIIIIqK
KIIIIIIIIIqK
KqqqIIqqqqqK
KKKKIIqKKKKK
...KIIqK....
...KIIqK....
...KqqqK....
....KKK....."""))
    kit('ic_minus', art("""
KKKKKKKKKKKK
KIIIIIIIIIqK
KIIIIIIIIIqK
KqqqqqqqqqqK
KKKKKKKKKKKK"""))
    # skulls for the volatility: a lit one has fire in its eyes
    skull = """
..KKKKKKK..
.KIIIIIIqK.
KIIIIIIIIqK
KIIIIIIIIqK
KIKKIIKKIqK
KIKoIIKoIqK
KIKKIIKKqqK
KqIIIKIIqrK
.KqqIIIqqK.
..KKIKIKK..
...KIqIqK..
...KKKKKK.."""
    kit('ic_skull', art(skull, o='O'))
    kit('ic_skull_off', art(skull, I='e', q='D', r='d', o='k'))
    # a coin, turning
    for i, (width, rows) in enumerate((
        (11, "...KKKKK...\n.KKGGGGgKK.\n.KGIGGGggK.\nKGIGKKKGggK\nKGGGKGGgggK\nKGGGKKGgggK\nKGGGKGGggWK\nKGGGKGgggWK\n.KGGgggggK.\n.KKgggWWKK.\n...KKKKK..."),
        (9, "..KKKKK..\n.KGGGgK..\nKGIGGggK.\nKGIKKGgWK\nKGGKGggWK\nKGGKKggWK\nKGGKGggWK\nKGGKgggWK\nKGGggggK.\n.KggWWK..\n..KKKKK.."),
        (5, ".KKK.\nKGgWK\nKIgWK\nKIgWK\nKIgWK\nKGgWK\nKGgWK\nKGgWK\nKGgWK\nKggWK\n.KKK."),
        (9, "..KKKKK..\n..KGGGgK.\n.KGIGGggK\nKGIGKKggK\nKGGGKGggK\nKGGGKKggK\nKGGGKGggK\nKGGGKgggK\n.KGGggggK\n..KggWWK.\n..KKKKK.."),
    )):
        kit(f'ic_coin_{i}', art(rows))
    kit('ic_inf', art("""
..KKKKK...KKKKK..
.KIIIIIK.KIIIIIK.
KIIqqqIIKIIqqqIIK
KIqKKKqIIIqKKKqIK
KIK...KqIqK...KIK
KIqKKKIIqIIKKKqIK
KIIIIIIqKqIIIIIIK
.KqqqqqK.KqqqqqK.
..KKKKK...KKKKK.."""))
    # the knob of a slider: a ruby in a gold setting
    kit('ic_knob', art("""
...KKKKK...
..KGGGGgK..
.KGgKKKWgK.
KGgKOORKWgK
KGKOIORMKgK
KGKORRRMKWK
KgKRRRMMKWK
KggKRMMKWwK
.KgWKKKWwK.
..KWWWwwK..
...KKKKK..."""))
    kit('ic_check', art("""
.........KKK
........KIIK
.......KIIqK
KKK...KIIqK.
KIIK.KIIqK..
KqIIKIIqK...
.KqIIIqK....
..KqIqK.....
...KqK......
....K......."""))
    # a hook and chain that hold a hanging plate
    kit('ic_chain', art("""
.KKKK.
KSssBK
KSKKBK
KSKKBK
KssBBK
.KKKK.
..KSK.
..KsK."""))


def ink_of_flip(rows, swap):
    """the up chevron turned over, its shade back underneath"""
    lines = rows.strip('\n').split('\n')[::-1]
    return art('\n'.join(line[::-1] for line in lines), **swap)


# ── out ────────────────────────────────────────────────────────────────────────────────────────────────────────────
def build():
    plates()
    buttons()
    icons()


def write():
    names = sorted(KIT, key=lambda n: (-KIT[n].shape[0], n))
    width, x, y, row, places = 256, 0, 0, 0, {}
    for name in names:
        h, w = KIT[name].shape[:2]
        if x + w > width:
            x, y, row = 0, y + row + 1, 0
        places[name] = (x, y, w, h)
        x, row = x + w + 1, max(row, h)
    sheet = page(width, y + row)
    for name, (px, py, _, _) in places.items():
        lay(sheet, KIT[name], px, py)
    OUT.mkdir(parents=True, exist_ok=True)
    replaced(OUT / 'kit.webp', lambda to: image(sheet).save(to, lossless=True, exact=True, quality=100, method=6))
    frames = {f'ui_{name}': {'frame': {'x': px, 'y': py, 'w': w, 'h': h}, 'rotated': False, 'trimmed': False, 'spriteSourceSize': {'x': 0, 'y': 0, 'w': w, 'h': h}, 'sourceSize': {'w': w, 'h': h}}
              for name, (px, py, w, h) in places.items()}
    meta = {'image': 'kit.webp', 'format': 'RGBA8888', 'size': {'w': width, 'h': sheet.shape[0]}, 'scale': '1', 'plates': PLATES}
    text = json.dumps({'frames': frames, 'meta': meta}, separators=(',', ':'))
    replaced(OUT / 'kit.json', lambda to: to.write_text(text, encoding='utf-8'))
    for name in PLATES:
        replaced(OUT / f'{name}.png', lambda to: image(KIT[name]).save(to, optimize=True))
    table = ''.join(f"\t{name}: [{across}, {down}],\n" for name, (across, down) in PLATES.items())
    (OUT.parents[4] / 'src/game/kitPlates.ts').write_text(
        '/** How far a plate\'s corners reach, across and down, in dots. Written by design/build_ui_kit.py. */\n'
        f'export const KIT_PLATES = {{\n{table}}} as const;\n', encoding='utf-8', newline='\n')
    # where each piece lies, for the menus (components/ui/KitArt.svelte)
    spots = ''.join(f"\t{name}: [{px}, {py}, {w}, {h}],\n" for name, (px, py, w, h) in places.items())
    (OUT.parents[4] / 'src/game/kitArt.ts').write_text(
        '/** The kit atlas for the menus: x, y, width, height of every piece. Written by design/build_ui_kit.py. */\n'
        f'export const KIT_SIZE = [{width}, {sheet.shape[0]}] as const;\nexport const KIT_ART = {{\n{spots}}} as const;\n', encoding='utf-8', newline='\n')
    print(f'kit: {len(KIT)} pieces, {width}x{sheet.shape[0]}, {(OUT / "kit.webp").stat().st_size // 1024} KB')


if __name__ == '__main__':
    build()
    if len(sys.argv) > 1:
        show(KIT, sys.argv[1], 4, 400)
    else:
        write()
