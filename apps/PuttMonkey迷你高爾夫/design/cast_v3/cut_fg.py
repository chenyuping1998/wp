"""Take the caddie apart (cast v3, 2026-12-26): one drawing -> whole layers with what they hide painted in.

  tail   bag (with strap, clubs and towel)   legR legL   body   armR   armL (with the flag)   _head

The bag hangs from his shoulder and keeps plumb when he leans, so it is a layer of its own behind him.
Traced on source/putt/cast/fg.png, 983x1601, y down.
    python cut_fg.py <out folder>
"""
import json
import sys
from pathlib import Path

import cv2
import numpy as np

from cutlib import INK, Cut, along, biggest, grow, ink_line, load, mix, paste, save, shrink, soft, tube

HERE = Path(__file__).resolve().parent
OUT = Path(sys.argv[1] if len(sys.argv) > 1 else 'D:/AI-work/temp/putt/v3/fg')
OUT.mkdir(parents=True, exist_ok=True)
N = load(HERE.parent / 'source/putt/cast/fg.png')
C = Cut(N)
A = C.A
H, W = A.shape
yy, xx = np.mgrid[0:H, 0:W]
rng = np.random.default_rng(7)
noise = cv2.GaussianBlur(rng.normal(0, 1, (H, W)).astype(np.float32), (0, 0), 0.8)
noise /= noise.std()
P = lambda pts: C.region(pts, False)

CHIN = [(200, 515), (290, 520), (350, 513), (375, 506), (390, 498), (402, 490), (415, 479), (428, 468), (440, 460), (452, 456), (462, 458), (469, 466), (478, 478), (500, 475),
        (530, 480), (570, 472), (590, 462), (605, 454), (620, 444), (640, 430), (651, 400), (653, 350), (653, 300)]
SLEEVE_L = [(331, 572), (326, 590), (324, 605), (328, 617), (329, 640), (331, 660), (336, 690), (341, 712), (345, 735), (338, 758), (332, 775), (329, 797)]
ARM_R = [(588, 535), (602, 539), (612, 547), (625, 562), (640, 583), (656, 607), (673, 632), (690, 658), (703, 680), (707, 692), (701, 708), (694, 720), (703, 737), (709, 757), (716, 775), (722, 800),
         (727, 830), (727, 870), (724, 900), (722, 940), (722, 965), (727, 985), (733, 1000), (739, 1020), (743, 1045), (743, 1065), (739, 1085), (733, 1102), (728, 1130), (690, 1150),
         (676, 1136), (662, 1138), (646, 1134), (639, 1122), (641, 1112), (650, 1103), (660, 1090), (663, 1070), (660, 1050), (654, 1038), (649, 1034), (646, 1048), (644, 1065), (640, 1078), (630, 1086), (620, 1088),
         (610, 1085), (604, 1075), (603, 1060), (606, 1040), (609, 1020), (612, 1005), (620, 990), (632, 978), (644, 967), (651, 952), (651, 940), (645, 900), (640, 870), (634, 830), (631, 800),
         (627, 780), (622, 763), (616, 751), (600, 750), (592, 741), (581, 715), (575, 690), (567, 660), (564, 620), (565, 580), (568, 562), (575, 546)]
HEM_L = [(256, 1072), (270, 1084), (300, 1094.5), (330, 1098), (370, 1099), (410, 1097), (432, 1092)]
HEM_R = [(434, 1096), (450, 1103), (480, 1103), (500, 1099), (530, 1091), (555, 1082), (574, 1074)]
DROP = 8
# between him and what hangs on him: down the strap's left side, then the shorts' right one
BAG_L = [(531, 516), (527, 527), (520, 550), (514, 575), (513, 600), (514, 620), (520, 645), (536, 680), (548, 720), (562, 760), (569, 780), (566, 800), (560, 820), (564, 840), (566, 860), (573, 900), (577, 940),
         (586, 980), (591, 1000), (596, 1025), (599, 1050), (598, 1066), (586, 1078), (577, 1088)]
down = lambda pts: [(x, y + DROP) for x, y in pts]

