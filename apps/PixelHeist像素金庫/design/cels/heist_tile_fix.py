"""獎圖與整格牌動作關鍵格的切法（12-25，C 段收圖）。build_heist_inputs.cut_keys() 呼叫。

整格牌（W、V1–V3、D、K、A）：Codex 畫的長寬比和定稿不同（V1 高 56 點、A 高 40 點，格子只有 44），
鎖栓突出還會把整張縮窄。所以每一格先找出牌本身的外框，拉成 60×44，價格牌的線對到 PLATE；
落地、壓扁、彈起的位移由 MOVE 決定，不照原圖。
靜止圖一律改用動作圖的靜止格（REST）：靜止、落地、演出、待機是同一張，接起來不會跳。
"""
import numpy as np
from scipy import ndimage as nd

import heist_common as hc

W, H, M = 60, 44, 8  # 牌的點數、畫布四周留的空
TILES = ('W', 'V1', 'V2', 'V3', 'D', 'K', 'A')
REST = {'W': ('W-act', 1), 'V1': ('V1-open', 1), 'V2': ('V2-open', 1), 'V3': ('V3-open', 1),
        'D': ('D-land', 5), 'K': ('K-collect', 1), 'A': ('A-spin', 3)}
NCELL = {'W-act': 7, 'A-spin': 6}
PLATE = {'V1': 33, 'V2': 33, 'V3': 33, 'K': 30, 'W': 30}  # 價格牌從第幾列開始
# 橫向地標（60 點制）：原圖 → 目標。轉盤拉回正圓；A-land 的燈罩對到 A-spin 的寬度
XMARK = {'V1-lock': ((18, 43), (19.5, 41.5)), 'V1-open': ((19, 44), (20.5, 42.5)),
         'V2-lock': ((18, 43), (19, 42)), 'V2-open': ((19, 43), (20, 42)), 'A-land': ((16, 44.5), (13, 47))}
# 每格的外框（y0, x0, 高, 寬），相對靜止位置；沒列的就是靜止位置
DROP = {1: (-7, 7, 33, 45), 2: (-6, 0, H, W), 3: (3, 0, 42, W)}
MOVE = {f'{v}-lock': {**DROP, 7: (0, 1, H, W)} for v in ('V1', 'V2', 'V3')}
MOVE |= {c: {**DROP, 4: (-2, 0, H, W)} for c in ('D-land', 'K-land', 'A-land')}
_I = {n: i for i, n in enumerate(hc.NAMES)}
DARK = {'steel3': 'steel2', 'steel2': 'steel1', 'steel1': 'steel0', 'steel0': 'cloth0', 'cloth1': 'cloth0', 'cloth0': 'ink1', 'white': 'steel3',
        'gold1': 'gold0', 'gold0': 'orange1', 'orange2': 'orange1', 'orange1': 'orange0', 'orange0': 'red0', 'cream': 'gold0', 'skin1': 'skin0', 'skin0': 'orange0',
        'red0': 'ink1', 'purple2': 'purple1', 'purple1': 'purple0', 'purple0': 'ink1', 'marble1': 'marble0', 'marble0': 'purple0',
        'cyan2': 'cyan1', 'blue': 'cyan1', 'cyan1': 'cyan0', 'night1': 'night0', 'night0': 'ink1'}
SMOKE = {'white': 'cloth1', 'steel3': 'cloth1', 'marble1': 'cloth1', 'steel2': 'cloth1', 'steel1': 'cloth0', 'steel0': 'cloth0', 'cloth1': 'cloth0'}


def recolour(x, table):
    out = x.copy()
    for a, b in table.items():
        out[x == _I[a]] = _I[b]
    return out


def cells(code):
    a = hc.keyed(hc.SRC / 'batch2' / f'{code}.png')
    h, w = a.shape[:2]
    return [a[round(r * h / 2):round((r + 1) * h / 2), round(c * w / 4):round((c + 1) * w / 4)]
            for r, c in (divmod(i, 4) for i in range(NCELL.get(code, 8)))]


