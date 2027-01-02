"""Zombie Siege D～F 段切檔（12-28）：彈道、載具、場景物件、場景、字標、介面。

    python design/cels/zombie_parts.py [代號 …]

- 逐格 → cut/parts/<代號>/kNN.png（整組共用比例與畫布，位移保留）
- 場景 → cut/scene/<代號>.png（每景自己的 192 色，不鎖共用色票：深夜鎖色會起藍塊）
- 字標、買入插圖用自己的 32 色（鎖共用色票會變髒），牌面鎖共用色票 → cut/ui/<代號>.png；牌面可寫字的窗格 → cut/ui/rects.json
第 3 批有同名檔就用第 3 批的。
"""
import json
import sys
from multiprocessing import Pool

import numpy as np
from PIL import Image
from scipy import ndimage as nd

import build_zombie_inputs as bi
import write_zombie_batch2_sheet as ws
import zombie_common as zc

I = {n: i for i, n in enumerate(zc.NAMES)}
ITEMS = {i[1]: i for i in ws.all_items() if i[0] in 'DEF'}
SEQ = [c for c, i in ITEMS.items() if c.startswith(('proj-', 'veh-')) or '-obj-' in c]
SCENE = [c for c in ITEMS if (c.startswith('BG-') and '-obj-' not in c) or c.startswith(('bigwin-', 'load-'))]
UI = [c for c in ITEMS if c not in SEQ and c not in SCENE]
MAG = {c for c, i in ITEMS.items() if ws.MAGENTA in i[6]}


def src(c):
    p = zc.SRC / 'batch3' / f'{c}.png'
    return p if p.exists() else zc.SRC / 'batch2' / f'{c}.png'


def size(c):
    return tuple(int(v) for v in ITEMS[c][4].split('×'))


def ban(c):
    return zc.PINKS if c in MAG else zc.GREENS


def seq(c):
    a = zc.keyed(src(c))
    H, W = a.shape[:2]
    cells = [a[round(r * H / 2):round((r + 1) * H / 2), round(q * W / 4):round((q + 1) * W / 4)] for r in range(2) for q in range(4)]
    cells = [q for q in cells if (q[..., 3] > 128).sum() > 200]
    bb = [zc.bbox(q) for q in cells]
    t, b, l, r = min(v[0] for v in bb), max(v[1] for v in bb), min(v[2] for v in bb), max(v[3] for v in bb)
    w0, h0 = size(c)
    k = max((b - t) / h0, (r - l) / w0)
    w, h = round((r - l) / k), round((b - t) / k)
    out = []
    for q in cells:
        f = bi.grid(zc.nearest(q[..., :3]), q[..., 3] > 128, t, l, k, w, h, ban(c))
        if c == 'BG-fg-obj-climb':  # 生圖畫了一條分界線：貼著手的外框留著，其他拿掉
            solid = nd.binary_dilation((f >= 0) & ~np.isin(f, [I['ink0'], I['ink1'], I['night0'], I['night1']]), np.ones((3, 3)))
            f[-6:] = np.where(solid[-6:], f[-6:], -1)
        out.append(f)
    d = zc.CUT / 'parts' / c
    for i, f in enumerate(out):
        zc.save(zc.to_rgba(f), d / f'k{i + 1:02d}.png')
    return f'{c} {len(out)} 張 {w}×{h}'


