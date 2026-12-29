#!/usr/bin/env python3
"""Hard Time inmates: the painted poses (tools/poses.py -> <who>/poses) on the rig, and the clips that use them, written anew (12-22).
Last step of the rebuild, after add_shadows.py / add_punch_arm.py:   /Applications/anaconda3/bin/python3 -I tools/add_poses.py digger|bruiser
  digger  idle_fidget   resting pieces .. push drawing (the finger lifts the frame) .. resting pieces
          win_big       crouch .. push drawing for MID s (the hand on its way up) .. raised spoon;  win_big_loop raised;  win_big_end back down
          dig           drawn up .. two stabs down ..;  peek  into the collar, a look over the rims
  bruiser thump         five blows on the chest
          celebrate     one shot from guard to guard: dip .. half raised for HOLD s .. both arms up, two pumps .. half raised .. guard
Rules kept here: a painted pose hangs on `chest` (the push arm on its own bone at the shoulder, a few degrees), so no painted joint bends; the kit's
pieces only move a hand's breadth from rest (LIFT) before and after a swap; the digger's far hand stays planted on the hip in every frame."""
import sys, json, math, shutil
from pathlib import Path
who = sys.argv[1]; R = Path(__file__).resolve().parents[1] / who; F = R / f'spine/{who}.json'; J = json.load(open(F)); A = J['animations']; ATT = J['skins'][0]['attachments']
B = {b['name']: b for b in J['bones']}; RX, RY = 512, 1456; g = lambda b, k: B[b].get(k, 0)
rot = lambda a, x, y: (x * math.cos(math.radians(a)) - y * math.sin(math.radians(a)), x * math.sin(math.radians(a)) + y * math.cos(math.radians(a)))


# ---- curves: [(time, value[, slope])], smooth through the points; a third item sets the slope there (units / s), 0 by default
def curve(*pts):
    def f(t):
        if t <= pts[0][0]: return pts[0][1]
        for a, b in zip(pts, pts[1:]):
            if t < b[0]:
                h = b[0] - a[0]; u = (t - a[0]) / h; m0, m1 = (a[2] if len(a) > 2 else 0) * h, (b[2] if len(b) > 2 else 0) * h
                return (2 * u ** 3 - 3 * u * u + 1) * a[1] + (u ** 3 - 2 * u * u + u) * m0 + (-2 * u ** 3 + 3 * u * u) * b[1] + (u ** 3 - u * u) * m1
        return pts[-1][1]
    return f


def keys(f, end, brk=(), step=1 / 24):
    """f sampled as Bezier keys (Hermite through value and slope); brk: times where it jumps (stepped)"""
    cuts = [0, *sorted(brk), end]; out = []; e = 1e-5
    for a, b in zip(cuts, cuts[1:]):
        n = max(1, round((b - a) / step)); ts = [a + (b - a) * i / n for i in range(n + 1)]; h = (b - a) / n
        val = [f(min(max(t, a + e), b - e)) for t in ts]; d = 1e-3; sl = [(f(min(t + d, b - e)) - f(max(t - d, a + e))) / (min(t + d, b - e) - max(t - d, a + e)) for t in ts]
        for i in range(n):
            out.append({'time': round(ts[i], 4), 'value': round(val[i], 3), 'curve': [round(ts[i] + h / 3, 4), round(val[i] + sl[i] * h / 3, 3), round(ts[i + 1] - h / 3, 4), round(val[i + 1] - sl[i + 1] * h / 3, 3)]})
        if b != end: out.append({'time': round(b - 5e-4, 5), 'value': round(val[-1], 3), 'curve': 'stepped'})
    out.append({'time': round(end, 4), 'value': round(f(end), 3)})
    if all(abs(k['value'] - out[0]['value']) < 1e-3 for k in out): out = [{'time': 0, 'value': out[0]['value']}]
    if out[0]['time'] == 0: out[0].pop('time')
    return out


Z = curve((0, 0))


def body(t, c):
    """hip and chest in the world at time t"""
    hx, hy, hr, cr = (c.get(k, Z)(t) for k in ('hx', 'hy', 'hr', 'cr')); H = (g('hip', 'x') + hx, g('hip', 'y') + hy); ha = g('hip', 'rotation') + hr
    o = rot(ha, g('chest', 'x'), g('chest', 'y')); return H, ha, (H[0] + o[0], H[1] + o[1]), ha + g('chest', 'rotation') + cr


