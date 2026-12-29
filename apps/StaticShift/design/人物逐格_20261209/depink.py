# -*- coding: utf-8 -*-
"""Magenta left in and between hair locks (12-15): the generator's flat-magenta background survives the costume key
as pink tints on the host's blonde lock tips and plum blends with the ink line (dark maroon tips on the DJ's hair).

Above a per-character line nothing of either costume leans toward magenta (DJ head: dark brown hair, skin, grey
headphones; host above the belt: cream jacket, black top, tan skin, blonde locks, gold, silver; her plum trousers
start at the belt). There a pixel with b > g + 10 and r > g + 45 is a blend P = (1-t)·C + t·magenta with C the colour
of its clean neighbours: colour := C, and where it touches transparency (an outer edge, where the magenta was
background) alpha *= 1 - t. Inside the figure only the colour changes.

    /Applications/anaconda3/bin/python3 depink.py host_trigger [dj_pump ...]     (in place, idempotent; prints counts)
"""
import os, sys
import numpy as np
from PIL import Image
from scipy import ndimage as ndi

HERE = os.path.dirname(os.path.abspath(__file__))
# y (in the 1000x1000 frame canvas) above which no costume colour leans toward magenta:
# DJ's shirt (dark red creases lean plum) starts under the head; host's belt top is ~440
LIMIT = {'dj': 290, 'host': 425}
MAG = np.array([255.0, 0.0, 255.0])


def pinkish(a):
    r, g, b = a[..., 0], a[..., 1], a[..., 2]
    return (b - g > 10) & (r - g > 45) & (a[..., 3] > 0)


def trouser_top(a, who):
    """First row the character's own magenta-ish colours may reach: the host's plum trousers are found per drawing
    (largest dark plum blob; a jump in the big win lifts them), never lower than LIMIT."""
    if who != 'host':
        return LIMIT[who]
    r, g, b = a[..., 0], a[..., 1], a[..., 2]
    plum = (r - g > 40) & (b - g > 25) & (r < 170) & (a[..., 3] > 200)
    lab, n = ndi.label(ndi.binary_opening(plum, iterations=2))
    if not n:
        return LIMIT[who]
    big = np.argmax(ndi.sum(plum, lab, range(1, n + 1))) + 1
    top = int(np.nonzero((lab == big).any(1))[0][0])
    return min(LIMIT[who], top - 12)


def depink(path, who):
    im = Image.open(path).convert('RGBA')
    a = np.asarray(im).astype(float)
    m = pinkish(a)
    m[trouser_top(a, who):] = False
    n = int(m.sum())
    if not n:
        return 0
    clean = (a[..., 3] > 200) & ~pinkish(a)
    idx = ndi.distance_transform_edt(~clean, return_distances=False, return_indices=True)
    near = a[idx[0], idx[1], :3]
    edge = ndi.binary_dilation(a[..., 3] < 128, iterations=2)
    out = a.copy()
    for y, x in zip(*np.nonzero(m)):
        y0, y1, x0, x1 = max(0, y - 3), y + 4, max(0, x - 3), x + 4
        c = clean[y0:y1, x0:x1]
        col = np.median(a[y0:y1, x0:x1, :3][c], axis=0) if c.sum() >= 3 else near[y, x]
        out[y, x, :3] = col
        if edge[y, x]:
            d = MAG - col
            t = np.clip(np.dot(a[y, x, :3] - col, d) / max(1.0, np.dot(d, d)), 0, 1)
            out[y, x, 3] = a[y, x, 3] * (1 - t)
    Image.fromarray(np.clip(out + .5, 0, 255).astype(np.uint8)).save(path)
    return n


if __name__ == '__main__':
    for k in sys.argv[1:]:
        who = k.split('_')[0]
        d = os.path.join(HERE, 'frames', k)
        tot = []
        for f in sorted(os.listdir(d)):
            if f.endswith('.png') and not f.startswith('_') and f != 'rest.png':
                c = depink(os.path.join(d, f), who)
                if c:
                    tot.append(f'{f[:-4]}:{c}')
        print(k, ' '.join(tot) or 'clean')
