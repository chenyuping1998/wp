"""Symbol win OVERLAYS for Go Bananeon and Go Banalchemy, rendered in Blender (run headless):

    E:/Blender/blender.exe -b --factory-startup --python tools/blender-fx/render_overlay_fx.py -- <game> <out dir> [name ...]

These two games already have tuned mesh win acts (the boombox pumps, the visor flips, the tongs clap...). This adds
what a mesh cannot: real geometry that the act produces, timed to the act's own beats and drawn over it, add-blended.
36 frames at 24 fps (the 1.5 s win), framing 1.25 cells like the Blender acts (SymbolFlipWin's numbers), positions on
the art's 256 px grid. Emission on black; pack_overlay_fx.py adds the glow.

neon     h1 sound-wave arcs out of both speakers on every beat, equaliser bars on the display
         h2 motion streaks through the flight, a neon light running round the visor as it snaps shut
         h3 the paint mist sprayed out of the nozzle while it is pressed
         h4 a neon line flashing under the sole on each landing, with skid streaks
         w  neon notes floating up off the head on each headbang
alchemy  h1 the flame flaring and bubbles rising through the green liquid
         h2 violet rays shooting out of the cluster on the charge
         h3 an arc jumping between the claws each time they clap shut
         h4 the potions fizzing out of the bottle necks
         w  green vapour puffing off the goggles
         s  a golden light running round the rim
"""
import bpy, math, sys, os, random

args = sys.argv[sys.argv.index('--') + 1:]
GAME, OUT, ONLY = args[0], args[1], set(args[2:])
FRAMES, SIZE, VIEW = 36, 192, 1.25
TAU = math.tau
scene = bpy.context.scene


def lin(c): return tuple(v ** 2.2 for v in c)
def P(x, y, z=0.1): return (x / 128 - 1, 1 - y / 128, z)
def smooth(u): u = max(0.0, min(1.0, u)); return u * u * (3 - 2 * u)
def env(t, a, b, rise=60, fall=None):
    fall = fall or (b - a) * 0.6
    return smooth((t - a) / rise) * smooth((b - t) / fall)


def reset():
    for o in list(bpy.data.objects): bpy.data.objects.remove(o, do_unlink=True)
    scene.render.engine = 'BLENDER_EEVEE'; scene.render.film_transparent = False
    scene.render.image_settings.file_format = 'PNG'; scene.render.image_settings.color_mode = 'RGB'
    scene.view_settings.view_transform = 'Standard'
    try: scene.eevee.taa_render_samples = 24
    except Exception: pass
    scene.world = bpy.data.worlds.new('w'); scene.world.use_nodes = True
    scene.world.node_tree.nodes['Background'].inputs[0].default_value = (0, 0, 0, 1)
    d = bpy.data.cameras.new('cam'); d.type = 'ORTHO'; d.ortho_scale = 2 * VIEW
    c = bpy.data.objects.new('cam', d); scene.collection.objects.link(c); scene.camera = c; c.location = (0, 0, 10)
    scene.render.resolution_x = scene.render.resolution_y = SIZE; scene.render.resolution_percentage = 100


MATS = {}
def mat(color, strength):
    key = (tuple(round(v, 3) for v in color), round(strength, 2))
    if key in MATS: return MATS[key]
    m = bpy.data.materials.new('e'); m.use_nodes = True; nt = m.node_tree; nt.nodes.clear()
    o = nt.nodes.new('ShaderNodeOutputMaterial'); e = nt.nodes.new('ShaderNodeEmission')
    e.inputs['Color'].default_value = (*lin(color), 1); e.inputs['Strength'].default_value = strength
    nt.links.new(e.outputs[0], o.inputs['Surface']); MATS[key] = m; return m


