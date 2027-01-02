"""Pieces -> skeleton: bones, weighted meshes, foot IK, cloth physics, one atlas page (Spine 4.2).

    python design/cast_v2/build_rig.py mg|fg      -> design/source/saucer/cast_v2/<cast>/{rig.json, monkey.png, monkey.atlas}

rig.json is the skeleton without acting; act_<cast>.mjs adds the clips and writes static/. Everything below is given in
pixels of the drawing (cast/<cast>.png), the way the pieces were cut.
"""
import importlib.util
import json
import math
import sys
from pathlib import Path

import cv2
import numpy as np
from PIL import Image
from scipy.spatial import Delaunay

HERE = Path(__file__).resolve().parent
SRC = HERE.parent / 'source/saucer/cast_v2'
cast = sys.argv[1]
MG = cast == 'mg'
DENS = 1.5  # texture pixels per skeleton unit
K = 0.538860103626943 if MG else 0.5289928789420142
OX, OY = (K * -18 - 260, 862) if MG else (-260, 847)
P = SRC / cast / 'pieces'


def sk(p):
    return np.array([K * p[0] + OX, OY - K * p[1]])


def smooth(u):
    u = np.clip(u, 0, 1)
    return u * u * (3 - 2 * u)


def ramp(v, a, b):
    return smooth((v - a) / (b - a))


def cross(a, b):
    return a[0] * b[1] - a[1] * b[0]


def proj(V, a, b):
    a, b = np.array(a, float), np.array(b, float)
    d = (b - a) / np.linalg.norm(b - a)
    return (V - a) @ d


def bend(V, a, b, c, spread):
    """0 on the a-b side of the joint b, 1 on the b-c side: across the joint's bisector"""
    a, b, c = (np.array(q, float) for q in (a, b, c))
    n = (b - a) / np.linalg.norm(b - a) + (c - b) / np.linalg.norm(c - b)
    n /= np.linalg.norm(n)
    return smooth(((V - b) @ n + spread) / (2 * spread))


def chain(V, pts):
    """shares of the chain's bones (hat functions between the segments' middles) + how far along and how far off"""
    pts = np.array(pts, float)
    seg = np.diff(pts, axis=0)
    L = np.linalg.norm(seg, axis=1)
    best = np.full(len(V), np.inf)
    s = np.zeros(len(V))
    for i in range(len(seg)):
        u = np.clip((V - pts[i]) @ seg[i] / L[i] ** 2, 0, 1)
        if i == 0:
            u = np.minimum((V - pts[i]) @ seg[i] / L[i] ** 2, 1)
        q = pts[i] + np.clip(u, 0, 1)[:, None] * seg[i]
        d = np.linalg.norm(V - q, axis=1)
        m = d < best
        best = np.where(m, d, best)
        s = np.where(m, i + u, s)
    c = s - .5
    W = np.zeros((len(V), len(seg)))
    i0 = np.clip(np.floor(c).astype(int), 0, len(seg) - 1)
    i1 = np.minimum(i0 + 1, len(seg) - 1)
    f = smooth(np.clip(c - i0, 0, 1))
    f = np.where(c < 0, 0, f)
    np.add.at(W, (np.arange(len(V)), i0), 1 - f)
    np.add.at(W, (np.arange(len(V)), i1), f)
    return W, s, best


# ── bones: name, parent, joint, tip ──────────────────────────────────────────
if MG:
    shR, elR, wrR = (646, 652), (712, 760), (757, 884)
    shL, elL, wrL = (272, 656), (262, 778), (204, 868)
    hipL, knL, anL = (365, 930), (300, 1160), (305, 1340)
    hipR, knR, anR = (520, 930), (616, 1156), (655, 1340)
    toeL, heelL, toeR, heelR = (110, 1545), (352, 1530), (840, 1590), (640, 1560)
    TAIL = [(575, 965), (625, 1085), (690, 1200), (790, 1282), (900, 1268), (962, 1180), (930, 1095), (862, 1090)]
    CAPE = [[(655, 578), (745, 628), (850, 705), (955, 762)], [(630, 610), (706, 690), (784, 762), (846, 800)], [(590, 630), (626, 740), (680, 862)]]
    ANT = [(410, 152), (398, 121), (380, 88), (340, 32)]
    waist, mid, collar = (440, 884), (440, 762), (470, 590)
    faceC, faceR = (495, 372), (96, 86)
