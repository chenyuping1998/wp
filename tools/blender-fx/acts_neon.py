"""Go Bananeon symbol acts — the club. Executed inside render_acts.py (shares its helpers: stage, base_move, art,
card, Balls, toon, glow, track, window, smooth, P, shoot, FRAMES). Everything moves ON THE BEAT: the game's mesh acts
already hit 260 / 600 / 860 / 1120 ms, i.e. frames 6 / 14 / 21 / 27 at 24 fps, and so does everything here.
Parts were cut by prep_parts.py (parts_neon.json): speaker cones, visor, painted spray mist, laces, hand, shades.
The light is neon: cyan and magenta tubes, no white sweeps, no stars."""
import math, random
import bpy

NEON_CYAN, NEON_PINK, NEON_LIME, NEON_VIOLET = (0.35, 0.92, 1.0), (1.0, 0.3, 0.85), (0.72, 1.0, 0.2), (0.7, 0.45, 1.0)
BEATS = (6, 14, 21, 27)
LETTER_TINT = {'l1': NEON_CYAN, 'l2': NEON_PINK, 'l3': (1.0, 0.8, 0.3), 'l4': (0.35, 1.0, 0.6), 'l5': NEON_VIOLET}


class Tubes:
    """Neon tubes drawn fresh each frame: a white-hot core and a coloured sheath per path (glow materials)."""
    def __init__(self, parent, z=0.15):
        self.parent, self.z, self.objs, self.mats = parent, z, [], {}

    def mat(self, color, strength, alpha):
        key = (color, round(strength, 2), round(alpha, 2))
        if key not in self.mats: self.mats[key] = glow('tube', color, strength, alpha)
        return self.mats[key]

    def clear(self):
        for o in self.objs: bpy.data.objects.remove(o, do_unlink=True)
        self.objs = []

    def add(self, pts, color, width=0.012, strength=1.0):
        if strength <= 0.02 or len(pts) < 2: return
        for k, (w, s, a, c) in enumerate(((1, 4.5, 1.0, (1, 1, 1)), (2.6, 2.4, 0.45, color), (6, 1.4, 0.12, color))):
            cu = bpy.data.curves.new('t', 'CURVE'); cu.dimensions = '3D'; cu.bevel_depth = width * w; cu.bevel_resolution = 2; cu.use_fill_caps = True
            sp = cu.splines.new('POLY'); sp.points.add(len(pts) - 1)
            for i, p in enumerate(pts): sp.points[i].co = (p[0], p[1], 0, 1)
            o = bpy.data.objects.new('t', cu); bpy.context.scene.collection.objects.link(o); o.parent = self.parent; o.location.z = self.z - k * 0.003
            cu.materials.append(self.mat(c, s * strength, a)); self.objs.append(o)


def beat_pulse(f, width=2.5):
    """1 on each beat frame, easing off over `width` frames."""
    return max(math.exp(-((f - b) / width) ** 2) if f >= b else math.exp(-((f - b) / 0.8) ** 2) for b in BEATS)


def arc_pts(cx, cy, r, a0, a1, n=18):
    return [P(cx + r * math.cos(math.radians(a0 + (a1 - a0) * i / (n - 1))), cy + r * math.sin(math.radians(a0 + (a1 - a0) * i / (n - 1)))) for i in range(n)]


def thickness(S, stem, n=5, tint=(0.12, 0.05, 0.16)):
    for k in range(1, n + 1):
        o = art(f'edge{k}', find(PARTS, stem) or find(SRC, stem), -0.012 * k, tint=tint); o.parent = S['holder']


