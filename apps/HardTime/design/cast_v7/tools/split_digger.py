#!/usr/bin/env python3
"""Hard Time 越獄技師 THE DIGGER — rough split of round-2 master A (Stone 12-21) for spine-motion-kit stand34.
  /Applications/anaconda3/bin/python3 -I tools/split_digger.py   -> digger/layers + layers.json + joints.json + ...

Kit tree: ~/tools/spine-generator-stand34 (branch claude/stand34-robe; backHandPlant for the hip hand), see HANDOFF.
Rough pass like the bruiser's: hand polygons snapped to the ink, PLACEHOLDER fills, to run the kit and list what
the underpaint batch must paint.

Depth, from the master (12-21, native crops): both forearms come out from UNDER their rolled cuffs, so on each arm
the forearm is drawn before the upper arm (cuff over forearm). The far hand rests on the jacket front, so the whole
far arm (L) is in front of the torso -- not the template's far-arm-behind-torso; the 需求單 plan to keep only
arm_l_upper behind could not composite to the master (advisor 12-21). The spoon stays in hand_r_pinch for now (no
stand34 tree has a near-hand prop slot without the staff clips). Glasses are their own layer (12-21): without one
the kit's push-glasses motion aims the hand at the head bone (the chin) -- rough-1 put the hand on the collar."""
import json, sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
from splitlib import poly, outlined
from castsplit import Split, yy, xx
from snap import snap_pair

ORDER = [  # back to front
    'leg_l_upper', 'leg_l_lower', 'foot_l', 'pelvis', 'leg_r_upper', 'leg_r_lower', 'foot_r',
    'neck', 'torso', 'arm_l_lower', 'arm_l_upper', 'hand_l_hip', 'head_idle', 'glasses',
    'arm_r_lower', 'arm_r_upper', 'hand_r_pinch',
]
J = {
    'hip': (500, 860), 'waist': (505, 760), 'neckBase': (510, 410), 'headBase': (515, 325), 'headTop': (505, 152),
    'glasses': (478, 245),
    'shoulderR': (648, 430), 'elbowR': (706, 628), 'wristR': (612, 618),
    'shoulderL': (372, 432), 'elbowL': (288, 598), 'wristL': (366, 722),   # wrist = forearm|hand junction centroid (388,703 sat in the akimbo gap)
    'hipR': (560, 880), 'kneeR': (622, 1112), 'ankleR': (602, 1395), 'toeR': (690, 1440),
    'hipL': (440, 880), 'kneeL': (372, 1112), 'ankleL': (390, 1395), 'toeL': (305, 1442),
}
S = Split('digger', ORDER)
# Deliberate changes to the drawing at rest, made on the master before anything is split (12-22, round 6; saved as
# approved/full_b3.png, the composite gate compares with it):
# (a) the see-through sliver between the jacket's side and the near sleeve above the forearm (x 624-636, y 570-603: a
#     light hairline at rest) is the dark of the crease; (b) its rim and the forearm's top outline there were crimson
#     (magenta left from the keying) -> ink.
from scipy import ndimage as ndi
from splitlib import poly as _poly
_M0 = S.M.copy()
_cz = _poly([(620, 566), (634, 566), (640, 590), (645, 606), (620, 604)])
_gap = _cz & (S.M[..., 3] < 255) & (ndi.binary_closing(S.M[..., 3] >= 250, structure=np.ones((3, 3)), iterations=6) | (S.M[..., 3] > 0))
S.M[_gap] = (9, 6, 7, 255)
_mg = np.minimum(S.M[..., 0], S.M[..., 2]).astype(int) - S.M[..., 1]
_rg = S.M[..., 0].astype(int) - S.M[..., 1]; _bg = S.M[..., 2].astype(int) - S.M[..., 1]
_red = (xx >= 612) & (xx <= 652) & (yy >= 562) & (yy <= 612) & (S.M[..., 3] > 0) & ((_mg > 5) | ((_rg > 14) & (_bg > -5)))
for _c, _k in ((0, 1.25), (2, 1.0)):
    S.M[..., _c][_red] = np.minimum(S.M[..., _c], S.M[..., 1] * _k + 3)[_red]
# (c) the same keying left a purple-red tint in the outer 5 px of the whole outline (4,400 px): R and B come down to a brown of the
# same green, so ink stays ink and the skin's soft edge is skin
_key = (S.M[..., 3] > 0) & (ndi.distance_transform_edt(S.M[..., 3] > 0) < 5) & ((_mg > 2) | ((_rg > 14) & (_bg > -4)))
for _c, _k, _a in ((0, 1.5, 10), (2, .85, 2)):
    S.M[..., _c][_key] = np.minimum(S.M[..., _c], S.M[..., 1] * _k + _a)[_key]
