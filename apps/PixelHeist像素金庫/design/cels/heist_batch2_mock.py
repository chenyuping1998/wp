"""Pixel Heist 第 2 批 A 段（12-24）收圖樣張：全部獎圖上盤、Hold & Spin 的空格／鎖扣／焦黑格。

    python design/cels/heist_batch2_mock.py     # 先跑 build_heist_inputs.py

讀 cut/*.png，輸出 proposals/PixelHeist像素金庫/樣張/第2批A_*.png。盤面拼法沿用 heist_batch1.stage()。
"""
import numpy as np
from PIL import Image

import heist_batch1 as b1
import heist_common as hc

HIGH, LOW = ('purple0', 'purple1'), ('night0', 'night1')


def load(n):
    return np.array(Image.open(hc.CUT / f'{n}.png').convert('RGBA'))


def on(card, sym):
    c = Image.fromarray(b1.card(*card))
    c.alpha_composite(Image.fromarray(load(sym)), (9, 1))
    return np.array(c)


def grown(tile, over):
    """60×44 的牌上疊 64×48 的鎖扣"""
    c = Image.new('RGBA', (64, 48))
    c.alpha_composite(Image.fromarray(tile), (2, 2))
    c.alpha_composite(Image.fromarray(over), (0, 0))
    return np.array(c)


def main(tag='第2批A'):
    cut = {n: load(n) for n in ('HK', 'LS', 'DM', 'frame', 'lamp-off', 'lamp-on', 'lamp-alarm', 'bg-mg')}
    t = {**{s: on(HIGH, s) for s in ('H1', 'H2', 'H3', 'H4')}, **{s: on(LOW, s) for s in ('L1', 'L2', 'L3', 'L4')}}
    # WILD 字暫代：只看牌面夠不夠寬
    w = load('W')
    x = 13
    for ch, cols in (('W', 5), ('I', 3), ('L', 4), ('D', 4)):
        g = {'W': ['10001', '10001', '10101', '10101', '01010'], 'I': ['111', '010', '010', '010', '111'], 'L': ['1000', '1000', '1000', '1000', '1111'],
             'D': ['1110', '1001', '1001', '1001', '1110']}[ch]
        for r, row in enumerate(g):
            for c, v in enumerate(row):
                if v == '1':
                    w[32 + r * 2 - 1:32 + r * 2 + 1, x + c * 2:x + c * 2 + 2] = hc.rgb('gold1') + (255,)
        x += cols * 2 + 1
    t['W'] = w
    t.update(V1=b1.amount(load('V1'), '5x', 'ink0'), V2=b1.amount(load('V2'), '25x', 'ink0'), V3=b1.amount(load('V3'), '500x', 'ink0'))
    mg = ['H1 L1 H4 L2 H2', 'L3 W L4 V2 H3', 'H2 H3 V1 W L1', 'L4 L2 H1 L3 V3']
    for who in ('HK', 'DM'):
        b1.stage(cut, {(c, r): t[s] for r, row in enumerate(mg) for c, s in enumerate(row.split())}, who, f'{tag}_主遊戲_{who}.png')
    lock = load('HS-slot-lock')
    t.update({'.': load('HS-slot-empty'), 'K': b1.amount(load('K'), '1000x', 'cyan2'), 'D': load('D'), 'X': load('D-spent'), 'A': load('A')})
    hs = ['V1 . K . V2', '. D V1 V2 .', 'V3 . A . X', '. V1 . . V2']
    cv = b1.stage(cut, {(c, r): t[s] for r, row in enumerate(hs) for c, s in enumerate(row.split())}, 'HK', f'{tag}_HoldSpin.png', dim=True)
    Z, bx, by = 3, (1920 - 960) // 2, 190
    for r, row in enumerate(hs):
        for c, s in enumerate(row.split()):
            if s in ('V1', 'V2', 'V3', 'K'):
                b1.paste(cv, lock, bx + c * 64 * Z, by + r * 48 * Z, Z)
    for r in range(4):
        b1.paste(cv, load('HS-laser-on' if r % 2 else 'HS-laser-off'), bx - 60, by + r * 48 * Z + 48, Z)
    cv.convert('RGB').save(b1.OUT / f'{tag}_HoldSpin.png')


if __name__ == '__main__':
    main()
