#!/usr/bin/env python3
"""Hard Time 刺青拳手 THE BRUISER — rough split of master B (Stone 12-21) for spine-motion-kit's boxing template.
  /Applications/anaconda3/bin/python3 -I tools/split_bruiser.py   -> bruiser/layers + layers.json + joints.json + ...

Rough pass (advisor 12-21): ownership by hand polygons (ink-bounded pieces where the master has an outline), hidden
areas filled with the part's own nearest colour as PLACEHOLDERS, so the kit can run and the exposure list for the
one underpaint batch can be collected. Nothing here is final art.

Limbs are named by ROLE in the template (punch drives arm_front_*): front = the lead arm on picture-right (fist
forward at x 790), back = the guard arm on picture-left (fist at the chin). Depth is the master's, not the
template's: the guard arm is the NEAR arm, so all three of its parts are in front of the torso (fist in front of the
head too); the lead upper arm is behind the chest (the tank top's edge runs over it), its forearm and fist in front.
Legs: back = picture-left, front = picture-right. The tied shirt (knot, both sleeves, the tail) is pelvis, in front
of both thighs."""
import json, sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
from scipy import ndimage as ndi
from splitlib import poly, outlined
from castsplit import Split, perp_cut, yy, xx

ORDER = [  # back to front
    'arm_front_upper',
    'leg_back_upper', 'leg_back_lower', 'leg_front_upper', 'leg_front_lower',
    'pelvis', 'neck', 'torso', 'head',
    'arm_front_lower', 'fist_front',
    'arm_back_upper', 'arm_back_lower', 'fist_back',
]

J = {  # canvas px, y down (eyeballed on 20 px grid crops 12-21; the kit report checks them)
    'hip': (430, 800), 'waist': (445, 660), 'neckBase': (445, 318), 'headBase': (462, 240), 'headTop': (478, 82),
    'shoulderF': (600, 335), 'elbowF': (722, 548), 'wristF': (790, 392),
    'shoulderB': (300, 318), 'elbowB': (258, 532), 'wristB': (405, 352),
    'hipF': (515, 815), 'kneeF': (650, 1090), 'ankleF': (682, 1350),
    'hipB': (345, 815), 'kneeB': (245, 1098), 'ankleB': (185, 1358),
}

S = Split('bruiser', ORDER)
# deliberate rest change (12-22 b4): the master fills the slot between the hanging sleeve tip and the back thigh (y 900-920)
# with a flat-bottomed dark patch. Whichever layer keeps it shows a black tab the moment the thigh moves (idle 25, punch).
# It is background now: the sleeve ends on its own ink, the thigh on its own ink, both anti-aliased.
_ty = [850, 858, 870, 880, 890, 902, 920, 935, 955]; _tx = [248.0, 245.0, 239.0, 234.0, 230.0, 225.0, 217.5, 212.0, 205.5]
TAIL_X = np.interp(yy, _ty, _tx)                      # outer edge of the sleeve tip's right ink line
_slot = (yy >= 896) & (yy <= 921) & (xx > TAIL_X - 1) & (xx < 227)
_cov = np.maximum(np.clip(TAIL_X - xx + 0.5, 0, 1), np.clip(xx - 225.5 + 0.5, 0, 1))
_ch = _slot & (_cov < 1) & (S.M[..., 3] > 0)
S.M[_ch, 3] = np.round(_cov[_ch] * 255).astype(np.uint8); S.M[_ch, :3] = (14, 9, 12); S.M[S.M[..., 3] < 8] = 0
S.A = S.M[..., 3] > 0; S.SOLID = S.M[..., 3] == 255; S.RGB = S.M[..., :3].astype(int)
S.lum = 0.299 * S.RGB[..., 0] + 0.587 * S.RGB[..., 1] + 0.114 * S.RGB[..., 2]
S.report['sleeve_slot_cleared'] = int(_ch.sum())
M, A = S.M, S.A

# ------------------------------------------------------------------ front to back claims
P = {
    'fist_back': [(430, 248), (482, 248), (498, 275), (496, 322), (472, 348), (442, 378), (420, 398), (393, 404), (362, 394),
                  (358, 364), (384, 330), (410, 290)],
    'arm_back_lower': [(360, 376), (442, 384), (448, 402), (392, 472), (338, 562), (300, 578), (248, 574), (222, 545),
                       (208, 482), (226, 455), (275, 438), (330, 400)],
    'arm_back_upper': [(205, 250), (300, 228), (352, 246), (384, 300), (372, 378), (275, 438), (208, 478), (198, 400), (204, 300)],
    'fist_front': [(728, 242), (852, 242), (852, 332), (832, 410), (758, 410), (732, 332)],
    'arm_front_lower': [(706, 424), (758, 378), (834, 398), (812, 502), (782, 562), (735, 584), (712, 560), (708, 500)],
    'head': [(415, 68), (545, 68), (585, 150), (585, 272), (478, 266), (462, 226), (445, 190), (418, 150)],
}
# outlined() (ink-bounded pieces) does not work on this master: the outlines between overlapping parts are not
# closed rings, so the non-ink pieces are the whole body and nothing is 'mostly inside' (first run 12-21: torso and
# guard upper arm got no pixels). Plain polygons; boundaries along the ink lines are placed by hand.
for n in ('fist_back', 'arm_back_lower', 'arm_back_upper', 'fist_front', 'arm_front_lower'):
    S.claim(n, poly(P[n]))
S.claim('head', poly(P['head']))
# torso: tank top, chest skin, both trapezius tops and the left strap; its right edge runs over the lead upper arm
S.claim('torso', poly([(296, 232), (382, 222), (470, 262), (560, 272), (604, 300), (622, 350), (614, 642),
                       (560, 662), (296, 662), (286, 560), (330, 420), (372, 300)]))
S.claim('neck', poly([(360, 170), (420, 140), (445, 190), (462, 226), (478, 266), (450, 300), (365, 305), (350, 240)]))
# pelvis: everything from the waist down to the crotch curve, plus the shirt tail and the two hanging sleeves
cut = np.zeros_like(A)
xs = np.array([150, 250, 330, 420, 520, 640, 700]); ys = np.array([860, 852, 832, 818, 830, 800, 790])
cut_y = np.interp(np.arange(1024), xs, ys)
above = (yy < cut_y[None, :]) & (yy >= 620)
S.claim('pelvis', above)
for pp in ([(165, 800), (232, 800), (232, 900), (228, 925), (212, 962), (195, 968), (178, 930), (170, 860)],  # shirt tail
           [(348, 760), (420, 760), (424, 800), (414, 838), (380, 832), (352, 820), (345, 790)],             # left cuff
           [(494, 790), (575, 790), (584, 840), (582, 868), (560, 880), (518, 888), (500, 870), (496, 830)]):  # right cuff
    S.claim('pelvis', poly(pp))
# legs: picture-left = back, picture-right = front; split at the crotch line (420), knees cut by an arc (convex top)
crotch_x = np.interp(yy, [818, 960, 1100], [420, 400, 380])
left = xx < crotch_x
def knee_arc(k, a):  # pixels below a circle through the knee, centred 180 px down the shin axis: rounded top
    d = np.array(a, float) - np.array(k, float); d /= np.linalg.norm(d)
    c = np.array(k, float) + d * 180
    return ((xx - c[0]) ** 2 + (yy - c[1]) ** 2) < 180 ** 2
S.claim('leg_back_lower', left & knee_arc(J['kneeB'], J['ankleB']) & (yy > 1000))
S.claim('leg_front_lower', ~left & knee_arc(J['kneeF'], J['ankleF']) & (yy > 1000))
S.claim('leg_back_upper', left & (yy > 780))
S.claim('leg_front_upper', ~left & (yy > 780))
S.claim('arm_front_upper', poly([(586, 290), (660, 310), (712, 380), (716, 430), (706, 500), (726, 586), (690, 600),
                                 (610, 530), (590, 450), (580, 350)]))
S.rest_to_nearest()
from snap import snap_pair
for a, b in [('fist_back', 'neck'), ('fist_back', 'head'), ('fist_back', 'torso'), ('fist_back', 'arm_back_lower'),
             ('fist_back', 'arm_back_upper'), ('arm_back_lower', 'arm_back_upper'), ('arm_back_lower', 'torso'),
             ('arm_back_upper', 'torso'), ('arm_back_upper', 'neck'), ('arm_front_upper', 'torso'),
             ('arm_front_upper', 'arm_front_lower'), ('arm_front_lower', 'fist_front'), ('fist_front', 'arm_front_upper'),
             ('head', 'neck'), ('torso', 'neck'), ('head', 'torso'), ('torso', 'pelvis'),
             ('pelvis', 'leg_back_upper'), ('pelvis', 'leg_front_upper'), ('leg_back_upper', 'leg_front_upper'),
             ('pelvis', 'leg_back_lower'), ('pelvis', 'leg_front_lower')]:
    snap_pair(S, a, b)
# the undershirt strap and the flame tattoo on the trapezius belong to the torso, not the guard upper arm (12-21,
# order inputs: they rotated with the arm). The cut runs just inside the strap's cream, so the deltoid's own contour
# ink (the dark line along the strap's left edge) stays with the arm, which is drawn in front of the torso.
strap_side = (xx > np.interp(yy, [220, 240, 262, 286, 300, 320], [330, 336, 358, 370, 376, 384])) & (yy < 330)
S.give('torso', strap_side & (S.owner == S.idx['arm_back_upper']))
# the torso polygon reached x 622 and took the inner half of the lead upper arm, tattoo and all (12-21, advisor: a
# tattooed sliver beside the undershirt). The lead upper arm is behind the chest: the torso ends at the undershirt's
# right edge (its ink stays with the torso, the front part); measured on a 2.5x crop.
vest_edge = np.interp(yy, [280, 300, 340, 380, 420, 452, 470, 500, 540, 600], [556, 566, 578, 590, 596, 594, 586, 576, 572, 570])
S.give('arm_front_upper', (xx > vest_edge + 2) & (yy >= 280) & (yy <= 600) & (S.owner == S.idx['torso']))
# lead elbow: the forearm/upper-arm boundary was the polygon's straight vertical at x ~706 through bare skin (punch:
# a straight seam and a fin). It now runs on from the end of the forearm's own inner contour ink (708, 428), bowing
# toward the upper arm, to the elbow's lowest point (712, 576) -- the forearm overlapping the biceps at the crease.
crease_x = np.interp(yy, [428, 460, 500, 540, 576], [708, 698, 692, 698, 712])
S.give('arm_front_lower', (S.owner == S.idx['arm_front_upper']) & (yy >= 428) & (yy <= 576) & (xx >= crease_x))
# the head/neck line ran diagonally THROUGH the ear (snap took the helix's inner ink), so the back half of the ear and
# the skull behind it were neck and stayed behind when the head turned. Head down to the earlobe; the cut behind the
# ear passes just above the top flame of the neck tattoo (6x crop 12-21).
S.give('head', (S.owner == S.idx['neck']) & (yy < np.interp(xx, [395, 401, 412, 428, 446, 470], [196, 195, 188, 190, 199, 205])))
# guard fist: the polygon reached 5-20 px past the fist's own ink outline on the top, right and left (snap could not
# pull it in), so the throat and neck-tattoo skin above the knuckles were fist and sheared across the tattoo when the
# fist follows the head (idle, guardFollow 1). Fist = inside its outline (traced on a 4x crop 12-21, +2 px so the ink
# stays with it); the rest goes back to the neck above the collarbones, the torso below.
_fist_ok = ndi.binary_dilation(poly([(408, 272), (418, 259), (430, 253), (442, 252), (454, 254), (464, 261), (471, 271),
                                     (482, 278), (489, 290), (493, 302), (497, 316), (495, 328), (489, 337), (480, 341),
                                     (472, 348), (442, 378), (420, 398), (393, 404), (362, 394), (358, 364), (384, 330),
                                     (400, 295)]), iterations=2)
