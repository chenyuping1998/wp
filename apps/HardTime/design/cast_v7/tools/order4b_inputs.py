#!/usr/bin/env python3
"""Hard Time bruiser, Codex batch 4 item 2 (12-22): the lead arm's armpit and inner elbow, in the idle pose that opens them most.
  /Applications/anaconda3/bin/python3 -I tools/order4b_inputs.py
Input = idle frame 30 (1.2 s: upper arm 50 deg, elbow 111 deg) cropped to the arm, x3.2, on magenta. Green = every pixel where
the upper arm's HIDDEN paint shows (placeholder / copied tattoo), a margin into its own shadow, and the background along the
torn underside. idlearm.json: crop, scale and the arm slot's corners (frame px -> layer px)."""
import sys, os, json
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from pathlib import Path
import numpy as np
from PIL import Image
from scipy import ndimage as ndi
import render
HERE = Path(__file__).resolve().parent.parent; B = HERE / 'bruiser'; IM = B / 'spine/images'
OUT = HERE.parent / 'cast_brief/inmates_1221/batch4'
fr = json.load(open(B / 'qa/b2/frames.json'))['clips']['idle'][30]; slots = fr['slots']
W, H = 1024, 1536; CROP = (500, 260, 980, 580); SIZE = (1536, 1024); SC = 3.2; N = 'arm_front_upper'
img = np.asarray(render.render_frame(IM, slots, SC, CROP, (255, 0, 255))).copy()
al = {n: np.asarray(render.render_frame(IM, [(n, c)], SC, CROP))[..., 3] for n, c in slots}
order = [n for n, _ in slots]; c = dict(slots)[N]
UL, UR, BL = (np.array(c[i:i + 2]) for i in (0, 2, 4)); M = np.stack([(UR - UL) / W, (BL - UL) / H], 1)
Y, X = np.mgrid[0:SIZE[1], 0:SIZE[0]]; P = np.stack([(X + .5) / SC + CROP[0], (Y + .5) / SC + CROP[1]], -1)
q = (P - UL) @ np.linalg.inv(M).T; ix, iy = np.clip(q[..., 0].astype(int), 0, W - 1), np.clip(q[..., 1].astype(int), 0, H - 1)
O = np.load(B / 'owner.npy'); k = json.load(open(B / 'owner_names.json')).index(N)
front = np.zeros(X.shape, bool)
for n in order[order.index(N) + 1:]:
    front |= al[n] > 60
hid = ~front & (O[iy, ix] != k)                       # not covered now, and not the arm's own visible paint
arm = al[N] > 60
J = json.load(open(B / 'joints.json')); f = lambda p: ((M @ np.array(p, float) + UL) - CROP[:2]) * SC
sh, el = f((J['shoulderF']['x'], J['shoulderF']['y'])), f((J['elbowF']['x'], J['elbowF']['y']))
bare = hid & arm
bare = ndi.binary_opening(bare, iterations=5)              # not the resampled rim of the outline
d_front = ndi.distance_transform_edt(~front)
pit = (Y > sh[1] + 60) & (X < sh[0] + 170)
elb = (np.hypot(X - el[0], Y - el[1]) < 150 * SC) & (X > sh[0] + 170) & (Y < el[1] - 8 * SC)
h1 = ndi.binary_dilation(bare & pit, iterations=int(9 * SC)) & ~front               # + the arm's own shadow beside it
# the background under the torn corner: a real contour has to run from the arm's underside to the vest
near = ndi.binary_dilation(bare & pit, iterations=int(16 * SC)) & ~front & ~arm
h1 |= near
gap = ndi.binary_dilation(bare & elb, iterations=int(3 * SC)) & ~front
gap |= ndi.binary_dilation(bare & elb, iterations=int(9 * SC)) & ~front & ~arm      # the notch
def clean(h):
    h = ndi.binary_opening(ndi.binary_closing(h, iterations=5) & ~front, iterations=3); lab, n = ndi.label(h)
    return lab == 1 + int(np.argmax(ndi.sum(h, lab, range(1, n + 1)))) if n else h
h1, h2 = clean(h1), clean(gap)
hole = h1 | h2; img[hole] = (0, 255, 0)
Image.fromarray(img).save(OUT / 'inputs/bruiser-idle-arm-input.png')
json.dump(dict(crop=CROP, scale=SC, clip='idle', frame=30, slot=c, armpit_px=int(h1.sum()), elbow_px=int(h2.sum())), open(OUT / 'idlearm.json', 'w'), indent=1)
print(int(h1.sum()), int(h2.sum()))
