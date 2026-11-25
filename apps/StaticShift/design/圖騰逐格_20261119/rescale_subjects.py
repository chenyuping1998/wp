# -*- coding: utf-8 -*-
"""The generator drew some busts larger inside the card than the approved card has them (the cards were registered by
their frame, so the frame fits and the person does not): the act would jump in size at its first and last drawing.
Scale the picture field of drawings 2-7 back down about the bottom-centre of the window (the bust is cut by the bottom
frame line, so that edge must not move) and let the resting card show through in the thin band the shrink uncovers.

SCALE is drawing/rest, measured on head width against the resting subject (work/export/landmarks.json and by eye on
work/rescale_check_<SYM>.jpg). Rewrites work/final_<SYM>.npz in place (the unscaled one is kept as final_<SYM>.unscaled.npz).

    /Applications/anaconda3/bin/python3 rescale_subjects.py
"""
import os, sys, shutil
import numpy as np, cv2
from PIL import Image
sys.path.insert(0, '/Users/stone/stake-engine/wp/.claude/skills/game-reskin/scripts')
from symbol_frames import warp, lerp
HERE = os.path.dirname(os.path.abspath(__file__)); W = os.path.join(HERE, 'work')
L, T, R, B = 0.0518, 0.0526, 0.9482, 0.9474
SCALE = {'H2': 1.074, 'H4': 1.094, 'W': 1.044, 'H3': 1.0, 'H1': 1.0}
for code, s in SCALE.items():
    p = os.path.join(W, f'final_{code}.npz'); keep = os.path.join(W, f'final_{code}.unscaled.npz')
    if not os.path.exists(keep): shutil.copy(p, keep)
    d = np.load(keep); orig = d['orig']; S = orig.shape[0]
    out = {'orig': orig}
    ax, ay = S / 2, B * S                                    # bottom-centre of the window
    k = 1 / s
    M = np.array([[k, 0, ax - k * ax], [0, k, ay - k * ay]], np.float32)
    # where the shrunken field still has the drawing; outside it (a thin band at the top and sides) the rest shows
    x0, y0, x1, y1 = L * S, T * S, R * S, B * S
    inner = np.zeros((S, S), np.float32)
    ix0, iy0, ix1 = int(np.ceil(ax + k * (x0 - ax))) + 3, int(np.ceil(ay + k * (y0 - ay))) + 3, int(np.floor(ax + k * (x1 - ax))) - 3
    inner[iy0:int(y1) + 8, ix0:ix1] = 1
    wgt = cv2.GaussianBlur(inner, (0, 0), 2.5)
    # What shows in the band the shrink uncovers: the flat ground at the top and upper sides (the resting head must NOT
    # show there: it would be a sliver of hair above the drawing), and the resting shoulders in the lower corners, where
    # the bust runs out of the field and the drawings keep them still.
    f0 = orig[int(y0) + 8:int(y0) + 28, int(x0) + 8:int(x0) + 28, :3].reshape(-1, 3)
    under = orig.copy(); under[int(y0):int(y1), int(x0):int(x1), :3] = np.median(f0, 0).astype(np.uint8)
    low = int(y0 + 0.62 * (y1 - y0)); under[low:int(y1)] = orig[low:int(y1)]
    for n in range(2, 8):
        f = d[f'f{n}']
        out[f'f{n}'] = f if abs(s - 1) < 0.004 else lerp(warp(f, M, (S, S)), under, wgt)
    np.savez_compressed(p, **out)
    # check sheet: rest | 2 | 7 with guide lines at the rest's head top and widest hair/head columns
    tiles = [orig, out['f2'], out['f7'], d['f2'], d['f7']]
    row = np.hstack([t[..., :3] for t in tiles]).copy()
    for i in range(5):
        cv2.line(row, (i * S, int(0.18 * S)), ((i + 1) * S, int(0.18 * S)), (255, 255, 255), 1)
    Image.fromarray(row).resize((row.shape[1] // 2, row.shape[0] // 2), Image.LANCZOS).save(os.path.join(W, f'rescale_check_{code}.jpg'), quality=88)
    print(code, 'scale', s)
