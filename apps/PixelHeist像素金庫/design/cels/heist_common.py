"""Pixel Heist 收圖共用：路徑、34 色色票（Lab 最近色）、去綠底、縮到點網格。做法同 KO Arcade 的 ko_batch0/ko_batch1。

色票定案檔：design/palette_heist.json。檔案存在就照檔案用；要重抽色先刪檔，再跑 heist_batch1.py。
"""
import json
from pathlib import Path

import numpy as np
from PIL import Image

HERE = Path(__file__).resolve()
DESIGN = HERE.parents[1]
ROOT = HERE.parents[5]
SRC = DESIGN / 'source' / 'pixel-heist'
CUT = SRC / 'cut'
PROP = ROOT / 'proposals' / 'PixelHeist像素金庫'
PAL_FILE = DESIGN / 'palette_heist.json'

# 起始值：第 0、1 批 k-means（44 群）看出來的色階；tune() 再移到各色像素的中位數
PRESET = {
    'ink0': '#0c030e', 'ink1': '#241c36', 'cloth0': '#3b344f', 'cloth1': '#575473',
    'steel0': '#374260', 'steel1': '#4a6084', 'steel2': '#7582a0', 'steel3': '#bcc1d9', 'white': '#fdfdfd',
    'night0': '#211544', 'night1': '#312e6c', 'marble0': '#8163b2', 'marble1': '#b49ad8',
    'purple0': '#5e1668', 'purple1': '#a02cb8', 'purple2': '#e238fc',
    'cyan0': '#013c46', 'cyan1': '#1d7b8c', 'cyan2': '#48e7fb', 'blue': '#01a4f3',
    'red0': '#4a1018', 'red1': '#a00c18', 'red2': '#fb1d1d',
    'orange0': '#983e1c', 'orange1': '#d85c08', 'orange2': '#fc8a16',
    'gold0': '#fdac03', 'gold1': '#fedb21', 'cream': '#fee9a6',
    'skin0': '#e08a56', 'skin1': '#fcab69', 'green': '#3aa060', 'green0': '#146432', 'green2': '#78dc90',
}
assert len(PRESET) == 34  # 12-24 A 段收圖後加深、淺綠：L3 和鈔票只有一階綠會變成平的
GREENS = ('green', 'green0', 'green2')
# 人物禁用 red1：深橘會被對成它，帽子和護膝每格都閃紅點；邊光用 red2 不受影響
PERSON_BAN = (*GREENS, 'red1')
KEEP = {*GREENS, 'white', 'orange0'}  # 還沒有素材可抽，或不該漂移的色（orange0 會被警報的紅拉走，木門和帽子陰影就變紅）


def hex2(v):
    return [int(v[k:k + 2], 16) for k in (1, 3, 5)]


PAL = json.loads(PAL_FILE.read_text(encoding='utf-8')) if PAL_FILE.exists() else dict(PRESET)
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


_LUT = {'key': None}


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
    """每色移到對應像素的中位數，寫回 palette_heist.json"""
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
            idx[r, c] = cnt.argmax() if cnt.any() else NAMES.index('orange0' if 'red1' in ban and (op == NAMES.index('red1')).any() else 'ink0')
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
