#!/usr/bin/env python3
"""Hard Time inmates: the painted poses as attachments (12-22, Stone 做: digger glasses push + raised spoon, bruiser both arms up).
Images only; add_poses.py puts them on the rig.
  /Applications/anaconda3/bin/python3 -I tools/poses.py [push raise peek cheer half thump dig throw]
Every pose is one drawing on `chest`, so no painted joint is ever bent. The canvas is the master's with TOP = 340 rows above it.
  digger  poses/arm_push.png     whole near arm with hand and spoon (batch 3 push a), its own slot above the head
          poses/torso_push.png   the clean jacket + the button the hand hides + the arm's soft contact shadow
          poses/torso_raise.png  jacket and raised arm in one (batch 2 raise a right of the placket; its placket has one button too many)
  bruiser poses/torso_cheer.png  chest and both raised arms in one (batch 2 raise a)
          poses/torso_half.png   the same chest with both arms half raised (batch 6), the step between the guard and torso_cheer"""
import sys, os, json, math
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw
from scipy import ndimage as ndi
from b2lib import despill, back

R = Path(__file__).resolve().parents[1]; ORD = R.parent / 'cast_brief/inmates_1221'; TOP = 340; W, H = 1024, 1536
yy, xx = np.mgrid[0:H + TOP, 0:W]; my = yy - TOP                          # my = master y
load = lambda p: np.asarray(Image.open(p).convert('RGBA')).copy()
pad = lambda a: np.concatenate([np.zeros((TOP, W, 4), a.dtype), a])
step = lambda v, a, b: (lambda t: t * t * (3 - 2 * t))(np.clip((v - a) / (b - a), 0, 1))
lum = lambda a: a[..., :3].astype(np.float32).mean(-1)


def save(who, name, a):
    a = np.clip(a, 0, 255); a[..., 1] = np.minimum(a[..., 1], np.maximum(a[..., 0], a[..., 2]) + 8)      # nothing on these two is green: over-corrected edge pixels
    a = a.round().astype(np.uint8); a[a[..., 3] < 6] = 0
    l, n = ndi.label(a[..., 3] > 0, np.ones((3, 3)))                      # specks off
    if n > 1: s = ndi.sum(a[..., 3] > 0, l, range(1, n + 1)); a[np.isin(l, 1 + np.where(s < 60)[0])] = 0
    (R / who / 'poses').mkdir(exist_ok=True); Image.fromarray(a).save(R / who / f'poses/{name}.png'); print(who, name, 'px', int((a[..., 3] > 0).sum()), 'bbox', Image.fromarray(a).getbbox(), 'pieces', n)


def down(rgb, al, crop, sc):
    """delivery-resolution colour + alpha -> padded master canvas (premultiplied, area average)"""
    pm = np.dstack([rgb.astype(np.float32) * (al[..., None] / 255.0), al.astype(np.float32)])
    x0, y0, x1, y1 = crop; sz = (x1 - x0, y1 - y0)
    r = np.stack([np.asarray(Image.fromarray(pm[..., k]).resize(sz, Image.LANCZOS)) for k in range(4)], -1)
    out = np.zeros((H + TOP, W, 4), np.float32); a = np.clip(r[..., 3], 0, 255)
    out[y0 + TOP:y1 + TOP, x0:x1] = np.dstack([np.clip(r[..., :3] * 255 / np.maximum(a[..., None], .5), 0, 255) * (a[..., None] > .5), a])
    return out


def over(b, t):
    """t over b, straight alpha floats 0..255"""
    ta, ba = t[..., 3:] / 255, b[..., 3:] / 255; oa = ta + ba * (1 - ta)
    return np.dstack([(t[..., :3] * ta + b[..., :3] * ba * (1 - ta)) / np.maximum(oa, 1e-4), oa * 255])


def dense(pts, st=1.0):
    p = np.array([q[:2] for q in pts], float); f = np.array([len(q) > 2 for q in pts]); out, fr = [], []
    for i in range(len(p)):
        a, b = p[i], p[(i + 1) % len(p)]; n = max(1, int(np.hypot(*(b - a)) / st)); t = np.arange(n)[:, None] / n
        out.append(a + (b - a) * t); fr.append(np.full(n, f[i] or f[(i + 1) % len(p)]))
    return np.vstack(out), np.concatenate(fr)


def trace(L, pts, reach=5.0, ink=2.2, sig=2.5):
    """closed outline drawn by hand on the ink -> its outer edge: along the outward normal, just past the darkest pixel. Free points (3rd item) stay."""
    p, free = dense(pts); k = np.stack([ndi.gaussian_filter1d(p[:, i], 2.0, mode='wrap') for i in (0, 1)], 1)
    k = np.where(free[:, None], p, k); d = np.roll(k, -3, 0) - np.roll(k, 3, 0); n = np.stack([d[:, 1], -d[:, 0]], 1) / (np.hypot(*d.T)[:, None] + 1e-6)
    area = .5 * np.sum(k[:, 0] * np.roll(k[:, 1], -1) - np.roll(k[:, 0], -1) * k[:, 1]); n *= np.sign(area)      # outward
    o = np.arange(-reach, reach + .01, .5); s = np.stack([ndi.map_coordinates(L, [k[:, 1] + n[:, 1] * v, k[:, 0] + n[:, 0] * v], order=1, mode='nearest') for v in o], 1)
    off = o[np.argmin(s + .8 * np.abs(o)[None], 1)] + ink; off = ndi.median_filter(off, 15, mode='wrap'); off = ndi.gaussian_filter1d(off, sig, mode='wrap')
    return k + n * np.where(free, 0, off)[:, None]


