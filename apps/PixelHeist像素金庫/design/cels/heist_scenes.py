"""E、F 段（12-26）：場景、場景物件、字標、結算牌、買入插圖 → cut/scene、cut/ui

    python design/cels/heist_scenes.py [bg|obj|word|ui|buy …]
"""
import json
import sys

import numpy as np
from PIL import Image
from scipy import ndimage as nd

import heist_common as hc
import heist_parts as hp

B2 = hc.SRC / 'batch2'
SC, UI = hc.CUT / 'scene', hc.CUT / 'ui'
_I = {n: i for i, n in enumerate(hc.NAMES)}


def rgb_of(code):
    return np.asarray(Image.open(B2 / f'{code}.png').convert('RGB'))


def despeckle(x, n=2, size=2):
    """整片底色裡 1–2 點的雜點換成周圍最多的色"""
    for _ in range(n):
        ids = np.unique(x)
        cnt = np.stack([nd.uniform_filter((x == q).astype(np.float32), 3) for q in ids])
        small = np.zeros(x.shape, bool)
        for q in ids:
            lb, k = nd.label(x == q)
            small |= (np.bincount(lb.ravel())[lb] <= size) & (lb > 0)
        for i, q in enumerate(ids):
            cnt[i][x == q] = 0
        x = np.where(small, ids[cnt.argmax(0)], x)
    return x


def smooth(x, tol=32, win=5, share=.4, n=2, keep=()):
    """相近兩階色交界的碎斑：這一點的色在周圍佔不到 share，而周圍最多的色跟它很近，就併過去。輪廓（差很多的色）不動"""
    near = np.sqrt(((hc.PAL_LAB[:, None] - hc.PAL_LAB[None]) ** 2).sum(-1)) < tol
    for _ in range(n):
        ids = np.unique(x[x >= 0])
        cnt = np.stack([nd.uniform_filter((x == q).astype(np.float32), win) for q in ids])
        top = ids[cnt.argmax(0)]
        own = np.zeros(x.shape, np.float32)
        for i, q in enumerate(ids):
            own[x == q] = cnt[i][x == q]
        ok = (x >= 0) & (own < share) & (cnt.max(0) > own) & near[np.maximum(x, 0), top] & ~np.isin(x, [_I[k] for k in keep])
        x = np.where(ok, top, x)
    return x


def scene(code, w, h, ban=(), lines=None):
    """滿版場景：每點取中位色再對色票（取眾數會在漸層上長雜點）"""
    a = rgb_of(code)
    H, W = a.shape[:2]
    keep, keeph = min(W, H * w / h), min(H, W * h / w)
    q = np.arange(5) * .2 + .1  # 每點取 5×5 個樣本
    ys = np.clip(((H - keeph) / 2 + (np.arange(h)[:, None] + q).ravel() * keeph / h).astype(int), 0, H - 1)
    xs = np.clip(((W - keep) / 2 + (np.arange(w)[:, None] + q).ravel() * keep / w).astype(int), 0, W - 1)
    v = a[np.ix_(ys, xs)].reshape(h, 5, w, 5, 3).transpose(0, 2, 1, 3, 4).reshape(h, w, 25, 3)
    med = np.median(v, 2)
    lab = hc.lab(med)
    d = ((lab[:, :, None] - hc.PAL_LAB[None, None]) ** 2).sum(-1)
    d[..., [_I[n] for n in ban]] = 1e9
    x = d.argmin(-1)
    if code in RAMP:  # 藍紫色的鋼：最近色會把牆和鋼板併成同一階，改照明暗分階；紅燈不動
        lum = med @ np.array([.299, .587, .114])
        cool = med[..., 0] < med[..., 2] + 10
        for lo, hi, name in RAMP[code]:
            x[cool & (lum >= lo) & (lum < hi)] = _I[name]
    x = smooth(despeckle(x), win=3, share=.34, n=1)
    for y0, y1, x0, x1 in SKIRT.get(code, ()):  # 踢腳線、素牆：整列同色
        for y in range(y0, y1):
            x[y, x0:x1] = np.bincount(x[y, x0:x1]).argmax()
    if lines:  # 地板縫：原圖只暗一點點，對色票會消失，另外找出來畫
        name, y0, lo, hi = lines
        L = np.median(v, 2) @ np.array([.299, .587, .114])
        base = nd.median_filter(L, 9)
        g = (base - L > lo) & (base - L < hi)
        g[:y0] = False
        lb, k = nd.label(g, np.ones((3, 3)))
        g &= np.bincount(lb.ravel())[lb] >= 6
        x = np.where(g & np.isin(x, [_I[q] for q in ('marble0', 'marble1', 'steel1', 'steel2', 'cloth1', 'purple1', 'purple2')]), _I[name], x)
    return x


