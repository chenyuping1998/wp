#!/usr/bin/env python3
"""Hard Time inmates, Codex batch 7 (12-23): four painted poses for the motions the game plays now (Stone 12-23: 照你的 = 先補新動作).
  bruiser-thump-near  near fist on the chest, lead fist half way (big win: 雙拳敲胸; also the step from and to the guard)
  bruiser-thump-lead  lead fist on the chest, near fist drawn back in front of the shoulder
  digger-dig-up       near arm drawn up in front of the chest, spoon held bowl down (entering free games: 往下挖兩下)
  digger-dig-down     near arm pushed down in front of the belly, the same grip
  bruiser-thump-mid, digger-dig-mid   half way between the two (one or two 60 fps frames each time the arms pass)
  /Applications/anaconda3/bin/python3 -I tools/order7_inputs.py [item ...]
Each item: <item>-input.png (figure on magenta, the arms' place pure green), <item>-guide.png (the arms put together from the accepted pieces, rough joints).
The bruiser also gets the clean chest (poses/torso_cheer.png: same place, no fist shadow) under the holes. pose.json: crop, scale, joints in master px."""
import sys, os, json, math
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw
from scipy import ndimage as ndi
R = Path(__file__).resolve().parents[1]; OUT = R.parent / 'cast_brief/inmates_1221/batch7'; TOP = 340; W, H = 1024, 1536; PADX = 100
yy, xx = np.mgrid[-TOP:H, -PADX:W + PADX]; v = lambda *p: np.array(p, float)
def wide(p):
    a = Image.open(R / p).convert('RGBA'); c = Image.new('RGBA', (W + 2 * PADX, H + TOP)); c.paste(a, (PADX, H + TOP - a.height)); return c
def poly(pts):
    m = Image.new('L', (W + 2 * PADX, H + TOP)); ImageDraw.Draw(m).polygon([(x + PADX, y + TOP) for x, y in pts], fill=255); return np.asarray(m) > 0
def cap(p, q, r0, r1):
    p, q = v(*p), v(*q); d = q - p; t = np.clip(((xx - p[0]) * d[0] + (yy - p[1]) * d[1]) / (d @ d), 0, 1)
    return np.hypot(xx - p[0] - t * d[0], yy - p[1] - t * d[1]) <= r0 + (r1 - r0) * t
disc = lambda c, r: np.hypot(xx - c[0], yy - c[1]) <= r
alpha = lambda im: np.asarray(im)[..., 3] > 0
def cut(im, m):
    a = np.asarray(im).copy(); a[~m] = 0; return Image.fromarray(a)
def stack(*ims):
    c = Image.new('RGBA', (W + 2 * PADX, H + TOP))
    for i in ims: c.alpha_composite(i)
    return c
def warp(im, p0, q0, p1, q1, w):
    """similarity p0->p1, q0->q1, but the width across the limb scaled by w only"""
    p0, q0, p1, q1 = (v(*p) + (PADX, TOP) for p in (p0, q0, p1, q1)); u0, u1 = q0 - p0, q1 - p1; l0, l1 = np.hypot(*u0), np.hypot(*u1); u0 = u0 / l0; u1 = u1 / l1
    n0, n1 = v(-u0[1], u0[0]), v(-u1[1], u1[0]); M = np.outer(u1, u0) * (l1 / l0) + np.outer(n1, n0) * w; Mi = np.linalg.inv(M); o = p0 - Mi @ p1
    return im.convert('RGBa').transform(im.size, Image.AFFINE, (*Mi[0], o[0], *Mi[1], o[1]), Image.BICUBIC).convert('RGBA')
def out(im, name, crop, size, g=None):
    s = size[0] / (crop[2] - crop[0]); assert abs(s - size[1] / (crop[3] - crop[1])) < .01, (s, size[1] / (crop[3] - crop[1]))
    a = np.asarray(im.crop((crop[0] + PADX, crop[1] + TOP, crop[2] + PADX, crop[3] + TOP)).convert('RGBa')).astype(np.float32)
    a = np.stack([np.asarray(Image.fromarray(a[..., c]).resize(size, Image.LANCZOS)) for c in range(4)], -1).clip(0, 255)
    r = (a[..., :3] + v(255, 0, 255) * (1 - a[..., 3:] / 255)).clip(0, 255).round().astype(np.uint8)
    if g is not None: r[np.asarray(Image.fromarray((g[crop[1] + TOP:crop[3] + TOP, crop[0] + PADX:crop[2] + PADX] * 255).astype(np.uint8)).resize(size, Image.BILINEAR)) > 127] = (0, 255, 0)
    Image.fromarray(r).save(OUT / f'inputs/{name}.png')
def biggest(m, n):
    lab, k = ndi.label(m); sz = ndi.sum(m, lab, range(1, k + 1)); return np.isin(lab, 1 + np.nonzero(sz > n)[0])
POSE = json.load(open(OUT / 'pose.json')) if (OUT / 'pose.json').exists() else {}
want = [a for a in sys.argv[1:] if not a.startswith('-')]


