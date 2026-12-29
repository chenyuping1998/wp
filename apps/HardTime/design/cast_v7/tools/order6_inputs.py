#!/usr/bin/env python3
"""Hard Time bruiser, Codex batch 6 (12-22): both arms HALF raised, one drawing (Stone 12-22: 拳手加畫).

celebrate jumps from the guard to both arms up in one 60 fps frame (fists 478 / 360 px). This drawing goes in between, both ways:
upper arms level, forearms up, fists beside the head at temple height and clear of it (the drawing hangs in the torso slot, under the head).
  /Applications/anaconda3/bin/python3 -I tools/order6_inputs.py
Input  bruiser-half-raise-input.png: the accepted raised pose (poses/torso_cheer.png + head + legs) on magenta, its arms taken off up to
       the undershirt's own binding, the place of the half-raised arms pure green. Head, neck and undershirt stay: half -> raised moves only the arms.
Guide  bruiser-half-raise-guide.png: the raised arms cut at shoulder and elbow and put into the wanted pose (rough joints).
Ref    bruiser-half-raise-ref.png: the raised pose itself, same scale: painting, tattoos, wraps to match.
pose.json: crop, scale, joints in master px (master_xy = crop_xy0 + canvas_xy / scale).
The files in inputs/ are the ones Codex got (sha256 in delivery/manifest.json), made from torso_cheer.png before poses.py took its last pink pixels off
(no_pink): they are not written again unless --force is given."""
import sys, os, json, math
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw
from scipy import ndimage as ndi
R = Path(__file__).resolve().parents[1]; OUT = R.parent / 'cast_brief/inmates_1221/batch6'; TOP = 340; W, H = 1024, 1536
CROP = (-80, -70, 1060, 690); SIZE = (1536, 1024); SC = SIZE[0] / (CROP[2] - CROP[0]); MAG = (255, 0, 255)
PADX = 100                                                                     # working canvas: master x -100..1124, y -340..1536
yy, xx = np.mgrid[-TOP:H, -PADX:W + PADX]
def wide(p):
    a = Image.open(R / 'bruiser' / p).convert('RGBA'); c = Image.new('RGBA', (W + 2 * PADX, H + TOP)); c.paste(a, (PADX, H + TOP - a.height)); return c
def poly(pts):
    m = Image.new('L', (W + 2 * PADX, H + TOP)); ImageDraw.Draw(m).polygon([(x + PADX, y + TOP) for x, y in pts], fill=255); return np.asarray(m) > 0
def cap(p, q, r0, r1):
    p, q = np.array(p, float), np.array(q, float); d = q - p; t = np.clip(((xx - p[0]) * d[0] + (yy - p[1]) * d[1]) / (d @ d), 0, 1)
    return np.hypot(xx - p[0] - t * d[0], yy - p[1] - t * d[1]) <= r0 + (r1 - r0) * t
disc = lambda c, r: np.hypot(xx - c[0], yy - c[1]) <= r
# raised pose joints (E, S) and the half raised ones (E1, S1); FA forearm turn (deg, clockwise)
N = dict(S=(312, 268), E=(185, 115), F=(268, -150), S1=(318, 318), E1=(168, 345), FA=5, w=.95)
L = dict(S=(603, 330), E=(825, 215), F=(815, -45), S1=(603, 345), E1=(800, 415), FA=2, w=.97)
rot = lambda a, v: np.array([v[0] * math.cos(math.radians(a)) - v[1] * math.sin(math.radians(a)), v[0] * math.sin(math.radians(a)) + v[1] * math.cos(math.radians(a))])
for A in (N, L): A['F1'] = tuple(np.array(A['E1']) + rot(A['FA'], np.array(A['F'], float) - A['E']))
# the undershirt's binding, outer edge (what is outside of it is arm, armpit and side of the chest)
near_edge = [(364, 247), (376, 261), (384, 274), (390, 291), (392, 308), (391, 325), (387, 340), (380, 357), (371, 373), (360, 388), (345, 402), (325, 420), (305, 433), (285, 444), (270, 448), (259, 441)]
lead_edge = [(557, 283), (570, 296), (580, 311), (588, 329), (594, 349), (598, 374), (600, 400), (600, 430), (601, 455), (603, 471)]
near_side = poly(near_edge + [(-90, 470), (-90, -330), (364, -330)]); lead_side = poly(lead_edge + [(1110, 480), (1110, -330), (557, -330)])
cheer, head = wide(os.environ.get('CHEER', 'poses/torso_cheer.png')), wide('layers/head.png'); ca = np.asarray(cheer)[..., 3] > 0; ha = np.asarray(head)[..., 3] > 0
neck = poly([(364, 247), (381, 247), (393, 236), (412, 190), (412, 150), (600, 150), (600, 236), (566, 258), (557, 283), (470, 400)])
armN, armL = ca & near_side & ~neck, ca & lead_side & ~neck
legs = Image.new('RGBA', cheer.size)
for n in ('leg_back_upper', 'leg_back_lower', 'leg_front_upper', 'leg_front_lower', 'pelvis'): legs.alpha_composite(wide(f'layers/{n}.png'))
def piece(m):
    a = np.asarray(cheer).copy(); a[~m] = 0; return Image.fromarray(a)
