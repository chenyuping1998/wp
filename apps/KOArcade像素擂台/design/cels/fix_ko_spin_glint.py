"""KO Arcade 12-19 上機回饋 #6: the spin plate's highlight was a hard 40 px white square (108,109 – 147,149) that
read as a glitch. Painted back to the button red and replaced by a curved glint hugging the top-left of the dome,
in 6 px blocks (a soft pink arc with a short bone-white core), on both plates. Source: design/source/ko_hud_orig."""
import math
from pathlib import Path
from PIL import Image

ROOT = Path(__file__).resolve().parents[2]
RED = (212, 29, 16, 255)
PINK = (241, 96, 86, 255)
BONE = (250, 238, 231, 255)
CX, CY, R = 226, 226, 150
B = 6
for name in ('spin_plate.png', 'spin_plate_lit.png'):
    im = Image.open(ROOT / 'design/source/ko_hud_orig' / name).convert('RGBA')
    px = im.load()
    for x in range(108, 148):
        for y in range(109, 150):
            px[x, y] = RED
    for bx in range(60, 260, B):
        for by in range(40, 260, B):
            cx, cy = bx + B / 2, by + B / 2
            d = math.hypot(cx - CX, cy - CY)
            a = math.degrees(math.atan2(cy - CY, cx - CX)) % 360
            if 198 <= a <= 252 and R - 9 <= d <= R + 9:
                core = 212 <= a <= 236 and R - 3 <= d <= R + 3
                col = BONE if core else PINK
                for x in range(bx, bx + B):
                    for y in range(by, by + B):
                        if px[x, y][:3] == RED[:3]:
                            px[x, y] = col
    im.save(ROOT / 'static/assets/sprites/koArcade/hud' / name)
print('ok')
