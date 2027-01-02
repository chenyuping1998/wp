"""What the side figures stir up, drawn on their own dot grid: dust, thrown-up flagstones, struck
sparks. 12-26: the library renders they replace were scaled to 0.5-0.65 of the figure's dot, so that one picture had
three sizes of pixel in it (Stake: "low quality asset"), and the slam drew a thin yellow ring.

    python -X utf8 design/build_cast_dust.py [preview.png]

24 drawings a second (PixelFigure.svelte FX_FRAME_MS); the anchor is the point between the boots (clang: the
shield).
"""
import json
import sys
from pathlib import Path

import numpy as np
from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parent))
from pixel_kit import colour, page, replaced  # noqa: E402

OUT = Path(__file__).resolve().parents[1] / 'static/assets/sprites/lootKnight/fx/cast'


def blob(a, circles, tones):
    """circles (x, y, r) as one cloud, lit from the upper left"""
    h, w = a.shape[:2]
    y, x = np.mgrid[:h, :w]
    body = np.zeros((h, w), bool)
    light = np.zeros((h, w), bool)
    dark = np.zeros((h, w), bool)
    for cx, cy, r in circles:
        if r < 0.5:
            continue
        m = (x - cx) ** 2 + (y - cy) ** 2 <= r * r
        body |= m
        # what lies over an earlier puff covers its shading
        light[m] = dark[m] = False
        light |= m & ((x - cx + r * 0.35) ** 2 + (y - cy + r * 0.45) ** 2 <= (r * 0.62) ** 2)
        dark |= m & ((x - cx + r * 0.3) ** 2 + (y - cy + r * 0.5) ** 2 > (r * 1.12) ** 2)
    a[body] = colour(tones[1])
    a[body & light] = colour(tones[2])
    a[body & dark] = colour(tones[0])
    return a


def chip(a, x, y, size, turn):
    """a splinter of flagstone: a lit top, a dark side, turning as it flies"""
    x, y = int(round(x)), int(round(y))
    w, h = (size, max(1, size - 1)) if turn % 2 else (max(1, size - 1), size)
    H, W = a.shape[:2]
    for j in range(h + 2):
        for i in range(w + 2):
            px, py = x + i - 1, y + j - 1
            if 0 <= px < W and 0 <= py < H:
                edge = i in (0, w + 1) or j in (0, h + 1)
                if edge and i in (0, w + 1) and j in (0, h + 1):
                    continue
                a[py, px] = colour('K' if edge else 'E' if j == 1 else 'D')