def neon_low(name):
    """The letters: a neon sign switching on. The letter's tube stutters alight behind it, the letter pops up into a
    full turn on the beat and lands squashed, and every later beat flashes the tube."""
    S = stage(name, f'{name}_subject')
    thickness(S, f'{name}_subject', 2)
    # its other face: when it turns, the sign shows its letter from behind rather than a dark silhouette
    back = art('back', find(SRC, f'{name}_subject'), -0.03); back.parent = S['holder']; back.rotation_euler = (0, math.pi, 0)
    tube = art('tube', find(SRC, f'{name}_subject'), -0.03, tint=LETTER_TINT[name], alpha=0.0); tube.parent = S['holder']; tube.scale = (1.07, 1.07, 1)
    R = math.radians
    stutter = {2: 0.8, 3: 0.1, 4: 0.9, 5: 0.25}
    for f in range(FRAMES):
        lift = track(f, [(0, 0), (5, -0.05), (8, 0.32), (13, 0.03), (14, 0), (21, 0), (23, 0.12), (27, 0), (36, 0)])
        spin = track(f, [(0, 0), (6, 0), (13, 360), (36, 360)])
        sx = track(f, [(0, 1), (5, 1.08), (8, 0.95), (13, 1), (14, 1.16), (17, 0.95), (20, 1), (27, 1.08), (30, 1), (36, 1)])
        sy = track(f, [(0, 1), (5, 0.9), (8, 1.07), (13, 1), (14, 0.84), (17, 1.05), (20, 1), (27, 0.92), (30, 1), (36, 1)])
        k = 1 + 0.9 * lift; S['holder'].location = (0, lift, 0.1 + 0.6 * lift); S['holder'].rotation_euler = (0, R(spin), 0); S['holder'].scale = (sx * k, sy * k, 1)
        on = stutter.get(f, 1.0 if 6 <= f <= 31 else 0.0) * (0.55 + 0.45 * beat_pulse(f))
        opacity(tube, 0.85 * on); brightness(tube, 1.6 + 2.0 * beat_pulse(f))
        shoot(name, f)


def neon_h1():
    """The boombox: it bounces on every beat, both cones punch out, sound waves roll off the speakers in neon arcs
    and the display's equaliser jumps."""
    S = stage('h1', 'h1_base')
    cones = [card('spkL', 'h1_part_spk_l', S['holder'], 0.02, (58, 150))[1], card('spkR', 'h1_part_spk_r', S['holder'], 0.02, (198, 150))[1]]
    tubes = Tubes(S['holder'])
    bars = []
    for i in range(7):
        bpy.ops.mesh.primitive_plane_add(size=1); b = bpy.context.object; b.parent = S['holder']
        b.data.materials.append(glow(f'bar{i}', NEON_CYAN if i % 2 else NEON_PINK, 3.0)); bars.append(b)
    for f in range(FRAMES):
        base_move(S, f, 1, 0.65, 0.8)
        p = beat_pulse(f)
        S['holder'].scale = (S['holder'].scale[0] * (1 + 0.05 * p), S['holder'].scale[1] * (1 - 0.06 * p), 1)
        for h in cones: k = 1 + 0.16 * p; h.scale = (k, k, 1)
        tubes.clear()
        for b in BEATS:
            for j in range(3):
                age = f - b - j * 1.5
                if 0 <= age <= 8:
                    fade = (1 - age / 8) ** 1.3
                    tubes.add(arc_pts(58, 150, 50 + age * 6, 125, 235), NEON_CYAN, 0.01, fade)
                    tubes.add(arc_pts(198, 150, 50 + age * 6, -55, 55), NEON_PINK, 0.01, fade)
        for i, bar in enumerate(bars):
            h = (3 + 9 * abs(math.sin(f * 0.9 + i * 1.3))) * (0.3 + 0.7 * window(f, 4, 32, 3))
            x0, y1 = 100 + i * 8, 100
            a, c = P(x0, y1 - h), P(x0 + 5, y1)
            bar.location = ((a[0] + c[0]) / 2, (a[1] + c[1]) / 2, 0.03); bar.scale = (abs(c[0] - a[0]), abs(c[1] - a[1]), 1)
        shoot('h1', f)
    tubes.clear()