def raster(poly, shape, ss=4):
    im = Image.new('L', (shape[1] * ss, shape[0] * ss), 0); ImageDraw.Draw(im).polygon([tuple(q) for q in (poly + .5) * ss], fill=255)
    return np.asarray(im.resize((shape[1], shape[0]), Image.BOX)).astype(np.float32) / 255


def clean_edge(rgb, m, d=2.0):
    """the outermost d px of a cut-out take the colour d px further in (no neighbour's colour on the ink)"""
    e = ndi.distance_transform_edt(m > .5); inner = e >= d; iy, ix = ndi.distance_transform_edt(~inner, return_indices=True)[1]
    return np.where((~inner)[..., None], rgb[iy, ix], rgb)


# ---------------------------------------------------------------------- digger: glasses push (delivery px, crop 380,130 scale 2.56)
F = E = 1  # points not moved onto the ink: F outside the figure (the key cuts there), E read off by eye where another dark line is near
ARM = [(283, 293), (286, 287), (292, 284), (300, 286), (302, 281), (311, 279), (323, 281), (335, 284), (342, 287, E), (350, 291, E), (358, 295.5, E), (366, 300, E), (374, 304, E), (382, 308, E), (391, 313), (399, 322),
       (404, 329), (412, 337), (419, 345), (428, 354), (437, 363), (445, 371), (452, 377, E), (456, 381, E), (459, 389, E), (461.5, 397, E), (464, 407, E), (467, 418, E),
       (476, 424, F), (486, 430, F), (492, 450, F), (500, 480, F), (512, 505, F), (530, 525, F), (545, 560, F), (570, 605, F), (580, 615, F), (640, 630, F), (720, 650, F), (760, 740, F),
       (800, 800, F), (810, 940, F), (780, 1060, F), (720, 1100, F), (640, 1095, F), (616, 1066, F),
       (611, 1055), (603, 1048), (594, 1040), (584, 1030), (575, 1019), (571, 1010), (573, 1001), (573, 992), (570, 982), (563, 972), (559, 962), (560, 950), (563, 935), (566, 920),
       (561, 900), (554, 880), (548, 860), (543, 840), (537, 820), (531, 800), (525, 780), (518, 760), (511, 740), (504, 720), (499, 706),
       (498, 712), (495.5, 730, E), (490.5, 748, E), (483, 765, E), (473, 779, E), (462, 789, E), (450, 793.5, E), (438, 791, E), (425, 781), (411, 768), (399, 752), (389, 731), (381, 709), (377, 690), (376, 672),
       (379, 655), (386, 643), (396, 632), (401, 627), (399, 621), (396, 615), (401, 611), (402, 606), (398, 590), (394, 572), (390, 555), (386, 540), (382, 527),
       (376, 524), (367, 517), (357, 512), (350, 503), (345, 491), (341, 479), (338, 467), (334, 456), (330, 443), (328, 433), (331, 424), (331, 415), (328, 405), (329, 395), (333, 388),
       (341, 384), (352, 383), (354, 378), (351, 366), (347, 353), (342, 347), (332, 340), (323, 332), (313, 327), (302, 321), (292, 314), (286, 307), (283, 300)]
GAP = [(417, 568), (427, 573), (437, 577), (446, 587), (455, 600), (463, 614), (469, 626), (471, 634), (462, 627), (452, 621), (443, 616), (437, 609), (430, 607), (421, 606), (419, 595), (416, 580)]


def khaki(rgb, z):
    """cloth beside the keyed background: the magenta's bounce light (blue >= green) back to the cloth's own hue at the same brightness"""
    f = rgb.astype(np.float32); t = np.clip((f[..., 2] - f[..., 1] + 14) / 14, 0, 1) * z; t = ndi.gaussian_filter(t, 1.0) * z
    return f * (1 - t[..., None]) + t[..., None] * f.mean(-1, keepdims=True) * np.array([1.17, 1.0, .83])


def jacket():
    """the clean jacket for a pose without the resting arm: no strip under the near sleeve, and the button at y 537 the spoon hand hides (copy of the next one)"""
    T = load(R / 'digger/layers/torso.png').astype(np.float32); T[..., 3][(np.arange(H)[:, None] >= 498) & (np.arange(H)[:, None] <= 612) & (np.arange(W)[None] >= 627)] = 0
    hd = load(R / 'digger/layers/head_idle.png'); z = np.zeros((H, W), bool); z[316:332, 500:549] = 1; z &= hd[..., 3] > 250; T[z] = hd[z]      # nape line and neck carried on under the head (a 5 deg tilt opened a gap in the line)
    y, x = np.mgrid[-14:15, -10:18]; w = np.clip(1.25 - np.maximum(np.hypot(x, y) / 9.5, 0), 0, 1) ; w = np.maximum(w, np.clip(1.3 - np.abs(y + 0) / 4, 0, 1) * np.clip((17 - x) / 4, 0, 1) * (x > 0)); w = np.clip(w * 3, 0, 1)[..., None]
    a, b = T[620 - 14:620 + 15, 524 - 10:524 + 18, :3], T[537 - 14:537 + 15, 523 - 10:523 + 18, :3]; lv = np.median(b, (0, 1)) / np.median(a, (0, 1))
    T[537 - 14:537 + 15, 523 - 10:523 + 18, :3] = b * (1 - w) + np.clip(a * lv, 0, 255) * w
    return pad(T)


