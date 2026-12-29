#!/usr/bin/env python3
"""Hard Time inmates, Codex batch 8 (12-23, Stone 都做): the line throws (SPEC #14/#15/#19).
  digger-throw-back  near hand drawn back beside the near shoulder, spoon in the fist
  digger-throw-mid   the forearm swinging across the chest, spoon still in the fist
  digger-throw-out   arm flung across to screen left, open empty hand (lets go here; the spoon comes back into it; also the entrance toss)
  boss-flick-mid     the over arm lifted half way off the crossed arms, loose fist
  boss-flick-hold    hand up in front of the chest, fingertips pinched (the thrown thing is a layer of its own, prop_*)
  boss-flick-out     hand further left, fingers snapped open
  /Applications/anaconda3/bin/python3 -I tools/order8_inputs.py [item ...]
<item>-input.png = the figure on magenta with the arm's place pure green; <item>-guide.png = the arm put together from accepted pieces.
pose.json: crop, scale, joints in master px (digger 1024x1536, boss 1024x2048)."""
import sys, os, json, math
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from pathlib import Path
src = (Path(__file__).parent / 'order7_inputs.py').read_text().split('# ------------------------------------------------------------------ bruiser')[0]
exec(src.replace('batch7', 'batch8'))
from b2lib import back
ang = lambda d: math.degrees(math.atan2(d[1], d[0]))
def turn(im, c0, c1, a, k=1.0):
    a = math.radians(a); M = k * np.array([[math.cos(a), -math.sin(a)], [math.sin(a), math.cos(a)]]); Mi = np.linalg.inv(M); c0, c1 = v(*c0) + (PADX, TOP), v(*c1) + (PADX, TOP); o = c0 - Mi @ c1
    return im.convert('RGBa').transform(im.size, Image.AFFINE, (*Mi[0], o[0], *Mi[1], o[1]), Image.BICUBIC).convert('RGBA')
def report(item, ga, hole): print(item, 'guide outside the hole', int((ga & ~hole).sum()), 'x', xx[ga].min(), xx[ga].max(), 'y', yy[ga].min(), yy[ga].max(), 'hole px', int(hole.sum()))


def digger():
    L = lambda n: wide(f'digger/layers/{n}.png'); crop, size = (110, 270, 875, 780), (1536, 1024)
    legs = stack(*(L(n) for n in ('leg_l_upper', 'leg_l_lower', 'pelvis', 'leg_r_upper', 'leg_r_lower'))); far = [L(n) for n in ('arm_l_lower', 'arm_l_upper', 'hand_l_hip')]
    jacket = wide('digger/poses/torso_push.png'); face = [L('head_idle'), L('glasses')]; body = stack(legs, L('neck'), jacket, *far, *face); fa = alpha(stack(*face))
    sleeve, fore, hand = L('arm_r_upper'), L('arm_r_lower'), L('hand_r_pinch')
    sp = np.zeros((H + TOP, W + 2 * PADX, 4), np.uint8); sp[TOP:, PADX:PADX + W] = back('digger-spoon-b')[0]; metal = (sp[..., 3] > 127) & (yy > 450) & (yy < 668) & (xx > 490) & (xx < 575)
    spoon = cut(Image.fromarray(sp), biggest(metal, 800)); G = v(541, 575)
    grip = cut(hand, ~(alpha(hand) & (yy < 566) & (xx < 540)) & ~(alpha(hand) & (yy > 607) & (xx < 575)))
    # the open near hand of batch 2 (thumb up, back of the hand to the viewer), with its bare wrist: fingertips (507, 640), wrist (622, 640)
    op = np.zeros((H + TOP, W + 2 * PADX, 4), np.uint8); op[TOP:, PADX:PADX + W] = back('digger-hands-b')[0]; op = Image.fromarray(op); openh = cut(op, alpha(op) & (xx > 500) & (xx < 640) & (yy > 590) & (yy < 690))
    P = {'digger-throw-back': dict(S=(645, 430), E=(738, 572), F=(712, 446), sp=(.42, -.91), tw=1.0, hand='grip'),
         'digger-throw-mid': dict(S=(645, 430), E=(640, 600), F=(486, 486), sp=(-.80, -.60), tw=.8, hand='grip'),
         'digger-throw-out': dict(S=(645, 430), E=(512, 566), F=(352, 508), hand='open')}
    E0, F0, S0 = v(700, 612), v(562, 578), v(645, 430)
    for item, A in P.items():
        if want and item not in want: continue
        E, F = v(*A['E']), v(*A['F']); a = (ang(F - E) - ang(F0 - E0) + 180) % 360 - 180; u = warp(sleeve, S0, E0, A['S'], E, 1.0); wr0, wr1 = E0 + .55 * (F0 - E0), E + .55 * (F - E); f = warp(fore, E0, wr0, E, wr1, 1.0)
        if A['hand'] == 'open':
            d = (F - E) / np.hypot(*(F - E)); parts = [f, u, turn(openh, (622, 640), E + .60 * (F - E), ang(d) - ang(v(-1, 0)))]; tips = F + d * 88; extra = cap(wr1, tips, 56, 50)
        else:
            d = v(*A['sp']); s_ = turn(spoon, G + .16 * (v(563, 661) - G), F, ang(d) - ang(v(521, 497) - v(563, 661))); parts = [f, u, s_, turn(grip, F0, F, a * A['tw'])]; tips = F + d * 118; extra = cap(F - d * 62, F + d * 150, 34, 46)
        out(stack(legs, L('neck'), jacket, *far, *face, *parts), item + '-guide', crop, size)
        hole = cap(A['S'], A['E'], 62, 62) | cap(A['E'], wr1, 62, 52) | cap(wr1, F, 52, 62) | disc(F, 64) | extra | poly([(606, 392), (668, 384), (676, 512), (600, 512)])
        # what the resting arm covers or outlines beside the jacket goes too
        hole |= cap(S0, (690, 560), 58, 58) & (xx > 612)
        hole = ndi.binary_closing(hole, iterations=10) & ~ndi.binary_dilation(fa, iterations=5); hole = biggest(hole, 3000); out(body, item + '-input', crop, size, hole)
        report(item, alpha(stack(*parts)) & ~fa, hole); POSE[item] = dict(crop=crop, scale=size[0] / (crop[2] - crop[0]), canvas=size, S=list(A['S']), E=list(A['E']), F=list(A['F']), tip=tips.tolist())
    if not want or 'digger-ref8' in want: out(wide('digger/assembled.png'), 'digger-ref8', crop, size)


