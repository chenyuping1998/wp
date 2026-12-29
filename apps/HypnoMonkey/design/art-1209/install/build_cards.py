# -*- coding: utf-8 -*-
"""催眠猴 12-09：把 style frame 定稿的卡框、小圖卡、盤框做成遊戲素材（Stone 12-09 選 A）。

    /Applications/anaconda3/bin/python3 design/art-1209/install/build_cards.py

輸出 static/assets/sprites/hypnoCards/：
  card_high.png / card_high_lit.png       大圖騰的卡（H1–H5 疊在上面；Scatter 沒卡）
  card_l1..l4.png / card_l1..l4_lit.png    小圖卡（欄位金、紅、青、紫；花色由 suit 圖疊上，等 batch1 suit-sheet）
  board_frame.png                          盤框九宮格（帶寬、角件大小印出來，抄進 src/game/boardFrameScene.ts）
亮版是中獎用：Claude 調色（紅帶變亮橘紅、奶油色變淡金），和一般版同尺寸同外框。
"""
import json
import os
import sys

import numpy as np
from PIL import Image
from scipy import ndimage

HERE = os.path.dirname(os.path.abspath(__file__))
APP = os.path.abspath(os.path.join(HERE, '..', '..', '..'))
SF = os.path.join(HERE, '..', 'style-frame')
sys.path.insert(0, SF)
from mock import key, frame_geometry  # noqa: E402

DELIV = os.path.join(SF, 'delivery')
OUT = os.path.join(APP, 'static/assets/sprites/hypnoCards')
CARD_PX = 320
LOW_FIELD = {'l1': (196, 140, 52), 'l2': (150, 40, 44), 'l3': (63, 127, 124), 'l4': (96, 62, 140)}


def square(im, px):
    w, h = im.size
    s = max(w, h)
    sq = Image.new('RGBA', (s, s))
    sq.alpha_composite(im, ((s - w) // 2, (s - h) // 2))
    return sq.resize((px, px), Image.LANCZOS)


def field_mask(a):
    """the flat field: flood from a pixel left of the centred motif"""
    h, w = a.shape[:2]
    seed = (h // 2, w // 2 - int(w * 0.36))
    c = a[seed[0], seed[1], :3]
    ok = (np.abs(a[..., :3] - c).sum(2) < 120) & (a[..., 3] > 200)
    lab, _ = ndimage.label(ok)
    return lab == lab[seed], c


def clear_motif(card):
    """paint the motif out of the field: each hole row takes its own row's field colour (keeps the shadow band)"""
    a = np.asarray(card).astype(np.float32).copy()
    field, _ = field_mask(a)
    holes = ndimage.binary_fill_holes(field) & ~field
    holes = ndimage.binary_dilation(holes, iterations=6) & ndimage.binary_fill_holes(field)  # take the motif's ink edge too
    for y in np.where(holes.any(1))[0]:
        row = field[y] & ~holes[y]
        if row.any():
            a[y, holes[y], :3] = np.median(a[y, row, :3], axis=0)
    return Image.fromarray(a.astype(np.uint8), 'RGBA')


def tint_field(card, rgb):
    a = np.asarray(card).astype(np.float32).copy()
    field, c = field_mask(a)
    ratio = (a[..., :3].mean(2) / max(c.mean(), 1))[..., None]
    a[..., :3] = np.where(field[..., None], np.clip(np.array(rgb, np.float32) * ratio, 0, 255), a[..., :3])
    return Image.fromarray(a.astype(np.uint8), 'RGBA')


def lit(card, field_gain=1.0):
    """win version: red → bright orange red, cream → pale gold; optional field lift (low cards)"""
    a = np.asarray(card).astype(np.float32).copy()
    field = field_mask(a)[0] if field_gain != 1.0 else np.zeros(a.shape[:2], bool)
    r, g, b = a[..., 0], a[..., 1], a[..., 2]
    lum = a[..., :3].mean(2, keepdims=True)
    red = (r > g + 60) & (r > b + 50) & (g < 120) & ~field
    cream = (r > 200) & (g > 185) & (b > 140) & (r - b < 70) & ~field
    hot = np.array([244, 92, 60], np.float32)
    gold = np.array([255, 234, 166], np.float32)
    a[..., :3] = np.where(red[..., None], np.clip(hot * lum / 75.0, 0, 255), a[..., :3])
    a[..., :3] = np.where(cream[..., None], np.clip(gold * lum / 225.0, 0, 255), a[..., :3])
    if field_gain != 1.0:
        a[..., :3] = np.where(field[..., None], np.clip(a[..., :3] * field_gain + 18, 0, 255), a[..., :3])
    return Image.fromarray(a.astype(np.uint8), 'RGBA')


def main():
    os.makedirs(OUT, exist_ok=True)
    high = square(key(os.path.join(DELIV, 'card-high-a.png')), CARD_PX)
    high.save(os.path.join(OUT, 'card_high.png'))
    lit(high).save(os.path.join(OUT, 'card_high_lit.png'))
    low = clear_motif(key(os.path.join(DELIV, 'card-low-a.png')))
    for n, rgb in LOW_FIELD.items():
        c = square(tint_field(low, rgb), CARD_PX)
        c.save(os.path.join(OUT, f'card_{n}.png'))
        lit(c, 1.22).save(os.path.join(OUT, f'card_{n}_lit.png'))
    frame = key(os.path.join(DELIV, 'board-frame-a.png'))
    edge, slices = frame_geometry(frame)
    # the band is drawn 32 board units wide (≈ 64 px at 2× on a big screen): keep ~72 px of band in the texture
    s = 72 / (sum(edge) / 4)
    fr = frame.resize((round(frame.size[0] * s), round(frame.size[1] * s)), Image.LANCZOS)
    fr.save(os.path.join(OUT, 'board_frame.png'))
    geo = {'size': fr.size, 'band': [round(e * s) for e in edge], 'slice': [round(v * s) for v in slices]}
    print('frame (copy band/slice into src/game/boardFrameScene.ts):', geo)
    for fn in sorted(os.listdir(OUT)):
        print(fn, Image.open(os.path.join(OUT, fn)).size if fn.endswith('.png') else '')


if __name__ == '__main__':
    main()