# (d) loose specks beside the figure (hair, chin; up to 14 px each)
_l, _n = ndi.label(S.M[..., 3] >= 40, np.ones((3, 3))); _s = np.bincount(_l.ravel()); _sm = (_l > 0) & (_s[_l] <= 14)
_sm |= ndi.binary_dilation(_sm, np.ones((3, 3))) & (S.M[..., 3] < 40); S.M[_sm] = 0
S.report['rest_change_px'] = [int(_gap.sum()), int(_red.sum()), int(_key.sum()), int((_sm & (_M0[..., 3] > 0)).sum())]
S.A = S.M[..., 3] > 0; S.SOLID = S.M[..., 3] == 255; S.RGB = S.M[..., :3].astype(int)
S.lum = 0.299 * S.RGB[..., 0] + 0.587 * S.RGB[..., 1] + 0.114 * S.RGB[..., 2]
A = S.A
P = {
    'hand_r_pinch': [(495, 448), (550, 448), (562, 532), (616, 544), (622, 600), (612, 656), (576, 670), (545, 662),
                     (508, 642), (498, 560)],
    'arm_r_upper': [(640, 385), (692, 395), (716, 450), (738, 560), (730, 642), (714, 664), (660, 664), (652, 600), (646, 470)],
    'arm_r_lower': [(580, 592), (662, 594), (670, 658), (602, 654), (582, 632)],
    'head_idle': [(404, 140), (604, 140), (604, 300), (560, 322), (520, 338), (470, 338), (440, 322), (404, 272)],
    'hand_l_hip': [(362, 688), (472, 682), (484, 742), (462, 778), (398, 772), (362, 730)],
    'arm_l_upper': [(328, 392), (406, 418), (412, 560), (348, 610), (338, 642), (244, 634), (236, 580), (278, 478)],
    'arm_l_lower': [(266, 612), (338, 622), (392, 688), (398, 714), (368, 716), (296, 672)],
    'torso': [(392, 385), (470, 328), (560, 328), (650, 392), (656, 470), (652, 560), (652, 700), (648, 832),
              (388, 832), (394, 700), (410, 600), (406, 470)],
    'neck': [(452, 280), (562, 280), (562, 402), (452, 402)],
}
# Hands lie on the jacket with a closed ink outline, so they take ink-bounded pieces (a plain polygon took a block of
# jacket with each hand, first run 12-21). Skin runs on from hand to forearm without ink, so the pieces are found
# for hand+forearm together and split at the wrist by the hand polygon.
# The outline is brown, not black: ink_thr 130 closes it (70-110 leave gaps and the hand pieces merge with the
# jacket). At 130 a few jacket pieces inside the polygon come too; a piece is kept only if it is skin (mean R-G >= 36;
# jacket 24-31, skin 47-51 measured 12-21) or lies in the spoon polygon (grey metal, R-G 9-18).
from scipy import ndimage as ndi
from splitlib import ink_mask
SPOON = poly([(494, 450), (552, 450), (562, 540), (580, 600), (580, 668), (556, 668), (540, 600), (526, 545), (498, 525)])


def skin_pieces(region, thr=130, frac=0.8):
    ink = ink_mask(S.M[..., :3], thr) & A
    lab, n = ndi.label(A & ~ink, structure=np.ones((3, 3)))
    idx = np.arange(n + 1)
    tot = np.bincount(lab.ravel(), minlength=n + 1)
    inside = np.bincount(lab.ravel(), weights=region.ravel().astype(float), minlength=n + 1)
    rg = (S.RGB[..., 0] - S.RGB[..., 1]).astype(float)
    mrg = np.bincount(lab.ravel(), weights=rg.ravel(), minlength=n + 1) / np.maximum(tot, 1)
    insp = np.bincount(lab.ravel(), weights=SPOON.ravel().astype(float), minlength=n + 1) / np.maximum(tot, 1)
    keep = (inside / np.maximum(tot, 1) >= frac) & ((mrg >= 36) | (insp >= 0.9))
    keep[0] = False
    reg = keep[lab]
    near = ndi.distance_transform_edt(~reg) <= 7
    return reg | (ink & region & near)


for hand, fore in (('hand_r_pinch', 'arm_r_lower'), ('hand_l_hip', 'arm_l_lower')):
    both = skin_pieces(poly(P[hand]) | poly(P[fore]))
    S.claim(hand, both & poly(P[hand]))
    S.claim(fore, both & ~poly(P[hand]))
# glasses (rebuilt 12-21 after the batch-2 face merge): thin bands along the wire's measured centre lines, so the
# glasses carry the whole wire -- its dark core AND the light highlight and anti-aliasing beside it -- and nothing
# else. The first cut (loose rings 3.2 px wide, lum < 105) left the highlight on the head (a pale ghost ring once the
# head under the wire was inpainted) and took eyelid and hair pixels next to the wire when widened.
# Centre lines fitted on the master: rims = RANSAC ellipse on the darkest pixel along rays (near c(476.9, 245.6)
# a 13.7 b 15.9 theta -0.14 rad; far c(429.0, 246.0) a 11.6 b 14.4 theta 0.61); bridge and temple = darkest pixel per
# column. The far lens' glass (its reddish tint over the background, lum < 75 inside the far rim) is glasses too.
def ell_r(cx, cy, a, b, t):
    u = (xx - cx) * np.cos(t) + (yy - cy) * np.sin(t)
    v = -(xx - cx) * np.sin(t) + (yy - cy) * np.cos(t)
    return np.hypot(u / a, v / b)
def ell_band(cx, cy, a, b, t, w):
    return np.abs(ell_r(cx, cy, a, b, t) - 1) * min(a, b) <= w
def line_band(pts, w):
    pts = np.array(pts, float)
    d = np.full(xx.shape, 1e9)
    for (x0, y0), (x1, y1) in zip(pts[:-1], pts[1:]):
        vx, vy = x1 - x0, y1 - y0
        t = np.clip(((xx - x0) * vx + (yy - y0) * vy) / (vx * vx + vy * vy), 0, 1)
        d = np.minimum(d, np.hypot(xx - (x0 + t * vx), yy - (y0 + t * vy)))
    return d <= w
lum = 0.299 * S.RGB[..., 0] + 0.587 * S.RGB[..., 1] + 0.114 * S.RGB[..., 2]
NEAR = (476.9, 245.6, 13.72, 15.85, -0.14)
FAR = (429.0, 246.0, 11.58, 14.40, 0.61)
near_rim = ell_band(*NEAR, 2.4)   # 2.4: the wire's AA and the specks round the pad arm (8x check 12-21)
far_rim = ell_band(*FAR, 2.4)
bridge = line_band([(440, 244.5), (446, 243.2), (450, 240.2), (454, 240.6), (458, 242.2), (464, 243.6)], 2.3)
# the temple's light highlight runs 2-3 px BELOW its dark core (x 506: core y 244 lum 7, highlight y 246-247 lum 199
# against skin ~180) -> band centred 1 px low, 2.5 wide
# and a tan shadow line ~4 px below the core (master 8x, 12-21): the band reaches y core-2 .. core+5
temple = line_band([(490, 244.7), (497, 245.5), (515, 245.5), (521, 246.5), (524, 247.5), (547, 247.5)], 3.4)
# over the hair (x 524+) only the wire itself, and it stops before the ear: the hair's shadow and the ear's own ink (548, 250) went along with
# the glasses when the hand pushes them up (idle_fidget, 12-22). The last 4 px stay on the head.
nose_pad = np.hypot(xx - 466, yy - 250) <= 3.2   # the pad screw inside the near rim (8 px, lum 25)
far_stub = poly([(416, 243), (425, 243), (425, 252), (416, 252)]) & (lum < 105)
far_glass = (ell_r(*FAR) < 1) & (lum < 75)
S.claim('glasses', near_rim | far_rim | bridge | (temple & ((xx < 524) | ((xx < 542) & (yy <= 247) & (lum < 60)))) | far_stub | far_glass | nose_pad)
for n in ('arm_r_upper', 'head_idle', 'arm_l_upper', 'torso', 'neck'):
    S.claim(n, poly(P[n]))