_clav = np.interp(xx, [360, 390, 420, 450, 470, 490, 520, 560], [290, 300, 312, 322, 326, 322, 310, 300])
_strap = np.interp(yy, [240, 280, 320], [372, 385, 400])
_bad = (S.owner == S.idx['fist_back']) & ~_fist_ok & (yy < 345)
_nz = (yy < _clav) & (xx > _strap)
S.give('neck', _bad & _nz); S.give('torso', _bad & ~_nz)
S.report['fist_back_overreach_returned'] = int(_bad.sum())
# chin: one smooth line just under the lowest beard hair (6x crop 12-21). Above it everything is head (the snap left
# beard tips on the torso's top edge: black spikes on the collar when the head lifted in punch; giving only the dark
# tips to the head made the edge a zigzag that opened a light line in idle). Below it, head pixels stay head.
chin_y = np.interp(xx, [492, 500, 520, 545, 560, 575], [262, 268, 272, 272, 268, 255])
S.give('head', np.isin(S.owner, [S.idx['torso'], S.idx['neck']]) & (yy <= chin_y) & (xx >= 492) & (xx <= 575))
# crotch (12-21, 3x punch 9): the straight crotch_x split gave the back thigh's inner contour ink below the crotch
# apex to the front leg -- a loose ink strand beside the gap when the legs part. In every row where the gap between
# the legs shows, the front leg's pixels left of the gap are the back leg's.
_gap = (S.M[..., 3] < 128) & (xx >= 380) & (xx <= 520) & (yy >= 840) & (yy <= 1000)
_grows = _gap.any(1)
_gl = np.where(_grows, np.argmax(_gap, 1), 10 ** 6)
_gr = np.where(_grows, _gap.shape[1] - 1 - np.argmax(_gap[:, ::-1], 1), 10 ** 6)
_spur = (S.owner == S.idx['leg_front_upper']) & _grows[:, None] & (xx < _gl[:, None])
S.report['crotch_spur_to_back_leg'] = S.give('leg_back_upper', _spur)
# below the hanging sleeve's tip the jacket kept a 2-3 px tab of the back thigh's outline ink (y 921-935): it hung off
# the sleeve as a dark sliver in celebrate 16/24 (12-21, 5x). The thigh has its own outline under the sleeve. Rows
# 917-920 are the sleeve tip's own bottom ink and stay.
_tab = (S.owner == S.idx['pelvis']) & (yy >= 921) & (yy <= 940) & (xx >= 221) & (xx <= 236)
import os as _os2
_R2 = not _os2.environ.get('R2_OFF')   # R2_OFF=1: skip the 12-21 second-review owner changes (outline audit 'pre')
if _R2:
    S.report['sleeve_tab_to_back_leg'] = S.give('leg_back_upper', _tab)
# lead shoulder (12-21, 12x layer crop): the strap's cream fringe and edge ink at x 588-596, y 360-410 were the lead
# arm's (behind the torso), so in punch a light dashed line rode across the deltoid. Strap colours touching the torso
# go to the torso (the front part, whose edge they are).
_d_t = ndi.distance_transform_edt(S.owner != S.idx['torso'])
_Mi = S.M[..., :3].astype(int)
_cream = (S.lum > 140) & (_Mi[..., 0] - _Mi[..., 2] < 75)
_sf = (S.owner == S.idx['arm_front_upper']) & (yy >= 280) & (yy <= 430) & (xx < 620) & (
    ((_d_t <= 2.5) & ((S.lum < 70) | _cream)) | ((_d_t <= 1.5) & (S.lum < 120)) | ((_d_t <= 2.5) & (S.lum < 120) & (yy <= 415)))
S.report['strap_fringe_to_torso'] = S.give('torso', _sf)
# armpit (12-21, 5x punch 9/15): below the strap the torso owned 3-10 px of the armpit's dark shadow beyond its own
# contour ink (vest_edge + 2), a ragged dark flap off the chest when the arm swings forward. The torso ends on its
# contour ink, traced on the master (outer edge of the lum < 15 line, y 425-486); the dark band beyond is the arm's.
_x_ink = np.interp(yy, [425, 432, 438, 444, 450, 456, 462, 468, 474, 480, 486], [598, 597, 596, 592, 589, 585, 581, 581, 579, 577, 577])
# The cut starts 4 px out at the top and eases in over 12 px (a hard row limit left a jagged top on the arm). At the
# armpit apex (y 477-486) the two contour inks meet in a black wedge: whichever side keeps it shows a tick when they
# part, unless its outline encloses it -- the arm takes it and its underside curve starts at the wedge's left end
# (577, 482). No brightness test: a per-pixel lum < 70 cut speckled the arm's edge (12-21 3x).
_x_cut = _x_ink + 4.0 * np.clip(1 - (yy - 436) / 12.0, 0, 1) ** 2
_pit = (S.owner == S.idx['torso']) & (yy >= 436) & (yy <= 486) & (xx > _x_cut + 0.5) & (xx < 612)
S.report['armpit_shadow_to_arm'] = S.give('arm_front_upper', _pit)
# guard forearm: its claim polygon reached 15-28 px past the forearm's right ink line onto the vest (y 386-476), so a
# wedge of ribbed vest swung with the arm in hit/idle_weave (12-21 hit 6: light strip with the polygon's jag). The
# forearm keeps its ink and the dark shadow core beside it (to lum 95, at most 8 px: a static dark core would stay
# behind as a ghost outline); the vest beyond goes back to the torso along a smoothed line.
_ia = S.idx['arm_back_lower']; _rows = np.arange(384, 479); _xb = []
for _y in _rows:
    _xr = np.where(S.owner[_y] == _ia)[0].max()
    _xi = _xr - 34 + int(np.argmin(S.lum[_y, _xr - 34:_xr + 1]))
    _w = 2
    while _w < 8 and S.lum[_y, _xi + _w + 1] < 95:
        _w += 1
    _xb.append(_xi + _w)
_xb = ndi.gaussian_filter1d(ndi.median_filter(np.array(_xb, float), 7), 2.0)
_xbm = np.full(S.owner.shape[0], 1e9); _xbm[_rows] = _xb
_vw = (S.owner == _ia) & (xx > _xbm[:, None] + 0.5)
if _R2:
    S.report['guard_forearm_vest_to_torso'] = S.give('torso', _vw)
# the same at the elbow: the forearm's claim reached ~20 px below its lower outline (the ink from (362, 521) to
# (297, 561)), taking the vest's shadow and its left outline under the elbow. idle's bob carried that vest with the
# arm: a stair edge on the vest at rest-adjacent frames and the upper arm's hidden edge as a dashed line (idle 25,
# 12-21). Below the ink's lower edge (centre + 2 px, measured at 6x on the approved master) goes to the torso.
# left of x 297 the outline turns along the elbow tip's own bottom ink (rows 564-568 at x 270-290); a flat 568 there
# left a 7x6 px vest tab on the forearm (layer colours, idle 25)
_cxs = np.array([284.0, 290.0, 297.5, 303.3, 310.0, 320.0, 330.0, 340.0, 350.0, 362.0])
_cys = np.array([567.0, 565.0, 560.0, 556.7, 552.5, 547.5, 541.7, 535.8, 530.0, 522.0])
_yb = np.interp(xx, _cxs, _cys) + 2.0
_ew = (S.owner == _ia) & (yy > _yb + 0.5) & (xx >= 284) & (xx <= 362) & (yy <= 600)
if _R2:
    S.report['guard_elbow_vest_to_torso'] = S.give('torso', _ew)
# guard upper arm, armpit side (y 272-336): the arm owned 3-5 px of the vest's cream armhole rim beyond its ink line;
# celebrate turns that side outward and it showed as a pale band along the arm's outline at 1:1 (12-21). The arm
# keeps its ink and one anti-aliased pixel; the rim goes to the torso (same fix as the lead arm's strap fringe).
_iu = S.idx['arm_back_upper']
_Mi = S.M[..., :3].astype(int); _sat = _Mi.max(-1) - _Mi.min(-1)
_dt = ndi.distance_transform_edt(S.owner != S.idx['torso'])
_creamU = (S.owner == _iu) & (S.lum > 135) & (_sat < 75) & (_dt <= 7) & (yy < 345)     # skin is orange (sat > 75)
_seed = _creamU & (_dt <= 1.5)
_rimU = ndi.binary_propagation(_seed, mask=_creamU, structure=np.ones((3, 3)))
if _R2:
    S.report['guard_upper_rim_to_torso'] = S.give('torso', _rimU)
# the guard fist's / forearm's outline ink that fell on the upper arm's side of their claim polygons (a straight chord
# through the ink): a dotted dark row on the upper arm once the fist lifts (celebrate 12, 5x; 66 px). To the part in
# front whose outline it is; the upper arm's hidden outline there is inked by hidden_contour below.
_fo = np.isin(S.owner, [S.idx['fist_back'], S.idx['arm_back_lower']])
_dfo, (_fy, _fx) = ndi.distance_transform_edt(~_fo, return_indices=True)
_dots = (S.owner == _iu) & (S.lum < 70) & (_dfo <= 2.0) & (yy >= 330) & (yy <= 400) & (xx >= 340) & (xx <= 385)
if _R2:
    S.owner[_dots] = S.owner[_fy[_dots], _fx[_dots]]
    S.report['guard_upper_dots_to_front'] = int(_dots.sum())
# ---- batch-4 round (12-22), seen at 3x on punch 9/12, idle 25, hit 8 ----
# 1) the sleeve cuff's lower right corner was cut off by the straight hip line and stayed on the thigh; the sleeve tip owns up
#    to its own ink, the dark side of the slot belongs to the thigh
_pv, _lb = S.idx['pelvis'], S.idx['leg_back_upper']
_cuff = poly([(243, 846), (273, 844), (271, 856), (269, 866), (266.5, 868.5), (260, 867), (250, 863), (243, 859)])
_tipz = (yy >= 850) & (yy <= 957) & (xx >= 170) & (xx <= TAIL_X)
S.report['cuff_corner_to_jacket'] = S.give('pelvis', (S.owner == _lb) & (_cuff | _tipz))
S.report['slot_side_to_thigh'] = S.give('leg_back_upper', (S.owner == _pv) & (yy >= 859) & (yy <= 957) & (xx > TAIL_X) & (xx < 262) & ~_cuff)
# 2) the skin between the deltoid and the strap is shoulder, not arm: it turned with the guard arm and opened background
#    along the strap (punch). Cut along the deltoid's crease; the arm's edge is feathered over it below.
CREASE_Y = np.interp(xx, [308, 312, 320, 330, 345, 357, 364], [252, 255, 260, 264.5, 267.5, 271, 276])
S.report['shoulder_skin_to_torso'] = S.give('torso', (S.owner == S.idx['arm_back_upper']) & (yy < CREASE_Y) & (xx >= 311) & (xx <= 364) & (yy >= 222))
# 3) the throat right of the guard fist was torso, cut from the neck by a vertical line through bare skin (x 498). Neck up
#    to the strap's inner ink and down to the collarbone crease.
_thr = (S.owner == S.idx['torso']) & (xx >= 488) & (yy >= 262) & (yy <= 312) & \
    (xx < np.interp(yy, [262, 268, 272, 283, 298, 312], [514, 518, 522.5, 528.5, 532.5, 534.5]))
