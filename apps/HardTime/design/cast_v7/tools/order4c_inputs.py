#!/usr/bin/env python3
"""Hard Time bruiser, Codex batch 4 item 3 (12-22): the throat and the collar beside the guard fist, in the frame that bares them most.
  /Applications/anaconda3/bin/python3 -I tools/order4c_inputs.py
Input = punch frame 9 (0.36 s: the head is 14 px higher off the collar than in the master, the fist has moved) x5.12 on magenta;
green = every pixel where HIDDEN paint of the neck or torso shows, plus the notch between beard and shoulder. throat.json: crop,
scale and the neck / torso slot corners (frame px -> layer px)."""
import sys, os, json
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from pathlib import Path
import numpy as np
from PIL import Image
from scipy import ndimage as ndi
import render
HERE = Path(__file__).resolve().parent.parent; B = HERE / 'bruiser'; IM = B / 'spine/images'
OUT = HERE.parent / 'cast_brief/inmates_1221/batch4'
slots = json.load(open(B / 'qa/b2/frames.json'))['clips']['punch'][9]['slots']; order = [n for n, _ in slots]
W, H = 1024, 1536; CROP = (520, 185, 820, 385); SIZE = (1536, 1024); SC = 5.12
img = np.asarray(render.render_frame(IM, slots, SC, CROP, (255, 0, 255))).copy()
al = {n: np.asarray(render.render_frame(IM, [(n, c)], SC, CROP))[..., 3] for n, c in slots}
O = np.load(B / 'owner.npy'); names = json.load(open(B / 'owner_names.json'))
Y, X = np.mgrid[0:SIZE[1], 0:SIZE[0]]; P = np.stack([(X + .5) / SC + CROP[0], (Y + .5) / SC + CROP[1]], -1)
top = np.full(X.shape, -1)
for i, n in enumerate(order):
    top[al[n] > 100] = i
bare = np.zeros(X.shape, bool); rec = {}
for n in ('neck', 'torso'):
    c = dict(slots)[n]; UL, UR, BL = (np.array(c[i:i + 2]) for i in (0, 2, 4)); M = np.stack([(UR - UL) / W, (BL - UL) / H], 1)
    q = (P - UL) @ np.linalg.inv(M).T; ix, iy = np.clip(q[..., 0].astype(int), 0, W - 1), np.clip(q[..., 1].astype(int), 0, H - 1)
    Lp = np.asarray(Image.open(IM / f'{n}.png').convert('RGBA')).astype(int); Mp = np.asarray(Image.open(B / 'approved/full_b3.png').convert('RGBA')).astype(int)
    real = (Lp[..., 3] == 255) & (np.abs(Lp[..., :3] - Mp[..., :3]).max(-1) <= 3)      # the master's own pixel under a join: real paint
    real = ndi.binary_opening(real, iterations=2)
    bare |= (top == order.index(n)) & (O[iy, ix] != names.index(n)) & ~real[iy, ix]; rec[n] = c
px = lambda v: int(round(v * SC))
bare = ndi.binary_opening(bare, iterations=3)
bodyok = np.isin(top, [order.index(n) for n in ('neck', 'torso')]) | (top < 0)
hole = ndi.binary_dilation(bare, iterations=px(2.5)) & bodyok
# notch between the beard's underside and the shoulder line: the throat's own contour has to close it
fig = top >= 0
hole |= ndi.binary_closing(np.pad(fig, 80), iterations=px(9))[80:-80, 80:-80] & ~fig & ndi.binary_dilation(bare, iterations=px(12))
# leftovers of the collar between the hole and the fist go too: the fist's ink is the hole's edge there
fist = ndi.binary_dilation(np.isin(top, [order.index(n) for n in ('fist_back', 'arm_back_lower')]), iterations=px(9))
hole |= fist & ndi.binary_dilation(hole, iterations=px(7)) & bodyok & fig & (Y > 660)
hole = ndi.binary_opening(ndi.binary_closing(hole, iterations=6) & bodyok, iterations=5)
lab, k = ndi.label(hole); sz = ndi.sum(hole, lab, range(1, k + 1)); hole = np.isin(lab, [i + 1 for i in range(k) if sz[i] > 1200])
img[hole] = (0, 255, 0)
Image.fromarray(img).save(OUT / 'inputs/bruiser-throat-input.png')
json.dump(dict(crop=CROP, scale=SC, clip='punch', frame=9, slots=rec, green_px=int(hole.sum())), open(OUT / 'throat.json', 'w'), indent=1)
print(int(hole.sum()), sorted(sz.astype(int).tolist())[-6:])