else:
    shR, elR, wrR = (612, 656), (690, 814), (736, 962)
    shL, elL, wrL = (344, 676), (290, 814), (188, 886)
    hipL, knL, anL = (410, 960), (366, 1185), (372, 1395)
    hipR, knR, anR = (560, 960), (612, 1195), (684, 1412)
    toeL, heelL, toeR, heelR = (145, 1535), (430, 1520), (870, 1570), (640, 1560)
    TAIL = [(590, 990), (655, 1095), (745, 1160), (850, 1160), (935, 1070), (955, 960), (890, 895), (835, 942)]
    ANT = [(486, 146), (478, 117), (464, 86), (438, 27)]
    BAG = [(846, 300), (872, 450), (905, 610), (946, 800)]
    waist, mid, collar = (468, 888), (462, 764), (452, 640)
    faceC, faceR = (385, 440), (118, 112)
SIDE = dict(L=(shL, elL, wrL), R=(shR, elR, wrR))
handTip = dict(L=(110, 900) if MG else (92, 1060), R=(768, 1090) if MG else (742, 1100))

BONES = [
    ('move', 'root', None, None),
    ('hip', 'move', (443, 912) if MG else (470, 930), None),
    ('belly', 'hip', waist, None), ('chest', 'belly', mid, None), ('breath', 'chest', (450, 700) if MG else (450, 740), None),
]
if MG:
    BONES += [('helmet', 'chest', (480, 540), None), ('head', 'helmet', (474, 505), None), ('face', 'head', faceC, None)]
else:
    BONES += [('neck', 'chest', (456, 648), None), ('head', 'neck', (456, 552), None), ('face', 'head', faceC, None), ('pot', 'head', (440, 318), None)]
BONES += [('pupL', 'face', (441, 356) if MG else (314, 400), None), ('pupR', 'face', (525, 328) if MG else (410, 402), None)]
for s in 'RL':
    a, b, c = SIDE[s]
    BONES += [('sh' + s, 'chest', a, None), ('upper' + s, 'sh' + s, a, b), ('fore' + s, 'upper' + s, b, c), ('hand' + s, 'fore' + s, c, handTip[s])]
    if not MG:
        BONES += [('cuff' + s, 'upper' + s, b, c)]
for s, h, k, a, t in (('L', hipL, knL, anL, toeL), ('R', hipR, knR, anR, toeR)):
    BONES += [('foot' + s, 'move', a, None), ('thigh' + s, 'hip', h, k), ('shin' + s, 'thigh' + s, k, a)]


def add_chain(name, parent, pts):
    for i in range(len(pts) - 1):
        BONES.append((f'{name}{i + 1}', parent if i == 0 else f'{name}{i}', pts[i], pts[i + 1]))


add_chain('tail', 'hip', TAIL)
add_chain('ant', 'helmet' if MG else 'pot', ANT)
if MG:
    for i, c in enumerate(CAPE):
        add_chain('cape' + 'abc'[i], 'chest', c)
    BONES += [('aerial', 'handL', (97, 800), (48, 712)), ('signalL', 'aerial', (48, 712), None), ('lightL', 'handL', (135, 839), None)]
else:
    BONES += [('pack', 'chest', (600, 650), None), ('pole', 'pack', (668, 640), (728, 492)), ('hoop', 'pole', (731, 488), (830, 225))]
    add_chain('bag', 'hoop', BAG)
    BONES += [('lightL', 'handL', (85, 1062), None), ('signalA', 'ant3', (438, 27), None)]

