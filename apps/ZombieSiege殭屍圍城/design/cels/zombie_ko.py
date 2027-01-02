"""被打飛的殭屍：手繪的後仰畫格＋補畫的腿 → 翻滾 16 張、往鏡頭飛 4 張、拍在螢幕上 5 張；飛掉的帽子另成 8 張。

    python design/cels/zombie_ko.py D:/AI-work/temp/zombie/act2/ko.png    # 只出檢查用總表

build_zombie_game.py 的 ko() 呼叫 build()。放大的畫格用 RotSprite 取樣重畫成同一個點格，不是把點拉大。
鍵：zsKo<殭屍><f|c|s><n>；帽子 zsKo<殭屍>p<n>。
另有：u 倒栽蔥露出來的兩條腿（踢 4 張，切口在最下緣）、b 被灌氣鼓起來 5 張、z 漏氣亂飛 8 張、t 像陀螺原地轉 6 張、q 撞上立柱壓扁 3 張。
"""
import sys
from pathlib import Path

import numpy as np
from PIL import Image

import zombie_common as zc
from zombie_symbol_motion import clean, despeck, epx

BOX = 128
HIP = (64, 74)  # 髖部在大畫布的位置
#        後仰畫格  正面畫格  褲子（暗、亮）            小腿（暗、亮）         鞋（暗、亮）
LOOK = {
    'ZO': (6, 16, ('ink1', 'night0', 'steel0'), ('ink1', 'night0', 'steel0'), ('wood0', 'wood1')),
    'ZC': (6, 16, ('night0', 'night1', 'night2'), ('green1', 'green2', 'green2'), ('red0', 'red1')),
    'ZJ': (6, 16, ('blue0', 'blue0', 'denim'), ('green1', 'green2', 'green2'), ('steel2', 'white')),
}
#       兩條腿的膝、踝（相對髖；x 右 y 下）
KICKS = [(((-9, 8), (-15, 17)), ((10, 5), (18, 12))), (((-4, 10), (-3, 20)), ((11, 9), (12, 20)))]
SPREAD = (((-10, 8), (-17, 17)), ((10, 8), (17, 17)))


def dist(p, q, shape):
    y, x = np.mgrid[0:shape[0], 0:shape[1]] + 0.5
    (ax, ay), (bx, by) = p, q
    d = (bx - ax) ** 2 + (by - ay) ** 2 or 1
    t = np.clip(((x - ax) * (bx - ax) + (y - ay) * (by - ay)) / d, 0, 1)
    return np.hypot(x - ax - t * (bx - ax), y - ay - t * (by - ay))


def leg(out, hip, knee, ankle, thigh, shin, shoe, toe):
    """一條腿：大腿、小腿、鞋，各有暗邊與亮面，外圈一點墨線"""
    part = np.zeros_like(out)

    def limb(p, q, r, tones):
        d = dist(p, q, out.shape)
        lit = dist((p[0] - 1, p[1] - 1), (q[0] - 1, q[1] - 1), out.shape)
        for m, c in ((d < r, tones[0]), ((d < r) & (lit < r - 0.6), tones[1]), ((d < r) & (lit < r - 2.6), tones[2])):
            part[m] = (*zc.rgb(c), 255)

    limb(knee, ankle, 3.1, shin)
    limb(hip, knee, 4.3, thigh)
    tip = (ankle[0] + toe * 5, ankle[1] + 1.5)
    limb((ankle[0] - toe, ankle[1] + 1.5), tip, 3.3, (shoe[0], shoe[1], shoe[1]))
    a = np.pad(part[..., 3] > 0, 1)
    ring = (a[:-2, 1:-1] | a[2:, 1:-1] | a[1:-1, :-2] | a[1:-1, 2:]) & ~a[1:-1, 1:-1]
    part[ring] = (*zc.rgb('ink0'), 255)
    m = part[..., 3] > 0
    out[m] = part[m]


def blobs(a):
    """相連的色塊（8 向），由大到小"""
    left = a[..., 3] > 0
    found = []
    while left.any():
        seed = np.zeros_like(left)
        y, x = np.argwhere(left)[0]
        seed[y, x] = True
        while True:
            p = np.pad(seed, 1)
            grown = sum(p[1 + j:p.shape[0] - 1 + j, 1 + i:p.shape[1] - 1 + i].astype(int) for j in (-1, 0, 1) for i in (-1, 0, 1)) > 0
            grown &= left
            if (grown == seed).all():
                break
            seed = grown
        found.append(seed)
        left = left & ~seed
    return sorted(found, key=lambda m: -m.sum())


def crop(o, c):
    ys, xs = np.nonzero(o[..., 3])
    y0, y1, x0, x1 = ys.min(), ys.max() + 1, xs.min(), xs.max() + 1
    assert y0 > 0 and x0 > 0 and y1 < o.shape[0] and x1 < o.shape[1], '畫布太小'
    return np.ascontiguousarray(o[y0:y1, x0:x1]), (int(c - x0), int(c - y0))


