#!/usr/bin/env python3
"""Native-size crop of a master with a labelled 20 px grid (for placing split polygons by hand).
  python3 -I tools/gridcrop.py <png> x0,y0,x1,y1 <out png> [scale]"""
import sys
from PIL import Image, ImageDraw
src, box, outp = sys.argv[1], tuple(map(int, sys.argv[2].split(','))), sys.argv[3]
sc = float(sys.argv[4]) if len(sys.argv) > 4 else 1.0
im = Image.open(src).convert('RGBA')
bg = Image.new('RGBA', im.size, (235, 235, 235, 255)); bg.alpha_composite(im)
c = bg.crop(box)
if sc != 1: c = c.resize((int(c.width * sc), int(c.height * sc)), Image.LANCZOS)
d = ImageDraw.Draw(c)
x0, y0 = box[0], box[1]
for x in range((x0 // 20 + 1) * 20, box[2], 20):
    X = (x - x0) * sc; col = (255, 0, 0, 255) if x % 100 == 0 else (0, 140, 255, 140)
    d.line([(X, 0), (X, c.height)], fill=col, width=1)
    if x % 100 == 0: d.text((X + 2, 2), str(x), fill=(255, 0, 0, 255))
for y in range((y0 // 20 + 1) * 20, box[3], 20):
    Y = (y - y0) * sc; col = (255, 0, 0, 255) if y % 100 == 0 else (0, 140, 255, 140)
    d.line([(0, Y), (c.width, Y)], fill=col, width=1)
    if y % 100 == 0: d.text((2, Y + 2), str(y), fill=(255, 0, 0, 255))
c.convert('RGB').save(outp)