def side(a, y0, y1):
    """right-hand edge (alpha 50 %) of the jacket per master row"""
    r = np.array([np.max(np.where(a[y + TOP, 560:660, 3] > 128)[0], initial=0) + 560. for y in range(y0, y1)]); return np.arange(y0, y1), ndi.gaussian_filter1d(ndi.median_filter(r, 7), 2)


def waist_cloth(T, ytop, tgt):
    """The resting forearm throws a shadow on the jacket's lower right (visible at rest, so it is in the clean jacket too): with the arm
    away that cloth comes from batch 3 push a, which was painted without it. tgt: [(y, x)] the side line it has to follow, 'own' = from the resting one into its own."""
    rgb, key = despill(np.asarray(Image.open(ORD / 'batch3/delivery/digger-glasses-push-a.png').convert('RGB')))
    C = down(clean_edge(rgb, key / 255., 1.2), key, (380, 130, 780, 730), 2.56); ys, own = side(C, 552, 728); own[:10] = own[10];      # the first rows still hold the sleeve
    _, pl = side(T, 552, 728)
    t = own + (pl[0] - own) * (1 - step(ys, 552, 606)) if tgt == 'own' else np.interp(ys, *zip(*tgt)); e = step(ys, 676, 726); t = t * (1 - e) + pl * e
    o_, t_ = np.interp(my[:, 0], ys, own), np.interp(my[:, 0], ys, t); sx = np.where(xx > 578, 578 + (xx - 578) * ((o_ - 578) / (t_ - 578))[:, None], xx)
    C = np.dstack([ndi.map_coordinates(C[..., c], [yy, sx], order=1) for c in range(4)])
    z = ((my > 562) & (my < 600) | (my > 708) & (my < 726)) & (xx > 556) & (xx < 600); g = np.median(T[z][:, :3], 0) / np.median(C[z][:, :3], 0); print('waist cloth level', g.round(3)); C[..., :3] *= g
    C[(xx > t_[:, None] + 3)] = 0
    w = step(xx, 546, 566) * (1 - step(my, 706, 726)) * step(my, *ytop)
    return mix(T, C, w)


def mix(T, C, w):
    pm = lambda a: np.dstack([a[..., :3] * a[..., 3:] / 255, a[..., 3]]); w = w[..., None]; M = pm(C) * w + pm(T) * (1 - w); return np.dstack([M[..., :3] * 255 / np.maximum(M[..., 3:], .5), M[..., 3]])


def side_ink(o, y0, y1):
    """where two paintings meet on the jacket's right side their lines are 1-2 px apart and fade: one line again, 3.4 px, on a smooth edge"""
    r = np.arange(y0 - 24, y1 + 24); e = np.array([560. + np.max(np.where(o[y + TOP, 560:660, 3] > 110)[0]) for y in r]); c = np.polyfit(r - y0, e, 5); fit = np.polyval(c, r - y0); print('side line off the fit, max px', np.abs(fit - e)[24:-24].max().round(1))
    ed = np.interp(my[:, 0], r, fit)[:, None] + 1; v = (step(my, y0 - 8, y0 + 10) * (1 - step(my, y1 - 10, y1 + 8)))[..., None] * (np.abs(xx - ed) < 12)[..., None]
    a = np.clip(ed - xx, 0, 1) * 255; ink = (np.clip(xx - (ed - 4.4), 0, 1) * (xx > ed - 8))[..., None]; q = o.copy(); inner = o[np.arange(o.shape[0])[:, None], np.minimum(xx, (ed - 5).astype(int))]
    q[..., :3] = inner[..., :3] * (1 - ink) + np.array([15., 10, 9]) * ink; q[..., 3] = a; pm = lambda t: np.dstack([t[..., :3] * t[..., 3:] / 255, t[..., 3]]); z = pm(o) * (1 - v) + pm(q) * v
    return np.dstack([z[..., :3] * 255 / np.maximum(z[..., 3:], .5), z[..., 3]])


def push_shadow(arm):
    """soft contact shadow of the pushing arm on face, neck and jacket (the light comes from the upper left): drawn under the arm, inside the figure"""
    m = arm[..., 3] / 255; sh = ndi.gaussian_filter(ndi.shift(m, (5, -3), order=1), 5.0)
    fig = np.zeros((H + TOP, W), np.float32)
    for n in ('torso', 'neck', 'head_idle'): fig = np.maximum(fig, pad(load(R / f'digger/layers/{n}.png'))[..., 3] / 255.)
    fig = np.clip(ndi.distance_transform_edt(fig > .9) / 6 - .6, 0, 1)
    out = np.zeros(arm.shape, np.float32); out[..., :3] = (24, 14, 10); out[..., 3] = 255 * .52 * sh * fig; return out


