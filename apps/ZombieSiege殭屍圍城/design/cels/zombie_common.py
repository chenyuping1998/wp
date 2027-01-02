"""Zombie Siege 收圖共用：路徑、色票（Lab 最近色）、去綠底、縮到點網格。從 Pixel Heist 的 heist_common.py 複製，只換路徑和色票。

色票定案檔：design/palette_zombie.json（12-27 定案 34 色；12-28 補 brick、rust、teal1、denim0、denim1、lime、slate、leaf，免得布料和鐵件跳色）。檔案存在就照檔案用；要重抽色先刪檔，再跑 zombie_batch1.py。
"""
import json
from pathlib import Path

import numpy as np
from PIL import Image

HERE = Path(__file__).resolve()
DESIGN = HERE.parents[1]
ROOT = HERE.parents[5]
SRC = DESIGN / 'source' / 'zombie-siege'
CUT = SRC / 'cut'
PROP = ROOT / 'proposals' / 'ZombieSiege殭屍圍城'
PAL_FILE = DESIGN / 'palette_zombie.json'

# 起始值照美術需求單 §1-2 與第 0、1 批實際用色；tune() 再移到各色像素的中位數
PRESET = {
    'ink0': '#1c0618', 'ink1': '#2e2436',
    'night0': '#3a1f5c', 'night1': '#5b2f86', 'night2': '#8a4a9e',
    'dusk0': '#c0506a', 'dusk1': '#f07a50', 'dusk2': '#ffa040',
    'green0': '#2a461c', 'green1': '#6a8a22', 'green2': '#a6c83a',
    'red0': '#a8141e', 'red1': '#fb2a24',
    'wood0': '#5a2a1a', 'wood1': '#9a5226', 'wood2': '#d0904c',
    'pink0': '#a01860', 'pink1': '#f04896',
    'gold0': '#a87010', 'gold1': '#fdc020', 'yellow': '#fff070',
    'skin0': '#c86848', 'skin1': '#f8a878',
    'steel0': '#40424e', 'steel1': '#6a7090', 'steel2': '#a4acc8',
    'blue0': '#3058b8', 'denim': '#5a7ab0', 'teal': '#1f6470',
    'cream0': '#cbb090', 'cream1': '#fbe6c4',
    'stone0': '#6a5878', 'stone1': '#9c80a4', 'white': '#fdfdfd',
}
GREENS = ('green0', 'green1', 'green2', 'lime', 'leaf')  # 綠底的圖禁用，免得邊緣殘留綠點
PINKS = ('pink0', 'pink1', 'night2')  # 洋紅底的圖禁用
PERSON_BAN = GREENS
KEEP = {'stone0', 'white', 'ink0', 'ink1', 'night0', 'green0'}  # night0 會被外框色拉黑


def hex2(v):
    return [int(v[k:k + 2], 16) for k in (1, 3, 5)]


import sys
PAL = dict(PRESET) if '--retune' in sys.argv or not PAL_FILE.exists() else json.loads(PAL_FILE.read_text(encoding='utf-8'))  # 重抽一律從起始值開始
NAMES = list(PAL)
COLS = np.array([hex2(v) for v in PAL.values()], float)


def lab(rgb):
    c = rgb / 255.0
    c = np.where(c > 0.04045, ((c + 0.055) / 1.055) ** 2.4, c / 12.92)
    xyz = c @ np.array([[0.4124, 0.2126, 0.0193], [0.3576, 0.7152, 0.1192], [0.1805, 0.0722, 0.9505]])
    xyz /= np.array([0.9505, 1.0, 1.089])
    f = np.where(xyz > 0.008856, np.cbrt(xyz), 7.787 * xyz + 16 / 116)
    return np.stack([116 * f[..., 1] - 16, 500 * (f[..., 0] - f[..., 1]), 200 * (f[..., 1] - f[..., 2])], -1)


PAL_LAB = lab(COLS)
LATER = ('brick', 'rust', 'teal1', 'denim0', 'denim1', 'lime', 'slate', 'leaf')  # 第 2 批中間格是照沒有這幾色的圖畫的


_LUT = {'key': None}


class first34:
    """with first34(): 只用 12-27 定案的 34 色（第 2 批中間格收圖用）"""
    def __enter__(self):
        global PAL_LAB
        self.keep = PAL_LAB
        PAL_LAB = PAL_LAB.copy()
        PAL_LAB[[NAMES.index(n) for n in LATER]] = 1e4

    def __exit__(self, *_):
        global PAL_LAB
        PAL_LAB = self.keep


