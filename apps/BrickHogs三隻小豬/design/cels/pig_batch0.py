"""Brick Hogs 第 0 批收圖：去灰底、量像素格、縮到遊戲點數並鎖色票、拼總覽。

    python design/cels/pig_batch0.py <輸出資料夾>
"""
import json, sys
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw
from scipy import ndimage as nd

D = Path(__file__).resolve().parents[1]
SRC = D / 'source' / 'batch-00'
OUT = Path(sys.argv[1]); OUT.mkdir(parents=True, exist_ok=True)
PAL = np.array([[int(v.lstrip('#')[k:k + 2], 16) for k in (0, 2, 4)] for v in json.loads((D / 'palette_pigs.json').read_text('utf8')).values()], float)
# 名稱: (寬上限, 高上限)；狼 W2 用 W1 的比例
SIZE = {'P1-dozy': (999, 150), 'P2-quill': (999, 150), 'P3-mason': (999, 150), 'W1-wolf-idle': (999, 176), 'W2-wolf-inhale': (999, 176),
        'B1-straw-house': (62, 40), 'B2-wood-house': (62, 40), 'B3-brick-house': (62, 40)}


def lab(rgb):
    c = rgb / 255.0
    c = np.where(c > .04045, ((c + .055) / 1.055) ** 2.4, c / 12.92)
    x = c @ np.array([[.4124, .2126, .0193], [.3576, .7152, .1192], [.1805, .0722, .9505]]) / np.array([.9505, 1, 1.089])
    f = np.where(x > .008856, np.cbrt(x), 7.787 * x + 16 / 116)
    return np.stack([116 * f[..., 1] - 16, 500 * (f[..., 0] - f[..., 1]), 200 * (f[..., 1] - f[..., 2])], -1)


PL = lab(PAL)


def keyed(p):
    a = np.array(Image.open(p).convert('RGB')).astype(int)
    near = np.abs(a - np.median(a[:30].reshape(-1, 3), 0)).max(2) < 20
    near &= a.max(2) - a.min(2) < 10
    lb, _ = nd.label(near)
    bg = np.isin(lb, list((set(lb[0]) | set(lb[-1]) | set(lb[:, 0]) | set(lb[:, -1])) - {0}))
    f, n = nd.label(~bg)
    keep = f == 1 + int(np.argmax(nd.sum(~bg, f, range(1, n + 1))))
    return a, keep


def pitch(a):
    d = np.abs(np.diff(a, axis=1)).sum((0, 2)).astype(float); d -= d.mean()
    lags, f = np.arange(5, 20, .02), np.arange(len(d))
    return lags[np.argmax([abs((d * np.exp(2j * np.pi * f / p)).sum()) for p in lags])]


def shrink(a, m, box, s, lock=True):
    y0, y1, x0, x1 = box
    w, h = round((x1 - x0) / s), round((y1 - y0) / s)
    o = np.zeros((h, w, 4), np.uint8)
    for r in range(h):
        for c in range(w):
            sl = np.s_[int(y0 + (r + .2) * s):int(y0 + (r + .8) * s) + 1, int(x0 + (c + .2) * s):int(x0 + (c + .8) * s) + 1]
            k = m[sl]
            if k.mean() >= .5:
                v = np.median(a[sl][k], 0)
                o[r, c] = [*(PAL[((lab(v[None]) - PL) ** 2).sum(1).argmin()] if lock else v), 255]
    return Image.fromarray(o)


up = lambda i, k: i.resize((i.width * k, i.height * k), 0)
res = {}
for n, (bw, bh) in SIZE.items():
    a, m = keyed(SRC / f'{n}.png')
    ys, xs = np.nonzero(m.sum(1) > 3)[0], np.nonzero(m.sum(0) > 3)[0]
    b = (ys[0], ys[-1] + 1, xs[0], xs[-1] + 1)
    p = pitch(a[b[0]:b[1], b[2]:b[3]])
    s = max((b[3] - b[2]) / bw, (b[1] - b[0]) / bh)
    res[n] = [shrink(a, m, b, s), shrink(a, m, b, s, False)]
    H, W = m.shape
    print(f'{n}: pixel {p:.1f}  drawn {(b[3]-b[2])/p:.0f}x{(b[1]-b[0])/p:.0f}  game {res[n][0].size}  margins% L{b[2]/W:.0%} R{1-b[3]/W:.0%} T{b[0]/H:.0%} B{1-b[1]/H:.0%}  colours {len(set(map(tuple,np.array(res[n][1])[...,:3].reshape(-1,3))))}')
    for k, i in zip(('pal', 'raw'), res[n]): i.save(OUT / f'{n}_{k}.png')

s = Image.new('RGB', (1500, 1000), (201, 225, 232)); x = 10
for n in list(SIZE)[:5]:
    for k, y in ((0, 10), (1, 380)):
        i = up(res[n][k], 2); s.paste(i, (x, y), i)
    i = res[n][0]; s.paste(Image.new('RGB', i.size, (30, 30, 40)), (x, 760), i)
    x += res[n][0].width * 2 + 20
s.save(OUT / 'figures.png')
s = Image.new('RGB', (1260, 900), (236, 211, 165)); 
for q, n in enumerate(list(SIZE)[5:]):
    for k in (0, 1):
        i = up(res[n][k], 6); s.paste(i, (20 + q * 410, 20 + k * 270), i)
    old = Image.open(OUT / f'old{q + 1}.png').convert('RGBA') if (OUT / f'old{q + 1}.png').exists() else None
    if old: o = up(old, 6); s.paste(o, (20 + q * 410, 590), o)
s.save(OUT / 'houses.png')