def raise_torso():
    rgb, key = despill(np.asarray(Image.open(ORD / 'batch2/delivery/digger-raise-a.png').convert('RGB'))); X0, Y0, SC = 310, -300, 1.6
    Y, X = np.mgrid[0:rgb.shape[0], 0:rgb.shape[1]]
    key = np.where((X > 644) & (X < 672) & (Y > 280) & (Y < np.interp(X, [640, 645, 650, 655, 660, 665, 672], [290, 291, 293.5, 297, 301.5, 307, 316]) - .5), 0, key)      # stray strokes on the spoon
    im = Image.fromarray(np.dstack([np.clip(rgb, 0, 255), key]).astype(np.uint8)); k = 4; big = Image.new('L', (80 * k, 60 * k), 0)
    ImageDraw.Draw(big).line([((x - 590) * k, (y - 275) * k) for x, y in ((611.5, 324), (614.5, 313), (618.5, 305.5), (623.5, 298.5), (629, 293.5), (637, 290))], fill=255, width=4 * k, joint='curve')
    w = np.asarray(big.resize((80, 60), Image.BOX)); im.paste(Image.new('RGBA', (80, 60), (14, 8, 8, 255)), (590, 275), Image.fromarray(w)); A = np.asarray(im)      # its missing ink, upper left
    rgb, key = A[..., :3], A[..., 3]; rgb = khaki(rgb, (Y > 880) & (ndi.distance_transform_edt(key > 128) < 26))
    D = down(clean_edge(rgb, key / 255., 1.2), key, (310, -300, 950, 660), SC); T = jacket()
    ys, sr = side(D, 600, 655); T = waist_cloth(T, (612, 640), [(552, sr[0]), (600, sr[0]), (640, sr[40]), (727, sr[40])])      # the raise painting ends at y 660
    z = (xx > 552) & (xx < 616) & (my > 400) & (my < 600) & (D[..., 3] > 250) & (T[..., 3] > 250); g = np.median(T[z][:, :3], 0) / np.median(D[z][:, :3], 0); print('raise level', g.round(3))
    near = step(-np.hypot(xx - 600, np.maximum(300 - my, 0)), -150, -60)[..., None]; D[..., :3] *= 1 + (g - 1) * near      # the cloth by the join takes the jacket's level
    skin = ndi.gaussian_filter(((D[..., 0] - D[..., 1] > 26) & (my < 330)).astype(np.float32), 1.5)[..., None]; D[..., :3] *= 1 - .05 * skin      # the resting hand's level
    w = step(xx, 543, 557) * (1 - step(my, 618, 644)); w = np.where((my < 330) & (xx >= 575), 1.0, np.where(my < 330, 0, w))
    o = side_ink(mix(T, D, w), 590, 676); l, n = ndi.label(o[..., 3] > 12, np.ones((3, 3))); z = ndi.sum(o[..., 3] > 12, l, range(1, n + 1)); o[l != 1 + int(np.argmax(z))] = 0      # one piece: the delivery's hair beside the sleeve goes
    return o


def no_pink(a):
    """the last trace of the magenta ground, a pink line just inside the outline: light pixels there take the hue of the nearest clean skin or cream
    and keep their own brightness; ink loses its blue"""
    e = ndi.distance_transform_edt(a[..., 3] > 8); L = lum(a); r, g, b = (a[..., c].astype(np.float32) for c in range(3)); light = (L > 80) & (a[..., 3] > 0)
    bad = (e <= 8) & light & (b > g - np.maximum(6, .28 * (r - g))); good = light & (b < g - 14) & (e > 3); iy, ix = ndi.distance_transform_edt(~good, return_indices=True)[1]
    near = np.hypot(iy - yy, ix - xx) < 14; q = np.stack([ndi.gaussian_filter(np.where(good, a[..., c], 0), 1.5) for c in range(3)], -1) / np.maximum(ndi.gaussian_filter(good.astype(np.float32), 1.5), 1e-3)[..., None]
    n = q[iy, ix]; m = bad & near; a[m, :3] = np.clip(n[m] * (L[m] / np.maximum(n[m].mean(-1), 1))[:, None], 0, 255); a[..., 2] = np.where(e <= 8, np.minimum(a[..., 2], a[..., 1] + 1), a[..., 2]); print('pink taken off', int(m.sum())); return a


def cheer():
    """bruiser: chest, neck and both arms from the delivery itself (the hole-fitted copy cuts the lead arm's underside straight at the hole's edge);
    the neck slot is off with it. From the waist down it is the resting vest."""
    A, _ = back('bruiser-raise-a', TOP, src=ORD / 'batch2/delivery/bruiser-raise-a.png'); return on_neck(A.astype(np.float32))


def thump(which, cand):
    """bruiser, big win (12-23): chest, neck and both arms from batch 7 (order7_inputs.py), one fist on the chest: which = near | lead"""
    D = ORD / 'batch7'; P = json.load(open(D / 'pose.json'))[f'bruiser-thump-{which}']; X0, Y0, X1, Y1 = P['crop']
    inp, dl = (np.asarray(Image.open(D / q).convert('RGB')) for q in (f'inputs/bruiser-thump-{which}-input.png', f'delivery/bruiser-thump-{which}-{cand}.png')); assert dl.shape == inp.shape
    bg = lambda a: (a[..., 0] > 180) & (a[..., 2] > 180) & (a[..., 1] < 110); gr = (inp[..., 1] > 200) & (inp[..., 0] < 80) & (inp[..., 2] < 80)
    fig = ndi.binary_erosion(~bg(inp) & ~bg(dl) & ~gr, iterations=6); off = np.median(inp[fig].astype(np.float32) - dl[fig], 0); print('thump', which, 'colour offset', off.round(1))
    rgb, key = despill(np.where(bg(dl)[..., None], dl, np.clip(dl + off, 0, 255)).astype(np.uint8)); return on_neck(down(rgb, key, (X0, Y0, X1, Y1), P['scale']), True)


