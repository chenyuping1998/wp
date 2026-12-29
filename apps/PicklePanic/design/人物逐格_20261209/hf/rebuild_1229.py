#!/usr/bin/env python3
"""The 52 drawn frames put together again (12-29). hf_build.py cut the hands that lie on the body: the Pepper's hand on her hip ended at
the apron, the Cook's folded forearms sank into his belly, warts came out twice. The drawings themselves are whole. Here the body, apron
and legs are the rig's own pixels (today's rig: arm_joints_1229), and an arm, a hand or the head is cut along its own ink.

    /Applications/anaconda3/bin/python3 rebuild_1229.py [who-sheet-name ...]   -> ../frames_hf_1229/<who>-<sheet>/<name>.png

Pepper: her skin is green, her clothes red and cream: colour finds the arms. Cook: a green hand on a green belly: LASSO goes round each one
loosely (rig units from the origin between the boots); what can be reached from the lasso's edge without crossing ink is belly."""
import json, os, sys

import cv2
import numpy as np
from PIL import Image, ImageDraw
from scipy import ndimage as nd

HERE = os.path.dirname(os.path.abspath(__file__)); UP = os.path.dirname(HERE); sys.dont_write_bytecode = True
sys.path[:0] = [HERE, UP, os.path.join(UP, '..', 'arm_joints_1229')]
from hf_build import FR, key_magenta, to_frames, tone  # noqa: E402
from held_puppet import GROUPS, ell, fit, move, over  # noqa: E402
from rig_layers import render  # noqa: E402