# 每個場景有自己的色調：大廳＝靛紫大理石、地下金庫＝冷鋼藍、中央銀行＝深紫配金
STEEL = ((0, 24, 'ink1'), (24, 36, 'night0'), (36, 56, 'night1'), (56, 76, 'steel0'), (76, 124, 'steel1'), (124, 156, 'steel2'), (156, 256, 'steel3'))
RAMP = {'BG-hs-far': STEEL, 'BG-hs-port': STEEL}
SKIRT = {'BG-mg-far': [(60, 235, 131, 354)], 'BG-hs-far': [(60, 235, 131, 354)], 'BG-cb-far': [(60, 235, 118, 326)]}
MARBLE = ('marble0', 'marble1', 'purple0', 'purple1', 'purple2', 'skin0', 'skin1')
TONE = {'BG-hs-far': (*hc.GREENS, *MARBLE), 'BG-hs-port': (*hc.GREENS, *MARBLE), 'BG-cb-far': (*hc.GREENS, 'night1', 'ink1', 'purple0', 'purple1', 'cloth1'), 'BG-cb-port': (*hc.GREENS, 'night1', 'ink1', 'purple0', 'purple1', 'cloth1'),
        'load-bg': (*hc.GREENS, 'blue'), 'load-port': (*hc.GREENS, 'blue'),
        'bigwin-bg-1': ()}
LINES = {'BG-mg-far': ('cloth1', 232, 7, 40), 'BG-mg-port': ('cloth1', 425, 7, 40), 'BG-hs-far': ('steel0', 232, 7, 60), 'BG-cb-far': ('night1', 236, 9, 70), 'BG-cb-port': ('night1', 415, 9, 70)}


def bg(codes=()):
    for code, w, h in (('BG-mg-far', 512, 300), ('BG-hs-far', 512, 300), ('BG-cb-far', 512, 300), ('load-bg', 512, 300), ('bigwin-bg-1', 512, 300), ('bigwin-bg-2', 512, 300),
                       ('bigwin-bg-3', 512, 300), ('BG-mg-port', 292, 512), ('BG-hs-port', 292, 512), ('BG-cb-port', 292, 512), ('load-port', 292, 512)):
        if codes and code not in codes:
            continue
        x = scene(code, w, h, ban=TONE.get(code, hc.GREENS), lines=LINES.get(code))
        hc.save(hc.to_rgba(x), SC / f'{code}.png')
        print(code, len(np.unique(x)), '色')


def ncells(code, n):
    a = hc.keyed(B2 / f'{code}.png')
    x = hc.nearest(a[..., :3]).astype(int)
    x[np.isin(x, [_I[g] for g in hc.GREENS])] = _I['ink0']
    x[a[..., 3] <= 128] = -1
    h, w = x.shape
    return [x[round(r * h / 2):round((r + 1) * h / 2), round(c * w / 4):round((c + 1) * w / 4)] for r, c in (divmod(i, 4) for i in range(n))]


def largest(x):
    lb, k = nd.label(x >= 0, np.ones((3, 3)))
    return np.where(lb == 1 + np.argmax(np.bincount(lb.ravel())[1:]), x, -1) if k else x


