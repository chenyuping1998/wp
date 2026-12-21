"""KO Arcade 獎圖底卡（美術需求單 §6-2，程式畫，12-18）。

64×42 點、鎖 palette_koarcade.json：外框 ink0 1 點、上緣 1 點高光、下緣 2 點陰影、中間平塗、四角各缺 1 點（圓角）。
H1 金、H2 金（深一階，跟 H1 分得開）、H3 擂台紅、H4 粉、H5 青、L 按鈕座深灰、SP 深靛。
中間平塗加每 4 點一顆的暗色網點，多一點材質又不搶獎圖。

    python design/cels/build_ko_cards.py   → static/assets/sprites/koArcade/cards/card_<碼>.png
"""
import json
from pathlib import Path

from PIL import Image

APP = Path(__file__).resolve().parents[2]
PAL = json.loads((APP / 'design/palette_koarcade.json').read_text(encoding='utf-8'))
OUT = APP / 'static/assets/sprites/koArcade/cards'

# 碼: (高光, 主色, 網點色, 陰影)：主色用該色最暗一階，獎圖才跳得出來（12-18 第一版太亮，腰帶、飲料罐會吃進底色）
CARDS = {
    'H1': ('gold0', 'orange0', 'skin0', 'ink1'),
    'H2': ('orange0', 'skin0', 'ink1', 'ink0'),
    'H3': ('red0', 'pink0', 'ink1', 'ink0'),
    'H4': ('pink1', 'pink0', 'ink1', 'ink0'),
    'H5': ('cyan1', 'cyan0', 'night0', 'ink1'),
    'L': ('steel0', 'concrete0', 'ink1', 'ink0'),
    'SP': ('night2', 'night1', 'night0', 'ink1'),
}


def rgb(name):
    v = PAL[name]
    return tuple(int(v[i:i + 2], 16) for i in (1, 3, 5)) + (255,)


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    W, H = 64, 42
    for code, (hi, mid, dot, lo) in CARDS.items():
        im = Image.new('RGBA', (W, H))
        px = im.load()
        for y in range(H):
            for x in range(W):
                edge = x in (0, W - 1) or y in (0, H - 1)
                corner = (x in (0, W - 1)) and (y in (0, H - 1))
                if corner:
                    continue
                if edge:
                    px[x, y] = rgb('ink0')
                elif y == 1:
                    px[x, y] = rgb(hi)
                elif y >= H - 3:
                    px[x, y] = rgb(lo)
                else:
                    px[x, y] = rgb(dot) if x % 4 == 1 and y % 4 == 1 else rgb(mid)   # 稀疏網點
        im.save(OUT / f'card_{code}.png')
    print(OUT, len(CARDS))


if __name__ == '__main__':
    main()