head = biggest(A & P(CHIN + [(660, -10), (125, -10), (125, 420), (190, 430)]))
armL = biggest(A & P(SLEEVE_L + [(326, 815), (318, 840), (308, 862), (300, 900), (290, 960), (0, 960), (0, 420), (130, 425), (285, 550), (318, 560)]) & ~head)
armR = biggest(A & P(ARM_R))
legL = biggest(A & P(down(HEM_L) + [(436, 1104), (470, 1180), (503, 1400), (503, 1590), (150, 1590), (150, 1440), (300, 1350), (300, 1130)]))
legR = biggest(A & P(down(HEM_R) + [(581, 1084), (586, 1100), (590, 1112), (640, 1200), (720, 1380), (820, 1500), (820, 1601), (545, 1601), (545, 1400), (515, 1250), (470, 1135), (434, 1106)]))
tail = biggest(A & P([(597, 1110), (612, 1104), (636, 1104), (641, 1112), (639, 1122), (646, 1134), (660, 1139), (690, 1143), (760, 1120), (785, 1060), (788, 1010), (796, 999), (801, 985), (801, 940), (860, 925), (983, 925),
                      (983, 1270), (700, 1270), (610, 1180)]) & ~armR & ~legR)
body = biggest(A & ~(head | armL | armR | legL | legR | tail))

L = {}
ORDER = ['tail', 'bag', 'legR', 'legL', 'body', 'armR', 'armL', 'head']
L['head'], headF = C.piece(head, 6, against=body)
L['armL'], armLF = C.piece(armL, 6, against=body, smooth=1.4)
L['armR'], armRF = C.piece(armR, 6, against=body | tail, near=(tail, 3), smooth=1.4)
stray = armRF & (N[..., 1] > 135) & (yy > 728) & (yy < 975) & ~shrink(armRF, 16)
L['armR'][stray, :3] = INK
L['armR'][..., 3] *= ~((yy > 1136) & (xx > 673))
for k, m, a_, b_ in (('legL', legL, 330, 404), ('legR', legR, 505, 574)):
    L[k] = N.copy()
    L[k][..., 3] *= m | (grow(m, 4) & (xx > a_) & (xx < b_) & (yy < 1130))

# ── the tail goes on up behind the hand and the bag ──────────────────────────
TAIL = [(585, 1010), (596, 1050), (612, 1088), (636, 1126), (664, 1158), (700, 1185), (745, 1203), (790, 1206), (835, 1191), (880, 1161), (912, 1125), (930, 1090), (936, 1050), (926, 1005), (902, 975), (878, 967), (850, 976),
        (829, 1000), (823, 1030), (836, 1054), (855, 1061), (874, 1050)]
s0 = along(TAIL, np.array([(684, 1174)], float))[0][0]
known = tail & ~grow(armR, 9) & ~grow(body, 3) & ~grow(legR, 3)
img, _ = C.piece(tail, 2, against=armR & False)
S = along(TAIL, np.stack([xx.ravel(), yy.ravel()], 1).astype(float))[0].reshape(H, W)
keep = tail & (S >= s0)
img[~keep] = 0
img, painted = tube(img, known & (S >= s0 - 1), TAIL, [(0, s0, None, s0)], 40)
img[..., 3] *= grow(biggest(img[..., 3] > 60), 2)
L['tail'] = img

# ── the body ─────────────────────────────────────────────────────────────────
img = N.copy()
rgbN = N[..., :3]


def level(columns):
    """a column of colours, spikes of ink and fur taken out"""
    c = np.stack([cv2.medianBlur(columns[:, i].astype(np.uint8)[:, None], 9)[:, 0] for i in range(3)], -1).astype(np.float32)
    return cv2.GaussianBlur(c, (1, 5), 1.0).reshape(-1, 3)


# behind the right arm the bag's panels and seams run on
hid = armRF | grow(armR, 7)
CREAM, RED = np.array([246, 232, 190], np.float32), np.array([233, 47, 33], np.float32)
seam1 = lambda x: 718 + (x - 695) * .5                 # red over cream
seam2 = lambda x: 866 + (x - 727) * .53                # cream over red
flap = lambda y: 712 - (y - 575) * .17                 # the cream panel's right side
fill = np.where((xx < flap(yy))[..., None], CREAM, RED)
fill = np.where((yy > seam1(xx))[..., None], CREAM, fill)
fill = np.where((yy > seam2(xx))[..., None], RED, fill)
fill = np.where(((yy > 1004) & (yy < 1016))[..., None], CREAM, fill)
shade_ = np.clip((xx - 590) / 90, 0, 1)[..., None]     # darker in under the strap
fill = fill * (np.array([.93, .88, .80], np.float32) * (1 - shade_) + shade_) * (1 + .035 * noise[..., None])
seams = ink_line((H, W), [(flap(540), 540), (flap(690), 690)], 6)
for f_ in (seam1, seam2):
    seams = np.maximum(seams, ink_line((H, W), [(x, f_(x)) for x in (560, 640, 720, 780)], 6))