def obj():
    # 監視器：牆上的底座每格對齊（底座＝左下角那塊）
    cs = [largest(c) for c in ncells('BG-mg-obj-camera', 8)]
    k = 5.2
    for i, c in enumerate(cs):
        m = c >= 0
        ys = np.nonzero(m.any(1))[0]
        low = m[ys.max() - 60:ys.max()]
        x0 = np.nonzero(low.any(0))[0].min()
        f = hp.grid(c, ys.max() + 1 - 52 * k, x0 - 5 * k, k, k, 64, 56)
        hc.save(hc.to_rgba(smooth(f, win=3, share=.4)), SC / 'camera' / f'k{i + 1:02d}.png')
    for i, c in enumerate(ncells('BG-hs-obj-siren', 6)):
        m = largest(c) >= 0
        ys, xs = np.nonzero(m)
        k = (xs.max() + 1 - xs.min()) / 28
        f = hp.grid(c, ys.max() + 1 - 30 * k, (xs.min() + xs.max() + 1) / 2 - 16 * k, k, k, 32, 32)
        hc.save(hc.to_rgba(f), SC / 'siren' / f'k{i + 1:02d}.png')
    # 齒輪：正面版，和配合金庫門透視的扁版
    for i, c in enumerate(ncells('BG-cb-obj-gear', 6)):
        m = c >= 0
        ys, xs = np.nonzero(m)
        cy, cx = ndc(m)
        R = 159
        for name, w, h, kx, ky in (('gear', 64, 64, R / 30, R / 30), ('gear-door', 40, 72, R / 17, R / 34)):
            f = hp.grid(c, cy - h / 2 * ky, cx - w / 2 * kx, ky, kx, w, h)
            hc.save(hc.to_rgba(f), SC / name / f'k{i + 1:02d}.png')