bodyim = legs.copy(); bodyim.alpha_composite(piece(ca & ~armN & ~armL)); full = legs.copy(); full.alpha_composite(cheer); full.alpha_composite(head)


def warp(im, p0, q0, p1, q1, w):
    """similarity p0->p1, q0->q1, but the width across the limb scaled by w only"""
    p0, q0, p1, q1 = (np.array(v, float) + (PADX, TOP) for v in (p0, q0, p1, q1)); u0, u1 = q0 - p0, q1 - p1; l0, l1 = np.hypot(*u0), np.hypot(*u1); u0 /= l0; u1 /= l1
    n0, n1 = np.array([-u0[1], u0[0]]), np.array([-u1[1], u1[0]]); M = np.outer(u1, u0) * (l1 / l0) + np.outer(n1, n0) * w; Mi = np.linalg.inv(M); o = p0 - Mi @ p1
    return im.convert('RGBa').transform(im.size, Image.AFFINE, (*Mi[0], o[0], *Mi[1], o[1]), Image.BICUBIC).convert('RGBA')


cutN = poly([(90, 225), (195, 215), (250, 118), (420, 60), (420, -335), (90, -335)]); cutL = poly([(740, 205), (800, 280), (1100, 310), (1100, -335), (700, -335), (700, 205)])
guide = bodyim.copy()
for A, m, c in ((N, armN, cutN), (L, armL, cutL)):
    up = warp(piece(m & ~c), A['S'], A['E'], A['S1'], A['E1'], A['w']); f = warp(piece(m & c), A['E'], A['F'], A['E1'], A['F1'], 1); guide.alpha_composite(up); guide.alpha_composite(f)
over = Image.fromarray(np.where(((near_side | lead_side) & ~neck)[..., None], 0, np.asarray(bodyim)).astype(np.uint8)); guide.alpha_composite(over); guide.alpha_composite(head)
hole = np.zeros_like(ca)
for A, side, rs in ((N, near_side, (104, 92, 84, 92)), (L, lead_side, (84, 92, 80, 88))):
    wr = np.array(A['E1']) + .72 * (np.array(A['F1']) - A['E1']); hole |= side & (cap(A['S1'], A['E1'], rs[0], rs[1]) | cap(A['E1'], wr, rs[1], rs[2]) | disc(A['F1'], rs[3]))
hole |= (near_side & poly([(364, 236), (300, 215), (215, 300), (222, 448), (262, 452), (300, 445), (400, 380), (400, 280)])) | (lead_side & poly([(552, 262), (640, 245), (668, 300), (668, 420), (612, 480), (596, 480), (560, 330)]))
hole = ndi.binary_closing(hole, iterations=10) & (near_side | lead_side) & ~neck & ~ndi.binary_dilation(ha, iterations=3)
lab, k = ndi.label(hole); sz = ndi.sum(hole, lab, range(1, k + 1)); hole = np.isin(lab, 1 + np.nonzero(sz > 5000)[0])
# fists and arms clear of the head: planned arm (guide) against the head + 15 px
ga = np.asarray(guide)[..., 3] > 0; arms = ga & (near_side | lead_side) & ~neck & ~ha; hd = ndi.binary_dilation(ha, iterations=15) & (yy < 235)
print('arm px within 15 px of the head (above the jaw):', int((arms & hd).sum()), '| fists', np.round(N['F1']), np.round(L['F1']), '| arm x', xx[arms].min(), xx[arms].max(), 'y', yy[arms].min())
bodyim.alpha_composite(head)


def out(im, name, crop=CROP, size=SIZE, g=None):
    f = OUT / f'inputs/bruiser-half-raise-{name}.png'
    if f.exists() and '--force' not in sys.argv: print('kept', f.name); return
    s = size[0] / (crop[2] - crop[0]); a = np.asarray(im.crop((crop[0] + PADX, crop[1] + TOP, crop[2] + PADX, crop[3] + TOP)).convert('RGBa')).astype(np.float32)
    a = np.stack([np.asarray(Image.fromarray(a[..., c]).resize(size, Image.LANCZOS)) for c in range(4)], -1).clip(0, 255); r = a[..., :3] + np.array(MAG) * (1 - a[..., 3:] / 255); r = r.clip(0, 255).round().astype(np.uint8)
    if g is not None: r[np.asarray(Image.fromarray((g[crop[1] + TOP:crop[3] + TOP, crop[0] + PADX:crop[2] + PADX] * 255).astype(np.uint8)).resize(size, Image.BILINEAR)) > 127] = (0, 255, 0)
    Image.fromarray(r).save(f)


out(bodyim, 'input', g=hole); out(guide, 'guide'); out(full, 'ref', (-80, -240, 1060, 520))
json.dump({'crop': CROP, 'scale': SC, 'canvas': SIZE, 'near': {k: list(map(float, N[k])) for k in ('S1', 'E1', 'F1')}, 'lead': {k: list(map(float, L[k])) for k in ('S1', 'E1', 'F1')}, 'near_edge': near_edge, 'lead_edge': lead_edge}, open(OUT / 'pose.json', 'w'), indent=1)
