# -*- coding: utf-8 -*-
"""催眠猴 12-09：下注列上方的兩個道具（props-row-a：旋轉棒棒糖招牌、氣球沙包）＋轉場布幕（curtain-a）。

    /Applications/anaconda3/bin/python3 design/art-1209/install/build_props.py

版位照舊檔（遊戲端 backgroundScene.ts 不用改）：
  · prop_spiral_sign.png 512×1024：圓招牌（連四顆糖球，整片會轉）在 y 0.026–0.48 的框裡置中；
    下面 0.48–1.0 是不動的柱子＋底座（柱子拉長或縮短補滿，底座不變形），底座貼畫布底。
  · prop_balloons.png 512×1024：沙包貼畫布底、填滿畫布寬；氣球網格 v>0.86 不動（繩結略高於 0.86，那裡幾乎不動）。
  · curtain.png：轉場時左右各一片拉到半個畫面寬，存 640×960。
舊檔備份到 _upload_backups/HypnoMonkey-before-1209-optimize/props-old/。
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
BACKUP = '/Users/stone/stake-engine/_upload_backups/HypnoMonkey-before-1209-optimize/props-old'
W, H = 512, 1024
FACE_TOP, FACE_END = 0.026, 0.48


def objects(stem):
    a = np.asarray(key(os.path.join(DELIV, stem + '.png')))
    solid = a[..., 3] > 24
    lab, _ = ndimage.label(ndimage.binary_dilation(solid, iterations=6))
    found = []
    for i, sl in enumerate(ndimage.find_objects(lab), start=1):
        m = (lab[sl] == i) & solid[sl]
        if m.sum() < 5000:
            continue
        crop = a[sl].copy()
        crop[..., 3] = np.where(m, crop[..., 3], 0)
        found.append((sl[1].start, crop))
    return [c for _, c in sorted(found, key=lambda t: t[0])]


def widths(a):
    al = a[..., 3] > 60
    out = np.zeros(a.shape[0], int)
    for y in range(a.shape[0]):
        xs = np.where(al[y])[0]
        out[y] = xs[-1] - xs[0] + 1 if len(xs) else 0
    return out


def sign(a):
    w = widths(a)
    mw = w.max()
    cy = int(np.mean(np.where(w >= mw - 2)[0]))  # the side knobs' row = the face centre
    al = a[..., 3] > 60
    xs = np.where(al[cy])[0]
    cx = (xs[0] + xs[-1]) / 2
    half = mw / 2 + 2
    face = Image.fromarray(a).crop((round(cx - half), round(cy - half), round(cx + half), round(cy + half)))
    stand = a[round(cy + half):]
    # the post is the narrow run; the base starts where the width grows again near the bottom
    sw = widths(stand)
    post_w = np.median(sw[: len(sw) // 2])
    base_top = len(sw) - int(np.argmax((sw[::-1] <= post_w * 1.3)))
    frame_h = (FACE_END - FACE_TOP) * H
    s = (frame_h - 4) / (2 * half)
    face = face.resize((round(face.size[0] * s), round(face.size[1] * s)), Image.LANCZOS)
    canvas = Image.new('RGBA', (W, H))
    fy = FACE_TOP * H + (frame_h - face.size[1]) / 2
    canvas.alpha_composite(face, (round(W / 2 - face.size[0] / 2), round(fy)))
    sx = round(cx * s)  # stand x offset follows the face centre
    post = Image.fromarray(stand[:base_top])
    base = Image.fromarray(stand[base_top:])
    base = base.resize((round(base.size[0] * s), max(1, round(base.size[1] * s))), Image.LANCZOS)
    post_h = round(H * (1 - FACE_END)) - base.size[1] + 2  # +2: overlap the face's bottom knob seam
    post = post.resize((round(post.size[0] * s), post_h), Image.LANCZOS)
    x0 = round(W / 2 - sx)
    canvas.alpha_composite(post, (x0, round(H * FACE_END) - 2))
    canvas.alpha_composite(base, (x0, H - base.size[1]))
    return canvas


def balloons(a):
    w = widths(a)
    h = len(w)
    # the knot: the narrowest row in the lower third above the bag
    lo = int(h * 0.62)
    hi = int(h * 0.9)
    knot = lo + int(np.argmin(w[lo:hi]))
    # fill the canvas (the new cords are short: putting the knot on 0.86 would halve the cluster); the bag and
    # knot then sit a little above 0.86, where the mesh barely moves (weight < 0.05)
    s = min((H - 6) / h, (W - 24) / a.shape[1])
    im = Image.fromarray(a)
    im = im.resize((round(a.shape[1] * s), round(h * s)), Image.LANCZOS)
    canvas = Image.new('RGBA', (W, H))
    canvas.alpha_composite(im, (round((W - im.size[0]) / 2), H - im.size[1]))
    print('balloons knot at v =', round((H - im.size[1] + knot * s) / H, 3))
    return canvas


def main():
    os.makedirs(BACKUP, exist_ok=True)
    for fn in ('prop_spiral_sign.png', 'prop_balloons.png', 'curtain.png'):
        if not os.path.exists(os.path.join(BACKUP, fn)):
            shutil.copy(os.path.join(OUT, fn), os.path.join(BACKUP, fn))
    left, right = objects('props-row-a')[:2]
    sign(left).save(os.path.join(OUT, 'prop_spiral_sign.png'))
    balloons(right).save(os.path.join(OUT, 'prop_balloons.png'))
    c = Image.open(os.path.join(DELIV, 'curtain-a.png')).convert('RGB').resize((640, 960), Image.LANCZOS)
    c.save(os.path.join(OUT, 'curtain.png'))
    print('ok')


if __name__ == '__main__':
    main()
