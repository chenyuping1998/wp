"""Mummy Mayhem symbol acts. Executed inside render_acts.py (shares its helpers: stage, base_move, art, Balls, Bolts,
toon, glow, track, window, smooth, P, shoot, find, SRC, PARTS, FRAMES)."""
import math, random
import bpy
from ghost import Ghost

LINEN, LINEN_SHADE = (0.96, 0.9, 0.76), (0.7, 0.58, 0.44)
SAND, SAND_SHADE = (0.93, 0.78, 0.5), (0.7, 0.5, 0.3)


class Ribbon:
    """A flat cloth strip along a path (a bandage): an extruded curve whose tilt twists it."""
    def __init__(self, parent, material, width=0.05, z=0.0):
        self.data = bpy.data.curves.new('ribbon', 'CURVE'); self.data.dimensions = '3D'; self.data.extrude = width; self.data.twist_mode = 'MINIMUM'
        self.o = bpy.data.objects.new('ribbon', self.data); bpy.context.scene.collection.objects.link(self.o); self.o.parent = parent; self.o.location = (0, 0, z)
        self.data.materials.append(material)

    def set(self, paths):
        d = self.data
        while d.splines: d.splines.remove(d.splines[0])
        for pts in paths:
            if len(pts) < 2: continue
            sp = d.splines.new('POLY'); sp.points.add(len(pts) - 1)
            for i, p in enumerate(pts):
                sp.points[i].co = (p[0], p[1], p[2], 1); sp.points[i].tilt = p[3]; sp.points[i].radius = p[4]


def masked_grid(sub, rest, deform):
    """Move a grid card's vertices by deform(x, y) -> (dx, dy), scaled by a soft ellipse so the tile's edge stays put."""
    for i, v in enumerate(sub.data.vertices):
        x, y = rest[i * 3], rest[i * 3 + 1]
        w = smooth(1 - (x * x / 0.78 + y * y / 0.82))
        dx, dy = deform(x, y); v.co.x = x + dx * w; v.co.y = y + dy * w
    sub.data.update()


def sand_puff(balls, f, start, centre, n=6, spread=0.9, rise=0.28, size=0.11, seed=1):
    """Sand thrown sideways off the floor, rising a little and thinning away over 14 frames."""
    rng = random.Random(seed); u = (f - start) / 14; out = []
    if 0 < u < 1:
        for k in range(n):
            side = -1 if k % 2 else 1
            out.append((centre[0] + side * spread * 0.5 * u ** 0.5 * rng.uniform(0.6, 1.1) + (k - n / 2) * 0.05,
                        centre[1] + rise * u * rng.uniform(0.7, 1.2), size * math.sin(math.pi * u) ** 0.7 * rng.uniform(0.8, 1.2)))
    balls.set(out)


def edge_copies(S, name, tint, count=5):
    for k in range(1, count + 1):
        o = art(f'edge{k}', find(SRC, f'{name}_letter'), -0.012 * k, tint=tuple(c + 0.02 * k for c in tint)); o.parent = S['holder']