def body(frame, legs, look, front=False, splay=False):
    """半身畫格補上腿，髖部對到 HIP"""
    f = clean(frame)
    parts = blobs(f)
    bust = np.where(parts[0][..., None], f, 0).astype(np.uint8)
    ys, xs = np.nonzero(bust[..., 3])
    foot = ys.max()
    low = np.nonzero(bust[foot - 2, :, 3])[0] if not front else xs
    mid = (low.min() + low.max() + 1) / 2
    out = np.zeros((BOX, BOX, 4), np.uint8)
    for n, (k, a) in enumerate(legs):
        hx = HIP[0] + (-4.5 if n == 0 else 4.5)
        leg(out, (hx, HIP[1]), (HIP[0] + k[0], HIP[1] + k[1]), (HIP[0] + a[0], HIP[1] + a[1]), *look, (-1 if n == 0 else 1) if front or splay else -1)
    oy, ox = HIP[1] + 1 - foot, round(HIP[0] - mid)
    h, w = bust.shape[:2]
    m = bust[..., 3] > 0
    yy, xx = np.nonzero(m)
    ok = (yy + oy >= 0) & (xx + ox >= 0) & (yy + oy < BOX) & (xx + ox < BOX)
    out[yy[ok] + oy, xx[ok] + ox] = bust[yy[ok], xx[ok]]
    hat = [np.where(p[..., None], f, 0).astype(np.uint8) for p in parts[1:] if p.sum() > 30 and np.nonzero(p)[0].mean() < 30]
    return out, hat


def turn(a, rot, sx, sy, size, pivot):
    """繞 pivot 旋轉、縮放，取樣自 8 倍 EPX"""
    b = epx(epx(epx(a)))
    c = size // 2
    y, x = np.mgrid[0:size, 0:size] + 0.5 - c
    r = np.deg2rad(rot)
    x, y = (x * np.cos(r) + y * np.sin(r)) / sx, (-x * np.sin(r) + y * np.cos(r)) / sy
    ix, iy = np.floor((x + pivot[0]) * 8).astype(int), np.floor((y + pivot[1]) * 8).astype(int)
    ok = (ix >= 0) & (iy >= 0) & (ix < b.shape[1]) & (iy < b.shape[0])
    o = np.zeros((size, size, 4), np.uint8)
    o[ok] = b[iy[ok], ix[ok]]
    return despeck(o)


SHIRT = {'ZO': ('teal', 'teal1', None), 'ZC': ('rust', 'dusk2', 'cream1'), 'ZJ': ('cream0', 'cream1', 'dusk2')}


def balloon(a, r, shirt, fists):
    """灌氣：身體換成一顆球，頭被頂上去，腳被擠下來，手貼在兩側"""
    size, c = 190, 95
    neck, hip = HIP[1] - 18, HIP[1] - 3
    o = np.zeros((size, size, 4), np.uint8)
    cx, cy = c, c
    push = r - 8

    def paste(rows, dy, dx=0, cols=None):
        q = a.copy()
        m = np.zeros(a.shape[:2], bool)
        m[rows] = True
        if cols is not None:
            k = np.zeros_like(m)
            k[:, cols] = True
            m &= k
        q[~m] = 0
        ys, xs = np.nonzero(q[..., 3])
        o[ys + cy - (HIP[1] - 10) + dy, xs + cx - HIP[0] + dx] = q[ys, xs]
    paste(slice(hip, None), round(push * 0.8))
    y, x = np.mgrid[0:size, 0:size] + 0.5
    d = np.hypot((x - cx) / 1.08, y - cy)
    lit = np.hypot((x - cx + r * 0.32) / 1.08, y - cy + r * 0.3)
    spot = np.hypot((x - cx + r * 0.42) / 1.3, y - cy + r * 0.48)
    dark, base, stripe = shirt
    lay = [(d < r + 1, zc.rgb('ink0')), (d < r, dark), (lit < r * 1.06, base)]
    for m, col in lay:
        o[m & (d < r + 1)] = (*col, 255)
    if stripe:
        band = np.abs(y - cy - ((x - cx) / r) ** 2 * -3 - r * 0.15) < r * 0.14
        o[band & (d < r)] = (*stripe, 255)
    o[(spot < r * 0.16) & (d < r)] = (*zc.rgb('white'), 255)
    # 頭（連在一起的最大塊，加上舉著的手）；手被切掉的補兩個小拳頭
    top = a.copy()
    top[neck:] = 0
    keep = blobs(top)
    whole = [m for m in keep if m.sum() > 24]
    a = np.where(np.any(whole[:1] if fists else whole, axis=0)[..., None], a, 0).astype(np.uint8)
    paste(slice(0, neck), -push + 2)
    if fists:
        for side in (-1, 1):
            q = np.hypot(x - cx - side * (r + 2) * 1.02, y - cy + r * 0.3)
            for m, col in ((q < 4.6, 'ink0'), (q < 3.6, 'green1'), (np.hypot(x - cx - side * (r + 2) * 1.02 + 0.8, y - cy + r * 0.3 + 0.8) < 2.6, 'green2')):
                o[m] = (*zc.rgb(col), 255)
    return o


