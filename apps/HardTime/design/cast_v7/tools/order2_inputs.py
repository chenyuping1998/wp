#!/usr/bin/env python3
"""Hard Time inmates, Codex batch 2 (12-21): hole inputs for the underpaint / raised-arm / blink / open-hand order.
  /Applications/anaconda3/bin/python3 -I tools/order2_inputs.py
Writes ../cast_brief/inmates_1221/batch2/inputs/<item>-input.png, placement.json and _check/<item>.jpg (input
beside the master crop, for Claude only).

Every input is the approved master (the raw delivery pixels; same canvas as <who>/approved/full.png) on flat
magenta, the region to paint pure green #00FF00 (art-request-rules: holes in the input, never "remove X" on a whole
master; a removed hand goes with its whole arm). Parts come from the rough split's owner map: only pixels the master
shows, never the placeholder fills. Small parts are enlarged (Hairpin Heat 11-24: Codex cannot edit a 28x12 eye).
placement.json, per input and panel: crop (x0, y0, x1, y1) in master px (y0 may be < 0: the raised arms go past
the top), scale, offset (canvas px of the crop's corner): source_xy = crop_xy0 + (canvas_xy - offset) / scale."""
import sys, os, json
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from pathlib import Path
import numpy as np
from PIL import Image
from scipy import ndimage as ndi
from splitlib import poly

HERE = Path(__file__).resolve().parent.parent
OUT = HERE.parent / 'cast_brief/inmates_1221/batch2'
RAW = {'digger': HERE.parent / 'cast_brief/inmates_1221/delivery/inmate-digger-full-r2-a.png',
       'bruiser': HERE.parent / 'cast_brief/inmates_1221/delivery/inmate-bruiser-full-b.png'}
GREEN = (0, 255, 0)
MAG = (255, 0, 255)
H, W = 1536, 1024
PADT = 340                                   # rows of magenta above the master for the raised arms
yy, xx = np.mgrid[0:H, 0:W]
pyy, pxx = np.mgrid[-PADT:H, 0:W]            # padded frame coordinates (master px)


class Who:
    def __init__(self, who):
        self.who = who
        self.raw = np.asarray(Image.open(RAW[who]).convert('RGB')).copy()
        self.key = np.asarray(Image.open(HERE / who / 'approved/full.png').convert('RGBA'))
        self.owner = np.load(HERE / who / 'owner.npy')
        self.names = json.load(open(HERE / who / 'owner_names.json'))
        self.alpha = self.key[..., 3] > 0

    def part(self, *ns):
        m = np.zeros((H, W), bool)
        for n in ns:
            m |= self.owner == self.names.index(n)
        return m

    def alone(self, mask):
        """the master's own pixels of `mask` (keyed, anti-aliased edge kept) over flat magenta"""
        a = (self.key[..., 3:4] / 255.0) * mask[..., None]
        return (self.key[..., :3] * a + np.array(MAG) * (1 - a)).round().astype(np.uint8)


def capsule(p, q, r, X=xx, Y=yy):
    p, q = np.array(p, float), np.array(q, float)
    d = q - p; L2 = max(d @ d, 1e-9)
    t = np.clip(((X - p[0]) * d[0] + (Y - p[1]) * d[1]) / L2, 0, 1)
    return np.hypot(X - (p[0] + t * d[0]), Y - (p[1] + t * d[1])) <= r


def disc(c, r, X=xx, Y=yy):
    return np.hypot(X - c[0], Y - c[1]) <= r


def ellipse(c, rx, ry, X=xx, Y=yy):
    return ((X - c[0]) / rx) ** 2 + ((Y - c[1]) / ry) ** 2 <= 1


def pad(img_or_mask, fill):
    a = np.asarray(img_or_mask)
    out = np.empty((H + PADT,) + a.shape[1:], a.dtype); out[...] = fill
    out[PADT:] = a
    return out


def place(rgb, hole, crop, size, padded=False):
    """crop (master px) -> resized to `size`; hole painted green. Returns canvas array + placement record."""
    x0, y0, x1, y1 = crop
    oy = PADT if padded else 0
    im = Image.fromarray(rgb[y0 + oy:y1 + oy, x0:x1])
    hm = Image.fromarray((hole[y0 + oy:y1 + oy, x0:x1] * 255).astype(np.uint8))
    s = min(size[0] / (x1 - x0), size[1] / (y1 - y0))
    w, h = round((x1 - x0) * s), round((y1 - y0) * s)
    im = np.asarray(im.resize((w, h), Image.LANCZOS)).copy()
    hm = np.asarray(hm.resize((w, h), Image.NEAREST)) > 127
    im[hm] = GREEN
    return im, s