S.report['throat_to_neck'] = S.give('neck', _thr)
# 4) the guard fist kept 4-6 px of throat skin outside its own ink (a serrated skin rim round the fist whenever it moves):
#    peel from the outside to the ink
_ff = S.owner == S.idx['fist_back']; _bodyp = np.isin(S.owner, [S.idx[n] for n in ('neck', 'torso', 'head')])
_near = ndi.distance_transform_edt(~_bodyp) <= 9
_can = _ff & _near & (S.lum > 62)
_peel = ndi.binary_propagation(_can & ndi.binary_dilation(_bodyp), mask=_can)
_peel = ndi.binary_opening(_peel, iterations=1) | (_peel & ndi.binary_dilation(_bodyp, iterations=2))
S.give('neck', _peel & _nz); S.give('torso', _peel & ~_nz)
S.report['fist_skin_rim_peeled'] = int(_peel.sum())
# 5) lead elbow: the forearm in front owns its whole inner contour ink (left edge traced at 10x), the biceps keeps its own
#    contour up to the notch (710, 436) -- its last 10 px were on the forearm and stood up as a spike when the elbow opened
#    (idle 1.2 s, 111 deg). Below the ink's end (506) the cut runs through skin to the point of the elbow straight under the
#    pivot, where the outline barely moves; feathered below.
_af, _au = S.idx['arm_front_lower'], S.idx['arm_front_upper']
ELB_Y = [414, 424, 431, 436, 437, 442, 448, 455, 460, 466, 474, 483, 493, 502, 506, 520, 540, 560, 580]
ELB_X = [705.5, 709, 710.5, 711, 709, 706.5, 702.5, 699, 696.5, 694.5, 692.3, 690.8, 690.5, 691, 692, 694.5, 700, 709.5, 720]
_ex = np.interp(yy, ELB_Y, ELB_X); _ez = (yy >= 414) & (yy <= 582) & (xx >= 680) & (xx <= 730)
S.report['elbow_to_upper'] = S.give('arm_front_upper', _ez & (S.owner == _af) & (xx < _ex))
S.report['elbow_to_fore'] = S.give('arm_front_lower', _ez & (S.owner == _au) & (xx >= _ex))
# 5b) the shoulder line's first 10 px of ink, right under the beard, went to the head with the chin cut and hung off the
#     beard as black spikes when the head lifts: back to the torso (beard bottom traced at 6x)
_beard = np.interp(xx, [505, 512, 522, 530, 540, 550], [268.5, 267.5, 267.3, 268.8, 270.5, 271])
S.report['shoulder_ink_from_head'] = S.give('torso', (S.owner == S.idx['head']) & (yy > _beard) & (xx >= 516) & (xx <= 548) & (yy <= 276))
# 6) lead shoulder: like the guard one, the skin between the strap and the deltoid's top is shoulder (torso), joined to the arm
#    by a feather; as the arm's it rose above the strap when the arm came down (idle 0.48 s). Below it the arm goes right up
#    to the strap's ink (a 6 px skin rim used to stay on the vest).
_sx = np.interp(yy, [284, 288, 295, 307, 320, 337, 355, 362], [553.5, 555, 557.5, 562.5, 569, 577.5, 585.5, 588.5])
SH_PATCH = poly([(545, 270), (560, 282), (574.5, 298), (577, 304), (572, 313), (567, 321), (556, 300)])
S.report['shoulder_patch_to_torso'] = S.give('torso', (S.owner == S.idx['arm_front_upper']) & SH_PATCH)
S.report['shoulder_rim_to_arm'] = S.give('arm_front_upper', (S.owner == S.idx['torso']) & (yy >= 296) & (yy <= 362) & (xx > _sx) & (xx < 620) & ~SH_PATCH)
# 6b) the corner where the vest's left outline meets the guard elbow: 6 px of the vest's ink and cream sat on the forearm
_ec = (S.owner == S.idx['arm_back_lower']) & (yy >= 556) & (yy <= 575) & (xx >= 293) & (xx <= 306) & (yy > 569 - (xx - 289) * 0.91)
_cr = (S.owner == S.idx['arm_back_lower']) & (yy >= 480) & (S.lum > 112) & (S.RGB.max(-1) - S.RGB.min(-1) < 90) & (ndi.distance_transform_edt(S.owner != S.idx['torso']) <= 2.5)
S.report['elbow_corner_to_vest'] = S.give('torso', _ec | _cr)
# torso and neck show on BOTH sides of the guard arm (the strap, trapezius tattoo and throat above and right of the
# fist): those pieces are theirs. Moving them to the biggest neighbour (rough-1/b2, 5655 px) put the strap, the tattoo
# and the throat on fist_back, so they slid with the fist (12-21 b2 review).
S.clean_fragments(min_keep=0, skip=('torso', 'neck'))
_moved = S.report['fragments_moved']
S.clean_fragments(min_keep=200, skip=tuple(n for n in S.ORDER if n not in ('torso', 'neck')))   # specks < 200 px still go
S.report['fragments_moved'] += _moved
from scipy import ndimage as _ndi
for _n in ('torso', 'neck'):
    _lab, _k = _ndi.label(S.owner == S.idx[_n])
    S.report[f'{_n}_visible_pieces'] = sorted([int(v) for v in _ndi.sum(np.ones_like(_lab), _lab, range(1, _k + 1))], reverse=True)[:8]
# ------------------------------------------------------------------ batch 2 (12-21)
# Accepted Codex batch-2 underpaint (cast_brief/inmates_1221/batch2), hole-fitted and mapped back (b2lib.back); taken
# only where a layer in front covers the pixel at rest (Split.fill_src) -- see split_digger.py for the three lessons:
# the arm-edge anti-aliasing goes to the arm, the body's own band beside the arm only gets its shadow lifted, and the
# underlap must not streak past a delivered outline.
from b2lib import back, nearest_part, ACC
from scipy import ndimage as ndi
from splitlib import H as CH, W as CW
B2 = {'body': 'bruiser-body-noarms-a', 'upper': 'bruiser-upper-arms-a', 'trousers': 'bruiser-trousers-a'}
have = {k: bool(v) and (ACC / f'{v}-fitted.png').exists() for k, v in B2.items()}
GUARD = ('arm_back_upper', 'arm_back_lower', 'fist_back')
if have['body']:
    _, hole_b = back(B2['body'])
    armm = np.isin(S.owner, [S.idx[n] for n in GUARD])
    d_arm, (iy_, ix_) = ndi.distance_transform_edt(~armm, return_indices=True)
    rim = hole_b & np.isin(S.owner, [S.idx[n] for n in ('torso', 'neck', 'head')]) & (d_arm <= 1.5)
    if _R2:   # the vest's cream armhole rim is not arm anti-aliasing (12-21 celebrate pale band); only there -- along the
        # forearm and fist the ring stays the arm's (the 'pale line left on the body' lesson)
        rim &= ~((S.lum > 135) & (_sat < 75) & (yy < 345) & (ndi.distance_transform_edt(S.owner != S.idx['arm_back_upper']) <= 3))
    # the forearm's / fist's ink fades over ~3 px into a contact shadow on the vest: lifting those pixels to the vest
    # left a hard pale edge along the guard forearm at rest (1:1, 12-22). The dark ones (lum < 110) within 3 px go to
    # the arm with its ink (12-22).
    _fa = np.isin(S.owner[iy_, ix_], [S.idx['arm_back_lower'], S.idx['fist_back']])
    rim &= ~((S.owner == S.idx['torso']) & (S.lum > 112) & (_sat < 85))      # clean vest beside the ink is not the ink's anti-aliasing: it rode on the forearm as a pale dotted line (idle 0.48 s, 12-22)
    rim |= hole_b & (S.owner == S.idx['torso']) & (d_arm <= 3.0) & (S.lum < 110) & _fa
    S.owner[rim] = S.owner[iy_[rim], ix_[rim]]
    S.report['b2_arm_rim_to_arm'] = int(rim.sum())
    # the dark rule above also caught the neckline's thin seams where they run into the wrist: 3-8 px chips of collar that
    # rode on the fist (punch 0.36 s, 12-22). What stands out of the arm's smooth outline goes back.
    _am = np.isin(S.owner, [S.idx['arm_back_lower'], S.idx['fist_back']])
    _yy, _xx = np.mgrid[-5:6, -5:6]; _disk = _yy ** 2 + _xx ** 2 <= 25
    _sp = _am & ~ndi.binary_opening(_am, structure=_disk) & (yy >= 325) & (yy <= 590) & (ndi.distance_transform_edt(S.owner != S.idx['torso']) <= 6)
    S.report['collar_chips_to_torso'] = S.give('torso', _sp)
S.build_layers()
used = np.zeros((CH, CW), bool)
keep_out = {}
REV = 'rough-1 (12-21): placeholder fills, pre underpaint batch'
if have['body']:
    src, hole = back(B2['body'])
    # Delivered pixels only where the GUARD ARM covers the body at rest (what the order was for). Under the head the
    # delivery repeats its own head -- an ear and beard strands landed on the neck and torso in the first b2 run.
    # The split is anatomical, not nearest-pixel: head above the delivered jaw line (measured on the delivery at 4x),
    # neck in its column above the neck joint, torso for the rest (the trapezius had gone to the neck).
    under_arm = np.isin(S.owner, [S.idx[n] for n in GUARD])
    zb = hole & under_arm
    jaw_y = np.interp(xx, [430, 440, 460, 480, 500, 520, 560], [222, 228, 240, 252, 262, 268, 272])
    # neck down to the collarbones (the delivery's throat meets the clavicles at y ~300-326), right of the strap's
    # inner edge; below / left of that the torso (upper chest, vest neckline, strap, trapezius)
    clav_y = np.interp(xx, [360, 390, 420, 450, 470, 490, 520, 560], [290, 300, 312, 322, 326, 322, 310, 300])
    strap_in = np.interp(yy, [240, 280, 320], [372, 385, 400])
    zh = zb & (yy <= jaw_y) & (xx >= 455)
    zn = zb & ~zh & (yy < clav_y) & (xx > strap_in) & (xx < 540)
    zt = zb & ~zh & ~zn
    # the neck runs on 12 px under the torso's collarbone edge (it is behind the torso; a joint needs overlap)
    zn = zn | (zb & ~zh & (yy < clav_y + 12) & (xx > strap_in) & (xx < 540))
    for n, z in (('head', zh), ('neck', zn), ('torso', zt)):
        # + the layer's own pixels in the hole band: only their shadow is lifted (own_too)
        # no shadow lift on the visible body (own_too off, 12-22): lifting the guard arm's contact shadow left a hard pale
        # edge along the forearm at rest (1:1 on every idle/punch/hit frame); it was only for celebrate, which is not
        # shipped and gets the raise-a swap. The approved shadow stays; hidden paint under the edge continues it (below).
        S.fill_src(n, z, src, tag=f'{n}_b2_body')
        keep_out[n] = zb
    used |= zb
    REV = 'b2 (12-21): batch-2 underpaint where delivered, placeholder fills elsewhere'
import fills as FL
import os as _os
_PRE = {}
if _os.environ.get('ALPHA_DIFF'):          # outline-change audit: alpha before the neck block / before the arm reshape
    _PRE['neck'] = S.L['neck'][..., 3].copy()
