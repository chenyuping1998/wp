"""Zombie Siege 第 0 批收圖：去背、縮到 150 點高、拼並排檢查圖（150 點、70 px、剪影、原圖大圖）。

用法：python zombie_batch0.py <輸出資料夾>。預覽只放暫存，不進專案。色票等第 1 批樣張回來再鎖。
"""
import sys
from pathlib import Path

import numpy as np
from PIL import Image

SRC = Path(__file__).resolve().parents[1] / 'source' / 'zombie-siege' / 'batch0'
CODES = ['SH', 'CH', 'CR', 'ZO', 'ZC', 'ZJ']
NIGHT = (58, 44, 90)


def keyed(path):
    a = np.array(Image.open(path).convert('RGBA')).astype(int)
    r, g, b = a[..., 0], a[..., 1], a[..., 2]
    green = g - np.maximum(r, b) > 60
    mag = np.minimum(r, b) - g > 120
    a[..., 3] = np.where(green if green[:4].mean() > .5 else mag, 0, 255)
    return a.astype(np.uint8)


def bbox(a):
    m = a[..., 3] > 0
    ys = np.nonzero(m.sum(1) > 3)[0]
    xs = np.nonzero(m.sum(0) > 3)[0]
    return ys[0], ys[-1] + 1, xs[0], xs[-1] + 1


def cell_size(a):
    """像素格大小：相鄰列／欄色差的自相關，取 4–14 px 最強的週期"""
    d = np.abs(np.diff(a[..., :3].astype(int), axis=1)).sum((0, 2)).astype(float)
    d -= d.mean()
    lags = np.arange(4, 14, .05)
    f = np.arange(len(d))
    return lags[np.argmax([abs((d * np.exp(2j * np.pi * f / p)).sum()) for p in lags])]


def shrink(a, h=150):
    y0, y1, x0, x1 = bbox(a)
    s = (y1 - y0) / h
    w = round((x1 - x0) / s)
    out = np.zeros((h, w, 4), np.uint8)
    for r in range(h):
        for c in range(w):
            blk = a[int(y0 + (r + .2) * s):int(y0 + (r + .8) * s) + 1, int(x0 + (c + .2) * s):int(x0 + (c + .8) * s) + 1].reshape(-1, 4)
            op = blk[blk[:, 3] > 0]
            if len(op) * 2 >= len(blk):
                out[r, c, :3], out[r, c, 3] = np.median(op[:, :3], 0), 255
    return Image.fromarray(out)


def row(ims, scale, pad, bg=NIGHT, sil=False):
    ims = [i.resize((i.width * scale, i.height * scale), 0) for i in ims]
    W, H = sum(i.width + pad for i in ims) + pad, max(i.height for i in ims) + pad
    c = Image.new('RGB', (W, H), bg)
    x = pad
    for i in ims:
        c.paste(Image.new('RGB', i.size, (240, 240, 240)) if sil else i.convert('RGB'), (x, H - pad // 2 - i.height), i.getchannel('A'))
        x += i.width + pad
    return c


def main():
    out = Path(sys.argv[1])
    out.mkdir(parents=True, exist_ok=True)
    small = []
    for c in CODES:
        a = keyed(SRC / f'{c}-direction.png')
        y0, y1, x0, x1 = bbox(a)
        print(c, 'height %.1f%%' % ((y1 - y0) / 12.54), 'feet %.1f%%' % (y1 / 12.54), 'x', x0, x1, 'cell %.2f' % cell_size(a[y0:y1, x0:x1]), 'art px %.0f' % ((y1 - y0) / cell_size(a[y0:y1, x0:x1])))
        small.append(shrink(a))
    rows = [row(small, 2, 30), row([i.resize((round(i.width * 70 / 150), 70), Image.LANCZOS) for i in small], 2, 40),
            row(small, 1, 40, (20, 16, 28), True)]
    W = max(r.width for r in rows)
    sheet = Image.new('RGB', (W, sum(r.height for r in rows)), NIGHT)
    y = 0
    for r in rows:
        sheet.paste(r, ((W - r.width) // 2, y))
        y += r.height
    sheet.save(out / 'lineup.png')
    for name, part in (('survivors', CODES[:3]), ('zombies', CODES[3:])):
        big = Image.new('RGB', (1950, 650))
        for k, c in enumerate(part):
            big.paste(Image.open(SRC / f'{c}-direction.png').convert('RGB').resize((650, 650), Image.LANCZOS), (k * 650, 0))
        big.save(out / f'{name}.png')


if __name__ == '__main__':
    main()