# ── the weights of each piece ────────────────────────────────────────────────


def torso_w(V):
    y = V[:, 1]
    c = 1 - ramp(y, mid[1] - 60, mid[1] + 95)
    h = ramp(y, waist[1] - 14, waist[1] + 30) * .5
    b = np.exp(-(((V[:, 0] - (450 if MG else 445)) / 105) ** 2 + ((y - (700 if MG else 745)) / 80) ** 2) ** 2)
    return {'breath': c * b, 'chest': c * (1 - b), 'belly': (1 - c) * (1 - h), 'hip': (1 - c) * h}


def face_w(V):
    d = np.hypot((V[:, 0] - faceC[0]) / faceR[0], (V[:, 1] - faceC[1]) / faceR[1])
    f = 1 - ramp(d, .8, 1.5)
    return {'face': f, 'head': 1 - f}


def arm_w(s):
    a, b, c = SIDE[s]

    def f(V):
        w = bend(V, a, b, c, 32 if s == 'R' else 27)
        return {'upper' + s: 1 - w, 'fore' + s: w}
    return f


def trousers_w(V):
    cx, cy = (443, 990) if MG else (480, 1036)
    left = np.where(V[:, 1] < cy - 10, ramp(-(V[:, 0] - cx), -34, 34), (V[:, 0] < cx) * 1.)
    out = {}
    hipw = np.zeros(len(V))
    for s, h, k, a, share in (('L', hipL, knL, anL, left), ('R', hipR, knR, anR, 1 - left)):
        d = proj(V, h, k)
        th = ramp(d, -62, 78)
        sh = bend(V, h, k, a, 52)
        hipw += share * (1 - th)
        out['thigh' + s] = share * th * (1 - sh)
        out['shin' + s] = share * th * sh
    out['hip'] = hipw
    return out


def tail_w(V):
    W, s, _ = chain(V, TAIL)
    h = 1 - ramp(s, -.1, .5)
    o = {f'tail{i + 1}': W[:, i] * (1 - h) for i in range(W.shape[1])}
    o['hip'] = h
    return o


def cape_w(V):
    parts = [chain(V, c) for c in CAPE]
    near = np.array([1 / (d + 14) ** 3 for _, _, d in parts])
    near /= near.sum(0)
    o = {}
    hold = np.zeros(len(V))
    for (W, s, _), n, l in zip(parts, near, 'abc'):
        h = 1 - ramp(s, -.05, .55)
        hold += n * h
        for i in range(W.shape[1]):
            o[f'cape{l}{i + 1}'] = n * W[:, i] * (1 - h)
    # against his back it stays with him
    back = 1 - ramp(V[:, 0], 540, 640)
    for k in o:
        o[k] = o[k] * (1 - back)
    o['chest'] = hold * (1 - back) + back
    return o


def ant_w(V):
    W, _, _ = chain(V, ANT)
    base = 1 - ramp(chain(V, ANT)[1], -.15, .25)
    o = {f'ant{i + 1}': W[:, i] * (1 - base) for i in range(3)}
    o['helmet' if MG else 'pot'] = base
    return o


def rigid(b):
    return lambda V: {b: np.ones(len(V))}


def flaps_w(V):
    l, r = 1 - ramp(V[:, 0], 285, 352), ramp(V[:, 0], 560, 660)
    e = ramp(V[:, 0], 655, 730)
    return {'chest': 1 - .55 * l - .5 * r * (1 - e) - .55 * e, 'shL': .55 * l, 'shR': .5 * r * (1 - e), 'capea1': .55 * e}