def dig(which, cand):
    """digger, entering free games (12-23): the clean jacket (torso_push) with the near arm, spoon and the cloth round them from batch 7: which = up | mid | down"""
    D = ORD / 'batch7'; P = json.load(open(D / 'pose.json'))[f'digger-dig-{which}']; X0, Y0, X1, Y1 = P['crop']; T = np.asarray(Image.open(R / 'digger/poses/torso_push.png').convert('RGBA')).astype(np.float32)
    inp, dl = (np.asarray(Image.open(D / q).convert('RGB')) for q in (f'inputs/digger-dig-{which}-input.png', f'delivery/digger-dig-{which}-{cand}.png')); assert dl.shape == inp.shape
    bg = lambda a: (a[..., 0] > 180) & (a[..., 2] > 180) & (a[..., 1] < 110); gr = (inp[..., 1] > 200) & (inp[..., 0] < 80) & (inp[..., 2] < 80)
    Y, X = np.mgrid[0:inp.shape[0], 0:inp.shape[1]]; cloth = ndi.binary_erosion(~bg(inp) & ~bg(dl) & ~gr, iterations=6) & (Y > 360) & (Y < 1370) & (X > 250); off = np.median(inp[cloth].astype(np.float32) - dl[cloth], 0); print('dig', which, 'colour offset', off.round(1))
    rgb, key = despill(np.where(bg(dl)[..., None], dl, np.clip(dl + off, 0, 255)).astype(np.uint8)); rgb = khaki(rgb, (ndi.distance_transform_edt(key > 128) < 12) & (rgb[..., 0].astype(int) - rgb[..., 1] < 40))
    A = down(clean_edge(rgb, key / 255., 1.2), key, (X0, Y0, X1, Y1), P['scale']); g = down(np.zeros_like(inp), gr * 255., (X0, Y0, X1, Y1), P['scale'])[..., 3] > 127; g |= ndi.binary_dilation(g, iterations=30) & (T[..., 3] < 8) & (xx > 600)      # the painted elbow may go past the hole, over the empty ground
    bx, by = P['bowl']; g |= (np.abs(xx - bx + 4) < 62) & (np.abs(my - by) < 78)                      # and the bowl a little beside its place
    w = step(ndi.distance_transform_edt(g), 0, 7); w = np.where(ndi.binary_dilation(T[..., 3] < 128, iterations=4) & g, 1, w)      # soft on the cloth, whole where the jacket's edge or the ground is
    yl = dict(up=600, mid=650, down=700)[which]; w = np.maximum(w, step(xx, 590, 602) * step(my, 440, 450) * (1 - step(my, yl, yl + 34)))      # the jacket's side line changes painter below the arm, slowly
    w = np.where(my >= 822, np.where(T[..., 3] > 0, np.minimum(w, 1 - step(my, 822, 828)), 0), w)      # hem and trousers stay their own layers
    o = mix(T, A, w); l, n = ndi.label(o[..., 3] > 12, np.ones((3, 3))); z = ndi.sum(o[..., 3] > 12, l, range(1, n + 1)); o[l != 1 + int(np.argmax(z))] = 0; return o


OWN = {'out': 415, 'mid': 415}      # rig x of the far armhole
SEEDS = {      # px of the delivery (c): strokes inside the hand and what it holds | strokes on the cloth around it
    'out': ([[(320, 388), (415, 415), (520, 470)], [(288, 433), (405, 444)], [(293, 479), (405, 488)], [(326, 531), (415, 517), (520, 520), (640, 560)], [(439, 339), (484, 392), (470, 430)]],
            [[(518, 341), (552, 420), (572, 434), (640, 440)], [(445, 388), (449, 392)], [(364, 507), (372, 505)], [(381, 557), (454, 561), (493, 560)], [(591, 612), (640, 640)]]),
    'mid': ([[(530, 262), (555, 285), (617, 339), (654, 385), (727, 445), (847, 551)], [(650, 430), (700, 470)]],
            [[(568, 206), (621, 259), (714, 286), (800, 380)], [(435, 366), (462, 312), (520, 380), (568, 419), (621, 472), (700, 560)]])}


def own(dl, key, which):
    """the hand and what it holds, to the outside of its ink line: grown from inside until the line stops it (its cloth-coloured lights and the cloth's reddish ones cannot be told apart by colour)"""
    from skimage.segmentation import watershed
    from skimage.draw import line
    lum = ndi.gaussian_filter(dl.astype(np.float32) @ np.array([.299, .587, .114], np.float32), 1.0); lum[key < 40] = 255; mk = np.zeros(lum.shape, np.int32); mk[ndi.binary_erosion(key < 20, iterations=2)] = 2
    for v, strokes in zip((1, 2), SEEDS[which]):
        for q in strokes:
            for (xa, ya), (xb, yb) in zip(q, q[1:]): mk[line(ya, xa, yb, xb)] = v
    m = watershed(255 - lum, mk) == 1; m = ndi.binary_fill_holes(ndi.binary_opening(m, iterations=2)); d = ndi.binary_dilation(m, iterations=5) & (m | (lum < 70) | (key < 200))
    y, x = np.mgrid[-5:6, -5:6]; return ndi.gaussian_filter((m | ndi.binary_opening(d, x * x + y * y <= 25)).astype(np.float32), 1.0)      # stubs of the sleeve's own line, where it ran into this one, rounded off


