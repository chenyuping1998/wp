#!/usr/bin/env python3
"""Hidden paint that reaches the figure's outline during the idle (Fishnet Fatale cast, 12-13).

Every layer is re-rendered with its pixels tagged: OWN (the master shows them on this layer) or HIDDEN (painted
under the part in front). A HIDDEN pixel that ends up visible within --edge px of air in a frame is paint that pokes
out of the silhouette (the leotard fill beside the bodice in the akimbo hole, 12-13). Hidden paint that shows
INSIDE the figure is the joint overlap doing its job and is not reported.
  python3 tools/expose_check.py <who> [--edge 2] [--min 4] [--spine spine]
writes qa/<who>-expose/{report.json, worst.png}: clusters per frame, worst ones at 4x (art over midnight | tags)."""
import sys, json, argparse
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw, ImageFont
from scipy import ndimage as ndi
sys.path.insert(0, str(Path(__file__).parent))
from render import render_frame
ap = argparse.ArgumentParser(); ap.add_argument('who'); ap.add_argument('--edge', type=float, default=2)
ap.add_argument('--min', type=int, default=4); ap.add_argument('--spine', default='spine')
ap.add_argument('--frames', default='idle_frames.json', help='frames json in the spine folder (tools/frames.mjs)')
ap.add_argument('--step', type=int, default=1, help='use every n-th sample (25 fps x 3 = 0.12 s)')
ap.add_argument('--out', default=None)
a = ap.parse_args()
D = Path(__file__).resolve().parent.parent; W = D / a.who
owner = np.load(W / 'owner.npy'); names = json.load(open(W / 'owner_names.json'))
imgs = W / a.spine / 'images'
tagdir = D / 'qa' / f'{a.who}-expose' / '_tags'; tagdir.mkdir(parents=True, exist_ok=True)
for f in imgs.glob('*.png'):
    n = f.stem; L = np.array(Image.open(f).convert('RGBA'))
    T = np.zeros_like(L); own = owner == names.index(n) if n in names else np.zeros(owner.shape, bool)
    T[..., 3] = L[..., 3]; T[own, 1] = 255; T[~own, 0] = 255
    T[~own, 2] = 10 * (1 + (names.index(n) if n in names else 24))      # which layer the hidden paint is on
    Image.fromarray(T).save(tagdir / f.name)
fr = json.load(open(W / a.spine / a.frames))
lst = []
for clip, fl in fr['clips'].items():
    idx_ = list(range(0, len(fl), a.step))
    if idx_[-1] != len(fl) - 1: idx_.append(len(fl) - 1)
    for i in idx_: lst.append(dict(fl[i], clip=clip))
out = Path(a.out) if a.out else D / 'qa' / f'{a.who}-expose'; out.mkdir(parents=True, exist_ok=True); rep = []; worst = []
for k, f in enumerate(lst):
    art = np.array(render_frame(imgs, f['slots'], 1.0)).astype(np.float32)
    tag = np.array(render_frame(tagdir, f['slots'], 1.0)).astype(np.float32)
    al = art[..., 3]
    air = al < 128
    dair = ndi.distance_transform_edt(~air)
    hid = (tag[..., 0] > tag[..., 1]) & (al >= 128)            # red (hidden) dominant over green (own)
    bad = hid & (dair <= a.edge)
    lab, nl = ndi.label(bad, structure=np.ones((3, 3)))
    cl = []
    for i in range(1, nl + 1):
        ys, xs = np.nonzero(lab == i)
        if len(ys) < a.min:
            continue
        bl = np.round(tag[ys, xs, 2] / np.maximum(tag[ys, xs, 0], 1) * 255 / 10).astype(int) - 1
        bl = [b for b in bl if 0 <= b < len(names)]
        who = names[max(set(bl), key=bl.count)] if bl else '?'
        cl.append([int(xs.mean()), int(ys.mean()), int(len(ys)), who])
        worst.append((len(ys), k, int(xs.mean()), int(ys.mean()), who))
    rep.append(dict(clip=f['clip'], t=round(f['t'], 3), clusters=sorted(cl, key=lambda c: -c[2])))
json.dump(rep, open(out / 'report.json', 'w'), indent=0)
worst.sort(reverse=True)
# group by place (within 12 px) and keep the biggest per place
picked = []
for s, k, x, y, w in worst:
    if all(abs(x - px) > 12 or abs(y - py) > 12 for _, _, px, py, _ in picked):
        picked.append((s, k, x, y, w))
picked = picked[:16]
F = ImageFont.truetype('/System/Library/Fonts/Supplemental/Arial.ttf', 12)
tiles = []
rest = render_frame(imgs, lst[0]['slots'], 1.0, bg=(0x1b, 0x25, 0x46))
for s, k, x, y, w in picked:
    art = render_frame(imgs, lst[k]['slots'], 1.0, bg=(0x1b, 0x25, 0x46))
    tag = render_frame(tagdir, lst[k]['slots'], 1.0, bg=(0, 0, 0))
    r = 16; box = (x - r, y - r, x + r, y + r); z = 8 * r
    t = Image.new('RGB', (3 * z + 8, z + 16), (40, 40, 40))
    t.paste(rest.crop(box).resize((z, z), Image.NEAREST), (0, 16))
    t.paste(art.crop(box).resize((z, z), Image.NEAREST), (z + 4, 16)); t.paste(tag.crop(box).resize((z, z), Image.NEAREST), (2 * z + 8, 16))
    ImageDraw.Draw(t).text((2, 1), f'({x},{y}) rest | {lst[k]["clip"]} {lst[k]["t"]:.2f}s | {w} {s}px', fill=(255, 220, 0), font=F)
    tiles.append(t)
if tiles:
    cols = 2; rows = (len(tiles) + 1) // 2
    S = Image.new('RGB', (cols * (tiles[0].width + 6), rows * (tiles[0].height + 6)), (20, 20, 20))
    for i, t in enumerate(tiles): S.paste(t, ((i % cols) * (t.width + 6), (i // cols) * (t.height + 6)))
    S.save(out / 'worst.png')
print('frames', len(lst), 'frames with poke-out', sum(1 for r in rep if r['clusters']), 'places', len(picked))
for s, k, x, y, w in picked: print(f'  ({x},{y}) {lst[k]["clip"]} {lst[k]["t"]:.2f}s {w} {s}px')