def fur_arm_w(s):
    a, b, c = SIDE[s]

    def f(V):
        w = bend(V, b, c, handTip[s], 34)
        if s == 'L':  # the torch, its butt too, is in the fist
            m = np.zeros((1700, 1000), np.uint8)
            cv2.fillPoly(m, [np.array([(222, 888), (320, 880), (320, 980), (200, 1220), (0, 1220), (0, 960), (120, 930), (205, 905)])], 1)
            m = cv2.GaussianBlur(m.astype(np.float32), (0, 0), 7)
            xi, yi = np.clip(V[:, 0], 0, 999).astype(int), np.clip(V[:, 1], 0, 1699).astype(int)
            w = np.maximum(w, m[yi, xi])
        return {'fore' + s: 1 - w, 'hand' + s: w}
    return f


def neck_w(V):
    u = ramp(-V[:, 1], -625, -545)
    return {'chest': 1 - u, 'neck': u}


def boot_w(s):
    y0, y1 = ((1300, 1425) if s == 'L' else (1310, 1440)) if MG else ((1350, 1450) if s == 'L' else (1370, 1475))

    def f(V):
        w = ramp(V[:, 1], y0, y1)
        return {'shin' + s: 1 - w, 'foot' + s: w}
    return f


def pack_w(V):
    W, s, d = chain(V, BAG)
    x, y = V[:, 0], V[:, 1]
    # the cloth hangs off the ring's right-hand side
    ring = np.hypot((x - 785) / 62, (y - 355) / 132)
    a = math.radians(24)
    u, v = (x - 786) * math.cos(a) + (y - 355) * math.sin(a), -(x - 786) * math.sin(a) + (y - 355) * math.cos(a)
    out = np.hypot(u / 56, v / 140)
    inbag = (x > 752) & (y > 230)
    free = np.where(inbag, ramp(out, 1.05, 2.0), 0)
    o = {f'bag{i + 1}': W[:, i] * free for i in range(3)}
    hoop = ramp(-y, -540, -478) * (1 - free)
    hoop = np.where(inbag, 1 - free, hoop)
    pole = (1 - free - hoop) * ramp(proj(V, (650, 700), (735, 480)), 20, 90)
    o.update(hoop=hoop, pole=pole, pack=1 - free - hoop - pole)
    return o


R0 = lambda s: SIDE[s]
if MG:
    PIECES = [  # slot, spacing, weights
        ('tail', 30, tail_w), ('cape', 34, cape_w), ('trousers', 34, trousers_w), ('bootL', 34, boot_w('L')), ('bootR', 34, boot_w('R')),
        ('torso', 34, torso_w), ('dome', 90, rigid('helmet')), ('white', 40, rigid('face')), ('pupilL', 30, rigid('pupL')), ('pupilR', 30, rigid('pupR')),
        ('head', 24, face_w), ('mouth', 24, face_w), ('eyes', 24, face_w), ('glass', 60, rigid('helmet')), ('antenna', 22, ant_w), ('collar', 60, rigid('chest')),
        ('upperR', 20, arm_w('R')), ('upperL', 18, arm_w('L')), ('capeCollar', 26, flaps_w),
        ('handR', 50, rigid('handR')), ('foreR', 20, arm_w('R')),
        ('aerial', 40, rigid('aerial')), ('handL', 60, rigid('handL')), ('lightL', 0, None), ('foreL', 18, arm_w('L')), ('signalL', 0, None),
    ]
    FILE = {'aerial': 'aerialL'}
else:
    PIECES = [
        ('tail', 30, tail_w), ('pack', 30, pack_w), ('neck', 26, neck_w), ('potBack', 70, rigid('pot')), ('bootL', 34, boot_w('L')), ('bootR', 34, boot_w('R')),
        ('trousers', 34, trousers_w), ('torso', 32, torso_w), ('upperR', 40, rigid('upperR')), ('strapR', 30, torso_w), ('foreR', 24, fur_arm_w('R')), ('cuffR', 40, rigid('cuffR')),
        ('upperL', 40, rigid('upperL')), ('strapL', 32, torso_w),
        ('white', 40, rigid('face')), ('pupilL', 30, rigid('pupL')), ('pupilR', 30, rigid('pupR')), ('head', 26, face_w), ('mouth', 26, face_w), ('eyes', 26, face_w),
        ('pot', 80, rigid('pot')), ('antenna', 22, ant_w), ('lightA', 0, None), ('signalA', 0, None),
        ('foreL', 24, fur_arm_w('L')), ('lightL', 0, None), ('cuffL', 40, rigid('cuffL')),
    ]
    FILE = {}
