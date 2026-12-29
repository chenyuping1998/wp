# -*- coding: utf-8 -*-
"""催眠猴 12-09：懷錶換新圖（batch1 watches-tiers-a 五階、watches-metal-b 三色）。

    /Applications/anaconda3/bin/python3 design/art-1209/install/build_watches.py

每個錶放在 640×640 畫布：奶油色錶面中心固定在 (320, 340)、半徑 128 px（量每個錶自己的錶面再縮放），
最遠的錶耳／第 5 階放射光在錶面半徑 2.45 倍內，不會被切。遊戲端（MedusaThrow.svelte）用
anchor (0.5, 340/640)、寬高 WATCH_SIZE × 640/512 畫；數字寫在錶面中心。
舊 512 畫布的錶先備份到 _upload_backups/HypnoMonkey-before-1209-optimize/watches-old/。
"""
import os
import shutil
import sys

import numpy as np
from PIL import Image
from scipy import ndimage

HERE = os.path.dirname(os.path.abspath(__file__))
APP = os.path.abspath(os.path.join(HERE, '..', '..', '..'))
sys.path.insert(0, os.path.join(HERE, '..', 'style-frame'))
from mock import key  # noqa: E402

DELIV = os.path.join(HERE, '..', 'batch1', 'delivery')
OUT = os.path.join(APP, 'static/assets/sprites/hypnoWatches')
BACKUP = '/Users/stone/stake-engine/_upload_backups/HypnoMonkey-before-1209-optimize/watches-old'
CANVAS, CX, CY, R = 640, 320, 340, 128


def watches(stem):
    """[(x, y, dial cx, dial cy, dial r, RGBA crop)] in reading order (rows, then left to right)"""
    a = np.asarray(key(os.path.join(DELIV, stem + '.png')))
    solid = a[..., 3] > 24
    lab, _ = ndimage.label(ndimage.binary_dilation(solid, iterations=6))
    out = []
    for i, sl in enumerate(ndimage.find_objects(lab), start=1):
        m = (lab[sl] == i) & solid[sl]
        if m.sum() < 2000:
            continue
        crop = a[sl].copy()
        crop[..., 3] = np.where(m, crop[..., 3], 0)
        cream = (crop[..., 0] > 215) & (crop[..., 1] > 200) & (crop[..., 2] > 165) & (crop[..., 3] > 200)
        cl, cn = ndimage.label(cream)
        sizes = ndimage.sum(cream, cl, range(1, cn + 1))
        k = int(np.argmax(sizes)) + 1
        ys, xs = np.where(cl == k)
        out.append((sl[1].start, sl[0].start, xs.mean(), ys.mean(), np.sqrt(sizes[k - 1] / np.pi), Image.fromarray(crop)))
    rows = sorted(out, key=lambda w: w[1])
    split = [rows[0]]
    ordered = []
    for w in rows[1:]:
        if abs(w[1] - split[0][1]) < 80:
            split.append(w)
        else:
            ordered += sorted(split, key=lambda v: v[0])
            split = [w]
    return ordered + sorted(split, key=lambda v: v[0])


def place(w):
    _, _, cx, cy, r, im = w
    s = R / r
    im = im.resize((round(im.size[0] * s), round(im.size[1] * s)), Image.LANCZOS)
    canvas = Image.new('RGBA', (CANVAS, CANVAS))
    canvas.alpha_composite(im, (round(CX - cx * s), round(CY - cy * s)))
    assert canvas.getbbox() and im.getbbox(), 'empty watch'
    lost = np.asarray(im)[..., 3].sum() - np.asarray(canvas)[..., 3].sum()
    assert lost < 1000, f'watch clipped by the canvas ({lost})'
    return canvas


def main():
    os.makedirs(BACKUP, exist_ok=True)
    for fn in os.listdir(OUT):
        if not os.path.exists(os.path.join(BACKUP, fn)):
            shutil.copy(os.path.join(OUT, fn), os.path.join(BACKUP, fn))
    tiers = watches('watches-tiers-a')
    assert len(tiers) == 5, len(tiers)
    for i, w in enumerate(tiers, start=1):
        place(w).save(os.path.join(OUT, f'watch-t{i}.png'))
    metal = watches('watches-metal-b')
    assert len(metal) == 3, len(metal)
    for name, w in zip(('bronze', 'silver', 'gold'), metal):
        place(w).save(os.path.join(OUT, f'watch-{name}.png'))
    print('ok', [round(w[4]) for w in tiers + metal])


if __name__ == '__main__':
    main()