def dust(w, h, n, puffs, chips, seed, tones='eEr'):
    rng = np.random.default_rng(seed)
    cx, floor = w // 2, h - 4
    made = []
    for side, reach, rise, size, start, life in puffs:
        for k in range(3):
            made.append((side, reach * (0.55 + 0.45 * rng.random()), rise * (0.5 + 0.7 * rng.random()), size * (0.65 + 0.35 * rng.random()), start + k * 0.8, life))
    flying = [(rng.uniform(-1, 1), rng.uniform(0.55, 1), int(rng.integers(2, 5)), int(rng.integers(0, 9))) for _ in range(chips)]
    out = []
    for f in range(n):
        a = page(w, h)
        cloud = []
        for side, reach, rise, size, start, life in made:
            t = (f - start) / life
            if 0 <= t < 1:
                go = 1 - (1 - t) ** 3
                r = size * min(1, 0.45 + 2.6 * t) * (1 - max(0, t - 0.35) / 0.65) ** 0.8
                cloud.append((cx + side * (9 + reach * go), floor - rise * t ** 0.8 - r * 0.5, r))
        blob(a, sorted(cloud, key=lambda c: c[1]), tones)
        a[floor + 2:] = 0
        for vx, vy, size, spin in flying:
            t = f / (n * 0.62)
            if f and t < 1:
                x, y = cx + vx * (w * 0.46) * t + np.sign(vx) * 8, floor - 2 - (h * 1.5 * vy) * t * (1 - t) * 1.35
                if y < floor:
                    chip(a, x, y, size, spin + f // 2)
        out.append(a)
    return out, (cx / w, (floor + 1) / h)


def sparks(w, h, n, rays, seed):
    """iron on iron: short thick strokes that leave the point of contact and shorten as they cool"""
    rng = np.random.default_rng(seed)
    cx, cy = w / 2, h / 2
    shot = [(a0 + rng.uniform(-0.16, 0.16), rng.uniform(0.6, 1), rng.integers(0, 2)) for a0 in np.linspace(0, 2 * np.pi, rays, endpoint=False)]
    out = []
    for f in range(n):
        a = page(w, h)
        t = f / n
        for ang, far, late in shot:
            head = (w * 0.47) * far * (1 - (1 - min(1, t * 1.25)) ** 2.4)
            tail = head - (w * 0.2) * far * (1 - t) ** 1.2
            drop = 9 * t * t
            tone = 'I' if t < 0.2 else 'G' if t < 0.42 else 'O' if t < 0.7 else 'M'
            for s in np.arange(max(2, tail), head, 0.5):
                x, y = int(round(cx + np.cos(ang) * s)), int(round(cy + np.sin(ang) * s * 0.85 + drop))
                wide = 2 if t < 0.35 and s < head - 2 else 1
                a[max(0, y):max(0, y + wide), max(0, x):max(0, x + wide)] = colour(tone)
        out.append(a)
    return out, (0.5, 0.5)


def main():
    both = lambda *p: [(side, *q) for q in p for side in (-1, 1)]
    sheets = {
        'cast_landing': dust(118, 26, 13, both((26, 5, 5, 0, 10), (40, 3, 4, 1, 10), (12, 8, 4, 1, 9)), 0, 3),
        'cast_slam': dust(176, 60, 20, both((30, 12, 9, 0, 15), (54, 7, 8, 1, 15), (74, 4, 5, 2, 13), (12, 18, 7, 2, 14)), 11, 8),
        'cast_clang': sparks(46, 46, 9, 11, 5),
    }
    if len(sys.argv) > 1:
        w = max(len(c) * c[0].shape[1] for c, _ in sheets.values())
        im = Image.new('RGBA', (min(w, 1900), 800), (44, 49, 72, 255))
        y = 0
        for cels, _ in sheets.values():
            ch, cw = cels[0].shape[:2]
            per = 1900 // cw
            for i, c in enumerate(cels):
                p = Image.fromarray(c)
                im.alpha_composite(p, (i % per * cw, y + i // per * ch))
            y += -(-len(cels) // per) * ch + 6
        im.crop((0, 0, im.width, y)).resize((im.width, y), 0).save(sys.argv[1])
        return
    for name, (cels, anchor) in sheets.items():
        cels = [c for c in cels if c[..., 3].any()]  # (a blank first drawing only made the hit late)
        h, w = cels[0].shape[:2]
        per = max(1, 1100 // (w + 2))
        sheet = Image.new('RGBA', (min(per, len(cels)) * (w + 2), -(-len(cels) // per) * (h + 2)))
        frames = {}
        for i, c in enumerate(cels):
            x, y = i % per * (w + 2), i // per * (h + 2)
            sheet.paste(Image.fromarray(c), (x, y))
            frames[f'{name}_{i:02d}'] = {
                'frame': {'x': x, 'y': y, 'w': w, 'h': h}, 'rotated': False, 'trimmed': False, 'spriteSourceSize': {'x': 0, 'y': 0, 'w': w, 'h': h},
                'sourceSize': {'w': w, 'h': h}, 'anchor': {'x': round(anchor[0], 5), 'y': round(anchor[1], 5)}}
        meta = {'frames': frames, 'animations': {name: list(frames)}, 'meta': {'image': f'{name}.webp', 'size': {'w': sheet.width, 'h': sheet.height}, 'scale': '1', 'fps': 24, 'source': 'design/build_cast_dust.py'}}
        replaced(OUT / f'{name}.webp', lambda p: sheet.save(p, 'WEBP', lossless=True, quality=100, method=6, exact=True))
        replaced(OUT / f'{name}.json', lambda p: p.write_text(json.dumps(meta), 'utf-8'))
        print(name, len(cels), sheet.size)


if __name__ == '__main__':
    main()