def canvas(size, panels):
    """panels: [(arr, scale, crop, (ox, oy))] -> one RGB canvas + placement list"""
    c = np.empty((size[1], size[0], 3), np.uint8); c[...] = MAG
    rec = []
    for arr, s, crop, (ox, oy) in panels:
        h, w = arr.shape[:2]
        c[oy:oy + h, ox:ox + w] = arr
        rec.append({'crop': [int(v) for v in crop], 'scale': s, 'offset': [ox, oy], 'size': [w, h]})
    return c, rec


PLACE = {}
CHECK = []


def save(item, arr, rec, who, note):
    (OUT / 'inputs').mkdir(parents=True, exist_ok=True)
    Image.fromarray(arr).save(OUT / 'inputs' / f'{item}-input.png')
    g = (arr == np.array(GREEN)).all(-1)
    PLACE[f'{item}-input.png'] = {'who': who, 'canvas': [arr.shape[1], arr.shape[0]], 'panels': rec, 'note': note,
                                  'green_px': int(g.sum()), 'map_back': 'source_xy = crop_xy0 + (canvas_xy - offset) / scale'}
    CHECK.append((item, arr))


def hole_of(mask, dil, close=0, fill=True):
    m = ndi.binary_dilation(mask, iterations=dil) if dil else mask.copy()
    if close:
        m = ndi.binary_closing(m, iterations=close)
    return ndi.binary_fill_holes(m) if fill else m


# ====================================================================== the Digger
D = Who('digger')
DJ = json.load(open(HERE / 'digger/joints.json'))
SPOON = poly([(494, 450), (552, 450), (562, 540), (580, 600), (580, 668), (556, 668), (540, 600), (526, 545), (498, 525)])
hand_r = D.part('hand_r_pinch')
rg = D.key[..., 0].astype(int) - D.key[..., 1]
sp = SPOON & hand_r & (rg < 30)
# by shape (3x crop 12-21): the bowl, its neck into the fist, the handle end below it. A colour test alone also took
# the two jacket buttons by the bowl tip (518-528, 447-458) and by the handle end (518-530, 612-625).
bowl_shape = (ellipse((521, 497), 27, 44) & ~disc((523, 450), 5)) | (capsule((524, 528), (528, 544), 6) & (yy < 542))
end_shape = capsule((556, 612), (565, 659), 12) & (xx > 540) & (yy > 611)
# The hand piece also holds the spoon's shadow on the jacket (R-G down to 9, as low as the metal): take the metal
# inside the spoon's own ink rim (the non-ink piece at the bowl / handle centre) plus the rim ink around it.
lum = D.key[..., :3].astype(float) @ [0.299, 0.587, 0.114]
ink = lum < 70


def inside_rim(seeds, shape):
    lab, _ = ndi.label(~ink & shape, structure=np.ones((3, 3)))
    core = np.isin(lab, [lab[y, x] for x, y in seeds if lab[y, x] > 0])
    m = ndi.binary_dilation(core, iterations=4) & (core | ink) & shape
    return ndi.binary_fill_holes(ndi.binary_closing(m, iterations=3)) & shape & hand_r   # dark reflections inside the bowl


bowl = inside_rim([(518, 495), (510, 470), (522, 466), (530, 480)], bowl_shape)
end = inside_rim([(560, 638)], end_shape)
spoon_vis = bowl | end
near = D.part('arm_r_upper', 'arm_r_lower', 'hand_r_pinch')
far = D.part('arm_l_upper', 'arm_l_lower', 'hand_l_hip')
gap = ndi.binary_fill_holes(D.alpha) & ~D.alpha           # enclosed background: the akimbo gap

# D1 body without arms (native canvas)
h_near = hole_of(near, 12, close=20)
h_far = hole_of(far, 10, close=10)
h_far |= gap & ndi.binary_dilation(h_far, iterations=40)
rgb = D.raw.copy()
hole = h_near | h_far
im, s = place(rgb, hole, (0, 0, W, H), (W, H))
arr, rec = canvas((W, H), [(im, s, (0, 0, W, H), (0, 0))])
save('digger-body-noarms', arr, rec, 'digger', 'both arms, the hand on the hip, the near hand and the spoon removed')

