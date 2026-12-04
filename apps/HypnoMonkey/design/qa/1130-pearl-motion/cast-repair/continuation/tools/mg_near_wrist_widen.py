#!/usr/bin/env python3
"""MG near (right) hands: widen only the wrist at the cuff by an organic inverse warp (no repaint, no polygon patch).
In forearm space (u along elbowR->wristR from wristR, v across) each hand's silhouette half-width h_s(u) is measured
per 1-px u bin and smoothed. Wanted half-width h_o(u)=max(h_s, T/2) near the cuff, i.e. only the narrow part grows
(T=56px against the 73px cuff); the growth d(u)=h_o-h_s is Gaussian-smoothed so there is no notch and it dies out
by itself where the hand is naturally >=T wide (fingers/palm/thumb untouched). Per side the outline band (BAND px of
ink+edge skin) moves rigidly so the ink weight is kept; the core stretches (same trick as StaticShift slim_far_wrist).
Hands already wider than T (hand_r_open, hand_r_hatheld) come out pixel-identical and are copied.
Usage: python3 mg_near_wrist_widen.py [--src ../../../cast_mg] [--out staged/mg] [--width 56]
Writes only --out/layers/*.png (+ near_wrist.json).
"""
import json, os, argparse
import numpy as np, cv2
from PIL import Image
from scipy import ndimage
ap = argparse.ArgumentParser()
ap.add_argument('--src', default='../../../cast_mg'); ap.add_argument('--out', default='staged/mg')
ap.add_argument('--width', type=float, default=56.0); ap.add_argument('--band', type=float, default=8.0)
A = ap.parse_args()
J = json.load(open(f'{A.src}/joints.json'))
E = np.array([J['elbowR']['x'], J['elbowR']['y']], float); W = np.array([J['wristR']['x'], J['wristR']['y']], float)
fu = (W - E) / np.hypot(*(W - E)); nv = np.array([-fu[1], fu[0]])
H, Wd = 1536, 1024
yy, xx = np.mgrid[0:H, 0:Wd].astype(np.float64)
U = (xx + .5 - W[0]) * fu[0] + (yy + .5 - W[1]) * fu[1]
V = (xx + .5 - W[0]) * nv[0] + (yy + .5 - W[1]) * nv[1]
os.makedirs(f'{A.out}/layers', exist_ok=True)
report = {}

def widen(name):
    img = np.array(Image.open(f'{A.src}/layers/{name}.png').convert('RGBA'))
    m = img[..., 3] >= 128
    us = np.arange(-10, 90)
    lo = np.full(len(us), np.nan); hi = np.full(len(us), np.nan)
    for i, u in enumerate(us):
        s = m & (U >= u) & (U < u + 1)
        if s.sum() >= 3: lo[i], hi[i] = V[s].min(), V[s].max()
    ok = ~np.isnan(lo)
    first = us[ok][0]
    lo = np.interp(us, us[ok], lo[ok]); hi = np.interp(us, us[ok], hi[ok])        # clamp at the cut end
    sm = lambda x: ndimage.gaussian_filter1d(x, 2.0, mode='nearest')
    lo_s, hi_s = sm(lo), sm(hi)
    c = (lo_s + hi_s) / 2; hs = (hi_s - lo_s) / 2
    d = sm(np.maximum(0, A.width / 2 - hs)); d[us < first - 1] = 0
    d = ndimage.gaussian_filter1d(d, 2.0, mode='nearest')
    if d.max() < 0.5:
        Image.fromarray(img).save(f'{A.out}/layers/{name}.png'); report[name] = {'changed': False, 'width_min': float(2 * hs[us >= first].min())}
        return
    dU = np.interp(U, us, d, left=0, right=0)
    cU = np.interp(U, us, c); hsU = np.interp(U, us, hs); hoU = hsU + dU
    a = np.abs(V - cU); B = A.band
    Eo = np.maximum(hoU, B + 1); Es = hsU + (Eo - hoU)   # Es corresponds to source edge distance
    Es = hsU
    core = a < Eo - B
    src_a = np.where(core, a * (Es - B) / np.maximum(Eo - B, 1e-3), a + (Es - Eo))
    Vs = cU + np.sign(V - cU) * src_a
    Vs = np.where(dU > 1e-3, Vs, V)
    X = W[0] - .5 + U * fu[0] + Vs * nv[0]; Y = W[1] - .5 + U * fu[1] + Vs * nv[1]
    pm = img.astype(np.float32) / 255; pm[..., :3] *= pm[..., 3:4]
    w = cv2.remap(pm, X.astype(np.float32), Y.astype(np.float32), cv2.INTER_LINEAR, borderMode=cv2.BORDER_CONSTANT, borderValue=0)
    al = w[..., 3:4]; rgb = np.where(al > 1e-4, w[..., :3] / np.maximum(al, 1e-4), 0)
    out = (np.concatenate([rgb, al], -1) * 255 + .5).astype(np.uint8); out[out[..., 3] < 8] = 0
    Image.fromarray(out).save(f'{A.out}/layers/{name}.png')
    report[name] = {'changed': True, 'width_before_min': float(2 * hs[us >= first].min()), 'max_grow_px_per_side': float(d.max()), 'u_first': int(first)}

# hand_r_hatheld: 107-136px wide (only an 18px stray sliver at the cut) -> not a wrist problem, left untouched
for n in ('hand_r_pinch', 'hand_r_grip', 'hand_r_open'): widen(n)
json.dump(report, open(f'{A.out}/near_wrist.json', 'w'), indent=1); print(json.dumps(report, indent=1))
