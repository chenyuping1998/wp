#!/usr/bin/env python3
"""Stage-B object sheets (magenta) → one transparent PNG per object (2026-11-13).

Keying like new-games/wild-alchemy/art/tools/key_magenta.py, except that only
pixels within 3 px of pure magenta count as fringe: the pigeons' necks and the
violet lamp shades are magenta-ish INSIDE the drawing and must stay opaque.
Each object = one connected piece (small gaps closed); cropped with a 4 px
margin. Output names come from NAMES (reading order: rows top→bottom, then x).

Run: /Applications/anaconda3/bin/python3 收圖_B/cut_objects.py
"""
import json
from pathlib import Path
import numpy as np
from PIL import Image
from scipy import ndimage as ndi

H = Path(__file__).resolve().parents[1]
OUT = H / '收圖_B/objects'; OUT.mkdir(parents=True, exist_ok=True)
M = np.array([255.0, 0.0, 255.0])

SHEETS = {
    'B_MG_吊燈': ['lamp_a', 'lamp_b', 'lamp_c'],
    'B_MG_招牌燈箱': ['sign_off', 'sign_on'],
    'B_MG_盆栽': ['plant_tall', 'plant_hang'],
    'B_MG_盤帶機與唱片': ['deck', 'reel', 'record'],
    'B_共用_鴿子與蒸氣': ['pigeon_stand', 'pigeon_walk', 'pigeon_peck', 'steam_a', 'steam_b', 'steam_c'],
    'B_FG屋頂_信號燈與霓虹': ['beacon_off', 'beacon_on', 'neon_bolt_off', 'neon_bolt_on', 'neon_star_off', 'neon_star_on'],
    'B_FG屋頂_雲衛星碟燈泡': ['cloud_a', 'cloud_b', 'dish', 'cloud_c', 'bulb_wire', 'mount'],
}


def key(path):
    a = np.asarray(Image.open(path).convert('RGB')).astype(float)
    r, g, b = a[..., 0], a[..., 1], a[..., 2]
    pure = (r > 220) & (b > 220) & (g < 60)
    near = ndi.binary_dilation(pure, iterations=3) & ~pure
    magness = np.minimum(r, b) - g
    fringe = near & (magness > 20)
    clean = ~pure & ~fringe
    _, (iy, ix) = ndi.distance_transform_edt(~clean, return_indices=True)
    F = a[iy, ix]
    d = F - M
    af = np.clip(((a - M) * d).sum(-1) / np.maximum((d * d).sum(-1), 1e-6), 0, 1)
    alpha = np.where(pure, 0.0, 1.0)
    alpha = np.where(fringe, af, alpha)
    rgb = np.where(fringe[..., None], F, a)
    alpha[alpha < 0.03] = 0
    return rgb, alpha


report = {}
for sheet, names in SHEETS.items():
    rgb, alpha = key(H / f'生圖/B/{sheet}.png')
    vis = ndi.binary_closing(alpha > 0.3, iterations=4)
    lab, n = ndi.label(vis)
    objs = ndi.find_objects(lab)
    sizes = ndi.sum(vis, lab, range(1, n + 1))
    keep = [i for i in range(n) if sizes[i] > 800]
    boxes = [(objs[i], i + 1) for i in keep]
    # reading order: group into rows by vertical centre, then by x
    boxes.sort(key=lambda b: (b[0][0].start + b[0][0].stop) / 2)
    rows, cur = [], []
    for b in boxes:
        cy = (b[0][0].start + b[0][0].stop) / 2
        if cur and cy - (cur[-1][0][0].start + cur[-1][0][0].stop) / 2 > 120:
            rows.append(cur); cur = []
        cur.append(b)
    if cur: rows.append(cur)
    ordered = [b for row in rows for b in sorted(row, key=lambda b: b[0][1].start)]
    if len(ordered) != len(names):
        print(sheet, 'found', len(ordered), 'expected', len(names),
              [(b[0][1].start, b[0][0].start, b[0][1].stop - b[0][1].start, b[0][0].stop - b[0][0].start) for b in ordered])
        continue
    for (sl, idx), name in zip(ordered, names):
        ys, xs = sl
        m = 4
        y0, y1 = max(0, ys.start - m), min(alpha.shape[0], ys.stop + m)
        x0, x1 = max(0, xs.start - m), min(alpha.shape[1], xs.stop + m)
        own = ndi.binary_dilation(lab == idx, iterations=6)[y0:y1, x0:x1]
        a = alpha[y0:y1, x0:x1] * own
        im = np.dstack([rgb[y0:y1, x0:x1], a * 255]).round().clip(0, 255).astype('uint8')
        im[im[..., 3] == 0, :3] = 0
        Image.fromarray(im).save(OUT / f'{name}.png')
        report[name] = {'sheet': sheet, 'size': [x1 - x0, y1 - y0], 'at': [x0, y0]}
(H / '收圖_B/objects.json').write_text(json.dumps(report, indent=1, ensure_ascii=False))
for k, v in report.items():
    print(k, v['size'], v['at'])