H0, HA0, C0, CA0 = body(0, {})


def carry(p, a0, r0, a1, r1):
    """world point p rides from frame (origin a0, angle r0) to (a1, r1)"""
    q = rot(r1 - r0, p[0] - a0[0], p[1] - a0[1]); return a1[0] + q[0], a1[1] + q[1]


def forearm(side, C, ca, T):
    """world angle of the forearm for the wrist at T, elbow on the side it has at rest"""
    u, f = 'upperArm' + side, 'foreArm' + side; o = rot(ca, g(u, 'x'), g(u, 'y')); S = (C[0] + o[0], C[1] + o[1]); l1, l2 = g(f, 'x'), g('hand' + side, 'x')
    d = min(max(math.hypot(T[0] - S[0], T[1] - S[1]), abs(l1 - l2) + 1e-3), l1 + l2 - 1e-3); a = math.degrees(math.acos((l1 * l1 + d * d - l2 * l2) / (2 * l1 * d))) * (-1 if g(f, 'rotation') > 0 else 1)
    q = math.degrees(math.atan2(T[1] - S[1], T[0] - S[0])) + a; e = rot(q, l1, 0); return math.degrees(math.atan2(T[1] - S[1] - e[1], T[0] - S[0] - e[0]))


wrap = lambda a: (a + 180) % 360 - 180
target = {s: (g(f'ik-fist-{n}', 'x'), g(f'ik-fist-{n}', 'y')) for s, n in (('B', 'back'), ('F', 'front'))}
fore0 = {s: forearm(s, C0, CA0, target[s]) for s in 'BF'}


def clip(name, end, c, slots, plant=(), brk=()):
    """c: hx hy hr cr (hip shift / turn, chest turn), nr hr2 (head turn), fx fy / bx by (resting hand's own shift, world px, on top of riding the chest)"""
    def tgt(s, t):
        H, ha, C, ca = body(t, c)
        if s in plant: return carry(target[s], H0, HA0, H, ha)
        p = carry(target[s], C0, CA0, C, ca); k = 'f' if s == 'F' else 'b'; return p[0] + c.get(k + 'x', Z)(t), p[1] + c.get(k + 'y', Z)(t)
    K = lambda f, br=(): keys(f, end, br); b = {'hip': {'translatex': K(c.get('hx', Z)), 'translatey': K(c.get('hy', Z)), 'rotate': K(c.get('hr', Z))}, 'chest': {'rotate': K(c.get('cr', Z))}, 'head': {'rotate': K(c.get('head', Z))}}
    for s, n in (('B', 'back'), ('F', 'front')):
        b[f'ik-fist-{n}'] = {f'translate{ax}': K(lambda t, i=i: tgt(s, t)[i] - target[s][i], brk) for i, ax in enumerate('xy')}
        if s in plant: b[f'hand{s}'] = {'rotate': K(lambda t: wrap(body(t, c)[1] - HA0 - (forearm(s, body(t, c)[2], body(t, c)[3], tgt(s, t)) - fore0[s])))}
    for n, tr in c.get('extra', {}).items(): b[n] = {k: K(f, brk) for k, f in tr.items()}
    A[name] = {'bones': b, 'slots': {n: {'attachment': [dict({'name': v}, **({'time': t} if t else {})) for t, v in ks]} for n, ks in slots.items()}}


def place(slot, name, before=None, bone='chest', dx=0, dy=0):
    """attachment `name` on the chest at the torso's own place, canvas 340 px taller at the top"""
    t = ATT['torso']['torso']; a = math.radians(CA0); ATT.setdefault(slot, {})[name] = dict(x=round(t['x'] + 170 * math.sin(a) - dx, 3), y=round(t['y'] + 170 * math.cos(a) - dy, 3), rotation=t['rotation'], width=1024, height=1876)
    shutil.copyfile(R / f'poses/{name}.png', R / f'spine/images/{name}.png')
    if before: J['slots'].insert([s['name'] for s in J['slots']].index(before) + 1, {'name': slot, 'bone': bone})


