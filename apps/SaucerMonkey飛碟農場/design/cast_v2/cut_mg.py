"""The captain, cut into the pieces of the layered rig (2026-12-25/26).

    python design/cast_v2/cut_mg.py [piece ...]      -> design/source/saucer/cast_v2/mg/pieces/*.png (+ .json: its box)

Coordinates are pixels of design/source/saucer/cast/mg.png (983x1600). See cutlib.py for how a cut works.
"""
import json
import sys
import time
from pathlib import Path

import numpy as np

import cutlib as C
import facelib as F
from cutlib import INK, Piece, Sheet, blur, dilate, disc, erode, poly, rim, soft, spline, stroke, synth

HERE = Path(__file__).resolve().parent
SRC = HERE.parent / 'source/saucer/cast'
OUT = HERE.parent / 'source/saucer/cast_v2/mg/pieces'
OUT.mkdir(parents=True, exist_ok=True)
only = set(sys.argv[1:])
T0 = time.time()
# pieces whose edge is one clean ink line: stubs of a neighbour's ink are taken off them
CLEAN = {'torso', 'collar', 'capeCollar', 'upperR', 'foreR', 'upperL', 'foreL', 'bootL', 'bootR', 'cape', 'trousers'}

S = Sheet(SRC / 'mg.png')
SHAPE = (S.h, S.w)
RGB = S.img[..., :3]
A = S.img[..., 3] / 255
GEO = (18, 0.538860103626943, 20, 42)  # drawing -> the 560x912 canvas: (x - 18) * k + 20, y * k + 42

# joints (rig_mg.mjs has the same)
J = dict(armR=[(646, 652), (712, 760), (757, 884)], armL=[(272, 656), (262, 778), (204, 868)])


def want(*names):
    return not only or any(n in only for n in names)


def save(name, piece):
    if only and name not in only:
        return
    a = np.dstack([piece.rgb, np.clip(piece.a, 0, 1) * 255]).round().clip(0, 255).astype(np.uint8)
    # crumbs: anything not joined to a body of at least 60 px goes
    n, lab, stat, _ = C.cv2.connectedComponentsWithStats((a[..., 3] > 20).astype(np.uint8), connectivity=8)
    small = np.flatnonzero(stat[:, C.cv2.CC_STAT_AREA] < (60 if name.startswith(('white', 'pupil', 'glass')) else 500))
    if len(small):
        a[np.isin(lab, small) & (lab > 0), 3] = 0
    if name in CLEAN:
        body = a[..., 3] > 20
        whole = dilate(erode(body, 6), 8)
        a[~whole, 3] = 0
    keep = dilate(a[..., 3] > 20, 2)
    a[~keep, 3] = 0
    ys, xs = np.nonzero(a[..., 3] > 2)
    x0, y0, x1, y1 = max(0, xs.min() - 2), max(0, ys.min() - 2), min(S.w, xs.max() + 3), min(S.h, ys.max() + 3)
    C.Image.fromarray(a[y0:y1, x0:x1]).save(OUT / f'{name}.png')
    (OUT / f'{name}.json').write_text(json.dumps([int(x0), int(y0), int(x1 - x0), int(y1 - y0)]))
    print(f'{name:12s} {[int(x0), int(y0), int(x1 - x0), int(y1 - y0)]}  {time.time() - T0:.1f}s', flush=True)


def piece_from(mask, s=0.6):
    """the drawing through a mask; the figure's own silhouette keeps its own anti-aliasing"""
    return Piece(RGB, np.minimum(soft(mask, s), A))


def grow(base, target, source, patch=21, edge=None, seed=1, outline=11, shade=None):
    """the drawing through `base`, with `target` painted on from `source`; `edge`: where the new outline is inked"""
    new = target & ~base
    rgb = synth(RGB, base, new, source, patch, seed=seed)
    if shade is not None:
        rgb = np.where(new[..., None], rgb * shade[..., None], rgb)
    m = base | target
    a = soft(m, .6)
    a = np.where(dilate(new, 1), a, np.minimum(a, A))
    p = Piece(rgb, a)
    if edge is not None:
        p.ink(soft(rim(m, outline) & edge, .8))
        p.a = np.minimum(p.a, a)
    return p