OBJS = []
def line(pts, radius, color, strength, taper=True):
    """pts on the 256 grid"""
    if strength <= 0.01 or len(pts) < 2: return
    cu = bpy.data.curves.new('l', 'CURVE'); cu.dimensions = '3D'; cu.bevel_depth = radius; cu.bevel_resolution = 2
    sp = cu.splines.new('POLY'); sp.points.add(len(pts) - 1)
    for i, (x, y) in enumerate(pts):
        sp.points[i].co = (*P(x, y), 1); sp.points[i].radius = max(0.05, math.sin(math.pi * i / (len(pts) - 1))) ** 0.7 if taper else 1
    o = bpy.data.objects.new('l', cu); scene.collection.objects.link(o); o.data.materials.append(mat(color, strength)); OBJS.append(o)


def ball(x, y, r, color, strength):
    if strength <= 0.01 or r <= 0: return
    bpy.ops.mesh.primitive_uv_sphere_add(segments=12, ring_count=6, radius=r / 128, location=P(x, y)); o = bpy.context.object
    o.data.materials.append(mat(color, strength)); OBJS.append(o)


def rect(x0, y0, x1, y1, color, strength):
    if strength <= 0.01: return
    a, b = P(x0, y0), P(x1, y1)
    bpy.ops.mesh.primitive_plane_add(size=1, location=((a[0] + b[0]) / 2, (a[1] + b[1]) / 2, 0.1)); o = bpy.context.object
    o.scale = (abs(b[0] - a[0]), abs(b[1] - a[1]), 1); o.data.materials.append(mat(color, strength)); OBJS.append(o)


def jag(a, b, rnd, amp=0.12, depth=5):
    pts = [a, b]
    for _ in range(depth):
        nxt = [pts[0]]
        for p, q in zip(pts, pts[1:]):
            mx, my = (p[0] + q[0]) / 2, (p[1] + q[1]) / 2; L = math.hypot(q[0] - p[0], q[1] - p[1]) or 1
            off = rnd.gauss(0, 1) * L * amp; nxt += [(mx - (q[1] - p[1]) / L * off, my + (q[0] - p[0]) / L * off), q]
        pts = nxt
    return pts


def run(name, draw):
    reset()
    for f in range(FRAMES + 1):
        t = f / 24 * 1000
        draw(t, random.Random(f * 13 + hash(name) % 97))
        scene.render.filepath = os.path.join(OUT, f'{name}_{f:02d}.png'); bpy.ops.render.render(write_still=True)
        for o in OBJS: bpy.data.objects.remove(o, do_unlink=True)
        OBJS.clear()


CYAN, PINK, LIME, VIOLET, GOLD, EMERALD, ORANGE, ICE = (0.35, 0.92, 1), (1, 0.3, 0.85), (0.72, 1, 0.2), (0.75, 0.45, 1), (1, 0.82, 0.4), (0.35, 1, 0.55), (1, 0.62, 0.25), (0.75, 0.9, 1)


# ───────────────────────── Go Bananeon
def neon_h1(t, rnd):
    for beat in (260, 600, 860, 1120):
        age = t - beat
        if not 0 <= age <= 340: continue
        for side, cx, col in ((-1, 61, CYAN), (1, 187, PINK)):
            for k in range(3):
                a = age - k * 70
                if a < 0: continue
                r = 46 + a * 0.22; fade = (1 - a / 340) ** 1.4
                arc = [(cx + side * r * math.cos(th), 163 + r * math.sin(th)) for th in [math.radians(-55 + 110 * i / 15) for i in range(16)]]
                line(arc, 0.012, col, 3.2 * fade)
    # the display's equaliser: seven bars bouncing to the music
    for i in range(7):
        h = 3 + 9 * abs(math.sin(t / 90 + i * 1.3)) * env(t, 200, 1300, 100, 200)
        rect(100 + i * 8, 102 - h, 105 + i * 8, 102, CYAN if i % 2 else PINK, 2.2)


