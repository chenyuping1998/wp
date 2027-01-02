"""The kid, cut into the pieces of the layered rig (2026-12-26).

    python design/cast_v2/cut_fg.py [piece ...]      -> design/source/saucer/cast_v2/fg/pieces/*.png (+ .json: its box)

Coordinates are pixels of design/source/saucer/cast/fg.png (983x1601). See cutlib.py for how a cut works.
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
OUT = HERE.parent / 'source/saucer/cast_v2/fg/pieces'
OUT.mkdir(parents=True, exist_ok=True)
only = set(sys.argv[1:])
T0 = time.time()
# pieces whose edge is one clean ink line: stubs of a neighbour's ink are taken off them
CLEAN = {'pot', 'cuffR', 'cuffL', 'trousers', 'torso', 'upperR', 'upperL', 'bootL', 'bootR', 'strapR', 'strapL', 'pack'}

S = Sheet(SRC / 'fg.png')
SHAPE = (S.h, S.w)
RGB = S.img[..., :3]
A = S.img[..., 3] / 255
GEO = (0, 0.5289928789420142, 20, 57)
yy, xx = np.mgrid[0:S.h, 0:S.w].astype(np.float32)


def want(*names):
    return not only or any(n in only for n in names)


def save(name, piece, crumbs=500):
    if only and name not in only:
        return
    a = np.dstack([piece.rgb, np.clip(piece.a, 0, 1) * 255]).round().clip(0, 255).astype(np.uint8)
    n, lab, stat, _ = C.cv2.connectedComponentsWithStats((a[..., 3] > 20).astype(np.uint8), connectivity=8)
    small = np.flatnonzero(stat[:, C.cv2.CC_STAT_AREA] < crumbs)
    if len(small):
        a[np.isin(lab, small) & (lab > 0), 3] = 0
    if name in CLEAN:
        body = a[..., 3] > 20
        whole = dilate(erode(body, 6), 8)
        a[~whole, 3] = 0
    a[~dilate(a[..., 3] > 20, 2), 3] = 0
    ys, xs = np.nonzero(a[..., 3] > 2)
    x0, y0, x1, y1 = max(0, xs.min() - 2), max(0, ys.min() - 2), min(S.w, xs.max() + 3), min(S.h, ys.max() + 3)
    C.Image.fromarray(a[y0:y1, x0:x1]).save(OUT / f'{name}.png')
    (OUT / f'{name}.json').write_text(json.dumps([int(x0), int(y0), int(x1 - x0), int(y1 - y0)]))
    print(f'{name:12s} {[int(x0), int(y0), int(x1 - x0), int(y1 - y0)]}  {time.time() - T0:.1f}s', flush=True)


def piece_from(mask, s=0.6):
    return Piece(RGB, np.minimum(soft(mask, s), A))


def grow(base, target, source, patch=21, edge=None, seed=1, outline=11, shade=None):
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


# ── shared cuts ──────────────────────────────────────────────────────────────
WAIST = [(357, 903), (400, 897), (450, 891), (500, 887), (545, 881), (582, 886)]
LEG_TAIL = [(622, 1012), (634, 1050), (645, 1100), (652, 1140), (660, 1172)]
FOIL_LOW = [(206, 320), (222, 300), (240, 288), (268, 276), (296, 264), (318, 263), (334, 252), (347, 266), (378, 268), (404, 275), (428, 279), (450, 287), (464, 298), (500, 303), (521, 309), (536, 332), (556, 346), (570, 358), (582, 372), (602, 378), (612, 392), (626, 408), (646, 420)]
SLEEVE_R_IN = [(604, 616), (586, 638), (575, 664), (571, 700), (577, 734), (592, 768), (606, 796), (615, 812)]
SLEEVE_R_OUT = [(604, 616), (622, 626), (640, 655), (662, 695), (683, 732), (698, 757)]
CUFF_R_TOP = [(698, 757), (672, 764), (646, 779), (626, 799), (615, 812)]
CUFF_R_LOW = [(731, 846), (722, 832), (706, 822), (688, 820), (670, 828), (656, 841), (655, 858), (659, 873)]
SLEEVE_L_IN = [(343, 648), (341, 680), (344, 712), (350, 745), (352, 775), (352, 800), (350, 826)]
CUFF_L_TOP = [(252, 768), (274, 757), (298, 764), (318, 776), (334, 795), (344, 815), (349, 832)]
CUFF_L_LOW = [(243, 800), (262, 795), (284, 797), (299, 807), (311, 828), (312, 842), (304, 852)]

trousersV = S.region([
    ('i', WAIST), ('c', [(604, 910), (616, 990)]), ('i', LEG_TAIL), ('c', [(700, 1200), (720, 1290), (780, 1290), (780, 1380)]),
    ('c', [(775, 1366), (758, 1369), (744, 1373), (722, 1376), (692, 1385), (665, 1394), (645, 1401), (625, 1404), (596, 1402)]),
    ('c', [(560, 1390), (560, 1330), (520, 1180), (478, 1045), (445, 1180), (470, 1290), (465, 1372)]),
    ('c', [(452, 1376), (420, 1378), (384, 1378), (362, 1374), (342, 1367), (322, 1359), (302, 1362), (280, 1360)]),
    ('c', [(265, 1360), (262, 1280), (290, 1160), (340, 960)]),
]) if want('trousers', 'tail', 'bootL', 'bootR') else None

if want('tail'):
    V = S.region([
        ('i', LEG_TAIL), ('c', [(690, 1240), (983, 1240), (983, 850), (798, 850), (798, 1000), (805, 1036), (806, 1070), (790, 1110), (764, 1118), (745, 1125), (716, 1121), (700, 1108), (680, 1086), (640, 1036)]),
    ]) & ~poly(SHAPE, [(630, 1166), (672, 1166), (716, 1262), (630, 1262)])
    root = poly(SHAPE, spline([(640, 1050), (612, 1000), (584, 972), (556, 984), (556, 1026), (584, 1078), (622, 1140), (664, 1188), (690, 1170), (672, 1110)], closed=True)) & erode(trousersV, 3)
    leg = dilate(trousersV, 1)
    base = V & ~dilate(leg, 14)
    fur = V & poly(SHAPE, [(700, 1110), (760, 1140), (840, 1150), (900, 1110), (930, 1060), (965, 1070), (910, 1160), (820, 1200), (740, 1175), (690, 1140)])
    save('tail', grow(base, root | (V & dilate(leg, 14)), fur, 29, edge=dilate(leg, 24), outline=10))

if want('pack'):
    # the pack's leather, the pole through its ring, the hoop and its bag: all behind him
    V = S.region([
        ('c', [(664, 600), (672, 590), (700, 500), (690, 470)]),
        ('i', [(706, 412)]), ('c', [(735, 412)]), ('i', [(727, 396), (729, 372), (724, 350), (712, 336)]),
        ('c', [(700, 300), (760, 200), (983, 200), (983, 840), (700, 840), (760, 560), (716, 600), (716, 760)]),
        ('i', [(700, 757), (683, 732), (662, 695), (640, 655), (622, 626)]),
        ('i', [(640, 612)]), ('c', [(642, 602)]),
    ]) | S.region([
        ('i', [(615, 812), (620, 828), (632, 852), (645, 873), (659, 873)]),
        ('c', [(662, 900), (650, 970), (600, 966), (606, 930)]),
        ('i', [(596, 900), (584, 878), (580, 858)]), ('c', [(584, 820), (600, 800)]),
    ])
    pot = poly(SHAPE, [(690, 330), (736, 330), (736, 420), (690, 420)])
    body = poly(SHAPE, spline([(560, 640), (600, 606), (650, 606), (690, 660), (704, 720), (704, 790), (690, 850), (660, 905), (618, 948), (590, 930), (572, 880), (556, 800), (552, 720)], closed=True))
    wood = V & poly(SHAPE, [(664, 660), (690, 600), (722, 520), (740, 530), (712, 610), (690, 690), (668, 712)])
    arm = poly(SHAPE, S.trace([('i', SLEEVE_R_OUT), ('c', [(745, 790), (745, 860)]), ('i', CUFF_R_LOW[::-1][:1]), ('c', [(620, 830), (570, 760), (570, 660)])]))
    base = V & ~dilate(arm, 12)
    leather = V & poly(SHAPE, [(590, 806), (612, 830), (618, 880), (612, 935), (600, 900)])
    rgb = RGB.copy()
    m = base.copy()
    # leather in shadow, then the pole across it, then the bit of hoop behind the pot's handle
    hid = body & ~m
    rgb[hid] = (92, 50, 24)
    grain = (np.random.default_rng(4).random(SHAPE) > .93)
    rgb[hid & dilate(grain, 1)] = (52, 28, 18)
    m |= hid
    p = Piece(rgb, np.where(dilate(hid, 1), soft(m, .6), np.minimum(soft(m, .6), A)))
    a0 = p.a.copy()
    p.ink(soft(rim(body | V, 11) & hid, .8))
    pole = [(688, 640), (668, 700), (650, 760), (636, 830), (622, 900)]
    gap = soft(dilate(arm, 13) & ~erode(base, 3), 1)
    cov = stroke(SHAPE, spline(pole), 40) * gap
    p.ink(cov)
    c = stroke(SHAPE, spline(pole), 24) * gap
    tone = np.array([150, 80, 26], np.float32)
    p.rgb = p.rgb * (1 - c[..., None]) + tone * c[..., None]
    for off, w, col in ((-6, 4, (206, 128, 44)), (7, 5, (96, 48, 20))):
        c = stroke(SHAPE, spline([(x + off, y) for x, y in pole]), w) * gap
        p.rgb = p.rgb * (1 - c[..., None]) + np.array(col, np.float32) * c[..., None]
    p.a = np.maximum(a0, cov)
    hoop = [(716, 420), (716, 398), (719, 372), (726, 346), (735, 322)]
    gap = soft(pot & ~(V & ~dilate(poly(SHAPE, S.trace([('i', [(706, 412), (727, 396), (729, 372), (724, 350), (712, 336)]), ('c', [(690, 336), (690, 412)])])), 8)), 1)
    cov = stroke(SHAPE, spline(hoop), 33) * gap
    p.ink(cov)
    for off, w, col in ((0, 19, (150, 78, 24)), (-4, 4, (214, 138, 50)), (6, 4, (104, 52, 22))):
        c = stroke(SHAPE, spline([(x + off, y) for x, y in hoop]), w) * gap
        p.rgb = p.rgb * (1 - c[..., None]) + np.array(col, np.float32) * c[..., None]
    p.a = np.maximum(p.a, cov)
    save('pack', p)

if want('neck'):
    # a column of fur from inside the collar up behind the jaw
    col = poly(SHAPE, spline([(404, 520), (392, 560), (392, 610), (410, 650), (437, 676), (470, 660), (512, 618), (520, 580), (516, 540), (510, 505)], closed=True))
    V = S.region([('i', [(414, 588), (418, 612), (426, 634), (437, 664)]), ('i', [(437, 664), (452, 640), (470, 618), (498, 600), (512, 588)]), ('c', [(512, 566), (500, 556), (470, 556), (440, 560), (424, 574)])], keep_ink=0)
    base = erode(V, 5)
    fur = V & poly(SHAPE, [(440, 562), (500, 560), (504, 590), (470, 608), (446, 636), (430, 620)])
    p = grow(base, col, fur, 17)
    # the jaw's shadow falls on it from the left
    g = np.interp(xx - .55 * (yy - 560), [396, 440], [0, 1]).astype(np.float32)
    dark = (1 - g) * (~base | (g < .3))
    p.rgb = p.rgb * (1 - dark[..., None]) + INK * dark[..., None]
    top = np.clip((560 - yy) / 30, 0, 1) * .75
    p.rgb = p.rgb * (1 - top[..., None]) + INK * top[..., None]
    p.ink(soft(rim(col, 8) & (xx > 470), .8))
    save('neck', p)

if want('torso', 'strapR', 'strapL'):
    V = S.region([
        ('i', [(414, 588), (392, 596), (376, 616), (366, 634), (343, 646)] + SLEEVE_L_IN[1:]),
        ('c', [(352, 850)]), ('i', [(357, 872), (357, 903)] + WAIST[1:]),
        ('i', [(582, 886), (584, 870), (580, 850)]),
        ('i', [(590, 838), (612, 828)]), ('i', [(615, 812)] + SLEEVE_R_IN[:-1][::-1]),
        ('i', [(604, 616), (622, 626), (640, 655), (650, 640), (644, 618), (622, 602), (590, 594), (562, 597), (546, 586), (532, 572), (512, 564)]),
        ('i', [(512, 588), (498, 600), (470, 618), (452, 640), (437, 664), (426, 634), (418, 612), (414, 588)]),
    ])
    if want('torso'):
        side = poly(SHAPE, spline([(600, 622), (618, 660), (616, 720), (614, 780), (612, 830), (590, 846), (566, 760), (566, 690), (572, 650)], closed=True))
        left = poly(SHAPE, spline([(346, 648), (330, 672), (326, 720), (334, 770), (346, 812), (354, 858), (368, 858), (362, 760), (356, 690)], closed=True))
        check = V & poly(SHAPE, [(404, 672), (434, 668), (436, 712), (404, 716)])
        check |= V & poly(SHAPE, [(440, 668), (496, 654), (500, 690), (490, 710), (440, 714)]) & ~disc(SHAPE, (437, 687), 13)
        save('torso', grow(V, (side | left) & ~V, check, 15, edge=side | left, outline=10, shade=np.full(SHAPE, .82, np.float32)))
    if want('strapR'):
        save('strapR', piece_from(V & poly(SHAPE, [(536, 740), (536, 640), (552, 600), (580, 586), (630, 588), (664, 640), (650, 670), (628, 640), (606, 624), (590, 636), (580, 660), (577, 700), (582, 742)])))
    if want('strapL'):
        save('strapL', piece_from(V & poly(SHAPE, [(330, 640), (366, 630), (372, 650), (362, 700), (366, 752), (340, 760)])))

if want('upperR', 'cuffR', 'foreR'):
    cuffV = S.region([
        ('i', CUFF_R_TOP), ('i', [(620, 830), (632, 854), (645, 874), (659, 873)] + CUFF_R_LOW[:-1][::-1]),
        ('i', [(731, 846), (744, 832), (745, 812), (734, 790), (728, 768), (714, 756), (698, 757)]),
    ])
    if want('upperR'):
        V = S.region([('i', SLEEVE_R_OUT + CUFF_R_TOP[1:] + SLEEVE_R_IN[:-1][::-1])])
        cap = disc(SHAPE, (612, 656), 38)
        end = poly(SHAPE, spline([(700, 750), (716, 790), (712, 830), (684, 842), (650, 836), (624, 822), (612, 800), (650, 770)], closed=True))
        check = V & poly(SHAPE, [(590, 650), (622, 646), (676, 744), (640, 764), (612, 780), (584, 720)])
        save('upperR', grow(V & ~dilate(cuffV, 9) , cap | end | (V & dilate(cuffV, 9)), check, 21, edge=~dilate(V, 1) | dilate(cuffV, 9)))
    if want('cuffR'):
        save('cuffR', piece_from(cuffV))
    if want('foreR'):
        V = S.region([
            ('i', CUFF_R_LOW), ('c', [(664, 882), (672, 930), (688, 960), (676, 1000), (662, 1035), (662, 1084), (698, 1086), (709, 1099), (720, 1115), (745, 1121), (764, 1114), (790, 1108), (804, 1080), (806, 1040), (800, 990), (798, 900), (760, 860)]),
        ])
        cap = C.ellipse(SHAPE, (694, 830), (44, 40), 20)
        base = V & ~dilate(cuffV, 8)
        fur = V & poly(SHAPE, [(676, 850), (726, 846), (744, 900), (756, 950), (726, 960), (700, 900)])
        save('foreR', grow(base, cap | (V & dilate(cuffV, 8)), fur, 23, edge=poly(SHAPE, [(630, 760), (760, 760), (760, 850), (735, 862), (668, 876), (630, 876)]), outline=9))

if want('upperL', 'cuffL', 'foreL'):
    cuffV = S.region([
        ('i', CUFF_L_TOP), ('i', [(349, 846), (338, 858), (318, 862), (304, 852)] + CUFF_L_LOW[:-1][::-1]), ('i', [(243, 800), (242, 784), (252, 768)]),
    ])
    if want('upperL'):
        V = S.region([
            ('i', [(343, 646), (328, 662), (318, 688), (306, 710), (288, 730), (266, 744), (254, 754), (252, 768)] + CUFF_L_TOP[1:]),
            ('i', [(349, 832)] + SLEEVE_L_IN[1:-1][::-1]), ('i', [(343, 646)]),
        ])
        cap = disc(SHAPE, (344, 676), 30)
        end = poly(SHAPE, spline([(254, 772), (258, 806), (286, 828), (322, 838), (344, 826), (340, 790), (300, 756)], closed=True))
        check = V & poly(SHAPE, [(310, 720), (334, 690), (340, 760), (320, 772), (286, 752)])
        save('upperL', grow(V & ~dilate(cuffV, 8), cap | end | (V & dilate(cuffV, 8)), check, 17, edge=~dilate(V, 1) | dilate(cuffV, 8), outline=10))
    if want('cuffL'):
        save('cuffL', piece_from(cuffV))
    if want('foreL'):
        V = S.region([
            ('i', CUFF_L_LOW), ('c', [(310, 880), (240, 896), (280, 940), (260, 1000), (215, 1030), (160, 1120), (100, 1130)]),
            ('c', F.ellipse_pts((90, 1063), 66, 54, 38, 40)[8:24]),
            ('c', [(26, 1040), (40, 1000), (100, 950), (100, 920), (190, 840), (236, 796)]),
        ]) & ~poly(SHAPE, [(0, 1050), (24, 1050), (60, 1130), (120, 1180), (0, 1180)])
        cap = C.ellipse(SHAPE, (284, 822), (38, 32), 55)
        base = V & ~dilate(cuffV, 8)
        fur = V & poly(SHAPE, [(196, 856), (262, 812), (292, 820), (292, 846), (232, 876), (210, 868)])
        p = grow(base, cap | (V & dilate(cuffV, 8)), fur, 21, edge=poly(SHAPE, [(236, 770), (340, 770), (340, 870), (306, 870), (300, 850), (262, 800), (240, 806)]), outline=9)
        # the lens's rim, whole again where its printed glow covered it
        ring = np.array(F.ellipse_pts((90, 1063), 61.5, 50, 38, 80))
        seg = [tuple(q) for q in ring if q[1] > 1046 + (q[0] - 33) * .62]
        seg.sort(key=lambda q: q[0])
        p.ink(stroke(SHAPE, spline(seg[::3], 6), 8))
        save('foreL', p)

if want('trousers'):
    V = trousersV
    waist = poly(SHAPE, S.trace([('i', WAIST)]) + [(600, 830), (340, 830)])
    top = poly(SHAPE, [(364, 930), (364, 850), (572, 836), (576, 912)])
    base = V & ~dilate(waist, 11)
    band = V & dilate(waist, 11) & ~((xx > 572) & (yy < 890) & ~S.ink) & ~((xx < 366) & (yy < 906) & ~S.ink)
    src = V & ~dilate(waist, 12) & poly(SHAPE, [(376, 940), (432, 930), (440, 984), (380, 1000)]) | V & poly(SHAPE, [(476, 900), (520, 910), (560, 960), (560, 1000), (500, 980)]) & ~dilate(waist, 12)
    p = grow(base, band | top, src, 17)
    p.ink(soft(rim(base | band | top, 9) & (yy < 926) & ~base & ((xx < 374) | (xx > 566)), .8))
    save('trousers', p)

for name, cuff, runs, cap in (
    ('bootL', None, [('c', [(280, 1360), (302, 1362), (322, 1359), (342, 1367), (362, 1374), (384, 1378), (430, 1378), (430, 1384), (470, 1430), (470, 1600), (100, 1600), (100, 1430), (262, 1420), (292, 1372)])], [(306, 1366), (308, 1326), (430, 1336), (424, 1384), (384, 1382), (342, 1372), (322, 1364)]),
    ('bootR', None, [('c', [(628, 1404), (645, 1401), (665, 1394), (692, 1385), (722, 1376), (744, 1374), (748, 1388), (800, 1420), (920, 1520), (920, 1601), (600, 1601), (600, 1440), (628, 1412)])], [(630, 1410), (616, 1350), (728, 1336), (742, 1378), (722, 1381), (692, 1390), (665, 1399), (645, 1407)]),
):
    if want(name):
        V = S.region(runs, keep_ink=7)
        p = piece_from(V)
        p.ink(soft(poly(SHAPE, cap) , .8))
        save(name, p)

# ── the head ─────────────────────────────────────────────────────────────────
if want('antenna'):
    save('antenna', piece_from(S.region([('c', [(400, -2), (480, -2), (520, 80), (512, 122), (500, 134), (484, 139), (466, 138), (448, 134), (430, 110), (400, 40)])])))
if want('pot'):
    V = S.region([
        ('i', FOIL_LOW), ('c', [(652, 440), (655, 470), (648, 500)]),
        ('c', [(660, 506), (690, 480), (694, 425), (702, 414)]), ('i', [(712, 406), (727, 388), (729, 370), (724, 350), (706, 328), (688, 310)]),
        ('c', [(690, 280), (640, 190), (530, 140), (512, 128)]), ('c', [(500, 134), (484, 139), (466, 138), (448, 134)]),
        ('c', [(440, 120), (330, 120), (290, 180), (190, 190), (190, 280)]), ('i', [(206, 320)]),
    ])
    save('pot', piece_from(V))
if want('potBack'):
    V = S.region([
        ('i', FOIL_LOW[:3]), ('c', [(300, 300), (290, 390)]), ('c', [(262, 404)]), ('i', [(250, 400), (236, 384), (216, 352), (206, 320)]),
    ])
    inside = poly(SHAPE, spline([(236, 296), (300, 240), (420, 230), (540, 280), (640, 380), (668, 440), (640, 500), (560, 520), (440, 480), (300, 440), (244, 396), (226, 350)], closed=True))
    p = piece_from(V & (xx < 262))
    p.ink(soft(inside & ~(V & (xx < 256)), 1))
    save('potBack', p)
HEADISH = ('head', 'white', 'pupilL', 'pupilR')
if not only or any(n in only for n in HEADISH) or any(n.startswith(('eyes_', 'mouth_')) for n in only):
    HOLE = [[(320.5, 374.5), (327, 370.5), (333, 370), (338.5, 375), (342, 384), (343, 395), (341.5, 406), (339.5, 412.5), (332, 417), (326, 423.5), (322.5, 433.5), (311.5, 434), (308, 427), (305.5, 417), (304.5, 408), (306, 396), (309, 386), (314, 379)],
            [(417, 372.5), (426, 367), (437, 365.5), (448, 368), (458, 376), (465, 388), (467, 401), (464.5, 414), (459, 427), (450.5, 439.5), (440, 438.5), (428, 438.5), (414, 441), (405, 438.5), (399, 431), (396, 421), (395.3, 409), (397.5, 396), (402.5, 386), (409, 378)]]
    holes = np.maximum(*[F.smooth_poly(SHAPE, h) for h in HOLE])
    if want('head'):
        V = S.region([
            ('c', [(252, 300), (262, 292), (300, 270)]), ('i', FOIL_LOW[5:]),
            ('c', [(660, 450), (662, 500), (640, 560), (560, 570), (512, 566), (500, 556), (470, 556), (440, 560), (424, 574), (414, 588), (400, 592), (300, 575), (190, 520), (190, 430), (246, 404), (243, 380), (252, 340)]),
        ]) & ~poly(SHAPE, S.trace([('c', [(646, 420), (652, 440), (655, 470), (648, 500), (720, 500), (720, 400)])]))
        # the crown under the pot
        crown = poly(SHAPE, spline([(262, 330), (276, 276), (320, 232), (390, 212), (470, 222), (540, 262), (592, 326), (610, 386), (612, 430), (560, 430), (440, 330), (330, 330)], closed=True))
        base = V & ~(dilate(poly(SHAPE, S.trace([('i', FOIL_LOW)]) + [(700, 420), (700, 100), (200, 100)]), 10))
        # the dark lining seen past the hair is not the head's
        r, g, b = RGB[..., 0], RGB[..., 1], RGB[..., 2]
        warm = (r > b + 40) & (r > 60)
        body = C.cv2.morphologyEx((warm & base).astype(np.uint8), C.cv2.MORPH_CLOSE, C.disc_k(7)) > 0
        n, lab, stat, _ = C.cv2.connectedComponentsWithStats(body.astype(np.uint8), connectivity=8)
        body = lab == 1 + np.argmax(stat[1:, C.cv2.CC_STAT_AREA])
        flood = (body * 255).astype(np.uint8)
        body = C.cv2.floodFill(flood.copy(), None, (0, 0), 128)[1] != 128
        near = blur(dilate(body, 11) & base, 1.8) > .5
        low = base & (yy > 412)
        base = near | low
        fur = V & poly(SHAPE, [(506, 330), (540, 352), (566, 400), (560, 430), (536, 452), (520, 470), (508, 440), (514, 390), (504, 350)])
        fur |= V & poly(SHAPE, [(372, 284), (430, 288), (440, 306), (400, 326), (372, 336), (352, 306)])
        p = grow(base, crown, fur, 23, edge=~dilate(base, 1), outline=9)
        p.a = np.minimum(p.a, 1 - holes)
        solid = p.a > .1
        p.a *= (yy < 562) | dilate(erode(solid, 7), 9)
        save('head', p)
    if want('white'):
        rgb = np.zeros_like(RGB) + np.array([253, 241, 214], np.float32)
        save('white', Piece(rgb, soft(dilate(holes > .02, 2), .6)), 60)
    for name, (c, a_, b_, deg), notch in (
        ('pupilL', ((314.5, 400), 27.5, 11.3, 99), [(319.0, 397), (323, 393), (329, 392), (329, 401), (324, 400.5)]),
        ('pupilR', ((410.5, 402.5), 31, 16.2, 104), [(417.8, 398), (422, 394.6), (431, 394), (431, 402.6), (423, 402)]),
    ):
        if want(name):
            rgb = np.zeros_like(RGB) + np.array([2, 6, 30], np.float32)
            cov = F.smooth_poly(SHAPE, F.ellipse_pts(c, a_, b_, deg, 24)) * (1 - F.smooth_poly(SHAPE, notch))
            save(name, Piece(rgb, cov), 60)
    face = poly(SHAPE, [(300, 350), (500, 330), (500, 560), (300, 560)])
    EYES = poly(SHAPE, spline([(300, 352), (312, 332), (334, 326), (354, 342), (366, 352), (384, 352), (410, 330), (446, 318), (478, 326), (496, 352), (500, 392), (492, 428), (478, 440), (452, 446), (420, 448), (398, 446), (384, 430), (376, 412), (356, 402), (338, 408), (322, 418), (314, 432), (302, 430), (296, 400)], closed=True))
    MOUTH = poly(SHAPE, spline([(278, 470), (288, 456), (312, 452), (344, 452), (376, 452), (410, 452), (446, 450), (470, 458), (478, 480), (474, 510), (456, 538), (424, 556), (380, 564), (336, 556), (304, 536), (284, 504)], closed=True))
    for n in ['blink', 'grin', 'shock', 'laugh_inhale', 'laugh_rising', 'laugh_peak', 'laugh_settle']:
        if not want('eyes_' + n, 'mouth_' + n):
            continue
        img, al = F.cel(SRC, 'fg', n, GEO, (S.w, S.h))
        dx, dy, q = F.register(RGB, img, (324, 410, 376, 440))
        if abs(dx) + abs(dy) > 1:
            img, al = F.cel(SRC, 'fg', n, GEO, (S.w, S.h), (dx, dy))
        img, was, now = F.skin_match(img, RGB, face)
        print(f'   {n}: nose off by ({dx},{dy}) match {q:.2f}; skin {was.round()} -> {now.round()}')
        save('eyes_' + n, F.patch(img, EYES | dilate(holes > .02, 9), 4))
        if n != 'blink':
            save('mouth_' + n, F.patch(img, MOUTH, 4))