def mummy_low(name):
    """Shared by every low symbol: a bandage is wound round the letter; it is yanked off from its free end and flies
    away, the letter springs up and turns a full circle (stacked copies give it an edge) and lands in a puff of sand."""
    S = stage(name, f'{name}_letter')
    edge_copies(S, name, (0.1, 0.09, 0.08))
    wrap = Ribbon(S['holder'], toon('linen', LINEN, LINEN_SHADE, 0.3), 0.075, 0.05)
    sand = Balls(S['tile'], toon('sand', SAND, SAND_SHADE, 0.2), 0.08, 0.6)
    R = math.radians
    for f in range(FRAMES):
        depth = track(f, [(0, 0.1), (5, 0.03), (12, 0.6), (18, 0.1), (21, 0.06), (26, 0.22), (31, 0.1), (36, 0.1)])
        spin = track(f, [(0, 0), (5, 0), (8, -10), (12, 190), (18, 360), (36, 360)])
        sx = track(f, [(0, 1), (5, 1.1), (9, 0.92), (18, 1.0), (20, 1.13), (23, 0.96), (26, 1.0), (31, 1.02), (36, 1)])
        sy = track(f, [(0, 1), (5, 0.86), (9, 1.1), (18, 1.0), (20, 0.87), (23, 1.05), (26, 1.0), (31, 0.99), (36, 1)])
        tip = track(f, [(0, 0), (5, 3), (12, -6), (18, 5), (23, -2), (29, 1), (36, 0)])
        S['tile'].rotation_euler = (R(tip) * 0.5, R(tip) * 0.3, 0)
        S['holder'].location = (0, 0, depth); S['holder'].rotation_euler = (0, R(spin), R(tip) * 0.4); S['holder'].scale = (sx, sy, 1)
        if S['shadow']:
            away = depth - 0.1; S['shadow'].location = (0.16 * away, -0.2 * away, 0.02); k = 1 + 0.15 * away; S['shadow'].scale = (k, k, 1)
            opacity(S['shadow'], 0.5 * (1 - 0.6 * min(1, away / 0.5)))
        pull = smooth((f - 3) / 9); gone = smooth((f - 11) / 6)
        path = []
        for i in range(60):
            u = i / 59
            a = u * math.tau * 2.2; r = 0.62 + 0.05 * math.sin(u * 9)
            x, y, z = math.cos(a) * r * 0.9, -0.55 + u * 1.1, math.sin(a) * 0.12
            if u > 1 - pull:                                  # the unwound end streams up and to the side
                s_ = (u - (1 - pull)) / max(pull, 1e-3)
                x, y, z = x + s_ * 0.9 * pull, y + s_ * 0.8 * pull + 0.06 * math.sin(s_ * 8 + f), 0.1
            path.append((x + gone * 1.6, y + gone * 1.1, z, a * 0.5 + f * 0.1, 1 - 0.6 * gone))
        wrap.set([path] if gone < 0.98 else [])
        sand_puff(sand, f, 18, (0, -0.8), 6, 0.9, 0.25, 0.1, sum(map(ord, name)))
        shoot(name, f)


def mummy_h1():
    """The cat sarcophagus rocks, its lid swings open on its hinge, two eyes glow in the dark inside, and it slams."""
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
        base_move(S, f, 1, 0.35, 0.5)
        S['holder'].rotation_euler.z += math.radians(track(f, [(0, 0), (3, 4), (6, -4), (9, 2), (11, 0), (36, 0)]))
        a = track(f, [(0, 0), (10, 0), (16, 72), (24, 66), (27, 0), (29, 6), (31, 0), (36, 0)])
        hinge.rotation_euler = (0, math.radians(-a), 0)
        lit = smooth((f - 15) / 2) * (1 - smooth((f - 25) / 1.5))
        blink = 0.15 if 20 <= f <= 21 else 1
        for e in eyes:
            e.scale = (0.055, max(0.001, 0.035 * blink * lit), 0.01); e.hide_render = lit < 0.05
        S['holder'].location.x += 0.02 * window(f, 27, 29, 0.6) * (1 if f % 2 else -1)
        sand_puff(dust, f, 27, (0, -0.85), 7, 1.0, 0.3, 0.12, 4)
        shoot('h1', f)


