# -*- coding: utf-8 -*-
"""Swing Monkey: the composed frame acts (D:/AI-work/temp/swing/symbol_work/final_<SYM>.npz, process_symbols.py) -> game atlases.

    python export_symbol_frames.py            about a minute (the seven symbols run four at a time)

Geometry. process_symbols.py works on symbol_frames' canvas: the shipped 512 px art resized into 2 x 384 px at an offset of
2 x MARGIN. Halving the canvas gives "384 space": the art square is [0, 384), its centre 192. Each symbol's six drawings
(2..7; 1 and 8 are the shipped sprite) share one rectangle there, the union of their alpha and the art square plus PAD,
and are packed in a 3 x 2 grid. The game draws a cell at the resting sprite's scale (display px / 384) with the
rectangle's offset from the art centre (src/game/symbolFrameAct.ts reads symbolFrames.json).

For P the prize value is printed on the ball, so each drawing also reports where the ball is: centre and size of its
largest opaque part relative to the resting ball's, as SackBadge's PointFrame in the 256 mesh canvas (which spans the 512 art).

Between two drawings (2026-12-26). For every neighbouring pair (1-2 .. 7-8) the JSON carries two GRID x GRID meshes of
offsets, `f` on the first drawing (where its paint stands in the second) and `b` on the second (where its paint stood in
the first), in 384 space px, rows first, x then y. The resting drawing's mesh covers the art square, a cell's mesh the
whole cell. src/game/symbolFrameAct.ts moves the meshes, so the eight drawings play at the screen's full frame rate
(inbetween.py explains the method).

Checks printed per symbol: alpha on the atlas cell borders (must be 0), the smallest triangle of the moved meshes half way
(must stay above 0, below it a mesh folds) and the size.
"""
import os, sys, json
from concurrent.futures import ProcessPoolExecutor
os.environ.setdefault('OMP_NUM_THREADS', '1'); os.environ.setdefault('OPENBLAS_NUM_THREADS', '1')
import numpy as np
from PIL import Image
from scipy import ndimage as ndi

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from inbetween import register
GRID = 10
APP = os.path.abspath(os.path.join(HERE, '../..'))
WORK = 'D:/AI-work/temp/swing/symbol_work'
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


def export(code):
    """one symbol: its atlas on disk, its JSON entry and a line for the console"""
    import cv2; cv2.setNumThreads(1)
    z = np.load(os.path.join(WORK, f'final_{code}.npz'))
    frames = [half(z[f'f{n}']) for n in range(2, 8)]
    orig = half(z['orig'])
    off = (orig.shape[0] - GAME) // 2           # art square origin in 384 space (process_symbols.py MARGINS differ per symbol)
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
    # `foot`: the still's lowest ink below the art's centre: what a squash or a lean turns about
    foot = int(np.where((orig[..., 3] > 128).any(1))[0].max() + 1 - off - GAME / 2)
    entry = {'x': int(x0 - off - GAME / 2), 'y': int(y0 - off - GAME / 2), 'w': int(w), 'h': int(h), 'foot': foot}
    if code == 'P':
        rx, ry, rw, rh = ball(orig)
        badge = []
        for f in frames:
            cx, cy, bw, bh = ball(f)
            badge.append({'x': round(float(128 + (cx - rx) * 256 / GAME), 2), 'y': round(float(128 + (cy - ry) * 256 / GAME), 2),
                          'rot': 0, 'sx': round(float(bw / rw), 3), 'sy': round(float(bh / rh), 3)})
        entry['badge'] = badge
    # the moves between neighbours
    seq = [f[y0:y1, x0:x1] for f in [orig, *frames, orig]]
    square, cell = (off - x0, off - y0, off - x0 + GAME, off - y0 + GAME), (0, 0, w, h)
    boxes = [square] + [cell] * 6 + [square]
    moves, least = [], 9.0
    for i in range(7):
        pair = {}
        for k, (m, n) in (('f', (i, i + 1)), ('b', (i + 1, i))):
            u, area, _ = register(seq[m], seq[n], boxes[m], GRID)
            least = min(least, area)
            pair[k] = u.round().astype(int).reshape(-1).tolist()
        moves.append(pair)
    entry['moves'] = moves
    line = f"{code} {sheet.width}x{sheet.height} {os.path.getsize(path) // 1024}KB edge alpha {edge} least triangle {least:.2f}"
    return code, entry, line, os.path.getsize(path)


if __name__ == '__main__':
    os.makedirs(OUT, exist_ok=True)
    only = [a.upper() for a in sys.argv[1:]]
    manifest = {'space': GAME, 'cols': COLS, 'grid': GRID, 'symbols': {}}
    if only: manifest['symbols'] = json.load(open(JSON_OUT))['symbols']
    total = 0
    with ProcessPoolExecutor(4) as pool:
        for code, entry, line, size in pool.map(export, only or CODES):
            manifest['symbols'][code] = entry; total += size
            print(line, flush=True)
    json.dump(manifest, open(JSON_OUT, 'w'), separators=(',', ':'))
    print('total', total // 1024, 'KB ->', OUT, '+', os.path.getsize(JSON_OUT) // 1024, 'KB json')