def digger():
    NEW = ('shadow_push', 'arm_push'); J['slots'] = [s for s in J['slots'] if s['name'] not in NEW]; J['bones'] = [b for b in J['bones'] if b['name'] != 'armPush']
    q = rot(-CA0, 646 - RX - C0[0], RY - 440 - C0[1]); i = [b['name'] for b in J['bones']].index('foreArmF')      # the pushing arm turns about its shoulder
    J['bones'].insert(i, {'name': 'armPush', 'parent': 'chest', 'x': round(q[0], 3), 'y': round(q[1], 3), 'length': 190, 'rotation': 0})
    place('torso', 'torso_push'); place('torso', 'torso_raise'); place('shadow_push', 'shadow_push', 'glasses'); place('arm_push', 'arm_push', 'shadow_push', 'armPush', *q)
    for sl, like, names in (('head', 'head_idle', ('head_peek', 'head_peek_shut')), ('neck', 'neck', ('neck_peek',)), ('glasses', 'glasses', ('glasses_low',))):
        for n in names: ATT[sl][n] = dict(ATT[sl][like]); shutil.copyfile(R / f'poses/{n}.png', R / f'spine/images/{n}.png')
    near = {'arm_r_upper': 'arm_r_upper', 'arm_r_lower': 'arm_r_lower', 'hand_r': 'hand_r_pinch', 'crease_r': 'crease_r', 'shadow_r': 'shadow_r'}
    def slots(phases, blink=(), shade=None):
        """phases: [(time, 'rest' | 'push' | 'raise')]"""
        o = {'torso': [(t, {'rest': 'torso', 'push': 'torso_push', 'raise': 'torso_raise'}[p]) for t, p in phases], 'glasses': [(0, 'glasses')], 'hand_l': [(0, 'hand_l_hip')], 'shadow_l': [(0, 'shadow_l')]}
        for n, v in near.items(): o[n] = [(t, v if p == 'rest' else None) for t, p in phases]
        o['arm_push'] = [(t, 'arm_push' if p == 'push' else None) for t, p in phases]
        o['shadow_push'] = [(0, None)] + ([(shade[0], 'shadow_push'), (shade[1], None)] if shade else [])      # it lies on the face: only while the hand is there too
        o['head'] = [(0, 'head_idle')] + [q for a, b in blink for q in ((a, 'head_blink'), (b, 'head_idle'))]; return o
    LX, LY = -3, 9                                                                                  # LIFT: how far the resting hand goes before the drawing changes
    a, b = 0.25, 1.4333                                                                             # idle_fidget: push drawing on from a to b
    arm = curve((0, 7), (a, 7, -130), (.355, -.8), (.45, .3), (.56, -1.3), (.70, 0), (1.22, .2), (b, 6, 70), (2, 6)); near0 = [k / 60 for k in range(15, 86) if abs(arm(k / 60)) < 1.6]
    clip('idle_fidget', 2.0, dict(
        hy=curve((0, 0), (.13, -4), (.36, 2), (.62, 0), (1.0, -3), (1.4, 0), (1.62, -4), (2, 0)), hr=curve((0, 0), (.40, .5), (1.3, .3), (1.65, -.3), (2, 0)),
        cr=curve((0, 0), (.13, -.5), (.38, .8), (.8, .2), (1.3, .5), (1.62, -.6), (2, 0)), head=curve((0, 0), (.13, -1), (.27, -.4), (.52, 1.0), (.9, .6), (1.36, .3), (1.7, -.8), (2, 0)),
        fx=curve((0, 0), (.11, 2), (a, LX, -50), (a + .01, LX), (b - .01, LX), (b, LX), (1.60, 3), (2, 0)), fy=curve((0, 0), (.11, -10), (a, LY, 230), (a + .01, LY), (b - .01, LY), (b, LY, -200), (1.60, -8), (1.8, 2), (2, 0)),
        extra={'armPush': {'rotate': arm},
               'glasses': {'translatex': curve((0, 0), (.45, 0), (.56, 3.6), (.72, 2.6), (1.25, 2.6), (1.6, 0), (2, 0))}}),
        slots([(0, 'rest'), (a, 'push'), (b, 'rest')], [(.46, .60)], (round(near0[0], 4), round(near0[-1] + 1 / 60, 4))), 'B', (a, b))
    m, r = 0.25, 0.30                                                                               # win_big: push drawing from m, raised from r
    w = 2 * math.pi / 1.2; bob = lambda t: -4 * (1 - math.cos(2 * w * t)); sway = lambda t: 1.3 * math.sin(w * t); nod = lambda t: 3 + .8 * math.sin(w * t - .6) + .8 * math.sin(.6)
    ramp = curve((.45, 0), (.85, 1)); up = curve((0, 0), (.17, -26), (.32, -6, 260), (.44, 10), (.62, 0)); turn = curve((0, 0), (.17, -1.6), (.30, -2.4), (.43, 1.4), (.62, 0)); hd = curve((0, 0), (.17, -2), (.30, -1), (.52, 3.8), (.8, 3))
    clip('win_big', 1.4, dict(hy=lambda t: up(t) + ramp(t) * bob(t - 1.4), hr=curve((0, 0), (.17, -.8), (.44, .8), (.7, 0)), cr=lambda t: turn(t) + ramp(t) * sway(t - 1.4), head=lambda t: hd(t) + ramp(t) * (nod(t - 1.4) - 3),
        fx=curve((0, 0), (.12, 2), (m, LX, -50), (m + .01, LX)), fy=curve((0, 0), (.12, -10), (m, LY, 240), (m + .01, LY)),
        extra={'armPush': {'rotate': curve((0, 6), (m, 6, -150), (r, -3), (1.4, -3))}}), slots([(0, 'rest'), (m, 'push'), (r, 'raise')]), 'B')
    clip('win_big_loop', 1.2, dict(hy=bob, cr=sway, head=nod, fx=curve((0, LX)), fy=curve((0, LY))), slots([(0, 'raise')]), 'B')
    m, r = 0.15, 0.20                                                                               # win_big_end: push drawing from m, resting pieces from r
    clip('win_big_end', 1.0, dict(hy=curve((0, 0), (.10, 5), (.34, -14), (.62, 2), (.85, 0)), hr=curve((0, 0), (.3, -.6), (.7, 0)), cr=curve((0, 0, 1.3 * w), (.12, 1.6), (.32, -1.4), (.6, .4), (.9, 0)), head=curve((0, 3), (.14, 2.4), (.38, -1.6), (.7, .3), (.95, 0)),
        fx=curve((0, LX), (r, LX), (.40, 4), (.62, -1), (.85, 0)), fy=curve((0, LY), (r, LY, -220), (.38, -10), (.60, 3), (.85, 0)),
        extra={'armPush': {'rotate': curve((0, -3), (m, -3, 60), (r, 5), (1, 5))}}), slots([(0, 'raise'), (m, 'push'), (r, 'rest')]), 'B', (r,))

    # peek (12-23, a searchlight lands): eyes shut and down into the collar, then a look over the rims at the board; his glasses slip down his nose
    # (turning about the ear, 77 px behind the frame) and hop back up with the nod. Face without wire traces + a clean frame while they are off their place (poses.py peek). Feet and far hand stay.
    slip = curve((0, 0), (.07, 0), (.18, 21), (.24, 18), (.29, 19), (.42, 19), (.48, 21), (.575, 0), (.65, 0), (.86, 0)); ear = 77
    s = slots([(0, 'rest')]); on, off = .0499, .5833                                                  # the clean face and frame from on to off: eyes shut on both changes
    s['head'] = [(0, 'head_idle'), (on, 'head_peek_shut'), (.1999, 'head_peek'), (.4833, 'head_peek_shut'), (off, 'head_idle')]; s['glasses'] = [(0, 'glasses'), (on, 'glasses_low'), (off, 'glasses')]; s['neck'] = [(0, 'neck'), (on, 'neck_peek'), (off, 'neck')]
    clip('peek', .86, dict(      # short: on a paid light his throw follows .54 s after the light at the soonest, and the glance has to be over by then (castDirector THROW_SPARE)
        hy=curve((0, 0), (.13, -32), (.26, -25), (.40, -24), (.46, -27), (.64, 3), (.76, 0), (.86, 0)), hx=curve((0, 0), (.13, 5), (.28, -3), (.42, -5), (.64, 0), (.86, 0)),
        hr=curve((0, 0), (.13, -.6), (.28, .4), (.42, .5), (.66, 0), (.86, 0)), cr=curve((0, 0), (.13, -2.2), (.28, 1.2), (.42, 1.5), (.64, -.5), (.76, 0), (.86, 0)),
        head=curve((0, 0), (.13, 3), (.27, 7), (.36, 6.4), (.43, 7), (.47, 7.6), (.63, -2.4), (.75, 0), (.86, 0)), fx=curve((0, 0), (.13, 3), (.28, 0), (.86, 0)), fy=curve((0, 0), (.13, 9), (.28, 6), (.42, 6), (.64, -3), (.76, 0), (.86, 0)),
        extra={'neck': {'translatex': curve((0, 0), (.04, 0), (.13, -9), (.25, -7), (.44, -7), (.575, 0), (.86, 0))},
               'glasses': {'rotate': lambda t: math.degrees(math.asin(slip(t) / ear)), 'translatex': lambda t: -slip(t), 'translatey': lambda t: -ear * (1 - math.cos(math.asin(slip(t) / ear)))}}),
        s, 'B')

    # dig (12-23, free games open): the spoon turned over and drawn up, two stabs down with the knees (landing at .40 and .80 s), back to rest.
    # Jacket + near arm in one drawing per pose; every way between up, down and rest passes the half-way one for two 60 fps frames.
    for n in ('up', 'mid', 'down'): place('torso', f'torso_dig_{n}')
    f = lambda k: round(k / 60 - .0025, 4); seq = [(8, 'mid'), (10, 'up'), (22, 'mid'), (24, 'down'), (34, 'mid'), (36, 'up'), (46, 'mid'), (48, 'down'), (61, 'mid'), (64, None)]; a, b, end = f(8), f(64), 1.6
    s = slots([(0, 'rest')], [(f(23), f(28)), (f(47), f(53))]); s['torso'] = [(0, 'torso')] + [(f(k), f'torso_dig_{n}' if n else 'torso') for k, n in seq]
    for n, v in near.items(): s[n] = [(0, v), (a, None), (b, v)]
    T = lambda *p: curve(*((k / 60, *v) for k, *v in p))
    clip('dig', end, dict(
        hy=T((0, 0), (5, -9), (11, 5), (18, 8), (25, -31), (29, -25), (33, -27), (40, 3), (43, 4), (49, -37), (53, -30), (59, -32), (72, 3), (84, 0), (96, 0)),
        hx=T((0, 0), (11, 3), (18, 4), (25, 6), (33, 5), (42, 4), (49, 7), (59, 6), (74, 0), (96, 0)), hr=T((0, 0), (16, -.6), (25, 1.0), (33, .8), (42, -.5), (49, 1.2), (59, 1.0), (74, 0), (96, 0)),
        cr=T((0, 0), (5, -.6), (16, -2.0), (25, 2.6), (29, 1.6), (33, 2.0), (42, -1.8), (49, 3.0), (53, 1.8), (59, 2.4), (72, -.6), (86, 0), (96, 0)),
        head=T((0, 0), (16, 1.0), (26, 5.5), (30, 4), (33, 4.4), (42, 2.0), (50, 6.5), (54, 4.6), (59, 5), (74, -1.2), (88, 0), (96, 0)),
        fx=T((0, 0), (7, LX), (8, LX), (63, LX), (64, LX), (74, 2), (90, 0), (96, 0)), fy=T((0, 0), (3, -4), (8, LY, 160), (9, LY), (63, LY), (64, LY, -160), (73, -5), (86, 0), (96, 0))), s, 'B')


    # throw (12-23, line win): spoon drawn back beside the shoulder, flung across, let go at .30 s; the empty hand waits out there and catches it at 1.17 s
    # (WinLines: hand to board .20, along the line .54, home .13), then half way back to rest. Clean jacket (torso_push) + one drawing of the arm per pose.
    J['slots'] = [s for s in J['slots'] if s['name'] not in ('arm_throw', 'prop_spoon')]; J['bones'] = [b for b in J['bones'] if b['name'] != 'propSpoon']
    for n in ('back', 'mid', 'out'): place('arm_throw', f'arm_throw_{n}', 'arm_push' if n == 'back' else None)
    f = lambda k: round(k / 60 - .0025, 4)
    def swing(seq, off, blink=()):
        a = f(seq[0][0]); s = slots([(0, 'rest')], blink); s['torso'] = [(0, 'torso'), (a, 'torso_push'), (f(off), 'torso')]
        for n, v in near.items(): s[n] = [(0, v), (a, None), (f(off), v)]
        s['arm_throw'] = [(0, None)] + [(f(k), f'arm_throw_{n}') for k, n in seq] + [(f(off), None)]; return s
    s = swing([(6, 'back'), (15, 'mid'), (18, 'out'), (71, 'mid')], 77); a, b = f(6), f(77); T = lambda *p: curve(*((k / 60, *v) for k, *v in p))
    clip('throw', 1.62, dict(
        hy=T((0, 0), (6, -8), (13, 3), (19, -14), (26, -3), (40, -5), (62, -4), (71, -12), (80, 2), (90, 0), (97.2, 0)), hx=T((0, 0), (12, 8), (20, -9), (30, -6), (62, -5), (71, 1), (82, 0), (97.2, 0)),
        hr=T((0, 0), (12, -1.2), (20, 1.5), (30, .9), (62, .8), (71, -.5), (84, 0), (97.2, 0)), cr=T((0, 0), (12, -2.8), (20, 3.2), (30, 1.8), (62, 1.6), (71, -1.2), (84, .3), (97.2, 0)),
        head=T((0, 0), (12, 1.6), (21, -2.6), (32, -1.0), (60, -1.4), (71, 2.4), (84, -.4), (97.2, 0)),
        fx=T((0, 0), (5, LX), (6, LX), (76, LX), (77, LX), (86, 2), (97.2, 0)), fy=T((0, 0), (3, -5), (6, LY, 190), (7, LY), (76, LY), (77, LY, -180), (86, -5), (93, 1), (97.2, 0))), s, 'B', (a, b))
    # enter (12-23, chosen on the pick screen): the spoon goes up off the open hand, turns over once beside his face and drops back into it; he looks up after it.
    spoon = json.load(open(R / 'poses/prop_spoon.json')); shutil.copyfile(R / 'poses/prop_spoon.png', R / 'spine/images/prop_spoon.png')
    J['bones'].append({'name': 'propSpoon', 'parent': 'root', 'x': 0, 'y': 0}); ATT['prop_spoon'] = {'prop_spoon': dict(x=0, y=0, rotation=0, **spoon)}; J['slots'].insert([q['name'] for q in J['slots']].index('arm_throw') + 1, {'name': 'prop_spoon', 'bone': 'propSpoon'})
    up, dn = 14, 50; HAND = (326 - RX, RY - 478); fly = lambda t: min(max((t * 60 - up) / (dn - up), 0), 1); s = swing([(7, 'mid'), (up, 'out'), (dn, 'mid')], 66, [(f(53), f(60))]); s['prop_spoon'] = [(0, None), (f(up), 'prop_spoon'), (f(dn), None)]
    clip('enter', 1.45, dict(
        hy=T((0, 0), (7, -16), (14, -18), (20, 5), (32, 2), (44, -2), (52, -24), (62, -4), (72, 2), (80, 0), (87, 0)), hx=T((0, 0), (12, 2), (20, -5), (44, -5), (56, -1), (70, 0), (87, 0)),
        hr=T((0, 0), (10, .8), (20, -.8), (44, -.4), (53, 1.0), (70, 0), (87, 0)), cr=T((0, 0), (9, 1.6), (20, -2.2), (34, -1.8), (45, -.6), (53, 2.4), (70, -.4), (80, 0), (87, 0)),
        head=T((0, 0), (9, 3.0), (22, -5.0), (32, -5.6), (44, -2.0), (53, 4.4), (64, 2.0), (76, 0), (87, 0)),
        fx=T((0, 0), (6, LX), (7, LX), (65, LX), (66, LX), (75, 2), (87, 0)), fy=T((0, 0), (3, -5), (7, LY, 170), (8, LY), (65, LY), (66, LY, -180), (75, -5), (82, 1), (87, 0)),
        extra={'propSpoon': {'translatex': lambda t: HAND[0] + 10 * math.sin(math.pi * fly(t)), 'translatey': lambda t: HAND[1] + 4 * 300 * fly(t) * (1 - fly(t)), 'rotate': lambda t: 205 - 360 * fly(t)}}), s, 'B', (f(7), f(66)))


