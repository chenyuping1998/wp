"""Brick Hogs 第 1 批收圖：去綠／洋紅底、量像素格、縮到遊戲點數（原色，未鎖色票）。

    python design/cels/pig_batch1.py <輸出資料夾>
"""
import sys
from pathlib import Path
import numpy as np
from PIL import Image
from scipy import ndimage as nd
SRC = Path(__file__).resolve().parents[1] / 'source' / 'batch-01'


def load(n, key=None):
    a = np.array(Image.open(SRC / f'{n}.png').convert('RGB')).astype(int)
    if key is None: return a, np.ones(a.shape[:2], bool)
    r, g, b = a[..., 0], a[..., 1], a[..., 2]
    bg = (g - np.maximum(r, b) > 90) if key == 'g' else (np.minimum(r, b) - g > 90)
    f, n_ = nd.label(~bg); sz = nd.sum(~bg, f, range(1, n_ + 1))
    return a, np.isin(f, [i + 1 for i, s in enumerate(sz) if s > 2000])


def pitch(a, ax=1):
    d = np.abs(np.diff(a, axis=ax)).sum((1 - ax, 2)).astype(float); d -= d.mean()
    lags, f = np.arange(3, 25, .02), np.arange(len(d))
    return lags[np.argmax([abs((d * np.exp(2j * np.pi * f / p)).sum()) for p in lags])]


def box(m):
    ys, xs = np.nonzero(m.any(1))[0], np.nonzero(m.any(0))[0]
    return ys[0], ys[-1] + 1, xs[0], xs[-1] + 1


def shrink(a, m, b, w, h):
    y0, y1, x0, x1 = b; sx, sy = (x1 - x0) / w, (y1 - y0) / h
    o = np.zeros((h, w, 4), np.uint8)
    for r in range(h):
        for c in range(w):
            sl = np.s_[int(y0 + (r + .25) * sy):int(y0 + (r + .75) * sy) + 1, int(x0 + (c + .25) * sx):int(x0 + (c + .75) * sx) + 1]
            k = m[sl]
            if k.mean() >= .5: o[r, c] = [*np.median(a[sl][k], 0), 255]
    return Image.fromarray(o)


def parts():
    a, m = load('S1-bg-parts', 'm'); H, W = m.shape
    for n, (ys, xs) in {'crown': (0, 0), 'sails': (0, 1), 'cloud': (1, 0), 'grass': (1, 1)}.items():
        q = np.zeros_like(m); s = np.s_[int(ys * H * .56):int(H * (.56 if ys == 0 else 1)), xs * W // 2:(xs + 1) * W // 2]
        q[s] = m[s]; yield n, a, q


if __name__ == '__main__':
    out = Path(sys.argv[1]); out.mkdir(parents=True, exist_ok=True)
    jobs = [(n, *load(n, 'g')) for n in ('S1-H1', 'S1-L1', 'S1-S', 'S1-W2', 'S1-frame')] + list(parts())
    a, m = load('S1-bg-main'); jobs.append(('S1-bg-main', a, m))
    for n, a, m in jobs:
        b = box(m); cut = a[b[0]:b[1], b[2]:b[3]]
        px, py = pitch(cut, 1), pitch(cut, 0); w, h = round((b[3] - b[2]) / px), round((b[1] - b[0]) / py)
        H, W = m.shape
        print(f'{n}: pitch {px:.2f}x{py:.2f} drawn {w}x{h} margins L{b[2]/W:.0%} R{1-b[3]/W:.0%} T{b[0]/H:.0%} B{1-b[1]/H:.0%}')
        shrink(a, m, b, w, h).save(out / f'{n}_native.png')
