"""人物關鍵格切好後的修補（12-25，B 段收圖）。build_heist_inputs.cut_keys() 每格都會呼叫 fix()。

1. 站姿格（I0）換成定稿，動作之間才接得起來
2. 腳底離地 5 點以內的貼回第 186 列（真的跳起來的不動）
3. 衣服上 3 點以內的雜點補平，免得每格閃
4. 開鎖高手右側的橘色邊光統一成警報紅
5. 腳踩地的格子左右對齊站姿（鞋子對鞋子）
6. PATCH：個別格子的錯（座標是 176×196 畫布）
"""
import numpy as np
from PIL import Image
from scipy import ndimage as nd

import heist_common as hc

FOOT = 186
FLAT = ('purple0', 'purple1', 'cloth0', 'cloth1', 'steel0', 'steel1', 'steel2', 'orange1', 'orange2', 'cyan2', 'ink1')
PACK = {'purple2': 'cloth1', 'purple1': 'cloth0', 'purple0': 'ink1', 'marble1': 'cloth1', 'steel3': 'cloth1', 'marble0': 'cloth0'}
TUBE = ('cyan0', 'cyan1', 'cyan2')
# (代號, 第幾格): [(動作, (x0, y0, x1, y1), 參數)]；座標以那一格的外框左上角起算，重切也不會跑掉
PATCH = {
    ('HK-win-big', 4): [('map', (13, 78, 24, 117), PACK)],        # 筆電已在手上，背包那台拿掉
    ('HK-win-big', 5): [('map', (0, 52, 9, 95), PACK)],
    ('HK-win-big-low', 4): [('map', (18, 58, 44, 96), PACK)],
    ('HK-grand', 2): [('map', (40, 40, 53, 54), {'orange0': 'ink1', 'red0': 'ink1', 'orange1': 'ink1', 'skin0': 'ink1'})],
    ('HK-sigh', 2): [('map', (24, 88, 34, 98), {'orange0': 'cloth0', 'red0': 'cloth0', 'skin0': 'cloth0', 'orange1': 'cloth0'})],
    ('LS-dynamite', 3): [('tube', (0, 38, 22, 52), None)],        # 多出來的一截聽診器管
    ('LS-dynamite', 5): [('tube', (62, 38, 90, 52), None)],
    ('LS-win-big-low', 3): [('tube', (0, 44, 9, 64), None)],
    ('LS-grand', 6): [('flip', (48, 20, 90, 38), None)],          # 閉眼像微笑的嘴：改成往上彎
}
# 護目鏡移植：(代號, 第幾格): 相對第 6 格的位移（畫布座標）
GOGGLES = {('DM-grand', 4): (3, -9), ('DM-grand', 5): (0, -2)}
LIFT = {('LS-win-big', 4): 10}  # 姿勢是跳起、圖上卻貼地：補離地高度
GOGGLE_BOX = (85, 77, 108, 91)
_I = {n: i for i, n in enumerate(hc.NAMES)}


def index(f):
    out = np.full(f.shape[:2], -1)
    for i, c in enumerate(hc.COLS.astype(int)):
        out[(f[..., 3] > 0) & (f[..., :3] == c).all(-1)] = i
    return out


def despeckle(x):
    flat = {_I[n] for n in FLAT}
    keep = {_I['white'], _I['cream'], -1}
    for c in np.unique(x):
        if c in keep:
            continue
        lb, n = nd.label(x == c)
        if not n:
            continue
        size = np.bincount(lb.ravel())
        for k, sl in enumerate(nd.find_objects(lb), 1):
            if size[k] > 3:
                continue
            ys, xs = np.nonzero(lb[sl] == k)
            pts = {(y + sl[0].start, z + sl[1].start) for y, z in zip(ys, xs)}
            ring = {(y + a, z + b) for y, z in pts for a in (-1, 0, 1) for b in (-1, 0, 1)} - pts
            v = [x[y, z] if 0 <= y < x.shape[0] and 0 <= z < x.shape[1] else -1 for y, z in ring]
            top = max(set(v), key=v.count)
            if top in flat and v.count(top) >= .8 * len(v):
                for y, z in pts:
                    x[y, z] = top
    return x


def rim_red(x):
    """開鎖高手：右緣 3 點內的橘 → 警報紅；臉和火焰旁邊的不動"""
    solid = x >= 0
    warm = np.isin(x, [_I['skin0'], _I['orange1'], _I['orange2'], _I['orange0']])
    edge = np.zeros_like(solid)
    for d in (1, 2, 3):
        edge[:, :-d] |= ~solid[:, d:]
    near = nd.binary_dilation(np.isin(x, [_I['skin1'], _I['gold0'], _I['gold1'], _I['white']]), iterations=2)
    x[warm & edge & ~near] = _I['red2']
    return x


