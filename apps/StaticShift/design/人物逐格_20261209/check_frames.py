# -*- coding: utf-8 -*-
"""Defect scan of frames/<who>_<move>/*.png: detached pieces (alpha components besides the figure, >= 6 px),
magenta left in the drawing (min(r,b)-g > 70 on visible pixels) and its count per frame. Prints FAIL lines.

    /Applications/anaconda3/bin/python3 check_frames.py [dj_pump ...]   (default: every frames/ folder)
"""
import os, sys
import numpy as np
from PIL import Image
from scipy import ndimage as ndi
HERE = os.path.dirname(os.path.abspath(__file__))
keys = sys.argv[1:] or sorted(os.listdir(os.path.join(HERE, 'frames')))
bad = 0
for k in keys:
    d = os.path.join(HERE, 'frames', k)
    for f in sorted(os.listdir(d)):
        if not f.endswith('.png') or f.startswith('_'):
            continue
        a = np.asarray(Image.open(os.path.join(d, f))).astype(int)
        vis = a[..., 3] > 20
        lab, n = ndi.label(vis, structure=np.ones((3, 3)))
        sizes = ndi.sum(vis, lab, range(1, n + 1)) if n else []
        main = int(np.argmax(sizes)) + 1 if n else 0
        loose = [int(s) for i, s in enumerate(sizes) if i + 1 != main and s >= 6]
        mag = ((np.minimum(a[..., 0], a[..., 2]) - a[..., 1]) > 70) & (a[..., 3] > 60)
        # plum trousers are magenta-ish: only count bright magenta (r, b high)
        mag &= (a[..., 0] > 200) & (a[..., 2] > 200)
        msg = []
        if loose:
            msg.append(f'{len(loose)} loose pieces {sorted(loose, reverse=True)[:5]}')
        if mag.sum() > 8:
            msg.append(f'{int(mag.sum())} magenta px')
        if msg:
            bad += 1
            print(f'FAIL {k}/{f}: ' + '; '.join(msg))
print(f'{bad} frame(s) flagged in {len(keys)} move(s)')
