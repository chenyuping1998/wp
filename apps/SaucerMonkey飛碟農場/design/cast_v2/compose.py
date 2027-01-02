"""Put the pieces back together at rest and compare with the drawing.   python compose.py <mg|fg> <out.png>"""
import json
import sys
from pathlib import Path

import numpy as np
from PIL import Image

import cutlib as C

HERE = Path(__file__).resolve().parent
cast, out = sys.argv[1], sys.argv[2]
order = json.loads((HERE / f'order_{cast}.json').read_text())
P = HERE.parent / 'source/saucer/cast_v2' / cast / 'pieces'
src = C.load(HERE.parent / 'source/saucer/cast' / f'{cast}.png')
cv = np.zeros_like(src)
for n in order:
    x, y, w, h = json.loads((P / f'{n}.json').read_text())
    C.over(cv, C.load(P / f'{n}.png'), x, y)
bg = np.array([80, 190, 120], np.float32)
flat = lambda a: a[..., :3] * a[..., 3:] / 255 + bg * (1 - a[..., 3:] / 255)
a, b = flat(src), flat(cv)
d = np.abs(a - b).max(-1)
hot = np.zeros_like(a) + 30
hot[..., 0] = np.clip(d * 2, 0, 255)
print(cast, 'pixels off by more than 60:', int((d > 60).sum()), 'of', int((src[..., 3] > 128).sum()))
Image.fromarray(np.hstack([a, b, hot]).clip(0, 255).astype(np.uint8)).save(out)