def box(a):
    """牌的外框。左右只看最下面一成，鎖栓和門不算"""
    m = a[..., 3] > 128
    lb, _ = nd.label(m)
    m = lb == np.argmax(np.bincount(lb.ravel())[1:]) + 1
    ys = np.nonzero(m.sum(1) > m.sum(1).max() * .3)[0]
    t, b = ys.min(), ys.max() + 1
    k = max(2, (b - t) // 10)
    xs = np.nonzero(m[b - 2 * k:b - k // 2].any(0))[0]
    return int(t), int(b), int(xs.min()), int(xs.max()) + 1


def plate_line(a, bx):
    """價格牌內側的上緣（60×44 制）：從牌底往上找第一條不同色的線"""
    t, b, l, r = bx
    col = hc.nearest(a[t:b, l + (r - l) * 45 // 100 - 3:l + (r - l) * 45 // 100 + 4, :3])
    h = b - t
    mid = np.bincount(col[int(h * .85):int(h * .9)].ravel()).argmax()
    for y in range(int(h * .85), int(h * .5), -1):
        if (col[y] != mid).mean() > .6:
            return (y + 1) / h * H
    raise ValueError('找不到價格牌的線')


def sample(a, ye, xe, ban):
    """ye、xe＝每列、每欄的取樣邊界（原圖座標）。alpha 過半才算有，顏色取眾數"""
    near, solid = hc.nearest(a[..., :3]), a[..., 3] > 128
    out = np.full((len(ye) - 1, len(xe) - 1), -1)
    ys, xs = np.round(ye).astype(int), np.round(xe).astype(int)
    banned = [_I[n] for n in ban]
    for r in range(out.shape[0]):
        y0, y1 = ys[r], max(ys[r + 1], ys[r] + 1)
        if y1 <= 0 or y0 >= a.shape[0]:
            continue
        for c in range(out.shape[1]):
            x0, x1 = xs[c], max(xs[c + 1], xs[c] + 1)
            if x1 <= 0 or x0 >= a.shape[1]:
                continue
            s = (slice(max(y0, 0), y1), slice(max(x0, 0), x1))
            op = near[s][solid[s]]
            if len(op) * 2 < (y1 - y0) * (x1 - x0):
                continue
            n = np.bincount(op, minlength=len(hc.COLS))
            n[banned] = 0
            out[r, c] = n.argmax() if n.any() else _I['ink0']
    return out


def ext(v, src, dst):
    """分段線性，頭尾往外延伸"""
    out = np.interp(v, src, dst)
    v = np.asarray(v, float)
    out = np.where(v < src[0], dst[0] + (v - src[0]), out)
    return np.where(v > src[-1], dst[-1] + (v - src[-1]), out)


def frame(code, a, i, plate, ban):
    """第 i 格 → 60×44 的牌放進 76×60 畫布"""
    sym = code[:-len(code.split('-')[-1]) - 1]
    t, b, l, r = box(a)
    dy, dx, h, w = MOVE.get(code, {}).get(i, (0, 0, H, W))
    # 畫布邊界 → 牌的 60×44 座標 → 地標還原成原圖比例 → 原圖座標
    v = (np.arange(H + 2 * M + 1) - M - dy) * H / h
    u = (np.arange(W + 2 * M + 1) - M - dx) * W / w
    if plate:
        v = ext(v, (0, PLATE[sym], H), (0, plate, H))
    if code in XMARK:
        s, d = XMARK[code]
        u = ext(u, (0, *d, W), (0, *s, W))
    return sample(a, t + v * (b - t) / H, l + u * (r - l) / W, ban)


def frames(code, ban):
    """一張動作圖 → 每格索引圖。C 段的個別修補也在這裡"""
    sym = code.split('-')[0]
    cs = cells(code)
    ri = REST[sym][1] if REST[sym][0] == code else 8
    plate = plate_line(cs[ri - 1], box(cs[ri - 1])) if sym in PLATE else None
    out = [frame(code, a, i + 1, plate, ban) for i, a in enumerate(cs)]
    if code in ('V2-lock', 'V3-lock'):  # 第 7 格：鎖栓縮回一半，才接得回靜止圖
        x = out[6]
        e = M + W + 1
        x[:, e:-3], x[:, -3:] = x[:, e + 3:].copy(), -1
    if sym in ('K', 'A'):
        rest = rest_tile(sym)
        ring = np.zeros(rest.shape, bool)
        ring[M:-M, M:-M] = True
        ring[M + 3:-M - 3, M + 3:-M - 3] = False
        for i, x in enumerate(out):
            if i + 1 not in MOVE.get(code, {}):  # 停在原位的格子：外框照靜止圖，不會每格毛邊不同
                x[ring | (rest < 0)] = rest[ring | (rest < 0)]
    if code == 'K-land':
        out[0][M - 7 + 22, M + 9:M + 7 + 43] = _I['cyan2']  # 縮小後消失的價格牌線
        out[4], out[6] = rest.copy(), rest.copy()
        out[5] = np.where(ring | (np.arange(rest.shape[0])[:, None] == M + 29), recolour(rest, {'cyan2': 'white'}), rest)
    if sym == 'A':
        out = [clean_a(x) for x in out]
    if code.endswith('-open'):  # 第 8 格＝第 7 格整體暗一階（價格牌不變），三種金庫一致
        x = recolour(out[6], DARK)
        x[M + PLATE[sym]:] = out[6][M + PLATE[sym]:]
        out[7] = x
    return out


def clean_a(x):
    """警報牌右下陰影裡的橘色雜點"""
    x = x.copy()
    s = x[:, M + 48:]
    s[s == _I['orange0']] = _I['red0']
    return x


def rest_tile(sym, ban=hc.GREENS):
    code, i = REST[sym]
    cs = cells(code)
    a = cs[i - 1]
    f = frame(code, a, i, plate_line(a, box(a)) if sym in PLATE else None, ban)
    return clean_a(f) if sym == 'A' else f


def smoke(i, x):
    """爆炸第 5 格起的煙：原圖太亮、像石頭，壓成炭灰"""
    return recolour(x, SMOKE) if i >= 5 else x
