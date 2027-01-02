"""The hoard: the gold that piles up in front of the figures while a big win or the free games' total is counted.
12-26, after Stake's "low quality asset" (the big win stood in an empty room, two little heaps beside the number).

    python -X utf8 design/build_hoard.py [preview.png]

Ten stages of one heap, 600 dots wide (and four of a small one, 300: lkHeap0-3), every coin where it was in the stage before and new ones on top: fx/hoard.webp
(lkHoard0-9), anchor the middle of the floor. Hoard.svelte puts them up; the coins falling into it are WinCoins'.
"""
import json
import sys
from pathlib import Path

import numpy as np
from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parent))
from pixel_kit import art, colour, page, replaced  # noqa: E402

OUT = Path(__file__).resolve().parents[1] / 'static/assets/sprites/lootKnight/fx'
H = 148


def coin(w, h, thick, tone='wWgGI'):
    """a coin lying on the heap: its rim's side, the face, a lighter upper left and the stamp in the middle"""
    a = page(w + 2, h + thick + 2)
    y, x = np.mgrid[: a.shape[0], : a.shape[1]]
    disc = lambda cy, grow=0.0: ((x - (w + 1) / 2) / (w / 2 + grow)) ** 2 + ((y - cy) / (h / 2 + grow)) ** 2 <= 1
    top = (h + 1) / 2
    side = np.zeros(a.shape[:2], bool)
    for k in range(thick + 1):
        side |= disc(top + k)
    a[side | np.roll(side, 1, 0) | np.roll(side, -1, 0) | np.roll(side, 1, 1) | np.roll(side, -1, 1)] = colour('K')
    a[side] = colour(tone[1])
    face = disc(top)
    a[face] = colour(tone[2])
    a[face & ((x - w / 2) * 0.5 + (y - top) < -h * 0.12)] = colour(tone[3])
    rim = face & ~disc(top, -1.2)
    a[rim & ((x - w / 2) + 2 * (y - top) < 0)] = colour(tone[4])
    a[rim & ((x - w / 2) + 2 * (y - top) >= 2)] = colour(tone[1])
    inner = disc(top, -2.6)
    a[inner & ~disc(top, -3.6)] = colour(tone[1])
    return a


def gem(rows, dark, mid, light, glint):
    return art(rows, a=dark, b=mid, c=light, d=glint)


CUT = '''
...KKKKKKK...
..KddcccbbK..
.KdccdccbbaK.
KdccdcccbbbaK
KccccccbbbbaK
.KbccccbbbaK.
..KbbccbbaK..
...KbbbbaK...
....KbbaK....
.....KaK.....
......K......
'''
OVAL = '''
...KKKKK...
..KdccbbK..
.KdccccbbK.
KdccddccbbK
KccdcccbbbK
KcccccbbbaK
KbccccbbaaK
.KbbbbbaaK.
..KbbaaaK..
...KKKKK...
'''
GEMS = {
    'ruby': ('M', 'R', 'O', 'I'), 'emerald': ('t', 'T', 'n', 'I'), 'sapphire': ('b', 'B', 's', 'I'), 'amethyst': ('P', 'v', 'V', 'I'),
}
GOBLET = '''
.KKKKKKKKKKKKK.
KwgGIIGGgggWWwK
KwwWgggggWWwwwK
KgGIGgggggWWWwK
KgGIGggMMggWWwK
KgGIGgMRRMgWWwK
.KgGIggMMgWWwK.
.KgGIgggggWWwK.
..KgGggggWWwK..
...KgGggWWwK...
....KKgGWKK....
.....KgWK......
.....KGWK......
....KKgWKK.....
...KgGIgWWK....
..KgGIggWWwK...
..KKKKKKKKKK...
'''
CROWN = '''
...K.......K.......K...
..KRK.....KRK.....KRK..
..KGK.....KGK.....KGK..
..KgGK...KgGWK...KgWK..
.KgGIGK.KgGIgWK.KgGWWK.
.KgGIggKgGIGggWKgGggWK.
.KgGIgggGIGgggggggggWK.
.KgGIggGGIggggggggWWWK.
.KgGGggGIgggMMgggWWWwK.
.KWWWWWWWWWMRRMWWWWWwK.
.KgGIGGGGggMRRMgggWWWK.
.KgBBGGGvvggMMggTTgWWK.
.KwwwwwwwwwwwwwwwwwwwK.
..KKKKKKKKKKKKKKKKKKK..
'''
SWORD = '''
.......KKK.......
......KgGWK......
......KGRgK......
......KgWWK......
.......KwK.......
.......KaK.......
.......KwK.......
.......KaK.......
.......KwK.......
.KKKKKKKaKKKKKKK.
KgGIGGgggggggWWwK
KWgWWWWWWWWWWwwwK
.KKKKKSIsBKKKKKK.
.....KSIsBK......
.....KSIsBK......
.....KSIsBK......
.....KSIsBK......
.....KSIsBK......
.....KSIsBK......
.....KSIsBK......
'''
CHALICE = '''
..KKKKKKKKK..
.KSISSssBBbK.
.KbBBssBBbbK.
.KSISsssBBbK.
.KSISsgsBBbK.
..KSIssBBbK..
...KSssBbK...
....KKsKK....
.....KBK.....
....KSsBK....
...KSISsBbK..
...KKKKKKKK..
'''


