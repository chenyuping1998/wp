# -*- coding: utf-8 -*-
"""Swing Monkey: how the bandleader gets from one of his drawings to another (2026-12-26).

    python export_cast_moves.py            about a minute, four pairs at a time
    python export_cast_moves.py review     also writes D:/AI-work/temp/swing/cast_moves_*.png

His acts (src/game/castActs.ts) are scores over the twenty cels of the two hand-drawn reactions plus the rendered rest pose.
PAIRS are the steps those scores take. For each one a GRID x GRID mesh over the figure's box says where the paint of the
first drawing stands in the second, and the other way round (inbetween.py), in rig units.

A hand that crosses the whole body between two drawings is further than a mesh can carry it, so the pair also names the
gloves' travel: HANDS holds, per drawing, where his two gloves are (the one on the board's side first; measured on the
cels), and CastDrawn.svelte sweeps a short brush arc between the two over the frames in which the drawing changes.

Out: src/game/castMoves.json
"""
import os, sys, json
from concurrent.futures import ProcessPoolExecutor
os.environ.setdefault('OMP_NUM_THREADS', '1'); os.environ.setdefault('OPENBLAS_NUM_THREADS', '1')
import numpy as np
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
from inbetween import register, grid_points, warp_mesh, premul
APP = os.path.abspath(os.path.join(HERE, '../..'))
OUT = os.path.join(APP, 'src/game/castMoves.json')
D = json.load(open(os.path.join(APP, 'src/game/castDrawnData.json')))
GRID = 13
K = 0.5                                  # working px per rig unit
X0, Y0, X1, Y1 = -560, -1150, 480, 40    # the box every drawing's mesh covers, rig units
CLIP = {'c': 'cheer', 'f': 'jazzFinale'}

HANDS = {'rest': [-180, -286, 164, -282], 'c2': [-189, -663, 105, -672], 'c3': [-203, -578, 90, -587], 'c4': [-212, -879, 186, -882],
         'c5': [-123, -793, 178, -791], 'c6': [-180, -842, 196, -837], 'c7': [-150, -768, 138, -761], 'c8': [-202, -417, 144, -602],
         'c9': [-51, -844, 168, -581], 'c10': [-51, -797, 121, -537], 'c11': [-194, -351, 120, -296], 'f2': [-229, -492, 111, -278],
         'f3': [-261, -563, 230, -393], 'f4': [-271, -476, 223, -603], 'f5': [-177, -388, 226, -730], 'f6': [-217, -550, 254, -369],
         'f7': [-216, -670, 217, -584], 'f8': [-217, -668, 241, -443], 'f9': [-99, -505, 278, -452], 'f10': [-25, -371, 283, -491],
         'f11': [-133, -782, 212, -296]}

SEQUENCES = [
    'rest c2 c3 c4 c5 c6 c7 c8 c9 c10 c11 rest',        # cheer
    'c7 c3', 'c4 c6',                                         # and once more
    'rest f2 f3 f4 f5 f6 f7 f8 f9 f10 f11 rest',        # the finale
    'f2 f10', 'f3 f7',                                  # the bow, and the catch's ta-da
    'c11 c9', 'rest c9', 'c8 c11',
]
PAIRS = list(dict.fromkeys(tuple(sorted(p, key=lambda n: (n != 'rest', n[0], int(n[1:] or 0) if n != 'rest' else 0)))
                           for s in SEQUENCES for p in zip(s.split(), s.split()[1:])))


def put(img, x, y, sc):
    """an image (px -> rig units by sc, its top left at x, y) on the working canvas"""
    import cv2
    W, H = int((X1 - X0) * K), int((Y1 - Y0) * K)
    M = np.array([[sc * K, 0, (x - X0) * K], [0, sc * K, (y - Y0) * K]], np.float32)
    o = cv2.warpAffine(premul(img), M, (W, H), flags=cv2.INTER_AREA); a = o[..., 3:4]
    return (np.concatenate([np.where(a > 0, o[..., :3] / np.maximum(a, 1e-6), 0), a], 2) * 255).round().clip(0, 255).astype(np.uint8)


def drawing(name):
    folder = os.path.join(APP, 'static/assets/sprites/castDrawn')
    if name == 'rest':
        r = D['rest']; return put(np.array(Image.open(os.path.join(folder, 'rest.webp')).convert('RGBA')), r['x'], r['y'], r['scale'])
    c = D['clips'][CLIP[name[0]]]; i = int(name[1:]) - 2
    x, y = (i % c['cols']) * c['w'], (i // c['cols']) * c['h']
    at = Image.open(os.path.join(folder, CLIP[name[0]] + '.webp')).convert('RGBA').crop((x, y, x + c['w'], y + c['h']))
    return put(np.array(at), c['x'], c['y'], c['scale'])


def pair(p):
    import cv2; cv2.setNumThreads(1)
    a, b = p; A, B = drawing(a), drawing(b); H, W = A.shape[:2]; box = (0, 0, W, H)
    f, ff, lf = register(A, B, box, GRID); g, fg, lg = register(B, A, box, GRID)
    line = f'{a:>4} {b:<4} least triangle {min(ff, fg):.2f}  stiffness {lf:.1f} {lg:.1f}  furthest {np.abs(np.concatenate([f, g])).max() / K:.0f}'
    strip = None
    if 'review' in sys.argv:
        grid = grid_points(box, GRID)
        t = [A] + [warp_mesh(A, grid, grid + k * f, GRID, (H, W)) for k in (.25, .5)] + [warp_mesh(B, grid, grid + k * g, GRID, (H, W)) for k in (.5, .25)] + [B]
        on = lambda t: (t[..., :3] * (t[..., 3:] / 255.) + np.array((60, 30, 45)) * (1 - t[..., 3:] / 255.)).round().astype(np.uint8)
        strip = np.hstack([on(x) for x in t])
    return f'{a}>{b}', (f / K).round().astype(int).reshape(-1).tolist(), f'{b}>{a}', (g / K).round().astype(int).reshape(-1).tolist(), line, strip


if __name__ == '__main__':
    out = {'grid': GRID, 'box': [X0, Y0, X1, Y1], 'hands': HANDS, 'moves': {}}; strips = []
    with ProcessPoolExecutor(4) as pool:
        for ab, f, ba, g, line, strip in pool.map(pair, PAIRS):
            out['moves'][ab] = f; out['moves'][ba] = g; print(line, flush=True)
            if strip is not None: strips.append(strip)
    json.dump(out, open(OUT, 'w'), separators=(',', ':'))
    print(len(PAIRS), 'pairs', os.path.getsize(OUT) // 1024, 'KB ->', OUT)
    for k in range(0, len(strips), 7):
        im = np.vstack(strips[k:k + 7]); Image.fromarray(im).resize((im.shape[1] // 2, im.shape[0] // 2), Image.LANCZOS).save(f'D:/AI-work/temp/swing/cast_moves_{k // 7}.png')