def neon_h2():
    """The helmet: it nods to the beat, the visor flips up on its hinge, two neon eyes blink inside, and the visor
    snaps shut with a light running round its edge."""
    S = stage('h2', 'h2_base')
    lining, _ = card('lining', 'h2_lining', S['holder'], 0.003)        # the dark inside of the helmet, under the visor
    eyes = []
    for x in (86, 136):
        bpy.ops.mesh.primitive_uv_sphere_add(segments=16, ring_count=8, radius=0.07); e = bpy.context.object; e.parent = S['holder']
        e.location = P(x, 100, 0.008); e.scale = (1.3, 0.55, 0.2); e.data.materials.append(glow('eye', NEON_CYAN, 4)); eyes.append(e)
    visor, hinge = card('visor', 'h2_part_visor', S['holder'], 0.03, (176, 100))
    tubes = Tubes(S['holder'], 0.06)
    outline = [(24, 72), (60, 52), (150, 46), (178, 64), (180, 104), (152, 140), (60, 142), (26, 120), (24, 72)]
    edge = []
    for p, q in zip(outline, outline[1:]):
        for j in range(8): edge.append((p[0] + (q[0] - p[0]) * j / 8, p[1] + (q[1] - p[1]) * j / 8))
    R = math.radians
    for f in range(FRAMES):
        base_move(S, f, -1, 0.78, 0.92)
        S['holder'].rotation_euler.x += R(7 * beat_pulse(f, 2))
        a = track(f, [(0, 0), (6, 0), (10, 58), (12, 52), (18, 54), (20, 0), (21, -6), (23, 0), (36, 0)])
        hinge.rotation_euler = (0, 0, R(a))
        blink = 0.15 if f in (15, 16) else 1
        for e in eyes: e.hide_render = not (9 <= f <= 19); e.scale = (1.3, 0.55 * blink, 0.2)
        tubes.clear()
        u = (f - 20) / 7
        if 0 <= u <= 1:
            head = int(u * len(edge) * 1.15); seg = edge[max(0, head - 16):min(len(edge), head)]
            tubes.add([P(x, y) for x, y in seg], NEON_CYAN, 0.011, 1 - 0.5 * u)
        if 6 <= f <= 13:
            for i in range(5):
                y = 70 + i * 26; tubes.add([P(4, y), P(4 + 36 + 12 * (i % 2), y)], (0.8, 0.9, 1), 0.006, window(f, 6, 13, 1.5))
        shoot('h2', f)
    tubes.clear()


def neon_h3():
    """The spray can: shaken hard (the ball rattling), then the nozzle pressed: the painted mist bursts out of it and
    grows, real paint drops fly and fall, and the can kicks back."""
    S = stage('h3', 'h3_base')
    mist, mh = card('mist', 'h3_part_mist', S['holder'], 0.02, (124, 30))
    drops = Balls(S['holder'], toon('paint', NEON_LIME, (0.42, 0.66, 0.08), 0.9), 0.05, 0.6)
    rng = random.Random(4)
    seeds = [(rng.uniform(-25, 20), rng.uniform(0.6, 1.1), rng.uniform(13, 26), rng.uniform(0.035, 0.06)) for _ in range(16)]
    R = math.radians
    for f in range(FRAMES):
        base_move(S, f, 1, 0.52, 0.69)
        shake = math.sin(f * 2.6) * window(f, 0, 12, 1)
        S['holder'].location.x += 0.05 * shake; S['holder'].location.y += 0.08 * shake
        S['holder'].rotation_euler.z += R(-6 * window(f, 13, 30, 2))
        grow = smooth((f - 13) / 5)
        k = (0.15 + 0.85 * grow) * (1 + 0.06 * math.sin(f * 1.4) * window(f, 14, 30, 2))
        mh.scale = (k, k, 1); mist.hide_render = f < 13
        opacity(mist, 1.0 if f < 30 else max(0, 1 - (f - 30) / 5))
        balls = []
        for ang, sp, born, r in seeds:
            age = f - born
            if 0 <= age <= 10:
                a = R(-18 + ang); d = 0.12 * sp * age
                x0, y0, _ = P(132, 24)
                balls.append((x0 + d * math.cos(a), y0 - d * math.sin(a) - 0.012 * age * age, r * (1 - age / 14)))
        drops.set(balls)
        shoot('h3', f)


def neon_h4():
    """The sneaker: the heel lifts and slams down twice like a dance step, the laces flop a beat late, and each slam
    lights the sole's neon strip and throws skid streaks."""
    S = stage('h4', 'h4_base')
    laces, lh = card('laces', 'h4_part_laces', S['holder'], 0.02, (130, 150))
    tubes = Tubes(S['tile'], 0.06)
    R = math.radians
    for f in range(FRAMES):
        lift = track(f, [(0, 0), (3, 0), (9, 14), (13, 0), (14, -2), (17, 0), (19, 10), (25, 0), (26, -1.5), (29, 0), (36, 0)])
        # rotate about the toe so the heel comes up
        S['holder'].rotation_euler = (0, 0, R(lift)); tx, ty, _ = P(230, 200)
        S['holder'].location = (tx - tx * math.cos(R(lift)) + ty * math.sin(R(lift)), ty - tx * math.sin(R(lift)) - ty * math.cos(R(lift)) + 0.0, 0.1)
        sq = math.exp(-((f - 13.5) / 1.2) ** 2) + 0.7 * math.exp(-((f - 25.5) / 1.2) ** 2)
        S['holder'].scale = (1 + 0.06 * sq, 1 - 0.08 * sq, 1)
        lh.rotation_euler = (0, 0, R(track(f, [(0, 0), (10, -6), (14, 8), (17, -3), (21, -5), (26, 6), (29, -2), (33, 0), (36, 0)])))
        tubes.clear()
        for land, amp in ((13, 1), (25, 0.75)):
            age = f - land
            if 0 <= age <= 7:
                u = age / 7; fade = (1 - u) ** 1.3 * amp; half = 50 + 90 * smooth(u)
                tubes.add([P(128 - half, 214), P(128 + half, 214)], NEON_CYAN, 0.012, fade)
                for side in (-1, 1):
                    x0 = 128 + side * (64 + 60 * u); tubes.add([P(x0, 208), P(x0 + side * 30, 203)], NEON_PINK, 0.007, fade)
        shoot('h4', f)
    tubes.clear()