def scene(c):
    w, h = size(c)
    im = Image.open(src(c)).convert('RGB')
    W, H = im.size
    k = min(W / w, H / h)
    x0, y0 = (W - w * k) / 2, (H - h * k) / 2
    small = im.resize((W // 2, H // 2), Image.NEAREST).quantize(192, Image.Quantize.MEDIANCUT, kmeans=1)  # 縮小抽色，快很多
    im = im.quantize(palette=small, dither=0)
    n = np.asarray(im).astype(int)
    pal = np.array(im.getpalette()).reshape(-1, 3)
    ye, xe = (np.round(o + np.arange(m + 1) * k).astype(int) for o, m in ((y0, h), (x0, w)))
    n = n[ye[0]:ye[-1], xe[0]:xe[-1]]
    cnt = np.stack([np.add.reduceat(np.add.reduceat((n == i).astype(np.int32), ye[:-1] - ye[0], 0), xe[:-1] - xe[0], 1) for i in range(n.max() + 1)])
    out = pal[cnt.argmax(0)].astype(np.uint8)
    p = zc.CUT / 'scene' / f'{c}.png'
    p.parent.mkdir(parents=True, exist_ok=True)
    Image.fromarray(out).save(p)
    return f'{c} {w}×{h} 平均亮度 {out.mean():.0f}'


def own(a, t, l, k, w, h, mag):
    """自己抽 32 色再縮：邊緣殘留的底色不投票"""
    rgb = a[..., :3].astype(int)
    R, G, B = rgb[..., 0], rgb[..., 1], rgb[..., 2]
    spill = (np.minimum(R, B) - G > 60) if mag else (G - np.maximum(R, B) > 60)
    good = (a[..., 3] > 128) & ~spill
    px = rgb[good][::7].astype(np.uint8)
    pal_im = Image.fromarray(px[None]).quantize(32, Image.Quantize.MEDIANCUT, kmeans=3)
    pal = np.array(pal_im.getpalette()[:96]).reshape(-1, 3)
    n = np.asarray(Image.fromarray(rgb.astype(np.uint8)).quantize(palette=pal_im, dither=0)).astype(int)
    n = np.where(n < len(pal), n, 0)
    ye, xe = (np.round(o + np.arange(m + 1) * k).astype(int) for o, m in ((t, h), (l, w)))
    ye, xe = np.minimum(ye, a.shape[0]), np.minimum(xe, a.shape[1])

    def total(m):
        return np.add.reduceat(np.add.reduceat(m[ye[0]:ye[-1], xe[0]:xe[-1]].astype(int), ye[:-1] - ye[0], 0), xe[:-1] - xe[0], 1)
    cnt = np.stack([total(good & (n == i)) for i in range(len(pal))])
    dark = int(pal.sum(1).argmin())
    f = np.where(cnt.max(0) > 0, cnt.argmax(0), dark)
    return np.where(total(a[..., 3] > 128) * 2 >= np.diff(ye)[:, None] * np.diff(xe)[None], f, -1), pal, dark


def ui(c):
    a = zc.keyed(src(c))
    t, b, l, r = zc.bbox(a)
    w0, h0 = size(c)
    k = max((b - t) / h0, (r - l) / w0)
    w, h = round((r - l) / k), round((b - t) / k)
    mine = not c.startswith('ui-')
    if mine:
        f, pal, ink = own(a, t, l, k, w, h, c in MAG)
    else:
        f = bi.grid(zc.nearest(a[..., :3]), a[..., 3] > 128, t, l, k, w, h, ban(c))
    if c == 'word-max-win':  # 太陽底和字中間有一條縫
        for x in range(w):
            run = np.nonzero(f[:, x] >= 0)[0]
            for p, q in zip(run[:-1], run[1:]):
                if 1 < q - p <= 5 and p < h // 2:
                    f[p + 1:q, x] = ink
    lb, n = nd.label(f >= 0, np.ones((3, 3)))
    sz = np.bincount(lb.ravel())
    f = np.where((lb > 0) & (sz[lb] <= 3), -1, f)
    rect = None
    if c.startswith('ui-'):  # 牌面窗格＝最大一塊暗色；重畫成單色
        dark = np.isin(f, [I['ink0'], I['ink1'], I['night0'], I['night1']])
        lb, n = nd.label(nd.binary_opening(dark, np.ones((9, 9))))
        j = 1 + int(np.argmax(np.bincount(lb.ravel())[1:]))
        ys, xs = np.nonzero(lb == j)
        y0, y1, x0, x1 = (int(v) for v in (ys.min(), ys.max() + 1, xs.min(), xs.max() + 1))
        f[y0 + 2:y1 - 2, x0 + 2:x1 - 2] = np.bincount(f[y0:y1, x0:x1][f[y0:y1, x0:x1] >= 0]).argmax()
        odd = ~dark[y0 - 2:y1 + 2, x0 - 2:x1 + 2]  # 窗格邊的零碎亮點
        lb, _ = nd.label(odd)
        small = (lb > 0) & (np.bincount(lb.ravel())[lb] <= 30)
        s = f[y0 - 2:y1 + 2, x0 - 2:x1 + 2]
        s[small] = f[(y0 + y1) // 2, (x0 + x1) // 2]
        for y in (*range(y0 - 3, y0 + 2), *range(y1 - 2, y1 + 3)):  # 內緣奶油線斷斷續續的那幾列
            row = f[y, x0 + 4:x1 - 4]
            if 0 < np.isin(row, [I['cream1'], I['cream0'] if 'cream0' in I else I['cream1']]).mean() < .5:
                row[np.isin(row, [I['cream1'], I['cream0'] if 'cream0' in I else I['cream1']])] = f[(y0 + y1) // 2, (x0 + x1) // 2]
        if c == 'ui-win-plate':  # 上方小價牌清雜點時會破，用下方那塊補
            f[6:16, 96:110] = np.where(f[97:107, 96:110] < 0, I['ink0'], f[97:107, 96:110])
        rect = [x0 + 3, y0 + 3, x1 - x0 - 6, y1 - y0 - 6]
    if mine:
        out = np.zeros((h, w, 4), np.uint8)
        out[f >= 0, :3], out[f >= 0, 3] = pal[f[f >= 0]], 255
    else:
        out = zc.to_rgba(f)
    zc.save(out, zc.CUT / 'ui' / f'{c}.png')
    return f'{c} {w}×{h}' + (f' 窗格 {rect}' if rect else ''), c, rect


def work(c):
    return (seq if c in SEQ else scene if c in SCENE else ui)(c)


def main(argv):
    todo = argv or list(ITEMS)
    p = zc.CUT / 'ui' / 'rects.json'
    rects = json.loads(p.read_text(encoding='utf-8')) if p.exists() else {}
    with Pool(6) as pool:
        for r in pool.imap(work, todo):
            if isinstance(r, tuple):
                r, c, rect = r
                if rect:
                    rects[c] = rect
            print(r)
    p.write_text(json.dumps(rects, indent=1), encoding='utf-8')
    print(len(todo), '項：逐格', len(SEQ), '場景', len(SCENE), '介面', len(UI))


if __name__ == '__main__':
    main(sys.argv[1:])
