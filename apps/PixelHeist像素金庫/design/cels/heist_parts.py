"""D 段機制件與特效（12-25）→ cut/<代號>/k01…k08.png、cut/HS-frame.png、cut/GR-door-*.png

    python design/cels/heist_parts.py [代號 …]

這幾張不補中間格，8 格全畫，所以不走 build_heist_inputs.py。
"""
import sys

import numpy as np
from PIL import Image

import heist_common as hc

B2 = hc.SRC / 'batch2'
_I = {n: i for i, n in enumerate(hc.NAMES)}


def keyed(code):
    """→ 每個原圖像素的色號，-1＝透明。最近色會選錯的地方照原圖的明暗階指定"""
    a = hc.keyed(B2 / f'{code}.png')
    rgb = a[..., :3].astype(int)
    r, g, b = rgb[..., 0], rgb[..., 1], rgb[..., 2]
    L = rgb @ np.array([.299, .587, .114])
    n = hc.nearest(rgb)

    def put(mask, name):
        n[mask] = _I[name]
    if code == 'fx-cash':  # 三階亮綠：紙面、紙邊、暗邊
        gr = g - np.maximum(r, b) > 40
        put(gr, 'green'); put(gr & (r >= 125), 'green2'); put(gr & (g < 212) & (r < 80), 'green0')
        put(~gr, 'ink0')
    if code == 'HS-bag':
        for x, y in (('steel0', 'cloth0'), ('steel1', 'cloth1'), ('night0', 'ink1'), ('night1', 'cloth0'), ('green', 'ink0'), ('green0', 'ink0'), ('green2', 'ink0')):
            n[n == _I[x]] = _I[y]
        pk = (r - g > 70) & (b - g > 25)  # 粉紅寶石：色票沒有粉紅，用珠寶盒那顆紫寶石的亮紫
        put(pk, 'purple2'); put(pk & (L < 105), 'purple1'); put((r > 225) & (b > 190) & (g > 140) & (r - g > 15), 'white')
    if code == 'GR-door':  # 鋼板三階：148／112／85，中間那階剛好卡在 steel1、steel2 正中間
        st = np.isin(n, [_I[f'steel{k}'] for k in range(3)])
        t, b2, l, r2 = hc.bbox(a)
        yy, xx = (np.arange(a.shape[0]) - t) / (b2 - t) * 192, (np.arange(a.shape[1]) - l) / (r2 - l) * 320
        st &= ((yy > 34) & (yy < 156))[:, None] & ((xx > 32) & (xx < 288))[None]  # 只管門板，外框照最近色
        put(st & (L > 130), 'steel2'); put(st & (L <= 130) & (L > 98), 'steel1'); put(st & (L <= 98), 'steel0')
    n[a[..., 3] <= 128] = -1
    return n


def cells(code):
    a = keyed(code)
    h, w = a.shape[:2]
    return [a[round(r * h / 2):round((r + 1) * h / 2), round(c * w / 4):round((c + 1) * w / 4)] for r, c in (divmod(i, 4) for i in range(8))]


def grid(n, y0, x0, k, kx, w, h):
    """一點＝k×kx px。實心過半才算有，顏色取眾數"""
    ye = np.round(y0 + np.arange(h + 1) * k).astype(int)
    xe = np.round(x0 + np.arange(w + 1) * kx).astype(int)
    P = max(0, -ye[0], -xe[0], ye[-1] - n.shape[0], xe[-1] - n.shape[1]) + 1
    n = np.pad(n, P, constant_values=-1)[ye[0] + P:ye[-1] + P, xe[0] + P:xe[-1] + P]
    ids = [i for i in np.unique(n) if i >= 0]
    cnt = np.stack([np.add.reduceat(np.add.reduceat((n == i).astype(int), ye[:-1] - ye[0], 0), xe[:-1] - xe[0], 1) for i in ids])
    area = np.diff(ye)[:, None] * np.diff(xe)[None]
    return np.where(cnt.sum(0) * 2 >= area, np.array(ids)[cnt.argmax(0)], -1)


def cut(n, k, cx, y_ref, w, h, row):
    """k＝一點幾 px；cx 對到畫布正中，y_ref 對到第 row 列的上緣"""
    return grid(n, y_ref - row * k, cx - w / 2 * k, k, k, w, h)


def bag():
    """畫布 64×56，袋底第 53 列；袋身寬 52 點，四級同一比例"""
    out = []
    for c in cells('HS-bag'):
        m = c >= 0
        mid = c.shape[1] // 2
        bottom = np.nonzero(m[:, mid - 60:mid - 20].any(1))[0].max() + 1  # 掉出來的金條比袋底低，不算
        xs = np.nonzero(m[bottom - 90:bottom - 50].any(0))[0]
        out.append(cut(c, 344 / 52, (xs.min() + xs.max() + 1) / 2, bottom, 64, 56, 53))
    return out


def ring(m):
    """大轉盤的圓心、半徑（把手的凸起不算）"""
    ys, xs = np.nonzero(m)
    cy, cx = (ys.min() + ys.max()) / 2, (xs.min() + xs.max()) / 2
    t = np.arange(72) * np.pi / 36
    rr = np.arange(100, 200)
    for _ in range(6):
        y, x = (cy + np.outer(np.sin(t), rr)).astype(int), (cx + np.outer(np.cos(t), rr)).astype(int)
        ok = (y >= 0) & (y < m.shape[0]) & (x >= 0) & (x < m.shape[1])
        hit = ok & m[np.clip(y, 0, m.shape[0] - 1), np.clip(x, 0, m.shape[1] - 1)]
        R = (hit * rr).max(1)
        s = R < np.percentile(R, 45)
        dx, dy, r = np.linalg.lstsq(np.c_[np.cos(t[s]), np.sin(t[s]), np.ones(s.sum())], R[s], rcond=None)[0]
        cx, cy = cx + dx, cy + dy
    return cx, cy, r