def bruiser():
    place('torso', 'torso_cheer'); place('torso', 'torso_half'); a, b, end = .2475, 1.4475, 1.9; LY = 14      # the painted chests from a to b (just before a 60 fps frame)
    HOLD = .05; up, dn = a + HOLD, b - HOLD                                                          # half raised a..up and dn..b (three 60 fps frames), both arms up between
    P = ('arm_front_upper', 'arm_front_lower', 'fist_front', 'arm_back_upper', 'arm_back_lower', 'fist_back', 'neck'); on = lambda n: [(0, n), (a, None), (b, n)]
    s = {n: on(n) for n in P}; s['torso'] = [(0, 'torso'), (a, 'torso_half'), (round(up, 4), 'torso_cheer'), (round(dn, 4), 'torso_half'), (b, 'torso')]; s.update({n: [(0, None)] for n in ('arm_front_half', 'arm_front_punch')})
    lift = lambda k: curve((0, 0), (.15, 0), (a, LY * k, 260 * k), (a + .01, LY * k), (b, LY * k, -90 * k), (1.62, 0), (end, 0))      # never below rest: the guard forearm hides a rough edge on the vest
    clip('celebrate', end, dict(hy=curve((0, 0), (.16, -36), (a, -18, 380), (.37, 6), (.52, -18), (.68, 2), (.84, -18), (1.0, 2), (1.2, 0), (1.32, 3), (1.54, -20), (1.76, 2), (end, 0)),
        hx=curve((0, 0), (.16, -4), (.37, 3), (.7, 0)), cr=curve((0, 0), (.16, -2.2), (a, -2.2, 20), (.38, 1.8), (.52, -.4), (.68, 1.0), (.84, -.5), (1.02, .7), (1.25, .4), (1.54, -1.6), (1.78, .2), (end, 0)),
        head=curve((0, 0), (.16, -3), (a, -1.2), (.42, 1.6), (.8, .8), (1.2, 1.2), (b, .2), (1.56, -2), (1.8, .3), (end, 0)), fy=lift(.8), by=lift(1), fx=curve((0, 0))), s, (), (a, b))
    # thump (12-23, big win): five blows on his chest, near and lead fist in turn, 11 frames apart (.20 .. .93 s); chest, neck and arms in one drawing per pose,
    # each change of hands passes the half-way one for two 60 fps frames; the last blow is held with the chin up.
    for n in ('near', 'mid', 'lead'): place('torso', f'torso_thump_{n}')
    f = lambda k: round(k / 60 - .0025, 4); seq = [(12, 'near'), (21, 'mid'), (23, 'lead'), (32, 'mid'), (34, 'near'), (43, 'mid'), (45, 'lead'), (54, 'mid'), (56, 'near'), (73, None)]; a, b, end = f(12), f(73), 1.65; T = lambda *p: curve(*((k / 60, *v) for k, *v in p))
    s = {n: [(0, n), (a, None), (b, n)] for n in P}; s['torso'] = [(0, 'torso')] + [(f(k), f'torso_thump_{n}' if n else 'torso') for k, n in seq]; s.update({n: [(0, None)] for n in ('arm_front_half', 'arm_front_punch')})
    clip('thump', end, dict(
        hy=T((0, 0), (7, -20), (13, -8), (18, 1), (24, -9), (29, 1), (35, -9), (40, 1), (46, -9), (51, 1), (57, -12), (64, 5), (71, 3), (82, -10), (93, 1), (99, 0)),
        hx=T((0, 0), (7, -5), (13, 3), (24, -3), (35, 3), (46, -3), (57, 4), (71, 2), (84, 0), (99, 0)), cr=T((0, 0), (7, -1.8), (13, -.6), (18, .9), (24, 1.8), (29, .8), (35, -.6), (40, .9), (46, 1.8), (51, .8), (57, -.8), (65, 1.7), (72, 1.5), (83, -.8), (93, .2), (99, 0)),
        head=T((0, 0), (7, -2.4), (13, 1.2), (18, 2.6), (24, 1.2), (29, 2.6), (35, 1.2), (40, 2.6), (46, 1.2), (51, 2.6), (57, .8), (66, 3.0), (72, 2.6), (84, -1), (94, .2), (99, 0)),
        fx=T((0, 0), (7, 8), (11, -16, -900), (12, -18), (72, -18), (73, -18, 500), (82, 5), (94, 0), (99, 0)), by=curve((0, 0)), fy=curve((0, 0))), s, (), (a, b))


