"""Stronger win acts where the symbol's OBJECT itself must move (user, 2026-11-15: "獎圖的動畫要再加強，圖案的物體要真的能動起來").
Executed inside render_acts.py after the per-game files; replaces six acts in place. The tile itself barely moves
in these (base_move reach and tip are small): the subject does the acting.

  Volt  h1  the brain: jelly squash and stretch, slams the lid, bounces off the floor, turns a full circle, wobbles down
        h4  the battery: its three charge cells fill one by one and flash, it crouches, hops, lands squashed, overloads
  Mummy w   the mummy cat: throws its head back laughing, rocks side to side, shoulders bounce, bandages fly
        s   the golden mask: lifts off, turns its head left and right (a 3D yaw), eyes ignite, sand circles it
  Fang  s   the moon: three hard wing beats with overshoot, rises and banks
        h2  the goblet: the umbrella pops out, spins up and drops back in, the drink sloshes hard and splashes
"""
import math, random
import bpy


def _move(S, f, side=1):
    """The tile's own move, kept small: the object acts, not the card (and no break-out swell: it would steal the eye)."""
    global BREAKOUT
    keep = BREAKOUT; BREAKOUT = min(keep, 0.25)
    try: return base_move(S, f, side, 0.2, 0.2)
    finally: BREAKOUT = keep


def volt_h1():
    S = stage('h1', 'h1_base')
    brain = art('brain', find(PARTS, 'h1_part_brain'), 0.03, grid=True); brain.parent = S['holder']; rest = list(brain['rest'])
    bubbles = Balls(S['holder'], toon('bubble', (0.86, 1.0, 1.0), (0.45, 0.85, 0.9), 0.9, 0.75), 0.015, 0.6)
    bolts = Bolts(S['holder'], VOLT, 0.05, 0.014); rng = random.Random(9)
    seeds = [(rng.uniform(100, 156), rng.uniform(0, 1), rng.uniform(0.025, 0.045)) for _ in range(10)]
    c = P(128, 156)
    for f in range(FRAMES):
        _move(S, f, 1)
        # up into the lid, squash; down onto the floor, squash; a smaller hop; settle with a jelly wobble
        y = track(f, [(0, 0), (3, -0.05), (8, 0.21), (10, 0.21), (15, -0.07), (17, -0.07), (22, 0.12), (24, 0.12), (28, -0.03), (32, 0.01), (36, 0)])
        hit_top = window(f, 8, 10.5, 1); hit_bot = window(f, 15, 17.5, 1); hit2 = window(f, 22, 24.5, 1)
        stretch = window(f, 4, 7.5, 1.2) + 0.8 * window(f, 11, 14, 1.2) + 0.6 * window(f, 18, 21, 1.2)
        sx = 1 + 0.3 * hit_top + 0.32 * hit_bot + 0.2 * hit2 - 0.14 * stretch
        sy = 1 - 0.32 * hit_top - 0.34 * hit_bot - 0.22 * hit2 + 0.2 * stretch
        spin = math.radians(track(f, [(0, 0), (10, 0), (16, 200), (22, 340), (28, 365), (32, 358), (36, 360)]))
        wob = 0.06 * math.sin(f * 1.6) * window(f, 24, 35, 3)            # jelly: the top lags the bottom
        cs, sn = math.cos(spin), math.sin(spin)
        for i, v in enumerate(brain.data.vertices):
            x, yy = rest[i * 3] - c[0], rest[i * 3 + 1] - c[1]
            x, yy = x * sx + wob * yy * 3, yy * sy
            v.co.x = c[0] + x * cs - yy * sn; v.co.y = c[1] + y + x * sn + yy * cs
        brain.data.update()
        rattle = hit_top + hit_bot + 0.6 * hit2
        S['subject'].location = (0.03 * rattle * (1 if f % 2 else -1), 0.015 * rattle, 0)
        rise = []
        for x, phase, r in seeds:
            u = (f / 24 + phase) % 1; burst = 1 + 1.2 * (hit_bot + hit_top)
            rise.append((P(x + 7 * math.sin(u * 9 + x), 0)[0], P(0, 205 - 95 * u)[1], r * math.sin(math.pi * u) ** 0.5 * burst))
        bubbles.set(rise)
        lines = []
        if hit_top > 0.25 or hit2 > 0.4:
            lines += jag(P(86, 58), P(170, 58), rng, 0.16, 7, fork=0.35)
            lines += jag(P(86, 58), P(128, 26), rng, 0.08, 5) + jag(P(170, 58), P(128, 24), rng, 0.08, 5)
        bolts.set(lines)
        shoot('h1', f)


def volt_h4():
    S = stage('h4', 'h4_subject', grid=True); sub = S['subject']; rest = list(sub['rest'])
    bolts = Bolts(S['holder'], VOLT, 0.05); rng = random.Random(17); terminal = P(234, 128)
    cells = [P(132, 128), P(150, 128), P(168, 128)]
    lit = [glow(f'cell{k}', (0.75, 1.0, 1.0), 3.0) for k in range(3)]
    bars = []
    for k, (cx, cy, _) in enumerate(cells):
        o = bpy.data.objects.new(f'bar{k}', bpy.data.meshes.new(f'bar{k}')); bpy.context.scene.collection.objects.link(o)
        w, h = 0.055, 0.1
        o.data.from_pydata([(-w, -h, 0), (w, -h, 0), (w, h, 0), (-w, h, 0)], [], [(0, 1, 2, 3)]); o.data.materials.append(lit[k])
        o.parent = S['holder']; o.location = (cx, cy, 0.02); bars.append(o)
    foot = -0.42
    for f in range(FRAMES):
        _move(S, f, 1)
        # charge: cells light one by one (frames 2-10), all three flash twice (11-15)
        for k, b in enumerate(bars):
            on = f >= 2 + k * 3 and (f < 11 or f % 2 == 0 or f > 15)
            b.hide_render = not on or f > 32
        # crouch (16-18), hop (19-24), land squashed (25), rebound (27-30), home
        sy = track(f, [(0, 1), (15, 1), (18, 0.78), (20, 1.18), (24, 1.04), (25, 0.74), (27, 1.08), (30, 0.97), (33, 1.0), (36, 1)])
        sx = 1 + (1 - sy) * 0.8
        hop = track(f, [(0, 0), (18, 0), (22, 0.38), (25, 0), (27, 0.06), (29, 0), (36, 0)])
        for i, v in enumerate(sub.data.vertices):
            x, y = rest[i * 3], rest[i * 3 + 1]
            v.co.x = x * sx; v.co.y = foot + (y - foot) * sy + hop
        sub.data.update()
        for b in bars: b.location.y = foot + (P(0, 128)[1] - foot) * sy + hop; b.scale = (sx, sy, 1)
        brightness(sub, 1 + 0.35 * window(f, 11, 16, 1) * (f % 2))
        lines = []
        over = window(f, 25, 34, 1.5)
        if over > 0.3 or (11 <= f <= 15 and f % 2 == 0):
            tt = (terminal[0] * sx, foot + (terminal[1] - foot) * sy + hop, 0)
            for k in range(2 + int(over * 4)):
                ang = rng.uniform(-1.3, 1.3); r = (0.3 + 0.6 * rng.random()) * max(over, 0.5)
                lines += jag(tt, (tt[0] + math.cos(ang) * r, tt[1] + math.sin(ang) * r, 0), rng, 0.1, 5, fork=0.4 if rng.random() < 0.5 else None)
        bolts.set(lines)
        shoot('h4', f)