# neck under the head (not ordered: Claude's list). It reaches up to the skull base behind the ear and ~25 px up under
# the beard to the throat's front (the head lifts in punch and tilts in idle_weave: the first version stopped at x 520
# and showed background under the chin, and went up to the top of the ear and bulged out behind the skull).
#  outline: set back from the figure's outer edge by min(7, d_own / 2.5) -- 0 where it leaves the visible neck, so the
#          hidden contour runs straight on from the visible one -- and inked in a 3 px band (hidden_edge.py's rule)
from scipy.ndimage import gaussian_filter as _gf, distance_transform_edt as _edt
# >= 12 px above the nape cut (y 188-199): at the cut itself a forward tilt opened a 1-px strip of background
neck_top = np.interp(xx, [390, 401, 410, 420, 450, 480, 510, 540, 570, 600], [196, 190, 182, 176, 186, 205, 222, 232, 236, 238])   # rounded down to the back outline: a square tab showed at full tilt
# throat front under the chin: an explicit curve ~10 px inside the beard's front, inked (the head lifts in hit/punch)
# runs from under the chin down behind the chest outline, so what a lifted head
# bares is throat with a contour, not a pale blob reaching to the beard's front (12-21 4x check)
# The master shows background between the beard and the chest outline down to (534, 270), so the line passes left of it.
throat_x = np.interp(yy, [226, 236, 246, 256, 262, 267, 271, 285, 300], [557, 555, 552, 547, 542, 536, 532, 528, 524])
neck_ell = (yy >= neck_top) & (xx >= 380) & (xx <= throat_x) & (yy <= 330)
# ...and on down behind the chest outline to y 300: the torso turns against the neck in punch, and a background gap
# opened between the throat's bottom and the chest (it is background in the master right of the beard)
throat_low = (S.owner == S.idx['torso']) & (xx >= 505) & (yy >= 255) & (yy <= 300) & (S.L['neck'][..., 3] == 0)
nh = neck_ell & ((S.owner == S.idx['head']) | throat_low | (zh if have['body'] else False)) & ~(zn if have['body'] else False)
# colour = the nearest visible neck or torso pixel, softened: what a slip of the head uncovers is the same shadow /
# skin that borders it at rest (leaving out dark pixels as 'ink' pulled light skin in beside the beard, whose edge is
# dark hair shadow on the neck: a dashed light line in idle)
# (the torso only by its skin: its outline ink and the vest strap made a dark / cream wedge between beard and chest)
srcpx = S.own('neck') | (S.own('torso') & (S.lum >= 45) & (S.M[..., 0].astype(int) - S.M[..., 2].astype(int) > 35))
_, (iy_s, ix_s) = _edt(~srcpx, return_indices=True)
fieldc = S.M[iy_s, ix_s, :3].astype(float)
_mask = (nh | srcpx).astype(float)
_w = _gf(_mask, 3) + 1e-6
fieldc = np.stack([_gf(fieldc[..., c] * _mask, 3) / _w for c in range(3)], -1)
# ...but only next to what shows: further in it turns to the nearest light SKIN (lum >= 85, red over blue), else the
# beard's shadow spread into the whole throat and came out as a dark flat-bottomed lump under the chin in punch / hit
_skin = srcpx & (S.lum >= 85) & (S.M[..., 0].astype(int) - S.M[..., 2].astype(int) > 35)
_, (iy_k, ix_k) = _edt(~_skin, return_indices=True)
skinc = S.M[iy_k, ix_k, :3].astype(float)
_mk = (nh | _skin).astype(float); _wk = _gf(_mk, 4) + 1e-6
skinc = np.stack([_gf(skinc[..., c] * _mk, 4) / _wk for c in range(3)], -1)
_wt = np.clip((_edt(~srcpx) - 2.0) / 8.0, 0, 1)[..., None]
fieldc = fieldc * (1 - _wt) + skinc * _wt
newn = S.L['neck'].copy()
newn[nh, :3] = np.clip(fieldc[nh], 0, 255); newn[nh, 3] = 255
d_air = _edt(S.A)
d_own = _edt(~S.own('neck'))
inset = np.minimum(7.0, d_own / 2.5)
clear = nh & (d_air <= inset) & (xx < 450)          # set back at the back of the neck only
inkb = nh & ~clear & (d_air <= inset + 3) & (xx < 450)
inkb |= nh & (xx > throat_x - 3.2) & (yy > 230)     # the throat front's contour
newn[clear] = 0
S.clipfill('neck', newn)
S.L['neck'] = FL.add_ink(S.L['neck'], inkb.astype(np.float32) * 0.9)
S.report['neck_under_head_skin'] = int(nh.sum()); S.report['neck_under_head_set_back'] = int(clear.sum())
used |= nh
keep_out['neck'] = keep_out.get('neck', np.zeros_like(nh)) | (nh & clear) | (S.owner == S.idx['head']) & ~nh
# the torso stays out of the throat above the collarbones (the neck behind it shows there): its placeholder and
# underlap made pale polygons and dark streaks under the chin
throat = (yy < (clav_y if have['body'] else 320)) & (xx > (strap_in if have['body'] else 390)) & (xx < 600) & ~S.own('torso')
keep_out['torso'] = keep_out.get('torso', np.zeros_like(nh)) | throat
if have['upper']:
    src, hole = back(B2['upper'])
    for n, z in nearest_part(S.owner, S.idx, ['arm_back_upper', 'arm_front_upper'], hole).items():
        # own_too off (12-22): its lift recoloured 92 visible px of the lead upper arm at the armpit into a stair-stepped
        # skin wedge over the vest edge at rest (rest_change_b3.png)
        S.fill_src(n, z, src, tag=f'{n}_b2_upper')
        keep_out[n] = hole
    used |= hole
if have['trousers']:
    src, hole = back(B2['trousers'])
    for n, z in nearest_part(S.owner, S.idx, ['leg_back_upper', 'leg_front_upper'], hole).items():
        S.fill_src(n, z, src, tag=f'{n}_b2_trousers', own_too=True)
        keep_out[n] = hole
    used |= hole

# ------------------------------------------------------------------ placeholder hidden fills
# guard upper arm runs on under the forearm to the elbow (exposed when the forearm opens)
S.fill_nearest('arm_back_upper', poly([(200, 300), (372, 300), (372, 380), (300, 470), (262, 560), (220, 560), (200, 480)]) & ~used,
               tag='arm_back_upper_under_forearm', smooth=3)
# lead upper arm runs on under the chest edge to the shoulder
S.fill_nearest('arm_front_upper', poly([(560, 290), (630, 300), (640, 420), (580, 440), (560, 360)]) & ~used, tag='arm_front_upper_under_torso', smooth=3)
# neck under the beard and the guard fist; torso under the guard arm (armpit, chest)
# (placeholder 'neck_under_head' dropped 12-21: the neck-under-head skin above replaces it; its smear sat under the strap)
S.fill_nearest('torso', poly([(270, 240), (400, 230), (470, 300), (450, 420), (350, 570), (290, 640), (270, 560)]) & ~used & ~throat, tag='torso_under_guard_arm', smooth=3)
S.fill_nearest('torso', poly([(560, 280), (660, 320), (640, 460), (600, 470)]) & ~used, tag='torso_lead_shoulder', smooth=3)
S.fill_nearest('head', poly([(420, 230), (500, 240), (500, 280), (430, 280)]) & ~used, tag='beard_under_fist', smooth=2)
# thigh tops under the shirt, thighs under the knee arc
for n, hipj in (('leg_back_upper', J['hipB']), ('leg_front_upper', J['hipF'])):
    S.fill_nearest(n, (np.hypot(xx - hipj[0], yy - hipj[1]) < 150) & (yy > 700) & ~used, tag=f'{n}_under_pelvis', smooth=3)
S.master_under('leg_back_upper', 'leg_back_lower', 40)
S.master_under('leg_front_upper', 'leg_front_lower', 40)
S.master_under('arm_front_upper', 'arm_front_lower', 30, extra=yy > 508)   # skin join only; above it the forearm's ink is the edge (12-22)
S.master_under('arm_back_lower', 'fist_back', 24)
S.master_under('arm_front_lower', 'fist_front', 24)
S.underlap(px=8, keep_out=keep_out)
S.decontaminate()
S.tidy()
# the lead upper arm is BEHIND the torso: along the strap / chest edge it had no paint under the torso, so in punch
# (arm forward) a light stair-stepped sliver of background opened at the shoulder (12-21 4x). 10 px of the arm's own
# skin under the torso's edge, softened.
_ae = S.covered('arm_front_upper') & ~S.has('arm_front_upper') & (S.owner == S.idx['torso']) \
    & (ndi.distance_transform_edt(~S.own('arm_front_upper')) <= 10) & (xx >= 540) & (xx <= 660) & (yy >= 270) & (yy <= 470)
S.fill_nearest('arm_front_upper', _ae, tag='afu_under_torso_edge', smooth=2)
if _PRE: _PRE['arm_front_upper'] = S.L['arm_front_upper'][..., 3].copy()
# lead upper arm, hidden ends (12-21 b2 review; the punch swings both into view) -- LAST, after master_under and
# underlap, which re-grew the fin from the forearm's master pixels:
#  * shoulder end: the delivery (bruiser-upper-arms-a) stopped on its hole's straight left side, so the underside
#    near the armpit was a ruler line. New underside: a cubic from the visible underside contour (588, 462), leaving
#    along it at 45 deg, bowing ~13 px out (triceps / lat) to the deltoid top (512, 285); filled with the arm's own
#    hidden skin (nearest, softened), the old straight edge's dark band repainted, inked along the curve with AA.
#  * elbow end: hidden pixels beyond the biceps line were a fin (to n = 79 px off the shoulder-elbow axis, the
#    contour is 47). Kept: the tube up to the elbow, top side easing 47 -> 32 px over the last 120 px on a convex curve, plus a round
#    cap r 34 centred on the elbow joint; the cut is inked like the contour it continues.
import fills as FL
def _bez(P0, P1, P2, P3, k=48):
    t = np.linspace(0, 1, k)[:, None]; P = [np.array(q, float) for q in (P0, P1, P2, P3)]
    return (1 - t) ** 3 * P[0] + 3 * (1 - t) ** 2 * t * P[1] + 3 * (1 - t) * t ** 2 * P[2] + t ** 3 * P[3]
_n = 'arm_front_upper'
_L = S.L[_n].copy(); _hid = S.covered(_n); _al = _L[..., 3] > 0
# starts where the visible underside contour ends (585, 487) on its own 45-degree heading: starting 25 px higher left
# an un-inked stair step and an ink stub at the armpit in punch (12-21 4x check)
_c = _bez((577, 482), (546, 451), (505, 330), (512, 285))   # starts at the left end of the armpit apex ink (the arm takes it since 12-21); (585, 487) sat on the master background pocket under the armpit, which no layer can draw
_inside = poly([tuple(q) for q in _c] + [(600, 280), (612, 470), (600, 490), (584, 486)])
_core = ndi.binary_erosion(_al, iterations=5) & _hid
_band = _al & ~ndi.binary_erosion(_al, iterations=4) & _hid & _inside & (yy > 292) & (yy < 500)   # to the curve start (was < 456: the old straight edge's dark band 456-487 stayed, a step at the armpit)
_add = _inside & ~_al & _hid
_reg = _add | _band
_L = FL.nearest_fill(_L, _reg, _core)
_w = ndi.gaussian_filter((_reg | _core).astype(float), 2.5) + 1e-6
for _ch in range(3):
    _sm = ndi.gaussian_filter(_L[..., _ch].astype(float) * (_reg | _core), 2.5) / _w
    _L[..., _ch][_reg] = np.clip(_sm[_reg], 0, 255).astype(np.uint8)
_cov = FL.line_mask([tuple(q) for q in _c], 3.4)
_rm = (_L[..., 3] > 0) & _hid & ~_inside & (_cov < 0.05) & (yy > 420) & (yy < 500) & (xx < 600)   # the underside only (the deltoid top stays)
_L[_rm] = 0; S.report['afu_shoulder_end_outside_removed'] = int(_rm.sum())
_L = FL.add_ink(_L, _cov, within=_hid)
_out = ~_inside & (_cov > 0.05) & _hid & ~(_L[..., 3] > 0)        # the curve's outer half: ink with AA alpha
_L[_out, :3] = FL.INK.astype(np.uint8); _L[_out, 3] = np.round(_cov[_out] * 255).astype(np.uint8)
S.report['afu_shoulder_end_added'] = int(_add.sum()); S.report['afu_shoulder_end_band'] = int(_band.sum())
_S0 = np.array([600, 335.]); _E = np.array([722, 548.])                         # shoulderF, elbowF (joints.json)
_u = (_E - _S0) / np.linalg.norm(_E - _S0); _nv = np.array([_u[1], -_u[0]])     # _nv points to the biceps side
_s = (xx - _E[0]) * _u[0] + (yy - _E[1]) * _u[1]; _nn = (xx - _E[0]) * _nv[0] + (yy - _E[1]) * _nv[1]
_topf = lambda q: np.where(q <= -120, 47.0, 32 + 15 * (1 - (1 + np.clip(q, -120, 0) / 120) ** 2))   # convex: biceps belly
_top = _topf(_s)
_keep = ((_s <= 0) & (_nn <= _top)) | (np.hypot(_s, _nn + 2) <= 34) | (_s < -140)
_cut = (_L[..., 3] > 0) & _hid & ~_keep
_L[_cut] = 0
S.report['afu_elbow_fin_removed'] = int(_cut.sum())
_ss = np.linspace(-118, 0, 30); _cap = [(_E + q * _u + float(_topf(q)) * _nv) for q in _ss]
_cap += [(_E + 34 * np.sin(a) * _u + (-2 + 34 * np.cos(a)) * _nv) for a in np.linspace(0.05, 2.6, 30)]
_cov2 = FL.line_mask([tuple(q) for q in _cap], 3.2)
_L = FL.add_ink(_L, _cov2, within=_hid)
S.L[_n] = _L
def _front_alpha(n):
    f = np.zeros(S.L[n].shape[:2], np.float32)
    for m in S.ORDER[S.idx[n] + 1:]:
        f = np.maximum(f, S.L[m][..., 3].astype(np.float32))
    return f
