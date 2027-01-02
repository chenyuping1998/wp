"""The dungeon's gate that shuts over the screen between the base game and the free games, and the chain the cards hang on.
12-26: the change of scene was a grid of black squares, the cards hung on two smooth lines.

    python -X utf8 design/build_stage.py [preview.png]

fx/stage.webp: lkGateL, lkGateR (each leaf 272 x 300 dots, its closing edge at the middle of the gate), lkChain (one
link of two, 9 x 16, repeats downwards).
"""
import json
import sys
from pathlib import Path

import numpy as np
from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parent))
from pixel_kit import art, ball, colour, emboss, fill, ink, lay, lit, oval, page, replaced  # noqa: E402

OUT = Path(__file__).resolve().parents[1] / 'static/assets/sprites/lootKnight/fx'
W, H = 544, 300
CX, CY = W // 2, H // 2

CHAIN = '''
..KKKKK..
.KSEEeDK.
.KEK.KDK.
.KEK.KDK.
.KEK.KDK.
.KEK.KDK.
.KEKKKDK.
.KDDSDdK.
..KKSKK..
...KEK...
...KEK...
...KeK...
...KeK...
...KDK...
...KDK...
..KKDKK..
'''


def planks():
    a = page(W, H)
    rng = np.random.default_rng(5)
    y, x = np.mgrid[:H, :W]
    wide, edges = 34, list(range(0, W + 1, 34))
    for i, left in enumerate(edges[:-1]):
        here = (x >= left) & (x < left + wide)
        tone = rng.uniform(-0.05, 0.06)
        # long grain, a little wavy, drawn out along the board
        run = np.cumsum(rng.normal(0, 0.35, H))
        run -= np.linspace(run[0], run[-1], H)
        grain = -0.3 * (np.sin((x - left + run[y] * 1.4) * 0.72 + np.sin(y * 0.021 + i * 2) * 1.6) > 0.93)
        for _ in range(2):
            ky, kx = rng.integers(20, H - 20), left + rng.integers(9, wide - 9)
            d = np.hypot((x - kx) * 1.6, (y - ky) * 0.55)
            grain = np.where(d < 9, -0.3 * ((d % 3.4) < 1), grain)
        light = 0.5 + tone + grain - 0.16 * ((x - left) > wide - 7) + 0.1 * ((x - left) < 3)
        lit(a, here, light, 'ppwwW')
        fill(a, here & ((x - left) == wide - 1), 'K')
        fill(a, here & ((x - left) == wide - 2), 'p')
        fill(a, here & ((x - left) == 0), 'W')
    return a


