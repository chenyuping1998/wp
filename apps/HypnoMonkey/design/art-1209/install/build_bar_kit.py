# -*- coding: utf-8 -*-
"""催眠猴 12-09：下注列手繪零件（照相撲猴版型＋馬戲團手繪零件，Stone 12-09）。

    /Applications/anaconda3/bin/python3 design/art-1209/install/build_bar_kit.py

來源：style frame 定稿 bar-console-a、readout-plate-a；batch1 round-buttons-b、spin-button-a、buy-sign-a、icon-sheet-b。
輸出 static/assets/sprites/hypnoUi/bar_kit/，並印出 src/game/barKit.ts 要填的數字（九宮格切點、字區、錶面比例、
BUY 標籤區），全部從圖上量。亮版：讀數牌由 Claude 調色（同尺寸）；圓鈕、轉動鈕、BUY 牌用生圖的亮版（同一張圖
左右兩個，裁成同尺寸、各自置中）。
圖示：生圖端畫成彩色＋奶油底（生圖單要單色墨線＋品紅底，沒照做）。彩色配墨線在奶油色鈕面上好讀，照用：從每格
邊緣灌色去掉奶油底，封閉的內部留著。轉動鈕的箭頭（replay 那格）紅色改奶油色，才看得到在紅色鈕面上。
"""
import json
import os
import sys

import numpy as np
from PIL import Image
from scipy import ndimage

HERE = os.path.dirname(os.path.abspath(__file__))
APP = os.path.abspath(os.path.join(HERE, '..', '..', '..'))
sys.path.insert(0, os.path.join(HERE, '..', 'style-frame'))
sys.path.insert(0, HERE)
from mock import key  # noqa: E402
from build_cards import lit  # noqa: E402

SF = os.path.join(HERE, '..', 'style-frame', 'delivery')
B1 = os.path.join(HERE, '..', 'batch1', 'delivery')
OUT = os.path.join(APP, 'static/assets/sprites/hypnoUi/bar_kit')
FIELD_RED = np.array([132, 20, 22])
CREAM = np.array([245, 236, 214])


def runs_where(mask):
    d = np.diff(np.concatenate([[0], mask.astype(int), [0]]))
    return list(zip(np.where(d == 1)[0], np.where(d == -1)[0]))


def longest(mask):
    r = runs_where(mask)
    return max(r, key=lambda t: t[1] - t[0]) if r else (0, 0)


def near(a, rgb, tol):
    return (np.abs(a[..., :3].astype(int) - rgb).sum(-1) < tol) & (a[..., 3] > 200)


