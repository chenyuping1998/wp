"""The winner's colours behind it as it takes the duel reel: twelve rays standing round its chest, the knight's straight as
on a shield, the boss's bent into a whirl, each on its way to the next one's place in 12 drawings (2027-01-01).

They stand in for two stock effects (a sunburst and an eclipse) and the rings round both figures: smooth, thin-lined and
out of keeping with the board (Stake: "generic ... art"). One flat tone with a hatched edge, on the board's dots.

    python design/build_duel_rays.py
-> static/assets/sprites/lootKnight/fx/duel/rays.{webp,json}: lkRayK00-11, lkRayB00-11, 64 x 210, white (DuelReel tints)
"""
import json
import sys
from pathlib import Path

import numpy as np
from PIL import Image

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from pixel_kit import replaced  # noqa: E402

OUT = HERE.parent / 'static/assets/sprites/lootKnight/fx/duel/rays.webp'
W, H, COUNT, RAYS, CENTRE = 64, 210, 12, 12, (32, 104)

y, x = np.mgrid[0:H, 0:W] + 0.5
dx, dy = x - CENTRE[0], y - CENTRE[1]
far, angle = np.hypot(dx, dy), np.degrees(np.arctan2(dy, dx))
hatch = (np.mgrid[0:H, 0:W].sum(0) % 2) == 0


def rays(k, bend):
    pitch = 360 / RAYS
    at = np.mod(angle + bend * far - pitch * k / COUNT, pitch) / pitch
    solid = (at < 0.44) & (far > 15)
    edge = (at < 0.52) & (far > 11) & hatch
    return solid | edge


sheet, frames = np.zeros((H * 2 + 2, (W + 1) * COUNT, 4), np.uint8), {}
for row, (who, bend) in enumerate((('K', 0.0), ('B', 0.55))):
    for k in range(COUNT):
        px, py = k * (W + 1), row * (H + 1)
        sheet[py:py + H, px:px + W][rays(k if who == 'K' else -k, bend)] = 255
        frames[f'lkRay{who}{k:02d}'] = {'frame': {'x': px, 'y': py, 'w': W, 'h': H}, 'rotated': False, 'trimmed': False,
                                        'spriteSourceSize': {'x': 0, 'y': 0, 'w': W, 'h': H}, 'sourceSize': {'w': W, 'h': H}}
art = Image.fromarray(sheet)
replaced(OUT, lambda to: art.save(to, lossless=True, exact=True, quality=100, method=6))
text = json.dumps({'frames': frames, 'meta': {'image': OUT.name, 'format': 'RGBA8888', 'size': {'w': art.width, 'h': art.height}, 'scale': '1'}}, separators=(',', ':'))
replaced(OUT.with_suffix('.json'), lambda to: to.write_text(text, encoding='utf-8'))
print(OUT.name, art.size, OUT.stat().st_size // 1024, 'KB')