def neon_h2(t, rnd):
    k = env(t, 260, 620, 60, 120)
    for i in range(5):                                        # streaks trailing behind the flying helmet
        y = 70 + i * 26; L = 40 + 20 * math.sin(i * 2.1)
        line([(14 - 6 * i % 3, y), (14 + L, y)], 0.007, ICE, 2.4 * k)
    a = (t - 600) / 300                                       # the visor snaps shut: light runs round its edge
    if 0 <= a <= 1:
        poly = [(20, 56), (166, 46), (186, 116), (130, 134), (30, 104), (20, 56)]
        pts = []
        for p, q in zip(poly, poly[1:]):
            for j in range(10): pts.append((p[0] + (q[0] - p[0]) * j / 10, p[1] + (q[1] - p[1]) * j / 10))
        n = len(pts); head = int(a * n * 1.2); seg = pts[max(0, head - 14):min(n, head)]
        line(seg, 0.012, CYAN, 3.4 * (1 - a * 0.6), taper=True)


def neon_h3(t, rnd):
    k = env(t, 580, 1250, 40, 260)
    if k <= 0: return
    r2 = random.Random(7)
    for i in range(46):                                       # paint droplets puffed out of the nozzle in a cone
        born = 580 + r2.random() * 560; age = t - born
        if not 0 <= age <= 420: continue
        ang = math.radians(-18 + r2.gauss(0, 14)); sp = 0.25 + 0.2 * r2.random()
        d = age * sp
        x, y = 128 + 10 + d * math.cos(ang), 28 + d * math.sin(ang) - 0.0002 * age * age * -60
        ball(min(250, x), max(6, y), (2.2 + age * 0.012) * (0.7 + 0.6 * r2.random()), LIME, 2.4 * (1 - age / 420) * k)


def neon_h4(t, rnd):
    for land, amp in ((600, 1.0), (1120, 0.7)):
        a = t - land
        if not 0 <= a <= 320: continue
        u = a / 320; fade = (1 - u) ** 1.3
        half = 50 + 90 * smooth(u)
        line([(128 - half, 214), (128 + half, 214)], 0.018, CYAN, 6 * fade * amp)
        line([(128 - half * 0.8, 224), (128 + half * 0.8, 224)], 0.011, PINK, 4.5 * fade * amp)
        for side in (-1, 1):                                  # skid streaks flung out from the heel and toe
            x0 = 128 + side * (60 + 60 * u)
            line([(x0, 208), (x0 + side * 34, 202)], 0.01, ICE, 4.5 * fade * amp)


def note(x, y, s, col, strength):
    line([(x + 4 * s, y), (x + 4 * s, y - 16 * s)], 0.0055, col, strength, taper=False)
    line([(x + 4 * s, y - 16 * s), (x + 11 * s, y - 11 * s)], 0.0055, col, strength, taper=False)
    ball(x, y, 4 * s, col, strength)


def neon_w(t, rnd):
    for i, beat in enumerate((260, 520, 780, 1040)):
        a = t - beat
        if not 0 <= a <= 520: continue
        u = a / 520; side = -1 if i % 2 else 1
        x = 138 + side * (40 + 40 * u) + 6 * math.sin(u * 7); y = 70 - 70 * u
        note(x, y, 1.7 + 0.4 * u, PINK if i % 2 else CYAN, 5 * (1 - u) ** 1.2 * smooth(u * 6))


# ───────────────────────── Go Banalchemy (tiles: the plate fills the cell)
def alc_h1(t, rnd):
    k = env(t, 200, 1400, 80, 400)
    flare = 1 + 1.4 * math.exp(-((t - 260) / 90) ** 2) + 0.6 * math.exp(-((t - 900) / 90) ** 2)
    ball(128, 128, 9 * flare, EMERALD, 1.6 * k)
    r2 = random.Random(3)
    for i in range(18):                                       # bubbles rising through the glass
        born = 150 + r2.random() * 1100; age = t - born
        if not 0 <= age <= 600: continue
        x = 108 + 40 * r2.random() + 3 * math.sin(age / 60 + i); y = 176 - age * 0.11
        if y < 102: continue
        ball(x, y, 2 + 2 * r2.random(), (0.7, 1, 0.75), 1.8 * k * (1 - age / 600))


