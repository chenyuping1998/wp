#!/usr/bin/env python3
"""Crop of a master (or any canvas image) with a labelled coordinate grid, for measuring cut lines.
  python3 tools/grid.py <img> <out.jpg> x0,y0,x1,y1 [--scale 2] [--step 20] [--bg 232,226,214]"""
import sys, argparse
from PIL import Image, ImageDraw, ImageFont
ap = argparse.ArgumentParser()
ap.add_argument('img'); ap.add_argument('out'); ap.add_argument('box')
ap.add_argument('--scale', type=float, default=2); ap.add_argument('--step', type=int, default=20)
ap.add_argument('--bg', default='232,226,214')
a = ap.parse_args()
x0, y0, x1, y1 = map(int, a.box.split(','))
im = Image.open(a.img).convert('RGBA')
bg = Image.new('RGBA', im.size, tuple(map(int, a.bg.split(','))) + (255,)); bg.alpha_composite(im)
c = bg.convert('RGB').crop((x0, y0, x1, y1))
s = a.scale
c = c.resize((int((x1 - x0) * s), int((y1 - y0) * s)), Image.NEAREST if s >= 2 else Image.LANCZOS)
d = ImageDraw.Draw(c)
F = ImageFont.truetype('/System/Library/Fonts/Supplemental/Arial.ttf', 11)
for x in range((x0 // a.step + 1) * a.step, x1, a.step):
    major = x % (a.step * 5) == 0
    d.line([((x - x0) * s, 0), ((x - x0) * s, c.height)], fill=(255, 0, 0) if major else (255, 140, 140), width=1)
    if major or s >= 2: d.text(((x - x0) * s + 2, 2), str(x), fill=(200, 0, 0), font=F)
for y in range((y0 // a.step + 1) * a.step, y1, a.step):
    major = y % (a.step * 5) == 0
    d.line([(0, (y - y0) * s), (c.width, (y - y0) * s)], fill=(0, 0, 255) if major else (140, 140, 255), width=1)
    if major or s >= 2: d.text((2, (y - y0) * s + 1), str(y), fill=(0, 0, 200), font=F)
c.save(a.out, quality=90)
