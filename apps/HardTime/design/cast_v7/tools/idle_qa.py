#!/usr/bin/env python3
"""Idle QA at native size (Starboard Sweetheart cast 12-04 → Fishnet Fatale 12-13): every 0.12 s of the rig's idle,
  - new gaps: pixels a 7 px closing of the frame's silhouette fills that the rest frame did not need (seams / cracks)
  - joint crops at native size (120 px tiles = 1.0-1.7x) on light paper / midnight #1b2546 / turquoise #1fb5b0
    (the game's ART_BRIEF palette), for the eye; extra crops per character in <who>/qa_crops.json
    {"name": [x, y, r], ...} (crown band, waist, the far hand on the hip, crotch, mic hand ...)
  python3 tools/idle_qa.py <who>   -> qa/<who>-idle/gaps.json, joints_<bg>.jpg
"""
import sys, json
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw, ImageFont
from scipy import ndimage as ndi
sys.path.insert(0, str(Path(__file__).parent))
from render import render_frame
who = sys.argv[1]
D = Path(__file__).resolve().parent.parent
fr = json.load(open(D / who / 'spine' / 'idle_frames.json'))
lst = fr['clips']['idle']
imgs = D / who / 'spine' / 'images'
J = json.load(open(D / who / 'joints.json'))
def jp(n):
    v = J[n]; return (v['x'], v['y']) if isinstance(v, dict) else tuple(v)
CROPS = [('neck', jp('neckBase'), 90), ('shoulderL', jp('shoulderL'), 90), ('shoulderR', jp('shoulderR'), 90),
         ('elbowL', jp('elbowL'), 70), ('wristL', jp('wristL'), 80), ('hem/hip', jp('hip'), 130),
         ('kneeL', jp('kneeL'), 70), ('kneeR', jp('kneeR'), 70), ('ankleL', jp('ankleL'), 70), ('ankleR', jp('ankleR'), 70)]
_extra = D / who / 'qa_crops.json'
if _extra.exists():
    CROPS += [(k, (v[0], v[1]), v[2]) for k, v in json.load(open(_extra)).items()]
step = 3
ks = list(range(0, len(lst), step))
disk = np.hypot(*np.mgrid[-3:4, -3:4]) <= 3.5
rest = np.asarray(render_frame(imgs, lst[0]['slots'], 1.0))
def gaps(a):
    s = a[..., 3] > 128
    return ndi.binary_closing(np.pad(s, 8), structure=disk)[8:-8, 8:-8] & ~s
g0 = gaps(rest)
rep = []
frames = {}
for k in ks:
    im = render_frame(imgs, lst[k]['slots'], 1.0)
    a = np.asarray(im); frames[k] = im
    g = gaps(a) & ~ndi.binary_dilation(g0, iterations=3)
    lab, n = ndi.label(g)
    blobs = []
    for i in range(1, n + 1):
        ys, xs = np.nonzero(lab == i)
        if len(ys) >= 3:
            blobs.append([int(xs.mean()), int(ys.mean()), int(len(ys))])
    rep.append({'t': round(k / fr['fps'], 2), 'new_gap_px': int(sum(b[2] for b in blobs)), 'blobs': blobs})
out = D / 'qa' / f'{who}-idle'; out.mkdir(parents=True, exist_ok=True)
json.dump(rep, open(out / 'gaps.json', 'w'), indent=1)
print(who, 'frames', len(ks), 'max new gap px', max(r['new_gap_px'] for r in rep), [r for r in rep if r['new_gap_px']][:4])
F = ImageFont.truetype('/System/Library/Fonts/Supplemental/Futura.ttc', 14)
for bgname, bg in (('light', (238, 232, 220)), ('midnight', (0x1b, 0x25, 0x46)), ('turquoise', (0x1f, 0xb5, 0xb0))):
    rows = []
    for name, (x, y), r in CROPS:
        cells = []
        for k in ks:
            base = Image.new('RGBA', frames[k].size, bg + (255,)); base.alpha_composite(frames[k])
            c = base.crop((x - r, y - r, x + r, y + r)).resize((120, 120), Image.LANCZOS)
            cells.append(c)
        row = Image.new('RGB', (80 + 122 * len(cells), 122), (50, 50, 50))
        ImageDraw.Draw(row).text((4, 50), name, fill=(255, 220, 0), font=F)
        for i, c in enumerate(cells): row.paste(c.convert('RGB'), (80 + i * 122, 0))
        rows.append(row)
    sheet = Image.new('RGB', (rows[0].width, 124 * len(rows) + 20), (50, 50, 50))
    d = ImageDraw.Draw(sheet)
    for i, k in enumerate(ks): d.text((80 + i * 122 + 40, 2), f'{k / fr["fps"]:.2f}s', fill=(255, 255, 255), font=F)
    for i, r_ in enumerate(rows): sheet.paste(r_, (0, 20 + i * 124))
    sheet.save(out / f'joints_{bgname}.jpg', quality=88)
# native size (1:1, the defect bar): one strip per crop, frames across, the three backgrounds down
BGS = (('light', (238, 232, 220)), ('midnight', (0x1b, 0x25, 0x46)), ('turquoise', (0x1f, 0xb5, 0xb0)))
nat = out / 'native'; nat.mkdir(exist_ok=True)
for name, (x, y), r in CROPS:
    s = 2 * r
    strip = Image.new('RGB', (len(ks) * (s + 4), 3 * (s + 4) + 18), (50, 50, 50))
    d = ImageDraw.Draw(strip)
    for i, k in enumerate(ks):
        d.text((i * (s + 4) + 4, 2), f'{k / fr["fps"]:.2f}s', fill=(255, 255, 255), font=F)
        for j, (_, bg) in enumerate(BGS):
            base = Image.new('RGBA', frames[k].size, bg + (255,)); base.alpha_composite(frames[k])
            strip.paste(base.crop((x - r, y - r, x + r, y + r)).convert('RGB'), (i * (s + 4), 18 + j * (s + 4)))
    strip.save(nat / f'{name.replace(" ", "_").replace("/", "-")}.png')
print('native strips ->', nat)
