"""Board heroes walking off the board (animation brief §3-2 走出盤面): 12 drawings that dissolve the walk's
step drawings into the hero's colour by a 4x4 ordered dither, a bright rim on the pixels about to go, and embers
lifting off — 12-11. Writes board/<hero>_exit.webp/.json beside the walk sheet (same canvas, same anchor)."""
import json
from pathlib import Path

import numpy as np
from PIL import Image

APP = Path(__file__).resolve().parents[1]
BOARD = APP / 'static/assets/sprites/heroSquad/board'
BAYER = np.array([[0, 8, 2, 10], [12, 4, 14, 6], [3, 11, 1, 9], [15, 7, 13, 5]]) / 16.0
# rim / ember colours from palette_herosquad.json
RIM = {'knight': ((242, 194, 90), (252, 244, 230)), 'archer': ((180, 228, 84), (252, 244, 230)), 'mage': ((255, 160, 58), (252, 244, 230))}
N = 12

for hero in ('knight', 'archer', 'mage'):
    meta = json.loads((BOARD / f'{hero}_walk.json').read_text(encoding='utf-8'))
    sheet = Image.open(BOARD / meta['meta']['image']).convert('RGBA')
    walk = [sheet.crop((f['frame']['x'], f['frame']['y'], f['frame']['x'] + 64, f['frame']['y'] + 64)) for f in meta['frames'].values()]
    rng = np.random.default_rng(len(hero))
    noise = rng.random((64, 64)) * 0.35
    tile = np.tile(BAYER, (16, 16))
    # the dissolve runs from the head down a little faster than from the feet: rows weigh in
    rows = np.linspace(0.0, 0.25, 64)[:, None]
    order = (tile * 0.55 + noise + rows) / 1.15
    embers = []
    out = Image.new('RGBA', (N * 66, 66))
    frames = {}
    rim, hot = RIM[hero]
    for i in range(N):
        src = np.asarray(walk[(i * 2) % len(walk)]).copy()
        t = (i + 1) / N
        alive = src[..., 3] > 0
        gone = order < t
        edge = (order < t + 0.045) & ~gone & alive
        img = src.copy()
        img[gone] = 0
        img[edge, :3] = rim
        # embers: pixels that just went drift up 1–3 px a drawing
        just = alive & gone & (order >= t - 1 / N)
        ys, xs = np.nonzero(just)
        for y, x in list(zip(ys, xs))[:: 3]:
            embers.append([float(x), float(y), rng.uniform(1, 3), i])
        for e in embers:
            age = i - e[3]
            if age < 0 or age > 4:
                continue
            ey, ex = int(e[1] - e[2] * age), int(e[0] + (age % 2))
            if 0 <= ey < 64 and 0 <= ex < 64:
                img[ey, ex] = (*(hot if age < 2 else rim), 255)
        frame = Image.fromarray(img, 'RGBA')
        if not frame.getchannel('A').getbbox():
            frame.putpixel((32, 30), (*rim, 255))
        out.alpha_composite(frame, (i * 66, 0))
        frames[f'{hero}_exit_{i:02d}'] = {'frame': {'x': i * 66, 'y': 0, 'w': 64, 'h': 64}, 'rotated': False, 'trimmed': False,
                                          'spriteSourceSize': {'x': 0, 'y': 0, 'w': 64, 'h': 64}, 'sourceSize': {'w': 64, 'h': 64},
                                          'anchor': {'x': 0.5, 'y': 0.90625}}
    out.save(BOARD / f'{hero}_exit.webp', lossless=True)
    (BOARD / f'{hero}_exit.json').write_text(json.dumps({'frames': frames, 'animations': {f'{hero}_exit': list(frames)},
        'meta': {'image': f'{hero}_exit.webp', 'size': {'w': out.width, 'h': out.height}, 'scale': '1', 'artFactor': 1,
                 'source': 'design/build_hero_exit.py (from the walk drawings)'}}, separators=(',', ':')), encoding='utf-8')
    print(hero, N)