# D2 near arm raised overhead, spoon held up (padded, crop 2:3)
SH, EL, WR = (648, 430), (665, 225), (722, 62)               # painted raised pose (master px); upper arm 206 = rest
bowl_up = np.zeros((H + PADT, W), bool)
by, bx = np.nonzero(bowl)
DX, DY = 195, -575                                           # neck (525,545) -> top of the raised fist (720,-30)
bowl_up[by + DY + PADT, bx + DX] = True
rgbp = pad(D.raw, MAG)
rgbp[pad(near, False)] = MAG
src = np.zeros_like(rgbp); src[by + DY + PADT, bx + DX] = D.raw[by, bx]
rgbp[bowl_up] = src[bowl_up]
raised = capsule(SH, EL, 48, pxx, pyy) | capsule(EL, WR, 44, pxx, pyy) | disc((726, 8), 62, pxx, pyy) \
    | capsule((722, -20), (748, 60), 16, pxx, pyy)           # the handle in and below the fist
hole = pad(h_near, False) | raised | (disc(SH, 70, pxx, pyy) & ~pad(D.part('head_idle', 'glasses'), False))
hole &= ~ndi.binary_dilation(bowl_up, iterations=1)
crop = (310, -300, 950, 660)
im, s = place(rgbp, hole, crop, (W, H), padded=True)
arr, rec = canvas((W, H), [(im, s, crop, (0, 0))])
save('digger-raise', arr, rec, 'digger', f'raised near arm: shoulder {SH} elbow {EL} wrist {WR}; spoon bowl moved by ({DX},{DY})')

# D3 face without glasses, D4 the same closed eyes (head crop x4.27)
glasses = D.part('glasses')
crop = (392, 128, 632, 368)
# the hole is the wire's own shapes at 4 px half-width (rims, bridge, near temple run into the hair by the ear, far
# temple stub), not the rough glasses mask: wire fringe outside the green would be "kept exactly" (advisor 12-21)


def ring(c, rx, ry, w):
    r = np.hypot((xx - c[0]) / rx, (yy - c[1]) / ry)
    return np.abs(r - 1) * min(rx, ry) <= w


g_hole = ring((477, 247), 16, 14, 4) | ring((432, 249), 11.5, 15, 4) | capsule((445, 245), (461, 244), 5) \
    | capsule((492, 245), (558, 247), 5) | capsule((413, 247), (424, 247), 5) | ndi.binary_dilation(glasses, iterations=2)
for item, extra in (('digger-face', None), ('digger-blink', ellipse((482, 244), 11, 6) | ellipse((444, 247), 6, 5))):
    hole = g_hole | (extra if extra is not None else False)
    im, s = place(D.raw, hole, crop, (1024, 1024))
    arr, rec = canvas((1024, 1024), [(im, s, crop, (0, 0))])
    save(item, arr, rec, 'digger', 'glasses wire holed' + (' + both eye openings' if extra is not None else ''))

# D2b near arm bent up, fingers on the near rim pushing the glasses up (idle_fidget / 探照燈落下 hold; also the
# mid-raise drawing for the big win). The rest forearm is drawn foreshortened (94 px against a 206 px upper arm), so
# the kit's IK put the elbow on his face; this drawing has its own bend (A17).
rgb = D.raw.copy()
rgb[near] = MAG
push = capsule((645, 445), (585, 600), 50) | capsule((585, 600), (535, 315), 46) | (ellipse((528, 288), 40, 50) & (xx >= 492)) \
    | (disc((648, 430), 55) & ~D.part('head_idle', 'glasses'))
hole = (h_near | push) & ~ndi.binary_dilation(glasses, iterations=3) & ~ellipse((482, 244), 14, 9)
crop = (380, 130, 780, 730)
im, s = place(rgb, hole, crop, (W, H))
arr, rec = canvas((W, H), [(im, s, crop, (0, 0))])
save('digger-glasses-push', arr, rec, 'digger', 'near arm bent up, fingertips on the near rim; hand beside the right cheek')