FACES = ['blink', 'grin', 'shock', 'laugh_inhale', 'laugh_rising', 'laugh_peak', 'laugh_settle']

# ── skeleton ─────────────────────────────────────────────────────────────────
world = {'root': (0., 0., 0.)}
jb = [{'name': 'root'}]
for name, parent, at, tip in BONES:
    x, y = (0, 0) if at is None else sk(at)
    r = 0.
    L = 0
    if tip is not None:
        d = sk(tip) - sk(at)
        r, L = math.degrees(math.atan2(d[1], d[0])), float(np.hypot(*d))
    px, py, pr = world[parent]
    c, s_ = math.cos(math.radians(-pr)), math.sin(math.radians(-pr))
    dx, dy = x - px, y - py
    b = {'name': name, 'parent': parent, 'x': round(dx * c - dy * s_, 3), 'y': round(dx * s_ + dy * c, 3)}
    rr = (r - pr + 180) % 360 - 180
    if abs(rr) > 1e-4:
        b['rotation'] = round(rr, 3)
    if L:
        b['length'] = round(L, 2)
    jb.append(b)
    world[name] = (x, y, r)
idx = {b['name']: i for i, b in enumerate(jb)}


def mesh_points(alpha, g, box):
    """contour points round the art (a little outside it) and a hexagonal grid inside, in drawing pixels"""
    pad = 6
    m = np.pad((alpha > 8).astype(np.uint8), pad)
    big = cv2.dilate(m, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (9, 9)))
    big = cv2.morphologyEx(big, cv2.MORPH_CLOSE, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (11, 11)))
    cs, _ = cv2.findContours(big, cv2.RETR_CCOMP, cv2.CHAIN_APPROX_NONE)
    pts = []
    for c in cs:
        c = c[:, 0].astype(float)
        if cv2.contourArea(c.astype(np.float32)) < 260:
            continue
        a = cv2.approxPolyDP(c.astype(np.float32)[:, None], 2.2, True)[:, 0]
        for p, q in zip(a, np.roll(a, -1, 0)):
            n = max(1, int(round(np.hypot(*(q - p)) / (g * 1.05))))
            pts += [tuple(p + (q - p) * i / n) for i in range(n)]
    pts = np.array(pts)
    dt = cv2.distanceTransform(big, cv2.DIST_L2, 5)
    ins = []
    H, W = big.shape
    for j, y in enumerate(np.arange(g / 2, H, g * .87)):
        for x in np.arange(g / 2 + (g / 2 if j % 2 else 0), W, g):
            if dt[int(y), int(x)] > g * .55:
                ins.append((x, y))
    allp = np.vstack([pts, np.array(ins).reshape(-1, 2)])
    # drop doubles
    keep = []
    for p in allp:
        if all((p[0] - q[0]) ** 2 + (p[1] - q[1]) ** 2 > 9 for q in keep[-400:]):
            keep.append(p)
    V = np.array(keep)
    tri = Delaunay(V).simplices
    good = []
    for t in tri:
        A, B, C_ = V[t]
        area = abs(cross(B - A, C_ - A)) / 2
        if area < 1.5:
            continue
        S = [(A + B + C_) / 3, (A * .8 + B * .1 + C_ * .1), (A * .1 + B * .8 + C_ * .1), (A * .1 + B * .1 + C_ * .8), (A + B) / 2 * .9 + C_ * .1, (B + C_) / 2 * .9 + A * .1, (A + C_) / 2 * .9 + B * .1]
        hit = sum(big[min(H - 1, int(q[1])), min(W - 1, int(q[0]))] > 0 for q in S)
        if hit >= 3:
            good.append(t if cross(B - A, C_ - A) < 0 else t[::-1])
    good = np.array(good)
    used = np.unique(good)
    re = -np.ones(len(V), int)
    re[used] = np.arange(len(used))
    V, good = V[used], re[good]
    cover = np.zeros((H, W), np.uint8)
    for t in good:
        cv2.fillConvexPoly(cover, np.round(V[t]).astype(np.int32), 1)
    miss = int(((m > 0) & (cover == 0)).sum())
    return V - pad, good, miss


