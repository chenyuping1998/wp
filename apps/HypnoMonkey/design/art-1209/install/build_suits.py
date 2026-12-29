# -*- coding: utf-8 -*-
"""催眠猴 12-09：小圖 L1–L4 換成花色（batch1 suit-sheet-b），並做「卡片＋圖騰」合成圖給付費表、開場頁。

    /Applications/anaconda3/bin/python3 design/art-1209/install/build_suits.py

L1 星（金卡）、L2 月（紅卡）、L3 菱（青卡）、L4 心（紫卡）——和舊票券同一對應。
  static/assets/sprites/hypnoSymbols/l1..l4.png   512 畫布、花色置中（遊戲畫在 LOW_SYMBOL_SIZE，疊在 card_l* 上）
  static/assets/sprites/hypnoCards/tile_*.png      H1–H5、L1–L4 卡片＋圖騰 256 px（和盤面同比例：卡 0.96 格、圖騰 0.84 格）
舊的 l1..l4 先備份到 _upload_backups/HypnoMonkey-before-1209-optimize/symbols-old/。
"""
import os
import shutil
import sys

from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
APP = os.path.abspath(os.path.join(HERE, '..', '..', '..'))
sys.path.insert(0, os.path.join(HERE, '..', 'style-frame'))
from mock import key  # noqa: E402

SHEET = os.path.join(HERE, '..', 'batch1', 'delivery', 'suit-sheet-b.png')
SYM = os.path.join(APP, 'static/assets/sprites/hypnoSymbols')
CARDS = os.path.join(APP, 'static/assets/sprites/hypnoCards')
BACKUP = '/Users/stone/stake-engine/_upload_backups/HypnoMonkey-before-1209-optimize/symbols-old'
# sheet quadrant → symbol (top left star, top right moon, bottom left heart, bottom right diamond)
QUAD = {'l1': (0, 0), 'l2': (1, 0), 'l4': (0, 1), 'l3': (1, 1)}
SUIT_BOX = 0.70        # the suit's fit box on its 512 canvas (→ about 0.61 of the card on the board)
SUIT_GAIN = {'l3': 1.08}  # the narrow diamond reads smaller than the others at the same height
CARD, HIGH, LOW = 0.96, 0.84, 0.84   # in cells, as on the board (symbolCards.ts, constants.ts)
TILE = 256


def suits():
    sheet = Image.open(SHEET).convert('RGB')
    w, h = sheet.size
    out = {}
    for name, (qx, qy) in QUAD.items():
        q = sheet.crop((qx * w // 2, qy * h // 2, (qx + 1) * w // 2, (qy + 1) * h // 2))
        tmp = os.path.join('/private/tmp', f'_suit_{name}.png')
        q.save(tmp)
        shape = key(tmp)
        os.remove(tmp)
        s = SUIT_BOX * SUIT_GAIN.get(name, 1.0) * 512 / max(shape.size)
        shape = shape.resize((round(shape.size[0] * s), round(shape.size[1] * s)), Image.LANCZOS)
        canvas = Image.new('RGBA', (512, 512))
        canvas.alpha_composite(shape, ((512 - shape.size[0]) // 2, (512 - shape.size[1]) // 2))
        out[name] = canvas
    return out


def tile(card, art, art_cells):
    cell = TILE / CARD
    t = card.resize((TILE, TILE), Image.LANCZOS)
    a = art.resize((round(cell * art_cells),) * 2, Image.LANCZOS)
    t.alpha_composite(a, ((TILE - a.size[0]) // 2, (TILE - a.size[1]) // 2))
    return t


def main():
    os.makedirs(BACKUP, exist_ok=True)
    for n in ('l1', 'l2', 'l3', 'l4'):
        src, dst = os.path.join(SYM, f'{n}.png'), os.path.join(BACKUP, f'{n}.png')
        if not os.path.exists(dst):
            shutil.copy(src, dst)
    for n, im in suits().items():
        im.save(os.path.join(SYM, f'{n}.png'))
    for i in range(1, 6):
        art = Image.open(os.path.join(SYM, f'h{i}.png')).convert('RGBA')
        tile(Image.open(os.path.join(CARDS, 'card_high.png')), art, HIGH).save(os.path.join(CARDS, f'tile_h{i}.png'))
    for i in range(1, 5):
        art = Image.open(os.path.join(SYM, f'l{i}.png')).convert('RGBA')
        tile(Image.open(os.path.join(CARDS, f'card_l{i}.png')), art, LOW).save(os.path.join(CARDS, f'tile_l{i}.png'))
    print('ok')


if __name__ == '__main__':
    main()