def band(a, top, tall):
    y, x = np.mgrid[:H, :W]
    fill(a, (y >= top + tall) & (y < top + tall + 5), 'K')
    strap = (y >= top) & (y < top + tall)
    emboss(a, strap, 'iron', 1)
    fill(a, (y == top - 1) | (y == top + tall), 'K')
    inner = (y >= top + 4) & (y < top + tall - 4)
    fill(a, inner, 'k')
    fill(a, y == top + 4, 'K')
    for cx in range(17, W, 34):
        rivet(a, cx, top + tall // 2, 5)


def rivet(a, cx, cy, r):
    fill(a, oval((H, W), cx + 1, cy + 2, r + 1.5), 'K')
    fill(a, oval((H, W), cx, cy, r + 1), 'K')
    ball(a, cx, cy, r, 'dDeES', 'I')


def gate():
    a = planks()
    for top in (22, 126, 250):
        band(a, top, 26)
    y, x = np.mgrid[:H, :W]
    # the two closing stiles: gilt edges either side of the seam
    for side in (-1, 1):
        stile = (x >= CX - 11) & (x < CX) if side < 0 else (x >= CX) & (x < CX + 11)
        fill(a, (x == CX - 12) | (x == CX + 11), 'K')
        emboss(a, stile, 'iron', 2)
        for cy in range(9, H, 22):
            rivet(a, CX + side * 6, cy, 2.5)
    # the lock: a gilt wheel over both leaves, a stone at each quarter, the keyhole in the middle
    shape = (H, W)
    fill(a, oval(shape, CX + 2, CY + 5, 62), 'K')
    fill(a, oval(shape, CX, CY, 60), 'K')
    ring = oval(shape, CX, CY, 58) & ~oval(shape, CX, CY, 43)
    nx, ny = (x - CX) / 58, (y - CY) / 58
    lit(a, ring, np.clip(0.5 - 0.36 * nx - 0.46 * ny, 0, 0.99), 'wWgGI', 0.25)
    fill(a, oval(shape, CX, CY, 44.5) & ~oval(shape, CX, CY, 43), 'w')
    fill(a, oval(shape, CX, CY, 43), 'K')
    lit(a, oval(shape, CX, CY, 41.5), np.clip(0.42 - 0.3 * nx - 0.5 * ny, 0, 0.99), 'kdDe', 0.3)
    for k in range(8):
        t = np.pi / 8 + k * np.pi / 4
        px, py = CX + 50.5 * np.cos(t), CY + 50.5 * np.sin(t)
        if k % 2:
            fill(a, oval(shape, px, py, 6), 'K')
            ball(a, px, py, 5, 'mMRO', 'I')
        else:
            fill(a, oval(shape, px, py, 4), 'w')
            ball(a, px, py, 3, 'WgGI')
    # a shield of steel with the keyhole
    shield = ((np.abs(x - CX + 0.5) < 23) & (y > CY - 26) & (y < CY + 4)) | (
        (y >= CY + 4) & (np.abs(x - CX + 0.5) < 23 * np.sqrt(np.clip(1 - ((y - CY - 4) / 27) ** 2, 0, 1))))
    inner = shield.copy()
    for _ in range(4):
        inner &= np.roll(inner, 1, 0) & np.roll(inner, -1, 0) & np.roll(inner, 1, 1) & np.roll(inner, -1, 1)
    rim = shield & ~inner
    fill(a, np.roll(shield, 3, 0) & ~shield, 'K')
    fill(a, (np.roll(shield, 1, 1) | np.roll(shield, -1, 1) | np.roll(shield, 1, 0) | np.roll(shield, -1, 0)) & ~shield, 'K')
    lit(a, rim, np.clip(0.55 - 0.5 * nx * 2 - 0.5 * ny * 2, 0, 0.99), 'wWgGI')
    lit(a, inner & (x < CX), np.clip(0.55 - ny * 0.9, 0, 0.99), 'mMRO', 0.2)
    lit(a, inner & (x >= CX), np.clip(0.5 - ny * 0.9, 0, 0.99), 'bBsS', 0.2)
    hole = oval(shape, CX, CY - 6, 6.5) | ((y >= CY - 4) & (y < CY + 14) & (np.abs(x - CX + 0.5) < 2.5 + (y - CY + 4) * 0.16))
    around = hole.copy()
    for _ in range(2):
        around |= np.roll(around, 1, 0) | np.roll(around, -1, 0) | np.roll(around, 1, 1) | np.roll(around, -1, 1)
    fill(a, around, 'g')
    fill(a, around & ~np.roll(around, 1, 0), 'I')
    fill(a, hole, 'K')
    # a ring to pull on each leaf
    for side in (-1, 1):
        rx = CX + side * 128
        rivet(a, rx, CY - 20, 9)
        outer, hollow = oval(shape, rx, CY + 5, 21, 23), oval(shape, rx, CY + 5, 14, 16)
        loop = outer & ~hollow
        fill(a, np.roll(loop, 4, 0) & ~loop, 'K')
        fill(a, (np.roll(loop, 1, 0) | np.roll(loop, -1, 0) | np.roll(loop, 1, 1) | np.roll(loop, -1, 1)) & ~loop, 'K')
        lit(a, loop, np.clip(0.5 - 0.022 * (x - rx) - 0.024 * (y - CY - 5), 0, 0.99), 'dDeES')
        ball(a, rx, CY - 20, 7, 'dDeES', 'I')
    # the shade of the vault falls on its head and its foot
    return a


def main():
    a = gate()
    if len(sys.argv) > 1:
        im = Image.fromarray(a).resize((W * 3, H * 3), 0)
        link = Image.fromarray(art(CHAIN)).resize((54, 96), 0)
        for i in range(3):
            im.alpha_composite(link, (10, 20 + i * 96))
        im.convert('RGB').save(sys.argv[1])
        return
    half = W // 2
    sheet = np.zeros((2 * H + 2, half + 14, 4), np.uint8)
    sheet[:H, :half] = a[:, :half]
    sheet[H + 2:, :half] = a[:, half:]
    sheet[:16, half + 2:half + 11] = art(CHAIN)
    cut = {'lkGateL': (0, 0, half, H), 'lkGateR': (0, H + 2, half, H), 'lkChain': (half + 2, 0, 9, 16)}
    frames = {name: {'frame': dict(zip('xywh', box)), 'rotated': False, 'trimmed': False, 'spriteSourceSize': {'x': 0, 'y': 0, 'w': box[2], 'h': box[3]}, 'sourceSize': {'w': box[2], 'h': box[3]}} for name, box in cut.items()}
    replaced(OUT / 'stage.webp', lambda p: Image.fromarray(sheet).save(p, 'WEBP', lossless=True, quality=100, method=6, exact=True))
    replaced(OUT / 'stage.json', lambda p: p.write_text(json.dumps({'frames': frames, 'meta': {'image': 'stage.webp', 'size': {'w': sheet.shape[1], 'h': sheet.shape[0]}, 'scale': '1', 'source': 'design/build_stage.py'}}), 'utf-8'))
    print((OUT / 'stage.webp').stat().st_size)


if __name__ == '__main__':
    main()