def bleed(im):
    """the edge's own colour carried out under the transparent pixels, so filtering finds no dark fringe"""
    a = im[..., 3]
    known = (a > 40).astype(np.uint8)
    rgb = im[..., :3].copy()
    _, lab = cv2.distanceTransformWithLabels(1 - known, cv2.DIST_L2, 5, labelType=cv2.DIST_LABEL_PIXEL)
    ys, xs = np.nonzero(known)
    lut = np.zeros((lab.max() + 1, 3), np.float32)
    lut[lab[ys, xs]] = rgb[ys, xs]
    rgb = np.where(known[..., None] > 0, rgb, lut[lab])
    return np.dstack([rgb, a])


def shrink(im, k):
    h, w = im.shape[:2]
    W, H = max(1, round(w * k)), max(1, round(h * k))
    a = im[..., 3:] / 255
    pm = cv2.resize(np.dstack([im[..., :3] * a, a]).astype(np.float32), (W, H), interpolation=cv2.INTER_AREA)
    al = pm[..., 3:]
    rgb = np.where(al > 1e-4, pm[..., :3] / np.maximum(al, 1e-4), 0)
    # INTER_AREA is a touch soft: a light unsharp keeps the ink crisp
    sharp = rgb + .35 * (rgb - cv2.GaussianBlur(rgb, (0, 0), 1.0))
    rgb = np.where(cv2.erode((al > .98).astype(np.uint8), np.ones((3, 3), np.uint8))[..., None] > 0, sharp, rgb)
    return np.dstack([rgb.clip(0, 255), al[..., 0] * 255])


spec = importlib.util.spec_from_file_location('cut_arms', HERE.parent / 'arms/cut_arms.py')
arms = importlib.util.module_from_spec(spec)
spec.loader.exec_module(arms)

regions, skin, slots, report = {}, {}, [], []


def light(name, img, bone, at):
    """a printed light, drawn on the 560x912 canvas"""
    ys, xs = np.nonzero(img[..., 3] > 2)
    x0, y0, x1, y1 = xs.min() - 1, ys.min() - 1, xs.max() + 2, ys.max() + 2
    x0, y0 = max(0, x0), max(0, y0)
    c = img[y0:y1, x0:x1].astype(np.float32)
    regions[name] = c
    bx, by, br = world[bone]
    cx, cy = (x0 + x1) / 2 - 280, 904 - (y0 + y1) / 2
    r = math.radians(-br)
    dx, dy = cx - bx, cy - by
    skin[name] = {name: {'x': round(dx * math.cos(r) - dy * math.sin(r), 2), 'y': round(dx * math.sin(r) + dy * math.cos(r), 2), 'rotation': round(-br, 2), 'width': int(x1 - x0), 'height': int(y1 - y0)}}


