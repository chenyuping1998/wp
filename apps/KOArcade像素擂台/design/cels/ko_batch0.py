"""KO Arcade batch 0: direction sheets (C candidates, chosen by the user 12-18) onto the art grid.

source  proposals/KOArcade像素擂台/cels/batch0/<name>-c.png  (1254 px "pixel style" renders, ~8 px per fake pixel)
-> one scale per drawing so the standing figure is HEIGHT art pixels tall (fighters 150, boss 225)
-> per block: alpha by majority, colour = mode of the block's pixels mapped to the 32-colour preset palette
   (KOARCADE_美術需求單 §1-2)
-> strip the generator's neon halo: border pixels in the pink / cyan ramps that sit outside an ink outline
-> canvas 160x160 (boss 240x240), feet on y=150 (boss 230), centred
-> design/source/batch0/<name>.png (1x) and a lineup preview proposals/.../cels/batch0/lineup_c.png (x4)
"""
from pathlib import Path

import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parents[5]
SRC = ROOT / 'proposals' / 'KOArcade像素擂台' / 'cels' / 'batch0'
OUT = Path(__file__).resolve().parents[1] / 'source' / 'batch0'

PALETTE = {
    'ink': ['#0c0a18', '#1c1430'],
    'night': ['#1e1e48', '#2e3470', '#46549a'],
    'pink': ['#7a1450', '#d02a7c', '#ff6cb4'],
    'cyan': ['#0a5a6e', '#14a8b8', '#6ef0f0'],
    'orange': ['#7a3a10', '#d07020', '#ffb04a'],
    'red': ['#8a1a1a', '#d83a2a'],
    'green': ['#1e7a3a', '#5ad65a'],
    'gold': ['#8a5a14', '#d09a2a', '#ffe068'],
    'skin': ['#5e3020', '#b8744a', '#f0c08a'],
    'steel': ['#3a3e50', '#6e7488', '#b4bacc'],
    'cloth': ['#d8ccb0', '#fff4e0'],
    'concrete': ['#2a2830', '#4a4650', '#787480'],
}
NAMES = [(g, i) for g, cs in PALETTE.items() for i in range(len(cs))]
COLS = np.array([[int(c[k:k + 2], 16) for k in (1, 3, 5)] for cs in PALETTE.values() for c in cs], float)
assert len(COLS) == 32

def tune_palette(rounds=3, min_px=400):
    """Batch 0 sampling (§1-2 says: sample the delivered art, then lock): each preset colour moves to the median
    of the source pixels that map to it, over all four C drawings. Colours with fewer than min_px samples (the
    background ramps: night, green, gold, concrete...) stay as preset until the scenes arrive."""
    global COLS, PAL_LAB
    px = []
    for name, *_ in FIGURES:
        a = np.array(Image.open(SRC / f'{name}-c.png').convert('RGBA'))[::3, ::3].reshape(-1, 4)
        px.append(a[a[:, 3] > 200][:, :3].astype(float))
    px = np.concatenate(px)
    for _ in range(rounds):
        n = nearest(px)
        for i in range(32):
            sel = px[n == i]
            if len(sel) >= min_px and NAMES[i][0] not in ('night', 'green', 'gold'):
                COLS[i] = np.median(sel, 0).round()
        PAL_LAB = lab(COLS)
    return {f'{g}{k}': '#%02x%02x%02x' % tuple(int(v) for v in COLS[i]) for i, (g, k) in enumerate(NAMES)}


NEON = {n for n, (g, _) in enumerate(NAMES) if g in ('pink', 'cyan')}

FIGURES = [  # name, art height, canvas, feet y
    ('drunken-master', 150, 160, 150),
    ('wrestler', 150, 160, 150),
    ('boxing-robot', 150, 160, 150),
    ('mecha-boss', 225, 240, 230),
]


def lab(rgb):
    """sRGB 0-255 -> CIE Lab, so the nearest palette colour is the one that looks nearest."""
    c = rgb / 255.0
    c = np.where(c > 0.04045, ((c + 0.055) / 1.055) ** 2.4, c / 12.92)
    xyz = c @ np.array([[0.4124, 0.2126, 0.0193], [0.3576, 0.7152, 0.1192], [0.1805, 0.0722, 0.9505]])
    xyz /= np.array([0.9505, 1.0, 1.089])
    f = np.where(xyz > 0.008856, np.cbrt(xyz), 7.787 * xyz + 16 / 116)
    return np.stack([116 * f[..., 1] - 16, 500 * (f[..., 0] - f[..., 1]), 200 * (f[..., 1] - f[..., 2])], -1)


PAL_LAB = lab(COLS)


def nearest(rgb):
    d = ((lab(rgb.astype(float))[..., None, :] - PAL_LAB) ** 2).sum(-1)
    return d.argmin(-1)