def ndc(m):
    """齒輪圓心：軸孔的重心"""
    lb, k = nd.label(~m)
    H, W = m.shape
    mid = lb[H // 2 - 60:H // 2 + 60, W // 2 - 60:W // 2 + 60]
    ids = [i for i in np.unique(mid) if i and (lb == i).sum() < 20000]
    i = max(ids, key=lambda q: (lb == q).sum())
    ys, xs = np.nonzero(lb == i)
    return ys.mean() + .5, xs.mean() + .5


# 寬＝幾點。照生圖自己的點大小取（大獎畫面用 4 倍放大，剛好和場景同一種點）
WORDS = {'word-big-win': 208, 'word-super-win': 208, 'word-mega-win': 208, 'word-max-win': 208, 'word-grand': 208, 'word-hold-spin': 208}
SKIN = ('skin0', 'skin1')


def cut_art(code, w=None, h=None, ban=(), fill=None):
    """→ 裁到邊、縮成 w×h 以內。ban＝不准用的色；碎綠邊算外框色"""
    a = hc.keyed(B2 / f'{code}.png')
    lab = hc.PAL_LAB.copy()
    rgb = a[..., :3].astype(int)
    lum = rgb @ np.array([.299, .587, .114])
    ok = [i for i, n in enumerate(hc.NAMES) if n not in (*ban, *hc.GREENS)]
    raw = hc.nearest(a[..., :3]).astype(int)
    d = ((lab[:, None] - lab[ok][None]) ** 2).sum(-1)
    t = np.array(ok)[d.argmin(1)]
    for g in hc.GREENS:
        t[_I[g]] = _I['ink0']
    x = t[raw]
    if code == 'ui-result':  # 金條：原圖偏土黃，最近色會跳到膚色，照明暗分階
        gold = (rgb[..., 0] - rgb[..., 2] > 60) & (rgb[..., 0] >= rgb[..., 1])
        for lo, hi, name in ((0, 55, 'ink1'), (55, 80, 'orange0'), (80, 104, 'orange1'), (104, 160, 'gold0'), (160, 216, 'gold1'), (216, 256, 'cream')):
            x[gold & (lum >= lo) & (lum < hi)] = _I[name]
    x[a[..., 3] <= 128] = -1
    t0, b, l, r = hc.bbox(a)
    k = max((r - l) / w if w else 0, (b - t0) / h if h else 0)
    W, H = round((r - l) / k), round((b - t0) / k)
    return hp.grid(x, t0, l, (b - t0) / H, (r - l) / W, W, H)


def logo():
    """雷射線斜斜劃過 HEIST，看起來像字被劃掉：拿掉，另存成一層，由程式掃過去"""
    a = hc.keyed(B2 / 'logo.png')
    rgb = a[..., :3].astype(int)
    red = (rgb[..., 0] > 190) & (rgb[..., 1] < 75) & (rgb[..., 2] < 75) & (a[..., 3] > 128)
    lb, k = nd.label(nd.binary_dilation(red, iterations=2), np.ones((3, 3)))
    keep = 1 + np.argmax(np.bincount(lb.ravel())[1:])
    line = nd.binary_dilation(lb == keep, iterations=3)
    ys, xs = np.nonzero(red & (lb == keep))
    print('雷射線', len(ys), '點，', (xs.min(), ys[xs.argmin()]), '→', (xs.max(), ys[xs.argmax()]))
    # 線上的點用「垂直方向最近的上下兩側」補
    src = a.copy()
    idx = np.arange(a.shape[0])
    for x in np.unique(np.nonzero(line)[1]):
        m = line[:, x]
        good = idx[~m]
        for y in idx[m]:
            src[y, x] = a[good[np.abs(good - y).argmin()], x]
    t, b, l, r = hc.bbox(src)
    n = hc.nearest(src[..., :3]).astype(int)
    n[np.isin(n, [_I[g] for g in hc.GREENS])] = _I['ink0']
    n[src[..., 3] <= 128] = -1
    for w in (252, 128):
        h = round((b - t) * w / (r - l))
        x = smooth(hp.grid(n, t, l, (b - t) / h, (r - l) / w, w, h), win=3, share=.3, n=1)
        hc.save(hc.to_rgba(x), UI / f'logo-{w}.png')
        print('logo', w, h)


def word():
    logo()
    for code, w in WORDS.items():
        x = smooth(cut_art(code, w=w), win=5, share=.45)
        hc.save(hc.to_rgba(x), UI / f'{code}.png')
        print(code, x.shape[::-1], len(np.unique(x)))


def ui():
    x = smooth(cut_art('ui-result', w=128, ban=(*SKIN, 'cyan0', 'cyan1', 'blue', 'orange0', 'marble0', 'marble1')), win=3, share=.3)
    H, W = x.shape
    ys, xs = np.nonzero(x == _I['cyan2'])
    y0, y1, x0, x1 = (int(np.percentile(v, q)) for v, q in ((ys, 3), (ys, 97), (xs, 3), (xs, 97)))
    x[x == _I['cyan2']] = _I['ink0']  # 螢幕：重畫一圈完整的細框，裡面全黑
    x[y0 - 1:y1 + 2, x0 - 1:x1 + 2] = _I['ink0']
    x[[y0, y1], x0 + 1:x1], x[y0 + 1:y1, [x0, x1]] = _I['cyan2'], _I['cyan2']
    hc.save(hc.to_rgba(x), UI / 'ui-result.png')
    rect = {'ui-result': [x0 + 2, y0 + 2, x1 - x0 - 3, y1 - y0 - 3]}
    x = smooth(cut_art('ui-win-plate', w=208, ban=(*SKIN, 'marble0', 'marble1', 'purple0')), win=3, share=.3)
    m = x == _I['night0']
    lb, k = nd.label(m)
    ys, xs = np.nonzero(lb == 1 + np.argmax(np.bincount(lb.ravel())[1:]))
    x[ys.min():ys.max() + 1, xs.min():xs.max() + 1] = _I['night0']
    rect['ui-win-plate'] = [int(xs.min()), int(ys.min()), int(xs.max() - xs.min() + 1), int(ys.max() - ys.min() + 1)]
    hc.save(hc.to_rgba(x), UI / 'ui-win-plate.png')
    (UI / 'rects.json').write_text(json.dumps(rect), encoding='utf-8')
    print(rect, (W, H), x.shape[::-1])


def buy():
    for code in ('buy-heat', 'buy-inside', 'buy-bonus', 'buy-super', 'buy-mega'):
        n = 96
        x = smooth(cut_art(code, w=n, h=n), win=3, share=.3, n=1)
        H, W = x.shape
        y = np.full((n, n), -1)
        y[(n - H) // 2:(n - H) // 2 + H, (n - W) // 2:(n - W) // 2 + W] = x
        hc.save(hc.to_rgba(y), UI / f'{code}.png')


if __name__ == '__main__':
    for n in sys.argv[1:] or ('bg', 'obj', 'word', 'ui', 'buy'):
        if n in ('bg', 'obj', 'word', 'ui', 'buy'):
            globals()[n]()
        else:
            bg((n,))
