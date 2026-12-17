# -*- coding: utf-8 -*-
"""Tanuki Tally BONUS-plate motion parts (2026-12-05, the counting-house plates from tunnel-replace).

  python build_bonus_motion.py

The new BONUS plates (design/art-source-20261205/tunnel-replace/png/ttBgBonus*.png) already paint their lanterns, so
rather than hang Tunnel's bank lamp over them, the painted lanterns themselves are cut off the plate (analytic masks
measured on the plate: ellipse / polygons, ink outline included) and the plate is painted back under them (cv2
inpaint); backgroundScene.ts hangs the cut lanterns where they were and swings them a little. Sprites keep the
plate's own pixels, so at rest the plate looks exactly as painted.

  landscape  tkBonusLanternL  the big round chochin top-left      (hangs from its cord at the top edge)
             tkBonusLanternR  the small andon lantern top-right   (hangs from the bracket's swivel)
  portrait   tkBonusLanternP  the tall andon lantern top-left     (hangs from the hook's ring)

Writes static/assets/tunnel/ttBgBonus.png, ttBgBonusPortrait.png (cleaned), scenery/tkBonusLantern*.webp and
bonus_lanterns.json (pivot / len / aspect in PLATE px for backgroundScene.ts).
"""
import os, json
import numpy as np, cv2
from PIL import Image, ImageDraw

HERE = os.path.dirname(os.path.abspath(__file__))
APP = os.path.abspath(os.path.join(HERE, '../..'))
SRC = os.path.join(APP, 'design/art-source-20261205/tunnel-replace/png')
OUT = os.path.join(APP, 'static/assets/tunnel')

LANTERNS = {
    'ttBgBonus': {
        'L': dict(pivot=(301, 0), shapes=[
            ('ellipse', (303 - 99, 173 - 89, 303 + 99, 173 + 89)),
            ('rect', (295, 0, 308, 54)),
            ('rect', (281, 47, 323, 69)),
            ('rect', (259, 63, 348, 96)),
            ('rect', (262, 244, 344, 285)),
        ]),
        'R': dict(pivot=(1740, 166), shapes=[
            ('rect', (1732, 164, 1748, 188)),
            ('poly', [(1690, 204), (1740, 176), (1793, 204), (1788, 214), (1695, 214)]),
            ('rect', (1698, 204, 1785, 282)),
            ('poly', [(1700, 276), (1784, 276), (1745, 290), (1738, 290)]),
        ]),
    },
    'ttBgBonusPortrait': {
        'P': dict(pivot=(161, 228), shapes=[
            ('rect', (143, 228, 180, 262)),
            ('poly', [(86, 292), (116, 256), (198, 256), (225, 292)]),
            ('rect', (90, 286, 218, 500)),
            ('poly', [(94, 493), (225, 493), (210, 517), (108, 517)]),
            ('rect', (153, 510, 172, 536)),
            ('rect', (138, 528, 185, 630)),
        ]),
    },
}

meta = {}
for plate, parts in LANTERNS.items():
    src = np.array(Image.open(os.path.join(SRC, f'{plate}.png')).convert('RGB'))
    H, W = src.shape[:2]
    hole = np.zeros((H, W), np.uint8)
    for name, spec in parts.items():
        m = Image.new('L', (W, H), 0)
        d = ImageDraw.Draw(m)
        for kind, geo in spec['shapes']:
            if kind == 'ellipse':
                d.ellipse(geo, fill=255)
            elif kind == 'rect':
                d.rectangle(geo, fill=255)
            else:
                d.polygon(geo, fill=255)
        mask = np.array(m)
        soft = cv2.GaussianBlur(mask, (3, 3), 0)
        ys, xs = np.nonzero(mask)
        px, py = spec['pivot']
        # the sprite's box is centred on the pivot's x so it can hang by its top centre (anchor 0.5, 0)
        half = int(max(px - xs.min(), xs.max() + 1 - px)) + 2
        bx0, bx1 = px - half, px + half
        by0, by1 = py, ys.max() + 3
        rgba = np.zeros((by1 - by0, bx1 - bx0, 4), np.uint8)
        sx0, sx1 = max(0, bx0), min(W, bx1)
        rgba[:, sx0 - bx0:sx1 - bx0, :3] = src[by0:by1, sx0:sx1]
        rgba[:, sx0 - bx0:sx1 - bx0, 3] = soft[by0:by1, sx0:sx1]
        key = f'tkBonusLantern{name}'
        Image.fromarray(rgba, 'RGBA').save(os.path.join(OUT, 'scenery', f'{key}.webp'), quality=92)
        meta[key] = dict(plate=plate, pivot=[int(px), int(py)], len=int(by1 - by0), aspect=round((by1 - by0) / (bx1 - bx0), 4))
        hole |= mask
    hole = cv2.dilate(hole, np.ones((5, 5), np.uint8))
    clean = cv2.inpaint(src, hole, 9, cv2.INPAINT_TELEA)
    Image.fromarray(clean).save(os.path.join(OUT, f'{plate}.png'), optimize=True)
    Image.fromarray(clean).save(os.path.join('D:/stake-tmp', f'{plate}_clean.jpg'), quality=85)

json.dump(meta, open(os.path.join(HERE, 'bonus_lanterns.json'), 'w'), indent=1)
print(json.dumps(meta, indent=1))