def throw(which, cand):
    """digger, line win (12-23, batch 8): the swinging near arm over the clean jacket (torso_push) and the akimbo arm, a slot of its own above the head: which = back | mid | out.
    Only what was painted in the hole, soft where it carries on the cloth under it, whole over the bare ground. Until the drawing is delivered the pose guide stands in (never installed)."""
    D = ORD / 'batch8'; item = f'digger-throw-{which}'; P = json.load(open(D / 'pose.json'))[item]; X0, Y0, X1, Y1 = P['crop']; f = D / f'delivery/{item}-{cand}.png'; mark = R / f'digger/poses/arm_throw_{which}.standin'
    inp, dl = (np.asarray(Image.open(q).convert('RGB')) for q in (D / f'inputs/{item}-input.png', f if f.exists() else D / f'inputs/{item}-guide.png')); assert dl.shape == inp.shape
    if f.exists(): mark.unlink(missing_ok=True)
    else: mark.write_text('pose guide, not a drawing'); print('STAND-IN', item)
    bg = lambda a: (a[..., 0] > 180) & (a[..., 2] > 180) & (a[..., 1] < 110); gr = (inp[..., 1] > 200) & (inp[..., 0] < 80) & (inp[..., 2] < 80)
    if which == 'back' and cand == 'b':      # a stub like a sixth finger under the thumb
        from PIL import ImageDraw
        q = Image.fromarray(dl); ImageDraw.Draw(q).polygon([(1160, 281), (1177, 279), (1179, 284), (1175, 291), (1172, 303), (1174, 309), (1158, 311)], fill=(255, 0, 255)); dl = np.asarray(q)
    cloth = ndi.binary_erosion(~bg(inp) & ~bg(dl) & ~gr, iterations=6) & ndi.binary_dilation(gr, iterations=90); off = np.median(inp[cloth].astype(np.float32) - dl[cloth], 0); print('throw', which, 'colour offset', off.round(1))
    rgb, key = despill(np.where(bg(dl)[..., None], dl, np.clip(dl + off, 0, 255)).astype(np.uint8)); rgb = khaki(rgb, (ndi.distance_transform_edt(key > 128) < 12) & (rgb[..., 0].astype(int) - rgb[..., 1] < 40))
    A = down(clean_edge(rgb, key / 255., 1.2), key, (X0, Y0, X1, Y1), P['scale']); g = down(np.zeros_like(inp), gr * 255., (X0, Y0, X1, Y1), P['scale'])[..., 3] > 127
    under = np.asarray(Image.open(R / 'digger/poses/torso_push.png').convert('RGBA'))[..., 3] > 127
    for n in ('arm_l_upper', 'arm_l_lower', 'hand_l_hip', 'neck'): under |= pad(load(R / f'digger/layers/{n}.png'))[..., 3] > 127
    w = step(ndi.distance_transform_edt(g), 0, 7); w = np.where(ndi.binary_dilation(~under, iterations=4) & g, 1, w)
    rim = (rgb[..., 0].astype(int) - rgb[..., 1] > 34) & (rgb[..., 2] > rgb[..., 1] * .88) & ndi.binary_dilation(key < 60, iterations=9); rgb = rgb.copy(); rr = rgb[..., 0].astype(np.float32); rgb[rim] = np.stack([rr, rr * .68, rr * .47], -1)[rim].astype(np.uint8)      # magenta left on the skin's rim
    A = down(clean_edge(rgb, key / 255., 1.2), key, (X0, Y0, X1, Y1), P['scale'])
    if which in OWN:      # past the jacket's armhole what is under it is the far sleeve, which moves on its own: there only the hand itself (and the spoon), to its own ink line, also where it was painted past the hole
        x0 = OWN[which]; full = down(clean_edge(rgb, key / 255., 1.2), key, (X0, Y0, X1, Y1), P['scale']); h = down(np.zeros_like(inp), 255. * own(dl, key, which), (X0, Y0, X1, Y1), P['scale'])[..., 3] / 255
        r = step(np.arange(w.shape[1]), x0 - 8, x0 + 8)[None]; w = w * r + h * (1 - r); A = full
    A[..., 3] *= w; A[A[..., 3] < 6] = 0
    l, n = ndi.label(A[..., 3] > 12, np.ones((3, 3))); z = ndi.sum(A[..., 3] > 12, l, range(1, n + 1)); A[l != 1 + int(np.argmax(z))] = 0; return A


def on_neck(A, up=False):
    D = R / 'bruiser/layers'
    T = pad(load(D / 'torso.png')).astype(np.float32); hd = pad(load(D / 'head.png'))[..., 3]; e = ndi.distance_transform_edt(hd > 128)
    # behind the head: 14 px of the neck and vest carried on under the jaw and the ear (the head may nod), nothing behind the skull
    out = (hd < 8) & (A[..., 3] > 250); out[(my < 185) & ((my < 166) | (xx > 425))] = 0; iy, ix = ndi.distance_transform_edt(~out, return_indices=True)[1]; dd = np.hypot(iy - yy, ix - xx)
    u = (hd > 128) & (e > 1.5) & (dd < 14) & (my > np.where(xx < 440, 168, 185)) & (xx > 398) & (xx < 528); B = A[iy, ix]; B[..., :3] = np.stack([ndi.gaussian_filter(np.where(u | out, B[..., c], 0), 1.2) / np.maximum(ndi.gaussian_filter((u | out).astype(np.float32), 1.2), 1e-3) for c in range(3)], -1)
    A[u] = B[u]; A[(hd > 128) & (e > 1.5) & ~u] = 0
    A[(ndi.distance_transform_edt(hd <= 128) <= 5) & (my < 266) & ~((my > 183) & (xx < 545) | (my > 166) & (xx < 425))] = 0                              # the skull's and face's own outline stays with the head
    A[(xx > 527) & (xx < 562) & (my > 200) & ((my < 269) | (my < 271) & (xx > 532))] = 0      # beard hairs under the chin; the strap's ink starts below (the head tilts up 1-2 deg)
    if up:      # the chin lifts 3 deg: the ink of the strap's front edge runs on up under the beard, neck behind it (both hidden at rest)
        p, q_ = np.array([510., 257.2]), np.array([527., 272]); d = q_ - p; t = np.clip(((xx - p[0]) * d[0] + (my - p[1]) * d[1]) / (d @ d), 0, 1); r = np.hypot(xx - p[0] - t * d[0], my - p[1] - t * d[1])
        hid = (hd > 8) & (xx > 511) & (xx < 545) & (my > 240) & (my < 274); A[hid & (my < 271.5 + (xx - 529) * .868)] = 0; k_ = np.clip(2.3 - r, 0, 1) * hid      # nothing in front of that line
        A[..., :3] = A[..., :3] * (1 - k_[..., None]) + np.array([12., 8, 7]) * k_[..., None]; A[..., 3] = np.maximum(A[..., 3], 255 * k_)
    w = 1 - step(my, 598, 622); w[(my > 598) & (T[..., 3] < 250)] = 0
    return mix(T, A, w)


