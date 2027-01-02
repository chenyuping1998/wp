"""照第 0、1 批實圖重抽色票，寫 design/palette_pigs_final.json（暫代圖仍用 palette_pigs.json，正式圖接上時才換掉）。

    python design/cels/pig_palette.py <輸出資料夾>
"""
import json, sys
from pathlib import Path
import numpy as np
from PIL import Image
OUT = Path(sys.argv[1]); sys.argv = [sys.argv[0], str(OUT / 're')]
import pig_batch0 as P
import pig_batch1 as Q
rng = np.random.default_rng(3); pts, imgs = [], {}


def take(n, a, m, k=2600, w=1):
    """每張圖取同樣多點；只取四周同色的像素，避開生圖的雜邊"""
    a = a.astype(int); flat = np.ones(m.shape, bool)
    for s, ax in ((3, 0), (-3, 0), (3, 1), (-3, 1)): flat &= (np.abs(a - np.roll(a, s, ax)).max(2) < 14) & np.roll(m, s, ax)
    v = a[flat & m]; v = v[rng.choice(len(v), min(k, len(v)), False)]; imgs[n] = v; pts.extend([v] * w)


for n in P.SIZE: take(n, *P.keyed(P.SRC / f'{n}.png'))
for n in ('S1-H1', 'S1-L1', 'S1-S', 'S1-W2', 'S1-frame'): take(n, *Q.load(n, 'g'))
for n, a, m in Q.parts(): take(n, a, m)
take('bg', *Q.load('S1-bg-main'), 5000)
X = np.concatenate(pts).astype(float); L = P.lab(X)
K = 40
c = [L[rng.integers(len(L))]]
for _ in range(K - 1):
    d = np.min([((L - q) ** 2).sum(1) for q in c], 0); c.append(L[np.argmax(d * rng.random(len(d)) ** .3)])
c = np.array(c)
for _ in range(40):
    i = ((L[:, None] - c[None]) ** 2).sum(2).argmin(1)
    c = np.array([L[i == k].mean(0) if (i == k).any() else c[k] for k in range(K)])
rgb = np.array([np.median(X[i == k], 0) for k in range(K) if (i == k).any()]).round().astype(int)
o = sorted(map(tuple, rgb), key=lambda q: P.lab(np.array(q, float))[0])
keep = []
for q in o:
    if all(((P.lab(np.array(q, float)) - P.lab(np.array(r, float))) ** 2).sum() ** .5 > 4 for r in keep): keep.append(q)
pal = {f'c{k:02d}': '#%02x%02x%02x' % tuple(map(int, q)) for k, q in enumerate(keep)}
old = json.loads((P.D / 'palette_pigs.json').read_text('utf8'))
pal |= {k: old[k] for k in ('night0', 'night1', 'night2', 'moon0', 'moon1')}   # 夜景還沒有實圖，先沿用
(P.D / 'palette_pigs_final.json').write_text(json.dumps(pal, indent=1), 'utf8')
C = P.lab(np.array([[int(v[j:j + 2], 16) for j in (1, 3, 5)] for v in pal.values()], float))
for n, v in imgs.items():
    d = ((P.lab(v.astype(float))[:, None] - C[None]) ** 2).sum(2).min(1) ** .5
    print(f'{n}: 平均色差 {d.mean():.1f}、95% {np.percentile(d, 95):.1f}')
s = Image.new('RGB', (len(pal) * 28, 60))
for k, v in enumerate(pal.values()): s.paste(Image.new('RGB', (28, 60), v), (k * 28, 0))
s.save(OUT / 'pal.png'); print(len(pal), pal)