OUT = os.path.join(UP, 'frames_hf_1229')
NAMES = ['f2', 'f3', 'f4', 'f5', 'f6', 'f7', 'm_f2_f3', 'm_f3_f4', 'm_f4_f5', 'm_f5_f6', 'm_f6_f7', 'm_f7_r', 'm_r_f2']
MOVES = {'pepper': ('bigwin', 'levelup'), 'cook': ('bigwin', 'trigger')}
LASSO = {
    'bigwin-f2': [[(-2, -450), (15, -468), (50, -475), (75, -455), (85, -450), (100, -478), (92, -500), (95, -545), (110, -570), (150, -590), (190, -470), (190, -430), (150, -400), (110, -393), (75, -388), (60, -376), (20, -378), (0, -393), (-4, -420)]],
    'bigwin-f3': [[(72, -590), (85, -625), (150, -635), (190, -560), (190, -440), (140, -430), (115, -446), (98, -470), (98, -540), (85, -553), (72, -568)]],
    'bigwin-f7': [[(18, -525), (18, -550), (45, -577), (80, -580), (105, -557), (112, -518), (150, -540), (195, -530), (195, -440), (150, -420), (110, -426), (85, -453), (55, -476), (38, -493), (20, -496)]],
    'bigwin-m_f2_f3': [[(-125, -512), (-92, -512), (-87, -480), (-89, -430), (-120, -430)],
                       [(-2, -490), (13, -517), (35, -530), (64, -524), (82, -502), (87, -490), (110, -492), (150, -500), (195, -480), (195, -430), (130, -410), (90, -413), (68, -430), (20, -436), (1, -453)]],
    'bigwin-m_f7_r': [[(11, -450), (26, -470), (60, -465), (90, -450), (108, -442), (125, -470), (150, -490), (205, -480), (200, -430), (150, -398), (110, -383), (80, -370), (35, -368), (19, -385), (19, -405), (30, -424), (14, -435)]],
    'bigwin-m_r_f2': [[(22, -415), (33, -442), (60, -450), (85, -440), (105, -434), (120, -460), (140, -480), (195, -490), (195, -440), (150, -403), (110, -388), (90, -373), (60, -360), (30, -370), (21, -390)]],
    'trigger-f2': [[(43, -452), (58, -477), (90, -474), (125, -464), (165, -442), (178, -400), (162, -363), (135, -368), (125, -393), (105, -391), (90, -398), (66, -398), (56, -415), (60, -432), (46, -440)]],
    'trigger-f3': [[(-190, -640), (190, -640), (195, -430), (140, -420), (100, -426), (60, -438), (30, -453), (8, -468), (-5, -468), (-25, -456), (-55, -441), (-100, -428), (-160, -428)]],
    'trigger-m_f2_f3': [[(-195, -520), (-140, -547), (-75, -547), (-60, -530), (-63, -500), (-60, -485), (-70, -470), (-68, -456), (-85, -446), (-110, -448), (-130, -428), (-195, -438)],
                        [(0, -500), (6, -532), (25, -547), (60, -537), (82, -507), (100, -512), (150, -522), (200, -500), (195, -430), (130, -426), (80, -438), (50, -443), (28, -450), (10, -458), (12, -475), (28, -484), (3, -488)]],
    'trigger-m_f3_f4': [[(-112, -482), (-83, -480), (-73, -455), (-76, -428), (-90, -413), (-120, -393), (-170, -398), (-205, -440), (-150, -490)],
                        [(31, -440), (38, -467), (60, -484), (95, -482), (125, -472), (150, -490), (220, -520), (220, -450), (150, -418), (115, -406), (90, -400), (70, -406), (58, -418), (40, -423)]],
    'trigger-m_r_f2': [[(60, -425), (73, -447), (100, -452), (130, -444), (165, -447), (188, -410), (183, -363), (155, -353), (145, -373), (125, -370), (120, -393), (105, -386), (85, -396), (76, -413)]],
    'trigger-f4': [[(91, -420), (96, -447), (110, -467), (140, -467), (175, -492), (220, -470), (180, -423), (150, -383), (115, -378), (103, -388), (95, -405)], [(-162, -457), (-110, -464), (-91, -452), (-92, -410), (-98, -383), (-130, -378), (-162, -410)]],
    'trigger-f5': [[(71, -420), (76, -447), (90, -460), (125, -462), (150, -472), (205, -470), (160, -418), (140, -378), (110, -370), (96, -383), (78, -398)], [(-167, -440), (-120, -462), (-88, -454), (-86, -410), (-90, -383), (-120, -376), (-162, -410)]],
    'trigger-f6': [[(91, -415), (95, -442), (108, -464), (135, -470), (165, -472), (205, -480), (190, -418), (160, -383), (115, -373), (101, -388)], [(-162, -440), (-130, -462), (-90, -464), (-88, -420), (-98, -383), (-130, -376), (-157, -410)]],
    'trigger-f7': [[(76, -425), (83, -454), (110, -464), (140, -457), (170, -480), (220, -460), (165, -408), (150, -383), (115, -378), (98, -390), (83, -398)]],
    'trigger-m_f4_f5': [[(91, -415), (96, -442), (108, -467), (140, -467), (180, -480), (220, -450), (170, -408), (150, -383), (115, -376), (101, -390)], [(-162, -440), (-120, -462), (-91, -457), (-93, -400), (-103, -376), (-140, -383), (-162, -420)]],
    'trigger-m_f5_f6': [[(71, -420), (76, -447), (90, -462), (125, -464), (160, -472), (210, -470), (165, -408), (145, -378), (110, -371), (96, -386), (78, -398)], [(-152, -440), (-115, -457), (-86, -452), (-86, -400), (-93, -376), (-125, -378), (-152, -410)]],
    'trigger-m_f6_f7': [[(91, -415), (95, -442), (108, -467), (140, -464), (165, -480), (220, -470), (180, -408), (150, -383), (115, -376), (101, -390)]],
    'trigger-m_f7_r': [[(76, -400), (86, -432), (110, -450), (145, -442), (170, -470), (215, -450), (170, -398), (162, -363), (130, -350), (100, -348), (83, -375)]],
}
LOOSE = 6                             # the lassos are drawn close; this much is added all round
SEED_BELOW = {'trigger-f3': -480}      # the whole chest above the folded arms is the drawing's: only the lower edge looks for belly
CHEST = -497                          # above this row the Cook's chest is the drawing's
CHEST_L = -485                        # at his left edge a little lower: the rig's scarf tail ends there in a wedge of ink
CHEST_R = {f'bigwin-{n}': -528 for n in ('f4', 'f5', 'f6', 'm_f3_f4', 'm_f4_f5', 'm_f5_f6')}      # arms up: on his right (our right) the line runs above the flank's wart