# ------------------------------------------------------------------ bruiser
def bruiser():
    L = lambda n: wide(f'bruiser/layers/{n}.png'); crop, size = (60, 40, 972, 648), (1536, 1024)
    near_edge = [(364, 247), (376, 261), (384, 274), (390, 291), (392, 308), (391, 325), (387, 340), (380, 357), (371, 373), (360, 388), (345, 402), (325, 420), (305, 433), (285, 444), (270, 448), (259, 441)]
    lead_edge = [(557, 283), (570, 296), (580, 311), (588, 329), (594, 349), (598, 374), (600, 400), (600, 430), (601, 455), (603, 471)]
    near_side = poly(near_edge + [(-90, 470), (-90, -330), (364, -330)]); lead_side = poly(lead_edge + [(1110, 480), (1110, -330), (557, -330)])
    neck = poly([(364, 247), (381, 247), (393, 236), (412, 190), (412, 150), (600, 150), (600, 236), (566, 258), (557, 283), (470, 400)])
    legs = stack(*(L(n) for n in ('leg_back_upper', 'leg_back_lower', 'leg_front_upper', 'leg_front_lower', 'pelvis')))
    ch = wide('bruiser/poses/torso_cheer.png'); vest = cut(ch, alpha(ch) & ~((near_side | lead_side) & ~neck)); head = L('head'); ha = alpha(head)
    # the slope from the neck to the shoulder and the strap on it are the resting ones (torso_cheer has them pushed up by the raised arm); the raised strap goes
    trap = alpha(stack(L('neck'), L('torso'))) & ~alpha(stack(L('arm_back_upper'), L('arm_back_lower'), L('fist_back'))) & (yy < 268) & (xx < 416) & (xx >= 326)
    gone = (xx < 416) & (yy < 268); vest = stack(cut(vest, ~gone), cut(stack(L('neck'), L('torso')), trap)); strap = poly([(352, 262), (420, 262), (446, 292), (446, 352), (384, 356), (366, 310)])
    body = stack(legs, vest, head)
    # resting joints of the pieces (S shoulder, E elbow, F fist centre)
    N0, L0 = dict(S=(300, 318), E=(258, 510), F=(440, 292)), dict(S=(600, 335), E=(722, 530), F=(792, 310))
    P = {'bruiser-thump-near': (dict(S=(296, 322), E=(222, 474), F=(452, 392), wu=1.0, wf=.97), dict(S=(602, 338), E=(752, 486), F=(672, 318), wu=.97, wf=1.0)),
         'bruiser-thump-lead': (dict(S=(294, 320), E=(208, 462), F=(388, 296), wu=1.0, wf=1.0), dict(S=(600, 342), E=(742, 500), F=(520, 420), wu=.97, wf=.97)),
         'bruiser-thump-mid': (dict(S=(295, 321), E=(214, 468), F=(424, 346), wu=1.0, wf=1.0), dict(S=(601, 340), E=(750, 494), F=(598, 362), wu=.97, wf=.97))}
    for item, (n, l) in P.items():
        if want and item not in want: continue
        nu = warp(L('arm_back_upper'), N0['S'], N0['E'], n['S'], n['E'], n['wu']); nf = warp(stack(L('arm_back_lower'), L('fist_back')), N0['E'], N0['F'], n['E'], n['F'], n['wf'])
        lu = warp(L('arm_front_upper'), L0['S'], L0['E'], l['S'], l['E'], l['wu']); lf = warp(stack(L('arm_front_lower'), L('fist_front')), L0['E'], L0['F'], l['E'], l['F'], l['wf'])
        g = stack(legs, lu, vest, lf, nu, nf, head); out(g, item + '-guide', crop, size)
        hole = np.zeros_like(ha)
        for A, rs in ((n, (100, 92, 84, 66)), (l, (88, 92, 80, 66))):
            F, E = v(*A['F']), v(*A['E']); wr = E + .72 * (F - E); hole |= cap(A['S'], A['E'], rs[0], rs[1]) | cap(A['E'], wr, rs[1], rs[2]) | disc(F, rs[3])
        hole |= (near_side & poly([(364, 236), (300, 215), (215, 300), (222, 448), (262, 452), (300, 445), (400, 380), (400, 280)])) | (lead_side & poly([(552, 262), (640, 245), (668, 300), (668, 420), (612, 480), (584, 482), (584, 440), (560, 330)]))
        hole = (ndi.binary_closing(hole, iterations=10) | strap) & ~ndi.binary_dilation(ha, iterations=4) & ~((xx > 326) & (yy < 262) & (xx < 480)); hole = biggest(hole, 4000)
        out(body, item + '-input', crop, size, hole); ga = alpha(stack(lu, lf, nu, nf))
        print(item, 'guide arm outside the hole', int((ga & ~hole & ~ha & ~alpha(vest)).sum()), 'arm x', xx[ga].min(), xx[ga].max(), 'y', yy[ga].min(), yy[ga].max(), 'under the head', int((ga & ha).sum()))
        POSE[item] = dict(crop=crop, scale=size[0] / (crop[2] - crop[0]), canvas=size, near={k: list(n[k]) for k in 'SEF'}, lead={k: list(l[k]) for k in 'SEF'})
    if not want or 'bruiser-ref' in want:
        out(stack(legs, L('arm_front_upper'), L('neck'), L('torso'), head, L('arm_front_lower'), L('fist_front'), L('arm_back_upper'), L('arm_back_lower'), L('fist_back')), 'bruiser-ref', crop, size)