def neon_w():
    """The gorilla: rock-on hand pumping on every beat, head bobbing, the shades sliding down the nose and pushed back
    up, their slats strobing, and neon notes floating off."""
    S = stage('w', 'w_base')
    shades, sh = card('shades', 'w_part_shades', S['holder'], 0.03, (156, 64))
    strobe = art('strobe', find(PARTS, 'w_part_shades'), 0.035, tint=NEON_PINK, alpha=0.0); strobe.parent = sh; px, py, _ = P(156, 64); strobe.location = (-px, -py, 0.005)
    hand, hh = card('hand', 'w_part_hand', S['holder'], 0.025, (112, 126))
    tubes = Tubes(S['holder'], 0.08)
    R = math.radians
    for f in range(FRAMES):
        base_move(S, f, 1, 0.52, 0.69)
        p = beat_pulse(f, 2)
        S['holder'].location.y -= 0.03 * p
        hh.rotation_euler = (0, 0, R(-16 * p + 4 * math.sin(f * 0.5)))
        slide = track(f, [(0, 0), (6, 0), (8, -0.06), (17, -0.06), (19, 0.01), (21, 0), (36, 0)])
        sh.location.y = P(156, 64)[1] + slide
        opacity(strobe, 0.28 * p if 6 <= f <= 30 else 0)   # a flicker of light on the slats, not a pink slab (user 2026-11-15)
        tubes.clear()
        for i, b in enumerate(BEATS):
            age = f - b
            if 0 <= age <= 12:
                u = age / 12; side = -1 if i % 2 else 1; col = NEON_PINK if i % 2 else NEON_CYAN
                x = 150 + side * (44 + 40 * u); y = 60 - 64 * u; s = 1.6; fade = (1 - u) ** 1.2 * smooth(u * 5)
                tubes.add([P(x + 4 * s, y), P(x + 4 * s, y - 16 * s), P(x + 11 * s, y - 11 * s)], col, 0.007, fade)
                tubes.add(arc_pts(x, y, 4 * s, 0, 360, 12), col, 0.009, fade)
        shoot('w', f)
    tubes.clear()


def neon_s():
    """The bananas: the bunch sways to the beat and its circuit traces power up in two pulses."""
    S = stage('s', 's_subject')
    circ = art('circuit', find(SRC, 's_circuit'), 0.01, alpha=0.0); circ.parent = S['holder']
    R = math.radians
    for f in range(FRAMES):
        base_move(S, f, -1, 0.78, 0.92)
        # a sway on the beat, like a dancer's hips (turning the cut-out over would show its blank back)
        S['holder'].rotation_euler.z += R(track(f, [(0, 0), (6, 0), (8, 14), (11, -12), (14, 9), (17, -6), (21, 4), (24, -2), (28, 0), (36, 0)]))
        p_ = beat_pulse(f, 2); S['holder'].scale = (S['holder'].scale[0] * (1 + 0.05 * p_), S['holder'].scale[1] * (1 - 0.05 * p_), 1)
        on = max(math.exp(-((f - 16) / 2.5) ** 2), math.exp(-((f - 26) / 2.5) ** 2), 0.25 * window(f, 14, 32, 2))
        opacity(circ, on); brightness(circ, 2.5 + 2.5 * on)
        shoot('s', f)


NEON_ACTS = {'h1': neon_h1, 'h2': neon_h2, 'h3': neon_h3, 'h4': neon_h4, 'w': neon_w, 's': neon_s,
             **{n: (lambda n=n: neon_low(n)) for n in ('l1', 'l2', 'l3', 'l4', 'l5')}}
