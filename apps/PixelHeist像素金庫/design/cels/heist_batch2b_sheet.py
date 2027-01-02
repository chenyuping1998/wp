"""B 段總覽：每人一張，11 個動作 × 關鍵格 → 樣張/第2批B_<代號>.png"""
from PIL import Image, ImageDraw, ImageFont

import heist_common as hc

ACTS = 'watch collect dynamite key alarm win-small win-big win-big-low sigh grand flourish'.split()
ZH = dict(zip(ACTS, '盯盤 收錢 引爆 開鎖 警報 小獎 大獎 大獎低版 嘆氣 GRAND 亮相'.split()))
font = ImageFont.truetype('C:/Windows/Fonts/msjh.ttc', 18)
for w in ('HK', 'LS', 'DM'):
    o = Image.new('RGB', (90 + 8 * 176, 11 * 180), hc.PAL['night1'] if isinstance(hc.PAL['night1'], str) else tuple(hc.PAL['night1']))
    d = ImageDraw.Draw(o)
    for r, a in enumerate(ACTS):
        d.text((8, r * 180 + 90), ZH[a], font=font, fill='white')
        for c, p in enumerate(sorted((hc.CUT / 'keys' / f'{w}-{a}').glob('k*.png'))):
            im = Image.open(p).crop((0, 10, 176, 190))
            o.paste(im, (90 + c * 176, r * 180), im)
    o.save(hc.PROP / '樣張' / f'第2批B_{w}.png')
