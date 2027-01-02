"""Take the golfer apart (cast v3, 2026-12-25): one drawing -> whole layers with what they hide painted in.

  tail   legR legL   body   towel   armR armL   club   handL handR (the hands again, in front of the grip)   head

Traced on the drawing itself, source/putt/cast/mg.png, 983x1600, y down.
    python cut_mg.py <out folder>
"""
import json
import sys
from pathlib import Path

import cv2
import numpy as np

from cutlib import INK, Cut, along, biggest, grow, ink_line, load, lum, mix, paste, sample, save, shrink, soft, tube

HERE = Path(__file__).resolve().parent
SRC = HERE.parent / 'source/putt/cast/mg.png'
OUT = Path(sys.argv[1] if len(sys.argv) > 1 else 'D:/AI-work/temp/putt/v3/mg')
OUT.mkdir(parents=True, exist_ok=True)

N = load(SRC)
C = Cut(N)
A = C.A
H, W = A.shape
yy, xx = np.mgrid[0:H, 0:W]
rng = np.random.default_rng(7)
noise = cv2.GaussianBlur(rng.normal(0, 1, (H, W)).astype(np.float32), (0, 0), 0.8)
noise /= noise.std()
smooth = lambda t: np.clip(t, 0, 1) ** 2 * (3 - 2 * np.clip(t, 0, 1))

# ── the lines the drawing is cut along (the middle of its ink) ───────────────
CHIN = [(300, 452), (344, 456), (351, 458), (362, 455), (372, 458), (385, 464), (395, 466), (407, 469), (420, 468), (430, 469), (445, 470),
        (460, 471), (475, 471), (487, 471), (502, 470), (515, 466), (530, 457), (542, 447), (560, 432), (577, 416), (595, 402), (602, 391),
        (608, 381), (620, 366), (640, 352)]
HOLE_L = [(352, 459), (343, 468), (334, 477), (329, 485), (319, 500), (313, 515), (309, 530), (306, 545), (305, 560), (306, 575), (309, 590),
          (313, 602), (314, 615), (314, 630), (316, 642), (319, 655), (321, 665), (323, 680), (323, 690), (317, 700), (314, 710), (311, 720),
          (305, 735), (302, 750), (300, 765), (299, 780), (297, 795), (291, 805)]
HOLE_R = [(730, 440), (719, 447), (707, 448), (695, 449.5), (684, 454), (672, 462), (664, 471), (654, 484), (645, 500), (637.5, 517), (632, 530),
          (628, 542), (627, 557), (627, 572), (629, 591), (632, 607), (637, 620), (644, 632), (651, 641), (658, 650), (664, 662), (669, 672),
          (674, 682), (677, 695), (681, 707), (686, 716), (692, 720), (700, 721), (710, 721), (710, 740), (722, 745)]
FORE_R_IN = [(722, 745), (726, 757), (734, 790), (746, 825), (766, 856), (787, 884), (799, 900), (804, 920), (803, 935), (789, 947), (780, 973),
             (780, 1000), (772, 1023), (764, 1040)]
FORE_R_OUT = [(898, 914), (888, 900), (882, 882), (876, 866), (875, 852), (880, 830)]
CURL_R = [(872, 790), (864, 765), (858, 740), (854, 710), (851, 690), (851, 660)]
HEM_L = [(262, 1100), (267, 1093), (300, 1115.5), (330, 1125), (365, 1130), (400, 1131.5), (440, 1129.5), (465, 1125), (482, 1118), (496, 1112)]
HEM_R = [(500, 1122), (510, 1128), (520, 1138), (540, 1145), (580, 1147), (620, 1144.5), (670, 1134.5), (715, 1120.5), (750, 1106), (770, 1092)]
DROP = 4                                               # the hem's whole line stays with the shorts


def hip(px):
    return [(240 + x / 2, 760 + y / 2) for x, y in px]