def bare(name, piece, g, weights):
    im = np.asarray(Image.open(P / f'{piece}.png').convert('RGBA'), np.float32)
    x0, y0, w, h = json.loads((P / f'{piece}.json').read_text())
    V, T, miss = mesh_points(im[..., 3], g, (x0, y0, w, h))
    S_ = V + (x0, y0)
    W = weights(S_)
    names = [n for n in W if np.any(W[n] > 0)]
    M = np.array([np.broadcast_to(W[n], len(S_)) for n in names]).T.astype(float)
    M = np.clip(M, 0, None)
    M[M < .004] = 0
    # at most four bones on a vertex
    for r_ in M:
        if (r_ > 0).sum() > 4:
            r_[np.argsort(r_)[:-4]] = 0
    M /= M.sum(1, keepdims=True)
    vs = []
    for p, row in zip(S_, M):
        q = sk(p)
        nz = np.nonzero(row)[0]
        vs.append(len(nz))
        for k in nz:
            bx, by, br = world[names[k]]
            c, s_ = math.cos(math.radians(-br)), math.sin(math.radians(-br))
            dx, dy = q - (bx, by)
            vs += [idx[names[k]], round(dx * c - dy * s_, 2), round(dx * s_ + dy * c, 2), round(float(row[k]), 4)]
    uv = (V / (w, h)).round(5)
    regions[name] = bleed(shrink(im, DENS * K))
    report.append((name, len(V), len(T), miss))
    return {'type': 'mesh', 'uvs': uv.ravel().tolist(), 'triangles': T.ravel().tolist(), 'vertices': vs, 'hull': 3, 'width': w, 'height': h}


for slot, g, weights in PIECES:
    entry = {'name': slot, 'bone': 'root'}
    if weights is None:
        entry['bone'] = {'lightL': 'lightL', 'signalL': 'signalL', 'lightA': 'signalA', 'signalA': 'signalA'}[slot]
        entry['color'] = 'ffffff00'
        entry['attachment'] = slot
        C = arms.CASTS[cast]
        L_ = C['arms']['L']
        if slot == 'lightL':
            light(slot, arms.glow_disc(L_['light']['at'], L_['light']['r']) if MG else arms.lens_glow(L_['light']['at'], L_['light']['toward']), 'lightL', None)
        elif slot == 'signalL':
            light(slot, arms.signal(L_['signal']), 'signalL', None)
        elif slot == 'lightA':
            light(slot, arms.bulb_burst(C['aerial_signal']['at'], C['aerial_signal']['r']), 'signalA', None)
        else:
            light(slot, arms.waves(C['aerial_signal']['at']), 'signalA', None)
    elif slot in ('eyes', 'mouth'):
        skin[slot] = {}
        for f in FACES:
            if slot == 'mouth' and f == 'blink':
                continue
            n = f'{slot}_{f}'
            skin[slot][n] = bare(n, n, g, weights)
    else:
        skin[slot] = {slot: bare(slot, FILE.get(slot, slot), g, weights)}
        entry['attachment'] = slot
    slots.append(entry)

# ── the page ─────────────────────────────────────────────────────────────────
PAD = 3
items = sorted(regions.items(), key=lambda kv: -max(kv[1].shape[:2]))


def pack(W, H):
    free = [(0, 0, W, H)]
    out = {}
    for n, im in items:
        w, h = im.shape[1] + PAD, im.shape[0] + PAD
        best = None
        for fx, fy, fw, fh in free:
            if w <= fw and h <= fh:
                sc = (min(fw - w, fh - h), max(fw - w, fh - h), fy, fx)
                if best is None or sc < best[0]:
                    best = (sc, fx, fy)
        if best is None:
            return None
        _, x, y = best
        out[n] = (x, y)
        nf = []
        for fx, fy, fw, fh in free:
            if x >= fx + fw or x + w <= fx or y >= fy + fh or y + h <= fy:
                nf.append((fx, fy, fw, fh))
                continue
            if x > fx: nf.append((fx, fy, x - fx, fh))
            if x + w < fx + fw: nf.append((x + w, fy, fx + fw - x - w, fh))
            if y > fy: nf.append((fx, fy, fw, y - fy))
            if y + h < fy + fh: nf.append((fx, y + h, fw, fy + fh - y - h))
        free = [r for i, r in enumerate(nf) if not any(i != j and r[0] >= o[0] and r[1] >= o[1] and r[0] + r[2] <= o[0] + o[2] and r[1] + r[3] <= o[1] + o[3] and (r != o or i > j) for j, o in enumerate(nf))]
    return out


