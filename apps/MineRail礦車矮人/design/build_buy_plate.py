"""Loot Knight Buy Bonus tile, v2 (2026-12-05, 「buybonus 按鈕要再打磨一下邊框，現在看起來不精緻」).

The v1 plate (789x862) was a flat ochre square with a hair-thin rim: drawn at the bar's 174-unit tile one art px was
under half a screen px, so the edge blurred to nothing. v2 is drawn on a coarse 44x44 art grid (x18 -> 792x792,
the tile's own near-square shape) so every step reads on screen, in the master palette, binary alpha:
  ink outline with cut corners -> iron rim (lit top-left, dark bottom-right) with a rivet in each corner -> ink line
  -> gold bevel (light top/left, dark bottom/right) -> the gold face, a lit band dithered in at the top and a shade
  dithered in at the bottom. The lit drawing (hover) raises the face one ramp step and lights the rivets.
Also writes hud/buy_tile_intro.png: the tile with its chest (game/buyIcon.ts at the bar's 0.66 size), the picture the
opening card shows for the buy feature, the same as the bar's button.

    python design/build_buy_plate.py
"""
import re
from pathlib import Path

from PIL import Image, ImageDraw

APP = Path(__file__).resolve().parents[1]
HUD = APP / 'static/assets/sprites/lootKnight/hud'
N, S = 44, 18
C = {k: tuple(int(v[i:i + 2], 16) for i in (0, 2, 4)) + (255,) for k, v in {
    'ink': '151321', 'ink2': '1e2234', 'iron_d': '2c3148', 'iron': '3a425e', 'iron_l': '535870', 'iron_h': '747486',
    'steel': 'a3b7c9', 'bone': 'fff0d2', 'gold_d': 'b87b39', 'gold': 'e6a64b', 'gold_l': 'ffce73', 'leather': '825331',
    'red': 'd34242'}.items()}


def plate(lit):
    im = Image.new('RGBA', (N, N))
    px = im.load()
    face, face_hi, face_lo = (('gold_l', 'bone', 'gold')) if lit else ('gold', 'gold_l', 'gold_d')
    for y in range(N):
        for x in range(N):
            d = min(x, y, N - 1 - x, N - 1 - y)          # distance from the edge
            corner = min(x, N - 1 - x) + min(y, N - 1 - y)
            if corner < 2:
                continue                               # cut corners
            if d == 0 or corner == 2:
                px[x, y] = C['ink']
            elif d <= 3:
                # iron rim: top/left lit, bottom/right dark, a highlight line on the outer top edge
                if (y <= 3 and x < N - 1 - y) or (x <= 3 and y < N - 1 - x):
                    px[x, y] = C['iron_h'] if d == 1 else C['iron_l']
                else:
                    px[x, y] = C['iron_d'] if d == 3 else C['iron']
            elif d == 4:
                px[x, y] = C['ink2']
            elif d == 5:
                px[x, y] = C[face_hi] if (y == 5 or x == 5) and not (x == N - 6 or y == N - 6) else C['gold_d']
            else:
                c = face
                if y <= 8 and (x + y) % 2 == 0:
                    c = face_hi                        # lit band, dithered
                if y >= N - 9 and (x + y) % 2 == 0:
                    c = face_lo                        # shade, dithered
                if y >= N - 7:
                    c = face_lo if (x + y) % 2 == 0 or y >= N - 6 else c
                px[x, y] = C[c]
    # rivets in the rim's corners: 2x2 heads with a lit pixel
    for rx, ry in ((2, 2), (N - 4, 2), (2, N - 4), (N - 4, N - 4)):
        px[rx, ry] = C['bone' if lit else 'steel']
        px[rx + 1, ry] = C['iron_h']
        px[rx, ry + 1] = C['iron_h']
        px[rx + 1, ry + 1] = C['ink2']
    return im.resize((N * S, N * S), Image.NEAREST)


def chest(im, size_frac=0.66):
    src = (APP / 'src/game/buyIcon.ts').read_text(encoding='utf-8')
    shapes = re.findall(r"\{ d: '([^']+)', fill: '(\w+)' \}", src)
    fills = {'ink': C['ink2'], 'tile': C['gold'], 'accent': C['red']}
    k = size_frac * im.height / 100
    cx, cy = im.width / 2, im.height / 2
    draw = ImageDraw.Draw(im)
    for d, fill in shapes:
        nums = [float(v) for v in re.findall(r'-?\d*\.?\d+', d)]
        pts = [(cx + nums[i] * k, cy + nums[i + 1] * k) for i in range(0, len(nums), 2)]
        draw.polygon(pts, fill=fills[fill])
    return im


if __name__ == '__main__':
    plate(False).save(HUD / 'buy_plate.png', optimize=True)
    plate(True).save(HUD / 'buy_plate_lit.png', optimize=True)
    chest(plate(False)).save(HUD / 'buy_tile_intro.png', optimize=True)
    print('buy_plate / buy_plate_lit / buy_tile_intro', N * S)