yy, xx = np.mgrid[0:S.h, 0:S.w].astype(np.float32)


def along(a, b):
    """distance past a in the direction a->b"""
    n = np.hypot(b[0] - a[0], b[1] - a[1])
    return ((xx - a[0]) * (b[0] - a[0]) + (yy - a[1]) * (b[1] - a[1])) / n


# ── the shared cuts ──────────────────────────────────────────────────────────
RIM_TOP = [(332, 540), (357, 522), (399, 514), (499, 503), (576, 502), (622, 510)]
LEG_TAIL = [(618, 1006), (627, 1050), (634, 1110), (645, 1146), (660, 1170), (664, 1196), (684, 1226), (700, 1262)]
ARMR_IN = [(592, 628), (585, 655), (588, 684), (600, 708), (612, 722), (632, 756), (655, 783), (673, 812), (681, 850), (706, 897)]
ARMR_OUT = [(795, 822), (778, 786), (764, 760), (750, 733), (735, 706), (712, 655), (690, 612), (668, 588), (640, 588), (610, 606)]
CUFF_R = [(706, 899), (722, 889), (742, 878), (770, 872), (803, 874)]
CUFF_L = [(174, 820), (198, 827), (215, 842), (227, 864), (229, 886), (224, 905)]
FLAP_L = [(303, 640), (290, 633), (283, 616), (285, 600), (296, 578)]

BELT = [(313, 880), (363, 878), (399, 890), (438, 874), (500, 875), (561, 878)]
trousersV = S.region([
    ('i', BELT),
    ('c', [(600, 880), (640, 990)]),
    ('i', [(622, 1010)] + LEG_TAIL[1:] + [(704, 1274)]),
    ('i', [(699, 1282), (668, 1292), (638, 1299), (593, 1302)]),
    ('c', [(560, 1300), (540, 1170), (443, 1010), (400, 1170), (400, 1290)]),
    ('i', [(364, 1292), (334, 1293), (301, 1293), (262, 1284)]),
    ('c', [(235, 1270), (235, 1130), (290, 930)]),
]) if want('trousers', 'tail') else None

tailV = S.region([
    ('i', LEG_TAIL),
    ('c', [(716, 1268), (760, 1345), (983, 1345), (983, 1060), (860, 1060), (770, 1190), (640, 1000)]),
])

if want('tail'):
    V = tailV & ~poly(SHAPE, [(690, 1264), (718, 1264), (760, 1350), (690, 1350)])
    leg = poly(SHAPE, S.trace([('i', LEG_TAIL)]) + [(560, 1262), (560, 1006)])
    # its root goes up behind the leg
    root = poly(SHAPE, spline([(640, 1016), (606, 962), (578, 936), (550, 948), (546, 990), (572, 1062), (610, 1136), (650, 1206), (706, 1268), (730, 1240), (700, 1150), (668, 1070)], closed=True))
    root &= erode(trousersV, 3)
    base = V & ~dilate(leg, 15)
    fur = V & poly(SHAPE, [(672, 1112), (690, 1120), (762, 1218), (830, 1262), (850, 1290), (800, 1290), (742, 1262), (700, 1215)])
    p = grow(base, root | (V & dilate(leg, 15)), fur, 29, edge=dilate(leg, 30) | poly(SHAPE, [(500, 900), (660, 900), (640, 1016), (700, 1262), (500, 1262)]), outline=10)
    # the painted root runs into the drawn underside without a step
    under = spline([(596, 1112), (640, 1184), (682, 1236), (716, 1266), (752, 1290)])
    p.a *= 1 - soft(poly(SHAPE, under + [(752, 1345), (560, 1345), (560, 1112)]), .7)
    p.ink(stroke(SHAPE, spline([(600, 1112), (643, 1182), (685, 1233), (719, 1262), (752, 1284)]), [9, 9, 9, 7]))
    save('tail', p)