# lead arm, hidden armpit and strap band (12-21, 5x overlay): three fills met there -- the old placeholder's dark
# block with a hard top (y 408) and side (x 580), the delivered band's light strap rim, a 5 px nearest repaint with a
# hard inner edge -- and a notch where the curve starts. One repaint: inside the underside curve, hidden under a fully
# opaque torso, y 400-490 (armpit) plus 6 px beside the arm's own edge (strap band, feathered 3-6 px); colours by
# normalized convolution of the arm's own skin 2+ px in and the paint above y 400 (sigma 4, sigma 10 where sparse);
# then the curve's ink again.
_n = 'arm_front_upper'
_ao = S.own(_n); _AL = S.L[_n].astype(np.float32)
_hidA = S.covered(_n) & (_front_alpha(_n) >= 250)
_dao = ndi.distance_transform_edt(~_ao)
_pit = _inside & _hidA & (yy >= 400) & (yy <= 490) & (xx >= 515) & (xx < 605)
_band6 = _hidA & (_dao <= 6) & (yy >= 280) & (yy <= 470) & (xx < 620)
_rep = _pit | _band6
_src = ((ndi.binary_erosion(_ao, iterations=2)) | (_hidA & (yy < 400) & ~_band6)) & (_AL[..., 3] == 255) & ~_rep \
    & (np.hypot(xx - 575, yy - 420) < 120)
def _nconv(sig):
    w = ndi.gaussian_filter(_src.astype(np.float32), sig)
    return np.stack([ndi.gaussian_filter(_AL[..., c] * _src, sig) / (w + 1e-6) for c in range(3)], -1), w
_f4, _w4 = _nconv(4.0); _f10, _ = _nconv(10.0)
_t = np.clip(_w4 / 0.25, 0, 1)[..., None]; _fill = _t * _f4 + (1 - _t) * _f10
# beside the arm's own edge the repaint takes the edge's own colour, fading to the smooth fill over 4 px (the strap's
# ink and cream are the torso's now): otherwise the owner line's stairs show as a light/dark seam in punch
_nf = FL.nearest_fill(S.L[_n], _rep, _ao & (S.L[_n][..., 3] == 255))[..., :3].astype(np.float32)
_wn = np.clip(1.0 - (_dao - 1.0) / 4.0, 0, 1)[..., None]
_fill = _wn * _nf + (1 - _wn) * _fill
_fe = np.where(_pit, 1.0, np.clip((6.0 - _dao) / 3.0, 0, 1))[..., None]      # feather the strap band 3-6 px
_AL[..., :3] = np.where(_rep[..., None], _fe * _fill + (1 - _fe) * _AL[..., :3], _AL[..., :3])
_AL[..., 3] = np.where(_pit, 255, _AL[..., 3])
_AL = np.clip(_AL.round(), 0, 255).astype(np.uint8)
_AL = FL.add_ink(_AL, FL.line_mask([tuple(q) for q in _c], 3.4), within=_hidA & (yy >= 380))
S.L[_n] = _AL; S.report['afu_armpit_strap_repainted'] = int(_rep.sum())
# crotch: the back leg's hidden piece on the far side of the gap between the legs (a dark slab from the trousers
# delivery, under the front leg) -- the back leg ends at the gap's left edge, nothing of it lies beyond the gap
_wedge = (S.L['leg_back_upper'][..., 3] > 0) & ~S.own('leg_back_upper') & _grows[:, None] & (xx > _gr[:, None])
S.L['leg_back_upper'][_wedge] = 0; S.report['crotch_wedge_removed'] = int(_wedge.sum())
# knees (12-21, 1:1 punch 9 / idle 25): the shin's knee-arc cut and the thigh's hidden end (master_under's 40 px
# diamond) were hard pixel edges -- a 3 px step on the front knee's inner contour when it bends, a sawtooth on the back
# knee in idle. Same two tools as the technician: the hidden end gets a smooth inked contour; the shin's cut is
# smoothed and anti-aliased and its corners rounded where the thigh behind holds the master's own pixel.
def hidden_contour(n, zone, sigma=1.6, band=2.6):
    L = S.L[n]
    hid = S.covered(n) & zone & (_front_alpha(n) >= 250)
    m0 = L[..., 3] >= 128
    ms = ndi.gaussian_filter(m0.astype(np.float32), sigma) > 0.5
    m1 = np.where(hid, ms, m0)
    din = ndi.distance_transform_edt(m1) - ndi.distance_transform_edt(~m1) - 0.5
    add = hid & m1 & ~m0
    Lf = FL.nearest_fill(L, add, L[..., 3] == 255) if add.any() else L.copy()
    cov = np.clip(1.0 - np.abs(din - 1.3) / (band / 2), 0, 1).astype(np.float32)
    Lf = FL.add_ink(Lf, cov, within=hid & m1).astype(np.float32)
    edge = hid & (np.abs(din) < 1.5)
    Lf[..., 3] = np.where(edge, np.clip(din + 0.5, 0, 1) * 255, np.where(hid & ~m1, 0, Lf[..., 3]))
    S.L[n] = np.clip(Lf.round(), 0, 255).astype(np.uint8)
    S.report.setdefault('hidden_contour', {})[n] = dict(changed=int((hid & (m1 != m0)).sum()), edge=int(edge.sum()))
def smooth_cut(f, b, band=8, sigma=3.0):
    cut = S.own(f) & ndi.binary_dilation(S.own(b))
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
_bgd = ndi.distance_transform_edt(S.M[..., 3] >= 128)          # distance into the figure from the background
def knee_round(th, sh, k, inset0=6.0, d_top=16.0, taper=0.35, tmax=10.0):
    near = np.hypot(xx - k[0], yy - k[1]) < 130
    d_arc = ndi.distance_transform_edt(~S.own(th))
    # 1) the shin's top corners tuck under the thigh (inset 6 px at the cut, 0 at 16 px below it); the thigh behind
    #    takes the master's own pixels there first (master_under skipped the anti-aliased rim), so the rest pose is unchanged
    # (owner, not own(): own() is solid pixels only, and the corner's anti-aliased rim stayed on the shin as loose dots)
    shp = (S.owner == S.idx[sh]) | (S.L[sh][..., 3] > 0)
    R = shp & near & (d_arc <= d_top) & (_bgd < inset0 * np.clip(1 - d_arc / d_top, 0, 1) ** 1.5)
    Rg = ndi.binary_dilation(R, iterations=2) & shp
    Rt = R | (Rg & S.SOLID)          # rim pixels the shin keeps must not be doubled on the thigh (composite)
    S.L[th][Rt] = S.M[Rt]
    m1 = (S.L[sh][..., 3] > 0) & ~R
    din = ndi.distance_transform_edt(m1) - ndi.distance_transform_edt(~m1) - 0.5
    a = S.L[sh][..., 3].astype(np.float32)
    a = np.where(Rt, np.minimum(a, np.clip(din + 0.5, 0, 1) * 255), a)
    S.L[sh][..., 3] = np.clip(a.round(), 0, 255).astype(np.uint8)
    # 2) below the corner zone the thigh's hidden end narrows inside the shin's outline (0.35 px per px, at most 10),
    #    only where the shin in front is opaque. Full width down to d_top + 2: narrowing inside the corner zone left
    #    the corner's rim pixels as loose dots and opened a light notch when the shin turned (12-21 6x).
    T = (S.L[th][..., 3] > 0) & ~S.own(th) & near & (S.L[sh][..., 3] >= 250) & (d_arc > d_top + 2) \
        & (_bgd < np.minimum(tmax, taper * (d_arc - d_top - 2)))
    S.L[th][T] = 0
    S.report.setdefault('knee_round', {})[th] = dict(shin_corner=int(R.sum()), thigh_taper=int(T.sum()))
for _lo, _up, _k in (('leg_back_lower', 'leg_back_upper', J['kneeB']), ('leg_front_lower', 'leg_front_upper', J['kneeF'])):
    smooth_cut(_lo, _up)
    knee_round(_up, _lo, _k)
    # contour only on the tapered part: inside the corner zone it re-cut the rim the thigh had just taken from the
    # master, leaving dark dots beside the knee in punch 9 (12-21 6x)
    hidden_contour(_up, (np.hypot(xx - _k[0], yy - _k[1]) < 130) & (ndi.distance_transform_edt(~S.own(_up)) > 20))
# see-through streaks inside hidden paint (12-21 scan: alpha 0-249 rows between opaque pixels, left where an edge used
# to be -- fill_nearest only fills empty pixels). Solid, nearest own colour, only under a fully opaque front.
def solidify(n, zone=None):
    A = S.L[n][..., 3]; op = A >= 250
    g = ndi.binary_closing(op, structure=np.ones((3, 3)), iterations=2) & ~op & S.covered(n) & (_front_alpha(n) >= 250)
    if zone is not None:
        g &= zone
    S.L[n] = FL.nearest_fill(S.L[n], g, op)
    S.report.setdefault('solidified', {})[n] = int(g.sum())
for _n in ('leg_back_upper', 'leg_front_upper', 'neck', 'torso', 'arm_back_upper', 'arm_front_lower'):
    solidify(_n)
solidify('arm_front_upper', (xx >= 560) & (xx <= 600) & (yy >= 465) & (yy <= 495))   # the notch where the armpit curve starts
# guard upper arm, armpit side: a dark flap of hidden paint (x 378-395, y 325-385, under the guard fist and over the
# vest's own pixels) stood out past the arm's outline; celebrate swings it over the background (12-21 celebrate 12,
# 5x). Cut along a smooth line that continues the visible outline (x 381 at y 326 -> 358 at y 400) and ink the hidden
# part. Where the cut is not under the fist the torso behind holds those master pixels, so the rest pose is unchanged.
_fc = _bez((381.5, 326), (381.5, 358), (374.0, 386), (358.5, 400), k=96)   # one curve, not a polyline (12-21 review)
_xo = np.interp(yy, _fc[:, 1], _fc[:, 0])
_cutU = (S.L['arm_back_upper'][..., 3] > 0) & (yy >= 326) & (yy <= 400) & (xx > _xo + 0.5) & ~S.own('arm_back_upper')
assert (S.L['torso'][_cutU & (_front_alpha('arm_back_upper') < 250)][..., 3] == 255).all()
if not _R2:
    _cutU[:] = False