def patch(x, ops):
    ys, xs = np.nonzero(x >= 0)
    oy, ox = ys.min(), xs.min()
    for op, (x0, y0, x1, y1), arg in ops:
        s = (slice(oy + y0, oy + y1), slice(ox + x0, ox + x1))
        v = x[s]
        if op == 'map':
            src = v.copy()
            for a, b in arg.items():
                v[src == _I[a]] = _I[b]
        elif op == 'tube':
            v[np.isin(v, [_I[n] for n in TUBE])] = -1
            body = nd.binary_dilation((x >= 0) & (x != _I['ink0']), np.ones((3, 3)))
            v[(v == _I['ink0']) & ~body[s]] = -1
            bare = nd.binary_dilation(x < 0)[s] & (v >= 0) & (v != _I['ink0'])
            v[bare] = _I['ink0']
        elif op == 'flip':
            skin = nd.binary_fill_holes(np.isin(v, [_I['skin0'], _I['skin1']]))
            lid = skin & ~np.isin(v, [_I['skin0'], _I['skin1']])
            yy, xx = np.nonzero(lid)
            if len(yy):
                v[lid] = _I['skin1']
                v[yy.max() + yy.min() - yy, xx] = _I['ink0']
    return x


def align_x(x, ref):
    """鞋子和站姿重疊 85% 以上才算踩在原地，移到重疊最多的位置；移了會出畫布就不動"""
    b = x[FOOT - 20:FOOT] >= 0
    best = max(((np.roll(b, d, 1) & ref).sum() / max(1, (np.roll(b, d, 1) | ref).sum()), -abs(d), d) for d in range(-10, 11))
    d = best[2]
    cols = np.nonzero((x >= 0).any(0))[0]
    if best[0] < .85 or not d or cols.min() + d < 1 or cols.max() + d > x.shape[1] - 2:
        return x
    return np.roll(x, d, 1)


def goggles(x, src, d):
    x0, y0, x1, y1 = GOGGLE_BOX
    g = src[y0:y1, x0:x1]
    glass = np.isin(g, [_I[n] for n in ('steel2', 'steel3', 'marble0', 'marble1', 'white')])
    lb, n = nd.label(glass, np.ones((3, 3)))
    glass = lb == np.argmax(np.bincount(lb.ravel())[1:]) + 1
    m = nd.binary_fill_holes(nd.binary_dilation(glass)) & (g >= 0)
    t = x[y0 + d[1]:y1 + d[1], x0 + d[0]:x1 + d[0]]
    t[m] = g[m]
    rim = nd.binary_dilation(m, np.ones((3, 3))) & (t < 0)
    t[rim] = _I['ink0']
    return x


def fix(code, i, f, pose, sheet=None):
    who = code[:2]
    h, w = f.shape[:2]
    if pose.startswith('I0'):
        ref = np.array(Image.open(hc.CUT / f'{who}.png').convert('RGBA'))
        if who == 'LS':
            ref = hc.to_rgba(rim_red(index(ref)))
        out = np.zeros_like(f)
        x = (w - ref.shape[1]) // 2
        out[FOOT - ref.shape[0]:FOOT, x:x + ref.shape[1]] = ref
        return out
    x = index(f)
    if who != 'LS':  # 綠幕殘留的暗青點；這兩人身上沒有青色
        x[np.isin(x, [_I[n] for n in TUBE])] = _I['ink0']
    low = np.nonzero((x >= 0).any(1))[0].max() + 1
    if low != FOOT and abs(low - FOOT) <= 5:
        x = np.roll(x, FOOT - low, 0)
    ref = np.array(Image.open(hc.CUT / f'{who}.png').convert('RGBA'))[-20:, :, 3] > 0
    ref = np.pad(ref, ((0, 0), ((w - ref.shape[1]) // 2, w - ref.shape[1] - (w - ref.shape[1]) // 2)))
    if (code, i) in GOGGLES and sheet is not None:
        x = goggles(x, index(sheet[5]), GOGGLES[code, i])
    x = align_x(despeckle(x), ref)
    if who == 'LS':
        x = rim_red(x)
    if (code, i) in PATCH:
        x = patch(x, PATCH[code, i])
    x = np.roll(x, -LIFT.get((code, i), 0), 0)
    return hc.to_rgba(x)