TOWEL = hip([(728, 128), (742, 118), (760, 112), (775, 108), (783, 103), (800, 98), (815, 98), (825, 92), (845, 90), (865, 95), (880, 108), (892, 130),
             (903, 170), (915, 215), (930, 270), (945, 330), (960, 390), (975, 450), (990, 505), (990, 505), (985, 520), (950, 535), (915, 552),
             (886, 567), (886, 567), (888, 590), (893, 620), (897, 640), (885, 650), (880, 655), (881, 680), (875, 690), (840, 685), (800, 675),
             (760, 663), (735, 660), (722, 652), (724, 620), (728, 580), (733, 540), (735, 522), (720, 522), (712, 510), (716, 460), (720, 400),
             (724, 330), (730, 260), (738, 200), (752, 194), (746, 168), (735, 146)])

head = A & C.region(CHIN + [(700, 300), (700, -20), (150, -20), (150, 452)], False) & C.region(
    [(150, -20), (700, -20), (700, 352), (640, 352)] + CHIN[::-1] + [(150, 452)], False)
armL = A & C.region([(352, 459), (352, 459)] + HOLE_L[1:] + [(291, 805), (291, 805), (262, 860), (222, 878), (222, 878), (226, 900), (208, 955), (212, 1000), (180, 1025),
                     (150, 1060), (40, 1060), (40, 700), (180, 500), (300, 440)], False)
armR = A & C.region(HOLE_R + FORE_R_IN[1:] + [(764, 1100), (860, 1110), (950, 1080), (950, 960)] + FORE_R_OUT + CURL_R + [(860, 600), (800, 470), (740, 425)], False)
club_all = A & C.region([(118, 1046), (125, 1010), (133, 1010), (134, 990), (136, 957), (142, 945), (152, 938), (159, 936), (164, 950), (165, 975), (168, 990), (178, 1003), (190, 1012), (170, 1062), (130, 1390),
                         (170, 1470), (170, 1545), (0, 1545), (0, 1440), (60, 1440)], False)
stub = A & C.region([(200, 872), (216, 874), (226, 892), (216, 926), (206, 952), (200, 948), (203, 920), (203, 895)], False)
armL &= ~club_all & ~stub
down = lambda pts: [(x, y + DROP) for x, y in pts]
legL = A & C.region(down(HEM_L) + [(520, 1200), (545, 1400), (545, 1530), (180, 1530), (180, 1330), (300, 1200), (262, 1130)], False)
legR = A & C.region(down(HEM_R) + [(780, 1200), (910, 1400), (910, 1600), (615, 1600), (615, 1350), (560, 1260), (500, 1160)], False)
towel = A & C.region(TOWEL, False)
tail = A & C.region([(738, 878), (737, 893), (739, 915), (742, 940), (744, 960), (800, 960), (983, 1000), (983, 640), (850, 640), (850, 800), (780, 860)], False) & ~armR
# the curl stands free of the forearm: what is thinner than a line there is the forearm's own
open9 = grow(shrink(tail, 9), 10) & tail
tail = np.where((yy < 815) & (xx < 905), open9, tail)
head, armL, armR, legL, legR = (biggest(m) for m in (head, armL, armR, legL, legR))
tail = biggest(tail, 2)
trim = C.region([(690, 711), (718, 711), (718, 742), (711, 739)], False) | C.region([(607, 381), (607, 340), (660, 340), (660, 399), (632, 396), (619, 386)], False)
body = biggest(A & ~(head | armL | armR | towel | tail | legL | legR | club_all | stub | trim))

L = {}
ORDER = ['tail', 'legR', 'legL', 'body', 'towel', 'armR', 'armL', 'club', 'handL', 'handR', 'head']