for y_ in (1001, 1018):
    seams = np.maximum(seams, ink_line((H, W), [(580, y_), (680, y_), (770, y_)], 6))
fill = mix(fill, INK, seams).astype(np.float32)
strap = ink_line((H, W), [(563, 575), (560, 647), (567, 690), (584, 744), (603, 752), (616, 772), (628, 815), (632, 854), (640, 905), (647, 950), (637, 968)], 8)
fill = mix(fill, INK, strap)
# never past the bag's own outline
BAG = P([(560, 520), (640, 520), (780, 540), (775, 900), (771, 1000), (760, 1060), (742, 1100), (725, 1112), (690, 1108), (650, 1106), (584, 1096), (560, 900)])
F = (hid | (P([(636, 1030), (745, 1030), (760, 1070), (728, 1104), (640, 1100)]) & (xx < 742))) & BAG
kF = np.where(F, np.maximum(cv2.GaussianBlur(F.astype(np.float32), (0, 0), 1.2), armR), 0)
img[..., :3] = img[..., :3] * (1 - kF[..., None]) + np.clip(fill, 0, 255) * kF[..., None]
img[F, 3] = 255
# the bag's bottom edge under the hand
edge = ink_line((H, W), [(584, 1101), (650, 1106), (700, 1110), (726, 1108), (745, 1094), (757, 1070)], 9) * grow(armR, 5)
img[..., :3] = mix(img[..., :3], INK, edge)
img[..., 3] = np.maximum(img[..., 3], 255 * edge)

# behind the left sleeve: the shirt's own side
SIDE = [(322, 570), (312, 592), (307, 620), (307, 660), (311, 700), (318, 738), (321, 768), (327, 792), (340, 800)]
shirtL = P(SIDE + [(350, 790), (350, 735), (341, 700), (336, 640), (334, 600), (336, 572)])
G = shirtL & (grow(armL, 7) | (grow(armL, 15) & (C.lum < 75)))
col = np.zeros((H, 3), np.float32)
for y in range(560, 800):
    xs = np.flatnonzero(armL[y] & (xx[y] > 250))
    e = min(W - 6, (xs[-1] if len(xs) else 334) + 14)
    col[y] = rgbN[y, e:e + 4].mean(0)
col[560:800] = level(col[560:800])
side = col[:, None] * np.clip(.74 + (xx[..., None] - 312) / 90, .7, 1) + noise[..., None] * 4
img[..., :3] = np.where(G[..., None], np.clip(side, 0, 255), img[..., :3])
img[G, 3] = 255
rim = ink_line((H, W), SIDE, 9) * grow(armL, 4)
img[..., :3] = mix(img[..., :3], INK, rim)
img[..., 3] = np.maximum(img[..., 3], 255 * rim)

right = P(BAG_L + [(577, 1200), (983, 1200), (983, 0), (531, 0)])
bagF = (body | F) & right & ~head
bodyF = (body | G) & ~right
bag = img.copy()
bag[..., 3] *= bagF | (edge > .04)
bag[..., 3] = np.where(edge > .04, np.maximum(bag[..., 3], 255 * edge), bag[..., 3])
# on behind him: only the dark between the two
reach_ = grow(bagF, 26) & bodyF & (yy > 540) & (yy < 1072)
bag[reach_, :3] = INK
bag[reach_, 3] = 255
near_ = bagF & grow(bodyF, 3)
bag[near_, :3] = mix(bag[..., :3], INK, np.clip((bag[..., :3].mean(-1) - 40) / 30, 0, 1))[near_]
L['bag'] = bag
holder = Cut(img)
holder.A = A
ringed, bodyR = holder.piece(bodyF, 5, against=(armL & (yy < 800)) | (bagF & (yy < 1080)) | (armR & (yy < 560)), smooth=1.2)
ringed[..., 3] = np.maximum(ringed[..., 3], np.where(rim > .04, 255 * np.clip(rim, 0, 1), 0))

