"""Mecha Squad 第 0 批收圖：去背、縮到遊戲的點數、拼總覽（原圖、遊戲大小、剪影、放上 5x5 格子）。

    python design/cels/mecha_batch0.py <輸出資料夾>
"""
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

SRC = Path(__file__).resolve().parents[1] / 'source' / 'mecha-squad' / 'batch0'
# code: (art px box the figure must fit: width, height)
SIZE = {'P1': (999, 150), 'P2': (999, 150), 'P3': (999, 150), 'M1': (54, 38), 'M2': (54, 38), 'M3': (54, 38), 'M4': (184, 118)}
BG, LINE = (38, 56, 58), (61, 86, 84)
CW, CH = 64, 42


def keyed(path):
    a = np.array(Image.open(path).convert('RGBA')).astype(int)
    r, g, b = a[..., 0], a[..., 1], a[..., 2]
    green, mag = g - np.maximum(r, b) > 60, np.minimum(r, b) - g > 90
    a[..., 3] = np.where(green if green[:4].mean() > .5 else mag, 0, 255)
    return a.astype(np.uint8)


def bbox(a):
    m = a[..., 3] > 0
    ys, xs = np.nonzero(m.sum(1) > 3)[0], np.nonzero(m.sum(0) > 3)[0]
    return ys[0], ys[-1] + 1, xs[0], xs[-1] + 1


def pitch(a):
    """drawn pixel size on the sheet"""
    d = np.abs(np.diff(a[..., :3].astype(int), axis=1)).sum((0, 2)).astype(float)
    d -= d.mean()
    lags, f = np.arange(4, 26, .05), np.arange(len(d))
    return lags[np.argmax([abs((d * np.exp(2j * np.pi * f / p)).sum()) for p in lags])]


def shrink(a, box):
    y0, y1, x0, x1 = bbox(a)
    s = max((x1 - x0) / box[0], (y1 - y0) / box[1])
    w, h = round((x1 - x0) / s), round((y1 - y0) / s)
    out = np.zeros((h, w, 4), np.uint8)
    for r in range(h):
        for c in range(w):
            blk = a[int(y0 + (r + .2) * s):int(y0 + (r + .8) * s) + 1, int(x0 + (c + .2) * s):int(x0 + (c + .8) * s) + 1].reshape(-1, 4)
            op = blk[blk[:, 3] > 0]
            if len(op) * 2 >= len(blk):
                out[r, c, :3], out[r, c, 3] = np.median(op[:, :3], 0), 255
    return Image.fromarray(out)


def up(im, k):
    return im.resize((im.width * k, im.height * k), 0)


def main():
    out = Path(sys.argv[1])
    out.mkdir(parents=True, exist_ok=True)
    big, small = {}, {}
    for c, box in SIZE.items():
        a = keyed(SRC / f'{c}-direction.png')
        y0, y1, x0, x1 = bbox(a)
        p = pitch(a[y0:y1, x0:x1])
        small[c] = shrink(a, box)
        big[c] = Image.fromarray(a).crop((x0, y0, x1, y1))
        print(f'{c}: box {x1 - x0}x{y1 - y0}  feet {y1 / 12.54:.1f}%  margins L{x0} R{1254 - x1} T{y0}  pixel {p:.1f}  '
              f'drawn {(x1 - x0) / p:.0f}x{(y1 - y0) / p:.0f}  game {small[c].size}')
    sheet = Image.new('RGB', (2000, 470), BG)
    x = 20
    for c in SIZE:
        i = big[c].copy()
        i.thumbnail((265, 430), Image.LANCZOS)
        sheet.paste(i, (x, 450 - i.height), i)
        x += 282
    sheet.save(out / 'originals.png')
    # the board in art px, pilot at the right, x4
    W, H = CW * 5 + 190, CH * 5 + 40
    b = Image.new('RGBA', (W, H), BG + (255,))
    d = ImageDraw.Draw(b)
    for r in range(5):
        for q in range(5):
            d.rectangle((10 + q * CW, 20 + r * CH, 10 + (q + 1) * CW - 2, 20 + (r + 1) * CH - 2), fill=(31, 37, 48, 255), outline=LINE + (255,))

    def put(c, q, r, n):
        i = small[c]
        b.alpha_composite(i, (10 + q * CW + (n * CW - i.width) // 2, 20 + (r + n) * CH - 2 - i.height))
    put('M4', 2, 2, 3)
    for k, c in enumerate(('M1', 'M2', 'M3')):
        put(c, k, 0, 1)
    b.alpha_composite(small['P1'], (10 + 5 * CW + 30, H - 20 - small['P1'].height))
    up(b.convert('RGB'), 4).save(out / 'board.png')
    # the three small mechs and pilots at game size ×, with silhouettes
    s = Image.new('RGB', (1500, 700), BG)
    x = 20
    for c in ('M1', 'M2', 'M3'):
        for dy, sil in ((0, 0), (260, 1)):
            i = up(small[c], 6)
            s.paste(Image.new('RGB', i.size, (235, 235, 235)) if sil else i.convert('RGB'), (x, 20 + dy), i.getchannel('A'))
        x += 350
    x = 20
    for c in ('P1', 'P2', 'P3'):
        for sil in (0, 1):
            i = small[c]
            s.paste(Image.new('RGB', i.size, (235, 235, 235)) if sil else i.convert('RGB'), (x, 530), i.getchannel('A'))
            x += i.width + 20
        i = small[c].resize((round(small[c].width * 70 / 150), 70), Image.LANCZOS)
        s.paste(i.convert('RGB'), (x, 610), i.getchannel('A'))
        x += i.width + 60
    s.save(out / 'sizes.png')


if __name__ == '__main__':
    main()