def mummy_h2():
    """The canopic jar shudders, the cat-head lid pops off and spins, a spirit curls out of the jar, the lid lands."""
    S = stage('h2', 'h2_base')
    lid = art('lid', find(PARTS, 'h2_part_lid'), 0.03); lid.parent = S['holder']
    soul = Ghost(S['holder'], 0.2)
    mouth, lc = P(152, 120), P(150, 70)
    for f in range(FRAMES):
        base_move(S, f, -1, 0.4, 0.5)
        S['subject'].location = (0.018 * window(f, 2, 9, 1) * (1 if f % 2 else -1), 0, 0)
        up = track(f, [(0, 0), (8, 0), (9, -0.02), (14, 0.42), (19, 0.5), (24, 0.42), (28, 0.0), (30, 0.04), (32, 0.0), (36, 0)])
        spin = math.radians(track(f, [(0, 0), (9, 0), (14, 25), (19, -18), (24, 12), (28, 0), (30, -4), (32, 0), (36, 0)]))
        c, sn = math.cos(spin), math.sin(spin)
        lid.rotation_euler = (0, 0, spin)
        lid.location = (lc[0] - (lc[0] * c - lc[1] * sn), up + lc[1] - (lc[0] * sn + lc[1] * c), 0.03)
        grow = smooth((f - 10) / 8); fade = 1 - smooth((f - 24) / 5)
        # a soul rises out of the open jar, swaying, looks round, and sinks back in before the lid lands
        rise = track(f, [(0, 0), (10, 0), (16, 0.78), (22, 0.85), (26, 0.1), (36, 0)])
        pts = [(mouth[0] + 0.12 * math.sin(f * 0.45 - (1 - u) * 2.2) * u + 0.42 * rise * u ** 1.5, mouth[1] - 0.15 + rise * (0.2 + 0.55 * u), 0.14) for u in [i_ / 9 for i_ in range(10)]]
        soul.set(pts, smooth((f - 10) / 3) * (1 - smooth((f - 24) / 3)), blink=f in (19, 20))
        shoot('h2', f)


def mummy_h3():
    """The ball of yarn rolls one way and back, bouncing, and a strand unreels as it goes and whips."""
    S = stage('h3', 'h3_subject')
    c = P(145, 125)
    roller = bpy.data.objects.new('roller', None); bpy.context.scene.collection.objects.link(roller); roller.parent = S['holder']; roller.location = (c[0], c[1], 0)
    S['subject'].parent = roller; S['subject'].location = (-c[0], -c[1], 0)
    data = bpy.data.curves.new('strand', 'CURVE'); data.dimensions = '3D'; data.bevel_depth = 0.022; data.bevel_resolution = 2; data.use_fill_caps = True
    so = bpy.data.objects.new('strand', data); bpy.context.scene.collection.objects.link(so); so.parent = S['holder']; so.location = (0, 0, 0.03)
    data.materials.append(toon('yarn', (0.92, 0.24, 0.62), (0.55, 0.1, 0.42), 0.25))
    for f in range(FRAMES):
        base_move(S, f, 1, 0.3, 0.4)
        x = track(f, [(0, 0), (4, 0.05), (12, -0.34), (20, 0.24), (28, -0.06), (36, 0)])
        hop = abs(math.sin(math.pi * min(1, max(0, (f - 4) / 24)) * 3)) * 0.1 * (1 - smooth((f - 24) / 8))
        roller.location = (c[0] + x, c[1] + hop, 0); roller.rotation_euler = (0, 0, -x / 0.62)     # rolled by the distance travelled
        rim = -x / 0.62 + 0.4
        start = (c[0] + x + math.cos(rim) * 0.6, c[1] + hop + math.sin(rim) * 0.6)
        length = 0.4 + 0.9 * window(f, 6, 30, 3); live = window(f, 4, 32, 3)
        while data.splines: data.splines.remove(data.splines[0])
        sp = data.splines.new('POLY'); sp.points.add(23)
        for i in range(24):
            u = i / 23
            sp.points[i].co = (start[0] + u * length * (0.9 if x < 0 else -0.6), start[1] - u * 0.55 + 0.12 * math.sin(u * 7 - f * 0.9) * live * u, 0, 1)
            sp.points[i].radius = 1 - 0.5 * u
        so.hide_render = window(f, 5, 31, 2) < 0.05
        shoot('h3', f)


