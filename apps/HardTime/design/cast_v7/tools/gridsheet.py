#!/usr/bin/env python3
"""Frames of one clip every --step samples as a grid on the game's concrete grey, for reading joints (Hard Time 12-21).
  python3 tools/gridsheet.py <images> <frames.json> <clip> <out.jpg> [--box x0,y0,x1,y1] [--scale s] [--step 3] [--cols 6]"""
import sys, json, argparse, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from render import render_frame, FONT
from PIL import Image, ImageDraw

ap = argparse.ArgumentParser(); ap.add_argument('images'); ap.add_argument('frames'); ap.add_argument('clip'); ap.add_argument('out')
ap.add_argument('--box', default='60,20,1000,1460'); ap.add_argument('--scale', type=float, default=0.3)
ap.add_argument('--step', type=int, default=3); ap.add_argument('--cols', type=int, default=6); ap.add_argument('--bg', default='92,92,88')
a = ap.parse_args()
box = tuple(map(int, a.box.split(','))); bg = tuple(map(int, a.bg.split(',')))
lst = json.load(open(a.frames))['clips'][a.clip]
ks = list(range(0, len(lst), a.step))
if ks[-1] != len(lst) - 1:
    ks.append(len(lst) - 1)
tiles = []
for k in ks:
    im = render_frame(a.images, lst[k]['slots'], a.scale, box, bg)
    d = ImageDraw.Draw(im); d.text((4, 2), f"{a.clip} {lst[k]['t']:.2f}s", fill=(255, 200, 60), font=FONT)
    tiles.append(im)
w, h = tiles[0].size; cols = min(a.cols, len(tiles)); rows = (len(tiles) + cols - 1) // cols
s = Image.new('RGB', (cols * (w + 4), rows * (h + 4)), (30, 30, 30))
for i, t in enumerate(tiles):
    s.paste(t, ((i % cols) * (w + 4), (i // cols) * (h + 4)))
s.save(a.out, quality=88); print(a.out, len(tiles), s.size)