def chest_line(key, ox, W):
    x = np.arange(W) - ox; k = np.clip((x - 50) / 24, 0, 1); left = np.clip((-50 - x) / 12, 0, 1); return CHEST + (CHEST_R.get(key, CHEST) - CHEST) * k * k * (3 - 2 * k) + (CHEST_L - CHEST) * left




def poly(shape, pts, R):
    m = Image.new('L', shape[::-1]); ImageDraw.Draw(m).polygon([(x + R['ox'], y + R['oy']) for x, y in pts], fill=1); return np.asarray(m) > 0


def red(im): r, g, b = [im[..., i].astype(int) for i in range(3)]; return (im[..., 3] > 128) & (r > 105) & (r > g * 1.7) & (r > b * 1.7)


def biggest(m):
    lab, n = nd.label(m); return lab == 1 + int(np.argmax(nd.sum(m, lab, range(1, n + 1)))) if n else m


class Figure:
    def __init__(self, who):
        self.who = who; self.R = R = json.load(open(f'{FR}/rest_{who}.json')); self.X = json.load(open(f'{HERE}/inputs/xform_{who}.json'))
        self.G = {g: np.asarray(render(who, k)) for g, k in {**GROUPS, 'upper': lambda s: 'arm_0_upper_arm' in s, 'hands': lambda s: 'arm_2_hand' in s}.items()}
        self.rest = Image.open(f'{FR}/rest_{who}.png').convert('RGBA'); self.body = over(self.G['legs'], self.G['trunk'])  # tone: the inks the drawings were matched to

    def drawing(self, sheet, n):
        f = f'{self.who}-{sheet}-{n}-a.png'; p = next(p for p in (f'{HERE}/{d}/{f}' for d in ('delivery_redo', 'delivery', 'delivery_pilot')) if os.path.exists(p)); R, G = self.R, self.G
        D = np.asarray(tone(Image.fromarray(to_frames(key_magenta(np.asarray(Image.open(p).convert('RGB'))), self.X, (R['W'], R['H']))), self.rest))
        ta = G['trunk'][..., 3] > 128; vis = cv2.erode((ta & ~(G['arms'][..., 3] > 40) & ~(G['head'][..., 3] > 40)).astype(np.uint8), ell(10)) > 0
        w = (float(R['ox']), float(np.where(ta.any(1))[0].max() - 170)); th, dx, dy = fit(D, G['trunk'], vis, w, slack=24, angs=range(-2, 3)); return move(D, th, dx, dy, w)

    def join(self, D, M):
        """the drawing's part M over the rig's body; its edge runs in ink, so half a pixel of softness is enough"""
        k = np.minimum(cv2.GaussianBlur(M.astype(np.float32), (0, 0), .8) * 1.6, 1) * (cv2.dilate(M.astype(np.uint8), ell(1)) > 0); p = D.copy(); p[..., 3] = (p[..., 3] * k).round(); return p


def small_holes(m, most):
    lab, k = nd.label(nd.binary_fill_holes(m) & ~m); size = nd.sum(lab > 0, lab, range(1, k + 1)); return m | np.isin(lab, [i + 1 for i in range(k) if size[i] < most])


def with_ink(core, dark, reach):
    """a painted part and the ink round it, no further than the line is thick"""
    M = core.copy()
    for _ in range(reach): M = nd.binary_dilation(M) & (dark | core) | core
    return M