def mummy_h4():
    """The fish bone comes alive: a wave runs down its spine with the tail sweeping, it hops, and it blows bubbles."""
    S = stage('h4', 'h4_subject', grid=True); sub = S['subject']; rest = list(sub['rest'])
    bubbles = Balls(S['holder'], toon('bubble', (0.86, 0.97, 1.0), (0.5, 0.75, 0.9), 0.9, 0.8), 0.04, 0.6)
    head_x, mouth = P(40, 0)[0], P(40, 140)
    for f in range(FRAMES):
        base_move(S, f, -1, 0.45, 0.5)
        live = window(f, 2, 33, 3)
        for i, v in enumerate(sub.data.vertices):
            x, y = rest[i * 3], rest[i * 3 + 1]; along = max(0.0, (x - head_x) / (1 - head_x))
            v.co.y = y + live * 0.16 * along ** 1.5 * math.sin(along * 4.5 - f * 0.55)
            v.co.x = x - live * 0.03 * along * math.cos(along * 4.5 - f * 0.55)
        sub.data.update()
        S['holder'].location.y += track(f, [(0, 0), (12, 0), (16, 0.18), (20, 0.0), (22, 0.04), (24, 0), (36, 0)])
        S['holder'].rotation_euler.z += math.radians(track(f, [(0, 0), (12, 0), (15, 10), (19, -6), (23, 0), (36, 0)]))
        out = []
        for k in range(4):
            u = (f - 6 - k * 5) / 18
            if 0 < u < 1: out.append((mouth[0] - 0.05 + 0.05 * math.sin(u * 8 + k), mouth[1] + u * 0.9, (0.04 + 0.012 * k) * math.sin(math.pi * u) ** 0.4))
        bubbles.set(out)
        shoot('h4', f)


def mummy_w():
    """The mummy cat cackles: its head bobs, loose bandages fly out from both sides and whip back, its eye flares."""
    S = stage('w', 'w', grid=True); sub = S['subject']; rest = list(sub['rest'])
    strips = Ribbon(S['holder'], toon('linen', LINEN, LINEN_SHADE, 0.3), 0.08, 0.04)
    bpy.ops.mesh.primitive_uv_sphere_add(segments=16, ring_count=8, location=P(130, 133, 0.03)); eye = bpy.context.object
    eye.data.materials.append(glow('eyeglow', (1.0, 0.82, 0.3), 2.5, 0.55)); eye.parent = S['holder']
    cy = P(0, 120)[1]
    for f in range(FRAMES):
        base_move(S, f, 1, 0.3, 0.45)
        bob = math.sin(f * 1.05) * window(f, 4, 30, 2)
        masked_grid(sub, rest, lambda x, y: (0.025 * bob * (y - cy + 0.4), 0.05 * bob * max(0, y - cy + 0.3)))
        flare = window(f, 10, 22, 2); eye.hide_render = flare < 0.05; s_ = 0.11 + 0.06 * flare; eye.scale = (s_, s_, 0.01)
        paths = []; out = window(f, 6, 28, 3)
        if out > 0.02:
            for side in (-1, 1):
                root = P(128 + side * 60, 200); pts = []
                for i in range(22):
                    u = i / 21
                    pts.append((root[0] + side * u * 0.85 * out, root[1] + u * 0.35 * out + 0.12 * math.sin(u * 6 - f * 0.8 + side) * u * out,
                                0.02 + 0.02 * u, side * (u * 2.5 + f * 0.2), 1 - 0.4 * u))
                paths.append(pts)
        strips.set(paths)
        shoot('w', f)