if want('torso'):
    V = S.region([
        ('i', [(303, 640), (299, 680), (304, 735), (312, 772), (311, 792)]),
        ('c', [(309, 795), (305, 808), (304, 884)]),
        ('i', [(313, 878), (363, 877), (399, 889), (438, 873), (500, 873), (561, 876)]),
        ('c', [(566, 880)]),
        ('i', [(566, 870), (565, 822), (564, 800), (562, 782), (590, 752), (609, 728)]),
        ('i', [(609, 716), (598, 706), (586, 680), (584, 655), (589, 632)]),
        ('i', [(553, 634), (520, 610), (487, 598), (450, 600), (418, 613), (385, 603), (363, 604), (335, 616), (316, 632)]),
    ])
    under = poly(SHAPE, [(303, 660), (303, 612), (330, 570), (420, 552), (560, 552), (594, 584), (602, 640), (588, 660)])
    src = V & poly(SHAPE, [(330, 610), (560, 610), (560, 700), (330, 740)]) & ~dilate(poly(SHAPE, [(370, 590), (460, 590), (460, 625), (370, 625)]), 4) & ~C.ellipse(SHAPE, (414, 680), (84, 64), -8)
    save('torso', grow(V, under, src, 21))

if want('collar'):
    V = S.region([
        ('i', RIM_TOP), ('c', [(645, 515), (645, 538)]),
        ('i', [(620, 540), (597, 546), (560, 560), (510, 566), (450, 570), (415, 562), (385, 572), (360, 574), (335, 562)]),
        ('c', [(318, 556), (318, 545)]),
    ])
    p = piece_from(V)
    # runs on, in shadow, under the cape's band
    p.ink(soft(poly(SHAPE, [(350, 566), (600, 540), (590, 580), (420, 592), (356, 586)]) & ~V, .8))
    save('collar', p)

if want('capeCollar'):
    V = S.region([
        ('i', [(335, 562), (360, 574), (385, 572), (415, 562), (450, 570), (510, 566), (560, 558), (597, 545), (620, 540)]),
        ('c', [(660, 535), (712, 560), (720, 575)]),
        ('i', [(720, 602), (686, 588), (661, 583), (630, 592), (605, 612), (590, 632), (570, 640), (553, 634), (520, 610), (487, 598), (450, 600), (418, 613), (385, 603), (363, 604), (335, 616), (316, 632)] + FLAP_L),
        ('c', [(300, 560), (320, 550)]),
    ])
    p = piece_from(V)
    # it ends in a fold of its own, so a raised arm shows a finished edge
    fold = spline([(652, 596), (672, 588), (690, 574), (702, 552), (706, 534)])
    p.a *= 1 - soft(poly(SHAPE, fold + [(760, 534), (760, 640), (652, 640)]), .7)
    p.ink(stroke(SHAPE, [(x - 2, y - 1) for x, y in fold if y > 561], [2, 6, 6, 3]))
    save('capeCollar', p)

