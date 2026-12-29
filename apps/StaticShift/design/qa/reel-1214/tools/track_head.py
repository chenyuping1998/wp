"""track_head.py <film dir> <ref ms> <x0,y0,x1,y1 head patch> [board x0,y0,x1,y1] [t0 t1] — per frame: head dx, dy
(template match vs the patch at ref ms, +-90 px) and board motion (mean abs diff vs previous frame). Prints CSV."""
import sys, os, json, cv2, numpy as np
d = sys.argv[1]; ref = int(sys.argv[2]); x0, y0, x1, y1 = map(int, sys.argv[3].split(','))
bx = tuple(map(int, sys.argv[4].split(','))) if len(sys.argv) > 4 else (264, 104, 704, 432)
t0, t1 = (int(sys.argv[5]), int(sys.argv[6])) if len(sys.argv) > 6 else (0, 10**9)
idx = sorted(json.load(open(os.path.join(d, 'index.json'))))
fn = lambda m: os.path.join(d, f'f_{m:06d}.jpg') if os.path.exists(os.path.join(d, f'f_{m:06d}.jpg')) else os.path.join(d, f'f_{m:05d}.jpg')
r = min(idx, key=lambda x: abs(x - ref)); R = cv2.imread(fn(r), cv2.IMREAD_GRAYSCALE)
T = R[y0:y1, x0:x1]; P = 90
prev = None
print('ms,dx,dy,score,board')
for m in idx:
    if m < t0 or m > t1: continue
    G = cv2.imread(fn(m), cv2.IMREAD_GRAYSCALE)
    sx0, sy0 = max(0, x0 - P), max(0, y0 - P)
    S = G[sy0:min(G.shape[0], y1 + P), sx0:min(G.shape[1], x1 + P)]
    res = cv2.matchTemplate(S, T, cv2.TM_CCOEFF_NORMED); _, sc, _, loc = cv2.minMaxLoc(res)
    b = G[bx[1]:bx[3], bx[0]:bx[2]].astype(np.float32)
    mot = float(np.abs(b - prev).mean()) if prev is not None else 0.0; prev = b
    print(f'{m},{loc[0] + sx0 - x0},{loc[1] + sy0 - y0},{sc:.2f},{mot:.1f}')