S.L['arm_back_upper'][_cutU] = 0
S.report['guard_upper_flap_cut'] = int(_cutU.sum())
hidden_contour('arm_back_upper', (yy >= 326) & (yy <= 404) & (xx >= 350) & (xx <= 400))
# the guard upper arm's hidden right edge under the forearm, near the elbow (x 326-331, y 540-566), is a dotted
# '#o#o' ink column: idle 25's bob slides the forearm up-left and it showed as a dashed line on the vest below the
# elbow (1:1 visible, layer colours 12-21). One continuous hidden outline instead.
hidden_contour('arm_back_upper', (yy >= 536) & (yy <= 572) & (xx >= 312) & (xx <= 342))
# the vest's left outline under the guard elbow: hidden ink runs down x 303-307 to y 556 and the visible outline
# starts at (292, 570); between them the vest's light paint stopped at x 299-303 with no outline, and idle 25's bob
# bared it as a light chip at the elbow (4x and 1:1, 12-21). The hidden side follows one curve between the two, painted
# from the vest and inked; only under the forearm at rest.
_vc = _bez((305.5, 550), (305.5, 560), (293.0, 563), (292.5, 572), k=96)
_vx = np.interp(yy, _vc[:, 1], _vc[:, 0])
_vz = (yy >= 550) & (yy <= 572) & (xx >= 284) & (xx <= 312)
_vh = _vz & (_front_alpha('torso') >= 250)
_vadd = _vh & (xx >= _vx - 0.5) & (S.L['torso'][..., 3] < 250) & (xx <= 304)
S.L['torso'] = FL.nearest_fill(S.L['torso'], _vadd, S.L['torso'][..., 3] == 255)
_vcut = _vh & (xx < _vx - 0.5) & (S.L['torso'][..., 3] > 0)
S.L['torso'][_vcut] = 0
S.report['vest_outline_under_elbow'] = dict(added=int(_vadd.sum()), cut=int(_vcut.sum()))
hidden_contour('torso', _vz)
# under an internal cut the back layer continues its own colour from just outside the cut (12-21 punch on grey: the
# thighs' hidden paint under the tied jacket's cuffs was lum ~105 against the cuff shadow's ~50-70 at rest, so every
# 1-3 px of thigh swing showed a light dotted line along the cuff). Full strength to `keep` px under the front's edge,
# fading to the existing paint by `depth`; only pixels under a fully opaque front change (composite unchanged).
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
edge_continue('pelvis', 'leg_back_upper')
edge_continue('pelvis', 'leg_front_upper')
# under the guard forearm and fist the torso's hidden paint carries on the approved contact shadow from the visible
# side, so idle/punch/hit (the arm shifts 2-5 px) show the shadow continuing, not a light strip of armless delivery
# (12-22; a lifted shadow left a pale hard edge at rest instead). celebrate lifts the arm off the chest and leaves this
# shadow behind as a grey diagonal (12-21): celebrate is not shipped and is to get the raise-a swap -- not done.
# (12-22 b4: edge_continue replaced the delivered collar and ribs by a blur -- a smudge across the neckline in idle/punch.
# The delivery now keeps its drawing and only takes the contact shadow: brightness ratio master / delivery measured on
# the visible band beside the arm, carried under it at full strength for 5 px, gone at 16 px.)
def shade_continue(n, src, hole, fronts, keep=5.0, depth=16.0, sig=3.0):
    arm = np.isin(S.owner, [S.idx[f] for f in fronts]); d_arm_ = ndi.distance_transform_edt(~arm); din = ndi.distance_transform_edt(arm)
    lm = lambda a: 0.299 * a[..., 0].astype(np.float32) + 0.587 * a[..., 1] + 0.114 * a[..., 2]
    vis = hole & S.own(n) & (src[..., 3] == 255) & (d_arm_ >= 1.5) & (d_arm_ <= 7)
    zone = hole & S.covered(n) & (S.L[n][..., 3] == 255) & (_front_alpha(n) >= 250) & (din <= depth) & ndi.binary_dilation(vis, iterations=int(depth) + 6)
    nu, de = (ndi.gaussian_filter(np.where(vis, lm(a), 0).astype(np.float32), sig) for a in (S.M, src))
    ok = de > 0.5
    r = np.where(ok, nu / np.maximum(de, 1e-3), 0)
    _, (a_, b_) = ndi.distance_transform_edt(~ok, return_indices=True); r = ndi.gaussian_filter(r[a_, b_], 2.0)
    k = np.clip(1 - (din - keep) / (depth - keep), 0, 1)
    f = np.clip(1 + k * (r - 1), 0.45, 1.25)[..., None]
    S.L[n][..., :3] = np.where(zone[..., None], np.clip(S.L[n][..., :3] * f, 0, 255).round(), S.L[n][..., :3]).astype(np.uint8)
    S.report.setdefault('shade_continue', {})[n] = [int(zone.sum()), round(float(np.median(r[zone])), 3) if zone.any() else None]
if have['body']:
    _bs, _bh = back(B2['body'])
    for _n in ('torso', 'neck'):
        shade_continue(_n, _bs, _bh, ('arm_back_lower', 'fist_back'))
# soft joins where the cut runs through one surface (cloth on cloth, skin on skin): the layer behind carries the master's own
# pixels under the join, the front layer fades out over px. At rest a*M + (1-a)*M = M: nothing changes.
def feather(front, backs, zone, px, extra=10):
    fo = S.owner == S.idx[front]
    for b in backs:
        bo = S.owner == S.idx[b]
        cut = fo & ndi.binary_dilation(bo) & zone
        if not cut.any():
            continue
        d = ndi.distance_transform_edt(~(bo & ndi.binary_dilation(cut, iterations=2)))
        under = S.own(front) & zone & (d <= px + extra)
        S.L[b][under] = S.M[under]
        band = S.own(front) & zone & (d <= px)
        a = np.clip((d - 0.5) / px, 0, 1); a = a * a * (3 - 2 * a)
        S.L[front][..., 3] = np.where(band, np.round(a * 255), S.L[front][..., 3]).astype(np.uint8)
        S.report.setdefault('feather', {})[f'{front}>{b}'] = [int(band.sum()), int(under.sum())]
_cuffs = ndi.binary_dilation(poly([(348, 760), (420, 760), (424, 800), (414, 838), (380, 832), (352, 820), (345, 790)])
                             | poly([(494, 790), (575, 790), (584, 840), (582, 868), (560, 880), (518, 888), (500, 870), (496, 830)]) | _cuff, iterations=3)
_cloth = (yy > 800) & (yy < 862) & (xx > 277) & (xx < 690) & ~_cuffs & (ndi.distance_transform_edt(S.M[..., 3] >= 128) > 6)   # seams and folds fade with the cloth (a brightness limit left them as dashes); only the figure's outline stays hard
feather('pelvis', ['leg_back_upper', 'leg_front_upper'], _cloth, 14)
feather('arm_back_upper', ['torso'], (xx >= 314) & (xx <= 356) & (yy >= 252) & (yy <= 300) & (S.lum > 45), 6, extra=12)
feather('arm_front_lower', ['arm_front_upper'], (yy >= 509) & (yy <= 572) & (xx >= 688) & (xx <= 735) & (S.lum > 25), 10, extra=8)
feather('torso', ['arm_front_upper'], SH_PATCH & (xx > _sx + 1) & (S.lum > 40) & (yy >= 309), 8, extra=4)
# the arm's hidden shoulder end stays under the shoulder: at most 12 px past the join, and set back from the shoulder's
# outline (0 at the join, 9 px at 12 px), so it cannot rise over the strap when the arm comes down. Its outline runs on
# 10 px under the (opaque) shoulder skin, or the contour breaks at the join in the same frames.
_js = ndi.distance_transform_edt(~(S.owner == S.idx['arm_front_upper']))
_out = ndi.distance_transform_edt(S.M[..., 3] >= 128)
_opq = S.L['torso'][..., 3] == 255
_rise = S.covered('arm_front_upper') & _opq & (yy < 330) & (xx < 582) & ((_js > 12) | (_out < 3 + 0.75 * _js))
S.report['shoulder_end_set_back'] = int((_rise & (S.L['arm_front_upper'][..., 3] > 0)).sum())
S.L['arm_front_upper'][_rise] = 0
_so = _bez((577, 301.5), (572, 302.5), (568, 305), (564.5, 309.5), k=64)
_sc = FL.line_mask([tuple(q) for q in _so], 3.6); _sz = (_sc > 0.05) & S.covered('arm_front_upper') & _opq
_Lb = S.L['arm_front_upper']; _new = _sz & (_Lb[..., 3] == 0)
_Lb[_new, :3] = FL.INK.astype(np.uint8); _Lb[_new, 3] = np.round(_sc[_new] * 255).astype(np.uint8)
S.L['arm_front_upper'] = FL.add_ink(_Lb, _sc, within=_sz)
# the shadow under the jaw is on the head; lifted, it ended in a hard ragged edge on the throat
feather('head', ['neck'], (xx >= 425) & (xx <= 516) & (yy >= 205) & (yy <= 276), 9, extra=3)
feather('torso', ['neck'], (xx >= 494) & (xx <= 531) & (yy >= 300) & (yy <= 330), 7, extra=8)
# ------------------------------------------------------------------ batch 4 items 2 and 3 (12-22): paint for what idle, punch and
# hit really bare, drawn on the posed frame and mapped back to the layer (b2lib.back_frame). Hidden pixels only.
from b2lib import back_frame, B4
PICK4 = {'armpit': _os.environ.get('PIT', 'c'), 'elbow': _os.environ.get('ELB', 'b'), 'throat': _os.environ.get('THR', 'c')}
import json as _json
DELIB4 = np.zeros(S.owner.shape, bool)
def lay_frame(n, name, rec, corners, zone, grow, blend=10, rim=True):
    """The delivery as drawn (one level offset, no warp) in the ordered hole, and faded into the layer's own visible paint over
    `blend` px. The master's paint right at the hole carries the front part's contact shadow and old crease ink, so a join AT the
    hole always showed (four colour fits tried, 12-22). This changes the rest picture in that strip: DELIB4, in full_b3."""
    if name.endswith('-0'):      # pick '0' = leave this item out (comparison builds)
        return None
    src, hole = back_frame(name, rec, corners, raw=True)
    lum_ = lambda a: 0.299 * a[..., 0].astype(np.float32) + 0.587 * a[..., 1] + 0.114 * a[..., 2]
    ok_ = src[..., 3] >= 250
    hid = S.covered(n) & (_front_alpha(n) > 0)
    pocket = (S.M[..., 3] < 250) if n != 'torso' else np.zeros(S.owner.shape, bool)   # background at rest: the contour may cross its apex
    core = hole & zone & (hid | S.own(n) | pocket)
    # where the hole ends on the figure's outline, the outline itself is the delivery's until the two run together (26 px)
    core |= zone & ndi.binary_dilation(hole & zone, iterations=26) & (n == 'arm_front_upper') & (yy > 470) & (yy < 520) & pocket & (src[..., 3] > 0)
    d_ = ndi.distance_transform_edt(~core)
    vis = zone & ~core & (S.L[n][..., 3] == 255) & ok_ & (d_ <= blend) & (S.own(n) | hid)
    far = zone & S.own(n) & ok_ & (d_ > blend * .5) & (d_ <= blend + 14) & (S.lum > 75) & (lum_(src) > 75)
    df = S.M[..., :3].astype(np.float32) - src[..., :3]
    off = np.median(df[far & (np.abs(df).max(-1) < 60)], 0) if (far & (np.abs(df).max(-1) < 60)).sum() > 60 else np.zeros(3)
    sc_ = np.clip(src[..., :3] + off, 0, 255)
    old = S.L[n][..., 3] > 0
    L_ = S.L[n].astype(np.float32); t_ = np.clip(1 - d_ / blend, 0, 1); t_ = (t_ * t_ * (3 - 2 * t_))[..., None]
    lay = core & (src[..., 3] > 0) & (hid | pocket | (S.L[n][..., 3] > 0))
    S.report.setdefault('batch4_pocket_px', {})[f'{n}<{name}'] = int((lay & pocket & (src[..., 3] >= 128)).sum())
    L_[vis, :3] = (t_ * sc_ + (1 - t_) * L_[..., :3])[vis]
    L_[lay, :3] = sc_[lay]; _fr = lay & (hid | pocket) & ~S.own(n); L_[_fr, 3] = src[_fr, 3]
    _se = lay & S.own(n); L_[_se, 3] = np.maximum(L_[_se, 3], src[_se, 3])      # its own anti-aliased rim inside the hole: the drawn contour runs on
    # old hidden paint outside the drawn contour goes: in the hole, and past it where the nearest hole pixel is background
    _i = ndi.distance_transform_edt(~core, return_distances=False, return_indices=True)
    _out = zone & hid & ~S.own(n) & (d_ <= 40) & (src[..., 3][_i[0], _i[1]] < 128) & (_front_alpha(n) >= 250)
    L_[_out] = 0
    S.L[n] = np.clip(L_, 0, 255).round().astype(np.uint8)
    DELIB4[:] |= lay | vis
    # past the hole (deeper under the part in front) its paint runs on: nearest colour, softened
    # (skin and cloth only, and only where the layer already had paint: spread ink came out as black spikes, 12-22)
    good = ndi.binary_erosion(lay & ok_, iterations=1) & (lum_(sc_) > 55)
    ext = ndi.binary_dilation(good, iterations=grow) & hid & ~S.own(n) & ~core & ~vis & zone & old
    F_ = FL.nearest_fill(S.L[n], ext, good)
    w_ = ndi.gaussian_filter(((F_[..., 3] > 0) & (ext | lay)).astype(np.float32), 2.0) + 1e-6
    b_ = np.stack([ndi.gaussian_filter(F_[..., c].astype(np.float32) * ((F_[..., 3] > 0) & (ext | lay)), 2.0) for c in range(3)], -1) / w_[..., None]
    F_[ext, :3] = np.clip(b_[ext], 0, 255).round(); S.L[n] = F_
    # the contour and the paint right at the hole's rim run on 7 px under the part in front (ink included)
    _s2 = (lay & ok_) | (vis & (S.L[n][..., 3] >= 250)); _d2, _i2 = ndi.distance_transform_edt(~_s2, return_indices=True)
    _dc, _ic = ndi.distance_transform_edt(~core, return_indices=True)
    _e2 = zone & rim & hid & ~S.own(n) & ~core & ~vis & (_front_alpha(n) >= 250) & (_d2 <= 7) & (S.L[n][..., 3] < 250) & (src[..., 3][_ic[0], _ic[1]] >= 128)
    S.L[n][_e2] = S.L[n][_i2[0][_e2], _i2[1][_e2]]; ext = ext | _e2
    used[lay | ext] = True
    S.prov = getattr(S, 'prov', {}); _pv = S.prov.setdefault(n, np.zeros(S.owner.shape, np.uint8)); _pv[lay] = 1; _pv[ext] = 2; _pv[vis] = 3
    S.report.setdefault('batch4', {})[f'{n}<{name}'] = {'laid': int(lay.sum()), 'faded': int(vis.sum()), 'extended': int(ext.sum()), 'offset': [round(float(v), 1) for v in off]}
    return lay
