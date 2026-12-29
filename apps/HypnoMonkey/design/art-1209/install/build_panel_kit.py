# -*- coding: utf-8 -*-
"""催眠猴 12-09：彈窗零件（batch1 popup-frame-a、option-tiles-a、cta-button-a、feature-card-a）。

    /Applications/anaconda3/bin/python3 design/art-1209/install/build_panel_kit.py

輸出 static/assets/sprites/hypnoUi/panel_kit/，印出 src/game/panelKit.ts 要的九宮格切點（px，從圖量）：
  popup.png            彈窗框（押注、購買、付費表、規則、共用彈窗；下注列的選單／自動轉面板）
  tile.png / tile_sel.png   選項格一般／選中
  cta.png / cta_lit.png     購買／確認鈕一般／亮
  card.png             購買視窗的功能卡（底部那顆星在字區裡、會被拉長，所以補成奶油色；頂上斜紋用 round 平鋪）
切點 = 奶油色字區離邊的距離＋字區圓角（字區最大連通塊的外框量）；四角的糖果球若伸進字區，切點放大到包住它。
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
from mock import key  # noqa: E402

DELIV = os.path.join(HERE, '..', 'batch1', 'delivery')
OUT = os.path.join(APP, 'static/assets/sprites/hypnoUi/panel_kit')
CREAM = np.array([245, 236, 214])


def objects(stem):
    a = np.asarray(key(os.path.join(DELIV, stem + '.png')))
    solid = a[..., 3] > 24
    lab, _ = ndimage.label(ndimage.binary_dilation(solid, iterations=6))
    found = []
    for i, sl in enumerate(ndimage.find_objects(lab), start=1):
        m = (lab[sl] == i) & solid[sl]
        if m.sum() < 4000:
            continue
        crop = a[sl].copy()
        crop[..., 3] = np.where(m, crop[..., 3], 0)
        found.append((sl[1].start, crop))
    return [c for _, c in sorted(found, key=lambda t: t[0])]


def face_mask(a, rgb=CREAM, tol=75):
    m = (np.abs(a[..., :3].astype(int) - rgb).sum(-1) < tol) & (a[..., 3] > 200)
    lab, n = ndimage.label(m)
    sizes = ndimage.sum(m, lab, range(1, n + 1))
    return lab == (int(np.argmax(sizes)) + 1)


def slices(a, face):
    """nine-slice margins: from each edge to where the face's straight run starts (corners rounded off)"""
    h, w = face.shape
    ys, xs = np.where(face)
    x0, x1, y0, y1 = xs.min(), xs.max() + 1, ys.min(), ys.max() + 1
    # the face is a rounded rectangle: its straight top edge starts where the top row is filled
    mid_y = (y0 + y1) // 2
    mid_x = (x0 + x1) // 2
    row = face[mid_y]
    col = face[:, mid_x]
    # corner radius: how far in from x0 the face reaches its top edge row y0+1
    top_row = np.where(face[y0 + 2])[0]
    r = max(int(top_row.min() - x0), 0)
    pad = r + 6
    sl = {'l': int(x0 + pad), 'r': int(w - x1 + pad), 't': int(y0 + pad), 'b': int(h - y1 + pad)}
    # anything that is not face and not frame band inside the face's box (corner knobs) must sit in the slice
    return sl, {'l': int(x0), 'r': int(w - x1), 't': int(y0), 'b': int(h - y1)}


def save(im, name):
    im.save(os.path.join(OUT, name))


def scale_to(a, width):
    im = Image.fromarray(a)
    return im.resize((width, round(width * im.size[1] / im.size[0])), Image.LANCZOS)


def popup():
    a = objects('popup-frame-a')[0]
    im = scale_to(a, 640)
    a = np.asarray(im)
    sl, inset = slices(a, face_mask(a))
    # the corner candy knobs reach into the face: keep them whole in the corner slices
    knob = round(0.14 * im.size[0])
    sl = {k: max(v, knob) if k in ('l', 'r') else max(v, knob) for k, v in sl.items()}
    save(im, 'popup.png')
    return {'size': list(im.size), 'slice': sl, 'inset': inset}


def pair(stem, names, width, face_rgb, tol):
    objs = objects(stem)[:2]
    out = {}
    for o, name in zip(objs, names):
        im = scale_to(o, width)
        a = np.asarray(im)
        sl, inset = slices(a, face_mask(a, face_rgb, tol))
        save(im, name + '.png')
        out[name] = {'size': list(im.size), 'slice': sl, 'inset': inset}
    return out


def card():
    a = objects('feature-card-a')[0].copy()
    face = face_mask(a)
    # the star at the foot of the field: fill the field's holes with cream (the star is not cream, so it is a hole)
    filled = ndimage.binary_fill_holes(face)
    hole = ndimage.binary_dilation(filled & ~face, iterations=4) & filled
    # patch it with the field's own paper from beside it (a flat fill showed as a ghost star)
    ys, xs = np.where(hole)
    shift = (xs.max() - xs.min()) + 12
    src_x = np.where(xs - shift >= 0, xs - shift, xs + shift)
    a[ys, xs] = a[ys, src_x]
    im = scale_to(a, 400)
    a = np.asarray(im)
    sl, inset = slices(a, face_mask(a))
    save(im, 'card.png')
    return {'size': list(im.size), 'slice': sl, 'inset': inset}


def main():
    os.makedirs(OUT, exist_ok=True)
    nums = {
        'popup': popup(),
        'tiles': None,
        'cta': None,
        'card': card(),
    }
    # tiles: normal = cream face, selected = red face
    objs = objects('option-tiles-a')[:2]
    t = {}
    for o, name, rgb in zip(objs, ('tile', 'tile_sel'), (CREAM, np.array([200, 32, 40]))):
        im = scale_to(o, 240)
        a = np.asarray(im)
        sl, inset = slices(a, face_mask(a, rgb, 110))
        save(im, name + '.png')
        t[name] = {'size': list(im.size), 'slice': sl, 'inset': inset}
    nums['tiles'] = t
    c = {}
    for o, name in zip(objects('cta-button-a')[:2], ('cta', 'cta_lit')):
        im = scale_to(o, 320)
        a = np.asarray(im)
        # the button face is red / orange: measure the gold rim's inside instead (the face = largest non-gold run)
        rgb = np.asarray(a[a.shape[0] // 2, a.shape[1] // 2, :3]).astype(int)
        sl, inset = slices(a, face_mask(a, rgb, 90))
        # one slice for both drawings (drawn texel for texel in the same box): the lit one's deeper shadow
        # measured a 39 px foot and left a notch at the sides
        sl = {'l': 34, 'r': 34, 't': 32, 'b': 36}
        save(im, name + '.png')
        c[name] = {'size': list(im.size), 'slice': sl, 'inset': inset}
    nums['cta'] = c
    print(json.dumps(nums))


if __name__ == '__main__':
    main()