S.claim('pelvis', (yy >= 780) & (yy < np.interp(xx, [380, 450, 500, 550, 660], [885, 892, 882, 892, 885])))
crotch = xx < np.interp(yy, [880, 1100, 1400], [500, 495, 495])


def knee_arc(k, a):
    d = np.array(a, float) - np.array(k, float); d /= np.linalg.norm(d)
    c = np.array(k, float) + d * 160
    return ((xx - c[0]) ** 2 + (yy - c[1]) ** 2) < 160 ** 2


S.claim('foot_l', crotch & (yy > 1388))
S.claim('foot_r', ~crotch & (yy > 1388))
S.claim('leg_l_lower', crotch & knee_arc(J['kneeL'], J['ankleL']))
S.claim('leg_r_lower', ~crotch & knee_arc(J['kneeR'], J['ankleR']))
S.claim('leg_l_upper', crotch & (yy > 800))
S.claim('leg_r_upper', ~crotch & (yy > 800))
S.rest_to_nearest()
for a, b in [('hand_r_pinch', 'torso'), ('hand_r_pinch', 'arm_r_lower'), ('hand_r_pinch', 'arm_r_upper'),
             ('arm_r_upper', 'arm_r_lower'), ('arm_r_upper', 'torso'), ('arm_r_lower', 'torso'),
             ('head_idle', 'neck'), ('head_idle', 'torso'), ('neck', 'torso'),
             ('hand_l_hip', 'torso'), ('hand_l_hip', 'arm_l_lower'), ('arm_l_upper', 'arm_l_lower'),
             ('arm_l_upper', 'torso'), ('arm_l_lower', 'torso'), ('torso', 'pelvis'),
             ('pelvis', 'leg_l_upper'), ('pelvis', 'leg_r_upper'), ('leg_l_upper', 'leg_r_upper'),
             ('leg_l_lower', 'foot_l'), ('leg_r_lower', 'foot_r')]:
    snap_pair(S, a, b)
# the near sleeve's inner contour (12-21, batch-2 merge): the arm polygon's straight inner edge (x 642-651) left a
# 10-25 px strip of SLEEVE on the torso -- a sleeve ghost when the arm moves; the armless delivery ends the jacket at
# the seam. Seam = darkest pixel per row on the master (x 612-660, 12-21); its ink goes to the arm (in front).
seam_x = np.interp(yy, [428, 446, 466, 504, 530, 560, 592, 604], [646, 638, 632, 629, 626, 624, 624, 628])
S.give('arm_r_upper', (xx >= seam_x - 2) & (yy >= 428) & (yy <= 604) & (S.owner == S.idx['torso']))
# hands and far sleeve over-claim (12-21 b2 motion check: ragged jacket fragments moved with the spoon hand, the hip
# hand and the far sleeve in gaze / gaze_dud / react_small). rest_to_nearest gave the jacket round the fingers, the
# spoon neck and the knuckles to the hand (6,000 px on the spoon hand). A hand keeps only its skin (R-G > 32) and the
# spoon (saturation < 0.31; the khaki jacket is 0.37-0.45) -- connected pieces >= 150 px, or >= 30 px within 4 px of
# them (a finger tip cut off by its ink), closed and hole-filled, + 2 px (+4 px where dark: the outline ink); the rest
# goes to the nearest other owner (the jacket).
_R, _G, _B = (S.M[..., k].astype(float) for k in range(3))
_mx = S.M[..., :3].max(-1).astype(float); _sat = (_mx - S.M[..., :3].min(-1)) / np.maximum(_mx, 1)
for _h, _spoon in (('hand_r_pinch', True), ('hand_l_hip', False)):
    _o = S.owner == S.idx[_h]
    _core = ((_R - _G > 32) & (S.lum > 60)) | (((_sat < 0.31) & (S.lum > 40)) if _spoon else False)
    _core = ndi.binary_opening(_core & _o, iterations=1)
    _lab, _c = ndi.label(_core)
    _sz = ndi.sum(_core, _lab, range(1, _c + 1))
    _big = np.isin(_lab, [i + 1 for i, v in enumerate(_sz) if v >= 150])
    _near = ndi.distance_transform_edt(~_big) <= 4
    _small = np.isin(_lab, [i + 1 for i, v in enumerate(_sz) if 30 <= v < 150]) & ndi.binary_dilation(_near & _core, iterations=1)
    _keep = _big | np.isin(_lab, np.unique(_lab[_small & (_lab > 0)]))
    _keep = ndi.binary_fill_holes(ndi.binary_closing(_keep, iterations=3))
    _reg = (ndi.binary_dilation(_keep, iterations=2) | (ndi.binary_dilation(_keep, iterations=4) & (S.lum < 48))) & _o
    _drop = _o & ~_reg
    _, (_iy, _ix) = ndi.distance_transform_edt(_o | (S.owner < 0), return_indices=True)   # nearest REAL part (not background)
    S.owner[_drop] = S.owner[_iy[_drop], _ix[_drop]]
    S.report[f'{_h}_overclaim_returned'] = int(_drop.sum())
