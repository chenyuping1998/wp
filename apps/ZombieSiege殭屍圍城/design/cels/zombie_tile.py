"""盤面靜止圖與百搭（12-28）。build_zombie_inputs 呼叫。

- 獎圖、倖存者、殭屍的靜止圖一律用動作圖的靜止格（REST），靜止→落地→中獎接起來才不會變大變小。
- W：生圖不是 15:11，等比縮到 44 點高，再重複素色直行補到 60 點寬；眼睛的叉用手點。
- W-stick：靜止牌＋從生圖取的膠帶，由程式組 8 張。
"""
import numpy as np

import zombie_common as zc

I = {n: i for i, n in enumerate(zc.NAMES)}
REST = {**{f'SV{w}': (f'SV{w}-act', 1) for w in ('SH', 'CH', 'CR')}, **{z: (f'{z}-land', 8) for z in ('ZO', 'ZC', 'ZJ')},
        **{s: (f'{s}-act', 1) for s in ('H1', 'H2', 'H3', 'H4', 'L1', 'L2', 'L3', 'L4', 'S')}}
X5 = np.array([[1, 0, 0, 0, 1], [0, 1, 0, 1, 0], [0, 0, 1, 0, 0], [0, 1, 0, 1, 0], [1, 0, 0, 0, 1]], bool)


def rest_crop(frame, sym):
    """動作畫布 → 60×44（貼底）或 42×42（置中）"""
    H, W = frame.shape[:2]
    if sym[:2] in ('SV', 'ZO', 'ZC', 'ZJ'):
        y, x, h, w = H - (H - 44) // 2 - 44, (W - 60) // 2, 44, 60
    else:
        y, x, h, w = (H - 42) // 2, (W - 42) // 2, 42, 42
    return frame[y:y + h, x:x + w]


def wild(grid, path):
    a = zc.keyed(path)
    t, b, l, r = zc.bbox(a)
    k = (b - t) / 44
    w = round((r - l) / k)
    f = grid(zc.nearest(a[..., :3]), a[..., 3] > 128, t, l, k, w, 44, zc.PINKS)
    left = (60 - w) // 2
    # 第 4 行是框內的素色底板：左右各補幾行
    f = np.concatenate([f[:, :4], np.repeat(f[:, 4:5], left, 1), f[:, 4:-4], np.repeat(f[:, -5:-4], 60 - w - left, 1), f[:, -4:]], 1)
    # 外框、奶油內線、下方留白牌重畫成乾淨的直線
    f[0], f[-1], f[:, 0], f[:, -1] = (I['ink0'],) * 4
    f[1, 1:-1], f[-2, 1:-1], f[1:-1, 1], f[1:-1, -2] = (I['cream1'],) * 4
    f[35:42, 2:58] = np.where(f[35:42, 2:58] == I['lime'], I['ink0'], f[35:42, 2:58])
    return eyes(f)


def eyes(f):
    """兩個白眼球各點一個 5×5 的叉"""
    from scipy import ndimage as nd
    white = np.isin(f, [I['cream1'], I['white']])
    m = nd.binary_closing(np.pad(white, 3), iterations=2)[3:-3, 3:-3]
    m[:12], m[30:], m[:, :12], m[:, -12:] = False, False, False, False
    lb, n = nd.label(nd.binary_opening(m, np.ones((3, 3))))
    size = nd.sum(m, lb, range(1, n + 1))
    for j in np.argsort(-size)[:2] + 1:
        ys, xs = np.nonzero(lb == j)
        cy, cx = int(round((ys.min() + ys.max()) / 2)), int(round((xs.min() + xs.max()) / 2))
        f[lb == j] = I['cream1']
        s = f[cy - 2:cy + 3, cx - 2:cx + 3]
        s[X5] = I['ink0']
    return f


def scaled(f, h, w):
    y = ((np.arange(h) + .5) * f.shape[0] / h).astype(int)
    x = ((np.arange(w) + .5) * f.shape[1] / w).astype(int)
    return f[np.ix_(y, x)]


def put(canvas, f, cy, cx):
    h, w = f.shape
    y, x = round(cy - h / 2), round(cx - w / 2)
    s = canvas[y:y + h, x:x + w]
    s[f >= 0] = f[f >= 0]
    return canvas


def strip():
    """左上角的膠帶 13×13：灰色斜條、兩端鋸齒"""
    n = 13
    y, x = np.mgrid[:n, :n]
    d, s = x - y, x + y - (n - 1)  # s＝離斜條中線、d＝沿著斜條
    out = np.full((n, n), -1)
    body = (np.abs(s) <= 4) & (np.abs(d) <= 11)
    out[body] = I['ink0']
    core = (np.abs(s) <= 3) & (np.abs(d) <= 9)
    out[core] = I['steel2']
    out[core & (s >= 2)] = I['steel1']
    out[core & (s <= -3)] = I['white']
    return out


def stick(W):
    """8 張，畫布 84×68：靜止 → 壓扁 → 彈大 → 左上膠帶 → 右上 → 下兩角 → 壓平 → 定格"""
    T = strip()
    corner = [(T, 17, 17), (T[:, ::-1], 17, 67), (T[::-1], 51, 17), (T[::-1, ::-1], 51, 67)]
    plan = [(44, 60, 0), (40, 64, 0), (48, 64, 0), (43, 59, 1), (45, 61, 2), (43, 59, 4), (42, 58, 4), (44, 60, 4)]
    out = []
    for h, w, n in plan:
        c = put(np.full((68, 84), -1), scaled(W, h, w), 34, 42)
        for t, y, x in corner[:n]:
            put(c, t, y, x)
        out.append(c)
    return out