def pepper(f, sheet, n):
    D, R = f.drawing(sheet, n), f.R; oy = int(R['oy']); r, g, b = [D[..., i].astype(int) for i in range(3)]; a = D[..., 3] > 20; yy = np.arange(len(D))[:, None]
    tank = biggest(red(D) & (yy > oy - 600) & (yy < oy - 330)); top = int(np.where(tank.any(1))[0].min())
    f.now, f.top = D, top
    skin = (D[..., 3] > 128) & (g > r + 6) & (g > b + 14) & (g > 38); lab, k = nd.label(skin); box = nd.find_objects(lab); size = nd.sum(skin, lab, range(1, k + 1))
    core = np.isin(lab, [i + 1 for i in range(k) if size[i] >= 30 and box[i][0].stop < oy - 250])
    core |= a & (yy < top - 6) & ~nd.binary_dilation(tank, iterations=8)                                   # face, eyes, teeth, scarf
    ink = a & (D[..., :3].max(-1) < 95); M = with_ink(core, ink, 10)
    M |= small_holes(M, 500) & a & ~tank                                                                   # highlights
    M = core | nd.binary_opening(M, ell(4))                                                                # ends of the drawing's clothes lines that the ink ran on into
    neck = cv2.dilate((skin & (yy > top - 60)).astype(np.uint8), ell(3)).astype(bool) & tank & (yy < top + 34); neck &= cv2.dilate((ink & (yy < top + 40)).astype(np.uint8), ell(1)) < 1
    D = D.copy(); D[neck, :3] = (5, 6, 4); M |= neck                                                       # half the drawings had no line between neck and shirt
    M = M | (nd.binary_dilation(M, iterations=2) & a & ~tank & ~((r > 180) & (g > 150)))
    return f.join(D, M), M


def edge_at(a, y, ox, s):
    x = ox + 40 * s
    while a[y, x]: x += s
    return x - s - ox


def under_arm(a, y, ox):
    ink = (a[y - 2:y + 3, :, :3].max(-1) < 60).mean(0) > .5; x = ox - 62
    while not (ink[x - 3:x + 1].all()): x -= 1
    return x - ox


def meet(D, f, key):
    """the drawn chest is up to 13 px wider than the rig's where the two meet (CHEST): its sides lean in over the last 100 px. A side an
    arm lies on is left alone"""
    ox, oy = int(f.R['ox']), int(f.R['oy']); H, W = D.shape[:2]; yy, xx = np.mgrid[0:H, 0:W].astype(np.float32); dx = np.zeros((H, W), np.float32); said = []
    for s in (-1, 1):
        y = oy + int(CHEST_L if s < 0 else CHEST_R.get(key, CHEST)); w = np.clip((yy - (y - 105)) / 100, 0, 1); w = w * w * (3 - 2 * w); w *= np.clip((y + 45 - yy) / 35, 0, 1)
        e, g = edge_at(D[..., 3] > 128, y, ox, s), edge_at(f.body[..., 3] > 128, y, ox, s); d = e - g
        if s < 0 and abs(d) > 26: d = under_arm(D, y + 6, ox) - under_arm(f.body, y + 6, ox)                    # an arm lies on that edge: the chest's own ink line, from inside
        said.append(int(d))
        if abs(d) > 26: continue
        u = (xx - ox) * s; k = np.where(u < abs(g), np.clip((u - 20) / (abs(g) - 20), 0, 1), np.clip(1 - (u - abs(g) - 14) / 40, 0, 1)); dx += d * k * w
    p = D.astype(np.float32); p[..., :3] *= p[..., 3:] / 255; p = cv2.remap(p, xx + dx, yy, cv2.INTER_LINEAR); p[..., :3] /= np.maximum(p[..., 3:] / 255, 1e-3); return p.clip(0, 255).round().astype(np.uint8), said