# spoon bowl: its rim (light highlight + dark outline, 6-8 px) failed the colour test and lay on the jacket. Bowl =
# ellipse fitted to the outline (cv2.fitEllipse on the dark ring, refit x3, 12-21: c(519.9, 491.7) 46.4 x 74.9,
# 172.8 deg), slightly enlarged; inside it: the interior reached from the centre without crossing the dark ring, the
# ring itself next to it, and the ring's light anti-aliasing (1 px) -- jacket outside the ring stays jacket.
_ex, _ey, _ew, _eh, _ea = 519.9, 491.7, 46.4, 74.9, 172.8
_t = np.deg2rad(_ea); _dx, _dy = xx - _ex, yy - _ey
_rr = np.hypot((_dx * np.cos(_t) + _dy * np.sin(_t)) / (_ew / 2), (-_dx * np.sin(_t) + _dy * np.cos(_t)) / (_eh / 2))
_ell = (_rr <= 1.06) & (yy < 524)
_lab, _ = ndi.label(_ell & (S.lum >= 70))
_int = _lab == _lab[int(_ey), int(_ex)]
_ring = _ell & (S.lum < 70) & (ndi.distance_transform_edt(~_int) <= 4)
_bowl = _int | _ring
_bowl |= _ell & ndi.binary_dilation(_ring, iterations=1) & (S.lum < 120)
_bowl = ndi.binary_fill_holes(_bowl)
_bt = _bowl & np.isin(S.owner, [S.idx['torso']])
S.owner[_bt] = S.idx['hand_r_pinch']; S.report['spoon_bowl_from_torso'] = int(_bt.sum())
_bh = (S.owner == S.idx['hand_r_pinch']) & _ell & ~ndi.binary_dilation(_bowl, iterations=1) & (yy < 516)
_, (_iy, _ix) = ndi.distance_transform_edt((S.owner == S.idx['hand_r_pinch']) | (S.owner < 0), return_indices=True)
S.owner[_bh] = S.owner[_iy[_bh], _ix[_bh]]; S.report['spoon_bowl_jacket_returned'] = int(_bh.sum())
# far sleeve: past the dark gap under the armpit it had a strip of the jacket's side (797 + 106 px)
_o = S.owner == S.idx['arm_l_upper']
_lab, _c = ndi.label(_o & (S.lum >= 20))
_sz = ndi.sum(np.ones_like(_lab), _lab, range(1, _c + 1))
_main = int(np.argmax(_sz)) + 1
_sl = (_lab > 0) & (_lab != _main) & (xx > 380)
# ...and below the armpit (y >= 512) the jacket's own left outline (2-4 px of ink next to the background, x >= 392)
_sl |= (S.owner == S.idx['arm_l_upper']) & (yy >= 512) & ((xx >= 391) | ((xx >= 389) & (yy >= 517)))
S.give('torso', _sl); S.report['arm_l_upper_jacket_strip_returned'] = int(_sl.sum())
S.clean_fragments(min_keep=0, skip=('glasses', 'head_idle'))
# round 6 (12-22), who owns what along the near arm. Skin = R-G > 32 and lum > 60 (opened).
_skin = ndi.binary_opening((S.RGB[..., 0] - S.RGB[..., 1] > 32) & (S.lum > 60) & (ndi.uniform_filter(S.lum, 3) < 200))
_box = lambda x0, y0, x1, y1: (xx >= x0) & (xx <= x1) & (yy >= y0) & (yy <= y1)
_own = lambda *n: np.isin(S.owner, [S.idx[k] for k in n])
# the jacket keeps its own side outline (x <= 626) and the crease dark; the sleeve starts at its own fold line
_sb = np.interp(yy, [470, 500, 530, 545, 571, 604], [629, 627, 625.5, 626.5, 627, 627])
S.give('torso', _own('arm_r_upper', 'arm_r_lower') & (xx < _sb) & (yy >= 470) & (yy <= 604) & ~_skin & (ndi.distance_transform_edt(~_skin) > 4))
S.give('arm_r_upper', _own('torso') & (xx >= _sb) & (yy >= 520) & (yy <= 600) & (xx <= 645) & (ndi.distance_transform_edt(~_skin) > 4))
# the whole rolled cuff is ONE piece with the sleeve, its lower lip and the ink between skin and cuff included: the lip
# used to turn with the forearm and broke off the cuff (jagged double edge at the elbow, idle 40-90)
_brown = (S.RGB[..., 0] - S.RGB[..., 1] > 24) & (S.lum > 34) & _box(648, 660, 692, 681)      # skin in shade above the lower lip
_cuff = (_box(637, 588, 660, 612) | _box(651, 664, 735, 700) | _box(655, 588, 735, 700)) & ~_skin & ~_brown
S.give('arm_r_upper', _cuff & _own('arm_r_lower', 'arm_r_upper'))
# ...and the 1.5 px of skin next to it that hold the cuff ink's soft edge (left on the arm they drew a hairline on the skin)
S.give('arm_r_upper', _own('arm_r_lower') & (ndi.distance_transform_edt(~(_cuff & _own('arm_r_upper'))) <= 1.5) & (xx >= 640))
S.give('arm_r_upper', _own('arm_r_lower') & (ndi.distance_transform_edt(~(_cuff & _own('arm_r_upper'))) <= 3.6) & (S.lum < 92) & (xx >= 644) & ((yy < 660) | (xx > 692)))
_sp = _own('arm_r_upper') & (xx < 626) & (yy > 560)
S.give('arm_r_lower', _sp & (ndi.distance_transform_edt(~_skin) <= 4)); S.give('torso', _sp & (ndi.distance_transform_edt(~_skin) > 4))
# forearm: its skin and 4 px of ink; the jacket's dark beyond that is the shadow piece's (below), not a wedge on the arm
_w = _own('arm_r_lower') & (ndi.distance_transform_edt(~_skin) > 4.6) & (yy >= 625) & (xx <= 645)
S.give('torso', _w)
_w2 = _own('arm_r_lower') & (ndi.distance_transform_edt(~_skin) > 3.4) & (yy < 607) & (yy > 560) & (xx >= 600)
S.give('torso', _w2 & (xx < _sb)); S.give('arm_r_upper', _w2 & (xx >= _sb))
# the dark at the sleeve's lower corner is the crease's, behind the forearm (on the sleeve it cut a step into the forearm's top edge)
S.crease = _own('arm_r_upper') & _box(624, 560, 643, 606) & (ndi.uniform_filter(S.lum, 3) < 26) & (ndi.distance_transform_edt(~_skin) < 40)
S.crease |= _own('arm_r_upper') & (yy >= 505) & (yy < 561) & (xx < np.interp(yy, [505, 530, 560], [626, 631, 634])) & (ndi.uniform_filter(S.lum, 3) < 30)      # up along the fold, narrowing
S.give('torso', S.crease); S.sb = _sb
S.crease |= _own('torso') & (xx >= _sb) & (xx <= 645) & (yy >= 470) & (yy <= 606) & (ndi.uniform_filter(S.lum, 3) < 40)      # and what the jacket had of it past its own side line
# far wrist: the cut runs through the wrist joint (366, 722) to the outlines' nearest points on both sides, where a turn
# moves the outline along itself (the old vertical cut at x 362 left a spike of ink on both sides, idle 30 / 84)
_wr = (xx - 354) * (706 - 738) - (yy - 738) * (383 - 354)      # > 0: elbow side of the line (354, 738)-(383, 706)
_near_wrist = _box(335, 680, 392, 765) & _own('arm_l_lower', 'hand_l_hip')
S.give('arm_l_lower', _near_wrist & (_wr > 0)); S.give('hand_l_hip', _near_wrist & (_wr <= 0))
# a few skin pixels of the far thumb's root sat on the jacket's corner (orange nub on its outline when the hand moved)
S.give('hand_l_hip', _own('torso') & _box(402, 687, 412, 700) & (S.RGB[..., 0] - S.RGB[..., 1] > 24))
S.report['round6_owner'] = dict(cuff=int(_cuff.sum()), wedge=int(_w.sum()))
# chin | collar: 4 px of the chin's soft edge were all the `neck` layer had (a speck floating under the chin as the head moved), and the
# collar's tip rode on the head
S.give('head_idle', _own('neck') & _box(445, 325, 465, 336)); S.give('torso', _own('head_idle') & _box(455, 333, 474, 345))
# the 1-3 px of trouser shade under the hem's ink line are the trousers', or the hem carries a ledge past their side
S.give('pelvis', _own('torso') & (xx > 560) & (yy >= np.interp(xx, [560, 637], [833.5, 829.5])))
# batch 2 (12-21): inside the armless delivery's hole, the torso pixels within 1.5 px of an arm part are that part's
# ink anti-aliasing -- they go to the arm (ink to the front), so the arm keeps its full outline and the torso under it
# is the delivery (taking them from the delivery instead left a light rim round the arm at rest).
from b2lib import back, nearest_part, ACC
B2 = {'body': 'digger-body-noarms-b', 'face': None, 'blink': 'digger-blink-b'}
# face under the glasses (12-21): NOT from the batch-2 face delivery -- Codex redrew the far eye ~13 px to the side, so
# the narrow rim bands taken from it showed pale ghost rings and a dark fragment of its face edge outside the face.
# The wire is 2-3 px wide on the master: its dark anti-aliasing on the head goes to the glasses (ink to the front),
# and the head under it is inpainted from the head's own pixels (cv2 Telea, radius 3), only inside the face outline
# (the far rim's part past the cheek has background behind it).
import cv2
if B2['body'] and (ACC / f"{B2['body']}-fitted.png").exists():
    _, hole_b = back(B2['body'])
    armm = np.isin(S.owner, [S.idx[n] for n in ('arm_l_lower', 'arm_l_upper', 'hand_l_hip', 'arm_r_lower', 'arm_r_upper', 'hand_r_pinch')])
    d_arm, (iy_, ix_) = ndi.distance_transform_edt(~armm, return_indices=True)
    rim = hole_b & (S.owner == S.idx['torso']) & (d_arm <= 1.5)
    S.owner[rim] = S.owner[iy_[rim], ix_[rim]]
    # round 6: a hand ends where its ink ends. The 2-3 px of jacket it still carried outside the outline (and, at the top of the bowl,
    # stubs of the button and the placket line) made a brown fringe as soon as it moved.
    import digger_arms
    _core = ((_R - _G > 32) & (S.lum > 60)) | ((_sat < 0.31) & (S.lum > 62) & (yy < 680) & (xx > 490) & (xx < 590)) | (_rr <= 0.86)
    S.core = _core
    # dark wedges narrower than 8 px (spoon handle | palm, finger | finger) are part of the hand: too narrow for a piece of cloth of their own
    _dk4 = np.hypot(*np.mgrid[-4:5, -4:5]) <= 4.3; S.nook = np.zeros_like(_core)
    for _h in ('hand_r_pinch', 'hand_l_hip'):
        _hm = _own(_h); S.nook |= ndi.binary_closing(_hm, structure=_dk4) & ~_hm & _own('torso') & (ndi.uniform_filter(S.lum, 3) < 52) & ~((xx < 428) & (yy < 702)); S.owner[S.nook & _own('torso')] = S.idx[_h]
    S.edge = digger_arms.outline(S, ('hand_r_pinch', 'arm_r_lower'), _core), digger_arms.outline(S, ('hand_l_hip', 'arm_l_lower'), _core)
    # past the jacket's side outline there is no jacket: soft-edge pixels of the arms' own ink against the background
    S.give('arm_r_lower', _own('torso') & (xx >= 627) & (yy > 606) & (yy < 678) & (ndi.distance_transform_edt(~_own('arm_r_lower')) <= 5))
    S.give('hand_l_hip', _own('torso') & _box(400, 689, 410, 702))
    S.report['b2_arm_rim_to_arm'] = int(rim.sum())  # the face inside the far rim is cut off by the ring: it stays face
