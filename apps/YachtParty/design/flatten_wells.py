#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""ypBoardWells without the fifteen navy well outlines (Stone 12-23, house rule C7: flat board, the card's own ink
line is the only line). The cards lost their rope rings the same day (design/strip_rope_rings.py) and are smaller
than the wells, so the outlines would have stood round every card as a second frame.

Source: design/_wells_src_1206/ypBoardWells.png (batch B's file, art/2026-12-06-batch-b/tools/build_board.py, kept
here so this can be rerun). The outlines are painted over from the sand beside them (OpenCV inpainting, Telea): the
plate's sand and grain stay, nothing else on the plate changes.

    /Applications/anaconda3/bin/python3 design/flatten_wells.py
"""
from pathlib import Path

import cv2
import numpy as np
from PIL import Image

APP = Path(__file__).resolve().parent.parent
SRC = APP / 'design/_wells_src_1206/ypBoardWells.png'
OUT = APP / 'static/assets/yacht/ypBoardWells.png'

im = Image.open(SRC).convert('RGBA')
a = np.asarray(im).copy()
rgb = a[..., :3].astype(int)
line = (rgb.sum(2) < 560) & (a[..., 3] > 0)  # the navy line and its antialiasing, against sand at about 625
line = cv2.dilate(line.astype(np.uint8), np.ones((5, 5), np.uint8))
flat = cv2.inpaint(np.ascontiguousarray(a[..., :3][..., ::-1]), line, 6, cv2.INPAINT_TELEA)[..., ::-1]
a[..., :3] = flat
left = int(((a[..., :3].astype(int).sum(2) < 560) & (a[..., 3] > 0)).sum())
Image.fromarray(a).save(OUT, optimize=True)
print(f'flatten_wells: {int(line.sum())} px painted over, {left} dark px left, {OUT.relative_to(APP)}')