def half():
    """bruiser: torso_cheer with everything outside the undershirt's binding (arms, armpits, bare sides) and the binding itself from the half-raised
    delivery (batch 6 a, order6_inputs.py: the same chest, same place). The two drawings of the vest meet in plain ribbing, 10-24 px inside the binding."""
    D = ORD / 'batch6'; P = json.load(open(D / 'pose.json')); X0, Y0, X1, Y1 = P['crop']; T = np.asarray(Image.open(R / 'bruiser/poses/torso_cheer.png').convert('RGBA')).astype(np.float32)
    inp = np.asarray(Image.open(D / 'inputs/bruiser-half-raise-input.png').convert('RGB')); dl = np.asarray(Image.open(D / f"delivery/bruiser-half-raise-{os.environ.get('HALF_RAISE', 'a')}.png").convert('RGB')); assert dl.shape == inp.shape
    bg = lambda a: (a[..., 0] > 180) & (a[..., 2] > 180) & (a[..., 1] < 110); gr = (inp[..., 1] > 200) & (inp[..., 0] < 80) & (inp[..., 2] < 80)
    fig = ndi.binary_erosion(~bg(inp) & ~bg(dl) & ~gr, iterations=6); off = np.median(inp[fig].astype(np.float32) - dl[fig], 0); print('half: colour offset', off.round(1))      # the delivery's own vest, face and neck against the input's
    rgb, key = despill(np.where(bg(dl)[..., None], dl, np.clip(dl + off, 0, 255)).astype(np.uint8)); pm = np.dstack([rgb * (key[..., None] / 255.), key]).astype(np.float32)
    sm = np.stack([np.asarray(Image.fromarray(pm[..., c]).resize((X1 - X0, Y1 - Y0), Image.LANCZOS)) for c in range(4)], -1); A = np.zeros((H + TOP, W, 4), np.float32); A[Y0 + TOP:Y1 + TOP] = sm[:, -X0:W - X0]
    A[..., 3] = A[..., 3].clip(0, 255); A[..., :3] = (A[..., :3] * 255 / np.maximum(A[..., 3:], .5)).clip(0, 255)
    ra = lambda pts: raster(np.array(pts, float) + (0, TOP), T.shape[:2]) > .5
    neck = ra([(364, 247), (381, 247), (393, 236), (412, 190), (412, 150), (600, 150), (600, 236), (566, 258), (557, 283), (470, 400)])
    side = (ra(P['near_edge'] + [(0, 470), (0, -TOP), (364, -TOP)]) | ra(P['lead_edge'] + [(W - 1, 480), (W - 1, -TOP), (557, -TOP)])) & ~neck      # outside the binding
    hd = pad(load(R / 'bruiser/layers/head.png'))[..., 3]; dh = ndi.distance_transform_edt(hd <= 128)
    w = 1 - step(ndi.distance_transform_edt(~side), 10, 24); w = np.where(side, 1, w * step(dh, 6, 14)); A[(dh <= 6) & (my < 275)] = 0      # the head brings its own outline
    return mix(T, A, w)


def peek_faces():
    """digger, glasses slipped down (12-23): the resting head with the eye band of batch 2's faces without glasses (same place to the pixel), eyes open and shut;
    head_idle itself keeps traces of the wire and of the far rim under the frame. Master canvas, like the layers."""
    h = load(R / 'digger/layers/head_idle.png').astype(np.float32); y, x = yy[:H], xx[:H]
    im = Image.new('L', (W, H), 0); ImageDraw.Draw(im).polygon([(400, 219), (433, 217), (450, 222), (490, 217), (506, 226), (512, 238), (548, 238), (548, 256), (520, 258), (508, 270), (492, 280), (462, 276), (450, 268), (440, 272), (400, 274)], fill=255)
    w = ndi.gaussian_filter(np.asarray(im).astype(np.float32) / 255, 2.2); w = np.where(x < 445, np.asarray(im) / 255 * step(y, 214, 222) * (1 - step(y, 266, 274)), w)
    low = H - 1 - np.argmax(h[::-1, :, 3] > 40, 0)[None]; fade = np.where((y > 308), 1 - (1 - step(low - y, 0, np.where(x < 526, 13, np.maximum(13 - (x - 526) * .7, 4)))) * step(x, 474, 484) * (x < 548), 1)      # the neck's lower edge fades out: the head sinks 9 px and its neck lies on the jacket's (which starts only 7 px higher:
    u = load(R / 'digger/layers/neck.png').astype(np.float32); z = (x >= 476) & (x < 548) & (y > 308) & (h[..., 3] > 0); u[z] = h[z]; save('digger', 'neck_peek', u)      # .. the same neck, not faded, goes behind the jacket)
    for name, src in (('head_peek', 'digger-face-b'), ('head_peek_shut', 'digger-blink-b')):
        a, _ = back(src, src=ORD / f'batch2/delivery/{src}.png'); a = a.astype(np.float32); z = (h[..., 3] > 250) & (a[..., 3] > 250) & (x > 440) & (x < 500) & ((y > 275) & (y < 292) | (y > 190) & (y < 208))
        a[..., :3] *= np.median(h[z][:, :3], 0) / np.median(a[z][:, :3], 0); a[..., 2] = np.where(ndi.distance_transform_edt(a[..., 3] > 128) < 5, np.minimum(a[..., 2], a[..., 1] + 2), a[..., 2])
        o = mix(h, a, w); o[..., 3] *= fade; save('digger', name, o)


