"""C 段總覽 → 樣張/第2批C_獎圖.png、第2批C_牌.png；真盤面用 heist_batch2_mock.main('第2批C')"""
from PIL import Image, ImageDraw, ImageFont

import heist_batch2_mock as mock
import heist_common as hc

font = ImageFont.truetype('C:/Windows/Fonts/msjh.ttc', 20)
PAGES = {
    '獎圖': (3, [('H1-act', 'H1 金條'), ('H2-act', 'H2 鑽石'), ('H3-act', 'H3 名錶'), ('H4-act', 'H4 珠寶盒'), ('L1-act', 'L1 圓轉盤'), ('L2-act', 'L2 方轉盤'),
                ('L3-act', 'L3 三角轉盤'), ('L4-act', 'L4 星形轉盤'), ('W-act', 'W 面罩')]),
    '牌': (3, [('V1-lock', 'V1 鎖住'), ('V1-open', 'V1 開門'), ('V2-lock', 'V2 鎖住'), ('V2-open', 'V2 開門'), ('V3-lock', 'V3 鎖住'), ('V3-open', 'V3 開門'),
              ('D-land', '炸藥落地'), ('D-blast', '爆炸'), ('D-wave', '火浪'), ('K-land', '鑰匙落地'), ('K-collect', '鑰匙吸收'), ('A-land', '警報落地'), ('A-spin', '警報旋轉')]),
}
for name, (z, rows) in PAGES.items():
    fs = [[Image.open(p) for p in sorted((hc.CUT / 'keys' / c).glob('k*.png'))] for c, _ in rows]
    hs = [r[0].height * z + 8 for r in fs]
    o = Image.new('RGB', (130 + 8 * (max(r[0].width for r in fs) * z + 6), sum(hs)), hc.rgb('night1'))
    d, y = ImageDraw.Draw(o), 0
    for (c, zh), r, h in zip(rows, fs, hs):
        d.text((8, y + h // 2 - 12), zh, font=font, fill='white')
        for i, im in enumerate(r):
            im = im.resize((im.width * z, im.height * z), 0)
            o.paste(im, (130 + i * (im.width + 6), y + 4), im)
        y += h
    o.save(hc.PROP / '樣張' / f'第2批C_{name}.png')
mock.main('第2批C')
