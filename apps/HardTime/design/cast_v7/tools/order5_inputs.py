#!/usr/bin/env python3
"""Hard Time bruiser, Codex batch 5 (12-22): the lead arm HALF extended, one whole painted arm (Stone 12-22: 加).

The straight arm (batch 4) replaces the guard arm in one 60 fps frame; this drawing (bend 72 deg, half way between the
guard's 120-128 and the straight arm's 22) goes in between, on the way out and on the way back.
  /Applications/anaconda3/bin/python3 -I tools/order5_inputs.py      (same method as order4_inputs.py)
Input  bruiser-half-arm-input.png: punch 0.717 s (60 fps frame 43) without the lead arm, on magenta, its place pure green.
Guide  bruiser-half-arm-guide.png: the same frame with the master's pieces put in the wanted pose (elbow and armpit broken).
Ref    bruiser-half-arm-ref.png: the accepted straight arm (punch 0.48 s): the tattoo and the painting to match.
pose.json: shoulder / elbow / wrist in FRAME px and the frame's bone data; frame px = crop_xy0 + canvas_xy / scale."""
import sys, os, json, math
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from pathlib import Path
import numpy as np
from PIL import Image
from scipy import ndimage as ndi
import render

HERE = Path(__file__).resolve().parent.parent
OUT = HERE.parent / 'cast_brief/inmates_1221/batch5'; (OUT / 'inputs').mkdir(parents=True, exist_ok=True)
B = HERE / 'bruiser'; IM = B / 'spine/images'
F = json.load(open(B / 'qa/b2/punch60.json')); fr = F['clips']['punch'][43]; HOLD = json.load(open(B / 'qa/b2/frames.json'))['clips']['punch'][12]; slots = [(a, list(c)) for a, c in fr['slots']]
J = {k: np.array((v['x'], v['y']), float) for k, v in json.load(open(B / 'joints.json')).items()}
W, H = 1024, 1536
MAG, GREEN = (255, 0, 255), (0, 255, 0)
CROP = (400, 80, 1240, 640); SIZE = (1536, 1024); SC = SIZE[0] / (CROP[2] - CROP[0])
LEAD = ('arm_front_upper', 'arm_front_lower', 'fist_front')


def mat(c):
    UL, UR, BL = (np.array(c[i:i + 2]) for i in (0, 2, 4))
    return np.stack([(UR - UL) / W, (BL - UL) / H], 1), UL


def corners(ang, pivot_rest, pivot_new):
    """slot corners of a full-canvas layer turned by `ang` about pivot_rest and moved to pivot_new"""
    r = math.radians(ang); R = np.array([[math.cos(r), -math.sin(r)], [math.sin(r), math.cos(r)]])
    f = lambda p: R @ (np.array(p, float) - pivot_rest) + pivot_new
    return [float(v) for p in ((0, 0), (W, 0), (0, H)) for v in f(p)]


A, t = mat(dict(slots)['arm_front_upper'])
S = A @ J['shoulderF'] + t
ang = lambda v: math.degrees(math.atan2(v[1], v[0]))
rest_u, rest_f = ang(J['elbowF'] - J['shoulderF']), ang(J['wristF'] - J['elbowF'])
Lu, Lf = np.linalg.norm(J['elbowF'] - J['shoulderF']), np.linalg.norm(J['wristF'] - J['elbowF'])
A1, A2 = 36.0, -36.0                                   # wanted pose: upper arm 36 deg down, forearm 36 deg up: bend 72
dirv = lambda a: np.array([math.cos(math.radians(a)), math.sin(math.radians(a))])
E = S + Lu * dirv(A1); Wr = E + Lf * dirv(A2)
new = {'arm_front_upper': corners(A1 - rest_u, J['shoulderF'], S), 'arm_front_lower': corners(A2 - rest_f, J['elbowF'], E),
       'fist_front': corners(A2 - rest_f, J['wristF'], Wr)}
guide = [(n, new.get(n, c)) for n, c in slots]
body = [(n, c) for n, c in slots if n not in LEAD]
arm = [(n, new[n]) for n in LEAD]
g = render.render_frame(IM, guide, SC, CROP, MAG); g.save(OUT / 'inputs/bruiser-half-arm-guide.png')
render.render_frame(IM, HOLD['slots'], SC, (430, 60, 1270, 620), MAG).save(OUT / 'inputs/bruiser-half-arm-ref.png')
b = np.asarray(render.render_frame(IM, body, SC, CROP, MAG)).copy()
ba = np.asarray(render.render_frame(IM, body, SC, CROP)).copy()[..., 3]
aa = np.asarray(render.render_frame(IM, arm, SC, CROP))[..., 3] > 100

# what stays: the body's MASTER pixels (hidden underpaint shown now that the arm is gone is repainted with the arm)
O = np.load(B / 'owner.npy'); names = json.load(open(B / 'owner_names.json'))
keep = np.zeros(b.shape[:2], bool)
Yc, Xc = np.mgrid[0:SIZE[1], 0:SIZE[0]]
P = np.stack([Xc / SC + CROP[0], Yc / SC + CROP[1]], -1)
for n, c in body:
    M, tt = mat(c); q = (P - tt) @ np.linalg.inv(M).T
    ix, iy = np.round(q[..., 0]).astype(int), np.round(q[..., 1]).astype(int)
    ok = (ix >= 0) & (ix < W) & (iy >= 0) & (iy < H)
    own = np.zeros_like(keep); own[ok] = O[iy[ok], ix[ok]] == names.index(n)
    im = np.asarray(render.render_frame(IM, [(n, c)], SC, CROP))[..., 3] > 127
    keep = (keep & ~im) | (own & im)
cv = lambda p: (np.array(p) - CROP[:2]) * SC
sx, sy = cv(S)
near_sh = np.hypot(Xc - sx, Yc - sy) < 150 * SC
r_ = 70                                                # room above the elbow: the pieces dip there, a real arm does not
aa = ndi.distance_transform_edt(~np.pad(aa, r_ + 5)) <= r_
aa = (ndi.distance_transform_edt(aa) > r_)[r_ + 5:-r_ - 5, r_ + 5:-r_ - 5]
hole = ndi.binary_dilation(aa, iterations=int(18 * SC))
hole |= (ba > 0) & ~keep & near_sh & (Xc > sx - 60 * SC)          # bare side of the chest under the arm
hole = ndi.binary_closing(hole, iterations=8) & ~ndi.binary_erosion(keep, iterations=1)
lab, k = ndi.label(hole); hole = lab == (1 + int(np.argmax(ndi.sum(hole, lab, range(1, k + 1)))))
hole = ndi.binary_fill_holes(hole) & ~ndi.binary_erosion(keep, iterations=1)
core = ndi.binary_opening(hole, iterations=8)                       # no slivers along the face or down the vest
hole &= ndi.binary_dilation(core, iterations=9)
b[hole] = GREEN
Image.fromarray(b).save(OUT / 'inputs/bruiser-half-arm-input.png')
json.dump({'crop': CROP, 'scale': SC, 'canvas': SIZE, 'clip': 'punch', 'frame60': 43, 'shoulder': S.tolist(), 'elbow': E.tolist(),
           'wrist': Wr.tolist(), 'upper_deg': A1, 'fore_deg': A2, 'lengths': [Lu, Lf], 'green_px': int(hole.sum()),
           'torso_corners': dict(slots)['torso'], 'arm_corners': new}, open(OUT / 'pose.json', 'w'), indent=1)
print('S', S.round(1), 'E', E.round(1), 'W', Wr.round(1), 'green', int(hole.sum()))