def mummy_w():
    S = stage('w', 'w', grid=True); sub = S['subject']; rest = list(sub['rest'])
    strips = Ribbon(S['holder'], toon('linen', LINEN, LINEN_SHADE, 0.3), 0.08, 0.04)
    neck = P(128, 172)
    for f in range(FRAMES):
        _move(S, f, 1)
        back = math.radians(track(f, [(0, 0), (4, 4), (9, -20), (13, 15), (17, -13), (21, 10), (25, -5), (30, 1.5), (36, 0)]))  # head rocks
        lift = track(f, [(0, 0), (5, -0.03), (9, 0.1), (14, 0.03), (19, 0.08), (24, 0.02), (30, 0.0), (36, 0)])
        laugh = math.sin(f * 1.4) * window(f, 6, 28, 2)                                   # shoulders bounce with the laugh
        c, s = math.cos(back), math.sin(back)
        for i, v in enumerate(sub.data.vertices):
            x, y = rest[i * 3], rest[i * 3 + 1]
            edge = smooth((0.8 - max(abs(x), abs(y))) / 0.16)                             # the tile border stays put (frame is ~0.8 out)
            head = smooth((y - neck[1] + 0.05) / 0.25) * edge                            # above the neck turns with the head
            dx, dy = x - neck[0], y - neck[1]
            hx, hy = neck[0] + dx * c - dy * s, neck[1] + dx * s + dy * c + lift
            body = (1 - head) * edge * smooth((neck[1] - y) / 0.6)
            v.co.x = x + (hx - x) * head
            v.co.y = y + (hy - y) * head + 0.035 * laugh * body
        sub.data.update()
        paths = []; out = window(f, 6, 30, 3)
        if out > 0.02:
            for side in (-1, 1):
                root = P(128 + side * 60, 200); pts = []
                for i in range(22):
                    u = i / 21
                    pts.append((root[0] + side * u * 0.95 * out, root[1] + u * 0.4 * out + 0.15 * math.sin(u * 6 - f * 0.9 + side) * u * out,
                                0.02 + 0.02 * u, side * (u * 2.5 + f * 0.2), 1 - 0.4 * u))
                paths.append(pts)
        strips.set(paths)
        shoot('w', f)


def mummy_s():
    S = stage('s', 's', grid=True); sub = S['subject']; rest = list(sub['rest'])
    eyes = []
    for ex in (112, 168):
        bpy.ops.mesh.primitive_uv_sphere_add(segments=16, ring_count=8, location=P(ex, 150, 0.06)); e = bpy.context.object
        e.data.materials.append(glow('maskeye', (0.6, 1.0, 0.7), 4, 0.8)); e.parent = S['holder']; eyes.append((e, P(ex, 150)))
    sand = Ribbon(S['holder'], toon('sandstream', (1.0, 0.86, 0.5), (0.85, 0.62, 0.3), 0.7), 0.075, 0.05)
    for f in range(FRAMES):
        _move(S, f, -1)
        yaw = math.radians(track(f, [(0, 0), (6, 0), (11, -28), (17, 24), (23, -12), (28, 4), (33, 0), (36, 0)]))     # looks left, right, back
        rise = track(f, [(0, 0), (4, -0.03), (9, 0.12), (24, 0.1), (31, -0.02), (34, 0.01), (36, 0)])
        tilt = math.radians(track(f, [(0, 0), (11, 4), (17, -4), (23, 2), (30, 0), (36, 0)]))
        cy, sy_ = math.cos(yaw), math.sin(yaw); ct, st = math.cos(tilt), math.sin(tilt)
        for i, v in enumerate(sub.data.vertices):
            x, y = rest[i * 3], rest[i * 3 + 1]
            r2 = x * x + y * y; bulge = 0.35 * max(0.0, 1 - r2)                         # the face is a dome: depth for the yaw
            x2 = x * cy + bulge * sy_; persp = 1 + 0.18 * (x * sy_)                       # near side grows a little
            x3, y3 = x2 * ct - y * st, x2 * st + y * ct
            v.co.x = x3 * persp; v.co.y = y3 * persp + rise
        sub.data.update()
        wake = window(f, 8, 32, 3)
        for e, (ex, ey, _) in eyes:
            k = wake * (0.8 + 0.2 * math.sin(f * 1.3))
            e.location = ((ex * cy + 0.3 * sy_) , ey + rise, 0.06); e.scale = (0.1 * k * cy + 0.001, 0.05 * k + 0.001, 0.01); e.hide_render = k < 0.05
        pts = []
        if wake > 0.03:
            for i in range(70):
                u = i / 69; a = u * math.tau * 2.2 + f * 0.3; r = 0.6 + 0.35 * u
                pts.append((math.cos(a) * r, math.sin(a) * r * 0.45 + (u - 0.5) * 0.9 + rise, 0.05 + math.sin(a) * 0.3, a * 0.3, (1 - u) * wake))
        sand.set([pts] if pts else [])
        shoot('s', f)


def fang_s():
    S = stage('s', 's', grid=True); sub = S['subject']; rest = list(sub['rest'])
    for f in range(FRAMES):
        _move(S, f, -1)
        # three beats: each a fast downstroke, an overshoot, a slower recovery
        beat = 0.0
        for k, t0 in enumerate((3, 13, 23)):
            u = (f - t0) / 9
            if 0 <= u <= 1: beat += track(u, [(0, 0), (0.25, -1.0), (0.42, 0.35), (1.0, 0)]) * (1 - 0.15 * k)
        rise = track(f, [(0, 0), (5, 0.06), (12, 0.1), (15, 0.18), (22, 0.16), (25, 0.24), (31, 0.06), (36, 0)])
        bank = math.radians(track(f, [(0, 0), (8, 5), (16, -6), (26, 4), (33, 0), (36, 0)]))
        c, s = math.cos(bank), math.sin(bank)
        for i, v in enumerate(sub.data.vertices):
            x, y = rest[i * 3], rest[i * 3 + 1]
            wing = max(0.0, (abs(x) - 0.38) / 0.62)
            yy = y + 0.5 * beat * wing ** 1.2; xx = x * (1 - 0.12 * abs(beat) * wing)
            v.co.x = xx * c - yy * s; v.co.y = xx * s + yy * c + rise - 0.03 * beat * (1 - wing)
        sub.data.update()
        shoot('s', f)


def fang_h2():
    S = stage('h2', 'goblet_body')
    liquid, lh = card('liquid', 'goblet_liquid', S['holder'], 0.01, (128, 86))
    straw, sh = card('straw', 'goblet_straw', S['holder'], 0.02, (79, 84))
    umb, uh = card('umbrella', 'goblet_umbrella', S['holder'], 0.03, (163, 87))
    drops = Balls(S['holder'], toon('blood', BLOOD, BLOOD_SHADE, 0.8), 0.05, 0.6)
    home = uh.location.copy()
    for f in range(FRAMES):
        _move(S, f, -1)
        slosh = math.radians(track(f, [(0, 0), (4, -6), (8, 18), (12, -15), (16, 11), (20, -7), (25, 4), (30, -1.5), (36, 0)]))
        lh.rotation_euler = (0, 0, slosh)
        S['subject'].rotation_euler = (0, 0, -slosh * 0.15)                               # the glass rocks against the drink
        sh.rotation_euler = (0, 0, math.radians(track(f, [(0, 0), (6, -10), (10, 14), (15, -8), (20, 4), (26, 0), (36, 0)])))
        up = track(f, [(0, 0), (6, 0), (8, -0.03), (14, 0.62), (19, 0.7), (25, 0.08), (27, 0.0), (29, 0.04), (31, 0), (36, 0)])
        side = track(f, [(0, 0), (8, 0), (14, 0.12), (19, 0.1), (25, 0.0), (36, 0)])
        uh.location = (home.x + side, home.y + up, home.z)
        uh.rotation_euler = (0, math.radians(track(f, [(0, 0), (8, 0), (25, 720), (36, 720)])) * 0 + 0, math.radians(track(f, [(0, 0), (8, 0), (14, 260), (19, 400), (25, 700), (28, 715), (36, 720)])))
        blood_drops(drops, f, 8, P(128, 80), 9, 3, 1.4)
        shoot('h2', f)