def one_black(D, f, key):
    """the flank's flat shade is a little lighter in the drawings than on the rig: it goes over to the rig's towards the chest line"""
    ox, oy = int(f.R['ox']), int(f.R['oy']); H, W = D.shape[:2]; yy, xx = np.mgrid[0:H, 0:W]; mx = D[..., :3].max(-1); y = oy + chest_line(key, ox, W)[None]
    flat = (mx > 26) & (mx < 60) & (D[..., 3] > 200) & (xx > ox + 45); near = flat & (yy > y - 50) & (yy < y + 6); T = f.body; tm = T[..., :3].max(-1); there = (tm > 18) & (tm < 60) & (T[..., 3] > 200) & (xx > ox + 45) & (xx < ox + 120) & (yy > y) & (yy < y + 40)
    if near.sum() < 60: return D
    g = np.median(T[there][:, :3], 0) / np.median(D[near][:, :3], 0); k = np.clip((yy - (y - 110)) / 90, 0, 1)[..., None] * ((mx < 75) & (xx > ox + 40))[..., None]; o = D.astype(np.float32); o[..., :3] *= 1 + (g - 1) * k; return o.clip(0, 255).round().astype(np.uint8)


def whole_warts(D, f, key):
    """a wart on the flank that the chest line would cut in half is left out (the rig has its own lower down); so is f4's hairline crease"""
    ox, oy = int(f.R['ox']), int(f.R['oy']); H, W = D.shape[:2]; yy, xx = np.mgrid[0:H, 0:W]; y = oy + chest_line(key, ox, W)[None]; D = D.copy()
    lit = (D[..., 1] > 62) & (D[..., 3] > 200) & (xx > ox + 78) & (yy > y - 60) & (yy < y + 60); lab, n = nd.label(lit)
    for i in range(n):
        m = lab == i + 1; c = (yy - y)[m]
        if 20 < m.sum() < 900 and c.min() < 0 < c.max() + 6: D[nd.binary_dilation(m, iterations=2) & (D[..., 3] > 200), :3] = (26, 30, 22)
    if key == 'bigwin-f4':
        m = (xx > ox - 60) & (xx < ox + 34) & (yy > oy - 534) & (yy < oy - 490) & ~nd.binary_dilation(red(D), iterations=11); D[m & (np.abs(D[..., :3].astype(int) - (116, 141, 43)).sum(-1) > 24), :3] = (116, 141, 43)
    return D