if want('cape'):
    V = S.region([
        ('i', [(640, 552)]),
        ('c', [(700, 540), (800, 600), (983, 740), (983, 790), (900, 860), (800, 850)]),
        ('i', ARMR_OUT[:-2]),
    ], keep_ink=0) | S.region([
        ('i', [(566, 822), (564, 800), (562, 782), (590, 752), (609, 728), (632, 760), (655, 783), (673, 812), (681, 850), (690, 868)]),
        ('c', [(690, 890), (560, 890), (556, 850)]),
    ], keep_ink=0)
    hem = spline([(690, 871), (708, 868), (745, 852), (775, 832), (794, 823)])
    hem2 = spline([(622, 858), (604, 851), (583, 850), (566, 856), (556, 863), (545, 868), (515, 868), (490, 852), (474, 846)])
    full = poly(SHAPE, [(500, 585), (640, 562), (690, 584), (740, 648), (790, 724), (812, 790), (800, 820)] + hem[::-1] + [(663, 869), (642, 865)] + hem2 + [(468, 760), (486, 660)])
    # what stood in front leaves its ink on the cloth: take the cloth back a stroke's width from it
    front = poly(SHAPE, S.trace([('i', ARMR_IN[3:]), ('c', [(720, 900), (800, 880)]), ('i', ARMR_OUT)])) | poly(SHAPE, [(480, 560), (600, 560), (609, 728), (590, 752), (562, 782), (566, 870), (480, 870)])
    base = V & ~dilate(front, 13)
    hid = (full | (V & dilate(front, 13))) & ~base & (full | S.alpha) & ~poly(SHAPE, [(690, 874), (812, 826), (850, 860), (700, 940)]) & ~poly(SHAPE, [(560, 866), (690, 880), (690, 940), (540, 940)])
    src = V & ~dilate(front, 14) & poly(SHAPE, [(712, 640), (790, 665), (836, 730), (836, 790), (800, 806), (770, 740), (715, 660)])
    # the lining: darkest up under the shoulder and against the back
    g = np.interp(xx + 0.2 * (yy - 700), [470, 600, 660, 720, 780, 830], [0.42, 0.62, 0.74, 0.86, 0.97, 1.0]).astype(np.float32)
    g *= np.interp(yy, [560, 620, 700, 870], [0.55, 0.78, 1.0, 1.0]).astype(np.float32)
    p = grow(base, hid, src, 25, shade=blur(g, 6))
    p.ink(np.maximum(stroke(SHAPE, hem, 11), stroke(SHAPE, hem2, 11)) * (1 - soft(erode(base, 2), .8)))
    # folds from the shoulder down
    for pts, w in [([(668, 640), (684, 700), (704, 770), (728, 850)], [2, 7, 10, 3]), ([(622, 700), (632, 760), (640, 812), (650, 862)], [2, 6, 8, 3]), ([(560, 640), (548, 720), (536, 790), (528, 862)], [3, 8, 8, 3])]:
        p.ink(stroke(SHAPE, spline(pts), w) * .95)
    p.ink(soft(rim(full, 10) & poly(SHAPE, [(450, 560), (500, 560), (500, 900), (450, 900)]), .8))
    save('cape', p)

# ── arms ─────────────────────────────────────────────────────────────────────
if want('upperR', 'foreR', 'handR'):
    V = S.region([
        ('i', ARMR_IN),
        ('c', [(694, 910), (690, 1000), (688, 1080), (726, 1146), (782, 1146), (800, 1112), (842, 1086), (852, 1000), (850, 900), (815, 850)]),
        ('i', ARMR_OUT),
    ]) & ~tailV
    s, e, w = J['armR']
    cuff = S.trace([('i', CUFF_R)])
    hand = V & poly(SHAPE, cuff + [(830, 880), (860, 1160), (680, 1160), (690, 905)])
    sleeve = V & (~hand | (dilate(V & ~hand, 5) & S.ink))
    hand &= ~poly(SHAPE, [(680, 880), (712, 880), (714, 926), (680, 940)])
    L = np.hypot(e[0] - s[0], e[1] - s[1])
    if want('upperR'):
        m = sleeve & (along(e, w) < 34)
        cap = disc(SHAPE, s, 60) | poly(SHAPE, [(596, 620), (640, 586), (690, 604), (694, 640), (640, 700), (600, 690)])
        fabric = sleeve & poly(SHAPE, [(618, 640), (690, 640), (722, 700), (660, 740), (620, 700)])
        save('upperR', grow(m, cap, fabric, 21, edge=~dilate(m, 1)))
    if want('foreR'):
        m = sleeve & (along(s, e) > L - 44)
        p = piece_from(m)
        p.a *= np.clip((along(s, e) - (L - 44)) / 22, 0, 1)
        save('foreR', p)
    if want('handR'):
        cap = C.ellipse(SHAPE, (752, 866), (43, 52), -12)
        base = hand & ~dilate(sleeve, 9)
        fur = base & poly(SHAPE, [(735, 895), (800, 890), (815, 960), (800, 1010), (750, 1000)])
        save('handR', grow(base, cap | (hand & dilate(sleeve, 9)), fur, 21, edge=poly(SHAPE, [(660, 780), (840, 780), (840, 894), (700, 906), (660, 906)]), outline=9))