def alc_h2(t, rnd):
    for beat, amp in ((250, 1.0), (900, 0.7)):
        a = t - beat
        if not 0 <= a <= 460: continue
        u = a / 460; fade = smooth(u * 5) * (1 - u) ** 1.2
        for i in range(7):
            ang = math.radians(-90 + (i - 3) * 22)
            r0, r1 = 30, 30 + 90 * smooth(u * 1.5)
            line([(128 + r0 * math.cos(ang), 112 + r0 * math.sin(ang)), (128 + r1 * math.cos(ang), 112 + r1 * math.sin(ang))], 0.024, VIOLET, 6 * fade * amp)


def alc_h3(t, rnd):
    for clap in (380, 680):
        a = t - clap
        if not 0 <= a <= 220: continue
        fade = (1 - a / 220)
        for j in range(2):                                    # arcs across the closed claw tips
            line(jag((176, 56), (204, 84), rnd, 0.22, 4), 0.006, ICE, 3.2 * fade)
        line(jag((176, 56), (186 + rnd.uniform(-10, 10), 36), rnd, 0.3, 3), 0.004, ICE, 2.4 * fade)
    orb = 1 + 0.8 * math.exp(-((t - 380) / 80) ** 2) + 0.8 * math.exp(-((t - 680) / 80) ** 2)
    ball(66, 62, 7 * orb, (0.55, 0.85, 1), 1.4 * env(t, 200, 1100, 80, 300))


def alc_h4(t, rnd):
    k = env(t, 300, 1350, 120, 400)
    r2 = random.Random(5)
    necks = [(98, 86), (128, 80), (158, 86)]
    for i in range(44):                                       # fizz rising out of the bottle necks
        born = 300 + r2.random() * 950; age = t - born
        if not 0 <= age <= 500: continue
        nx, ny = necks[i % 3]
        x = nx + 6 * math.sin(age / 70 + i) + r2.uniform(-3, 3); y = ny - age * 0.12
        ball(x, y, 2.6 + 3 * r2.random(), (1, 0.75, 0.35), 4.5 * k * (1 - age / 500))


def alc_w(t, rnd):
    for start in (340, 900):
        a = t - start
        if not 0 <= a <= 600: continue
        u = a / 600
        for side in (-1, 1):                                  # a puff off each lens, curling up and out
            pts = [(128 + side * (34 + 30 * u * v + 8 * math.sin(v * 5 + u * 4)), 66 - 50 * u * v) for v in [i / 15 for i in range(16)]]
            line(pts, 0.022 * (1 + u), EMERALD, 1.6 * (1 - u) ** 1.3 * smooth(u * 5))


def alc_s(t, rnd):
    a = (t - 280) / 900
    if not 0 <= a <= 1: return
    head = -math.pi / 2 + a * TAU * 1.1
    arc = [(128 + 104 * math.cos(head - 1.1 * i / 15), 128 + 104 * math.sin(head - 1.1 * i / 15)) for i in range(16)]
    line(arc, 0.013, GOLD, 2.8 * math.sin(math.pi * a))


NEON = {'h1': neon_h1, 'h2': neon_h2, 'h3': neon_h3, 'h4': neon_h4, 'w': neon_w}
ALCHEMY = {'h1': alc_h1, 'h2': alc_h2, 'h3': alc_h3, 'h4': alc_h4, 'w': alc_w, 's': alc_s}
os.makedirs(OUT, exist_ok=True)
for name, fn in {'neon': NEON, 'alchemy': ALCHEMY}[GAME].items():
    if ONLY and name not in ONLY: continue
    run(name, fn)