S.build_layers()
# ------------------------------------------------------------------ batch-2 underpaint (12-21)
# Codex batch 2 (cast_brief/inmates_1221/batch2): each accepted delivery is hole-fitted (batch2/tools/fit_hole.py),
# mapped back to the master canvas (b2lib.back) and taken ONLY where a layer in front covers the pixel at rest
# (Split.fill_src), so the assembly stays the master. A hole pixel the delivery paints as background stays empty:
# the placeholder fills below skip every batch-2 hole.
from splitlib import H as CH, W as CW
used = np.zeros((CH, CW), bool)
REV = 'rough-1 (12-21): placeholder fills, pre underpaint batch'
if B2['body'] and (ACC / f"{B2['body']}-fitted.png").exists():
    src, hole = back(B2['body'])
    for n, z in nearest_part(S.owner, S.idx, ['torso', 'pelvis', 'neck'], hole).items():
        # no shadow lift on the visible body (own_too off, 12-22): it bleached the ink's soft outer edge (pale rim and a
        # stair beside the spoon handle and under the near forearm at rest, 4x). The approved shadow stays; the hidden
        # paint under the arm edges continues it (edge_continue, below).
        S.fill_src(n, z, src, tag=f'{n}_b2_body')
    used |= hole
    REV = 'b2 r6 (12-22): batch-2 underpaint, drawn forearm ends, travelling hand shadows'
