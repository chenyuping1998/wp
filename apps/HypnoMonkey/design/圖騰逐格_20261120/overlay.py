# -*- coding: utf-8 -*-
"""review sheet: shipped | registered drawing 1 (raw) | softened | onion (shipped red, drawing1 cyan) at full and at reel size"""
import sys, os, numpy as np, cv2
from PIL import Image
sys.path.insert(0, '/Users/stone/stake-engine/wp/.claude/skills/game-reskin/scripts')
from symbol_frames import over, bbox
HERE = os.path.dirname(os.path.abspath(__file__))
code = sys.argv[1]; n = int(sys.argv[2]) if len(sys.argv) > 2 else 1
z = np.load(f'{HERE}/work/final_{code}.npz'); f = z     # post-fit registered drawings (r1..r8) and the softened ones (s1..s7)
o = z['orig']; r = z[f'r{n}']; s = f[f's{n}'] if f's{n}' in f.files else r
x0, y0, x1, y1 = bbox((o[..., 3] > 10) | (r[..., 3] > 10)); p = 20
crop = lambda a: a[max(0, y0 - p):y1 + p, max(0, x0 - p):x1 + p]
def on(a, c=(200, 195, 220)):
    b = np.zeros_like(a); b[..., :3] = c; b[..., 3] = 255; return over(a, b)[..., :3]
on_ = np.zeros(o.shape[:2] + (3,), np.uint8) + 255
on_[..., 1] -= (o[..., 3] // 2); on_[..., 2] -= (o[..., 3] // 2)
on_[..., 0] -= (r[..., 3] // 2)
tiles = [on(crop(o)), on(crop(r)), on(crop(s)), crop(on_)]
row = np.hstack(tiles)
h = row.shape[0]; small = [cv2.resize(cv2.resize(t, (int(t.shape[1] * 120 / 768), int(t.shape[0] * 120 / 768)), interpolation=cv2.INTER_AREA), (t.shape[1], t.shape[0]), interpolation=cv2.INTER_NEAREST) for t in tiles[:3]]
out = np.vstack([row, np.hstack(small + [tiles[3]])])
Image.fromarray(out).resize((out.shape[1] // 2, out.shape[0] // 2)).save(f'{HERE}/work/overlay_{code}_{n}.jpg', quality=88)