def mummy_s():
    """The golden mask wakes: its eyes ignite and a stream of sand spirals round it."""
    S = stage('s', 's', grid=True); sub = S['subject']; rest = list(sub['rest'])
    eyes = []
    for ex in (112, 168):
        bpy.ops.mesh.primitive_uv_sphere_add(segments=16, ring_count=8, location=P(ex, 150, 0.03)); e = bpy.context.object
        e.data.materials.append(glow('maskeye', (0.6, 1.0, 0.7), 4, 0.8)); e.parent = S['holder']; eyes.append(e)
    sand = Ribbon(S['holder'], toon('sandstream', (1.0, 0.86, 0.5), (0.85, 0.62, 0.3), 0.7), 0.075, 0.05)
    for f in range(FRAMES):
        base_move(S, f, -1, 0.45, 0.55)
        wake = window(f, 6, 31, 3)
        masked_grid(sub, rest, lambda x, y: (0.0, 0.03 * wake * (y + 0.2)))
        for e in eyes:
            k = wake * (0.8 + 0.2 * math.sin(f * 1.3)); e.scale = (0.1 * k + 0.001, 0.05 * k + 0.001, 0.01); e.hide_render = k < 0.05
        pts = []
        if wake > 0.03:
            for i in range(70):
                u = i / 69; a = u * math.tau * 2.2 + f * 0.3; r = 0.55 + 0.35 * u
                pts.append((math.cos(a) * r, math.sin(a) * r * 0.45 + (u - 0.5) * 0.9, 0.05 + math.sin(a) * 0.3, a * 0.3, (1 - u) * wake))
        sand.set([pts] if pts else [])
        shoot('s', f)


MUMMY_ACTS = {'h1': mummy_h1, 'h2': mummy_h2, 'h3': mummy_h3, 'h4': mummy_h4, 'w': mummy_w, 's': mummy_s,
        **{n: (lambda n=n: mummy_low(n)) for n in ('l1', 'l2', 'l3', 'l4', 'l5')}}


# ───────────────────────── idle acts: what a settled symbol does between spins
# 24 frames (1 s at 24 fps); frame 0 and frame 23 are the still tile, so the board can cut to them and back
# without a jump. Small on purpose: one beat of life, then the tile is still for a long while again (the game
# plays one of these at a time, on one tile). No base_move: the subject does not leave its tile.
IDLE_FRAMES = 24


def idle_shoot(name, f): shoot(f'{name}_idle', f)


def idle_h1():
    """The lid creaks open a crack on its hinge, an eerie green light spills out of the gap, and it eases shut."""
    S = stage('h1', 'h1_subject')
    inside = art('inside', find(SRC, 'h1_subject'), -0.09, tint=(0.07, 0.05, 0.04)); inside.parent = S['holder']; inside.scale = (0.93, 0.95, 1)
    light = art('light', find(SRC, 'h1_subject'), -0.085, alpha=0.0, tint=(0.45, 1.0, 0.5)); light.parent = S['holder']; light.scale = (1.04, 1.03, 1)   # a rim of it shows round the lid
    hx = P(62, 0)[0]
    hinge = bpy.data.objects.new('hinge', None); bpy.context.scene.collection.objects.link(hinge); hinge.parent = S['holder']; hinge.location = (hx, 0, 0.04)
    S['subject'].parent = hinge; S['subject'].location = (-hx, 0, 0)
    for f in range(IDLE_FRAMES):
        a = track(f, [(0, 0), (3, 0), (8, 40), (15, 37), (20, 0), (21, 2), (23, 0)])
        hinge.rotation_euler = (0, math.radians(-a), 0)
        lit = smooth((f - 5) / 3) * (1 - smooth((f - 17) / 2.5))
        opacity(light, 0.7 * lit * (0.9 + 0.1 * math.sin(f * 1.7)))
        S['holder'].rotation_euler.z = math.radians(track(f, [(0, 0), (19, 0), (20, 1.2), (22, -0.5), (23, 0)]))
        idle_shoot('h1', f)