gl = S.owner == S.idx['glasses']
face_sil = ndi.binary_fill_holes(ndi.binary_closing(S.owner == S.idx['head_idle'], iterations=6))
z_face = gl & face_sil & ~S.has('head_idle')
if z_face.any():
    own_h = S.own('head_idle')
    _, (iy_h, ix_h) = ndi.distance_transform_edt(~own_h, return_indices=True)
    base = S.M[iy_h, ix_h, :3].copy()          # head colours everywhere (no background / hair bleeding in)
    base[own_h] = S.M[own_h, :3]
    filled = cv2.inpaint(np.ascontiguousarray(base[..., ::-1]), z_face.astype(np.uint8) * 255, 3, cv2.INPAINT_TELEA)[..., ::-1]
    newh = S.L['head_idle'].copy()
    newh[z_face, :3] = filled[z_face]; newh[z_face, 3] = 255
    S.clipfill('head_idle', newh)
    S.report['head_idle_inpaint_under_glasses'] = int(z_face.sum())
    used |= z_face
if B2['face'] and (ACC / f"{B2['face']}-fitted.png").exists():
    src, hole = back(B2['face'])
    S.fill_src('head_idle', hole, src, tag='head_idle_b2_face')
    used |= hole
    # under the near forearm the armless jacket edge (x 619) meets the master's edge below the forearm (x 627): ramp
    # it (covered pixels only) so the outline has no 7 px jog when the arm lifts (12-21)
    S.fill_nearest('torso', (xx <= np.interp(yy, [628, 668], [619, 627])) & (xx > 590) & (yy >= 628) & (yy <= 668),
                   tag='torso_edge_ramp_near_forearm', smooth=1.5)
# ------------------------------------------------------------------ placeholder hidden fills (outside the batch-2 holes)
S.fill_nearest('torso', poly([(380, 380), (420, 380), (430, 620), (400, 780), (370, 640)]) & ~used, tag='torso_under_far_sleeve', smooth=3)
S.fill_nearest('torso', poly([(630, 380), (690, 420), (690, 640), (560, 680), (540, 520)]) & ~used, tag='torso_under_near_arm', smooth=3)
S.fill_nearest('torso', poly([(370, 660), (500, 660), (500, 800), (370, 800)]) & ~used, tag='torso_under_hip_hand', smooth=3)
S.fill_nearest('head_idle', ndi.binary_dilation(S.owner == S.idx['glasses'], iterations=2) & ~used, tag='face_under_rims', smooth=1.5)
S.fill_nearest('neck', poly([(450, 260), (565, 260), (565, 420), (450, 420)]) & ~used, tag='neck_under_head_collar', smooth=3)
S.fill_nearest('pelvis', poly([(380, 760), (660, 760), (660, 840), (380, 840)]) & ~used, tag='pelvis_under_hem', smooth=3)
for n, hj in (('leg_l_upper', J['hipL']), ('leg_r_upper', J['hipR'])):
    S.fill_nearest(n, (np.hypot(xx - hj[0], yy - hj[1]) < 110) & (yy > 760), tag=f'{n}_under_pelvis', smooth=3)