# D5 both hands open: near forearm (left panel) and far forearm (right panel), each alone, x1.8
panels = []
for (arm, hand, c, r, crop, ox) in (
        (D.part('arm_r_upper', 'arm_r_lower'), hand_r & ~ndi.binary_dilation(spoon_vis, iterations=3), (565, 600), 82, (470, 375, 750, 700), 10),
        (D.part('arm_l_upper', 'arm_l_lower'), D.part('hand_l_hip'), (420, 732), 78, (225, 380, 505, 830), 522)):
    rgb = D.alone(arm)
    hole = (ndi.binary_dilation(hand, iterations=5) | disc(c, r)) & ~arm
    lab, _ = ndi.label(hole)
    hole = np.isin(lab, np.unique(lab[disc(c, r) & hole]))          # no stray specks by the spoon's old outline
    im, s = place(rgb, hole, crop, (500, 1500))
    panels.append((im, s, crop, (ox, (1536 - im.shape[0]) // 2)))
arr, rec = canvas((W, H), panels)
save('digger-hands', arr, rec, 'digger', 'left panel: near arm (hand_r_open); right panel: far arm (hand_l_open)')

# D6 the whole spoon (handle under the fingers), x4
crop = (470, 430, 610, 690)
hole = capsule((524, 541), (554, 612), 13) & ~spoon_vis
im, s = place(D.alone(spoon_vis), hole, crop, (1024, 1536))
arr, rec = canvas((W, H), [(im, s, crop, ((1024 - im.shape[1]) // 2, (1536 - im.shape[0]) // 2))])
save('digger-spoon', arr, rec, 'digger', 'spoon alone; the handle where the fingers covered it holed')

# ====================================================================== the Bruiser
B = Who('bruiser')
BJ = json.load(open(HERE / 'bruiser/joints.json'))
J = {k: (v['x'], v['y']) for k, v in BJ.items()}
guard = B.part('arm_back_upper', 'arm_back_lower', 'fist_back')
lead = B.part('arm_front_upper', 'arm_front_lower', 'fist_front')
rest = B.alpha & ~guard & ~lead
# where the lead arm covers another part (it lies in front of the torso only with its forearm and fist)
lead_over = ndi.binary_dilation(B.part('arm_front_lower', 'fist_front'), iterations=10) & ndi.binary_dilation(rest, iterations=2)
# the lead upper arm is behind the chest, but inside the torso's outline concavity at the armpit it is what the master
# shows: when the arm punches, that opens (expose_map holes on the torso's right side): paint the side of the chest
armpit = ndi.binary_closing(rest, iterations=30) & ~rest & lead & (yy < 700)
lead_over |= ndi.binary_dilation(armpit, iterations=4) & ~(rest & ~ndi.binary_dilation(lead, iterations=4))
# beyond the undershirt's armhole edge the bare side of the chest continues under the lead upper arm (it shows when
# the arm punches away): a 36 px band (vest_edge as in split_bruiser.py)
vest_edge = np.interp(yy, [280, 300, 340, 380, 420, 452, 470, 500, 540, 600], [556, 566, 578, 590, 596, 594, 586, 576, 572, 570])
lead_over |= (xx > vest_edge - 2) & (xx < vest_edge + 36) & (yy > 296) & (yy < 476) & ndi.binary_dilation(lead, iterations=2)

# B1 body without arms (native)
h_guard = hole_of(guard, 12, close=16)
gapb = ndi.binary_fill_holes(B.alpha) & ~B.alpha
h_guard |= gapb & ndi.binary_dilation(h_guard, iterations=40)
rgb = B.raw.copy()
rgb[lead & ~lead_over] = MAG
hole = h_guard | lead_over
im, s = place(rgb, hole, (0, 0, W, H), (W, H))
arr, rec = canvas((W, H), [(im, s, (0, 0, W, H), (0, 0))])
save('bruiser-body-noarms', arr, rec, 'bruiser', 'guard arm holed; lead arm removed (behind the chest: magenta)')

# B2 both upper arms complete: guard upper (left panel), lead upper (right panel), each alone
panels = []
for name, front, sh, el, ext, crop, ox in (
        ('arm_back_upper', ('arm_back_lower', 'fist_back'), J['shoulderB'], J['elbowB'], 0, (150, 230, 460, 640), 8),
        ('arm_front_upper', ('torso', 'neck', 'arm_front_lower', 'fist_front'), J['shoulderF'], J['elbowF'], 0.55,
         (500, 230, 810, 640), 516)):
    vis = B.part(name)
    r = float(ndi.distance_transform_edt(vis).max()) * 1.12 + 6
    d = np.array(sh, float) - np.array(el, float); d /= np.linalg.norm(d)
    top = tuple(np.array(sh, float) + d * r * ext)          # the lead shoulder's round top lies under the chest
    hole = capsule(top, el, r) & B.part(*front) & ~vis
    lab, n = ndi.label(hole)
    if n:
        sz = ndi.sum(np.ones_like(lab), lab, range(1, n + 1))
        hole = np.isin(lab, 1 + np.nonzero(sz >= 60)[0])
    im, s = place(B.alone(vis), hole, crop, (500, 1500))
    panels.append((im, s, crop, (ox, (1536 - im.shape[0]) // 2)))
    PLACE.setdefault('_radii', {})[name] = r
arr, rec = canvas((W, H), panels)
save('bruiser-upper-arms', arr, rec, 'bruiser', 'left panel: guard upper arm under its forearm; right panel: lead upper arm under the chest and the forearm')

# B3 the trousers without the jacket tied round the waist (legs alone, native)
legs = B.part('leg_back_upper', 'leg_back_lower', 'leg_front_upper', 'leg_front_lower')
pel = B.part('pelvis')
band = poly([(J['hipB'][0] - 120, 700), (J['hipF'][0] + 140, 700), (J['hipF'][0] + 150, 880), (J['hipB'][0] - 130, 880)])
thighs = capsule(J['hipB'], J['kneeB'], 105) | capsule(J['hipF'], J['kneeF'], 105) | band
hole = thighs & pel & (yy > 690)
im, s = place(B.alone(legs), hole, (0, 0, W, H), (W, H))
arr, rec = canvas((W, H), [(im, s, (0, 0, W, H), (0, 0))])
save('bruiser-trousers', arr, rec, 'bruiser', 'legs alone; where the tied jacket covered the trousers holed')

# B4 both arms raised, wrapped fists overhead (padded, 2:3). Near (guard, image left) arm: its own V pose beside
# the head (the kit celebrate's back-arm pose crosses the face: the template's back arm is behind the head, his
# guard arm is in front). Far (lead) arm: the kit celebrate's bones.
GS, GE, GW = J['shoulderB'], (195, 128), (262, -95)
LS, LE, LW = J['shoulderF'], (800, 192), (821, 23)
rgbp = pad(B.raw, MAG)
rgbp[pad(lead & ~lead_over, False)] = MAG
raised = capsule(GS, GE, 82, pxx, pyy) | capsule(GE, GW, 74, pxx, pyy) | disc((268, -150), 80, pxx, pyy) \
    | capsule(LS, LE, 80, pxx, pyy) | capsule(LE, LW, 70, pxx, pyy) | disc((826, -40), 76, pxx, pyy)
hole = pad(h_guard | lead_over, False) | raised \
    | ((disc(GS, 80, pxx, pyy) | disc(LS, 80, pxx, pyy)) & ~pad(B.part('head'), False))
crop = (80, -320, 940, 970)
im, s = place(rgbp, hole, crop, (W, H), padded=True)
arr, rec = canvas((W, H), [(im, s, crop, (0, 0))])
save('bruiser-raise', arr, rec, 'bruiser', f'guard arm raised {GS}->{GE}->{GW}; lead arm raised {LS}->{LE}->{LW}')

# B5 blink (head crop x4.27)
crop = (380, 60, 620, 300)
hole = ellipse((522, 164.5), 13, 6) | ellipse((565.5, 160), 4, 3.5)   # far eye stays inside the profile ink
im, s = place(B.raw, hole, crop, (1024, 1024))
arr, rec = canvas((1024, 1024), [(im, s, crop, (0, 0))])
save('bruiser-blink', arr, rec, 'bruiser', 'both eye openings holed')

json.dump(PLACE, open(OUT / 'placement.json', 'w'), indent=1)
(OUT / '_check').mkdir(exist_ok=True)
for item, arr in CHECK:
    t = Image.fromarray(arr); t.thumbnail((700, 700)); t.save(OUT / '_check' / f'{item}.jpg', quality=85)
print({k: v['green_px'] for k, v in PLACE.items() if not k.startswith('_')})