def idle_h2():
    """The cat-head lid rattles on the jar twice, as if something inside pushed it, and a breath of spirit escapes."""
    S = stage('h2', 'h2_base')
    lid = art('lid', find(PARTS, 'h2_part_lid'), 0.03); lid.parent = S['holder']
    lc = P(150, 70)
    wisp = Balls(S['holder'], toon('wisp', (0.86, 1.0, 0.92), (0.55, 0.85, 0.8), 0.3, 0.55), 0.01)
    for f in range(IDLE_FRAMES):
        up = track(f, [(0, 0), (3, 0), (5, 0.07), (7, 0), (9, 0.035), (11, 0), (23, 0)])
        spin = math.radians(track(f, [(0, 0), (3, 0), (5, 6), (7, -3), (9, 3), (11, 0), (23, 0)]))
        c, sn = math.cos(spin), math.sin(spin)
        lid.rotation_euler = (0, 0, spin)
        lid.location = (lc[0] - (lc[0] * c - lc[1] * sn), up + lc[1] - (lc[0] * sn + lc[1] * c), 0.03)
        S['subject'].location = (0.008 * window(f, 3, 11, 1) * (1 if f % 2 else -1), 0, 0)
        u = (f - 5) / 14; out = []
        if 0 < u < 1:
            for k in range(3): out.append((P(118 + 30 * k, 112)[0] + 0.05 * math.sin(u * 6 + k), P(0, 112)[1] + 0.35 * u, 0.06 * math.sin(math.pi * u) ** 0.8))
        wisp.set(out)
        idle_shoot('h2', f)


def idle_h3():
    """The ball of yarn rocks a little one way and back, and its loose strand flicks."""
    S = stage('h3', 'h3_subject')
    c = P(145, 125)
    roller = bpy.data.objects.new('roller', None); bpy.context.scene.collection.objects.link(roller); roller.parent = S['holder']; roller.location = (c[0], c[1], 0)
    S['subject'].parent = roller; S['subject'].location = (-c[0], -c[1], 0)
    data = bpy.data.curves.new('strand', 'CURVE'); data.dimensions = '3D'; data.bevel_depth = 0.02; data.bevel_resolution = 2; data.use_fill_caps = True
    so = bpy.data.objects.new('strand', data); bpy.context.scene.collection.objects.link(so); so.parent = S['holder']; so.location = (0, 0, 0.03)
    data.materials.append(toon('yarn', (0.92, 0.24, 0.62), (0.55, 0.1, 0.42), 0.25))
    for f in range(IDLE_FRAMES):
        x = track(f, [(0, 0), (2, 0), (8, -0.09), (14, 0.05), (19, -0.015), (23, 0)])
        roller.location = (c[0] + x, c[1], 0); roller.rotation_euler = (0, 0, -x / 0.62)
        rim = -x / 0.62 + 0.4
        start = (c[0] + x + math.cos(rim) * 0.6, c[1] + math.sin(rim) * 0.6)
        live = window(f, 3, 21, 3)
        while data.splines: data.splines.remove(data.splines[0])
        sp = data.splines.new('POLY'); sp.points.add(15)
        for i in range(16):
            u = i / 15
            sp.points[i].co = (start[0] - u * 0.3, start[1] - u * 0.3 + 0.08 * math.sin(u * 6 - f * 0.8) * live * u, 0, 1)
            sp.points[i].radius = 1 - 0.5 * u
        so.hide_render = live < 0.05
        idle_shoot('h3', f)


def idle_h4():
    """The fish bone gives one lazy sweep of its tail and lets out a single bubble."""
    S = stage('h4', 'h4_subject', grid=True); sub = S['subject']; rest = list(sub['rest'])
    bubbles = Balls(S['holder'], toon('bubble', (0.86, 0.97, 1.0), (0.5, 0.75, 0.9), 0.9, 0.8), 0.04, 0.6)
    head_x, mouth = P(40, 0)[0], P(40, 140)
    for f in range(IDLE_FRAMES):
        live = window(f, 1, 22, 4)
        for i, v in enumerate(sub.data.vertices):
            x, y = rest[i * 3], rest[i * 3 + 1]; along = max(0.0, (x - head_x) / (1 - head_x))
            v.co.y = y + live * 0.08 * along ** 1.6 * math.sin(along * 4 - f * 0.5)
        sub.data.update()
        u = (f - 6) / 16
        bubbles.set([(mouth[0] - 0.05 + 0.04 * math.sin(u * 7), mouth[1] + u * 0.7, 0.045 * math.sin(math.pi * u) ** 0.4)] if 0 < u < 1 else [])
        idle_shoot('h4', f)