# ------------------------------------------------------------------ digger
def digger():
    from b2lib import back
    L = lambda n: wide(f'digger/layers/{n}.png'); crop, size = (360, 250, 790, 895), (1024, 1536)
    legs = stack(*(L(n) for n in ('leg_l_upper', 'leg_l_lower', 'pelvis', 'leg_r_upper', 'leg_r_lower'))); far = [L(n) for n in ('arm_l_lower', 'arm_l_upper', 'hand_l_hip')]
    jacket = wide('digger/poses/torso_push.png'); face = [L('head_idle'), L('glasses')]; body = stack(legs, L('neck'), jacket, *far, *face)
    sleeve, fore, hand = L('arm_r_upper'), L('arm_r_lower'), L('hand_r_pinch')
    sp = np.zeros((H + TOP, W + 2 * PADX, 4), np.uint8); sp[TOP:, PADX:PADX + W] = back('digger-spoon-b')[0]; metal = (sp[..., 3] > 127) & (yy > 450) & (yy < 668) & (xx > 490) & (xx < 575)
    spoon = cut(Image.fromarray(sp), biggest(metal, 800)); G = v(541, 575)                                  # full spoon at rest: bowl (521, 497), handle end (563, 661), grip G
    grip = cut(hand, ~(alpha(hand) & (yy < 566) & (xx < 540)) & ~(alpha(hand) & (yy > 607) & (xx < 575)))   # the hand without the bowl above it and the handle end below it
    # S shoulder, E elbow, F middle of the fist, sp the way the bowl points, tw how far the hand turns with the forearm
    P = {'digger-dig-up': dict(S=(645, 430), E=(716, 578), F=(572, 474), sp=(-.10, .995), tw=1.0), 'digger-dig-down': dict(S=(645, 430), E=(704, 632), F=(568, 660), sp=(.10, .995), tw=.45),
         'digger-dig-mid': dict(S=(645, 430), E=(711, 605), F=(570, 566), sp=(-.02, 1.0), tw=.8)}
    E0, F0, S0 = v(700, 612), v(562, 578), v(645, 430); ang = lambda d: math.degrees(math.atan2(d[1], d[0]))
    def turn(im, c0, c1, a, k=1.0):
        a = math.radians(a); M = k * np.array([[math.cos(a), -math.sin(a)], [math.sin(a), math.cos(a)]]); Mi = np.linalg.inv(M); c0, c1 = v(*c0) + (PADX, TOP), v(*c1) + (PADX, TOP); o = c0 - Mi @ c1
        return im.convert('RGBa').transform(im.size, Image.AFFINE, (*Mi[0], o[0], *Mi[1], o[1]), Image.BICUBIC).convert('RGBA')
    for item, A in P.items():
        if want and item not in want: continue
        E, F, d = v(*A['E']), v(*A['F']), v(*A['sp']); a = (ang(F - E) - ang(F0 - E0) + 180) % 360 - 180; b = ang(d) - ang(v(521, 497) - v(563, 661)); wr0 = E0 + .55 * (F0 - E0); wr1 = E + .55 * (F - E)
        s_ = turn(spoon, G + .16 * (v(563, 661) - G), F, b); u = warp(sleeve, S0, E0, A['S'], E, 1.0); f = warp(fore, E0, wr0, E, wr1, 1.0); h = turn(grip, F0, F, a * A['tw'])
        out(stack(legs, L('neck'), jacket, *far, *face, f, u, s_, h), item + '-guide', crop, size); B1 = F + d * 118
        hole = cap(A['S'], E, 60, 62) | cap(E, wr1, 62, 50) | cap(wr1, F, 50, 60) | disc(F, 62) | cap(F - d * 62, F + d * 150, 34, 44) | poly([(612, 384), (668, 384), (672, 512), (600, 512), (606, 440)])
        hole = ndi.binary_closing(hole, iterations=10) & ~(ndi.binary_dilation(alpha(stack(*face)), iterations=4)); hole = biggest(hole, 3000)
        out(body, item + '-input', crop, size, hole); ga = alpha(stack(f, u, s_, h)); print(item, 'forearm turn', round(a, 1), 'bowl centre', B1.round(), 'guide outside the hole', int((ga & ~hole).sum()))
        POSE[item] = dict(crop=crop, scale=size[0] / (crop[2] - crop[0]), canvas=size, **{k: list(map(float, A[k])) for k in ('S', 'E', 'F', 'sp')}, bowl=B1.tolist())
    if not want or 'digger-ref' in want: out(wide('digger/assembled.png'), 'digger-ref', crop, size)


if not want or any(w.startswith('bruiser') for w in want): bruiser()
if not want or any(w.startswith('digger') for w in want): digger()
json.dump(POSE, open(OUT / 'pose.json', 'w'), indent=1)
