# -*- coding: utf-8 -*-
"""Swing Monkey: the composed frame acts (D:/stake-tmp/swingframes/work/final_<SYM>.npz, process_symbols.py) -> game atlases.

    python export_game_frames.py

Geometry. process_symbols.py works on symbol_frames' canvas: the shipped 512 px art resized into 2 x 384 px at an offset of
2 x MARGIN. Halving the canvas gives "384 space": the art square is [0, 384), its centre 192. Each symbol's six drawings
(2..7; 1 and 8 are the shipped sprite) share one rectangle there, the union of their alpha and the art square plus PAD,
and are packed in a 3 x 2 grid. The game draws a cell at the resting sprite's scale (display px / 384) with the
rectangle's offset from the art centre (src/game/symbolFrameAct.ts reads symbolFrames.json).

For P the prize value is printed on the ball, so each drawing also reports where the ball is: centre and size of its
largest opaque part relative to the resting ball's, as SackBadge's PointFrame in the 256 mesh canvas (which spans the 512 art).

Checks printed per symbol: alpha on the atlas cell borders (must be 0) and the size.
"""
import os, json
import numpy as np
from PIL import Image
from scipy import ndimage as ndi

HERE = os.path.dirname(os.path.abspath(__file__))
APP = os.path.abspath(os.path.join(HERE, '../..'))
WORK = 'D:/stake-tmp/swingframes/work'
OUT = os.path.join(APP, 'static/assets/sprites/symbolFrames')
JSON_OUT = os.path.join(APP, 'src/game/symbolFrames.json')
MARGIN = 160          # process_symbols.py
GAME = 384
PAD = 4
CODES = ['H1', 'H2', 'H3', 'H4', 'W', 'S', 'P']
COLS = 3
QUALITY = 88


def half(a):
    """premultiplied 2x reduction of an RGBA array (the canvas is 2x the 384 space)"""
    f = a.astype(np.float32); f[..., :3] *= f[..., 3:4] / 255
    h, w = f.shape[:2]; f = f[:h // 2 * 2, :w // 2 * 2].reshape(h // 2, 2, w // 2, 2, 4).mean((1, 3))
    a = f[..., 3:4]
    rgb = np.where(a > 0, f[..., :3] * 255 / np.maximum(a, 1e-6), 0)
    return np.concatenate([rgb, a], 2).round().clip(0, 255).astype(np.uint8)


def ball(a):
    # the record's cream centre label (the prize is printed there): bright, warm, opaque
    f = a.astype(int); r, g, b = f[..., 0], f[..., 1], f[..., 2]
    m = (a[..., 3] > 200) & (r > 170) & (g > 140) & (b > 90) & (r - b > 25)
    lab, k = ndi.label(m)
    if k > 1:
        sizes = ndi.sum(m, lab, range(1, k + 1)); m = lab == 1 + int(np.argmax(sizes))
    ys, xs = np.where(m)
    return (xs.min() + xs.max() + 1) / 2, (ys.min() + ys.max() + 1) / 2, xs.max() + 1 - xs.min(), ys.max() + 1 - ys.min()


os.makedirs(OUT, exist_ok=True)
manifest = {'space': GAME, 'cols': COLS, 'holds': [90, 80, 90, 140, 140, 90, 80, 90], 'symbols': {}}
pass
total = 0
for code in CODES:
    z = np.load(os.path.join(WORK, f'final_{code}.npz'))
    frames = [half(z[f'f{n}']) for n in range(2, 8)]
    orig = half(z['orig'])
    off = (orig.shape[0] - GAME) // 2           # art square origin in 384 space (process_symbols.py MARGIN may differ per symbol)
    S = frames[0].shape[0]
    vis = np.zeros((S, S), bool)
    for f in frames: vis |= f[..., 3] > 0
    ys, xs = np.where(vis)
    x0 = min(xs.min(), off) - PAD; y0 = min(ys.min(), off) - PAD
    x1 = max(xs.max() + 1, off + GAME) + PAD; y1 = max(ys.max() + 1, off + GAME) + PAD
    x0, y0 = max(0, x0 // 2 * 2), max(0, y0 // 2 * 2); x1, y1 = min(S, -(-x1 // 2) * 2), min(S, -(-y1 // 2) * 2)
    w, h = x1 - x0, y1 - y0
    rows = -(-len(frames) // COLS)
    sheet = Image.new('RGBA', (COLS * w, rows * h), (0, 0, 0, 0))
    edge = 0
    for i, f in enumerate(frames):
        c = f[y0:y1, x0:x1]
        edge = max(edge, int(c[[0, -1], :, 3].max()), int(c[:, [0, -1], 3].max()))
        sheet.paste(Image.fromarray(c, 'RGBA'), ((i % COLS) * w, (i // COLS) * h))
    path = os.path.join(OUT, f'{code.lower()}.webp')
    sheet.save(path, 'WEBP', quality=QUALITY, method=6, alpha_quality=90)
    size = os.path.getsize(path); total += size
    entry = {'x': int(x0 - off - GAME / 2), 'y': int(y0 - off - GAME / 2), 'w': int(w), 'h': int(h)}
    if code == 'P':
        rx, ry, rw, rh = ball(orig)
        badge = []
        for f in frames:
            cx, cy, bw, bh = ball(f)
            badge.append({'x': round(float(128 + (cx - rx) * 256 / GAME), 2), 'y': round(float(128 + (cy - ry) * 256 / GAME), 2),
                          'rot': 0, 'sx': round(float(bw / rw), 3), 'sy': round(float(bh / rh), 3)})
        entry['badge'] = badge
    manifest['symbols'][code] = entry
    if code == 'P': print('rest label centre (512 art):', [round(float(v * 512 / GAME), 1) for v in (rx - off, ry - off, rw, rh)])
    print(code, f'{sheet.width}x{sheet.height}', f'{size // 1024}KB', 'edge alpha', edge, json.dumps(entry.get('badge', '')))
json.dump(manifest, open(JSON_OUT, 'w'), indent=1)
print('total', total // 1024, 'KB ->', OUT)