# ── front pieces: the whole ink line is theirs ───────────────────────────────
L['head'], headF = C.piece(head, 6, against=body)
L['towel'], towelF = C.piece(towel, 8, against=body, smooth=3.0)
L['armR'], armRF = C.piece(armR, 6, against=body | tail, near=(tail, 1), smooth=1.6)
L['armR'][..., 3] *= grow(biggest(L['armR'][..., 3] > 60), 2)
rgb = L['armR'][..., :3]                               # what the tail left in the forearm's line
m = armRF & grow(tail, 6) & (C.lum > 40) & ~shrink(armR | ~A, 8)
rgb[m] = INK
for k, m, a_, b_ in (('legL', legL, 354, 470), ('legR', legR, 584, 698)):
    L[k] = N.copy()
    L[k][..., 3] *= m | (grow(m, 4) & (xx > a_) & (xx < b_) & (yy < 1170))      # on under the hem's line

# ── the left arm and what it holds ───────────────────────────────────────────
imgL, armLF = C.piece(armL, 5, against=body | club_all | stub, smooth=1.4)
front = imgL.copy()                                   # the hand as drawn, with the gap the grip shows through
gap = C.region([(131, 1000), (133, 985), (134, 957), (141, 945), (152, 937), (160, 935), (166, 950), (166, 975), (168, 988), (160, 998), (146, 1004)], False)
back = imgL.copy()
g = gap & ~armL
shade = np.clip((yy - 940) / 60, 0, 1)[..., None]
back[g, :3] = (np.array([176, 98, 52], np.float32) * (1 - 0.35 * shade))[g]
rim = grow(~(gap | armLF), 5) & gap
back[rim, :3] = INK
back[..., 3] = np.maximum(back[..., 3], 255 * soft(gap))
L['armL'] = back
hl = front.copy()
hl[..., 3] *= np.clip((yy - 838) / 16, 0, 1)
L['handL'] = hl
hr = L['armR'].copy()
hr[..., 3] *= np.clip((yy - 905 + (xx - 850) * -0.25) / 16, 0, 1)
L['handR'] = hr

# ── the putter: a real grip all the way up through the fist ─────────────────
d = np.array([-0.1785, 0.9839])
nrm = np.array([0.9839, 0.1785])
club = np.zeros_like(N)
club[club_all] = N[club_all]
P0 = np.array([141.0, 1045.0])
rel = np.stack([xx - P0[0], yy - P0[1]], -1).astype(np.float64)
t = rel @ d
v = rel @ nrm
LONGER = 46                                            # the grip runs this much further down: room for a second hand
TOP = -168
strip = (np.abs(v) < 26) & (t > TOP - 6) & (t < LONGER + 16)
club[(np.abs(v) < 40) & (t < LONGER + 16)] = 0
src_t = np.where(t > LONGER - 14, t - LONGER, 0)
u = np.where(t > LONGER - 14, 0, LONGER - 14 - t)
span = 24.0
u = np.abs((u + span) % (2 * span) - span)
src_t = np.where(t > LONGER - 14, src_t, -14 - u)
sx = P0[0] + d[0] * src_t + nrm[0] * v
sy = P0[1] + d[1] * src_t + nrm[1] * v
prem = N.copy()
prem[..., :3] *= prem[..., 3:] / 255
got = sample(prem, sx, sy)
a = got[..., 3:]
rgb = np.where(a > 1, got[..., :3] / np.maximum(a, 1) * 255, 0)
half = 17.5
inky = np.clip((np.abs(v) - (half - 6)) / 1.5, 0, 1)[..., None]
grip = rgb * (1 - inky) + INK * inky
round_top = np.where(t < TOP + 14, np.sqrt(np.maximum(0, 1 - np.clip((TOP + 14 - t) / 14, 0, 1) ** 2)) * half, half)
edge = np.clip(round_top + 0.5 - np.abs(v), 0, 1)
topink = np.clip((np.abs(v) - (round_top - 6)) / 1.5, 0, 1)[..., None]
grip = np.where((t < TOP + 14)[..., None], grip * (1 - topink) + INK * topink, grip)
inside = strip & (t < LONGER - 4)
club[inside, :3] = grip[inside]
club[inside, 3] = 255 * edge[inside]
low = strip & (t >= LONGER - 4) & (t < LONGER + 16)
club[low, :3] = rgb[low]
club[low, 3] = a[low, 0]
under = (np.abs(v) < 40) & (t >= LONGER + 4) & (t < LONGER + 16) & (club[..., 3] < 200) & club_all
club[under] = N[under]
L['club'] = club

