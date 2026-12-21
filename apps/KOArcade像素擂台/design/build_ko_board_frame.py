"""KO Arcade 盤框（12-19）：擂台三色繩，取代英雄小隊的石框 board_frame_camp_stone.png。

第 1 批選定的盤框 C（design/source/batch1/frame.png）是角柱＋三條繩，原比例邊寬將近 40 點，
直接拼會讓盤面在版面裡縮小約兩成。所以沿用它的繩子配色與畫法（墨框、三點本色、一點暗面、亮點斑），
壓進原本的框格：350×238 點、盤面窗 320×210 在 (15, 14)（constants.ts BOARD_FRAME_ART 不用改）。
從外到內：紅繩、奶油繩、藍繩，每條 2 色＋1 暗＋墨線（共用墨線，三條共 13 點），四邊一樣；四角是鋼柱頭（程式畫）。

    python design/build_ko_board_frame.py → static/assets/sprites/koArcade/hud/board_frame.png
"""
import json
from pathlib import Path

import numpy as np
from PIL import Image

APP = Path(__file__).resolve().parents[1]
PAL = json.loads((APP / 'design/palette_koarcade.json').read_text(encoding='utf-8'))
OUT = APP / 'static/assets/sprites/koArcade/hud/board_frame.png'
W, H, IX, IY, BW, BH = 350, 238, 15, 14, 320, 210


def c(name):
    v = PAL[name]
    return np.array([int(v[i:i + 2], 16) for i in (1, 3, 5)] + [255], np.uint8)


INK = c('ink0')
# 每條繩：(本色, 暗面, 亮點)；顏色取自 frame.png 的繩子
ROPES = [(c('red1'), c('red0'), c('orange2')), (c('cloth1'), c('concrete2'), c('cloth1')),
         (c('night2'), c('night1'), c('steel2'))]


def rope_band(length, along_x):
    """一條 13 點寬的三色繩帶（外 → 內），沿 x 或 y 方向，長 length"""
    band = np.zeros((13, length, 4), np.uint8)
    band[0] = INK
    y = 1
    for body, dark, spark in ROPES:
        band[y:y + 2] = body
        band[y + 2] = dark
        # 繩子的編織亮點：每 7 點一小段（照 frame.png 紅繩上的亮斑）
        for x in range(2, length, 7):
            band[y, x:x + 2] = spark
        band[y + 3] = INK
        y += 4
    return band if along_x else band.transpose(1, 0, 2)


def post(w, h):
    """鋼柱頭：墨框、鋼色三階、左上亮、右下暗，內緣粉／青邊光"""
    p = np.zeros((h, w, 4), np.uint8)
    p[:, :] = INK
    p[1:-1, 1:-1] = c('steel1')
    p[1:3, 1:-1] = c('steel2')
    p[1:-1, 1:3] = c('steel2')
    p[-3:-1, 2:-1] = c('steel0')
    p[2:-1, -3:-1] = c('steel0')
    p[3:5, 3:5] = c('cloth1')            # 高光點
    p[-2, 2:-2] = c('pink1')             # 底緣粉色邊光
    p[2:-2, -2] = c('cyan1')             # 右緣青色邊光
    return p


def main():
    img = np.zeros((H, W, 4), np.uint8)
    # 繩帶貼著外緣（頂 14 → 帶 13 ＋ 1 點空隙；側 15 → 13 ＋ 2）
    top = rope_band(W, True)
    img[0:13] = top
    img[H - 13:H] = top[::-1]
    side = rope_band(H, False)
    img[:, 0:13] = np.where(side[..., 3:] > 0, side, img[:, 0:13])
    img[:, W - 13:W] = np.where(side[:, ::-1, 3:] > 0, side[:, ::-1], img[:, W - 13:W])
    # 四角柱頭蓋住繩子交叉處
    pw, ph = 17, 16
    pp = post(pw, ph)
    for (x, y, fx, fy) in [(0, 0, False, False), (W - pw, 0, True, False), (0, H - ph, False, True),
                           (W - pw, H - ph, True, True)]:
        q = pp[:, ::-1] if fx else pp
        q = q[::-1] if fy else q
        img[y:y + ph, x:x + pw] = q
    # 盤面窗保持透明（含 1–2 點空隙）
    img[IY:IY + BH, IX:IX + BW] = 0
    OUT.parent.mkdir(parents=True, exist_ok=True)
    Image.fromarray(img).save(OUT)
    print(OUT, img.shape)


if __name__ == '__main__':
    main()
