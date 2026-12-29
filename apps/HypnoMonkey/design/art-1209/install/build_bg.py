# -*- coding: utf-8 -*-
"""催眠猴 12-09：MG／FG 背景換成 batch1 的新圖（MG 照 Stone 選的 A），物件拆成各自一層給前端動。

    /Applications/anaconda3/bin/python3 design/art-1209/install/build_bg.py

挑選（Claude 驗收）：MG 底圖 bg-mg-plate-b（和定稿 A 地面差 9.5，a 是 10.6）、MG 物件 bg-mg-objects-a、
FG 底圖 bg-fg-plate-b（左右對稱、右邊人物區較安靜）、FG 物件 bg-fg-objects-a。
底圖：1536×1024 上下各裁 80 px（生圖單寫明）→ 1920×1080。
物件：去品紅後依連通區塊拆開（先膨脹 8 px，讓彩旗繩和旗子算同一塊），由大到小、由上到下命名。
舊圖先備份到 _upload_backups/HypnoMonkey-before-1209-optimize/bg-old/。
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
OUT = os.path.join(APP, 'static/assets/sprites/hypnoBackground')
BACKUP = '/Users/stone/stake-engine/_upload_backups/HypnoMonkey-before-1209-optimize/bg-old'
PICK = {'mg_plate': 'bg-mg-plate-b', 'mg_objects': 'bg-mg-objects-a', 'fg_plate': 'bg-fg-plate-b', 'fg_objects': 'bg-fg-objects-a'}


def plate(stem, out_name, knock=0.0):
    im = Image.open(os.path.join(DELIV, stem + '.png')).convert('RGB')
    w, h = im.size
    crop = round(80 * h / 1024)
    im = im.crop((0, crop, w, h - crop)).resize((1920, 1080), Image.LANCZOS)
    if knock:
        # cast reads off the backdrop (house rule): knock the right side back toward paper, strongest behind the
        # figure (right quarter), fading out before the board; a gradient on the painting, not a panel
        a = np.asarray(im).astype(np.float32)
        x = np.linspace(0, 1, 1920)
        ramp = np.clip((x - 0.66) / 0.16, 0, 1)
        ramp = (ramp * ramp * (3 - 2 * ramp) * knock)[None, :, None]
        paper = np.array([245, 236, 214], np.float32)
        im = Image.fromarray((a * (1 - ramp) + paper * ramp).astype(np.uint8))
    im.save(os.path.join(OUT, out_name), quality=90)


def pieces(stem):
    """[(bbox, RGBA crop)] of the separate objects, biggest first"""
    im = key(os.path.join(DELIV, stem + '.png'))  # cropped to the union bbox; fine for splitting
    a = np.asarray(im)
    solid = a[..., 3] > 24
    lab, n = ndimage.label(ndimage.binary_dilation(solid, iterations=8))
    out = []
    for i, sl in enumerate(ndimage.find_objects(lab), start=1):
        mask = (lab[sl] == i) & solid[sl]
        if mask.sum() < 400:
            continue
        crop = a[sl].copy()
        crop[..., 3] = np.where(mask, crop[..., 3], 0)
        out.append(((sl[1].start, sl[0].start, sl[1].stop, sl[0].stop), Image.fromarray(crop)))
    return out


# split out but not used by the game (static/ ships whole, so they are not written): second bunting string, the
# small pennant, the big top's pennant string and confetti
UNUSED = {'bunting_low.png', 'pennant.png', 'pennants_fg.png', 'confetti.png'}


def save(im, name):
    if name in UNUSED:
        print(f'  ({name} not used)')
        return
    im.save(os.path.join(OUT, name))
    print(f'  {name} {im.size}')


def main():
    os.makedirs(BACKUP, exist_ok=True)
    for fn in os.listdir(OUT):
        if not os.path.exists(os.path.join(BACKUP, fn)):
            shutil.copy(os.path.join(OUT, fn), os.path.join(BACKUP, fn))
    plate(PICK['mg_plate'], 'bg_base.jpg')
    plate(PICK['fg_plate'], 'bg_free.jpg', knock=0.38)
    # MG: two bunting strings (the two widest), the balloon bunch (tallest of the rest), clouds, a pennant
    mg = pieces(PICK['mg_objects'])
    print('mg pieces', [(b, im.size) for b, im in mg])
    wide = sorted(mg, key=lambda p: -p[1].size[0])
    buntings = sorted(wide[:2], key=lambda p: p[0][1])
    rest = wide[2:]
    balloons = max(rest, key=lambda p: p[1].size[1])
    rest = [p for p in rest if p is not balloons]
    flag = max(rest, key=lambda p: p[0][0])  # the right-most
    clouds = sorted([p for p in rest if p is not flag], key=lambda p: -p[1].size[0])
    save(buntings[0][1], 'bunting.png')
    save(buntings[1][1], 'bunting_low.png')
    save(balloons[1], 'balloons_float.png')
    save(flag[1], 'pennant.png')
    for i, c in enumerate(clouds[:3], start=1):
        save(c[1], f'cloud_{i}.png')
    # FG: the bulb string (widest, top), the pennant string, two beams (tallest two), confetti (the rest merged)
    fg = pieces(PICK['fg_objects'])
    print('fg pieces', [(b, im.size) for b, im in fg])
    tall = sorted(fg, key=lambda p: -p[1].size[1])
    beams = sorted(tall[:2], key=lambda p: p[0][0])
    rest = [p for p in fg if p not in beams]
    strings = sorted([p for p in rest if p[1].size[0] > 500], key=lambda p: p[0][1])
    save(beams[0][1], 'beam_l.png')
    save(beams[1][1], 'beam_r.png')
    save(strings[0][1], 'bulbs.png')
    if len(strings) > 1:
        save(strings[1][1], 'pennants_fg.png')
    bits = [p for p in rest if p not in strings]
    if bits:
        x0 = min(b[0] for b, _ in bits); y0 = min(b[1] for b, _ in bits)
        x1 = max(b[2] for b, _ in bits); y1 = max(b[3] for b, _ in bits)
        conf = Image.new('RGBA', (x1 - x0, y1 - y0))
        for b, im in bits:
            conf.alpha_composite(im, (b[0] - x0, b[1] - y0))
        save(conf, 'confetti.png')


if __name__ == '__main__':
    main()