def items():
    flat = [coin(13, 7, 2), coin(12, 6, 2), coin(11, 9, 2), coin(10, 10, 1)]
    silver = [coin(12, 7, 2, 'bBsSI')]
    gems = [gem(rows, *tones) for tones in GEMS.values() for rows in (CUT, OVAL)]
    return flat, silver, gems, [art(GOBLET), art(CROWN), art(SWORD), art(CHALICE)]


BIG = dict(W=600, tall=[9, 16, 24, 32, 41, 50, 60, 71, 82, 94], spread=[0.5, 0.6, 0.68, 0.76, 0.83, 0.89, 0.94, 0.97, 1, 1],
           pieces=[(232, 0, 2), (371, 1, 3), (300, 2, 5), (150, 3, 4), (452, 0, 5), (118, 1, 7), (508, 3, 7), (415, 2, 8), (196, 2, 9), (268, 1, 9)])
#: the heap the total on the board sinks into, and the one at the foot of a card
SMALL = dict(W=300, tall=[8, 13, 19, 26], spread=[0.62, 0.78, 0.92, 1], pieces=[(64, 0, 1), (232, 1, 2), (26, 3, 3), (276, 0, 3)])


def heap(W, tall, spread, pieces):
    STAGES = len(tall)
    rng = np.random.default_rng(12)
    flat, silver, gems, grand = items()
    x = np.arange(W)
    u = (x - W / 2) / (W / 2)
    # one broad mound, a shoulder each side, the surface uneven
    shape = np.clip(1 - np.abs(u) ** 1.9, 0, 1) ** 0.9 * (0.9 + 0.1 * np.cos(u * 9.5)) + 0.16 * np.exp(-((u + 0.62) / 0.16) ** 2) + 0.14 * np.exp(-((u - 0.6) / 0.15) ** 2)
    shape *= 1 + 0.035 * np.interp(x, np.linspace(0, W, 40), rng.uniform(-1, 1, 40))
    # every place a thing can lie, and what lies there: the same in every stage
    lying = []
    for row, up in enumerate(range(112, -4, -5)):
        for step in range(-1, W // 9 + 2):
            px = step * 9 + (row % 2) * 4 + int(rng.integers(-2, 3))
            dice = rng.random()
            thing = flat[int(rng.integers(0, 4))] if dice < 0.9 else silver[0] if dice < 0.935 else gems[int(rng.integers(0, 8))]
            lying.append((px, up + int(rng.integers(-1, 2)), thing))
    shown = []
    for s in range(STAGES):
        at = np.clip((x - W / 2) / spread[s] + W / 2, 0, W - 1).astype(int)
        h = shape[at] * tall[s] * (np.abs(u) < spread[s])
        a = page(W, H)
        for px, up, thing in lying:
            if not 0 <= px < W or h[px] < 3 or up > h[px]:
                continue
            th, tw = thing.shape[:2]
            # the crown of the heap in the torchlight, its foot and its right flank in the shade
            deep = h[px] - up + max(0, px - W / 2) * 0.05 + 3 * np.sin(px * 0.21 + up)
            put(a, shade(thing, 0 if deep < 17 else 1 if deep < 46 else 2), px - tw // 2, H - 2 - up - th // 2)
        # the pieces worth a look stand in the slope, more of them as it grows
        for k, (gx, kind, since) in enumerate(pieces):
            if s < since:
                continue
            thing = grand[kind]
            th, tw = thing.shape[:2]
            put(a, thing, gx - tw // 2, H - 2 - int(h[gx]) - th + 5)
            for j in range(-1, 2):
                c = flat[(k + j) % 4]
                put(a, c, gx + j * 8 - 6, H - 2 - int(h[gx]) + 3 + (j % 2) * 2)
        shown.append(a)
    return shown


#: what the light does not reach: one step down the ramp, two steps
DIM = [dict(zip('IGgWqORcnVsS', 'GgWwrRMaTvBs')), dict(zip('IGgWqORcnVsSwRvTBbMP', 'gWwaerMmwtvbBmMPtdkmp'))]
DIM[1] = {'I': 'W', 'G': 'W', 'g': 'w', 'W': 'm', 'w': 'p', 'O': 'M', 'R': 'm', 'M': 'm', 'n': 't', 'T': 't', 'V': 'P', 'v': 'P', 's': 'b', 'S': 'B', 'B': 'b'}


def shade(thing, step):
    if step < 1:
        return thing
    out = thing.copy()
    for frm, to in DIM[min(step, 2) - 1].items():
        out[(thing[..., :3] == colour(frm)[:3]).all(-1) & (thing[..., 3] > 0)] = colour(to)
    return out


def put(a, thing, px, py):
    th, tw = thing.shape[:2]
    x0, y0, x1, y1 = max(0, px), max(0, py), min(a.shape[1], px + tw), min(H, py + th)
    if x0 < x1 and y0 < y1:
        cut = thing[y0 - py:y1 - py, x0 - px:x1 - px]
        box = a[y0:y1, x0:x1]
        box[cut[..., 3] > 0] = cut[cut[..., 3] > 0]


def main():
    stages, small = heap(**BIG), heap(**SMALL)
    if len(sys.argv) > 1:
        im = Image.new('RGBA', (600, H * 4), (56, 64, 92, 255))
        for i, s in enumerate((0, 3, 6, 9)):
            im.alpha_composite(Image.fromarray(stages[s]), (0, i * H))
            im.alpha_composite(Image.fromarray(small[i]), (150, i * H - 60) if i else (150, 20))
        im.resize((1800, H * 12), 0).save(sys.argv[1])
        return
    frames, x, y, row = {}, 0, 0, 0
    cuts = []
    named = [(f'lkHoard{i}', a) for i, a in enumerate(stages)] + [(f'lkHeap{i}', a) for i, a in enumerate(small)]
    for i, a in named:
        ys = np.nonzero(a[..., 3].any(1))[0]
        cuts.append((i, a[ys.min():], ys.min()))
    tall = sum(c.shape[0] + 2 for _, c, _ in cuts)
    sheet = Image.new('RGBA', (600, tall))
    for name, c, top in cuts:
        sheet.paste(Image.fromarray(c), (0, y))
        W = c.shape[1]
        frames[name] = {
            'frame': {'x': 0, 'y': y, 'w': W, 'h': c.shape[0]}, 'rotated': False, 'trimmed': True,
            'spriteSourceSize': {'x': 0, 'y': int(top), 'w': W, 'h': c.shape[0]}, 'sourceSize': {'w': W, 'h': H}, 'anchor': {'x': 0.5, 'y': 1}}
        y += c.shape[0] + 2
    replaced(OUT / 'hoard.webp', lambda p: sheet.save(p, 'WEBP', lossless=True, quality=100, method=6, exact=True))
    replaced(OUT / 'hoard.json', lambda p: p.write_text(json.dumps({'frames': frames, 'meta': {'image': 'hoard.webp', 'size': {'w': sheet.width, 'h': sheet.height}, 'scale': '1', 'source': 'design/build_hoard.py'}}), 'utf-8'))
    print(sheet.size, (OUT / 'hoard.webp').stat().st_size)


if __name__ == '__main__':
    main()