S.master_under('leg_l_upper', 'leg_l_lower', 36)
S.master_under('leg_r_upper', 'leg_r_lower', 36)
S.master_under('leg_l_lower', 'foot_l', 20)
S.master_under('leg_r_lower', 'foot_r', 20)
# (12-22) the forearms carry NO copy of the sleeve under the cuff: it stuck out when the elbow turned. Skin goes on instead, below.
S.master_under('arm_l_lower', 'hand_l_hip', 20)
S.master_under('arm_r_lower', 'hand_r_pinch', 20)
# under the far hand the forearm narrows with the distance from the wrist, or its copy of the hand's outline comes out as a second line
_past = -_wr / np.hypot(706 - 738, 383 - 354); _arm = _own('arm_l_lower', 'hand_l_hip')
_in = ndi.distance_transform_edt(_arm) - np.clip((_past - 1) * .5, 0, 7)
_z = _own('hand_l_hip') & (S.L['arm_l_lower'][..., 3] > 0) & (_past > 1)
S.L['arm_l_lower'][..., 3] = np.where(_z, np.minimum(S.L['arm_l_lower'][..., 3], np.clip(_in, 0, 1) * 255), S.L['arm_l_lower'][..., 3]).round().astype(np.uint8)
S.underlap(px=8, skip=('arm_r_upper', 'arm_r_lower', 'arm_l_lower', 'arm_l_upper'), keep_out={n: used for n in ('torso', 'pelvis', 'neck', 'head_idle')})
S.L['torso'][S.covered('torso') & (xx < 472) & (yy > 300) & (yy < 333)] = 0      # the collar's tip has nothing above it: 8 px of it stuck out under the chin
# hidden edges that become the silhouette when the part in front moves (12-21 b2 motion check, gaze_dud / react_small /
# gaze): the cut edges of hidden fills were the owner map's stair steps with no ink -- ragged, light-edged slivers.
# Last (after master_under / underlap, which would regrow them): the hidden part's outline is smoothed (gaussian
# sigma 1.6 of its mask, only hidden pixels change; added pixels take the nearest colour), anti-aliased, and inked in a
# 2.6 px band inside it. Only pixels a front layer covers solidly at rest change, so the assembly stays the master.
import fills as FL
def hidden_contour(n, zone, sigma=1.6, band=2.6, ink=True):
    L = S.L[n]
    front = np.zeros(L.shape[:2], np.float32)
    for m in S.ORDER[S.idx[n] + 1:]:
        front = np.maximum(front, S.L[m][..., 3].astype(np.float32))
    hid = S.covered(n) & zone & (front >= 250)
    m0 = L[..., 3] >= 128
    ms = ndi.gaussian_filter(m0.astype(np.float32), sigma) > 0.5
    m1 = np.where(hid, ms, m0)
    din = ndi.distance_transform_edt(m1) - ndi.distance_transform_edt(~m1) - 0.5
    add = hid & m1 & ~m0
    Lf = FL.nearest_fill(L, add, L[..., 3] == 255) if add.any() else L.copy()
    if ink:
        cov = np.clip(1.0 - np.abs(din - 1.3) / (band / 2), 0, 1).astype(np.float32)
        Lf = FL.add_ink(Lf, cov, within=hid & m1)
    Lf = Lf.astype(np.float32)
    a_new = np.clip(din + 0.5, 0, 1) * 255
    edge = hid & (np.abs(din) < 1.5)
    Lf[..., 3] = np.where(edge, a_new, np.where(hid & ~m1, 0, Lf[..., 3]))
    S.L[n] = np.clip(Lf.round(), 0, 255).astype(np.uint8)
    S.report.setdefault('hidden_contour', {})[n] = dict(changed=int((hid & (m1 != m0)).sum()), edge=int(edge.sum()))
# torso under the near sleeve: the armless delivery ends the jacket at its visible edge (x 619-627), so idle's 1-3 px
# sway of the arm opened a light seam the whole length of the sleeve (idle 0 / 75, 12-21). The jacket goes on behind
# the arm: 14 px of it under the sleeve (nearest of its own visible pixels, softened), no contour (it stays covered in
# the shipping clips; the template's arm-out clips are not his motions).
_d_own = ndi.distance_transform_edt(~S.own('torso'))
_tz = S.covered('torso') & ~S.has('torso') & (_d_own <= 14) & (xx >= 600) & (xx <= 700) & (yy >= 420) & (yy <= 640)
# (round 6: that strip is the crease piece now, digger_arms.side -- on the jacket it stood past its outline when the arm moved off)
# cut lines of a front part over the part behind (wrist over forearm, cuff over forearm): the owner map's stair steps;
# when the joint bends they read as a jagged seam (react_small wrist, gaze far cuff). Smoothed (sigma 1.6) and
# anti-aliased within 4 px of the cut, only taking pixels away and only where the part behind holds the master's own
# pixel (master_under), so the assembly is unchanged.
def smooth_cut(f, b, band=4, sigma=1.6):
    of, ob = S.own(f), S.own(b)
    cut = of & ndi.binary_dilation(ob)
    Bl = S.L[b].astype(int)
    safe = ndi.binary_dilation(cut, iterations=band) & (Bl[..., 3] == 255) & (np.abs(Bl[..., :3] - S.M[..., :3].astype(int)).max(-1) < 8)
    m0 = S.L[f][..., 3] >= 128
    ms = ndi.gaussian_filter(m0.astype(np.float32), sigma) > 0.5
    m1 = m0 & (ms | ~safe)
    din = ndi.distance_transform_edt(m1) - ndi.distance_transform_edt(~m1) - 0.5
    a = S.L[f][..., 3].astype(np.float32)
    a = np.where(safe, np.minimum(a, np.clip(din + 0.5, 0, 1) * 255), a)
    S.L[f][..., 3] = np.clip(a.round(), 0, 255).astype(np.uint8)
    S.report.setdefault('smooth_cut', {})[f'{f}>{b}'] = int((safe & (m1 != m0)).sum())
for _f, _b in (('hand_r_pinch', 'arm_r_lower'), ('hand_l_hip', 'arm_l_lower')):
    smooth_cut(_f, _b)
# see-through streaks inside hidden paint (12-21 scan: alpha 0-249 rows between opaque pixels, left where an edge used
# to be -- fill_nearest only fills empty pixels; the torso's x 622 / y 560-590 streak was the light seam beside the
# near sleeve in idle). Solid, nearest own colour, only under a fully opaque front.
def _front_alpha(n):
    f = np.zeros(S.L[n].shape[:2], np.float32)
    for m in S.ORDER[S.idx[n] + 1:]:
        f = np.maximum(f, S.L[m][..., 3].astype(np.float32))
    return f
def solidify(n):
    op = S.L[n][..., 3] >= 250
    g = ndi.binary_closing(op, structure=np.ones((3, 3)), iterations=2) & ~op & S.covered(n) & (_front_alpha(n) >= 250)
    S.L[n] = FL.nearest_fill(S.L[n], g, op)
    S.report.setdefault('solidified', {})[n] = int(g.sum())
for _n in ('torso', 'arm_r_lower', 'arm_l_lower', 'pelvis', 'leg_l_upper', 'leg_r_upper', 'leg_r_lower'):
    solidify(_n)
