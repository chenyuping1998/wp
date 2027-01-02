"""D 段總覽與盤面樣張 → 樣張/第2批D_*.png。先跑 heist_parts.py"""
import numpy as np
from PIL import Image, ImageDraw, ImageFont

import heist_batch1 as b1
import heist_batch2_mock as mock
import heist_common as hc

OUT = hc.PROP / '樣張'
font = ImageFont.truetype('C:/Windows/Fonts/msjh.ttc', 20)
Z, BX, BY = 3, 480, 190


def k(code, i):
    return mock.load(f'{code}/k{i:02d}')


def overview():
    rows = [('HS-bag', '錢袋'), ('GR-wheel', '大轉盤'), ('fx-dust', '落地塵土'), ('fx-cash', '鈔票噴飛')]
    o = Image.new('RGBA', (130 + 8 * 240, 1250), hc.rgb('steel0') + (255,))
    d, y = ImageDraw.Draw(o), 10
    for code, zh in rows:
        z = 2 if code == 'GR-wheel' else 3
        h = k(code, 1).shape[0] * z
        d.text((8, y + h // 2 - 12), zh, font=font, fill='white')
        for i in range(8):
            f = k(code, i + 1)
            b1.paste(o, f, 130 + i * 240, y, z)
        y += h + 12
    d.text((8, y + 60), '大門', font=font, fill='white')
    b1.paste(o, mock.load('GR-door'), 130, y, 2)
    d.text((800, y + 60), '盤框角\n（主遊戲／\nHold & Spin）', font=font, fill='white')
    b1.paste(o, mock.load('frame'), 950, y, 4); b1.paste(o, mock.load('HS-frame'), 1350, y, 4)
    o.crop((0, 0, o.width, y + 394)).convert('RGB').save(OUT / '第2批D_總覽.png')


def scenes():
    cut = {n: mock.load(n) for n in ('HK', 'LS', 'DM', 'lamp-off', 'lamp-on', 'lamp-alarm', 'bg-mg')}
    cut['frame'] = mock.load('HS-frame')
    t = {'.': mock.load('HS-slot-empty'), 'K': b1.amount(mock.load('K'), '1000x', 'cyan2'), 'D': mock.load('D'), 'X': mock.load('D-spent'), 'A': mock.load('A'),
         'V1': b1.amount(mock.load('V1'), '5x', 'ink0'), 'V2': b1.amount(mock.load('V2'), '25x', 'ink0'), 'V3': b1.amount(mock.load('V3'), '500x', 'ink0')}
    hs = ['V1 . K . V2', '. D V1 V2 .', 'V3 . A . X', '. V1 . . V2']
    board = {(c, r): t[s] for r, row in enumerate(hs) for c, s in enumerate(row.split())}
    cv = b1.stage(cut, board, 'HK', '第2批D_HoldSpin.png', dim=True)
    for (c, r), s in ((((c, r), s) for r, row in enumerate(hs) for c, s in enumerate(row.split()))):
        if s in ('V1', 'V2', 'V3', 'K'):
            b1.paste(cv, mock.load('HS-slot-lock'), BX + c * 192, BY + r * 144, Z)
    # 塵土：V1（第 4 列第 2 欄）落地那一拍；地面對到牌底
    b1.paste(cv, k('fx-dust', 3), BX + 192, BY + 4 * 144 - 6 - 31 * Z, Z)
    b1.paste(cv, k('fx-dust', 5), BX + 2 * 192, BY + 2 * 144 - 6 - 31 * Z, Z)
    b1.paste(cv, k('HS-bag', 5), 960 - 96, 990 - 53 * Z, Z)
    b1.paste(cv, k('fx-cash', 3), 960 - 96, 990 - 53 * Z - 150, Z)
    cv.convert('RGB').save(OUT / '第2批D_HoldSpin.png')
    # GRAND：關到剩一點縫、關上＋轉盤
    cv = b1.stage(cut, board, 'HK', '第2批D_GRAND.png', dim=True)
    b1.paste(cv, mock.load('GR-door'), BX, BY, Z)
    b1.paste(cv, k('GR-wheel', 1), 960 - 48 * Z, BY + 96 * Z - 48 * Z, Z)
    b1.paste(cv, k('HS-bag', 7), 960 - 96, 990 - 53 * Z, Z)
    cv.convert('RGB').save(OUT / '第2批D_GRAND.png')


overview()
scenes()
