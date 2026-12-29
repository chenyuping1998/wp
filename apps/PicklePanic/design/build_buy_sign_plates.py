#!/usr/bin/env python3
"""The BUY sign's plates (12-29): the bar's bolted slate plate (ui1206/bet_box.png) with a printed face on it, mustard at
rest and tomato under the cursor. The face is the drawn paper of panel.webp (its own ragged ink edge and grain), recoloured
by multiplication, so nothing here is a flat code-drawn rectangle. Slate on slate, the sign used to read as one more box of
the bar (house-rules D13); candidates in the real scene: design/qa/opt-1229/buy_sign_candidates.png.

    /Applications/anaconda3/bin/python3 design/build_buy_sign_plates.py
"""
from pathlib import Path
import numpy as np
from PIL import Image
from scipy import ndimage as nd

A = Path(__file__).resolve().parents[1] / 'static/assets/pickle'
plate = Image.open(A / 'ui1206/bet_box.png').convert('RGBA')
paper = np.asarray(Image.open(A / 'panel.webp').convert('RGBA')).astype(float)
h, w = paper.shape[:2]
cream = np.median(paper[h // 2 - 30:h // 2 + 30, w // 2 - 30:w // 2 + 30, :3].reshape(-1, 3), 0)
near = (np.abs(paper[..., :3] - cream).max(-1) < 60) & (paper[..., 3] > 200)
lab, _ = nd.label(nd.binary_opening(near, iterations=2))
face = nd.binary_fill_holes(lab == lab[h // 2, w // 2])
# not the torn bits of the frame the paper runs into: only what a 60 px opening keeps
face = nd.binary_opening(face, structure=np.ones((41, 41)))
ys, xs = np.where(face)
x0, x1, y0, y1 = xs.min(), xs.max() + 1, ys.min(), ys.max() + 1
grain = (paper[..., :3] / cream).clip(0, 1.04)
INSET = 40
for name, colour in (('rest', (0xF2, 0xBB, 0x3A)), ('hover', (0xC4, 0x52, 0x40))):
    rgb = (grain * np.array(colour)).clip(0, 255)
    rgba = np.dstack([rgb, face * 255.0]).astype('uint8')[y0:y1, x0:x1]
    piece = Image.fromarray(rgba, 'RGBA').resize((plate.width - INSET * 2, plate.height - INSET * 2), Image.LANCZOS)
    out = plate.copy()
    out.alpha_composite(piece, (INSET, INSET))
    out.save(A / f'ui1206/buy_sign_{name}.webp', quality=94, method=6)
    print(name, out.size, (A / f'ui1206/buy_sign_{name}.webp').stat().st_size)