if want('upperL', 'foreL', 'handL', 'aerialL'):
    V = S.region([
        ('i', [(300, 640), (297, 660), (299, 700), (302, 740), (306, 772), (309, 792)]),
        ('c', [(306, 800), (292, 880), (240, 930), (200, 1010), (0, 1010), (0, 660), (200, 660), (240, 590), (262, 584)]),
        ('i', [(284, 606), (283, 616), (290, 633), (303, 640)]),
    ])
    s, e, w = J['armL']
    cuff = S.trace([('i', CUFF_L)])
    hand = V & poly(SHAPE, cuff + [(222, 1000), (0, 1000), (0, 640), (160, 640), (165, 800)])
    sleeve = V & (~hand | (dilate(V & ~hand, 5) & S.ink))
    aerial = V & poly(SHAPE, [(8, 680), (90, 680), (106, 770), (102, 789), (96, 802), (86, 806), (76, 800), (60, 770), (8, 750)])
    L = np.hypot(e[0] - s[0], e[1] - s[1])
    if want('upperL'):
        m = sleeve & (along(e, w) < 34)
        cap = disc(SHAPE, s, 38) | poly(SHAPE, [(250, 640), (268, 614), (298, 604), (305, 640), (300, 690), (250, 690)])
        fabric = sleeve & poly(SHAPE, [(252, 636), (288, 636), (296, 720), (256, 732)])
        save('upperL', grow(m, cap, fabric, 17, edge=~dilate(m, 1)))
    if want('foreL'):
        m = sleeve & (along(s, e) > L - 40)
        p = piece_from(m)
        p.a *= np.clip((along(s, e) - (L - 40)) / 20, 0, 1)
        save('foreL', p)
    if want('handL'):
        base = hand & ~aerial & ~dilate(sleeve, 9)
        cap = C.ellipse(SHAPE, (224, 866), (36, 33), -30)
        fur = hand & poly(SHAPE, [(180, 835), (205, 842), (220, 862), (222, 890), (205, 900), (196, 880)])
        p = grow(base, (cap | (hand & ~aerial & dilate(sleeve, 9))) & ~((xx < 190) & (yy < 818)), fur, 13, edge=poly(SHAPE, [(182, 800), (290, 800), (290, 930), (214, 930), (222, 880), (196, 834)]), outline=9)
        # where the stalk stood: the remote's own top face, flat as the rest of it
        top = poly(SHAPE, [(66, 822), (78, 808), (128, 780), (138, 782), (97, 812), (92, 820)])
        hole = dilate(aerial, 2) & poly(SHAPE, [(58, 828), (76, 800), (128, 764), (142, 780), (98, 816), (92, 826)])
        flat = np.median(RGB[V & poly(SHAPE, [(110, 782), (128, 780), (112, 796), (106, 796)])], 0)
        for zone, col in ((hole & top, flat), (hole & ~top, INK)):
            c = soft(zone, .9)[..., None]
            p.rgb = p.rgb * (1 - c) + col * c
        p.a = np.maximum(p.a, soft(hole, .6))
        save('handL', p)
    if want('aerialL'):
        save('aerialL', piece_from(aerial))