_r = _json.load(open(B4 / 'idlearm.json')); _isp = (xx < 650)
lay_frame('arm_front_upper', f"bruiser-idle-arm-{PICK4['armpit']}", _r, _r['slot'], _isp, 14)
lay_frame('arm_front_upper', f"bruiser-idle-arm-{PICK4['elbow']}", _r, _r['slot'], ~_isp, 14)
if PICK4['throat'] != '0':
    _r = _json.load(open(B4 / 'throat.json')); _nk = f"bruiser-throat-{PICK4['throat']}"
    _throat = (yy < 316) & (xx > 455) & (xx < 545)
    lay_frame('neck', _nk, _r, _r['slots']['neck'], _throat, 28, rim=yy > 262)
    S.L['neck'][S.covered('neck') & (xx > 537) & (yy > 232) & (yy < 262) & (_front_alpha('neck') >= 250)] = 0   # old throat front past the drawn contour: a spike under the beard
    lay_frame('torso', _nk, _r, _r['slots']['torso'], ~(_throat & (yy < 311)), 8)
def aa_edge(front, back, zone, sig=1.1, ink=0.0, trim=0.0, drop=None):
    """The hard pixel cut between two visible parts, redrawn as a smooth anti-aliased edge (front over back). trim: rim px brighter than
    ink that lie OUTSIDE the front's own contour line (they belong to the part behind) come off first."""
    zone = zone & ~ndi.binary_dilation(S.M[..., 3] < 250, iterations=3)      # the figure's own outline stays the master's
    f = (S.owner == S.idx[front]); f = f if drop is None else f & ~drop; bk = S.L[back][..., 3] >= 250
    if trim:
        dk = S.lum < 62; d_in = ndi.distance_transform_edt(f)
        near_ink = ndi.binary_dilation(dk & f, iterations=int(np.ceil(trim)))
        f = f & ~(zone & (d_in <= trim) & ~dk & near_ink & ndi.binary_dilation(S.owner == S.idx[back], iterations=int(np.ceil(trim)) + 1))
    e = zone & bk & (ndi.distance_transform_edt(f) <= 4) & (ndi.distance_transform_edt(~f) <= 4) & ndi.binary_dilation(S.owner == S.idx[back], iterations=6)
    a = np.clip((ndi.gaussian_filter(f.astype(np.float32), sig) - .5) * 1.7 + .5, 0, 1)
    solid = f & (S.L[front][..., 3] >= 200)
    ii = ndi.distance_transform_edt(~solid, return_distances=False, return_indices=True)
    e &= (_front_alpha(front) == 0)
    if drop is not None:
        S.L[front][drop & zone] = 0; DELIB4[:] |= drop & zone
    L_ = S.L[front]; new = e & ~solid
    L_[new, :3] = S.L[front][ii[0][new], ii[1][new], :3]
    L_[e, 3] = np.round(a[e] * 255).astype(np.uint8)
    if ink:                                  # the front's contour line, one width along the smooth edge
        g_ = ndi.gaussian_filter(f.astype(np.float32), sig); gy, gx = np.gradient(g_); dep = (g_ - .5) / np.maximum(np.hypot(gx, gy), .04)
        w_ = np.clip(ink - dep + .5, 0, 1) * (zone & (dep > -2.5) & ndi.binary_dilation(e, iterations=2) & (_front_alpha(front) == 0) & (L_[..., 3] > 0))
        L_[..., :3] = np.round(L_[..., :3] * (1 - w_[..., None]) + np.array([16, 12, 11]) * w_[..., None]).astype(np.uint8); DELIB4[:] |= w_ > 0
    DELIB4[:] |= e; S.report.setdefault('aa_edge', {})[f'{front}>{back}'] = int(e.sum())
if PICK4['elbow'] != '0':
    aa_edge('arm_front_lower', 'arm_front_upper', (xx > 640) & (yy > 330) & (yy < 520), trim=3.0, ink=2.2)
if PICK4['armpit'] != '0':
    aa_edge('torso', 'arm_front_upper', (xx > 520) & (xx < 620) & (yy > 318) & (yy < 485), sig=1.6, ink=1.7, trim=2.3)
if PICK4['throat'] != '0':
    # the neck runs on under the strap: the skin rim beside the strap's line as it is in the master, then nearest paint
    _nz = (xx > 520) & (xx < 548) & (yy > 266) & (yy < 316) & (S.owner == S.idx['torso']); _din = ndi.distance_transform_edt(S.owner == S.idx['torso'])
    _rimpx = _nz & (_din <= 4) & (S.lum >= 62) & (xx < 540); S.L['neck'][_rimpx] = S.M[_rimpx]
    _nd, _ni = ndi.distance_transform_edt(~((S.L['neck'][..., 3] >= 250) & (~_nz | _rimpx)), return_indices=True)
    _nf = _nz & ~_rimpx & (_nd <= 9); S.L['neck'][_nf] = S.L['neck'][_ni[0][_nf], _ni[1][_nf]]
    aa_edge('torso', 'neck', (xx > 508) & (xx < 542) & (yy > 262) & (yy < 311), sig=1.2, trim=3.5, drop=(S.owner == S.idx['torso']) & (yy < 276) & (xx < 523.5 + np.clip(yy - 268, 0, 20) * .15))
# lead shoulder top: 3 px between the arm's own outline and its hidden carry-on were empty (a light dot at idle 0 s)
_sa = S.L['arm_front_upper'][..., 3] >= 128; _szz = (xx >= 568) & (xx <= 584) & (yy >= 298) & (yy <= 312)
_sf = _szz & ~_sa & ndi.binary_closing(_sa, structure=FL.disk(3) if hasattr(FL, 'disk') else np.ones((5, 5)), iterations=1) & (S.covered('arm_front_upper') | (S.M[..., 3] >= 250))
S.L['arm_front_upper'][_sf] = (14, 11, 10, 255); S.report['shoulder_dot_px'] = int(_sf.sum())
# nape: the skull's outline ended in a flat cut that stuck out 5 px left of the neck when the head goes forward (punch 0.36 s).
# Its last 26 px curve in by 5 px with their own ink, and the neck's back line runs on up behind it as one clean line, so either
# one takes over smoothly whichever way the head goes. (Tried: a 13 px curve -> still a step; a stub of the neck's line -> a spur.)
_nc = _bez((410.6, 164), (411.0, 175), (412.4, 183), (417.0, 192.5), k=96)
_nxl = np.interp(yy, _nc[:, 1], _nc[:, 0]); _nzz = (S.L['head'][..., 3] > 0) & (yy >= 164) & (yy <= 193) & (xx < 428)
_nin = (xx + .5 - _nxl) * .95; _Lh = S.L['head'].astype(np.float32); _nw = np.clip((yy - 164) / 8.0, 0, 1)
_nk1 = np.clip(4.4 * np.clip((193 - yy) / 12.0, 0, 1) ** .8 - _nin + .5, 0, 1) * _nzz * _nw                    # ink along the curve, growing in from the master's own line
_npk = _nzz & (yy >= 180) & (S.lum < 95) & (_nin < 6.5); _Lh[_npk, :3] = np.array(S.M[186, 420, :3], np.float32)      # the master's own ink there: skin first
_Lh[..., :3] = _Lh[..., :3] * (1 - _nk1[..., None]) + np.array([12, 9, 10]) * _nk1[..., None]
_Lh[..., 3] = np.where(_nzz, _Lh[..., 3] * np.clip(_nin + .5, 0, 1), _Lh[..., 3]); S.L['head'] = np.clip(_Lh.round(), 0, 255).astype(np.uint8)
_nb = np.interp(yy, [170, 184, 188, 191, 195], [421.8, 413.7, 410.9, 408.9, 407.0]); _nd2 = (xx + .5 - _nb) * .87
_nn = (yy >= 170) & (yy <= 194) & (xx < 424); _Lk = S.L['neck'].astype(np.float32); _nsk = np.array(S.L['neck'][192, 418, :3], np.float32)
_ncol = np.where((_nd2 < 4.0)[..., None], np.array([12, 9, 10], np.float32), _Lk[..., :3]); _nem = _nn & (_Lk[..., 3] < 250) & (_nd2 >= 4.0); _ncol[_nem] = _nsk
_Lk[_nn, :3] = _ncol[_nn]; _Lk[_nn, 3] = (np.clip(_nd2 + .5, 0, 1) * 255)[_nn]; S.L['neck'] = np.clip(_Lk.round(), 0, 255).astype(np.uint8)
DELIB4[:] |= (_nzz | _nn) & (xx < 428)
# crotch: the front thigh's hidden paint ended flat at the apex, so when the thighs slide apart (punch 0.24-0.6 s, 9 px) a square
# strip of background opened. The front thigh carries a soft dark fold there now, over the back thigh, rounded below. At rest it
# deepens the crease by a few px (DELIB4).
_gl = _bez((417.0, 840), (413.5, 848), (413.5, 855), (420.5, 861.5), k=64)
_gx = np.where(yy < 840, 417 + (840 - yy) * .9, np.interp(yy, _gl[:, 1], _gl[:, 0]))
_gz = (yy >= 826) & (yy <= 862) & (xx >= _gx) & (xx < 440) & (S.M[..., 3] > 0) & (S.owner == S.idx['leg_back_upper'])
_gk = np.clip((xx + .5 - _gx) / 3.5, 0, 1) * np.clip((yy - 826) / 17.0, 0, 1)
_Lg = S.L['leg_front_upper'].astype(np.float32); _ga = np.maximum(_gk * S.M[..., 3], 0)
_ne = _gz & (_ga >= _Lg[..., 3]) & (_Lg[..., 3] < 200); _Lg[_ne, :3] = (17, 13, 12); _Lg[_ne, 3] = _ga[_ne]
_in = _gz & ~_ne; _Lg[_in, :3] = _Lg[_in, :3] * (1 - _gk[_in][:, None]) + np.array([17, 13, 12]) * _gk[_in][:, None]
_gs = S.covered('leg_front_upper') & (yy > 846) & (yy < 872) & (xx < _gx) & (xx > 405); _Lg[_gs] = 0
S.L['leg_front_upper'] = np.clip(_Lg.round(), 0, 255).astype(np.uint8); DELIB4[:] |= _gz
S.report['crotch_fold_px'] = int(_gz.sum()); _gm = _gz
feather('leg_front_upper', ['leg_back_upper'], (yy > 800) & (yy < 846) & (xx > 405) & (xx < 424) & ~ndi.binary_dilation(_gm, iterations=2), 5)
# guard shoulder: the torso's outline stopped at the join; when the arm turns down (punch 0.36 s) the contour had a 6 px hole
_gsz = (S.owner == S.idx['arm_back_upper']) & (xx >= 296 + np.clip(yy - 256, 0, 20) * .8) & (xx <= 317) & (yy >= 244) & (yy <= 272) & (S.M[..., 3] > 0) & (S.L['torso'][..., 3] < 250)
S.L['torso'][_gsz] = S.M[_gsz]; DELIB4[:] |= _gsz & (S.M[..., 3] < 255)
# strap between the guard shoulder and the fist: the old hidden paint had skin and an armhole line where the strap runs on. The
# strap's own cloth, carried 24 px down along its ribs, levelled to the visible strap it meets.
_to = S.owner == S.idx['torso']; _sp4 = poly([(373, 316), (398, 312), (404, 360), (378, 360)]) & S.covered('torso') & (_front_alpha('torso') >= 250)
_T4 = S.L['torso'].astype(np.float32); _cl = np.zeros_like(_T4); _okc = np.zeros(S.owner.shape, bool)
for _y in range(306, 364):
    _own = np.where(_to[_y - 24, 360:404])[0]
    if not len(_own): continue
    _x0 = 360 + _own.min() + 4
    for _x in range(370, 408):
        _q = max(_x - 5, _x0); _cl[_y, _x] = S.M[_y - 24, _q] if _to[_y - 24, _q] else S.L['torso'][_y - 24, _q]; _okc[_y, _x] = _cl[_y, _x, 3] >= 250