def low_glasses():
    """the same thin round frame drawn clean (centre lines read off the master, 2.3 px wire with a lit upper edge), for the moments it is off its resting place:
    the resting layer is cut from the master and carries skin, brow and eye pixels beside the wire"""
    k = 8; X0, Y0, X1, Y1 = 410, 220, 550, 275; big = lambda: Image.new('L', ((X1 - X0) * k, (Y1 - Y0) * k), 0); q = lambda pts, d=0: [((a - X0 + .5) * k, (b + d - Y0 + .5) * k) for a, b in pts]
    near = [(478.3 + 14.4 * math.cos(t), 247.2 + 14.4 * math.sin(t)) for t in np.linspace(0, 2 * math.pi, 90)]; far = [(436.6 + 12.4 * math.cos(t), 249.6 + 14.8 * math.sin(t)) for t in np.linspace(0, 2 * math.pi, 90)]
    s_ = np.linspace(0, 1, 20); bridge = [(448.6 + 16.2 * u, 246.2 - 5.4 * math.sin(math.pi * u) - 1.2 * u) for u in s_]; temple = [(492.4 + 49.6 * u, 243.4 + 3.4 * u) for u in s_]; stub = [(421.5, 248.2), (425, 248.4)]
    def wire(d, g):
        m = big(); D = ImageDraw.Draw(m)
        for pts, wd in ((far, 1.9), (near, 2.3), (bridge, 2.2), (temple, 2.3), (stub, 3.4)): D.line(q(pts, d), fill=255, width=round((wd + g) * k), joint='curve')
        for (cx, cy), r in (((467.6, 251.5), 1.7), ((493.4, 243.5), 1.8), ((422, 248.2), 1.9)): D.ellipse([*q([(cx - r - g / 2, cy + d - r - g / 2)])[0], *q([(cx + r + g / 2, cy + d + r + g / 2)])[0]], fill=255)
        return np.asarray(m.resize((X1 - X0, Y1 - Y0), Image.BOX)).astype(np.float32) / 255
    ink, lit, shade = wire(0, 0), wire(-.55, -1.5), ndi.gaussian_filter(wire(2.2, 0), .9) * .34; x = np.arange(X0, X1)[None]; shade = shade * step(x, 446, 452)      # its shadow only where there is face under it
    c = np.array([38., 24, 20]) * (1 - .55 * lit[..., None]) + np.array([150., 122, 100]) * .55 * lit[..., None]; a = ink + shade * (1 - ink); o = np.zeros((H, W, 4), np.float32)
    o[Y0:Y1, X0:X1] = np.dstack([(c * ink[..., None] + np.array([70., 34, 18]) * (shade * (1 - ink))[..., None]) / np.maximum(a[..., None], 1e-4), a * 255]); save('digger', 'glasses_low', o)


def push_arm():
    rgb, key = despill(np.asarray(Image.open(ORD / 'batch3/delivery/digger-glasses-push-a.png').convert('RGB')))
    L = ndi.gaussian_filter(lum(rgb), .8); m = raster(trace(L, ARM), L.shape); g = raster(np.array(GAP, float), L.shape)
    m = m * (1 - g); al = m * key; rgb = clean_edge(rgb, al / 255, 2.0)
    Y, X = np.mgrid[0:L.shape[0], 0:L.shape[1]]; rgb = khaki(rgb, (X > 560) & (ndi.distance_transform_edt(al > 128) < 40))
    return down(rgb, al, (380, 130, 780, 730), 2.56)


THROW = {'back': 'b', 'mid': 'c', 'out': 'c'}
DIG, THUMP = {'up': 'b', 'mid': 'c', 'down': 'a'}, {'near': 'b', 'mid': 'c', 'lead': 'c'}      # chosen candidates


if __name__ == '__main__':
    want = sys.argv[1:] or ['push', 'raise', 'peek', 'cheer', 'half', 'thump', 'dig', 'throw']
    if 'peek' in want: peek_faces(); low_glasses()
    if 'push' in want:
        a = push_arm(); save('digger', 'arm_push', a); save('digger', 'shadow_push', push_shadow(a)); save('digger', 'torso_push', waist_cloth(jacket(), (552, 566), 'own'))
    if 'cheer' in want: save('bruiser', 'torso_cheer', no_pink(cheer()))
    if 'dig' in want:
        for w_, c_ in DIG.items(): save('digger', f'torso_dig_{w_}', dig(w_, c_))
    if 'throw' in want:
        for w_, c_ in THROW.items(): save('digger', f'arm_throw_{w_}', throw(w_, c_))
    if 'thump' in want: 
        for w_, c_ in THUMP.items(): save('bruiser', f'torso_thump_{w_}', no_pink(thump(w_, c_)))
    if 'half' in want: save('bruiser', 'torso_half', no_pink(half()))
    if 'raise' in want: save('digger', 'torso_raise', raise_torso())