# ── trousers and boots ───────────────────────────────────────────────────────
if want('trousers'):
    V = trousersV
    belt = poly(SHAPE, S.trace([('i', BELT)]) + [(575, 840), (300, 840)])
    top = poly(SHAPE, [(322, 915), (322, 838), (550, 838), (553, 915)])
    cuffs = poly(SHAPE, S.trace([('i', [(262, 1284), (301, 1293), (334, 1293), (364, 1292)])]) + [(390, 1340), (225, 1340), (225, 1284)]) | poly(SHAPE, S.trace([('i', [(593, 1302), (638, 1299), (668, 1292), (699, 1282)])]) + [(740, 1282), (740, 1350), (550, 1350), (550, 1302)])
    drawn = V & ~dilate(cuffs, 9)
    base = V & ~dilate(belt, 14) & (yy < 1258)
    band = V & dilate(belt, 14) & ~((xx > 554) & (yy < 890) & ~S.ink) & ~((xx < 321) & (yy < 890) & ~S.ink)
    src = V & ~dilate(belt, 16) & poly(SHAPE, [(330, 890), (545, 880), (560, 960), (330, 960)])
    m = base | band | top
    rgb = synth(RGB.copy(), base, m & ~base, src, 19)
    a = np.where(dilate(m & ~base, 1), soft(m, .6), np.minimum(soft(m, .6), A))
    p = Piece(rgb, a)
    p.ink(soft(rim(m, 10) & (yy < 915) & ~base & ((xx < 330) | (xx > 545)) & (yy > 860), .8))
    p.a = np.minimum(p.a, np.maximum(a, 0))
    for (x0, x1, sl, sr) in ((225, 420, .10, -.24), (530, 716, .34, -.16)):
        Y0, D = 1257, 88
        edge = {}
        for y in range(Y0 - D, Y0 + 1):
            q = np.nonzero(A[y, x0:x1] * V[y, x0:x1] > .5)[0]
            edge[y] = (x0 + q[0], x0 + q[-1])
        L0, R0 = edge[Y0]
        for d in range(1, D + 1):
            l, r = edge[Y0 - d]
            L, R = L0 + sl * d, R0 + sr * d
            X = np.arange(int(L) - 2, int(R) + 4)
            u = l + (X - L) * (r - l) / (R - L)
            i = np.clip(np.floor(u).astype(int), l - 3, r + 3)
            f = (u - i)[:, None]
            rows = np.dstack([RGB, A * 255])[Y0 - d]
            v = rows[i] * (1 - f) + rows[i + 1] * f
            own = drawn[Y0 + d, X]
            p.rgb[Y0 + d, X] = np.where(own[:, None], RGB[Y0 + d, X], v[:, :3])
            cov = np.clip(np.minimum(X - L + 1, R - X + 1), 0, 1)
            p.a[Y0 + d, X] = np.where(own, A[Y0 + d, X], cov)
    save('trousers', p)

for name, runs in dict(
    bootL=[('i', [(238, 1282), (243, 1277), (262, 1285), (301, 1291), (340, 1293), (366, 1290), (384, 1287)]), ('c', [(405, 1285), (405, 1600), (80, 1600), (80, 1400), (225, 1400), (225, 1282)])],
    bootR=[('i', [(568, 1307), (593, 1301), (638, 1298), (668, 1291), (700, 1281), (708, 1275), (722, 1284), (730, 1330)]), ('c', [(745, 1345), (900, 1500), (900, 1600), (590, 1600), (590, 1400), (555, 1330)])],
).items():
    if want(name):
        # without the ends of the shin's outline standing on the cuff
        horn = poly(SHAPE, [(246, 1200), (246, 1266), (262, 1275), (300, 1281), (340, 1282), (366, 1280), (380, 1273), (380, 1200)] if name == 'bootL' else [(574, 1200), (577, 1289), (593, 1291), (638, 1288), (668, 1281), (699, 1271), (703, 1262), (703, 1200)])
        save(name, piece_from(S.region(runs, keep_ink=9) & ~horn))