def pixelize(path, height):
    a = np.array(Image.open(path).convert('RGBA'))
    ys, xs = np.nonzero(a[..., 3] > 128)
    y0, y1, x0, x1 = ys.min(), ys.max() + 1, xs.min(), xs.max() + 1
    s = (y1 - y0) / height
    w = int(np.ceil((x1 - x0) / s))
    idx = np.full((height, w), -1, int)
    for r in range(height):
        for c in range(w):
            ya, yb = y0 + int(round(r * s)), y0 + int(round((r + 1) * s))
            xa, xb = x0 + int(round(c * s)), min(x1, x0 + int(round((c + 1) * s)))
            if xb <= xa:
                continue
            blk = a[ya:yb, xa:xb].reshape(-1, 4)
            op = blk[blk[:, 3] > 128]
            if len(op) * 2 < len(blk):
                continue
            idx[r, c] = np.bincount(nearest(op[:, :3]), minlength=32).argmax()
    return idx, s


def strip_halo(idx, passes=2):
    """The renders carry a 1 px pink / cyan glow OUTSIDE the dark outline. A neon pixel on the silhouette border
    whose pixel on the far side (away from the transparent neighbour) is dark is that glow: drop it. Neon cloth
    (the wrestler's cape) continues inward in neon, so it stays."""
    dark = {i for i in range(32) if PAL_LAB[i][0] < 22}
    removed = 0
    for _ in range(passes):
        h, w = idx.shape
        pad = np.pad(idx, 2, constant_values=-1)
        drop = []
        for r in range(h):
            for c in range(w):
                if idx[r, c] not in NEON:
                    continue
                R, C = r + 2, c + 2
                for dr, dc in ((0, 1), (0, -1), (1, 0), (-1, 0)):
                    if pad[R + dr, C + dc] == -1 and (pad[R - dr, C - dc] in dark or pad[R - 2 * dr, C - 2 * dc] in dark):
                        drop.append((r, c))
                        break
        for r, c in drop:
            idx[r, c] = -1
        removed += len(drop)
        if not drop:
            break
    return removed


def to_rgba(idx):
    out = np.zeros(idx.shape + (4,), np.uint8)
    m = idx >= 0
    out[m, :3] = COLS[idx[m]].astype(np.uint8)
    out[m, 3] = 255
    return out


def place(rgba, canvas, feet):
    h, w = rgba.shape[:2]
    cv = np.zeros((canvas, canvas, 4), np.uint8)
    top, left = feet - h, (canvas - w) // 2
    assert top >= 0 and 0 <= left and left + w <= canvas, (h, w, canvas)
    cv[top:feet, left:left + w] = rgba
    return cv


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    import json
    global COLS, PAL_LAB
    pal_file = Path(__file__).resolve().parents[1] / 'palette_koarcade.json'
    if pal_file.exists():
        # 12-18 色票已鎖定（第 1 批合成後重取金／紅色階）：照檔案用，不再重取樣、不覆寫
        tuned = json.loads(pal_file.read_text(encoding='utf-8'))
        COLS = np.array([[int(v[k:k + 2], 16) for k in (1, 3, 5)] for v in tuned.values()], float)
        PAL_LAB = lab(COLS)
    else:
        tuned = tune_palette()
        pal_file.write_text(json.dumps(tuned, indent=1), encoding='utf-8')
    red1, orange1 = NAMES.index(('red', 1)), NAMES.index(('orange', 1))
    report, placed = [], []
    for name, height, canvas, feet in FIGURES:
        idx, s = pixelize(SRC / f'{name}-c.png', height)
        gone = strip_halo(idx)
        if name == 'drunken-master':  # 12-18 使用者：老伯維持橘色（背心不用正紅）
            idx[idx == red1] = orange1
        cols = sorted({int(v) for v in np.unique(idx) if v >= 0})
        ys, xs = np.nonzero(idx >= 0)
        rgba = to_rgba(idx[ys.min():ys.max() + 1, xs.min():xs.max() + 1])
        cv = place(rgba, canvas, feet)
        Image.fromarray(cv).save(OUT / f'{name}.png')
        placed.append((name, cv))
        report.append(f'{name}: scale {s:.3f} src px / art px, {rgba.shape[1]}x{rgba.shape[0]} art px, '
                      f'{len(cols)} palette colours, halo pixels removed {gone}')
    # lineup x4 on the night colour, fighters then boss, feet on one line
    z, gap = 4, 8
    width = sum(cv.shape[1] for _, cv in placed) + gap * (len(placed) + 1)
    hmax = max(cv.shape[0] for _, cv in placed)
    bg = np.zeros((hmax + 2 * gap, width, 4), np.uint8)
    bg[..., :3] = COLS[NAMES.index(('night', 0))].astype(np.uint8)
    bg[..., 3] = 255
    x = gap
    for _, cv in placed:
        h, w = cv.shape[:2]
        y = gap + hmax - h + (0 if h == hmax else (hmax - 240) // 2 * 0)
        y = gap + (230 if hmax == 240 else hmax) - (150 if h == 160 else 230)  # feet on one line
        region = bg[y:y + h, x:x + w]
        m = cv[..., 3] > 0
        region[m] = cv[m]
        x += w + gap
    big = Image.fromarray(bg).resize((bg.shape[1] * z, bg.shape[0] * z), Image.NEAREST)
    big.save(SRC / 'lineup_c.png')
    (OUT / 'report.txt').write_text('\n'.join(report) + '\n', encoding='utf-8')
    print('\n'.join(report))


if __name__ == '__main__':
    main()
