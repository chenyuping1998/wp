#!/usr/bin/env python3
"""Every layer alone on paper / dark, hidden (not-at-rest-visible) pixels tinted: python3 layer_sheet.py <who> <out.jpg> [names]"""
import sys, json
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw, ImageFont
sys.path.insert(0, str(Path(__file__).resolve().parent))
from splitlib import ROOT
who, out = sys.argv[1], sys.argv[2]
D = ROOT / who
order = json.load(open(D / 'layers.json'))['order']
names = sys.argv[3].split(',') if len(sys.argv) > 3 else order
owner = np.load(D / 'owner.npy'); onames = json.load(open(D / 'owner_names.json'))
F = ImageFont.truetype('/System/Library/Fonts/STHeiti Medium.ttc', 26)
tiles = []
for n in names:
    im = np.array(Image.open(D / 'layers' / f'{n}.png').convert('RGBA')).astype(np.float32)
    a = im[..., 3:4] / 255
    bb = Image.fromarray(im.astype(np.uint8)).getbbox() or (0, 0, 10, 10)
    x0, y0, x1, y1 = max(0, bb[0] - 10), max(0, bb[1] - 10), min(1024, bb[2] + 10), min(1536, bb[3] + 10)
    hid = (owner != (onames.index(n) if n in onames else -9)) & (im[..., 3] > 0)
    row = []
    for bg in ((242, 220, 176), (24, 22, 30)):
        rgb = im[..., :3] * a + np.array(bg, np.float32) * (1 - a)
        t = rgb.copy(); t[hid] = t[hid] * 0.75 + np.array([60, 140, 255]) * 0.25
        row.append(Image.fromarray(np.clip(np.concatenate([rgb, t], 1), 0, 255).astype(np.uint8)).crop((x0, y0, x1, y1)) if False else
                   Image.fromarray(np.clip(t, 0, 255).astype(np.uint8)).crop((x0, y0, x1, y1)))
    w = row[0].width; h = row[0].height
    tile = Image.new('RGB', (w * 2 + 6, h + 34), (60, 60, 60))
    tile.paste(row[0], (0, 34)); tile.paste(row[1], (w + 6, 34))
    ImageDraw.Draw(tile).text((4, 2), n, fill=(255, 200, 0), font=F)
    tiles.append(tile)
# pack in rows
maxw = 2400; rows = []; cur = []; cw = 0
for t in tiles:
    if cw + t.width > maxw and cur:
        rows.append(cur); cur = []; cw = 0
    cur.append(t); cw += t.width + 8
rows.append(cur)
H = sum(max(t.height for t in r) + 8 for r in rows); Wd = max(sum(t.width + 8 for t in r) for r in rows)
S = Image.new('RGB', (Wd, H), (40, 40, 40)); y = 0
for r in rows:
    x = 0
    for t in r:
        S.paste(t, (x, y)); x += t.width + 8
    y += max(t.height for t in r) + 8
S.save(out, quality=88); print(out, S.size)
