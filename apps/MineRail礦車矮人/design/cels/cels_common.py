"""Loot Knight cast cels (12-05): key, split, measure — shared by build_cast_cels.py."""
from pathlib import Path
import numpy as np
from PIL import Image
from scipy import ndimage

SRC = Path('E:/stake/proposals/LootKnight像素地城/cels/batch1')


def key(path):
    """Generated sheet -> RGBA. Knight sheets are on magenta, boss sheets on green."""
    a = np.asarray(Image.open(path).convert('RGB')).astype(np.int16)
    r, g, b = a[..., 0], a[..., 1], a[..., 2]
    # by the corner colour (Mine Rail's BG-* object sheets also start with B and are on magenta)
    c = a[2, 2]
    if c[1] > 150 and c[1] - max(c[0], c[2]) > 70:
        bg = (g > 150) & (g - np.maximum(r, b) > 70)
    else:
        bg = (r > 150) & (b > 150) & (np.minimum(r, b) - g > 90) & (abs(r - b) < 70)
    alpha = np.where(bg, 0, 255).astype(np.uint8)
    # drop specks: keep components larger than 60 px
    lab, n = ndimage.label(alpha > 0)
    if n:
        sizes = ndimage.sum(alpha > 0, lab, range(1, n + 1))
        keep = np.isin(lab, np.nonzero(sizes >= 60)[0] + 1)
        alpha = np.where(keep, 255, 0).astype(np.uint8)
    rgba = np.dstack([a.astype(np.uint8), alpha])
    return rgba


def split(rgba, n):
    """Figures by column: every component goes to the column holding its centroid."""
    alpha = rgba[..., 3] > 0
    lab, count = ndimage.label(alpha)
    w = rgba.shape[1]
    cols = [np.zeros(alpha.shape, bool) for _ in range(n)]
    for i, sl in enumerate(ndimage.find_objects(lab), start=1):
        ys, xs = np.nonzero(lab[sl] == i)
        cx = xs.mean() + sl[1].start
        cols[min(n - 1, int(cx / (w / n)))][sl] |= lab[sl] == i
    out = []
    for m in cols:
        ys, xs = np.nonzero(m)
        box = (xs.min(), ys.min(), xs.max() + 1, ys.max() + 1)
        img = rgba.copy()
        img[..., 3] = np.where(m, 255, 0)
        out.append((img[box[1]:box[3], box[0]:box[2]], box))
    return out


def feet(img):
    """(foot x, foot y) in the crop: the bottom row, and the middle of the wide runs (boots) in the lowest band."""
    alpha = img[..., 3] > 0
    rows = np.nonzero(alpha.sum(1) >= 6)[0]
    bottom = rows.max()
    band = alpha[max(0, bottom - int(alpha.shape[0] * 0.05)) : bottom + 1]
    col = band.any(0)
    runs, start = [], None
    for x, on in enumerate(list(col) + [False]):
        if on and start is None:
            start = x
        elif not on and start is not None:
            runs.append((start, x)); start = None
    wide = [r for r in runs if r[1] - r[0] >= alpha.shape[1] * 0.08] or runs
    return (wide[0][0] + wide[-1][1]) / 2, bottom + 1