# ── the tail: on behind the forearm, and in behind the shorts ───────────────
TAIL = [(600, 902), (660, 908), (700, 911), (735, 914), (765, 915.5), (800, 916), (850, 907), (890, 886), (915, 867), (937, 840), (953, 803), (958, 770), (953, 737),
        (942, 708), (923, 695), (905, 693), (887, 702), (877, 718), (878, 740), (890, 755), (902, 755)]
pts = np.array([(757, 915), (784, 917), (917, 866)], float)
s, _, _, total = along(TAIL, pts)
tail_known = tail & ~grow(body, 2) & ~(grow(armR, 5) & (yy > 845))
img_tail, _ = C.piece(tail, 3, against=armR & (yy < 800))
img_tail[~(tail_known | ((yy < 800) & (img_tail[..., 3] > 0)))] = 0
img_tail, painted = tube(img_tail, tail_known, TAIL, [(0, s[0], None, s[0]), (s[1], s[2], s[1], s[2])], 36)
img_tail[..., 3] *= grow(biggest(img_tail[..., 3] > 60), 2)
L['tail'] = img_tail

# ── the body ─────────────────────────────────────────────────────────────────
rgbN = N[..., :3]
SIDE = [(700, 792), (711, 818), (723, 850), (731, 890), (736, 940), (739, 985), (746, 1030), (757, 1088)]
under_towel = (grow(towelF, 2) | (grow(towel, 16) & (C.lum < 40) & body)) & ~armR
shorts = C.region([(600, 780)] + SIDE + [(768, 1092), (715, 1124), (600, 1150), (560, 1100), (580, 900)], False)
hem_y = np.interp(xx[0], [560, 590, 610, 640, 670, 700, 720], [842, 831, 822, 808, 801, 794, 780])[None]      # the vest's lower edge
F = under_towel & (shorts | grow(shorts, 6)) & (yy > hem_y - 2)
reds = (body & ~grow(towel, 9) & (rgbN[..., 0] > 200) & (rgbN[..., 1] < 78) & (rgbN[..., 2] < 72) & (yy > 860) & (xx > 480)).astype(np.float32)
den = cv2.GaussianBlur(reds, (0, 0), 26) + 1e-5
fill = np.dstack([cv2.GaussianBlur(rgbN[..., i] * reds, (0, 0), 26) / den for i in range(3)])
fill = np.where(den[..., None] > 2e-4, fill, np.array([236, 50, 36], np.float32)).astype(np.float32)
lines = np.zeros((H, W), np.float32)
for poly_ in ([(600, 280), (715, 277), (800, 285), (900, 292), (985, 285)], [(620, 395), (715, 371), (800, 368), (890, 372), (985, 372)],
              [(600, 468), (720, 445), (800, 440), (900, 436), (985, 440)], [(560, 558), (725, 543), (800, 536), (900, 522), (1000, 492)],
              [(530, 632), (730, 628), (800, 622), (890, 605), (1010, 571)], [(545, 715), (640, 712), (760, 705), (885, 690), (1025, 636)],
              [(742, 200), (748, 400), (760, 560), (778, 750)], [(808, 200), (820, 400), (838, 560), (860, 742)], [(872, 200), (890, 400), (912, 540), (942, 650)],
              [(912, 200), (935, 400), (960, 540), (988, 640)]):
    lines = np.maximum(lines, ink_line((H, W), hip(poly_), 4))
