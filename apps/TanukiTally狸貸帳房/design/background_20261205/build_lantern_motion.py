# -*- coding: utf-8 -*-
"""Tanuki Tally base-plate lanterns that sway in the wind (2026-12-06, Stone: 「背景左方的燈籠也可以做飄逸動態，隨風擺盪的效果」).

  python build_lantern_motion.py        (after build_bg_motion.py, which writes the willow-free plate this reads)

The three big chochin hanging under the left stall's awning and the three on the eaves behind them are cut off the
plate (their red paper + the ink round it, inside a convex hull per lantern) and the plate is painted back under them
(cv2 inpaint). backgroundScene.ts hangs each from the top of its own ink and swings it a little, harder in a gust.
The small far lanterns stay painted (too small for a swing to read).

Writes design/art-source-20261205/base-background-clean.png, then ttBgBase.png / ttBgBasePortrait.png from it (same
mapping as build_bg_motion.py), scenery/tkLantern<N>.webp, and lanterns.json (pivot / len / aspect in PLATE px).
"""
import os, json
import numpy as np, cv2
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
APP = os.path.abspath(os.path.join(HERE, '../..'))
SRC = os.path.join(APP, 'design/art-source-20261205/base-background-nowillow.png')
OUT = os.path.join(APP, 'static/assets/tunnel')
src = np.array(Image.open(SRC).convert('RGB'))
H, W = src.shape[:2]
K = W / 1920  # plate px -> source px

# plate-px boxes, one lantern each (measured on the 1920 plate)
BOXES = {
    '1': (20, 392, 118, 585),
    '2': (106, 418, 180, 585),
    '3': (170, 432, 240, 590),
    '4': (216, 326, 256, 392),
    '5': (266, 354, 302, 412),
    '6': (307, 374, 336, 428),
}
r, g, b = (src[..., i].astype(int) for i in range(3))
lum = src.astype(float) @ [0.299, 0.587, 0.114]
red = (r > 170) & (g > 50) & (g < 150) & (b < 100) & (r - g > 70)
dark = lum < 80

meta = {}
hole = np.zeros((H, W), np.uint8)
for name, (x0, y0, x1, y1) in BOXES.items():
    X0, Y0, X1, Y1 = int(x0 * K), int(y0 * K), int(x1 * K) + 1, int(y1 * K) + 1
    box = np.zeros((H, W), np.uint8)
    box[Y0:Y1, X0:X1] = 1
    paper = (red & (box == 1)).astype(np.uint8) * 255
    n, lab, stats, _ = cv2.connectedComponentsWithStats(paper, 8)
    if n <= 1:
        print('no paper in', name)
        continue
    big = 1 + int(np.argmax(stats[1:, cv2.CC_STAT_AREA]))
    paper = (lab == big).astype(np.uint8) * 255
    paper = cv2.morphologyEx(paper, cv2.MORPH_CLOSE, np.ones((5, 5), np.uint8))
    # the hull of the paper, grown to take its ink rim and the dark caps top and bottom
    pts = cv2.findNonZero(paper)
    hull = np.zeros_like(paper)
    cv2.fillConvexPoly(hull, cv2.convexHull(pts), 255)
    grow = max(3, int(round(5 * K)))
    capy = max(4, int(round((20 if name in '123' else 9) * K)))  # the big ones' dark bottom caps run ~18 px under the paper
    hull = cv2.dilate(hull, np.ones((2 * capy + 1, 2 * grow + 1), np.uint8))
    hull &= box * 255
    keep = ((paper > 0) | ((hull > 0) & dark) | (cv2.dilate(paper, np.ones((3, 3), np.uint8)) > 0)) & (hull > 0)
    mask = keep.astype(np.uint8) * 255
    mask = cv2.morphologyEx(mask, cv2.MORPH_CLOSE, np.ones((3, 3), np.uint8))
    ys, xs = np.nonzero(mask)
    py = int(ys.min())
    top_xs = xs[ys < py + max(2, int(4 * K))]
    px = int(round(top_xs.mean()))
    half = int(max(px - xs.min(), xs.max() + 1 - px)) + 2
    bx0, bx1, by0, by1 = px - half, px + half, py, int(ys.max()) + 2
    soft = cv2.GaussianBlur(mask, (3, 3), 0)
    rgba = np.dstack([src, soft])[by0:by1, bx0:bx1]
    im = Image.fromarray(rgba.copy(), 'RGBA')
    im = im.resize((im.width * 2, im.height * 2), Image.LANCZOS)  # 2x: the plate is drawn larger than 1920
    key = f'tkLantern{name}'
    im.save(os.path.join(OUT, 'scenery', f'{key}.webp'), quality=92)
    meta[key] = dict(pivot=[round(px / K, 1), round(py / K, 1)], len=round((by1 - by0) / K, 1), aspect=round((by1 - by0) / (bx1 - bx0), 4))
    hole |= cv2.dilate(mask, np.ones((5, 5), np.uint8))

clean = cv2.inpaint(src, hole, 7, cv2.INPAINT_TELEA)
Image.fromarray(clean).save(os.path.join(APP, 'design/art-source-20261205/base-background-clean.png'))
base = Image.fromarray(clean)
base.resize((1920, 1080), Image.LANCZOS).save(os.path.join(OUT, 'ttBgBase.png'), optimize=True)
k = 1920 / base.height
tall = base.resize((round(base.width * k), 1920), Image.LANCZOS)
tall.crop((0, 0, 1080, 1920)).save(os.path.join(OUT, 'ttBgBasePortrait.png'), optimize=True)
base.resize((1920, 1080), Image.LANCZOS).crop((0, 250, 480, 620)).save('D:/stake-tmp/street_lanterns_clean.png')
json.dump(meta, open(os.path.join(HERE, 'lanterns.json'), 'w'), indent=1)
print(json.dumps(meta))
