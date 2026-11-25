#!/usr/bin/env python3
"""Paste the stage-A symbols into real in-game captures (new MG plate, real UI) for Stone."""
import sys
from pathlib import Path
from PIL import Image, ImageDraw
H = Path(__file__).resolve().parents[1]
G = H / '收圖_A/game'
PATTERN = [['H1','L3','L3','H1','L3'], ['L3','W','L3','S','H1'], ['H1','L3','H1','L3','L3'], ['L3','L3','S','H1','W']]
def mock(shot, x0, y0, cell, c, out, fill=0.94):
    im = Image.open(shot).convert('RGBA'); d = ImageDraw.Draw(im)
    d.rectangle([x0 + 2, y0 + 2, x0 + 5 * cell - 2, y0 + 4 * cell - 2], fill=(27, 29, 37, 255))
    for r, row in enumerate(PATTERN):
        for k, name in enumerate(row):
            sym = Image.open(G / f'{name}_c{c}.png').convert('RGBA')
            s = round(cell * (1.0 if name == 'S' else fill))
            sym = sym.convert('RGBa').resize((s, s), Image.LANCZOS).convert('RGBA')
            im.alpha_composite(sym, (round(x0 + k * cell + (cell - s) / 2), round(y0 + r * cell + (cell - s) / 2)))
    im.convert('RGB').save(out, quality=92)
mock('/private/tmp/claude-501/-Users-stone-stake-engine/132a03dd-f1f1-4fe6-8aa4-6a41f34586fa/scratchpad/bg_r1_desk/mg-000.jpg', 449.5, 98.5, 140, 1, H / '收圖_A/盤面_桌機_候選1.jpg')
mock('/private/tmp/claude-501/-Users-stone-stake-engine/132a03dd-f1f1-4fe6-8aa4-6a41f34586fa/scratchpad/bg_r2_desk/mg-000.jpg', 449.5, 98.5, 140, 2, H / '收圖_A/盤面_桌機_候選2.jpg')
mock('/private/tmp/claude-501/-Users-stone-stake-engine/132a03dd-f1f1-4fe6-8aa4-6a41f34586fa/scratchpad/bg_r1_port/mg-000.jpg', 67, 721, 129, 1, H / '收圖_A/盤面_直式_候選1.jpg')
