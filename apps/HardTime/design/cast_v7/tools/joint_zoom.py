#!/usr/bin/env python3
"""Zoom on a joint in chosen frames: rest | frame on light | frame on midnight | tags (green own, red hidden paint).
  python3 tools/joint_zoom.py <who> <out.png> clip@t:bone:r [clip@t:bone:r ...] [--zoom 3] [--frames all_frames.json]
Run tools/expose_check.py first (it writes the tag images)."""
import sys, json, argparse
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw, ImageFont
sys.path.insert(0, str(Path(__file__).parent))
from render import render_frame
ap = argparse.ArgumentParser(); ap.add_argument('who'); ap.add_argument('out'); ap.add_argument('specs', nargs='+')
ap.add_argument('--zoom', type=float, default=3); ap.add_argument('--frames', default='all_frames.json'); ap.add_argument('--spine', default='spine')
a = ap.parse_args()
D = Path(__file__).resolve().parent.parent; W = D / a.who
fr = json.load(open(W / a.spine / a.frames)); imgs = W / a.spine / 'images'; tags = D / 'qa' / f'{a.who}-expose' / '_tags'
F = ImageFont.truetype('/System/Library/Fonts/Supplemental/Arial.ttf', 13)
rows = []
for sp in a.specs:
    ct, bone, r = sp.split(':'); clip, t = ct.split('@'); t = float(t); r = int(r)
    fl = fr['clips'][clip]; k = min(range(len(fl)), key=lambda i: abs(fl[i]['t'] - t)); f = fl[k]
    bx, by = f['bones'][bone][:2]; rx, ry = fl[0]['bones'][bone][:2]
    def crop(im, cx, cy, bg):
        b = Image.new('RGBA', im.size, bg + (255,)); b.alpha_composite(im)
        c = b.crop((int(cx) - r, int(cy) - r, int(cx) + r, int(cy) + r)).convert('RGB')
        return c.resize((int(2 * r * a.zoom),) * 2, Image.NEAREST)
    art = render_frame(imgs, f['slots'], 1.0); rest = render_frame(imgs, fl[0]['slots'], 1.0)
    tg = render_frame(tags, f['slots'], 1.0)
    tiles = [crop(rest, rx, ry, (0x1b, 0x25, 0x46)), crop(art, bx, by, (238, 232, 220)), crop(art, bx, by, (0x1b, 0x25, 0x46)), crop(tg, bx, by, (0, 0, 0))]
    s = tiles[0].width; row = Image.new('RGB', (4 * (s + 4), s + 18), (30, 30, 30))
    for i, tl in enumerate(tiles): row.paste(tl, (i * (s + 4), 18))
    ImageDraw.Draw(row).text((3, 2), f'{clip} {f["t"]:.2f}s {bone} r{r} | rest | light | midnight | tags', fill=(255, 220, 0), font=F)
    rows.append(row)
S = Image.new('RGB', (max(r_.width for r_ in rows), sum(r_.height + 4 for r_ in rows)), (20, 20, 20)); y = 0
for r_ in rows: S.paste(r_, (0, y)); y += r_.height + 4
S.save(a.out); print(a.out, S.size)
