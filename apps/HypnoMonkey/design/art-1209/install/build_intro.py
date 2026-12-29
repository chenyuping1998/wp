#!/usr/bin/env python3
"""12-09 overhaul: the three loading-screen feature cards' pictures (batch1 intro-1-b / intro-2-a / intro-3-a).

Each delivery is 1536x1024; the game shows a 4:3 picture, so the middle 1365 px is kept, the approved cast art
(design/cast_mg|cast_fg/assembled.png, upper body) is laid into the empty side the order left for it, the picture
gets rounded corners with an ink keyline, and it is written at 960x720 to static/assets/sprites/hypnoIntro/.
Prints the TOTAL ring's centre and inner radius on intro_3 (fractions of the picture) for FeatureIntro.svelte.

    /Applications/anaconda3/bin/python3 design/art-1209/install/build_intro.py [--preview out.jpg]
"""
import sys
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw

APP = Path(__file__).resolve().parents[3]
DELIVERY = APP / 'design/art-1209/batch1/delivery'
OUT = APP / 'static/assets/sprites/hypnoIntro'
W, H = 1365, 1024
INK = (30, 22, 20, 255)


def crop43(name):
    im = Image.open(DELIVERY / name).convert('RGBA')
    x0 = (im.width - W) // 2
    return im.crop((x0, 0, x0 + W, H))


def cast(path, box):
    return Image.open(APP / path).convert('RGBA').crop(box)


def lay(picture, figure, width, left):
    """figure scaled to `width`, standing on the bottom edge (cut at the hips by the crop box)"""
    k = width / figure.width
    figure = figure.resize((round(figure.width * k), round(figure.height * k)), Image.LANCZOS)
    x = left
    y = H - figure.height
    picture.alpha_composite(figure, (x, y))
    return picture


def finish(picture, name):
    small = picture.resize((960, 720), Image.LANCZOS)
    mask = Image.new('L', (960 * 4, 720 * 4), 0)
    ImageDraw.Draw(mask).rounded_rectangle((0, 0, 960 * 4 - 1, 720 * 4 - 1), radius=36 * 4, fill=255)
    mask = mask.resize((960, 720), Image.LANCZOS)
    line = Image.new('RGBA', (960 * 4, 720 * 4), (0, 0, 0, 0))
    ImageDraw.Draw(line).rounded_rectangle((10, 10, 960 * 4 - 11, 720 * 4 - 11), radius=36 * 4 - 10, outline=INK, width=28)
    small.alpha_composite(line.resize((960, 720), Image.LANCZOS))
    small.putalpha(mask)
    small.save(OUT / name)
    return small


def ring(picture):
    """the cream disc of the TOTAL ring: the largest cream blob in the left 60 %"""
    a = np.asarray(picture.convert('RGB')).astype(int)
    cream = (a[..., 0] > 235) & (a[..., 1] > 225) & (a[..., 2] > 195) & (a[..., 2] < 235)
    cream[:, int(W * 0.6):] = False
    cream[: int(H * 0.25)] = False
    cream[int(H * 0.72):] = False
    ys, xs = np.nonzero(cream)
    cx, cy = xs.mean(), ys.mean()
    r = np.sqrt(cream.sum() / np.pi)
    return cx / W, cy / H, r / W


def main():
    one = finish(crop43('intro-1-b.png'), 'intro_1.png')
    mg = cast('design/cast_mg/assembled.png', (127, 80, 760, 930))
    two = finish(lay(crop43('intro-2-a.png'), mg, 520, 10), 'intro_2.png')
    three_src = crop43('intro-3-a.png')
    print('ring (cx, cy, r as fractions of the picture width/height/width):', [round(v, 4) for v in ring(three_src)])
    fg = cast('design/cast_fg/assembled.png', (119, 7, 900, 900))
    three = finish(lay(three_src, fg, 560, W - 560 - 10), 'intro_3.png')
    if '--preview' in sys.argv:
        sheet = Image.new('RGB', (960 * 3 + 40, 760), (239, 232, 216))
        for i, im in enumerate((one, two, three)):
            sheet.paste(im, (10 + i * 970, 20), im)
        sheet.save(sys.argv[sys.argv.index('--preview') + 1], quality=85)


if __name__ == '__main__':
    main()