def nearest(rgb):
    """最近色。先壓成每色版 6 位元查表，整張大圖也只算一次表"""
    key = PAL_LAB.tobytes()
    if _LUT['key'] != key:
        v = np.arange(64) * 4 + 2.0
        g = np.stack(np.meshgrid(v, v, v, indexing='ij'), -1).reshape(-1, 3)
        L = lab(g)
        _LUT['t'] = np.concatenate([((c[:, None, :] - PAL_LAB) ** 2).sum(-1).argmin(-1) for c in np.array_split(L, 16)])
        _LUT['key'] = key
    q = np.clip(np.asarray(rgb).astype(int), 0, 255) >> 2
    return _LUT['t'][(q[..., 0] << 12) | (q[..., 1] << 6) | q[..., 2]]


def tune(px, rounds=3, min_px=150):
    """每色移到對應像素的中位數，寫回 palette_zombie.json"""
    global COLS, PAL_LAB
    for _ in range(rounds):
        n = nearest(px)
        for i, name in enumerate(NAMES):
            sel = px[n == i]
            if name not in KEEP and len(sel) >= min_px:
                COLS[i] = np.median(sel, 0).round()
        PAL_LAB = lab(COLS)
    for i, name in enumerate(NAMES):
        PAL[name] = '#%02x%02x%02x' % tuple(int(v) for v in COLS[i])
    PAL_FILE.write_text(json.dumps(PAL, indent=1), encoding='utf-8')


def keyed(path, flat_bg=False):
    """綠底（或洋紅底）變透明，只去四邊看到的那種底色；flat_bg＝第 0 批的藍灰平底，從四邊灌進去"""
    a = np.array(Image.open(path).convert('RGBA')).astype(int)
    r, g, b = a[..., 0], a[..., 1], a[..., 2]
    if flat_bg:
        from scipy import ndimage as nd
        bg = np.median(a[:40, :, :3].reshape(-1, 3), 0)
        lb, _ = nd.label(np.abs(a[..., :3] - bg).max(2) < 14)
        edge = (set(lb[0]) | set(lb[-1]) | set(lb[:, 0]) | set(lb[:, -1])) - {0}
        mask = np.isin(lb, list(edge))
        big, n = nd.label(~mask)
        size = nd.sum(~mask, big, range(1, n + 1))
        mask = big != 1 + int(np.argmax(size))
    else:
        green = g - np.maximum(r, b) > 60
        magenta = np.minimum(r, b) - g > 120
        edge = np.zeros(green.shape, bool)
        edge[:4], edge[-4:], edge[:, :4], edge[:, -4:] = True, True, True, True
        mask = green if (green & edge).sum() >= (magenta & (r > 180) & (b > 180) & edge).sum() else magenta & (r > 180) & (b > 180)
    a[..., 3] = np.where(mask, 0, a[..., 3])
    return a.astype(np.uint8)


def bbox(a):
    ys, xs = np.nonzero(a[..., 3] > 128)
    return int(ys.min()), int(ys.max()) + 1, int(xs.min()), int(xs.max()) + 1


def grid(a, y0, y1, x0, x1, w, h, opaque=False, ban=()):
    """ban＝不准用的色名（綠底的圖禁 GREENS，免得邊緣殘留綠點，改成外框色）。區域 → w×h 點；alpha 過半才算有，顏色取對到色票後的眾數。超出圖的部分當透明"""
    sy, sx = (y1 - y0) / h, (x1 - x0) / w
    H, W = a.shape[:2]
    near = nearest(a[..., :3])
    solid = a[..., 3] > 128
    idx = np.full((h, w), -1, int)
    for r in range(h):
        ya = y0 + int(round(r * sy)); yb = max(ya + 1, y0 + int(round((r + 1) * sy)))
        for c in range(w):
            xa = x0 + int(round(c * sx)); xb = max(xa + 1, x0 + int(round((c + 1) * sx)))
            if ya < 0 or xa < 0 or yb > H or xb > W:
                ya2, yb2, xa2, xb2 = max(ya, 0), min(yb, H), max(xa, 0), min(xb, W)
                if yb2 <= ya2 or xb2 <= xa2:
                    continue
            else:
                ya2, yb2, xa2, xb2 = ya, yb, xa, xb
            blk = near[ya2:yb2, xa2:xb2]
            op = blk.ravel() if opaque else blk[solid[ya2:yb2, xa2:xb2]]
            if len(op) == 0 or (not opaque and len(op) * 2 < (yb - ya) * (xb - xa)):
                continue
            cnt = np.bincount(op, minlength=len(COLS))
            for name in ban:
                cnt[NAMES.index(name)] = 0
            idx[r, c] = cnt.argmax() if cnt.any() else NAMES.index('ink0')
    return idx


def to_rgba(idx):
    out = np.zeros(idx.shape + (4,), np.uint8)
    m = idx >= 0
    out[m, :3] = COLS[idx[m]].astype(np.uint8)
    out[m, 3] = 255
    return out


def rgb(name):
    return tuple(hex2(PAL[name]))


def save(rgba, path):
    path.parent.mkdir(parents=True, exist_ok=True)
    Image.fromarray(rgba).save(path)