_seen = _to & _okc & (yy >= 306) & (yy <= 345) & (xx >= 376) & (xx < 402) & (ndi.distance_transform_edt(_to) > 3); _g = lambda a: np.stack([ndi.gaussian_filter(a[..., c] * _seen, 3.5) for c in range(3)], -1)
_r4 = _g(S.M.astype(np.float32)) / np.maximum(_g(_cl), 1e-3); _rn = ndi.gaussian_filter(_seen.astype(np.float32), 3.5) > .02
_ri = ndi.distance_transform_edt(~_rn, return_distances=False, return_indices=True); _r4 = np.clip(_r4[_ri[0], _ri[1]], .6, 1.4)
_ok4 = _sp4 & _okc; _T4[_ok4, :3] = np.clip(_cl[..., :3] * _r4, 0, 255)[_ok4]; _T4[_ok4, 3] = 255; S.L['torso'] = _T4.round().astype(np.uint8)
S.report['strap_under_fist_px'] = int(_ok4.sum())
# ... and the px of the shoulder's ink and skin that sat on the strap's rim (dashes beside the shoulder in idle)
_dz = ndi.distance_transform_edt(~(S.owner == S.idx['arm_back_upper'])); _rz = _to & (_dz <= 3) & (xx > 356) & (xx < 386) & (yy > 268) & (yy < 342)
_gd = _to & (_dz > 3.5) & (_dz < 12) & (S.lum > 95); _ri = ndi.distance_transform_edt(~_gd, return_distances=False, return_indices=True)
S.L['torso'][_rz] = S.M[_ri[0][_rz], _ri[1][_rz]]; DELIB4[:] |= _rz
aa_edge('arm_back_upper', 'torso', (xx > 356) & (xx < 386) & (yy > 268) & (yy < 342), sig=1.2, trim=2.3, ink=2.4)
# front hip: the pelvis swings 8 px out over the thigh in idle and 5 px in in the punch. Its outline's last 36 px curve in and taper
# (a fold line either way); the thigh's outline is the master's from y 771 down and draws in under the pelvis above that.
_pw = (S.owner == S.idx['pelvis']) & (S.M[..., 3] >= 128) & (xx > 600); _cxs = np.arange(CW)
_Lp = S.L['pelvis'].astype(np.float32); _Lt = S.L['leg_front_upper']; _xos = np.zeros(CH)
for _y in range(738, 824):                                  # outline x per row, sub-pixel (alpha sum) and smoothed
    _q = np.where(_pw[_y] | ((S.owner[_y] == S.idx['leg_front_upper']) & (S.M[_y, :, 3] >= 128)))[0]; _q = _q[_q > 600].max(); _xos[_y] = _q + (S.M[_y, _q + 1:_q + 4, 3] / 255.0).sum()
_xos[738:824] = ndi.gaussian_filter1d(_xos[738:824], 2.0, mode='nearest')
for _y in range(746, 806):
    _xo = int(round(_xos[_y]))
    _sh = int(round(5.5 * (max(0, 775 - _y) / 29.0) ** 1.5)); _row = S.M[_y]; _new = np.zeros_like(_row); _new[:CW - _sh] = _row[_sh:] if _sh else _row
    _m = (_cxs >= 604) & (_cxs <= _xo + 4) & (S.owner[_y] != S.idx['leg_front_upper']); _Lt[_y, _m] = _new[_m]
    if _y >= 768:
        _k = (_y - 768) / 34.0; _e = _xos[_y] + 1 - 8.5 * _k ** 1.8; _wd = 4.2 * (1 - _k) ** 1.2                      # edge and line width
        _in = np.clip(_e - _cxs, 0, 1); _ln = np.clip(_wd - (_e - _cxs) + .5, 0, 1) * _in; _z = (_cxs > _xo - 16) & (_cxs <= _xo + 4) & (S.owner[_y] == S.idx['pelvis'])
        _cloth_ = _row[:, :3].astype(np.float32); _dk = _z & (S.lum[_y] < 100); _src = int(_xo - 9); _cloth_[_dk] = _row[_src, :3]
        _c = _cloth_ * (1 - _ln[:, None]) + np.array([12, 9, 10]) * _ln[:, None]; _Lp[_y, _z, :3] = _c[_z]
        _Lp[_y, _z, 3] = (_in * 255 * np.clip((802 - _y) / 5.0, 0, 1))[_z]
S.L['pelvis'] = _Lp.round().astype(np.uint8); S.L['leg_front_upper'] = _Lt
DELIB4[:] |= (xx > 600) & (yy >= 746) & (yy <= 806) & ((S.owner == S.idx['pelvis']) | (S.M[..., 3] < 255))
# guard elbow: the ink lump in the corner between the arm's line and the vest stays with the vest; the arm keeps one smooth line
_ey = np.interp(xx, [288, 293, 298, 304, 312, 322], [568.0, 565.0, 561.5, 558.3, 554.5, 549.0]); _ed = (yy - _ey) * .87
_eq = (S.owner == S.idx['arm_back_lower']) & (xx >= 289) & (xx <= 322) & (_ed > -1.5) & (yy < 576)
_et = _eq & (xx >= 293.5 + np.clip(yy - 565, 0, 9) * .4); S.L['torso'][_et] = S.M[_et]; S.L['arm_back_lower'][_eq, 3] = np.round(S.L['arm_back_lower'][_eq, 3] * np.clip(.5 - _ed[_eq], 0, 1)).astype(np.uint8); DELIB4[:] |= _eq
S.L['arm_back_upper'][S.covered('arm_back_upper') & (xx >= 288) & (xx <= 324) & (_ed > -1.5) & (yy < 580)] = 0      # its hidden skin peeked out below that line
# guard elbow: the vest's outline runs on under the arm's (a white speck in the corner at idle 0 s)
_eo = FL.line_mask([tuple(q) for q in _bez((294.6, 569), (295.5, 563), (300, 558.5), (309, 554.5), k=64)], 3.6)
_ez = (_eo > .05) & ((S.covered('torso') & (_front_alpha('torso') >= 250)) | (S.M[..., 3] < 250)); _Lb = S.L['torso']
_new = _ez & (_Lb[..., 3] < np.round(_eo * 255)); _Lb[_new, :3] = (12, 9, 10); _Lb[_new, 3] = np.round(_eo[_new] * 255).astype(np.uint8)
S.L['torso'] = FL.add_ink(_Lb, _eo, within=_ez); DELIB4[:] |= _ez & (S.M[..., 3] < 255)
# guard elbow: a row of light specks in the vest's hidden paint right under the arm's line (seen when the arm lifts 3-5 px, punch
# 0.12-0.3 s): anything lighter than its 9 px neighbourhood there takes that neighbourhood's colour
_lt = S.L['torso'].astype(np.float32); _bz = S.covered('torso') & (xx >= 288) & (xx <= 372) & (yy >= 520) & (yy <= 578) & (_lt[..., 3] >= 250)
_bl = _lt[..., :3] @ np.array([.299, .587, .114], np.float32); _bm = ndi.median_filter(_bl[500:600, 270:390], size=9); _bs = np.zeros_like(_bz)
_bs[500:600, 270:390] = _bl[500:600, 270:390] > _bm + 14; _bs = ndi.binary_dilation(_bs & _bz) & _bz
for _c in range(3): _mc = _lt[500:600, 270:390, _c]; _mc[_bs[500:600, 270:390]] = ndi.median_filter(_mc, size=9)[_bs[500:600, 270:390]]
S.L['torso'] = _lt.round().astype(np.uint8); S.report['elbow_specks_px'] = int(_bs.sum())
# the back thigh's dark slab reaching 40 px under the front thigh (a leftover of the hip seam's shared paint) goes
_sl = S.covered('leg_back_upper') & (xx > 432) & (yy > 800) & (S.L['leg_front_upper'][..., 3] >= 250); S.report['back_thigh_slab_px'] = int((_sl & (S.L['leg_back_upper'][..., 3] > 0)).sum()); S.L['leg_back_upper'][_sl] = 0
# one connected drawing per layer: hidden leftovers deep under the vest (the shoulder end the set-back cut off) go
for _n in ('arm_front_upper', 'neck', 'torso'):
    _lb2, _k2 = ndi.label(S.L[_n][..., 3] >= 8, structure=np.ones((3, 3)))
    for _j in range(1, _k2 + 1):
        _pc = _lb2 == _j
        if not (_pc & (S.owner == S.idx[_n])).any():
            S.L[_n][_pc] = 0
_delib = np.zeros(S.owner.shape, bool)
# nape (last, after underlap): above the nape cut the hidden neck reached the skull's back outline, 3-5 px left of
# the neck's own back line, stair-stepped and not inked -> a tan tab beside the skull when the head tilts forward
# (idle_weave). The neck's back line carried on up (x = 394 + 0.58 (218 - y), measured on the master's outline y 194-218)
# bounds it, inked 3.4 px inside the line where it is hidden.
_bx = 394 + 0.58 * (218 - yy)
_dp = (xx - _bx) * 0.865                      # perpendicular distance inside the line
_hid = (S.L['neck'][..., 3] > 0) & ~S.own('neck') & (yy < 200) & (S.L['head'][..., 3] >= 250)   # not under the skull's anti-aliased edge (the composite)
_NL = FL.add_ink(S.L['neck'], np.clip(1.0 - np.abs(_dp - 1.2) / 1.9, 0, 1).astype(np.float32),
                 within=_hid).astype(np.float32)          # ink first (full alpha), then the anti-aliased cut
_keep = np.clip(_dp + 0.5, 0, 1)
_NL[..., 3] = np.where(_hid, _NL[..., 3] * _keep, _NL[..., 3])
S.report['nape_tab_removed'] = int((_hid & (_keep < 0.5)).sum())
S.L['neck'] = np.clip(_NL.round(), 0, 255).astype(np.uint8)
if _PRE:
    np.savez_compressed(_os.environ['ALPHA_DIFF'], **{f'{k}_pre': v for k, v in _PRE.items()},
                        **{f'{k}_post': S.L[k][..., 3] for k in _PRE})
# a deliberate rest-pose change (none since 12-22: the guard shadow relight is gone) goes into the reference,
# approved/full_b3.png: the composite gate
# is 0 again and any other difference still shows (12-21 review). full_b2.png stays the batch-2 reference.
from splitlib import composite as _composite
_M_b2 = S.M.copy()
_comp = _composite(S.L, S.ORDER)
_delib |= DELIB4 & (_comp != S.M).any(-1)
S.M[_delib] = _comp[_delib]
S.report['reference_b3_px'] = int(_delib.sum())
S.write(J, REV)
# hidden pixels that are the master's own pixel (master_under at the knees/elbows/wrists, knee corners) are real paint
# too: batch 4 must not order paint for them (12-21)
for _n in S.ORDER:
    _Ln = S.L[_n].astype(int)
    used |= S.covered(_n) & (_Ln[..., 3] == 255) & (np.abs(_Ln[..., :3] - S.M[..., :3].astype(int)).max(-1) <= 3)
np.save(S.D / 'b2_used.npy', used)   # pixels painted from deliveries / real fills (expose follow-up)
if used.any():   # full_b3 = what the composite matches (12-22: approved minus the dark slot beside the sleeve tip)
    from splitlib import save
    save(_M_b2, S.D / 'approved' / 'full_b2.png')
    save(S.M, S.D / 'approved' / 'full_b3.png')   # + the relit guard shadow: what the composite matches now
