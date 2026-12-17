"""Anticipation and big-win effects in each game's theme, rendered in Blender (run headless):

    E:/Blender/blender.exe -b --factory-startup --python tools/blender-fx/render_feature_fx.py -- <job> <work dir> <game>

game: volt (electric arcs), mummy (sand streams), fang (blood mist). Output is luminance on black; pack_feature_fx.py
tints, glows and packs it.
  tease   24 looping frames for one reel column. 1 unit = 1 cell; the frame is 1.5 cells wide, 5.4 tall (the
          5-row column and a little above and below). Volt: arcs climbing both rails, now and then one jumping across.
          Mummy: sand streams spiralling up round the column. Fang: mist curling up it.
  bigwin  24 looping frames, square, radius 1 = the effect's reach. Volt: bolts bursting outward from behind the
          plaque. Mummy: a sand vortex turning round it. Fang: a slower crimson swirl.
"""
import bpy, math, sys, random, os

args = sys.argv[sys.argv.index('--') + 1:]
JOB, WORK, GAME = args[0], args[1], args[2]
STYLE = 'bolt' if GAME == 'volt' else 'ribbon'   # neon: smooth tubes and beams; alchemy: emerald vapour
OUT = f'{WORK}/{GAME}/feature'; os.makedirs(OUT, exist_ok=True)
TAU = math.tau
scene = bpy.context.scene


def reset():
    for o in list(bpy.data.objects): bpy.data.objects.remove(o, do_unlink=True)
    scene.render.engine = 'BLENDER_EEVEE'; scene.render.film_transparent = False
    scene.render.image_settings.file_format = 'PNG'; scene.render.image_settings.color_mode = 'RGB'
    scene.view_settings.view_transform = 'Standard'
    try: scene.eevee.taa_render_samples = 32
    except Exception: pass
    scene.world = bpy.data.worlds.new('w'); scene.world.use_nodes = True
    scene.world.node_tree.nodes['Background'].inputs[0].default_value = (0, 0, 0, 1)


def camera(center, scale):
    d = bpy.data.cameras.new('cam'); d.type = 'ORTHO'; d.ortho_scale = scale
    c = bpy.data.objects.new('cam', d); scene.collection.objects.link(c); scene.camera = c; c.location = (center[0], center[1], 10)


def shoot(path, w, h):
    scene.render.resolution_x = w; scene.render.resolution_y = h; scene.render.resolution_percentage = 100
    scene.render.filepath = path; bpy.ops.render.render(write_still=True)


def emission(name, strength):
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; nt.nodes.clear()
    out = nt.nodes.new('ShaderNodeOutputMaterial'); e = nt.nodes.new('ShaderNodeEmission')
    e.inputs['Strength'].default_value = strength; nt.links.new(e.outputs[0], out.inputs['Surface']); return m


def curve(name, pts, radius, strength, taper='bolt'):
    cu = bpy.data.curves.new(name, 'CURVE'); cu.dimensions = '3D'; cu.bevel_depth = radius; cu.bevel_resolution = 3
    sp = cu.splines.new('POLY'); sp.points.add(len(pts) - 1)
    for i, (x, y) in enumerate(pts):
        t = i / (len(pts) - 1)
        sp.points[i].co = (x, y, 0.1, 1)
        sp.points[i].radius = 1.0 if taper == 'flat' else (0.55 + 0.45 * math.sin(math.pi * t)) if taper == 'bolt' else max(0.05, math.sin(math.pi * t)) ** 0.9
    o = bpy.data.objects.new(name, cu); scene.collection.objects.link(o); o.data.materials.append(emission(name, strength)); return o


def jag(a, b, rnd, rough, depth=6):
    pts = [a, b]
    for _ in range(depth):
        nxt = [pts[0]]
        for p, q in zip(pts, pts[1:]):
            mx, my = (p[0] + q[0]) / 2, (p[1] + q[1]) / 2; L = math.hypot(q[0] - p[0], q[1] - p[1]) or 1
            off = rnd.gauss(0, 1) * L * rough; nxt += [(mx - (q[1] - p[1]) / L * off, my + (q[0] - p[0]) / L * off), q]
        pts = nxt
    return pts


def clear(objs):
    for o in objs: bpy.data.objects.remove(o, do_unlink=True)


