# -*- coding: utf-8 -*-
"""What depink.py leaves (12-29): pale pink where a lock tip blended with the flat-magenta background (b no lower than g on a bright pixel;
the host's hair is cream, b well below g), purple in the ink line, and one lock tip whose ink line was keyed away with the background.

Only the drawings and areas listed in WORK. Pale pink takes the colour of the clean cream around it, purple ink goes neutral, and with
line=[points] an ink stroke closes the outline there; fill=(box) turns what is not cream or skin in that box into ink (the gap between two
locks). Run on the untouched drawings of 12-28 (backup: hair_before/ here).

    /Applications/anaconda3/bin/python3 depink_light.py            then build_atlas.py --no-review host_pump host_win_big, warp_table.py host
"""
import os
import numpy as np
from PIL import Image, ImageDraw
from scipy import ndimage as ndi

HERE = os.path.dirname(os.path.abspath(__file__))
BIG = os.path.join(os.path.dirname(HERE), '人物逐格_20261119', 'frames', 'host')
# file: (areas x0,y0,x1,y1 to clean), (areas to leave: the mouth), stroke that closes the outline (points), gap to fill (box)
WORK = {
    os.path.join(HERE, 'frames', 'host_pump', 'm_f4_f5.png'): ([(380, 80, 620, 275)], [(455, 200, 520, 262)], [(437, 121), (433.5, 125), (432, 129), (433.5, 133), (437, 135)], None),
    os.path.join(HERE, 'frames', 'host_pump', 'm_f3_f4.png'): ([(380, 80, 640, 290)], [(488, 190, 545, 246)], None, None),
    os.path.join(BIG, 'f6.png'): ([(400, 100, 640, 290)], [(500, 200, 575, 285)], None, (443, 168, 468, 186)),
}

for path, (areas, leave, line, fill) in WORK.items():
    a = np.asarray(Image.open(path).convert('RGBA')).astype(float)
    r, g, b, al = (a[..., i] for i in range(4))
    zone = np.zeros(al.shape, bool)
    for x0, y0, x1, y1 in areas:
        zone[y0:y1, x0:x1] = True
    for x0, y0, x1, y1 in leave:
        zone[y0:y1, x0:x1] = False
    zone &= al > 0
    pink = zone & (r > 110) & (r - g > 18) & (b - g > -12)
    dark = zone & ~pink & (np.maximum(r, b) <= 110) & (np.minimum(r, b) - g > 4)
    cream = (al > 240) & (r > 215) & (r - g > 12) & (r - g < 55) & (g - b > 22)
    idx = ndi.distance_transform_edt(~cream, return_distances=False, return_indices=True)
    out = a.copy()
    lum = .299 * r + .587 * g + .114 * b
    near = a[idx[0], idx[1], :3]
    nl = (near * (.299, .587, .114)).sum(-1)
    k = np.clip(lum / np.maximum(nl, 1), .25, 1)
    out[pink, :3] = (near * k[..., None])[pink]
    out[dark, 0], out[dark, 1], out[dark, 2] = (g * 1.05 + 5)[dark], (g + 2)[dark], (g * .9 + 1)[dark]
    if fill:
        x0, y0, x1, y1 = fill
        gap = np.zeros(al.shape, bool); gap[y0:y1, x0:x1] = True
        gap &= pink | ((r - g > 30) & (b - g > -14) & (al > 0))
        out[ndi.binary_dilation(gap) & zone & ~cream & (b - g > -30), :3] = (16, 9, 8)
    if line:
        big = Image.new('L', (al.shape[1] * 4, al.shape[0] * 4))
        ImageDraw.Draw(big).line([(x * 4 + 2, y * 4 + 2) for x, y in line], fill=255, width=13, joint='curve')
        t = np.asarray(big.resize((al.shape[1], al.shape[0]), Image.LANCZOS)).astype(float) / 255
        out[..., :3] = out[..., :3] * (1 - t[..., None]) + np.array((12., 7., 6.)) * t[..., None]
        out[..., 3] = np.maximum(al, 255 * t)
        # nothing of the old pink may stand outside the new line
        for y in range(int(line[0][1]) + 1, int(line[-1][1]) - 3):
            xl = np.interp(y, [q for _, q in line], [x for x, _ in line])
            out[y, int(xl) - 14:int(np.floor(xl - 1.4)), 3] = 0
    Image.fromarray(np.clip(out + .5, 0, 255).astype(np.uint8)).save(path)
    print(os.path.basename(path), 'pink', int(pink.sum()), 'purple ink', int(dark.sum()))