def boss():
    """the boss's own canvas is 2048 high; only its top 1536 rows are used here, at the same place"""
    V6 = R.parent / 'cast_v6/src/prisoner'
    def L(n):
        c = Image.new('RGBA', (W + 2 * PADX, H + TOP)); c.paste(Image.open(V6 / f'{n}.png').convert('RGBA').crop((0, 0, 1024, H)), (PADX, TOP)); return c
    crop, size = (200, 330, 890, 790), (1536, 1024); over, under, up, head = L('fore_over'), L('fore_under'), L('arms_upper'), L('head'); E0 = v(748, 660); H0 = v(430, 612)
    rest = stack(L('body'), L('towel'), up, under, over, head); bare = stack(L('body'), L('towel'), up, under, head)
    oa = alpha(over); sleeve = cut(over, oa & (xx > 470)); fist = cut(over, oa & (xx <= 482))
    P = {'boss-flick-mid': dict(E=(752, 652), F=(446, 556)), 'boss-flick-hold': dict(E=(756, 646), F=(462, 500)), 'boss-flick-out': dict(E=(752, 640), F=(424, 486))}
    for item, A in P.items():
        if want and item not in want: continue
        E, F = v(*A['E']), v(*A['F']); arm = warp(over, E0, H0, E, F, 1.0); ga = alpha(arm); out(stack(L('body'), L('towel'), up, under, arm, head), item + '-guide', crop, size); d = (F - E) / np.hypot(*(F - E))
        hole = ndi.binary_dilation(oa | ga, iterations=9) | cap(F, F + d * 96, 58, 44) | cap(E, F, 74, 52); hole = ndi.binary_closing(hole, iterations=14)
        hole &= alpha(rest) & (xx < 792) & (yy > 440); hole = biggest(ndi.binary_opening(hole, iterations=3), 3000); out(bare, item + '-input', crop, size, hole)
        report(item, ga, hole); POSE[item] = dict(crop=crop, scale=size[0] / (crop[2] - crop[0]), canvas=size, E=list(A['E']), F=list(A['F']), tip=(F + d * 78).tolist())
    if not want or 'boss-ref' in want: out(rest, 'boss-ref', crop, size)


if not want or any(w.startswith('digger') for w in want): digger()
if not want or any(w.startswith('boss') for w in want): boss()
json.dump(POSE, open(OUT / 'pose.json', 'w'), indent=1)