def idle_w():
    """The mummy cat's eye glints, its head tips, and one loose bandage end lifts and drops."""
    S = stage('w', 'w', grid=True); sub = S['subject']; rest = list(sub['rest'])
    strips = Ribbon(S['holder'], toon('linen', LINEN, LINEN_SHADE, 0.3), 0.07, 0.04)
    bpy.ops.mesh.primitive_uv_sphere_add(segments=16, ring_count=8, location=P(88, 98, 0.03)); eye = bpy.context.object   # the open amber eye
    eye.data.materials.append(glow('eyeglow', (1.0, 0.86, 0.4), 2.0, 0.45)); eye.parent = S['holder']
    cy = P(0, 120)[1]
    for f in range(IDLE_FRAMES):
        tilt = track(f, [(0, 0), (3, 0), (9, 1), (15, 0.8), (21, 0), (23, 0)])
        masked_grid(sub, rest, lambda x, y: (0.03 * tilt * (y - cy + 0.4), 0.0))
        flare = window(f, 7, 15, 2); eye.hide_render = flare < 0.05; s_ = 0.04 + 0.03 * flare; eye.scale = (s_, s_, 0.01)
        out = window(f, 4, 20, 4); paths = []
        if out > 0.02:
            root = P(188, 200); pts = []
            for i in range(16):
                u = i / 15
                pts.append((root[0] + u * 0.35 * out, root[1] + u * 0.12 * out + 0.07 * math.sin(u * 5 - f * 0.7) * u * out, 0.02 + 0.02 * u, u * 2 + f * 0.15, 1 - 0.4 * u))
            paths.append(pts)
        strips.set(paths)
        idle_shoot('w', f)


def idle_s():
    """The golden mask's eyes kindle and fade, and a thin ribbon of sand circles it once."""
    S = stage('s', 's', grid=True)
    eyes = []
    for ex in (112, 168):
        bpy.ops.mesh.primitive_uv_sphere_add(segments=16, ring_count=8, location=P(ex, 150, 0.03)); e = bpy.context.object
        e.data.materials.append(glow('maskeye', (0.6, 1.0, 0.7), 3.5, 0.7)); e.parent = S['holder']; eyes.append(e)
    sand = Ribbon(S['holder'], toon('sandstream', (1.0, 0.86, 0.5), (0.85, 0.62, 0.3), 0.7), 0.05, 0.05)
    for f in range(IDLE_FRAMES):
        wake = window(f, 3, 20, 4)
        for e in eyes:
            e.scale = (0.08 * wake + 0.001, 0.04 * wake + 0.001, 0.01); e.hide_render = wake < 0.05
        head = smooth((f - 3) / 15); tail = smooth((f - 7) / 15)
        pts = []
        if head - tail > 0.01:
            for i in range(40):
                u = tail + (head - tail) * i / 39; a = u * math.tau + 1.2; r = 0.72
                pts.append((math.cos(a) * r, math.sin(a) * r * 0.42 - 0.1, 0.05 + math.sin(a) * 0.3, a * 0.3, 0.8 * math.sin(math.pi * i / 39)))
        sand.set([pts] if pts else [])
        idle_shoot('s', f)


MUMMY_IDLE = {'h1': idle_h1, 'h2': idle_h2, 'h3': idle_h3, 'h4': idle_h4, 'w': idle_w, 's': idle_s}