# ── the helmet ───────────────────────────────────────────────────────────────
ANT = [(442, 140), (428, 149), (402, 154), (385, 158), (362, 162)]
FACE_NAMES = ['blink', 'grin', 'shock', 'laugh_inhale', 'laugh_rising', 'laugh_peak', 'laugh_settle']
HEADISH = ('dome', 'glass', 'head', 'white', 'pupilL', 'pupilR', 'antenna')
if not only or any(n in only for n in HEADISH) or any(n.startswith(('eyes_', 'mouth_')) for n in only):
    if want('antenna'):
        save('antenna', piece_from(S.region([('c', [(300, -2), (380, -2), (380, 55), (410, 60), (450, 95), (455, 125)]), ('i', ANT), ('c', [(345, 166), (330, 130), (300, 60)])])))
    # the head: everything warm inside the glass, with the ink round it
    HP = poly(SHAPE, [(318, 366), (312, 330), (330, 286), (350, 262), (372, 238), (392, 216), (420, 205), (462, 192), (498, 184), (526, 186), (546, 198), (572, 224), (584, 250), (584, 292), (606, 296), (622, 318), (624, 346), (642, 356), (650, 392), (640, 432), (616, 462), (580, 486), (552, 496), (552, 520), (404, 526), (400, 494), (370, 488), (318, 490), (286, 470), (272, 430), (278, 392), (300, 366)])
    r, g, b = RGB[..., 0], RGB[..., 1], RGB[..., 2]
    warm = HP & (r > b + 45) & (r > 70)
    n, lab, stat, _ = C.cv2.connectedComponentsWithStats(warm.astype(np.uint8), connectivity=8)
    warm &= stat[lab, C.cv2.CC_STAT_AREA] > 25
    solid = C.cv2.morphologyEx(warm.astype(np.uint8), C.cv2.MORPH_CLOSE, C.disc_k(9)) > 0
    inner = ~(C.cv2.floodFill((solid * 255).astype(np.uint8).copy(), None, (0, 0), 128)[1] == 128)
    head = inner & HP
    head |= HP & S.ink & dilate(head, 13)
    head |= HP & S.ink & poly(SHAPE, [(400, 460), (600, 440), (560, 520), (400, 520)])
    head = (blur(head, 1.6) > 0.5) & HP
    n, lab, stat, _ = C.cv2.connectedComponentsWithStats(head.astype(np.uint8), connectivity=8)
    head = lab == 1 + np.argmax(stat[1:, C.cv2.CC_STAT_AREA])
    # not the back of the collar either side of the neck
    head &= ~poly(SHAPE, [(360, 486), (409, 486), (409, 526), (360, 526)]) & ~poly(SHAPE, [(546, 480), (606, 480), (606, 512), (546, 512)])
    # bare neck below, in shadow: hidden by the collar's rim
    neck = poly(SHAPE, [(404, 486), (550, 486), (560, 556), (398, 560)])
    if want('dome'):
        V = S.region([
            ('i', RIM_TOP), ('c', [(640, 520), (712, 430), (712, 250), (600, 130), (520, 120), (452, 126)]),
            ('i', ANT), ('c', [(336, 160), (220, 280), (220, 480), (318, 546)]),
        ])
        low = yy > 474
        halo = np.where(low, dilate(head, 1), dilate(head, 4))
        base = V & ~halo & ~poly(SHAPE, [(406, 480), (548, 480), (548, 520), (406, 520)])
        near = halo & V & ~erode(head, 46)
        inside = erode(C.ellipse(SHAPE, (468, 366), (206, 186)), 2)
        plate = poly(SHAPE, [(350, 235), (360, 200), (470, 160), (560, 185), (560, 215), (420, 240)])
        src = base & inside & ~dilate((r > 225) & (g > 212) & (b < 235) & (b > 150) & inside, 5) & ~plate & ~poly(SHAPE, [(0, 470), (983, 470), (983, 600), (0, 600)])
        rgb = RGB.copy()
        deep = V & ~base & ~near
        rgb[deep] = (38, 62, 128)
        rgb = synth(rgb, base | deep, near & ~base, src, 17)
        m = V | poly(SHAPE, [(338, 536), (357, 518), (399, 510), (499, 499), (576, 498), (622, 508), (604, 560), (365, 575)])
        p = Piece(rgb, np.where(dilate(m & ~V, 1), soft(m, .6), np.minimum(soft(m, .6), A)))
        low = soft((m & ~V) | (V & poly(SHAPE, [(404, 484), (548, 484), (556, 530), (396, 530)])), 1.2)
        p.rgb = p.rgb * (1 - low[..., None]) + INK * low[..., None]
        save('dome', p)
    if want('glass'):
        # the reflections that the head passes behind
        cream = (r > 225) & (g > 215) & (b > 170)
        zone = poly(SHAPE, [(277, 330), (300, 268), (328, 238), (356, 236), (350, 286), (300, 340)]) | poly(SHAPE, [(266, 344), (284, 344), (284, 392), (266, 392)]) | poly(SHAPE, [(574, 212), (606, 212), (650, 270), (650, 292), (628, 292), (590, 252)])
        n, lab, stat, _ = C.cv2.connectedComponentsWithStats((cream & zone).astype(np.uint8), connectivity=4)
        blobs = np.isin(lab, 1 + np.flatnonzero(stat[1:, C.cv2.CC_STAT_AREA] > 250))
        save('glass', Piece(RGB, soft(erode(dilate(blobs, 4), 3), .7)))
    # eyes: a hole in the face for each, the white behind it, a pupil between
    HOLE = [[(428, 352), (430, 344), (440, 338.5), (450, 335), (462, 333.2), (472, 335), (477, 340), (480, 350), (478, 360), (471, 367.5), (462, 371), (452, 372.5), (442, 371), (433, 364)],
            [(514.5, 329), (516.5, 322), (522, 316), (530, 311), (539, 309), (547, 310.5), (552, 315), (555, 323), (555, 331), (552.5, 339), (548, 343.5), (543, 340.5), (536, 339.8), (526, 341.5), (518.5, 338.5)]]
    PUP = [((441, 356), 17.2, 13.4, 82), ((525, 328.5), 14.0, 11.6, 78)]
    holes = np.maximum(*[F.smooth_poly(SHAPE, h) for h in HOLE])
    if want('head'):
        p = piece_from(head)
        p.a = np.minimum(p.a, 1 - holes)
        below = poly(SHAPE, S.trace([('i', RIM_TOP)]) + [(622, 600), (332, 600)])
        p.ink(soft(neck & (dilate(below, 7) | ~head), .8))
        save('head', p)
    if want('white'):
        rgb = np.zeros_like(RGB) + np.array([252, 238, 206], np.float32)
        save('white', Piece(rgb, np.maximum(*[F.smooth_poly(SHAPE, C.spline(h, 4, closed=True)) for h in HOLE]) if False else soft(dilate(holes > .02, 2), .6)))
    for name, (c, a_, b_, deg), hl in zip(('pupilL', 'pupilR'), PUP, ([(445, 345.5), (448.5, 344), (450.5, 346), (448, 348.5)], [(530.5, 318.5), (533.5, 318), (533, 322), (530.5, 323)])):
        if want(name):
            rgb = np.zeros_like(RGB) + INK
            cov = F.smooth_poly(SHAPE, F.ellipse_pts(c, a_, b_, deg, 24))
            glint = F.smooth_poly(SHAPE, hl)
            rgb = rgb * (1 - glint[..., None]) + np.array([252, 240, 212], np.float32) * glint[..., None]
            save(name, Piece(rgb, cov))
    # the cels: eyes and mouth apart
    face = poly(SHAPE, [(400, 268), (560, 248), (612, 380), (590, 466), (440, 470), (404, 400)])
    EYES = poly(SHAPE, spline([(404, 300), (420, 286), (448, 285), (480, 296), (494, 300), (503, 292), (512, 270), (532, 254), (548, 258), (558, 280), (562, 320), (560, 344), (546, 346), (536, 336), (512, 338), (496, 352), (484, 368), (466, 380), (440, 382), (418, 374), (406, 350), (402, 322)], closed=True))
    MOUTH = poly(SHAPE, spline([(412, 398), (424, 384), (450, 384), (478, 384), (500, 372), (530, 368), (552, 358), (580, 350), (604, 352), (614, 374), (608, 412), (592, 446), (562, 466), (520, 476), (478, 472), (444, 454), (420, 428)], closed=True))
    for n in FACE_NAMES:
        if not want('eyes_' + n, 'mouth_' + n):
            continue
        img, al = F.cel(SRC, 'mg', n, GEO, (S.w, S.h))
        dx, dy, q = F.register(RGB, img, (484, 332, 552, 368))
        if n == 'laugh_settle' or abs(dx) + abs(dy) > 2:
            img, al = F.cel(SRC, 'mg', n, GEO, (S.w, S.h), (dx, dy))
        img, was, now = F.skin_match(img, RGB, face)
        print(f'   {n}: nose off by ({dx},{dy}) match {q:.2f}; skin {was.round()} -> {now.round()}')
        if n != 'laugh_settle' or True:
            save('eyes_' + n, F.patch(img, EYES | dilate(holes > .02, 9), 4))
        if n != 'blink':
            save('mouth_' + n, F.patch(img, MOUTH, 4))