MUMMY_ACTS['w'] = mummy_w; MUMMY_ACTS['s'] = mummy_s
FANG_ACTS['s'] = fang_s; FANG_ACTS['h2'] = fang_h2


# ───────────────────────── round 2 (2026-11-15): every high symbol gets a bit of physical comedy, like Volt's potion
# (the object DOES something, the consequence has physics, a supporting part reacts).

def volt_s():
    """The plasma globe: the current shoves the glass out like jelly, it wobbles, a bolt punches through, the base hops."""
    S = stage('s', 's_subject', grid=True); sub = S['subject']; rest = list(sub['rest']); PLASMA = (0.86, 0.5, 1.0)
    bolts = Bolts(S['holder'], PLASMA, 0.04, 0.014); out = Bolts(S['holder'], PLASMA, 0.05, 0.02); rng = random.Random(21)
    core = P(128, 101); R = 0.5; neck = P(0, 170)[1]
    for f in range(FRAMES):
        _move(S, f, 1)
        bulge_ang = track(f, [(0, 0.3), (12, 2.6), (24, 0.8), (36, 0.8)])            # the side the current shoves
        bulge = window(f, 6, 30, 3) * (0.12 + 0.06 * math.sin(f * 1.7))
        squash = track(f, [(0, 1), (8, 1), (10, 0.88), (12, 1.1), (15, 0.96), (18, 1.02), (36, 1)])
        hop = track(f, [(0, 0), (9, 0), (12, 0.08), (15, 0), (17, 0.02), (19, 0), (36, 0)])
        for i, v in enumerate(sub.data.vertices):
            x, y = rest[i * 3], rest[i * 3 + 1]
            glass = smooth((y - neck) / 0.25)                                         # only the globe, not the base
            dx, dy = x - core[0], y - core[1]; d = math.hypot(dx, dy) + 1e-6
            toward = max(0.0, (dx * math.cos(bulge_ang) + dy * math.sin(bulge_ang)) / d)
            k = glass * (bulge * toward ** 2) * smooth(1 - abs(d - R) / 0.35)
            sq = squash if glass > 0.5 else 1
            v.co.x = x + dx / d * k; v.co.y = (y - core[1]) * sq + core[1] + dy / d * k + hop
        sub.data.update()
        on = window(f, 2, 33, 2); hold = random.Random(21 + f // 2); lines = []
        for kk in range(6):
            ang = kk * TAU / 6 + f * 0.11 + hold.uniform(-0.25, 0.25)
            pull = 1 + 0.25 * max(0, math.cos(ang - bulge_ang)) * bulge * 6
            lines += jag(core, (core[0] + math.cos(ang) * R * on * pull, core[1] + math.sin(ang) * R * on * pull + hop, 0), hold, 0.13, 6, fork=0.3 if kk % 2 else None)
        bolts.set(lines)
        br = []
        for beat, ang in ((14, 2.4), (24, 0.5)):
            u = window(f, beat - 1, beat + 6, 1.5)
            if u > 0.2: br += jag(core, (core[0] + math.cos(ang) * (0.6 + 0.7 * u), core[1] + math.sin(ang) * (0.6 + 0.7 * u), 0), rng, 0.12, 7, fork=0.4)
        out.set(br)
        brightness(sub, 1 + 0.2 * (window(f, 13, 18, 1.5) + window(f, 23, 28, 1.5)))
        shoot('s', f)


def volt_w():
    """The monster is zapped: hair shoots up, jaw rattles; he is left with a smoking frizz."""
    S = stage('w', 'w_subject', grid=True); sub = S['subject']; rest = list(sub['rest'])
    flash = art('flash', find(SRC, 'w_subject'), 0.012, grid=True, alpha=0.0, tint=(0.75, 1.0, 0.97)); flash.parent = S['holder']
    bolts = Bolts(S['holder'], VOLT, 0.03); smoke = Balls(S['holder'], toon('smoke', (0.62, 0.66, 0.7), (0.36, 0.4, 0.48), 0.2, 0.8), 0.02)
    rng = random.Random(3); body = [P(88, 128), P(170, 128), P(128, 30), P(52, 178), P(204, 178), P(128, 152)]
    jaw = P(0, 112)[1]
    for f in range(FRAMES):
        _move(S, f, 1)
        z = window(f, 5, 22); odd = f % 2
        frizz = track(f, [(0, 0), (5, 0), (8, 1.25), (12, 1.0), (22, 1.0), (27, 0.55), (36, 0.5)])   # stays frizzy
        S['holder'].location.x += 0.03 * z * (1 if odd else -1)
        for i, v in enumerate(sub.data.vertices):
            x, y = rest[i * 3], rest[i * 3 + 1]; top = max(0.0, (y - 0.42) / 0.58)
            chin = smooth((jaw - y) / 0.12) * smooth((y - (jaw - 0.35)) / 0.1) * smooth(1 - abs(x) / 0.5)
            v.co.x = x + x * 0.22 * top * frizz + 0.01 * z * math.sin(f * 3 + y * 20) * top
            v.co.y = y + 0.28 * top * frizz * (0.85 + 0.15 * (1 if odd else -1) * z) - 0.035 * chin * z * odd
        sub.data.update()
        for vv, w in zip(flash.data.vertices, sub.data.vertices): vv.co = w.co
        flash.data.update()
        opacity(flash, 0.0)                                                              # no silhouette flash: it washed him out
        lines = []
        if z > 0.3:
            lines += jag(P(88, 128), P(128, 10), rng, 0.08, 5) + jag(P(128, 10), P(170, 128), rng, 0.08, 5)
            for _ in range(3):
                a, b = rng.sample(body, 2); lines += jag(a, b, rng, 0.09, 6, fork=0.3 if rng.random() < 0.5 else None)
        bolts.set(lines)
        puffs = []
        for k in range(4):
            u = (f - 19 - k * 2.5) / 14
            if 0 < u < 1: puffs.append((P(128 + (k - 1.5) * 26, 30)[0] + 0.08 * math.sin(u * 5 + k), P(0, 30)[1] + 0.6 * u, 0.15 * math.sin(math.pi * u) ** 0.7))
        smoke.set(puffs)
        shoot('w', f)


def mummy_h1():
    """The sarcophagus: something inside bangs, the lid is flung open in a burst of sand, two eyes blink out, it slams."""
    S = stage('h1', 'h1_subject')
    inside = art('inside', find(SRC, 'h1_subject'), -0.09, tint=(0.07, 0.05, 0.04)); inside.parent = S['holder']; inside.scale = (0.93, 0.95, 1)
    hx = P(62, 0)[0]
    hinge = bpy.data.objects.new('hinge', None); bpy.context.scene.collection.objects.link(hinge); hinge.parent = S['holder']; hinge.location = (hx, 0, 0.04)
    S['subject'].parent = hinge; S['subject'].location = (-hx, 0, 0)
    eyes = []
    for ex in (112, 150):
        bpy.ops.mesh.primitive_uv_sphere_add(segments=16, ring_count=8, location=P(ex, 92, -0.06)); e = bpy.context.object
        e.data.materials.append(glow('eye', (0.5, 1.0, 0.45), 6)); e.parent = S['holder']; eyes.append(e)
    dust = Balls(S['tile'], toon('sand', SAND, SAND_SHADE, 0.2), 0.08, 0.6)
    for f in range(FRAMES):
        _move(S, f, 1)
        knock = window(f, 1, 4, 0.6) + window(f, 5, 8, 0.6)                          # bang, bang from inside
        S['holder'].location.x += 0.03 * knock * (1 if f % 2 else -1)
        a = track(f, [(0, 0), (8, 0), (9, -3), (12, 95), (14, 84), (16, 90), (24, 86), (27, 0), (29, 9), (31, 0), (33, 3), (36, 0)])
        hinge.rotation_euler = (0, math.radians(-a), 0)
        lit = smooth((f - 12) / 2) * (1 - smooth((f - 25) / 1.5))
        blink = 0.15 if f in (18, 19) else 1
        for e in eyes:
            e.scale = (0.055, max(0.001, 0.035 * blink * lit), 0.01); e.hide_render = lit < 0.05
        if f < 26: sand_puff(dust, f, 10, (0.2, 0.3), 8, 1.3, 0.5, 0.13, 9)
        else: sand_puff(dust, f, 27, (0, -0.85), 7, 1.0, 0.3, 0.12, 4)
        shoot('h1', f)


def mummy_h3():
    """The yarn ball: bounces like a rubber ball (squash on every landing), a strand whips into a loop, rolls off and back."""
    S = stage('h3', 'h3_subject')
    c = P(145, 125)
    roller = bpy.data.objects.new('roller', None); bpy.context.scene.collection.objects.link(roller); roller.parent = S['holder']; roller.location = (c[0], c[1], 0)
    S['subject'].parent = roller; S['subject'].location = (-c[0], -c[1], 0)
    data = bpy.data.curves.new('strand', 'CURVE'); data.dimensions = '3D'; data.bevel_depth = 0.022; data.bevel_resolution = 2; data.use_fill_caps = True
    so = bpy.data.objects.new('strand', data); bpy.context.scene.collection.objects.link(so); so.parent = S['holder']; so.location = (0, 0, 0.03)
    data.materials.append(toon('yarn', (0.92, 0.24, 0.62), (0.55, 0.1, 0.42), 0.25))
    for f in range(FRAMES):
        _move(S, f, 1)
        h = 0.0; sq = 1.0
        for t0, t1, top in ((2, 12, 0.5), (12, 20, 0.28), (20, 26, 0.12)):            # three bounces, each lower
            if t0 <= f <= t1:
                u = (f - t0) / (t1 - t0); h = top * 4 * u * (1 - u)
                sq = 1 + 0.12 * (1 - abs(2 * u - 1)) if h > 0.02 else 1
        contact = sum(window(f, t - 0.8, t + 0.8, 0.6) for t in (12, 20, 26))
        sq = sq - 0.3 * contact                                                      # squash flat on contact
        x = track(f, [(0, 0), (2, 0), (14, -0.3), (24, 0.22), (32, -0.04), (36, 0)])
        roller.location = (c[0] + x, c[1] + h - 0.3 * (1 - sq), 0)
        roller.rotation_euler = (0, 0, -x / 0.62 * 1.4); roller.scale = (1 + (1 - sq) * 0.9, sq, 1)
        rim = -x / 0.62 * 1.4 + 0.4
        start = (c[0] + x + math.cos(rim) * 0.6, c[1] + h + math.sin(rim) * 0.6)
        loop = window(f, 8, 30, 3)
        while data.splines: data.splines.remove(data.splines[0])
        sp = data.splines.new('POLY'); sp.points.add(39)
        for i in range(40):
            u = i / 39; ang = u * TAU * loop * 0.9 + f * 0.3
            lx = start[0] - u * 0.5 + 0.22 * loop * math.sin(ang) * u; ly = start[1] - u * 0.4 + 0.22 * loop * (1 - math.cos(ang)) * u
            sp.points[i].co = (lx, ly, 0, 1); sp.points[i].radius = 1 - 0.5 * u
        shoot('h3', f)


def mummy_h4():
    """The fish bone leaps out, flips over in the air, dives back with a splash of bubbles, tail flapping."""
    S = stage('h4', 'h4_subject', grid=True); sub = S['subject']; rest = list(sub['rest'])
    bubbles = Balls(S['holder'], toon('bubble', (0.86, 0.97, 1.0), (0.5, 0.75, 0.9), 0.9, 0.8), 0.04, 0.6)
    head_x = P(40, 0)[0]
    pivot = bpy.data.objects.new('pivot', None); bpy.context.scene.collection.objects.link(pivot); pivot.parent = S['holder']
    sub.parent = pivot
    for f in range(FRAMES):
        _move(S, f, -1)
        live = window(f, 1, 34, 3); flp = 1.8 if 4 <= f <= 10 or 24 <= f <= 32 else 1.0
        for i, v in enumerate(sub.data.vertices):
            x, y = rest[i * 3], rest[i * 3 + 1]; along = max(0.0, (x - head_x) / (1 - head_x))
            v.co.y = y + live * 0.2 * along ** 1.5 * math.sin(along * 4.5 - f * 0.7 * flp)
        sub.data.update()
        y = track(f, [(0, 0), (4, -0.06), (8, 0.45), (14, 0.62), (20, 0.4), (24, -0.04), (27, 0.03), (30, 0), (36, 0)])
        spin = track(f, [(0, 0), (7, 0), (19, 360), (24, 360), (36, 360)])
        pivot.location = (0, y, 0.05); pivot.rotation_euler = (math.radians(spin), 0, math.radians(track(f, [(0, 0), (6, 18), (12, 0), (20, -15), (26, 0), (36, 0)])))
        out = []
        for k in range(10):                                                            # splash where it dives back in
            u = (f - 23 - k * 0.4) / 10
            if 0 < u < 1:
                ang = (k / 9 - 0.5) * 2.4 + math.pi / 2
                out.append((math.cos(ang) * 0.6 * u, -0.45 + math.sin(ang) * 0.5 * u - 0.6 * u * u, (0.04 + 0.01 * (k % 3)) * math.sin(math.pi * u) ** 0.4))
        bubbles.set(out)
        shoot('h4', f)


def fang_h3():
    """The garlic: hops, its cloves burst off and spring back, a green stink rises and it winces at its own smell."""
    S = stage('h3', 'garlic_body', grid=False)
    grin, _ = card('grin', 'garlic_grin', S['holder'], 0.02)
    cl, chl = card('cloveL', 'garlic_clove_l', S['holder'], -0.01, (104, 228))
    cr, chr_ = card('cloveR', 'garlic_clove_r', S['holder'], -0.01, (152, 228))
    sp, sph = card('sprout', 'garlic_sprout', S['holder'], 0.01, (124, 92))
    stink = Balls(S['holder'], toon('stink', STINK, STINK_SHADE, 0.2, 0.75), 0.06, 0.6)
    lx0, rx0 = chl.location.x, chr_.location.x
    for f in range(FRAMES):
        _move(S, f, 1)
        hop = track(f, [(0, 0), (3, -0.04), (8, 0.25), (12, 0), (14, 0.04), (16, 0), (36, 0)])
        sq = track(f, [(0, 1), (3, 0.85), (6, 1.12), (12, 0.82), (14, 1.04), (16, 1), (24, 1), (27, 0.86), (31, 1.03), (36, 1)])
        S['holder'].location.y += hop; S['holder'].scale = (S['holder'].scale[0] * (2 - sq), S['holder'].scale[1] * sq, 1)
        opacity(grin, smooth((f - 3) / 3) * (1 - smooth((f - 24) / 2)))
        pop = track(f, [(0, 0), (10, 0), (12, 45), (15, 30), (18, 38), (22, 0), (24, 4), (26, 0), (36, 0)])
        chl.rotation_euler = (0, 0, math.radians(pop)); chr_.rotation_euler = (0, 0, math.radians(-pop))
        chl.location.x = lx0 - 0.1 * pop / 45; chr_.location.x = rx0 + 0.1 * pop / 45
        sph.rotation_euler = (0, 0, math.radians(20 * math.sin(f * 1.0) * window(f, 3, 33, 3)))
        out = []
        for k in range(7):
            u = (f - 14 - k * 2) / 16
            if 0 < u < 1: out.append((P(70 + k * 20, 0)[0] + 0.12 * math.sin(u * 6 + k), P(0, 70)[1] + 0.9 * u, 0.11 * math.sin(math.pi * u) ** 0.6))
        stink.set(out)
        shoot('h3', f)


def fang_h4():
    """The bat bursts off its tile, flies a figure-eight round it with fast wingbeats, and comes back hanging upside down."""
    S = stage('h4', 'bat_body'); S['subject'].hide_render = True
    root, hl, hr, body = bat(S['holder'], 0.0, 1.0)
    blink, _ = card('blink', 'bat_blink', root, 0.005)
    for f in range(FRAMES):
        _move(S, f, 1)
        u = smooth((f - 4) / 22); a = u * TAU
        back = 1 if f < 26 else 1 - smooth((f - 26) / 6)
        x = 0.5 * math.sin(a) * back; y = 0.28 * math.sin(2 * a) * back
        root.location = (x, y + 0.08 * window(f, 2, 6, 1), 0.1 * math.cos(a))
        s = 0.8 + 0.2 * math.cos(a) if 4 <= f <= 26 else 1.0; root.scale = (s, s, 1)
        bank = math.radians(25 * math.cos(a)) if 4 <= f <= 26 else 0
        hang = math.radians(track(f, [(0, 0), (26, 0), (30, 190), (33, 170), (36, 180)])) if f >= 26 else 0
        root.rotation_euler = (0, 0, bank + hang)
        flap(hl, hr, f, 2.2 if 4 <= f <= 26 else 0.6, 48 if 4 <= f <= 26 else 10)
        opacity(blink, 1.0 if f in (33, 34) else 0.0)
        shoot('h4', f)


MUMMY_ACTS['h1'] = mummy_h1; MUMMY_ACTS['h3'] = mummy_h3; MUMMY_ACTS['h4'] = mummy_h4
FANG_ACTS['h3'] = fang_h3; FANG_ACTS['h4'] = fang_h4


# ───────────────────────── round 3 (2026-11-15): the three acts that read weakest on the contact sheet
#   Volt w   the bolt outline drawn over him read as a wireframe, and his hair stayed frizzy (the hand-back jumped)
#   Fang s   the moon barely moved: wings sheared a little
#   Fang h4  the bat ended upside down, so the hand-back to the still symbol flipped it in one frame

def volt_w():
    """Struck from above: a bolt hits his head, the current holds him stretched and shaking, an arc jumps between his
    neck bolts, his hair shoots up; it lets go, he slumps, his hair smokes and falls back. Ends on the drawn pose."""
    S = stage('w', 'w_subject', grid=True); sub = S['subject']; rest = list(sub['rest'])
    bolts = Bolts(S['holder'], VOLT, 0.035, 0.012); arc = Bolts(S['holder'], VOLT, 0.05, 0.016)
    smoke = Balls(S['holder'], toon('smoke', (0.62, 0.66, 0.7), (0.36, 0.4, 0.48), 0.2, 0.8), 0.02)
    rng = random.Random(5); nl, nr = P(88, 128), P(170, 128); crown = P(128, 22); jaw = P(0, 112)[1]; foot = -0.8
    for f in range(FRAMES):
        _move(S, f, 1)
        z = window(f, 5, 21, 1.0); odd = 1 if f % 2 else -1
        # anticipation crouch, held stretch while the current is on, slump on release, home
        sy = track(f, [(0, 1), (3, 0.95), (5, 1.1), (8, 1.07), (14, 1.09), (20, 1.07), (23, 0.92), (26, 0.96), (30, 1.01), (33, 1), (36, 1)])
        sx = 1 + (1 - sy) * 0.6
        frizz = track(f, [(0, 0), (5, 0), (7, 1.35), (11, 1.1), (20, 1.15), (24, 0.8), (30, 0.25), (34, 0), (36, 0)])
        S['holder'].location.x += 0.03 * z * odd
        S['holder'].rotation_euler.z += math.radians(2.2) * z * odd
        for i, v in enumerate(sub.data.vertices):
            x, y = rest[i * 3], rest[i * 3 + 1]
            edge = smooth((0.8 - max(abs(x), abs(y))) / 0.16)                         # the tile frame stays put
            top = max(0.0, (y - 0.42) / 0.58)
            chin = smooth((jaw - y) / 0.12) * smooth((y - (jaw - 0.35)) / 0.1) * smooth(1 - abs(x) / 0.5)
            # the stretch keeps the tile frame still; the hair is free (masking it by the frame flattened it)
            nx = x + (x * sx - x) * edge + x * 0.3 * top * frizz + 0.014 * z * math.sin(f * 3 + y * 20) * top
            ny = y + (foot + (y - foot) * sy - y) * edge + 0.36 * top * frizz - 0.04 * chin * z * (f % 2)
            v.co.x = nx; v.co.y = ny
        sub.data.update()
        brightness(sub, 1 + 0.3 * z * (f % 2))                                        # lit by the arc on alternate frames
        lift = lambda p: (p[0] * sx, foot + (p[1] - foot) * sy, 0.03)
        lines = []
        strike = window(f, 4.5, 7.5, 0.5) + window(f, 12.5, 14.5, 0.5)               # two strikes from above
        if strike > 0.3:
            lines += jag((crown[0] + 0.08, 1.12, 0.03), lift((crown[0], crown[1] + 0.25 * frizz)), rng, 0.12, 8, fork=0.4)
        bolts.set(lines)
        held = []
        if z > 0.3:                                                                    # the arc between the neck bolts, re-struck every frame
            a, b = lift(nl), lift(nr)
            held += jag(a, b, random.Random(40 + f), 0.09, 7)
            for p in (a, b):
                for _ in range(2):
                    ang = rng.uniform(0, TAU); held += jag(p, (p[0] + math.cos(ang) * 0.14, p[1] + math.sin(ang) * 0.14, 0.03), rng, 0.04, 3)
        arc.set(held)
        puffs = []
        for k in range(5):                                                             # the frizz smokes once it lets go
            u = (f - 19 - k * 1.6) / 11
            if 0 < u < 1:
                hx = P(128 + (k - 2) * 24, 0)[0]
                puffs.append((hx + 0.07 * math.sin(u * 5 + k), P(0, 34)[1] + 0.3 * frizz + 0.55 * u, 0.13 * math.sin(math.pi * u) ** 0.7))
        smoke.set(puffs)
        shoot('w', f)


def fang_s():
    """The moon coin is tossed: it flips over once in the air (its back is dark), lands with a squash, then beats its
    wings three times, hard, rising a little each time, and settles."""
    S = stage('s', 's', grid=True); sub = S['subject']; rest = list(sub['rest'])
    sh = 0.38                                                                          # where the wings join the coin
    for f in range(FRAMES):
        _move(S, f, -1)
        yaw = math.radians(track(f, [(0, 0), (2, 0), (4, -20), (10, 360), (12, 360), (36, 360)]))
        cy = math.cos(yaw)
        toss = track(f, [(0, 0), (2, -0.04), (6, 0.3), (10, 0.06), (11, 0), (13, 0.02), (14, 0), (36, 0)])
        land = window(f, 10.5, 13, 0.8)
        beat = 0.0
        for k, t0 in enumerate((14, 20.5, 27)):
            u = (f - t0) / 6.5
            if 0 <= u <= 1: beat += track(u, [(0, 0), (0.3, -1.0), (0.5, 0.45), (1.0, 0)]) * (1 - 0.12 * k)
        rise = track(f, [(0, 0), (13, 0), (16, 0.08), (20, 0.05), (23, 0.13), (26, 0.1), (29, 0.17), (33, 0.02), (36, 0)])
        for i, v in enumerate(sub.data.vertices):
            x, y = rest[i * 3], rest[i * 3 + 1]
            wing = smooth((abs(x) - sh) / 0.2); side = 1 if x > 0 else -1
            a = math.radians(55 * beat) * wing * side                                  # each wing turns about its shoulder
            px, py = side * sh, 0.0
            dx, dy = x - px, y - py
            wx, wy = px + dx * math.cos(a) - dy * math.sin(a), py + dx * math.sin(a) + dy * math.cos(a)
            v.co.x = wx * (abs(cy) * 0.98 + 0.02) * (1 + 0.14 * land)
            v.co.y = wy * (1 - 0.16 * land) + toss + rise - 0.04 * beat * (1 - wing)
        sub.data.update()
        brightness(sub, 0.45 if cy < 0 else 1.0 + 0.15 * window(f, 13, 34, 2) * max(0.0, -beat))
        shoot('s', f)


_fang_h4_round2 = fang_h4
def fang_h4():
    """As round 2, but the hang is a gag in the middle: it flips upside down, hangs a beat, and flips back upright."""
    S = stage('h4', 'bat_body'); S['subject'].hide_render = True
    root, hl, hr, body = bat(S['holder'], 0.0, 1.0)
    blink, _ = card('blink', 'bat_blink', root, 0.005)
    for f in range(FRAMES):
        _move(S, f, 1)
        u = smooth((f - 3) / 19); a = u * TAU
        back = 1 if f < 22 else 1 - smooth((f - 22) / 5)
        x = 0.5 * math.sin(a) * back; y = 0.28 * math.sin(2 * a) * back
        root.location = (x, y + 0.08 * window(f, 2, 6, 1), 0.1 * math.cos(a))
        s = 0.8 + 0.2 * math.cos(a) if 3 <= f <= 22 else 1.0; root.scale = (s, s, 1)
        bank = math.radians(25 * math.cos(a)) if 3 <= f <= 22 else 0
        hang = math.radians(track(f, [(0, 0), (22, 0), (25, 190), (27, 172), (28, 180), (30, 180), (33, 365), (34, 358), (36, 360)])) if f >= 22 else 0
        root.rotation_euler = (0, 0, bank + hang)
        flap(hl, hr, f, 2.2 if 3 <= f <= 22 else (1.4 if 30 <= f <= 33 else 0.6), (48 if 3 <= f <= 22 else 18) * (1 - smooth((f - 32) / 3)))   # wings come to rest on the drawn pose
        opacity(blink, 1.0 if f in (28, 29) else 0.0)
        shoot('h4', f)


FANG_ACTS['s'] = fang_s; FANG_ACTS['h4'] = fang_h4


# ───────────────────────── round 4 (2026-11-15): Volt h1 and Mummy s (user picked them after round 3)

def volt_h1():
    """The brain ESCAPES: it fidgets, the electrodes spark, it squats and launches, popping the jar's cap; it flips
    over above the jar grinning, drops back in with a splash of bubbles, the cap clanks down after it, jelly wobble."""
    S = stage('h1', 'h1_base', grid=True); jar = S['subject']; jrest = list(jar['rest'])
    # the cap is its own copy of the art cut on a grid line (y = 0.25, px 96): no stretched band between cap and jar
    capo = art('cap', find(PARTS, 'h1_base'), 0.02, grid=True); capo.parent = S['holder']; crest = list(capo['rest'])
    brain = art('brain', find(PARTS, 'h1_part_brain'), 0.03, grid=True); brain.parent = S['holder']; rest = list(brain['rest'])
    bubbles = Balls(S['holder'], toon('bubble', (0.86, 1.0, 1.0), (0.45, 0.85, 0.9), 0.9, 0.75), 0.015, 0.6)
    bolts = Bolts(S['holder'], VOLT, 0.05, 0.014); rng = random.Random(9)
    c = P(126, 156); seam = 0.25; hinge = (P(178, 0)[0], 0.25); floor = P(0, 190)[1]
    seeds = [(rng.uniform(100, 156), rng.uniform(0, 1), rng.uniform(0.025, 0.045)) for _ in range(10)]
    for f in range(FRAMES):
        _move(S, f, 1)
        # the brain: fidget, squat, launch out of the top, flip, fall back, splash-squash, wobble
        y = track(f, [(0, 0), (3, 0.02), (6, -0.06), (8, -0.08), (11, 0.95), (14, 1.12), (17, 1.0), (21, 0.25), (23, -0.1), (25, -0.06), (28, 0.03), (31, -0.01), (36, 0)])
        squat = window(f, 5, 9, 1) + window(f, 22.5, 25.5, 0.8)
        stretch = window(f, 9, 12, 1) + 0.7 * window(f, 19, 22.5, 1)
        sx = 1 + 0.3 * squat - 0.18 * stretch; sy = 1 - 0.3 * squat + 0.28 * stretch
        grow = 1 + 0.18 * window(f, 10, 21, 2)                                        # nearer the camera while it is out
        spin = math.radians(track(f, [(0, 0), (11, 0), (14, 170), (18, 330), (21, 360), (36, 360)]))
        fidget = 0.04 * math.sin(f * 2.1) * window(f, 0, 6, 1.5)
        wob = 0.07 * math.sin(f * 1.6) * window(f, 24, 35, 3)
        cs, sn = math.cos(spin + fidget), math.sin(spin + fidget)
        for i, v in enumerate(brain.data.vertices):
            x, yy = rest[i * 3] - c[0], rest[i * 3 + 1] - c[1]
            x, yy = (x * sx + wob * yy * 3) * grow, yy * sy * grow
            v.co.x = c[0] + x * cs - yy * sn; v.co.y = c[1] + y + x * sn + yy * cs
        brain.data.update()
        # the cap: pops up and tips open on its right side as the brain leaves, rattles, clanks back down after it
        up = track(f, [(0, 0), (9, 0), (11, 0.26), (14, 0.34), (18, 0.3), (24, 0.3), (26, 0), (27, 0.04), (28, 0), (36, 0)])
        tip = math.radians(track(f, [(0, 0), (9, 0), (11, -24), (14, -32), (19, -26), (24, -28), (26, 0), (27, 4), (28, 0), (36, 0)]))
        land = window(f, 25.5, 28.5, 0.8)                                             # the jar squashes when the cap lands
        ct, st = math.cos(tip), math.sin(tip)
        sq = lambda x, yy: (x * (1 + 0.06 * land), floor + (yy - floor) * (1 - 0.07 * land))
        for i, v in enumerate(jar.data.vertices):                                     # the jar: everything below the cut
            x, yy = jrest[i * 3], jrest[i * 3 + 1]
            v.co.x, v.co.y = sq(x, min(yy, seam))
        jar.data.update()
        for i, v in enumerate(capo.data.vertices):                                    # the cap: rigid, hinged on its right
            x, yy = crest[i * 3], max(crest[i * 3 + 1], seam)
            hx, hy = sq(*hinge)
            bx, by = sq(x, yy); dx, dy = bx - hx, by - hy
            v.co.x = hx + dx * ct - dy * st; v.co.y = hy + dx * st + dy * ct + up
        capo.data.update()
        rattle = window(f, 25.5, 28, 0.6)
        S['subject'].location = capo.location = (0.02 * rattle * (1 if f % 2 else -1), 0, 0.0)
        capo.location.z = 0.02
        rise = []
        for x, phase, r in seeds:                                                     # bubbles; a burst on the splash
            u = (f / 24 + phase) % 1; burst = 1 + 1.6 * window(f, 22, 28, 1) + 0.6 * window(f, 5, 9, 1)
            rise.append((P(x + 7 * math.sin(u * 9 + x), 0)[0], P(0, 205 - 95 * u)[1], r * math.sin(math.pi * u) ** 0.5 * burst))
        for k in range(8):                                                            # splash drops out of the top
            u = (f - 22.5 - k * 0.3) / 9
            if 0 < u < 1:
                a = (k / 7 - 0.5) * 2.2 + math.pi / 2
                rise.append((math.cos(a) * 0.45 * u, seam + 0.05 + math.sin(a) * 0.55 * u - 0.9 * u * u, 0.035 * math.sin(math.pi * u) ** 0.4))
        bubbles.set(rise)
        lines = []
        if 2 <= f <= 9 and f % 2 == 0:                                                # the electrodes charge it up
            lines += jag(P(96, 22), P(160, 22), rng, 0.07, 6, fork=0.3)
        if window(f, 9.5, 12, 0.5) > 0.3:                                             # and spit as it goes
            for k in range(3):
                a0 = rng.uniform(0.4, 2.7); p0 = (c[0], c[1] + y, 0.04)
                lines += jag(p0, (p0[0] + math.cos(a0) * 0.45, p0[1] + math.sin(a0) * 0.45, 0.04), rng, 0.09, 5)
        bolts.set(lines)
        shoot('h1', f)


def mummy_s():
    """The golden mask WAKES: its eyes ignite with a push toward us, one ear twitches then the other, it looks left and
    right (3D yaw), the pendant gem on its collar swings, a thin ring of sand circles it; it goes still again."""
    S = stage('s', 's', grid=True); sub = S['subject']; rest = list(sub['rest'])
    eyes = []
    for ex in (100, 156):
        bpy.ops.mesh.primitive_uv_sphere_add(segments=16, ring_count=8, location=P(ex, 120, 0.06)); e = bpy.context.object
        e.data.materials.append(glow('maskeye', (0.55, 0.95, 1.0), 5, 0.85)); e.parent = S['holder']; eyes.append((e, P(ex, 120)))
    sand = Ribbon(S['holder'], toon('sandstream', (1.0, 0.86, 0.5), (0.85, 0.62, 0.3), 0.7), 0.05, 0.05)
    ears = [(P(84, 88), P(52, 18), -1), (P(172, 88), P(204, 18), 1)]                 # (base, tip, side)
    pivot = P(128, 186); gem_c = P(128, 214)
    for f in range(FRAMES):
        _move(S, f, -1)
        wake = window(f, 4, 33, 2.5)
        push = track(f, [(0, 0), (4, 0), (6, -0.02), (8, 0.1), (12, 0.06), (30, 0.05), (34, 0), (36, 0)])
        yaw = math.radians(track(f, [(0, 0), (14, 0), (17, -32), (20, -27), (23, 30), (26, 25), (29, -4), (32, 0), (36, 0)]))
        twL = math.radians(track(f, [(0, 0), (9, 0), (10, 24), (11, -10), (12, 14), (13, 0), (22, 0), (23, 18), (24, -7), (25, 0), (36, 0)]))
        twR = math.radians(track(f, [(0, 0), (12, 0), (13, -24), (14, 10), (15, -14), (16, 0), (22, 0), (23, -18), (24, 7), (25, 0), (36, 0)]))
        swing = math.radians(track(f, [(0, 0), (8, 0), (11, 24), (15, -20), (19, 15), (23, -18), (27, 10), (31, -4), (34, 1), (36, 0)]))
        cyw, syw = math.cos(yaw), math.sin(yaw)
        for i, v in enumerate(sub.data.vertices):
            x, y = rest[i * 3], rest[i * 3 + 1]
            edge = smooth((0.86 - max(abs(x), abs(y))) / 0.12)                       # the tile frame stays put
            nx, ny = x, y
            for base, tipp, side in ears:                                             # each ear turns about its base
                ax, ay = tipp[0] - base[0], tipp[1] - base[1]; L = math.hypot(ax, ay)
                u = ((x - base[0]) * ax + (y - base[1]) * ay) / (L * L); d = abs((x - base[0]) * ay - (y - base[1]) * ax) / L
                w = smooth(u / 0.25) * smooth((0.2 + 0.1 * (1 - u) - d) / 0.08) * edge
                a = (twL if side < 0 else twR) * w
                if w > 0:
                    dx, dy = x - base[0], y - base[1]
                    nx += dx * math.cos(a) - dy * math.sin(a) - dx; ny += dx * math.sin(a) + dy * math.cos(a) - dy
            g = smooth((0.12 - math.hypot(x - gem_c[0], (y - gem_c[1]) * 0.8)) / 0.06) * edge   # the pendant swings
            if g > 0:
                dx, dy = nx - pivot[0], ny - pivot[1]; a = swing * g
                nx, ny = pivot[0] + dx * math.cos(a) - dy * math.sin(a), pivot[1] + dx * math.sin(a) + dy * math.cos(a)
            r2 = x * x + y * y; bulge = 0.3 * max(0.0, 1 - r2)                        # the face is a dome: depth for the yaw
            mx = (nx * cyw + bulge * syw) * (1 + 0.15 * nx * syw); my = ny * (1 + 0.15 * nx * syw)
            k = edge * smooth((0.75 - math.hypot(x, y * 0.9)) / 0.3)                  # only the mask turns, not the corners
            v.co.x = nx + (mx - nx) * k + x * push * edge; v.co.y = ny + (my - ny) * k + y * push * edge
        sub.data.update()
        brightness(sub, 1 + 0.18 * window(f, 6, 10, 1))                               # the gold flares as it wakes
        for e, (ex, ey, _) in eyes:
            on = smooth((f - 5) / 2) * (1 - smooth((f - 31) / 2)) * (0.85 + 0.15 * math.sin(f * 1.3))
            e.location = (ex * cyw + 0.25 * syw, ey, 0.06); e.scale = (0.075 * on * cyw + 0.001, 0.035 * on + 0.001, 0.01); e.hide_render = on < 0.05
        pts = []
        if wake > 0.03:
            for i in range(60):
                u = i / 59; a = u * math.tau * 1.6 + f * 0.32; r = 0.78 + 0.12 * u
                pts.append((math.cos(a) * r, math.sin(a) * r * 0.32 - 0.25 + (u - 0.5) * 0.4, 0.05 + math.sin(a) * 0.3, a * 0.3, (1 - u) * wake * 0.8))
        sand.set([pts] if pts else [])
        shoot('s', f)


MUMMY_ACTS['s'] = mummy_s


# ───────────────────────── round 5 (2026-11-15): Mummy h1 / w and Fang w
#   Mummy h1  the lid swung edge-on and the tile was a black hole for half the act
#   Mummy w   the cat's head rocked but the body sat still; the bandage strips read as thin lines
#   Fang w    a static card with a face swap; the bats did all the work

def mummy_h1():
    """The sarcophagus: two knocks from inside rattle it, the lid cracks open part way (it stays a lid, never a
    black hole), green eyes blink in the gap, a bandaged arm waves "hello" out of it, it pulls back and the lid slams
    in a puff of sand."""
    S = stage('h1', 'h1_subject')
    inside = art('inside', find(SRC, 'h1_subject'), -0.09, tint=(0.2, 0.13, 0.08)); inside.parent = S['holder']; inside.scale = (0.93, 0.95, 1)
    hx = P(62, 0)[0]
    hinge = bpy.data.objects.new('hinge', None); bpy.context.scene.collection.objects.link(hinge); hinge.parent = S['holder']; hinge.location = (hx, 0, 0.04)
    S['subject'].parent = hinge; S['subject'].location = (-hx, 0, 0)
    eyes = []
    for ex in (100, 128):
        bpy.ops.mesh.primitive_uv_sphere_add(segments=16, ring_count=8, location=P(ex, 96, -0.06)); e = bpy.context.object
        e.data.materials.append(glow('eye', (0.5, 1.0, 0.45), 6)); e.parent = S['holder']; eyes.append(e)
    arm = Ribbon(S['holder'], toon('linen_arm', LINEN, LINEN_SHADE, 0.3), 0.11, -0.02)
    dust = Balls(S['tile'], toon('sand', SAND, SAND_SHADE, 0.2), 0.08, 0.6)
    for f in range(FRAMES):
        _move(S, f, 1)
        knock = window(f, 1, 4, 0.6) + window(f, 5, 8, 0.6)
        S['holder'].location.x += 0.035 * knock * (1 if f % 2 else -1)
        S['holder'].location.y += 0.03 * knock * (f % 2)
        # cracks open to ~50 deg (foreshortened, still clearly the lid), a nudge wider for the wave, slams, bounces
        a = track(f, [(0, 0), (9, 0), (10, -3), (13, 46), (15, 40), (18, 52), (24, 50), (27, 0), (29, 7), (31, 0), (33, 2), (36, 0)])
        hinge.rotation_euler = (0, math.radians(-a), 0)
        lit = smooth((f - 12) / 2) * (1 - smooth((f - 26) / 1.2))
        blink = 0.15 if f in (14, 15) else 1
        for e in eyes:
            e.scale = (0.045, max(0.001, 0.03 * blink * lit), 0.01); e.hide_render = lit < 0.05
        # the arm: out of the gap at the lid's free edge, three waves, back in before the slam
        out = window(f, 15, 25, 1.5)
        pts = []
        if out > 0.03:
            root = P(150, 120)
            wave = math.sin((f - 15) * 1.15) * 0.5
            for i in range(14):
                u = i / 13; ang = 0.35 + wave * u * u
                pts.append((root[0] + 0.7 * out * u * math.cos(ang), root[1] + 0.7 * out * u * math.sin(ang), 0.02, math.pi / 2, 1 - 0.25 * u))
        arm.set([pts] if pts else [])
        if f < 26: sand_puff(dust, f, 10, (0.2, 0.3), 8, 1.3, 0.5, 0.13, 9)
        else: sand_puff(dust, f, 27, (0, -0.85), 9, 1.2, 0.35, 0.13, 4)
        shoot('h1', f)


def mummy_w():
    """The mummy cat LAUGHS with its whole body: a wind-up, then it throws its head back, the body bounces on every
    laugh, the ears flick, and two loose bandage ends flap up off its shoulders; it wipes down to the drawn pose."""
    S = stage('w', 'w', grid=True); sub = S['subject']; rest = list(sub['rest'])
    strips = Ribbon(S['holder'], toon('linen', LINEN, LINEN_SHADE, 0.3), 0.07, 0.04)
    neck = P(128, 150); floor = P(0, 236)[1]
    ears = [(P(84, 70), -1), (P(172, 70), 1)]
    for f in range(FRAMES):
        _move(S, f, 1)
        back = math.radians(track(f, [(0, 0), (4, 6), (9, -22), (13, 16), (17, -14), (21, 12), (25, -6), (30, 2), (34, 0), (36, 0)]))
        beat = max(0.0, math.sin((f - 6) * 1.4)) * window(f, 6, 29, 2)                 # each laugh: a hop
        hop = 0.06 * beat - 0.03 * window(f, 2, 6, 1)
        sq = 1 - 0.06 * window(f, 2, 6, 1) + 0.05 * beat
        flick = math.radians(18 * math.sin(f * 2.3) * window(f, 8, 26, 2))
        c, s = math.cos(back), math.sin(back)
        for i, v in enumerate(sub.data.vertices):
            x, y = rest[i * 3], rest[i * 3 + 1]
            edge = smooth((0.8 - max(abs(x), abs(y))) / 0.16)
            head = smooth((y - neck[1] + 0.05) / 0.25) * edge
            nx, ny = x, floor + (y - floor) * sq + hop                                 # the whole cat bounces
            dx, dy = nx - neck[0], ny - neck[1]
            hx, hy = neck[0] + dx * c - dy * s, neck[1] + dx * s + dy * c
            nx, ny = nx + (hx - nx) * head, ny + (hy - ny) * head
            for base, side in ears:                                                    # the ears flick against the laugh
                w = smooth((0.2 - math.hypot(x - base[0], y - base[1] - 0.12)) / 0.1) * edge
                if w > 0:
                    a = flick * side * w; ex, ey = nx - base[0], ny - base[1]
                    nx, ny = base[0] + ex * math.cos(a) - ey * math.sin(a), base[1] + ex * math.sin(a) + ey * math.cos(a)
            v.co.x = x + (nx - x) * edge; v.co.y = y + (ny - y) * edge
        sub.data.update()
        paths = []; out = window(f, 7, 30, 3)
        if out > 0.02:
            for side in (-1, 1):                                                       # loose ends flap up off the shoulders
                root = P(128 + side * 62, 168); pts = []
                for i in range(16):
                    u = i / 15
                    pts.append((root[0] + side * u * 0.45 * out, root[1] + hop + u * 0.35 * out + 0.12 * math.sin(u * 5 - f * 1.1 + side) * u * out,
                                0.03, math.pi / 2 + 0.4 * math.sin(u * 3 - f * 0.6), 1 - 0.35 * u))
                paths.append(pts)
        strips.set(paths)
        shoot('w', f)


def fang_w():
    """The Count LAUGHS and SPREADS HIS CAPE: he leans in, flings the cape wide (the collar and shoulders sweep up and
    out), throws his head back laughing, and a flock of bats bursts out from under the cape; the cape folds back."""
    S = stage('w', 'w', grid=True); sub = S['subject']; rest = list(sub['rest'])
    laugh = art('laugh', find(PARTS, 'w_laugh'), 0.01, grid=True); laugh.parent = S['holder']
    flock = [bat(S['tile'], 0.3 + 0.03 * k, 0.4 + 0.08 * (k % 3)) for k in range(7)]
    rng = random.Random(4); paths = [((1 if k % 2 else -1) * rng.uniform(0.55, 1.1), rng.uniform(0.5, 1.3), k * 0.7) for k in range(len(flock))]   # alternate sides, staggered
    neck = P(128, 120); floor = P(0, 256)[1]
    for f in range(FRAMES):
        _move(S, f, 1)
        spread = track(f, [(0, 0), (5, -0.15), (9, 1.1), (12, 0.95), (24, 1.0), (30, 0.2), (34, 0), (36, 0)])
        back = math.radians(track(f, [(0, 0), (5, 4), (10, -12), (14, -6), (18, -13), (22, -7), (26, -10), (31, 0), (36, 0)]))
        shake = 0.02 * math.sin(f * 2.6) * window(f, 10, 28, 2)
        sq = 1 - 0.05 * window(f, 3, 7, 1) + 0.04 * window(f, 8, 12, 1)
        c, s = math.cos(back), math.sin(back)
        for o in (sub, laugh):
            r = rest if o is sub else laugh['rest']
            for i, v in enumerate(o.data.vertices):
                x, y = r[i * 3], r[i * 3 + 1]
                nx, ny = x, floor + (y - floor) * sq
                cape = smooth((abs(x) - 0.1) / 0.45) * smooth((neck[1] - y) / 0.35)       # outer, below the collar
                nx += math.copysign(0.32, x) * cape * spread
                ny += 0.18 * cape * spread * smooth((abs(x) - 0.25) / 0.3)
                head = smooth((y - neck[1] + 0.02) / 0.2)
                dx, dy = nx - neck[0], ny - neck[1]
                hx, hy = neck[0] + dx * c - dy * s + shake, neck[1] + dx * s + dy * c
                v.co.x = nx + (hx - nx) * head; v.co.y = ny + (hy - ny) * head
            o.data.update()
        opacity(laugh, smooth((f - 7) / 2) * (1 - smooth((f - 29) / 2)))
        for (root, hl, hr, body), (dx, dy, ph) in zip(flock, paths):
            u = smooth((f - 9 - ph) / 15)
            root.location = (dx * 0.25 + dx * 1.4 * u, -0.35 + dy * 1.6 * u + 0.1 * math.sin(u * 8 + ph), 0.3)
            show(root, 0.01 < u < 0.99)
            flap(hl, hr, f + ph * 3, 1.6)
        shoot('w', f)


MUMMY_ACTS['h1'] = mummy_h1; MUMMY_ACTS['w'] = mummy_w
FANG_ACTS['w'] = fang_w