# ───────────────────────── tease: one reel column
def tease():
    reset(); camera((0, 0), 5.4)                  # 5.4 tall (the larger side) x 1.5 wide
    for f in range(24):
        objs = []; rnd = random.Random(f * 31 + 7)
        if STYLE == 'bolt':
            for side in (-1, 1):
                for k in range(2):
                    # a pulse climbing the rail: its head rises bottom to top over the loop, two per rail
                    u = ((f / 24) + k * 0.5 + (0.25 if side > 0 else 0)) % 1
                    y0 = -2.6 + 5.2 * u; y1 = y0 + 1.1
                    a, b = (side * 0.5, max(-2.6, y0)), (side * 0.5, min(2.6, y1))
                    if b[1] - a[1] < 0.2: continue
                    pts = jag(a, b, rnd, 0.06, 5)
                    pts = [(side * 0.5 + (x - side * 0.5) * 0.6, y) for x, y in pts]       # hug the rail
                    objs.append(curve(f'r{side}{k}', pts, 0.018, 26))
                    if rnd.random() < 0.6:
                        m = pts[len(pts) // 2]
                        objs.append(curve(f'f{side}{k}', jag(m, (m[0] - side * 0.16, m[1] + 0.12), rnd, 0.3, 3), 0.01, 18))
            if f % 6 in (2, 3):                            # now and then an arc jumps across the column
                y = -2 + 4 * rnd.random()
                objs.append(curve('x', jag((-0.5, y), (0.5, y + rnd.uniform(-0.3, 0.3)), rnd, 0.2, 5), 0.014, 22))
        elif GAME == 'neon':
            # neon tubes running up both rails: a smooth bright pulse per rail, a second fainter one behind it
            for side in (-1, 1):
                for k in range(2):
                    u = ((f / 24) + k * 0.5 + (0.25 if side > 0 else 0)) % 1
                    y0 = -2.9 + 5.8 * u
                    pts = [(side * (0.5 + 0.025 * math.sin(i * 0.5 + f)), y0 - 1.3 + 1.3 * i / 31) for i in range(32)]
                    pts = [(x, y) for x, y in pts if -2.7 < y < 2.7]
                    if len(pts) > 3: objs.append(curve(f'n{side}{k}', pts, 0.026, 3.6, 'ribbon'))
            if f % 8 in (3, 4):                         # a tube of light flicking across the column
                y = -2 + 4 * ((f * 37) % 11) / 11
                objs.append(curve('x', [(-0.5 + i / 23, y + 0.05 * math.sin(i * 0.6)) for i in range(24)], 0.016, 3, 'ribbon'))
        else:
            n = 3 if GAME in ('mummy', 'alchemy') else 2
            for k in range(n):
                u = ((f / 24) + k / n) % 1
                env = math.sin(math.pi * u) ** 1.2
                # a stream spiralling up round the column (mummy: tight, quick; fang: wide, lazy curls)
                turns = 1.1 if GAME == 'mummy' else 0.95 if GAME == 'alchemy' else 0.8
                y_base = -2.9 + 5.8 * u
                pts, depth = [], []
                for i in range(64):
                    t = i / 63
                    y = y_base - 1.6 + 1.6 * t
                    th = TAU * turns * t + k * 2.1 + u * 3
                    rad = 0.55 if GAME == 'mummy' else 0.5 + 0.12 * math.sin(t * 7 + k)
                    # a slight tilt (the ellipse of the turn) and depth: the half passing behind the column is dimmer
                    pts.append((rad * math.sin(th), y + 0.16 * math.cos(th))); depth.append(0.5 + 0.5 * math.cos(th))
                # drawn in short overlapping pieces so each can carry its own depth brightness
                for c in range(0, 60, 6):
                    seg = pts[c:c + 8]; d = sum(depth[c:c + 8]) / len(depth[c:c + 8])
                    fade = math.sin(math.pi * (c + 4) / 64)
                    objs.append(curve(f's{k}_{c}', seg, (0.022 if GAME == 'mummy' else 0.05 if GAME == 'alchemy' else 0.04) * (0.7 + 0.3 * d), 3.2 * env * fade * (0.2 + 0.8 * d), 'flat'))
        shoot(f'{OUT}/tease_{f:02d}.png', 135, 486)
        clear(objs)


# ───────────────────────── big win: behind the plaque
def bigwin():
    reset(); camera((0, 0), 2.2)
    for f in range(24):
        objs = []; rnd = random.Random(f * 17 + 5)
        if STYLE == 'bolt':
            for k in range(7):
                a = (k / 7) * TAU + rnd.uniform(-0.3, 0.3)
                r0, r1 = 0.32, 0.75 + 0.25 * rnd.random()
                p0, p1 = (r0 * math.cos(a), r0 * math.sin(a)), (r1 * math.cos(a + rnd.uniform(-0.25, 0.25)), r1 * math.sin(a + rnd.uniform(-0.25, 0.25)))
                if rnd.random() < 0.25: continue
                pts = jag(p0, p1, rnd, 0.16, 6)
                objs.append(curve(f'b{k}', pts, 0.008, 24 * (0.6 + 0.4 * rnd.random())))
                for j in range(2):
                    m = pts[rnd.randrange(len(pts) // 3, len(pts) - 2)]; aa = math.atan2(m[1], m[0]) + rnd.uniform(-0.8, 0.8)
                    objs.append(curve(f'f{k}{j}', jag(m, (m[0] + 0.18 * math.cos(aa), m[1] + 0.18 * math.sin(aa)), rnd, 0.3, 3), 0.004, 16))
        elif GAME == 'neon':
            # beams sweeping round behind the plaque, like a club's lights: long soft rays, slowly turning
            for k in range(8):
                a = k / 8 * TAU + (f / 24) * TAU / 8
                pts = [((0.3 + 0.75 * i / 19) * math.cos(a), (0.3 + 0.75 * i / 19) * math.sin(a)) for i in range(20)]
                objs.append(curve(f'r{k}', pts, 0.03 * (0.8 + 0.2 * math.sin(k)), 3.2 * (0.6 + 0.4 * math.sin(f / 24 * TAU * 2 + k)), 'ribbon'))
        else:
            n = 6 if GAME in ('mummy', 'alchemy') else 4
            spin = (f / 24) * TAU / (3 if GAME == 'mummy' else 6)
            for k in range(n):
                a0 = k / n * TAU + spin
                pts = []
                for i in range(60):
                    t = i / 59
                    r = 0.35 + 0.6 * t                                   # a spiral arm reaching outward
                    th = a0 + t * (2.4 if GAME in ('mummy', 'alchemy') else 1.6)
                    pts.append((r * math.cos(th), r * math.sin(th)))
                objs.append(curve(f'a{k}', pts, 0.02 if GAME == 'mummy' else 0.03 if GAME == 'alchemy' else 0.035, 14, 'ribbon'))
                objs.append(curve(f'c{k}', [(x * 1.06, y * 1.06) for x, y in pts[6:]], 0.008, 8, 'ribbon'))
        shoot(f'{OUT}/bigwin_{f:02d}.png', 320, 320)
        clear(objs)


# ───────────────────────── rain over a whole background (neon street): 16 x 9 units = the 1920 x 1080 plate
def rain():
    """Rain in two depths, falling on a slant: far drops short and thin, near ones longer and brighter, falling twice
    as fast. Each drop falls exactly one (far) or two (near) screen heights over the 24 frames, so the loop closes."""
    reset(); camera((8, 4.5), 16)
    rnd = random.Random(21)
    # the board covers the middle of the plate, so the drops fall on the two sides only (x 0-5.6 and 10.4-16)
    drops = [dict(x=(rnd.uniform(-0.6, 5.6) if i % 2 else rnd.uniform(10.4, 16.6)), y=rnd.uniform(0, 9), near=(i % 3 == 0)) for i in range(170)]
    for f in range(24):
        objs = []
        for i, d in enumerate(drops):
            k = 2 if d['near'] else 1
            y = (d['y'] - 9 * k * f / 24) % 9.6 - 0.3
            L = 0.55 if d['near'] else 0.26
            x = d['x'] - 0.12 * ((9 * k * f / 24) % 9.6)   # drift with the slant, reset with the fall
            objs.append(curve(f'd{i}', [(x, y), (x + L * 0.12, y + L)], 0.011 if d['near'] else 0.006, 2.2 if d['near'] else 1.1, 'ribbon'))
        shoot(f'{OUT}/rain_{f:02d}.png', 480, 270)
        clear(objs)


{'tease': tease, 'bigwin': bigwin, 'rain': rain}[JOB]()
