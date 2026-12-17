"""In-between edit inputs from a chosen key sheet: LEFT key | empty column(s) | RIGHT key on magenta, same scale.

    python design/build_minerail_inbetween_inputs.py D-idle=batch3/D-idle-b.png CART-flat=batch2/CART-flat-a.png H3-act=batch6/H3-act-a.png
The sheet is split into its equal columns (the count comes from the generation sheet); pairs and counts come from pair_plan.
Afterwards re-run write_minerail_inbetween_sheet.py so the sheet marks them ready.
"""
import sys

import numpy as np
from PIL import Image

from write_minerail_art_sheets import OUT
from write_minerail_inbetween_sheet import IB, items
from write_minerail_art_sheets import pair_plan


def keys_from(sheet, n):
    im = Image.open(OUT / 'cels' / sheet).convert('RGB')
    w = im.width / n
    cols = [im.crop((round(i * w), 0, round((i + 1) * w), im.height)) for i in range(n)]
    return cols


def is_bg(a):
    return (a[..., 0] > 180) & (a[..., 1] < 100) & (a[..., 2] > 180)


def main(args):
    plans = {code: (len(keys), plan) for code, _, keys, plan, *_ in items()}
    for arg in args:
        code, sheet = arg.split('=')
        n, plan = plans[code]
        cols = keys_from(sheet, n)
        H = cols[0].height
        W = max(c.width for c in cols)
        for a, b, m in pair_plan(plan, n):
            if not m:
                continue
            out = Image.new('RGB', (W * (m + 2), H), (255, 0, 255))
            out.paste(cols[a - 1], (0, 0))
            out.paste(cols[b - 1], (W * (m + 1), 0))
            # keep the middle flat magenta even if a neighbour bled into its column edge
            arr = np.asarray(out).copy()
            arr[:, W:W * (m + 1)] = (255, 0, 255)
            name = f'{code}_K{a}_K{b}'
            Image.fromarray(arr).save(IB / f'{name}-input.png')
            print(name)


if __name__ == '__main__':
    main(sys.argv[1:])
