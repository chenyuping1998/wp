#!/usr/bin/env python3
"""The bar's ring button while its state is ON (turbo, auto spin; 12-29, house-rules D12): the same drawn button as
ui_button_rest.png with its paper face printed bright pickle green (and a lighter one under the pointer); the bar draws the
icon in ink on it. A tomato face was tried first: darker than the resting paper, a green icon on red, and red reads as "stop". Until now "on" was the mustard of the hover face, so right after a
press nobody could tell whether turbo was on (design/qa 12-26 WARN).

    /Applications/anaconda3/bin/python3 design/build_button_on.py
"""
from pathlib import Path
import numpy as np
from PIL import Image
from scipy import ndimage as nd

A = Path(__file__).resolve().parents[1] / 'static/assets/pickle'
a = np.asarray(Image.open(A / 'ui_button_rest.png').convert('RGBA')).astype(float)
rgb = a[..., :3]
paper = np.median(rgb[118:138, 118:138].reshape(-1, 3), 0)
near = (np.abs(rgb - paper).max(-1) < 70) & (a[..., 3] > 200)
lab, _ = nd.label(near)
face = nd.binary_fill_holes(lab == lab[128, 128])
share = face.mean()
assert 0.25 < share < 0.6, share
soft = nd.gaussian_filter(face.astype(float), 0.8)[..., None]
for name, ink in (('on', (0xA6, 0xE8, 0x2E)), ('on_hover', (0xCB, 0xF7, 0x6A))):
    lit = (rgb / paper).clip(0, 1.05) * np.array(ink)
    out = np.dstack([(rgb * (1 - soft) + lit * soft).clip(0, 255), a[..., 3]]).astype('uint8')
    Image.fromarray(out, 'RGBA').save(A / f'ui_button_{name}_1229.webp', quality=94, method=6)
    print(name, 'face share', round(float(share), 3), 'centre', out[128, 128])