def build(frames_of):
    at = []
    for z, (back, front, thigh, shin, shoe) in LOOK.items():
        fr, look = frames_of(z), (thigh, shin, shoe)
        shirt = [s and zc.rgb(s) for s in SHIRT[z]]
        mid = (HIP[0], HIP[1] - 14)
        kicks = [body(fr[f'h{back + (i % 2)}'], KICKS[i], look)[0] for i in (0, 1)]
        for i in range(16):
            at.append((f'zsKo{z}f{i + 1}', *crop(turn(kicks[(i // 2) % 2], i * 22.5, 1, 1, 128, mid), 64)))
        yell = body(fr['h3'], SPREAD, look, splay=True)[0]  # 兩手張開尖叫：飛來、拍上去
        face = body(fr[f'h{front}'], SPREAD, look, True)[0]  # 昏了：撐不住、往下滑
        # 飛向鏡頭，越來越大
        for i, (r, s) in enumerate(((-34, 1.15), (26, 1.5), (-14, 1.95), (6, 2.4))):
            at.append((f'zsKo{z}c{i + 1}', *crop(turn(yell, r, s, s, 280, mid), 140)))
        # 拍扁、彈回、往下滑時拉長
        for i, (sx, sy) in enumerate(((3.05, 2.05), (2.6, 2.5), (2.75, 2.35), (2.6, 2.6), (2.5, 2.75))):
            at.append((f'zsKo{z}s{i + 1}', *crop(turn(yell if i < 3 else face, 0, sx, sy, 320, mid), 160)))
        # 倒栽蔥：整個人倒過來，只留髖部以上（切口在最下緣，錨點也在那裡）
        for i, legs in enumerate((KICKS[0], KICKS[1], SPREAD, KICKS[1])):
            up = turn(body(fr[f'h{back}'], legs, look, splay=i == 2)[0], 180 + (-8, 4, 8, -4)[i], 1, 1, 128, mid)
            cut = 64 - 14 + 5  # 倒過來後腰的高度
            up[cut:] = 0
            a, (ax, _) = crop(up, 64)
            at.append((f'zsKo{z}u{i + 1}', a, (ax, a.shape[0])))
        # 灌氣：身體中段越鼓越圓，兩手兩腳張開
        for i, k in enumerate((13, 18, 24, 30, 27)):
            at.append((f'zsKo{z}b{i + 1}', *crop(balloon(yell, k, shirt, z != 'ZJ'), 95)))
        puffed = balloon(yell, 17, shirt, z != 'ZJ')
        for i in range(8):
            at.append((f'zsKo{z}z{i + 1}', *crop(turn(puffed, i * 45, 0.94, 0.94, 190, (95, 95)), 95)))
        # 陀螺：繞直軸轉一圈，左右寬度照角度收放
        for i, (sx, lean) in enumerate(((1, 4), (0.62, 7), (0.26, 4), (-0.3, -4), (-0.66, -7), (-1, -4))):
            at.append((f'zsKo{z}t{i + 1}', *crop(turn(yell, lean, sx, 1.04, 128, mid), 64)))
        # 撞柱：側面壓成一片
        for i, (sx, sy) in enumerate(((0.42, 1.3), (0.62, 1.12), (0.54, 1.2))):
            at.append((f'zsKo{z}q{i + 1}', *crop(turn(yell, 0, sx, sy, 160, mid), 80)))
        hats = body(fr[f'h{back}'], KICKS[0], look)[1]
        if hats:
            ys, xs = np.nonzero(np.maximum.reduce([h[..., 3] for h in hats]))
            whole = np.maximum.reduce(hats)
            pivot = ((xs.min() + xs.max() + 1) / 2, (ys.min() + ys.max() + 1) / 2)
            for i in range(8):
                at.append((f'zsKo{z}p{i + 1}', *crop(turn(whole, i * 45, 1, 1, 64, pivot), 32)))
    return at


def sheet(at, path):
    rows = {}
    for k, a, c in at:
        rows.setdefault(k.rstrip('0123456789'), []).append((a, c))
    y, cells, W = 0, [], 0
    for k, v in rows.items():
        h = max(a.shape[0] for a, _ in v) + 4
        x = 0
        for a, _ in v:
            cells.append((x, y, a))
            x += a.shape[1] + 4
        W, y = max(W, x), y + h
    s = Image.new('RGB', (W, y), (58, 42, 90))
    for x, yy, a in cells:
        g = Image.fromarray(a)
        s.paste(g, (x, yy), g)
    s.save(path)
    return s.size


if __name__ == '__main__':
    import build_zombie_game as g
    at = build(g.act_frames)
    print(len(at), '張', round(sum(a.shape[0] * a.shape[1] for _, a, _ in at) * 4 / 1e6, 1), 'MB', sheet(at, sys.argv[1]))
