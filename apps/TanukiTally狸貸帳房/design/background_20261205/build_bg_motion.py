# -*- coding: utf-8 -*-
"""Tanuki Tally base-plate motion parts (2026-12-05, Stone: 「背景沒動態」).

  python build_bg_motion.py

1. The willow's hanging strands (top-left) are cut off the plate into three sprites (L / M / R) that
   swing in the wind (backgroundScene.ts 'hang'); the plate gets the sky painted back under them
   (cv2 inpaint), so a strand that swings never leaves a double. Writes the cleaned plate as
   design/art-source-20261205/base-background-nowillow.png, then the game plates from it
   (same mapping as design/symbols_20261205/build_background.py).
2. Two kasumi mist bands (霞, the flat ukiyo-e cloud band) drawn here, drifting across the sky on the left.
Coordinates below are PLATE px (1920 x 1080); the source is 1672 x 941.
"""
import os, json
import numpy as np, cv2
from PIL import Image, ImageDraw, ImageFilter
HERE = os.path.dirname(os.path.abspath(__file__))
APP = os.path.abspath(os.path.join(HERE, '../..'))
SRC = os.path.join(APP, 'design/art-source-20261205/base-background.png')
OUT = os.path.join(APP, 'static/assets/tunnel')
src = np.array(Image.open(SRC).convert('RGB'))
H, W = src.shape[:2]
K = W / 1920  # plate px -> source px

def roof(x):  # plate px: the first roof line under the strands
    return 163 if x < 112 else 190 + (x - 112) * 0.62

lum = src.astype(float) @ [0.299, 0.587, 0.114]
r, g, b = src[..., 0].astype(int), src[..., 1].astype(int), src[..., 2].astype(int)
ys, xs = np.mgrid[0:H, 0:W]
px, py = xs / K, ys / K
roofline = np.where(px < 112, 163, 190 + (px - 112) * 0.62)
# strands: dark, blue (not the brown trunk), above the roof, inside the willow's corner
dark = (lum < 44) & (b >= r + 6) & (py < roofline - 2) & (px < 226)
# the trunk and its branches stay on the plate: their brown and the ink line round it (dilated) are never cut
trunk = ((r >= b - 4) & (lum < 90) & (px < 240) & (py < 300)).astype(np.uint8) * 255
trunk = cv2.morphologyEx(trunk, cv2.MORPH_OPEN, np.ones((3, 3), np.uint8))
trunk = cv2.dilate(trunk, np.ones((9, 9), np.uint8))
mask = (dark & (trunk == 0)).astype(np.uint8) * 255
# keep only blobs of a strand's size (drops the roof's ink lines and specks)
n, lab, stats, _ = cv2.connectedComponentsWithStats(mask, 8)
keep = np.zeros_like(mask)
for i in range(1, n):
    if stats[i, cv2.CC_STAT_AREA] >= 25:
        keep[lab == i] = 255
mask = cv2.morphologyEx(keep, cv2.MORPH_CLOSE, np.ones((3, 3), np.uint8))
groups = {  # plate x ranges; the pivot is the top of each group's ink
    'L': (0, 62), 'M': (62, 118), 'R': (118, 226),
}
meta = {}
for name, (x0, x1) in groups.items():
    gm = mask.copy()
    gm[:, : int(x0 * K)] = 0
    gm[:, int(x1 * K):] = 0
    yy, xx = np.nonzero(gm)
    if len(xx) == 0:
        continue
    bx0, bx1, by0, by1 = max(0, xx.min() - 3), xx.max() + 4, max(0, yy.min() - 3), yy.max() + 4
    soft = cv2.GaussianBlur(cv2.dilate(gm, np.ones((3, 3), np.uint8)), (3, 3), 0)
    rgba = np.dstack([src, soft])[by0:by1, bx0:bx1]
    im = Image.fromarray(rgba.copy(), 'RGBA')
    # 2x the source size so the sprite holds up when the plate is drawn larger than 1920
    im = im.resize((im.width * 2, im.height * 2), Image.LANCZOS)
    im.save(os.path.join(OUT, 'scenery', f'tkWillow{name}.webp'), quality=92)
    # pivot: top centre of the sprite (anchor 0.5, 0) in plate px
    meta[name] = dict(pivot=[round((bx0 + bx1) / 2 / K, 1), round(by0 / K, 1)], len=round((by1 - by0) / K, 1), aspect=round((by1 - by0) / (bx1 - bx0), 4))
# the plate without the strands
hole = cv2.dilate(mask, np.ones((5, 5), np.uint8))
clean = cv2.inpaint(src, hole, 7, cv2.INPAINT_TELEA)
Image.fromarray(clean).save(os.path.join(APP, 'design/art-source-20261205/base-background-nowillow.png'))
base = Image.fromarray(clean)
base.resize((1920, 1080), Image.LANCZOS).save(os.path.join(OUT, 'ttBgBase.png'), optimize=True)
k = 1920 / base.height
tall = base.resize((round(base.width * k), 1920), Image.LANCZOS)
tall.crop((0, 0, 1080, 1920)).save(os.path.join(OUT, 'ttBgBasePortrait.png'), optimize=True)

# kasumi bands: a flat pale band with rounded, stepped ends and a thin indigo edge (woodblock style, no blur)
def kasumi(w, h, steps, seed):
    s = 2
    im = Image.new('RGBA', (w * s, h * s), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    rng = np.random.default_rng(seed)
    body = (0.18 * w, 0.22 * h, 0.82 * w, 0.78 * h)
    parts = [body]
    for i in range(steps):  # stepped lobes at both ends
        dy = (i % 2) * 0.28 * h
        lw = (0.22 + 0.1 * rng.random()) * w
        parts.append((0.02 * w + i * 0.05 * w, 0.1 * h + dy, 0.02 * w + i * 0.05 * w + lw, 0.62 * h + dy))
        parts.append((0.98 * w - i * 0.05 * w - lw, 0.38 * h - dy, 0.98 * w - i * 0.05 * w, 0.9 * h - dy))
    for edge, grow in ((0x1b2a47, 3), (0xe9dfc6, 0)):
        c = ((edge >> 16) & 255, (edge >> 8) & 255, edge & 255, 255)
        for (a, b2, c2, d2) in parts:
            d.rounded_rectangle(((a - grow) * s, (b2 - grow) * s, (c2 + grow) * s, (d2 + grow) * s), radius=(d2 - b2) * s / 2, fill=c)
    return im.resize((w, h), Image.LANCZOS)
kasumi(560, 64, 2, 3).save(os.path.join(OUT, 'scenery', 'tkKasumi1.webp'), quality=92)
kasumi(420, 56, 1, 7).save(os.path.join(OUT, 'scenery', 'tkKasumi2.webp'), quality=92)
json.dump(meta, open(os.path.join(HERE, 'willow.json'), 'w'), indent=1)
print(meta)