def cook(f, sheet, n):
    D, R, G = f.drawing(sheet, n), f.R, f.G; D, said = meet(D, f, f'{sheet}-{n}'); D = one_black(D, f, f'{sheet}-{n}'); D = whole_warts(D, f, f'{sheet}-{n}'); print('  chest edges off by', said, end=' '); ba = f.body[..., 3] > 128; a = D[..., 3] > 20; H, W = a.shape; yy, xx = np.mgrid[0:H, 0:W]; oy, ox = R['oy'], R['ox']; key = f'{sheet}-{n}'
    dark = a & (D[..., :3].max(-1) < 80); line = nd.binary_dilation(dark); cream = a & (D[..., 0] > 150) & (D[..., 2] > 95); pale = a & (D[..., 0] >= D[..., 1]) & (D[..., 2] > 85) & (yy < oy - 400) & ~red(D); hands = np.zeros_like(a)
    for pts in LASSO.get(key, ()):
        P = cv2.dilate(poly(a.shape, pts, R).astype(np.uint8), ell(LOOSE)) > 0; edge = P & ~nd.binary_erosion(P); seed = edge & ba & ~line & (np.abs(xx - ox) < 92) & (yy > oy + SEED_BELOW.get(key, -900)); belly = nd.binary_propagation(seed, mask=P & ~line); belly = nd.binary_dilation(belly, iterations=1) & ~dark
        m = P & ~belly & a & ~dark & ~cream; lab, k = nd.label(nd.binary_opening(m) | (m & nd.binary_erosion(P, iterations=9))); size = nd.sum(m, lab, range(1, k + 1))
        hands |= with_ink(np.isin(lab, [i + 1 for i in range(k) if size[i] > 60]) & m, dark & P, 9)
    # beside the body: above the chest line all of it; below, an arm is what hangs on to something well clear of the body, with its ink
    # (the drawing's own flank, a little wider than the rig's, stays out)
    outside = nd.binary_opening(a & ~nd.binary_dilation(ba, iterations=3), ell(5)); lab, k = nd.label(outside); box = nd.find_objects(lab); size = nd.sum(outside, lab, range(1, k + 1))
    M = np.isin(lab, [i + 1 for i in range(k) if size[i] >= 1500 and box[i][0].start < oy - 395]); far = M & ~cv2.dilate(ba.astype(np.uint8), ell(26)).astype(bool)
    low = yy > oy + CHEST - 20; free = a & ~line & low & (D[..., 1] > D[..., 0].astype(int) - 5) & ~cv2.erode(ba.astype(np.uint8), ell(4)).astype(bool); arm = with_ink(nd.binary_dilation(nd.binary_propagation(far & free, mask=free)) & a & ~dark, dark, 10)
    clear = dark & ~cv2.dilate(ba.astype(np.uint8), ell(10)).astype(bool); arm = nd.binary_opening(with_ink(arm, clear, 24), ell(2))                                   # its outer line and shade, whole
    arm = small_holes(arm, 300) & a & ~pale
    M = np.where(yy < oy + chest_line(key, ox, W)[None], nd.binary_dilation(M, ell(9)) & a, arm)
    if key == 'bigwin-m_r_f2': arm &= (xx < ox - 92) | (xx > ox); M = np.where(yy < oy + chest_line(key, ox, W)[None], M, arm)                           # its flank has a pale tear; no arm lies there
    chest = (yy < oy + chest_line(key, ox, W)[None]) & a; scarf = nd.binary_dilation((red(D) | red(G['trunk'])) & (yy < oy - 440), ell(8)) & a
    M = M | chest | scarf | hands
    img = over(f.body, f.join(D, M)); solid = img[..., 3] > 128; M |= small_holes(solid, 400) & ~solid & a & ~pale & (key != 'bigwin-m_r_f2')      # a pocket between arm and body that the drawing has painted
    return f.join(D, M), M


def build(f, sheet, n):
    part, M = (pepper if f.who == 'pepper' else cook)(f, sheet, n); body = f.body.copy()
    if f.who == 'cook':                                                                                     # above the chest line the rig's trunk is not used
        yy = np.arange(len(M))[:, None]; hide = np.clip((f.R['oy'] + chest_line(f'{sheet}-{n}', f.R['ox'], M.shape[1])[None] - yy) / 4, 0, 1); hide = np.maximum(hide, cv2.GaussianBlur((nd.binary_dilation(red(f.G['trunk']) & (yy < f.R['oy'] - 440), ell(8)) & M).astype(np.float32), (0, 0), 1))
        body[..., 3] = (body[..., 3] * (1 - hide)).round()
    else:                                                                                                   # the rig's collar corners, where the drawing has nothing over them
        yy = np.arange(len(M))[:, None]; bare = nd.binary_dilation(f.now[..., 3] < 128, iterations=2) & (yy < f.top + 34); body[..., 3] = np.where(bare, 0, body[..., 3])
    img = over(body, part); lab, k = nd.label(img[..., 3] > 0, np.ones((3, 3))); size = nd.sum(img[..., 3] > 0, lab, range(1, k + 1)); loose = np.isin(lab, [i + 1 for i in range(k) if size[i] < 1500]); img[loose] = 0
    return img, int(loose.sum())


if __name__ == '__main__':
    want = sys.argv[1:]
    for who in MOVES:
        if want and not any(w.startswith(who) for w in want): continue
        f = Figure(who)
        for sheet in MOVES[who]:
            os.makedirs(f'{OUT}/{who}-{sheet}', exist_ok=True)
            for n in NAMES:
                if want and f'{who}-{sheet}-{n}' not in want and who not in want: continue
                img, loose = build(f, sheet, n); Image.fromarray(img).save(f'{OUT}/{who}-{sheet}/{n}.png'); print(who, sheet, n, 'loose px', loose, flush=True)
