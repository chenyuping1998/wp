"""整段動作的連續畫格總覽 → D:/AI-work/temp/heist/seq_<頁>.png（檢查用）與 樣張/第2批中間格_*.png
    python design/cels/heist_seq_sheet.py"""
import json

import numpy as np
from PIL import Image, ImageDraw, ImageFont

import heist_common as hc

SEQ, TMP = hc.CUT / 'seq', 'D:/AI-work/temp/heist/'
font = ImageFont.truetype('C:/Windows/Fonts/msjh.ttc', 13)
ACTS = ['watch', 'collect', 'dynamite', 'key', 'alarm', 'win-small', 'win-big', 'win-big-low', 'sigh', 'grand', 'flourish']


def strip(code, z, crop):
    fs = [Image.open(p) for p in sorted((SEQ / code).glob('f*.png'))]
    tags = json.loads((SEQ / code / 'tags.json').read_text(encoding='utf-8'))
    if crop:
        m = np.any([np.array(f)[..., 3] > 0 for f in fs], 0)
        xs, ys = np.nonzero(m.any(0))[0], np.nonzero(m.any(1))[0]
        fs = [f.crop((xs[0] - 1, ys[0] - 1, xs[-1] + 2, ys[-1] + 2)) for f in fs]
    return [f.resize((f.width * z, f.height * z), 0) for f in fs], tags


def page(codes, out, z=1, crop=True, width=2000):
    rows = [strip(c, z, crop) for c in codes]
    H = sum(r[0][0].height + 20 for r in rows)
    o = Image.new('RGB', (max(sum(f.width + 2 for f in r[0]) for r in rows), H), hc.rgb('steel0'))
    d, y = ImageDraw.Draw(o), 0
    for c, (fs, tags) in zip(codes, rows):
        x = 0
        for i, (f, t) in enumerate(zip(fs, tags)):
            o.paste(f, (x, y + 18), f)
            d.text((x + 2, y), (c + ' ' if i == 0 else '') + t, font=font, fill='white' if t != '·' else hc.rgb('gold0'))
            x += f.width + 2
        y += fs[0].height + 20
    o.save(out)


if __name__ == '__main__':
    for w in ('HK', 'LS', 'DM'):
        for k in range(0, 11, 3):
            page([f'{w}-{a}' for a in ACTS[k:k + 3]], f'{TMP}seq_{w}{k // 3}.png')
    page([f'{s}-act' for s in ('H1', 'H2', 'H3', 'H4', 'L1', 'L2', 'L3', 'L4')], f'{TMP}seq_sym.png', 2)
    page([f'{s}-idle-motion' for s in ('H1', 'H2', 'H3', 'H4', 'L1', 'L2', 'L3', 'L4')], f'{TMP}seq_idle.png', 2)
    page(['W-act', 'K-collect', 'A-spin', 'D-blast'], f'{TMP}seq_tile.png', 2, False)
    page([f'{s}-idle-motion' for s in ('W', 'V1', 'V2', 'V3', 'K', 'D')], f'{TMP}seq_tileidle.png', 2)
    page([f'{w}-idle-blink' for w in ('HK', 'LS', 'DM')], f'{TMP}seq_blink.png', 3)
