#!/usr/bin/env python3
"""Inputs for the 2026-11-13 review-fix art order (symbols + layered backgrounds).
Run: /Applications/anaconda3/bin/python3 design/審核修正_20261113/build_inputs.py
"""
from pathlib import Path
import math, random
from PIL import Image, ImageDraw

HERE = Path(__file__).resolve().parent
APP = HERE.parents[1]
INP = HERE / 'inputs'; INP.mkdir(exist_ok=True)
PAPER = (229, 226, 214)
INK = (27, 28, 34)

def on(bg, im):
    base = Image.new('RGB', im.size, bg); base.paste(im, (0, 0), im if im.mode == 'RGBA' else None); return base

# 1. approved cast v3 (line language, palette, faces)
for who, name in (('dj', '角色_DJ_定案'), ('host', '角色_主持人_定案')):
    im = Image.open(APP / f'design/cast_v3_加粗_20261110/拆層/{who}/assembled.png').convert('RGBA')
    on(PAPER, im).save(INP / f'{name}.png')

# 2. current symbols = identity references only
SYM = APP / 'static/assets/sprites/staticShiftSymbolsInk'
for n in ['h1','h2','h3','h4','l1','l2','l3','l4','l5','w','p','s']:
    im = Image.open(SYM / f'{n}.png').convert('RGBA').resize((1024, 1024), Image.LANCZOS)
    on(PAPER, im).save(INP / f'現況_{n.upper()}.png')

# 3. current MG plate = composition reference
Image.open(APP / 'static/assets/sprites/staticShiftBackgroundInk/bg_base.png').convert('RGB').save(INP / '現況_背景_MG.png')

# 4. blank cards: the frame geometry every card shares (house-rules C3)
N = 1024; BAND = round(N * 0.05); LINE = 10
def blank(band_rgb, field_rgb, seed):
    rnd = random.Random(seed)
    im = Image.new('RGB', (N, N), band_rgb); d = ImageDraw.Draw(im)
    d.rectangle([BAND, BAND, N - BAND - 1, N - BAND - 1], fill=field_rgb)
    def wobbly_rect(inset, w):
        pts = []
        for side in range(4):
            for i in range(9):
                t = i / 8
                x, y = [(inset + t * (N - 2 * inset), inset), (N - inset, inset + t * (N - 2 * inset)),
                        (N - inset - t * (N - 2 * inset), N - inset), (inset, N - inset - t * (N - 2 * inset))][side]
                j = rnd.uniform(-1.2, 1.2)
                pts.append((x + (j if side % 2 else 0), y + (0 if side % 2 else j)))
        d.line(pts + [pts[0]], fill=INK, width=w, joint='curve')
    wobbly_rect(LINE // 2 + 1, LINE)
    wobbly_rect(BAND, LINE - 2)
    return im
CARDS = {
    '空白卡_H1_鏽紅底': ((229, 226, 214), (180, 72, 58)),
    '空白卡_H2_訊號綠底': ((229, 226, 214), (184, 208, 128)),
    '空白卡_H3_灰藍底': ((229, 226, 214), (130, 148, 182)),
    '空白卡_H4_青綠底': ((229, 226, 214), (63, 127, 134)),
    '空白卡_小圖_深靛底': ((83, 94, 136), (42, 44, 56)),
    '空白卡_W_黃底': ((229, 226, 214), (242, 182, 50)),
    '空白卡_P_紫底': ((229, 226, 214), (90, 74, 138)),
}
for i, (name, (band, field)) in enumerate(CARDS.items()):
    blank(band, field, i).save(INP / f'{name}.png')
print('inputs ->', INP)
