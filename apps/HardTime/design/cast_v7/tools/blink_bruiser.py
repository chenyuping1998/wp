"""拳手眨眼：頭圖＋第 2 批 bruiser-blink b 的兩個眼睛開口 -> bruiser/poses/head_blink.png（2026-12-22，接進遊戲時補）。

main 模板沒有眨眼換圖，所以這張不進 spine/bruiser.json；遊戲在頭的位置上換它（cast.blinkSwap，每 3-6 秒 0.12 秒）。
    /Applications/anaconda3/bin/python3 -I design/cast_v7/tools/blink_bruiser.py
"""
from pathlib import Path
import numpy as np
from PIL import Image

D = Path(__file__).resolve().parents[1]
ACC = D.parent / 'cast_brief/inmates_1221/batch2/review/accept/bruiser-blink-b-merged.png'
X0, Y0, X1, Y1 = 380, 60, 620, 300   # the crop order2_inputs.py sent, x4.267
head = np.array(Image.open(D / 'bruiser/spine/images/head.png').convert('RGBA'))
src = np.array(Image.open(ACC).convert('RGB').resize((X1 - X0, Y1 - Y0), Image.LANCZOS)).astype(float)
yy, xx = np.mgrid[Y0:Y1, X0:X1] + 0.5
# the two eye openings as ordered (near 13x6, far 4x3.5), +2 px, 1.5 px soft edge
r = np.minimum(np.hypot((xx - 522) / 15, (yy - 164.5) / 8), np.hypot((xx - 565.5) / 6, (yy - 160) / 5.5))
k = np.clip((1 - r) * 6, 0, 1)
part = head[Y0:Y1, X0:X1]
k = np.where(part[..., 3] == 255, k, 0)[..., None]
part[..., :3] = np.round(part[..., :3] * (1 - k) + src * k)
Image.fromarray(head).save(D / 'bruiser/poses/head_blink.png')
print('changed px', int((k > 0).sum()))
