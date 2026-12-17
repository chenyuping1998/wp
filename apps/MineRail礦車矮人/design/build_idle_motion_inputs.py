"""Idle-motion edit inputs: the approved symbol still, pixelated to the 42x42 game cell, tiled 2 rows x 6 cells
with room around it for the motion. Output: proposals/MineRail礦車矮人/cels/idle-motion/<code>-idle-motion-input.png

    python design/build_idle_motion_inputs.py H1=batch1/H1-still-c.png L1=batch1/L1-still-c.png
"""
import sys
from pathlib import Path
import numpy as np
from PIL import Image

CELS = Path(__file__).resolve().parents[4] / 'proposals/MineRail礦車矮人/cels'
ART, F, CELL = 36, 8, 60  # object longest side in art px, image px per art px, cell size in art px


def keyed(path):
    a = np.array(Image.open(path).convert('RGB')).astype(int)
    mag = (a[..., 0] > 180) & (a[..., 1] < 100) & (a[..., 2] > 180)
    im = Image.fromarray(np.dstack([a.astype('uint8'), np.where(mag, 0, 255).astype('uint8')]), 'RGBA')
    return im.crop(im.getbbox())


def main(args):
    out = CELS / 'idle-motion'
    out.mkdir(parents=True, exist_ok=True)
    for arg in args:
        code, src = arg.split('=')
        im = keyed(CELS / src)
        s = ART / max(im.size)
        small = im.resize((max(1, round(im.width * s)), max(1, round(im.height * s))), Image.BOX)
        a = np.array(small)
        a[..., 3] = np.where(a[..., 3] > 127, 255, 0)
        small = Image.fromarray(a).resize((small.width * F, small.height * F), Image.NEAREST)
        sheet = Image.new('RGBA', (6 * CELL * F, 2 * CELL * F), (255, 0, 255, 255))
        for i in range(12):
            x = (i % 6) * CELL * F + (CELL * F - small.width) // 2
            y = (i // 6) * CELL * F + (CELL * F - small.height) // 2
            sheet.alpha_composite(small, (x, y))
        p = out / f'{code}-idle-motion-input.png'
        sheet.convert('RGB').save(p)
        print(p, sheet.size)


if __name__ == '__main__':
    main(sys.argv[1:])