fill = mix(fill, [38, 88, 46], 0.86 * lines)
fill = mix(fill, [246, 196, 96], 0.8 * ink_line((H, W), hip([(600, 330), (712, 310), (800, 312), (900, 322), (985, 326)]), 2))
belt = C.region(hip([(700, 60), (980, 40), (935, 85), (940, 130), (900, 150), (830, 172), (760, 196), (700, 208)]), False)
fill = mix(fill, [88, 47, 24], soft(belt, 1.0))
fill = mix(fill, INK, ink_line((H, W), hip([(700, 212), (760, 200), (830, 176), (900, 154), (945, 134)]), 5))
fill = mix(fill, INK, ((yy > hem_y - 3) & (yy < hem_y + 6)).astype(np.float32))
fill += noise[..., None] * 5
fill = mix(fill, INK, ink_line((H, W), SIDE, 10))
img = N.copy()
kF = cv2.GaussianBlur(F.astype(np.float32), (0, 0), 1.6)
kF = np.where(F, np.maximum(kF, towelF), np.where(grow(towelF, 6) & body, kF * 0.9, 0))
img[..., :3] = mix(img[..., :3], [0, 0, 0], 0 * kF) * (1 - kF[..., None]) + np.clip(fill, 0, 255) * kF[..., None]
img[F, 3] = 255
bodyF = body | F
holder = Cut(img)
holder.A = A
ringed, bodyR = holder.piece(bodyF, 5, against=armL | (armR & (yy < 722)), smooth=1.4)

# the collar and the neck go on up behind the jaw
RIM_L = [(338, 467), (350, 456.5), (357, 445), (366, 433), (380, 421), (410, 405)]
RIM_R = [(634, 403), (624, 399.5), (616, 391), (608, 382), (596, 375), (580, 376), (562, 386)]
neck = C.region([(382, 474), (396, 440), (408, 404), (562, 388), (545, 432), (512, 480), (470, 520), (420, 500)], False)
colL = C.region([(350, 464)] + RIM_L[1:] + [(406, 440), (404, 482), (380, 480)], False)
colR = C.region([(618, 402)] + RIM_R[2:] + [(545, 410), (520, 440), (492, 478), (505, 496), (540, 470), (590, 425)], False)
H1 = grow(head, 4) & (neck | colL | colR) & ~armL
fur = N[(yy + 330).clip(0, H - 1), (xx + 330).clip(0, W - 1), :3] * np.array([0.72, 0.68, 0.66], np.float32)
cream = np.array([244, 222, 170], np.float32) + noise[..., None] * 4
paint = np.where((colL | colR)[..., None], cream, fur)
paint = mix(paint, INK, ink_line((H, W), [(404, 486), (405, 440), (409, 400)], 6) + ink_line((H, W), [(494, 484), (521, 441), (546, 411), (566, 390)], 6))
kP = cv2.GaussianBlur(H1.astype(np.float32), (0, 0), 1.8)
kP = np.where(grow(head, 2), H1, kP * (H1 | body)).astype(np.float32)
ringed[..., :3] = ringed[..., :3] * (1 - kP[..., None]) + paint * kP[..., None]
bodyR |= H1
ringed[..., 3] = np.where(H1, 255 * soft(bodyR), ringed[..., 3])
# what is left of the jaw's line along the seam
rest = grow(head, 7) & C.region([(350, 464), (366, 433), (410, 405), (404, 482), (380, 480)], False) | grow(head, 7) & C.region([(618, 402), (600, 378), (545, 410), (510, 462), (520, 480), (560, 450), (606, 418)], False)
rest &= (ringed[..., :3].mean(-1) < 165) & ~(ink_line((H, W), [(494, 484), (521, 441), (546, 411), (566, 390)], 12) + ink_line((H, W), [(404, 486), (405, 440), (409, 400)], 12) > .1)
kR = cv2.GaussianBlur(grow(rest, 1).astype(np.float32), (0, 0), 0.8)
ringed[..., :3] = ringed[..., :3] * (1 - kR[..., None]) + cream * kR[..., None]
rim_ = np.maximum(ink_line((H, W), RIM_L, 9), ink_line((H, W), RIM_R, 9)) * grow(head, 26)
top_ = ink_line((H, W), [(406, 404), (480, 398), (566, 385)], 7)
rim_ = np.clip(np.maximum(rim_, top_) * 1.15, 0, 1)
ringed[..., :3] = mix(ringed[..., :3], INK, np.where(rim_ > .04, np.maximum(rim_, ringed[..., 3] < 90), 0))
ringed[..., 3] = np.maximum(ringed[..., 3], 255 * rim_)
# the hem's line, whole
drop = body & (C.region([(p[0], p[1] - 3) for p in HEM_L] + down(HEM_L)[::-1], False) | C.region([(p[0], p[1] - 3) for p in HEM_R] + down(HEM_R)[::-1], False))
drop &= (C.lum > 30) & (N[..., 3] > 200)
ringed[drop, :3] = INK
L['body'] = ringed