def angle(m, cx, cy, r):
    """五根輪輻的角度（順時針，0–72）"""
    ys, xs = np.nonzero(m)
    s = np.hypot(ys - cy, xs - cx) > r * 1.02
    return np.degrees(np.angle(np.exp(5j * np.arctan2(xs[s] - cx, cy - ys[s])).sum())) / 5


def wheel():
    """畫布 96×96，圓心在正中，圈半徑 41 點；角度校到 0、9、18…63 度，接回第 1 格也是 9 度"""
    out = []
    for i, c in enumerate(cells('GR-wheel')):
        x, y, r = ring(c >= 0)
        d = (9 * i - angle(c >= 0, x, y, r) + 36) % 72 - 36
        c = np.array(Image.fromarray(c.astype(np.int32)).rotate(-d, Image.NEAREST, center=(x, y), fillcolor=-1))
        print(f'  轉盤 {i + 1}：校正 {d:+.1f} 度')
        out.append(cut(c, r / 41, x + .5, y + .5, 96, 96, 48))
    return out


def dust():
    """畫布 64×32，地面第 31 列。黑外框加灰球看起來是石頭：外框改灰，後半逐格變暗散掉"""
    out = []
    for i, c in enumerate(cells('fx-dust')):
        x = cut(c, 6.1, c.shape[1] / 2, 340 if i == 2 else 331, 64, 32, 31)
        L = np.full(x.shape, -1)
        L[x >= 0] = (hc.COLS @ [.299, .587, .114])[x[x >= 0]]
        ramp = ('cloth1', 'steel2', 'steel3') if i < 4 else ('cloth0', 'cloth1', 'steel2') if i < 6 else ('steel0', 'cloth0', 'cloth1')
        for lo, hi, name in ((0, 60, ramp[0]), (60, 150, ramp[1]), (150, 256, ramp[2])):
            x[(L >= lo) & (L < hi)] = _I[name]
        out.append(x)
    return out


def cash():
    return [cut(c, 6.25, c.shape[1] / 2, 233, 64, 64, 32) for c in cells('fx-cash')]


def frame():
    """和 cut/frame.png 同樣 93×93、同樣的取樣，兩個框可以直接對換"""
    n = keyed('HS-frame')
    ys, xs = np.nonzero(n >= 0)
    t, l = ys.min(), xs.min()
    x = grid(n, t, l, (1254 - t) / 93, (1254 - l) / 93, 93, 93)
    line(x, (3, 4, 5, 11, 12, 13), slice(26, 93))
    line(x.T, (2, 3, 4, 10, 11, 12), slice(26, 93))
    return x


def line(x, rows, cols):
    """直線整條同色，去掉取樣的雜點"""
    for r in rows:
        v = x[r, cols]
        x[r, cols] = np.bincount(v + 1).argmax() - 1


def door():
    """320×192＝整個盤面。GR-door-l、GR-door-r 是左右兩扇，由程式往中間關"""
    n = keyed('GR-door')
    ys, xs = np.nonzero(n >= 0)
    t, b, l, r = ys.min(), ys.max() + 1, xs.min(), xs.max() + 1
    x = grid(n, t, l, (b - t) / 192, (r - l) / 320, 320, 192)
    line(x, (6, 7, 8, *range(19, 25), 168, 169, *range(181, 189)), slice(33, 287))
    for cols in (slice(36, 153), slice(168, 284)):
        line(x, (6, 7, 8, *range(19, 36), *range(156, 170), *range(181, 189)), cols)
    for cols in (slice(33, 158), slice(161, 287)):
        line(x, (*range(27, 31), *range(161, 165)), cols)
    line(x.T, (6, 7, 8, *range(19, 34), *range(286, 301), *range(311, 316)), slice(36, 154))
    for rows in (slice(36, 62), slice(131, 155)):
        line(x.T, range(153, 168), rows)
    # 轉盤孔挖大到圈的內緣，輪輻間才不會露出碎金點；外圍透明處補黑，關門後不會透出後面的牌
    yy, xx = np.mgrid[:192, :320]
    x[np.hypot(yy - 95.5, xx - 159.5) < 31.5] = _I['ink0']
    x[x < 0] = _I['ink0']
    hc.save(hc.to_rgba(x[:, :160]), hc.CUT / 'GR-door-l.png')
    hc.save(hc.to_rgba(x[:, 160:]), hc.CUT / 'GR-door-r.png')
    return x


def main(codes):
    for code, fn in (('HS-bag', bag), ('GR-wheel', wheel), ('fx-dust', dust), ('fx-cash', cash), ('HS-frame', frame), ('GR-door', door)):
        if codes and code not in codes:
            continue
        x = fn()
        if not isinstance(x, list):
            hc.save(hc.to_rgba(x), hc.CUT / f'{code}.png')
            print(code, x.shape)
            continue
        for i, f in enumerate(x):
            m = f >= 0
            edge = [n for n, e in (('上', m[0]), ('下', m[-1]), ('左', m[:, 0]), ('右', m[:, -1])) if e.any()]
            hc.save(hc.to_rgba(f), hc.CUT / code / f'k{i + 1:02d}.png')
            if edge or not m.any():
                print(code, i + 1, '碰邊' + ''.join(edge) if m.any() else '空的')
        print(code, len(x), x[0].shape)


if __name__ == '__main__':
    main(sys.argv[1:])