# the torso's hidden paint just under each arm part's edge carries on the visible side's colour (the approved contact
# shadow), fading to the delivery over 10 px: idle's sway shows the shadow continuing, not a light strip (12-22; same
# as split_bruiser.py edge_continue)
def edge_continue(f, b, keep=3.0, depth=10.0, sig=2.0):
    fa = S.L[f][..., 3] >= 250
    din = ndi.distance_transform_edt(fa)
    dout = ndi.distance_transform_edt(~(S.L[f][..., 3] > 0))
    cut = S.own(f) & ndi.binary_dilation(S.own(b), iterations=2)
    Lb = S.L[b].astype(np.float32)
    zone = ndi.binary_dilation(cut, iterations=int(depth) + 2) & fa & (din >= 1) & (din <= depth) & (Lb[..., 3] == 255) \
        & S.covered(b) & (_front_alpha(b) >= 250)
    src = S.own(b) & (dout >= 1) & (dout <= 4) & (Lb[..., 3] == 255) & ndi.binary_dilation(cut, iterations=6)
    w = ndi.gaussian_filter(src.astype(np.float32), sig)
    sm = np.stack([ndi.gaussian_filter(Lb[..., c] * src, sig) / (w + 1e-6) for c in range(3)], -1)
    nf = FL.nearest_fill(S.L[b], zone, src)[..., :3].astype(np.float32)
    t = np.clip(w / 0.2, 0, 1)[..., None]
    col = t * sm + (1 - t) * nf
    k = np.clip(1.0 - (din - keep) / (depth - keep), 0, 1)[..., None]
    rgb = np.where(zone[..., None], k * col + (1 - k) * Lb[..., :3], Lb[..., :3])
    S.L[b][..., :3] = np.clip(rgb.round(), 0, 255).astype(np.uint8)
    S.report.setdefault('edge_continue', {})[f'{f}>{b}'] = int(zone.sum())
for _f in ('arm_r_upper', 'arm_l_upper'):      # hands and forearms: clean jacket + a shadow that travels (round 6, below)
    edge_continue(_f, 'torso')
# shoulders: the cut runs beside the drawn seam, so the jacket's cloth and its top outline go on under the sleeve up to that seam (a
# light nick in the outline at the cut, idle 30-60: done last, below, or build() clears it); far armpit: no jacket left of its own side line (a black drip, idle 84)
S.L['torso'][S.covered('torso') & (yy >= 500) & (yy <= 535) & (xx < 389 - (516 - yy) * .22)] = 0
# hips under the jacket: straight up from the trousers' own two sides below the hem (each column's first visible pixel, continued: the hem's shade), or a step and a
# strip of trousers show beside the hem when he sways (idle 60-91)
_vis = S.own('pelvis') & (yy >= 826) & (yy <= 842); _r0 = np.where(_vis.any(0), _vis.argmax(0), 0)
_Lp = S.L['pelvis']; _zone = (S.owner != S.idx['pelvis']) & S.SOLID & (yy >= 814) & (xx > 396 + (836 - yy) * .5) & (yy < _r0[None, :]) & (_r0 > 0)[None, :]
_Lp[S.covered('pelvis') & (yy < 840)] = 0
_Lp[_zone] = S.M[_r0[xx[_zone]], xx[_zone]]
_ll = S.L['leg_l_upper']; _ll[S.covered('leg_l_upper') & (yy < 840) & (_Lp[..., 3] < 250)] = 0
S.report['pelvis_up_from_hem'] = int(_zone.sum())
# `neck` owns nothing on this figure (the throat is on the torso): a small patch of throat skin behind the torso keeps the kit's slot filled
S.L['neck'][...] = 0; _np = _box(500, 352, 515, 367); S.L['neck'][_np] = S.M[_np]
EXTRA = digger_arms.build(S, used, back(B2['body'])[0], back(B2['body'])[1])      # round 6: forearms, jacket under the arms, travelling shadows
S.decontaminate()
S.tidy()
digger_arms.unmix_edges(S, EXTRA)
for _n, _z in (('arm_l_upper', _box(373, 380, 400, 440)), ('arm_r_upper', _box(634, 380, 647, 420))):
    _z = _z & S.own(_n) & S.SOLID; S.L['torso'][_z] = S.M[_z]
S.write(J, REV, extra=EXTRA)
# hidden pixels that are the master's own pixel (master_under at the knees/elbows/wrists, knee corners) are real paint
# too: batch 4 must not order paint for them (12-21)
for _n in S.ORDER:
    _Ln = S.L[_n].astype(int)
    used |= S.covered(_n) & (_Ln[..., 3] == 255) & (np.abs(_Ln[..., :3] - S.M[..., :3].astype(int)).max(-1) <= 3)
np.save(S.D / 'b2_used.npy', used)   # pixels painted from deliveries / real fills (expose follow-up)
if used.any():   # the batch-2 master: the original with the batch-2 bands beside the arms
    from splitlib import save
    save(_M0, S.D / 'approved' / 'full_b2.png')
    save(S.M, S.D / 'approved' / 'full_b3.png')   # + the closed crease and its ink: what the composite matches now
# head_blink (stand34 swap drawing of the head slot): the finished head_idle with the eye openings from the blink
# delivery -- the blink hole minus the face hole (the rims and wire, painted in both) is the two eye openings
if B2['blink'] and (ACC / f"{B2['blink']}-fitted.png").exists():
    from splitlib import save
    bsrc, bhole = back(B2['blink'])
    # the two eye openings as ordered (order2_inputs.py): near (482, 244) 11x6, far (444, 247) 6x5, +2 px
    eyes = ((((xx - 482) / 13.0) ** 2 + ((yy - 244) / 8.0) ** 2) <= 1) | ((((xx - 444) / 8.0) ** 2 + ((yy - 247) / 7.0) ** 2) <= 1)
    hb = S.L['head_idle'].copy()
    take = eyes & (bsrc[..., 3] > 0) & (hb[..., 3] > 0)
    hb[take, :3] = bsrc[take, :3]
    save(hb, S.D / 'layers' / 'head_blink.png')
    S.report['head_blink_eye_px'] = int(take.sum())
    json.dump(S.report, open(S.D / 'split_report.json', 'w'), indent=1)