def jabs():
    """bruiser, chosen on the pick screen: three punches at the air on the spot, two quick ones and one at full weight, all made of `punch` (its own drawings and swap frames), run faster and slower."""
    P = A['punch']; q = lambda k0, s: [(.308 - k0) / s, .034, .35 / 3.2, .05, .115 / 1.3]
    marks, t = [(0., 0.)], 0.
    for k0, s in ((0, 1.7), (.06, 1.8)):
        for at, d in zip((.308, .342, .692, .742, .857), q(k0, s)): t += d; marks.append((t, at))
        marks.append((t, None))
    c0 = t; marks = [(a, b) for a, b in marks if b is not None]; end = round(c0 + .857 - .03, 4); runs = [(0, marks[5][0], [(0., 0.), *marks[1:6]]), (marks[5][0], c0, [(marks[5][0], .06), *marks[6:11]]), (c0, end, [(c0, .03), (end, .857)])]
    def src(t):
        for a, b, m in runs:
            if t < b or b == end:
                for (t0, p0), (t1, p1) in zip(m, m[1:]):
                    if t <= t1 or t1 == end: return p0 + (p1 - p0) * min(max((t - t0) / (t1 - t0), 0), 1)
    def when(p): return [t0 + (p - p0) / (p1 - p0) * (t1 - t0) for a, b, m in runs for (t0, p0), (t1, p1) in zip(m, m[1:]) if p0 < p <= p1]
    def at(ks, p):
        for k, n in zip(ks, ks[1:]):
            a, b = k.get('time', 0), n.get('time', 0)
            if a <= p < b:
                cv = k.get('curve')
                if cv == 'stepped': return k['value']
                if not cv: return k['value'] + (n['value'] - k['value']) * (p - a) / (b - a)
                lo, hi = 0., 1.; bz = lambda u, w, x, y, z: (1 - u) ** 3 * w + 3 * (1 - u) ** 2 * u * x + 3 * (1 - u) * u * u * y + u ** 3 * z
                for _ in range(30): m = (lo + hi) / 2; lo, hi = (m, hi) if bz(m, a, cv[0], cv[2], b) < p else (lo, m)
                return bz(lo, k['value'], cv[1], cv[3], n['value'])
        return ks[-1]['value'] if p >= ks[-1].get('time', 0) else ks[0]['value']
    bones = {}
    for n, tls in P['bones'].items():
        for tl, ks in tls.items():
            assert 'value' in ks[0] and tl in ('rotate', 'translatex', 'translatey', 'scalex', 'scaley'), (n, tl); jump = [t for k, m in zip(ks, ks[1:]) if k.get('curve') == 'stepped' and abs(m['value'] - k['value']) > .5 for t in when(m['time'])]
            bones.setdefault(n, {})[tl] = keys(lambda t: at(ks, src(t)), end, [t for t in jump if 0 < t < end], 1 / 30)
    def names(ks):
        o = [{'name': ks[0].get('name')}] + sorted(({'time': round(t, 4), 'name': k.get('name')} for k in ks[1:] for t in when(k['time'])), key=lambda k: k['time']); return o
    A['enter'] = {'bones': bones, 'slots': {n: {'attachment': names(v['attachment'])} for n, v in P['slots'].items()}}; print('enter', end, 's; straight arm from', [round(t, 3) for t in when(.342)])


{'digger': digger, 'bruiser': bruiser}[who]()
if who == 'bruiser': jabs()
json.dump(J, open(F, 'w'), ensure_ascii=False)