best = None
for W in range(832, 1601, 64):
    for H in range(640, 1601, 32):
        if best and W * H >= best[0]:
            continue
        r = pack(W, H)
        if r:
            best = (W * H, W, H, r)
            break
_, PW, PH, where = best
page = np.zeros((PH, PW, 4), np.uint8)
atlas = ['monkey.png', f'size:{PW},{PH}', 'filter:Linear,Linear', 'pma:false']
for n, im in regions.items():
    x, y = where[n]
    h, w = im.shape[:2]
    page[y:y + h, x:x + w] = im.round().clip(0, 255).astype(np.uint8)
    atlas += [n, f'bounds:{x},{y},{w},{h}', f'offsets:0,0,{w},{h}', 'index:-1']
Image.fromarray(page).save(SRC / cast / 'monkey.png', optimize=True)
(SRC / cast / 'monkey.atlas').write_text('\n'.join(atlas) + '\n')

# ── constraints ──────────────────────────────────────────────────────────────
order = 0
ik = []
for s in 'LR':
    # knees: his left one bends to his left
    ik.append({'name': 'leg' + s, 'order': order, 'bones': ['thigh' + s, 'shin' + s], 'target': 'foot' + s, 'bendPositive': s == 'L', 'softness': 6})
    order += 1
phys = []


def spring(names, inertia, strength, damping, mass=1, gravity=0, limit=4000):
    global order
    for i, n in enumerate(names):
        k = i / max(1, len(names) - 1)
        phys.append({'name': 'sw_' + n, 'order': order, 'bone': n, 'rotate': 1, 'inertia': round(inertia[0] + (inertia[1] - inertia[0]) * k, 3), 'strength': round(strength[0] + (strength[1] - strength[0]) * k, 1),
                     'damping': damping, 'mass': mass, 'gravity': gravity, 'mix': 1, 'limit': limit})
        order += 1


spring([f'tail{i}' for i in range(1, 5)], (.14, .2), (180, 150), .8)
spring(['ant1', 'ant2', 'ant3'], (.24, .4), (230, 160), .7)
if MG:
    for l, n in (('a', 3), ('b', 3), ('c', 2)):
        spring([f'cape{l}{i + 1}' for i in range(n)], (.3, .5), (120, 75), .82)
    spring(['aerial'], (.6, .6), (170, 170), .7)
else:
    spring(['bag1', 'bag2', 'bag3'], (.28, .46), (110, 60), .84)
    spring(['hoop'], (.12, .12), (260, 260), .8)
rig = {
    'skeleton': {'hash': 'saucer-v2', 'spine': '4.2.40', 'x': -280, 'y': 0, 'width': 560, 'height': 912, 'images': './', 'audio': ''},
    'bones': jb, 'slots': slots, 'ik': ik, 'physics': phys,
    'skins': [{'name': 'default', 'attachments': skin}],
    'events': {'press': {}}, 'animations': {},
}
(SRC / cast / 'rig.json').write_text(json.dumps(rig, separators=(',', ':')))
meta = {'toe': {'L': sk(toeL).round(2).tolist(), 'R': sk(toeR).round(2).tolist()}, 'heel': {'L': sk(heelL).round(2).tolist(), 'R': sk(heelR).round(2).tolist()}}
(SRC / cast / 'rig_meta.json').write_text(json.dumps(meta))
print(cast, 'page', PW, PH, f'{PW * PH * 4 / 1e6:.1f} MB;', len(jb), 'bones', len(phys), 'springs;', sum(r[1] for r in report), 'vertices')
print('uncovered px:', {r[0]: r[3] for r in report if r[3]})