# ── the thighs go on up inside the shorts ────────────────────────────────────
def thigh(img, mask, x0, x1, y0, top, lean, safe, band=34):
    """mirror the strip of fur under the hem upward; `lean` px sideways per px up. Only where the shorts hide it."""
    out = img.copy()
    inside = body | towel                              # near the leg's own sides only well inside the shorts
    inside = np.where((xx < safe[0]) | (xx > safe[1]), shrink(inside, 3), inside)
    for y in range(int(top), int(y0) + 1):
        k = abs((y0 - y + band) % (2 * band) - band)
        xs = np.arange(W, dtype=np.float32) - lean * (y0 - y)
        row = cv2.remap(img[int(y0 + k)][None], xs[None], np.zeros((1, W), np.float32), cv2.INTER_LINEAR)[0]
        sel = (np.arange(W) >= x0) & (np.arange(W) <= x1) & ~mask[y] & inside[y]
        out[y, sel] = row[sel]
    # the few rows left between the two, at the sides
    for x in np.flatnonzero(mask.any(0)):
        top_ = mask[:, x].argmax()
        if xx[0, x] < safe[0] or xx[0, x] > safe[1]:
            for y in range(top_ - 1, top_ - 8, -1):
                if out[y, x, 3] < 200 and (body | towel)[y, x]:
                    out[y, x] = out[top_, x]
    return out


L['legL'] = thigh(L['legL'], legL, 280, 480, 1145, 1040, -0.40, (335, 452))
L['legR'] = thigh(L['legR'], legR, 505, 730, 1160, 1050, -0.46, (575, 688), 26)
for k in ('legL', 'legR'):
    solid = L[k][..., 3] > 90
    body_of = grow(shrink(solid, 3), 7)
    L[k][..., 3] *= np.where(yy < 1180, body_of, 1)

for k, im in L.items():
    im[..., :3] = np.where(im[..., 3:] > 0, im[..., :3], 0)
    save(OUT / f"{k if k != 'head' else '_head'}.png", im)          # the head itself comes from face.py
json.dump({'size': [W, H], 'order': ORDER}, open(OUT / 'layers.json', 'w'))

# ── does it still add up to the drawing? ─────────────────────────────────────
comp = np.zeros((H, W, 4), np.float32)
for k in ORDER:
    comp = paste(comp, L[k])
save(OUT / '_full.png', comp)
bg = np.array([150, 170, 150], np.float32)
flat = lambda im: im[..., :3] * im[..., 3:] / 255 + bg * (1 - im[..., 3:] / 255)
diff = np.abs(flat(comp) - flat(N)).max(-1)
print('rest vs drawing: mean', round(float(diff[A].mean()), 2), 'px over 60:', int((diff > 60).sum()))
save(OUT / '_diff.png', np.dstack([np.clip(diff * 2, 0, 255)] * 3 + [np.full((H, W), 255)]).astype(np.float32))