# the neck goes on up inside the head
NECK = [(384, 512), (392, 480), (398, 440), (404, 404), (474, 404), (474, 440), (474, 470), (471, 500), (440, 540), (400, 540)]
neck = P(NECK) & grow(head, 5)
src_y = np.where(yy < 545, 545 - np.abs((545 - yy) % 60 - 0), yy).clip(0, H - 1)
src_x = 412 + np.abs((xx - 412 + 460) % 92 - 46)
fur = rgbN[src_y, src_x] * .82
kN = np.maximum(cv2.GaussianBlur(neck.astype(np.float32), (0, 0), 1.6), neck & grow(head, 2)) * (neck | body)
ringed[..., :3] = ringed[..., :3] * (1 - kN[..., None]) + fur * kN[..., None]
ringed[neck, 3] = 255
rims = np.maximum(ink_line((H, W), [(386, 514), (393, 480), (399, 440), (405, 402)], 10), ink_line((H, W), [(473, 492), (475, 470), (475, 440), (474, 402)], 9)) * grow(head, 8)
rims = np.maximum(rims, ink_line((H, W), [(403, 403), (476, 403)], 7))
ringed[..., :3] = mix(ringed[..., :3], INK, rims)
ringed[..., 3] = np.maximum(ringed[..., 3], 255 * rims)
drop = body & (P([(x, y - 3) for x, y in HEM_L] + down(HEM_L)[::-1]) | P([(x, y - 3) for x, y in HEM_R] + down(HEM_R)[::-1])) & (C.lum > 30) & (N[..., 3] > 200)
ringed[drop, :3] = INK
L['body'] = ringed


def thigh(img, mask, x0, x1, y0, top, lean, band):
    """the strip of fur under the hem, mirrored upward inside the shorts"""
    out = img.copy()
    inside = shrink(body, 3)
    for y in range(int(top), int(y0) + 1):
        k = abs((y0 - y + band) % (2 * band) - band)
        xs = np.arange(W, dtype=np.float32) - lean * (y0 - y)
        row = cv2.remap(img[int(y0 + k)][None], xs[None], np.zeros((1, W), np.float32), cv2.INTER_LINEAR)[0]
        sel = (np.arange(W) >= x0) & (np.arange(W) <= x1) & ~mask[y] & inside[y]
        out[y, sel] = row[sel]
    for x in np.flatnonzero(mask.any(0)):
        t = mask[:, x].argmax()
        for y in range(t - 1, t - 9, -1):
            if out[y, x, 3] < 200 and body[y, x]:
                out[y, x] = out[t, x]
    return out


L['legL'] = thigh(L['legL'], legL, 300, 430, 1112, 1010, 0.05, 22)
L['legR'] = thigh(L['legR'], legR, 460, 588, 1116, 1010, -0.3, 22)
for k, a_, b_ in (('legL', 317, 411), ('legR', 484, 592)):
    solid = L[k][..., 3] > 90
    L[k][..., 3] *= np.where(yy < 1130, grow(shrink(solid, 3), 7) & ((yy > 1112) | ((xx > a_ - (1112 - yy) * (.35 if k == 'legR' else 0)) & (xx < b_ - (1112 - yy) * (.3 if k == 'legR' else 0)))), 1)

for k, im in L.items():
    im[..., :3] = np.where(im[..., 3:] > 0, im[..., :3], 0)
    save(OUT / f"{k if k != 'head' else '_head'}.png", im)
json.dump({'size': [W, H], 'order': ORDER}, open(OUT / 'layers.json', 'w'))
comp = np.zeros((H, W, 4), np.float32)
for k in ORDER:
    comp = paste(comp, L[k])
save(OUT / '_full.png', comp)
bg = np.array([150, 170, 150], np.float32)
flat = lambda im: im[..., :3] * im[..., 3:] / 255 + bg * (1 - im[..., 3:] / 255)
diff = np.abs(flat(comp) - flat(N)).max(-1)
print('rest vs drawing: mean', round(float(diff[A].mean()), 2), 'px over 60:', int((diff > 60).sum()))
# a look at every layer on its own
cells = [flat(L[k])[::2, ::2] for k in ORDER if k != 'legL'] + [np.dstack([np.clip(diff * 2, 0, 255)] * 3)[::2, ::2]]
save(OUT / '_look.png', np.dstack([np.vstack([np.hstack(cells[:4]), np.hstack(cells[4:])]), np.full((H // 2 * 2 + 2 if H % 2 else H, W // 2 * 4 + 4 if W % 2 else W * 2), 255)[: cells[0].shape[0] * 2, : cells[0].shape[1] * 4]]).astype(np.float32))
