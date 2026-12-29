"""reel_stops.py <film dir> x0,y0,x1,y1 [reels=5] — per reel: start (first motion) and stop (last motion) in ms from the
key press, from frame-to-frame differences inside each reel's column of the board box (film_spin.mjs frames)."""
import sys, os, json
import numpy as np
from PIL import Image
d = sys.argv[1]; x0, y0, x1, y1 = map(int, sys.argv[2].split(',')); n = int(sys.argv[3]) if len(sys.argv) > 3 else 5
fs = sorted(f for f in os.listdir(d) if f.startswith('f_'))
ts = [int(f[2:7]) for f in fs]
prev = None; motion = [[] for _ in range(n)]
w = (x1 - x0) / n
for f, t in zip(fs, ts):
    a = np.asarray(Image.open(os.path.join(d, f)).convert('L'), dtype=np.float32)
    if prev is not None:
        for r in range(n):
            xa, xb = int(x0 + r * w + 6), int(x0 + (r + 1) * w - 6)
            m = float(np.abs(a[y0:y1, xa:xb] - prev[y0:y1, xa:xb]).mean())
            motion[r].append((t, m))
    prev = a
for r in range(n):
    moving = [t for t, m in motion[r] if m > 4]
    print(f'reel {r + 1}: start {moving[0] if moving else None} ms, stop {moving[-1] if moving else None} ms')