def console():
    im = key(os.path.join(SF, 'bar-console-a.png'))
    s = 200 / im.size[1]
    im = im.resize((round(im.size[0] * s), 200), Image.LANCZOS)
    a = np.asarray(im)
    h, w = a.shape[:2]
    field = near(a, FIELD_RED, 90)
    x0, x1 = longest(field[h // 2])
    y0, y1 = longest(field[:, w // 2])
    ins = {'l': int(x0) + 2, 'r': int(w - x1) + 2, 't': int(y0) + 2, 'b': int(h - y1) + 2}
    im.save(os.path.join(OUT, 'console.png'))
    return {'size': [w, h], 'slice': ins, 'field': ins}


def plate():
    im = key(os.path.join(SF, 'readout-plate-a.png'))
    s = 320 / im.size[1]
    im = im.resize((round(im.size[0] * s), 320), Image.LANCZOS)
    a = np.asarray(im)
    h, w = a.shape[:2]
    cream = near(a, CREAM, 70)
    x0, x1 = longest(cream[h // 2])
    y0, y1 = longest(cream[:, w // 2])
    field = {'l': int(x0), 'r': int(w - x1), 't': int(y0), 'b': int(h - y1)}
    # the slice holds the frame AND the cream field's rounded corner (≈ 0.09 of the height)
    c = round(0.09 * h)
    sl = {k: v + c for k, v in field.items()}
    im.save(os.path.join(OUT, 'readout_plate.png'))
    lit(im).save(os.path.join(OUT, 'readout_plate_lit.png'))
    return {'size': [w, h], 'slice': sl, 'field': field}


def pair(stem):
    """the two drawings of a sheet (normal left, lit right) cut to one common square-ish box, each centred"""
    a = np.asarray(key(os.path.join(B1, stem + '.png')))
    solid = a[..., 3] > 24
    lab, _ = ndimage.label(ndimage.binary_dilation(solid, iterations=6))
    objs = sorted([sl for sl in ndimage.find_objects(lab)], key=lambda sl: -(sl[0].stop - sl[0].start) * (sl[1].stop - sl[1].start))[:2]
    objs = sorted(objs, key=lambda sl: sl[1].start)
    bw = max(sl[1].stop - sl[1].start for sl in objs) + 8
    bh = max(sl[0].stop - sl[0].start for sl in objs) + 8
    out = []
    for i, sl in enumerate(objs):
        cy, cx = (sl[0].start + sl[0].stop) // 2, (sl[1].start + sl[1].stop) // 2
        crop = Image.fromarray(a).crop((cx - bw // 2, cy - bh // 2, cx - bw // 2 + bw, cy - bh // 2 + bh))
        mask = (lab == lab[cy, cx])  # keep only this object
        m = Image.fromarray((mask * 255).astype(np.uint8)).crop((cx - bw // 2, cy - bh // 2, cx - bw // 2 + bw, cy - bh // 2 + bh))
        c = np.asarray(crop).copy()
        c[..., 3] = np.minimum(c[..., 3], np.asarray(m))
        out.append(Image.fromarray(c))
    return out


def disc_face(im, face_rgb, tol):
    a = np.asarray(im)
    h, w = a.shape[:2]
    f = near(a, face_rgb, tol)
    x0, x1 = longest(f[h // 2])
    return round((x1 - x0) / w, 3)


def discs(stem, name, px, face_rgb, tol):
    normal, lit_ = pair(stem)
    out = {}
    for im, suffix in ((normal, ''), (lit_, '_lit')):
        sq = im.resize((px, round(px * im.size[1] / im.size[0])), Image.LANCZOS)
        canvas = Image.new('RGBA', (px, px))
        canvas.alpha_composite(sq, (0, (px - sq.size[1]) // 2))
        canvas.save(os.path.join(OUT, f'{name}{suffix}.png'))
        if not suffix:
            out = {'size': [px, px], 'face': disc_face(canvas, face_rgb, tol)}
    return out


def buy_sign():
    normal, lit_ = pair('buy-sign-a')
    h = 640
    out = {}
    for im, suffix in ((normal, ''), (lit_, '_lit')):
        im = im.resize((round(im.size[0] * h / im.size[1]), h), Image.LANCZOS)
        im.save(os.path.join(OUT, f'buy_sign{suffix}.png'))
        if not suffix:
            a = np.asarray(im)
            cream = near(a, CREAM, 70)
            lab, _ = ndimage.label(cream)
            sizes = ndimage.sum(cream, lab, range(1, lab.max() + 1))
            sl = ndimage.find_objects(lab)[int(np.argmax(sizes))]
            W, H = im.size
            pad = 0.06  # keep the words off the panel's ink edge
            pw, ph = (sl[1].stop - sl[1].start) / W, (sl[0].stop - sl[0].start) / H
            out = {'size': [W, H], 'label': {'x': round(sl[1].start / W + pw * pad, 4), 'y': round(sl[0].start / H + ph * pad, 4),
                                               'w': round(pw * (1 - 2 * pad), 4), 'h': round(ph * (1 - 2 * pad), 4)}}
    return out


ICON_CELLS = {'menu': (0, 0), 'auto': (0, 1), 'turbo': (0, 2), 'turbo2': (0, 3), 'minus': (1, 0), 'plus': (1, 1),
              'info': (1, 2), 'paytable': (1, 3), 'settings': (2, 0), 'sound_on': (2, 1), 'sound_off': (2, 2),
              'close': (2, 3), 'history': (3, 0), 'home': (3, 1), 'fullscreen': (3, 2), 'replay': (3, 3)}


def icons(px=192):
    sheet = np.asarray(Image.open(os.path.join(B1, 'icon-sheet-b.png')).convert('RGB')).astype(int)
    H, W = sheet.shape[:2]
    bg = np.median(np.concatenate([sheet[:8].reshape(-1, 3), sheet[-8:].reshape(-1, 3)]), axis=0)
    out = []
    for name, (r, c) in ICON_CELLS.items():
        cell = sheet[r * H // 4:(r + 1) * H // 4, c * W // 4:(c + 1) * W // 4]
        diff = np.abs(cell - bg).sum(-1)
        back = diff < 40
        lab, _ = ndimage.label(back)
        edge = set(np.unique(np.concatenate([lab[0], lab[-1], lab[:, 0], lab[:, -1]]))) - {0}
        outside = np.isin(lab, list(edge))
        alpha = np.where(outside, 0, 255).astype(np.uint8)
        # soften the cut: the anti-aliased rim against the paper becomes partly transparent
        soft = ndimage.binary_dilation(~outside, iterations=1) & outside
        alpha = np.where(soft, np.clip(diff * 255 // 120, 0, 255), alpha).astype(np.uint8)
        rgb = cell.astype(np.uint8).copy()
        variants = [(name, rgb)]
        if name == 'replay':  # the spin mark: the same arrow with its red fill → cream (ink kept), for the red face
            red = (cell[..., 0] > cell[..., 1] + 70) & (cell[..., 0] > cell[..., 2] + 60)
            cream = rgb.copy()
            cream[red] = [250, 240, 220]
            variants.append(('spin', cream))
        for vname, vrgb in variants:
            if vname in ('sound_off', 'history', 'home', 'fullscreen', 'replay'):  # nothing in the game draws these
                continue
            im = Image.fromarray(np.dstack([vrgb, alpha]))
            im = im.crop(im.getbbox())
            s = 0.78 * px / max(im.size)
            im = im.resize((round(im.size[0] * s), round(im.size[1] * s)), Image.LANCZOS)
            canvas = Image.new('RGBA', (px, px))
            canvas.alpha_composite(im, ((px - im.size[0]) // 2, (px - im.size[1]) // 2))
            canvas.save(os.path.join(OUT, f'icon_{vname}.png'))
            out.append(vname)
    return out


def main():
    os.makedirs(OUT, exist_ok=True)
    nums = {
        'console': console(),
        'plate': plate(),
        'round': discs('round-buttons-b', 'round', 256, CREAM, 70),
        'spin': discs('spin-button-a', 'spin', 320, np.array([200, 30, 42]), 90),
        'buy': buy_sign(),
        'icons': icons(),
    }
    print(json.dumps(nums, indent=1))


if __name__ == '__main__':
    main()
