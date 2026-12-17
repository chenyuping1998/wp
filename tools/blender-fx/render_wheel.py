"""Level Up roulette passes for Volt Monster, rendered in Blender from the wheel's own art (run headless):

    E:/Blender/blender.exe -b --factory-startup --python tools/blender-fx/render_wheel.py -- <job> <work dir> <wheel art dir>

World units: the disc's radius R = 1 (the ring is 1.175). Screen up is +Y; the camera looks down -Z.
Jobs
  relight  The disc lit by a lamp riding over it with the needle: the disc's own painting as a bump on a neutral
           surface, so the gold dividers and the panel edges catch the light as it passes. The disc repeats every
           twelfth of a turn, so 12 frames across one segment cover every angle (the game rotates them by whole
           segments). Luminance on black.
  arcs     Electric arcs crawling along the copper coil between two clamps: one quadrant (the game uses it four
           times, rotated and out of phase), 24 flickering frames. Emission curves on black.
  strike   A discharge from the coil to the middle of the winning wedge, 16 frames, drawn for the wedge at the top
           (the game rotates it to the result).
  flip     The disc as a coin with thickness, flipping over to show the next level's face: 18 frames for each of
           1->2, 2->3, 3->4. Perspective, so the near edge grows as it comes up. RGBA.
"""
import bpy, math, sys, random

args = sys.argv[sys.argv.index('--') + 1:]
JOB, WORK, ART = args[0], args[1], args[2]
GAME = args[3] if len(args) > 3 else 'volt'
# Per game: the effect style ('bolt' = jagged electric arcs, 'ribbon' = smooth streams: sand for the mummy, blood
# mist for the count), the art file names, and where the ring's band is (in disc radii, measured from the art's
# opaque band). Other games write under <work>/<game>/.
GAMES = {
    'volt': dict(style='bolt', disc='disc_lv{}.webp', arch='arch_base.webp', band=(0.8, 0.93)),
    'mummy': dict(style='ribbon', disc='disc_lv{}.webp', arch='arch_base.webp', band=(0.86, 1.0)),
    'fang': dict(style='ribbon', disc='moon_disc_{}.png', arch='bat_arch.png', band=(1.0, 1.07)),
}
CFG = GAMES[GAME]; STYLE = CFG['style']
if GAME != 'volt': WORK = f'{WORK}/{GAME}'
TAU = math.tau
scene = bpy.context.scene


def reset(transparent=False):
    for o in list(bpy.data.objects): bpy.data.objects.remove(o, do_unlink=True)
    scene.render.engine = 'BLENDER_EEVEE'; scene.render.film_transparent = transparent
    scene.render.image_settings.file_format = 'PNG'; scene.render.image_settings.color_mode = 'RGBA' if transparent else 'RGB'
    scene.view_settings.view_transform = 'Standard'
    try: scene.eevee.taa_render_samples = 48
    except Exception: pass
    scene.world = bpy.data.worlds.new('w'); scene.world.use_nodes = True
    scene.world.node_tree.nodes['Background'].inputs[0].default_value = (0, 0, 0, 1)


def camera(center, scale, ortho=True):
    d = bpy.data.cameras.new('cam'); d.type = 'ORTHO' if ortho else 'PERSP'; d.ortho_scale = scale
    c = bpy.data.objects.new('cam', d); scene.collection.objects.link(c); scene.camera = c
    c.location = (center[0], center[1], 10); return c, d


def shoot(path, w, h):
    scene.render.resolution_x = w; scene.render.resolution_y = h; scene.render.resolution_percentage = 100
    scene.render.filepath = path; bpy.ops.render.render(write_still=True)


def mat(name, build):
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; nt.nodes.clear()
    build(nt, nt.nodes.new('ShaderNodeOutputMaterial')); return m


def emission(color, strength):
    def b(nt, out):
        e = nt.nodes.new('ShaderNodeEmission'); e.inputs['Color'].default_value = (*color, 1); e.inputs['Strength'].default_value = strength
        nt.links.new(e.outputs[0], out.inputs['Surface'])
    return b


def curve(name, pts, radius, strength, color=(0.8, 0.95, 1)):
    cu = bpy.data.curves.new(name, 'CURVE'); cu.dimensions = '3D'; cu.bevel_depth = radius; cu.bevel_resolution = 2
    sp = cu.splines.new('POLY'); sp.points.add(len(pts) - 1)
    for i, (x, y) in enumerate(pts):
        t = i / (len(pts) - 1); sp.points[i].co = (x, y, 0.1, 1); sp.points[i].radius = 0.55 + 0.45 * math.sin(math.pi * t)
    o = bpy.data.objects.new(name, cu); scene.collection.objects.link(o)
    o.data.materials.append(mat(name, emission(color, strength))); return o


def jag(a, b, rnd, rough, depth=6):
    pts = [a, b]
    for _ in range(depth):
        nxt = [pts[0]]
        for p, q in zip(pts, pts[1:]):
            mx, my = (p[0] + q[0]) / 2, (p[1] + q[1]) / 2; L = math.hypot(q[0] - p[0], q[1] - p[1]) or 1
            off = rnd.gauss(0, 1) * L * rough; nxt += [(mx - (q[1] - p[1]) / L * off, my + (q[0] - p[0]) / L * off), q]
        pts = nxt
    return pts


def relight():
    reset()
    camera((0, 0), 2.0)
    img = bpy.data.images.load(f"{ART}/{CFG['disc'].format(1)}")

    def build(nt, out):
        tc = nt.nodes.new('ShaderNodeTexCoord'); tex = nt.nodes.new('ShaderNodeTexImage'); tex.image = img
        nt.links.new(tc.outputs['UV'], tex.inputs['Vector'])
        bw = nt.nodes.new('ShaderNodeRGBToBW'); nt.links.new(tex.outputs['Color'], bw.inputs[0])
        bump = nt.nodes.new('ShaderNodeBump'); bump.inputs['Strength'].default_value = 1.0; bump.inputs['Distance'].default_value = 0.02
        nt.links.new(bw.outputs[0], bump.inputs['Height'])
        g = nt.nodes.new('ShaderNodeBsdfPrincipled'); g.inputs['Base Color'].default_value = (0.7, 0.7, 0.7, 1); g.inputs['Roughness'].default_value = 0.32
        nt.links.new(bump.outputs[0], g.inputs['Normal'])
        # only the disc, not the transparent corners of its square
        mix = nt.nodes.new('ShaderNodeMixShader'); tr = nt.nodes.new('ShaderNodeBsdfTransparent')
        nt.links.new(tex.outputs['Alpha'], mix.inputs['Fac']); nt.links.new(tr.outputs[0], mix.inputs[1]); nt.links.new(g.outputs[0], mix.inputs[2])
        nt.links.new(mix.outputs[0], out.inputs['Surface'])
    bpy.ops.mesh.primitive_plane_add(size=2); pl = bpy.context.object; pl.data.materials.append(mat('disc', build))
    d = bpy.data.lights.new('lamp', 'POINT'); d.shadow_soft_size = 0.12; d.energy = 60; d.color = (0.85, 1, 0.98)
    lamp = bpy.data.objects.new('lamp', d); scene.collection.objects.link(lamp)
    SEG = TAU / 12
    for f in range(12):
        a = f / 12 * SEG                                   # clockwise from straight up
        lamp.location = (math.sin(a) * 0.55, math.cos(a) * 0.55, 0.32)
        shoot(f'{WORK}/wheel/relight_{f:02d}.png', 384, 384)


def arcs():
    reset()
    camera((0.6, 0.6), 1.2)                                  # the upper-right quadrant: centre at the bottom-left corner
    rnd = random.Random(4)
    for f in range(24):
        objs = []
        # two or three arcs crawl along the coil (radius 0.79-0.93 of R), between the clamps at 0 and 90 degrees
        for k in range(3):
            if (f + k * 5) % 11 in (9, 10) and k == 2: continue                # the third arc only sometimes
            centre = (12 + (f * 2.4 + k * 26) % 66) * math.pi / 180            # slides along the quadrant
            span = (14 + 10 * rnd.random()) * math.pi / 180
            r0, r1 = 0.8 + 0.1 * rnd.random(), 0.8 + 0.1 * rnd.random()
            a0, a1 = centre - span / 2, centre + span / 2
            p, q = (r0 * math.sin(a0), r0 * math.cos(a0)), (r1 * math.sin(a1), r1 * math.cos(a1))
            pts = jag(p, q, rnd, 0.22, 5)
            # pull the line onto the ring: a straight chord would cut across the coil
            pts = [(x * (0.86 / max(0.5, math.hypot(x, y))) ** 0.5, y * (0.86 / max(0.5, math.hypot(x, y))) ** 0.5) for x, y in pts]
            objs.append(curve(f'a{k}', pts, 0.0065, 26 * (0.7 + 0.3 * rnd.random())))
            if rnd.random() < 0.6:                                             # a short fork off it
                m = pts[len(pts) // 2]; ang = math.atan2(m[1], m[0]) + rnd.choice((-1, 1)) * 0.5
                objs.append(curve(f'b{k}', jag(m, (m[0] + 0.07 * math.cos(ang), m[1] + 0.07 * math.sin(ang)), rnd, 0.3, 3), 0.004, 18))
        shoot(f'{WORK}/wheel/arcs_{f:02d}.png', 300, 300)
        for o in objs: bpy.data.objects.remove(o, do_unlink=True)


def strike():
    reset()
    camera((0, 0.45), 0.9)                                   # x -0.45..0.45, y 0..0.9
    rnd = random.Random(9)
    main = jag((0.02, 0.8), (0.0, 0.42), rnd, 0.18, 6)
    k = [0.4, 1.0, 0.75, 0.95, 0.55, 0.85, 0.4, 0.6, 0.3, 0.2, 0.12, 0.06, 0.03, 0, 0, 0]
    grow = [0.45, 1] + [1] * 14
    for f in range(16):
        objs = []
        if k[f] > 0:
            r2 = random.Random(f * 13)
            pts = [(x + r2.gauss(0, 0.004), y) for x, y in main]
            n = max(2, int(len(pts) * grow[f])); pts = pts[:n]
            objs.append(curve('m', pts, 0.008, 30 * k[f]))
            for b in range(2):
                i = r2.randrange(len(pts) // 4, len(pts) - 1); m = pts[i]; side = r2.choice((-1, 1))
                objs.append(curve(f'f{b}', jag(m, (m[0] + side * 0.08, m[1] - 0.06), r2, 0.3, 3), 0.004, 20 * k[f]))
        shoot(f'{WORK}/wheel/strike_{f:02d}.png', 200, 200)
        for o in objs: bpy.data.objects.remove(o, do_unlink=True)


def flip():
    reset(transparent=True)
    cam, cd = camera((0, 0), 2.4, ortho=False); cd.sensor_fit = 'HORIZONTAL'; cd.sensor_width = 36
    cam.location = (0, 0, 9); cd.lens = 36 * 9 / 2.4                          # 2.4 units across at the disc plane
    key = bpy.data.lights.new('key', 'AREA'); key.size = 3; key.energy = 500; ko = bpy.data.objects.new('key', key)
    scene.collection.objects.link(ko); ko.location = (-2.5, 3, 5); ko.rotation_euler = (math.radians(-30), math.radians(-25), 0)
    for lv in (1, 2, 3):
        for o in [o for o in scene.objects if o.type == 'MESH']: bpy.data.objects.remove(o, do_unlink=True)
        bpy.ops.mesh.primitive_cylinder_add(vertices=128, radius=1, depth=0.07); coin = bpy.context.object
        front, back = bpy.data.images.load(f"{ART}/{CFG['disc'].format(lv)}"), bpy.data.images.load(f"{ART}/{CFG['disc'].format(lv + 1)}")

        def face(img, flipv):
            def b(nt, out):
                tc = nt.nodes.new('ShaderNodeTexCoord'); mp = nt.nodes.new('ShaderNodeMapping')
                nt.links.new(tc.outputs['Object'], mp.inputs['Vector'])
                # object x,y in -1..1 -> uv 0..1; the back face reads upright once the coin has turned over the x axis
                mp.inputs['Scale'].default_value = (0.5, -0.5 if flipv else 0.5, 1); mp.inputs['Location'].default_value = (0.5, 0.5, 0)
                tex = nt.nodes.new('ShaderNodeTexImage'); tex.image = img; tex.extension = 'CLIP'; nt.links.new(mp.outputs['Vector'], tex.inputs['Vector'])
                g = nt.nodes.new('ShaderNodeBsdfPrincipled'); nt.links.new(tex.outputs['Color'], g.inputs['Base Color'])
                g.inputs['Roughness'].default_value = 0.35
                nt.links.new(tex.outputs['Color'], g.inputs['Emission Color']); g.inputs['Emission Strength'].default_value = 0.75
                nt.links.new(g.outputs[0], out.inputs['Surface'])
            return b

        def rim(nt, out):
            g = nt.nodes.new('ShaderNodeBsdfPrincipled'); g.inputs['Base Color'].default_value = (0.75, 0.42, 0.22, 1)
            g.inputs['Metallic'].default_value = 1; g.inputs['Roughness'].default_value = 0.3; nt.links.new(g.outputs[0], out.inputs['Surface'])
        me = coin.data
        for m in (mat('top', face(front, False)), mat('bottom', face(back, True)), mat('rim', rim)): me.materials.append(m)
        for poly in me.polygons:
            poly.material_index = 0 if poly.normal.z > 0.9 else 1 if poly.normal.z < -0.9 else 2
        N = 18
        for f in range(N):
            u = f / (N - 1)
            e = u * u * (3 - 2 * u)
            over = math.sin(min(1, u * 1.15) * math.pi) * 0.0                 # no overshoot: the old face must not come back
            coin.rotation_euler = (math.pi * min(1, e * 1.04), 0, 0)
            coin.location = (0, 0, 0.55 * math.sin(math.pi * u))               # lifts toward the camera mid-turn
            shoot(f'{WORK}/wheel/flip{lv}_{f:02d}.png', 480, 480)


# ───────────────────────── the free-spins arch wheel (arch_base.webp, 1600 x 860, centre at its bottom middle)
# 0.01 world units per art px, the arch's centre at the origin. The value channel runs from r 5.89 to 7.22
# (SCARAB_LAYOUT inner .318 / outer .390 of the board width; the art's R_OUT is 7.407).
ARCH_IN, ARCH_OUT, ARCH_MID = 5.89, 7.22, 6.55


def arch_relight():
    """The arch relit by a lamp travelling along its channel: the painting as albedo, a bump from its own shading,
    24 lamp positions from the left foot (frame 0) over the top (frame 12) to the right foot (frame 23)."""
    reset()
    camera((0, 4.3), 16.0)
    img = bpy.data.images.load(f"{ART}/{CFG['arch']}")

    def build(nt, out):
        tc = nt.nodes.new('ShaderNodeTexCoord'); tex = nt.nodes.new('ShaderNodeTexImage'); tex.image = img
        nt.links.new(tc.outputs['UV'], tex.inputs['Vector'])
        gam = nt.nodes.new('ShaderNodeGamma'); gam.inputs[1].default_value = 0.6; nt.links.new(tex.outputs['Color'], gam.inputs[0])
        bw = nt.nodes.new('ShaderNodeRGBToBW'); nt.links.new(tex.outputs['Color'], bw.inputs[0])
        bump = nt.nodes.new('ShaderNodeBump'); bump.inputs['Strength'].default_value = 1.0; bump.inputs['Distance'].default_value = 0.05
        nt.links.new(bw.outputs[0], bump.inputs['Height'])
        g = nt.nodes.new('ShaderNodeBsdfPrincipled'); nt.links.new(gam.outputs[0], g.inputs['Base Color']); g.inputs['Roughness'].default_value = 0.35
        nt.links.new(bump.outputs[0], g.inputs['Normal'])
        mix = nt.nodes.new('ShaderNodeMixShader'); tr = nt.nodes.new('ShaderNodeBsdfTransparent')
        nt.links.new(tex.outputs['Alpha'], mix.inputs['Fac']); nt.links.new(tr.outputs[0], mix.inputs[1]); nt.links.new(g.outputs[0], mix.inputs[2])
        nt.links.new(mix.outputs[0], out.inputs['Surface'])
    bpy.ops.mesh.primitive_plane_add(size=1); pl = bpy.context.object; pl.scale = (16, 8.6, 1); pl.location = (0, 4.3, 0)
    pl.data.materials.append(mat('arch', build))
    d = bpy.data.lights.new('lamp', 'POINT'); d.shadow_soft_size = 0.4; d.energy = 900; d.color = (0.82, 1, 0.96)
    lamp = bpy.data.objects.new('lamp', d); scene.collection.objects.link(lamp)
    for f in range(24):
        a = math.pi * (1 - f / 23)                                # left foot -> top -> right foot
        lamp.location = (math.cos(a) * ARCH_MID, math.sin(a) * ARCH_MID, 1.3)
        shoot(f'{WORK}/arch/relight_{f:02d}.png', 400, 215)


def arch_arcs():
    """Arcs crawling along the value channel, in one 45 degree sector centred on the top (the game uses it four
    times, rotated about the arch's centre and out of phase). 24 flickering frames. The arcs stay clear of the
    sector's edges so the copies meet without a seam."""
    reset()
    camera((0, 6.27), 5.52)                                   # x -2.76..2.76, y 4.68..7.86 (552 x 318 px region; 5.52 wide)
    rnd = random.Random(12)
    half = math.radians(22.5)
    for f in range(24):
        objs = []
        for k in range(2):
            centre = math.pi / 2 + (-0.6 + ((f * 0.045 + k * 0.55) % 1.2)) * half   # slides across the sector
            span = math.radians(9 + 6 * rnd.random())
            a0, a1 = max(math.pi / 2 - half * 0.85, centre - span / 2), min(math.pi / 2 + half * 0.85, centre + span / 2)
            if a1 - a0 < math.radians(4): continue
            r0, r1 = ARCH_IN + 0.25 + 1.0 * rnd.random(), ARCH_IN + 0.25 + 1.0 * rnd.random()
            pts = jag((r0 * math.cos(a0), r0 * math.sin(a0)), (r1 * math.cos(a1), r1 * math.sin(a1)), rnd, 0.2, 5)
            pts = [(x * (ARCH_MID / math.hypot(x, y)) ** 0.6, y * (ARCH_MID / math.hypot(x, y)) ** 0.6) for x, y in pts]
            objs.append(curve(f'a{k}', pts, 0.028, 24 * (0.7 + 0.3 * rnd.random())))
            if rnd.random() < 0.5:
                m = pts[len(pts) // 2]; ang = math.atan2(m[1], m[0]) + rnd.choice((-1, 1)) * 1.2
                objs.append(curve(f'b{k}', jag(m, (m[0] + 0.35 * math.cos(ang), m[1] + 0.35 * math.sin(ang)), rnd, 0.3, 3), 0.016, 16))
        shoot(f'{WORK}/arch/arcs_{f:02d}.png', 304, 175)
        for o in objs: bpy.data.objects.remove(o, do_unlink=True)


def arch_tile():
    """Lightning crackling round the outline of the result tile at the top of the channel, 16 frames."""
    reset()
    camera((0, 6.6), 3.6)                                     # x -1.8..1.8, y 5.4..7.8 (aspect 3:2)
    half = math.pi / 7 / 2 - 0.012
    k = [0.5, 1, 0.8, 1, 0.7, 0.9, 0.6, 0.75, 0.5, 0.55, 0.35, 0.3, 0.18, 0.1, 0.05, 0]
    for f in range(16):
        rnd = random.Random(f * 7 + 3); objs = []
        if k[f] > 0:
            # the four sides of the tile, each a jagged run; not every side every frame
            a0, a1 = math.pi / 2 - half, math.pi / 2 + half
            sides = [((ARCH_OUT * math.cos(a0), ARCH_OUT * math.sin(a0)), (ARCH_OUT * math.cos(a1), ARCH_OUT * math.sin(a1)), True),
                     ((ARCH_IN * math.cos(a0), ARCH_IN * math.sin(a0)), (ARCH_IN * math.cos(a1), ARCH_IN * math.sin(a1)), True),
                     ((ARCH_IN * math.cos(a0), ARCH_IN * math.sin(a0)), (ARCH_OUT * math.cos(a0), ARCH_OUT * math.sin(a0)), False),
                     ((ARCH_IN * math.cos(a1), ARCH_IN * math.sin(a1)), (ARCH_OUT * math.cos(a1), ARCH_OUT * math.sin(a1)), False)]
            for j, (p0, p1, curved) in enumerate(sides):
                if rnd.random() < 0.25: continue
                pts = jag(p0, p1, rnd, 0.12, 5)
                if curved:
                    r = math.hypot(*p0); pts = [(x * (r / math.hypot(x, y)) ** 0.8, y * (r / math.hypot(x, y)) ** 0.8) for x, y in pts]
                objs.append(curve(f's{j}', pts, 0.022, 26 * k[f]))
        shoot(f'{WORK}/arch/tile_{f:02d}.png', 240, 160)
        for o in objs: bpy.data.objects.remove(o, do_unlink=True)


def plate_ring():
    """A ring of discharge round the centre plate when the multiplier lands: arcs jumping round a circle, bursting
    and dying over 16 frames. Unit circle = the plate's glass edge."""
    reset()
    camera((0, 0), 2.6)
    k = [1, 0.9, 1, 0.8, 0.75, 0.6, 0.55, 0.45, 0.38, 0.3, 0.22, 0.15, 0.1, 0.06, 0.03, 0]
    for f in range(16):
        rnd = random.Random(f * 11 + 1); objs = []
        if k[f] > 0:
            n = 5 if f < 6 else 3
            for j in range(n):
                a0 = rnd.random() * TAU; span = math.radians(35 + 40 * rnd.random())
                pts = [((1.0 + 0.04 * rnd.gauss(0, 1)) * math.cos(a0 + span * i / 14), (1.0 + 0.04 * rnd.gauss(0, 1)) * math.sin(a0 + span * i / 14)) for i in range(15)]
                pts = [q for a, b in zip(pts, pts[1:]) for q in jag(a, b, rnd, 0.25, 2)[:-1]] + [pts[-1]]
                objs.append(curve(f'r{j}', pts, 0.012, 26 * k[f]))
                if f < 5 and rnd.random() < 0.7:                  # a spark thrown outward
                    a = a0 + span * rnd.random(); p0 = (math.cos(a), math.sin(a))
                    objs.append(curve(f'o{j}', jag(p0, (p0[0] * 1.18, p0[1] * 1.18), rnd, 0.3, 3), 0.008, 20 * k[f]))
        shoot(f'{WORK}/arch/plate_{f:02d}.png', 256, 256)
        for o in objs: bpy.data.objects.remove(o, do_unlink=True)


# ───────────────────────── 'ribbon' style: smooth streams instead of lightning (sand, mist)
def stream(name, pts, radius, strength):
    """A smooth tapered stream: thick in the middle, a thread at both ends."""
    cu = bpy.data.curves.new(name, 'CURVE'); cu.dimensions = '3D'; cu.bevel_depth = radius; cu.bevel_resolution = 3
    sp = cu.splines.new('POLY'); sp.points.add(len(pts) - 1)
    for i, (x, y) in enumerate(pts):
        t = i / (len(pts) - 1); sp.points[i].co = (x, y, 0.1, 1); sp.points[i].radius = max(0.05, math.sin(math.pi * t)) ** 0.9
    o = bpy.data.objects.new(name, cu); scene.collection.objects.link(o)
    o.data.materials.append(mat(name, emission((1, 1, 1), strength))); return o


def polar_arc(mid, a_mid, span, amp, phase, n=40, wave=2.0):
    return [((mid + amp * math.sin(wave * math.pi * i / (n - 1) + phase)) * math.cos(a_mid - span / 2 + span * i / (n - 1)),
             (mid + amp * math.sin(wave * math.pi * i / (n - 1) + phase)) * math.sin(a_mid - span / 2 + span * i / (n - 1))) for i in range(n)]


def streams_band(f, frames, mid, lo_a, hi_a, scale, count=3, span_deg=26, amp=0.02):
    """Streams travelling along a band between two angles (radians, counter-clockwise from +x), each fading in and
    out inside it so copies of the sector meet without a seam; a stream plus two thinner companions."""
    objs = []
    for k in range(count):
        u = ((f / frames) + k / count) % 1.0                         # this stream's life, 0..1, loops
        env = math.sin(math.pi * u) ** 1.5
        if env < 0.03: continue
        a = lo_a + (hi_a - lo_a) * (0.12 + 0.76 * u)
        span = math.radians(span_deg)
        ph = k * 2.1 + u * 6
        objs.append(stream(f's{k}', polar_arc(mid, a, span, amp * scale, ph, wave=1.2), 0.007 * scale, 14 * env))
        # two thinner strands running alongside in the same wave, a little behind, so the stream reads as one flow
        for j, dr in enumerate((-0.022, 0.026)):
            objs.append(stream(f's{k}{j}', polar_arc(mid + dr * scale, a - 0.012 * (j + 1), span * 0.8, amp * scale, ph, wave=1.2), 0.0035 * scale, 8 * env))
    return objs


def arcs_ribbon():
    reset(); camera((0.6, 0.6), 1.2)
    mid = sum(CFG['band']) / 2
    for f in range(24):
        # angles here are counter-clockwise from +x; the quadrant is 0..90 degrees
        objs = streams_band(f, 24, mid, math.radians(4), math.radians(86), 1.0)
        shoot(f'{WORK}/wheel/arcs_{f:02d}.png', 300, 300)
        for o in objs: bpy.data.objects.remove(o, do_unlink=True)


def strike_ribbon():
    """Streams pouring from the ring into the middle of the top wedge, 16 frames: they reach in, swirl, and fade."""
    reset(); camera((0, 0.45), 0.9)
    k = [0.5, 0.9, 1, 1, 0.95, 0.85, 0.75, 0.62, 0.5, 0.4, 0.3, 0.22, 0.14, 0.08, 0.03, 0]
    for f in range(16):
        objs = []
        if k[f] > 0:
            reach = min(1, (f + 1) / 4)
            for j, side in enumerate((-1, 0, 1)):
                pts = []
                for i in range(40):
                    t = i / 39 * reach
                    y = 0.86 - (0.86 - 0.42) * t
                    x = side * 0.09 * math.sin(math.pi * t) + 0.025 * math.sin(t * 9 + f * 0.6 + j)
                    pts.append((x, y))
                objs.append(stream(f'p{j}', pts, 0.012 if side == 0 else 0.007, 18 * k[f]))
        shoot(f'{WORK}/wheel/strike_{f:02d}.png', 200, 200)
        for o in objs: bpy.data.objects.remove(o, do_unlink=True)


def arch_arcs_ribbon():
    reset(); camera((0, 6.27), 5.52)
    half = math.radians(22.5)
    for f in range(24):
        objs = streams_band(f, 24, ARCH_MID, math.pi / 2 - half * 0.95, math.pi / 2 + half * 0.95, 6.5, count=2, span_deg=16, amp=0.012)
        shoot(f'{WORK}/arch/arcs_{f:02d}.png', 304, 175)
        for o in objs: bpy.data.objects.remove(o, do_unlink=True)


def arch_tile_ribbon():
    """Two streams chasing each other round the result tile's outline, 16 frames."""
    reset(); camera((0, 6.6), 3.6)
    half = math.pi / 7 / 2 - 0.012
    a0, a1 = math.pi / 2 - half, math.pi / 2 + half
    outline = [(ARCH_OUT * math.cos(a0 + (a1 - a0) * i / 30), ARCH_OUT * math.sin(a0 + (a1 - a0) * i / 30)) for i in range(31)]
    left = [(r * math.cos(a1), r * math.sin(a1)) for r in [ARCH_OUT - (ARCH_OUT - ARCH_IN) * i / 12 for i in range(1, 13)]]
    inner = [(ARCH_IN * math.cos(a1 - (a1 - a0) * i / 30), ARCH_IN * math.sin(a1 - (a1 - a0) * i / 30)) for i in range(1, 31)]
    right = [(r * math.cos(a0), r * math.sin(a0)) for r in [ARCH_IN + (ARCH_OUT - ARCH_IN) * i / 12 for i in range(1, 12)]]
    loop = outline[:31] + left + inner + right
    n = len(loop)
    k = [0.6, 1, 1, 0.95, 0.9, 0.85, 0.75, 0.65, 0.55, 0.45, 0.35, 0.26, 0.18, 0.1, 0.05, 0]
    for f in range(16):
        objs = []
        if k[f] > 0:
            for j in range(2):
                start = int((f / 16 * 1.5 + j * 0.5) * n)
                pts = [loop[(start + i) % n] for i in range(int(n * 0.38))]
                objs.append(stream(f't{j}', pts, 0.05, 20 * k[f]))
        shoot(f'{WORK}/arch/tile_{f:02d}.png', 240, 160)
        for o in objs: bpy.data.objects.remove(o, do_unlink=True)


def plate_ring_ribbon():
    """A ring of streams bursting outward from the plate and thinning, 16 frames. Unit circle = the plate glass."""
    reset(); camera((0, 0), 2.6)
    for f in range(16):
        u = f / 15; objs = []
        if u < 1:
            r = 0.95 + 0.3 * (1 - (1 - u) ** 2)
            for j in range(5):
                a = j * TAU / 5 + u * 1.2 + (j % 2) * 0.3
                objs.append(stream(f'r{j}', polar_arc(r, a, math.radians(48), 0.02, j, wave=1.5), 0.016 * (1 - u * 0.6), 20 * (1 - u) ** 1.3))
        shoot(f'{WORK}/arch/plate_{f:02d}.png', 256, 256)
        for o in objs: bpy.data.objects.remove(o, do_unlink=True)


import os
for d in ('wheel', 'arch'): os.makedirs(f'{WORK}/{d}', exist_ok=True)
JOBS = {'relight': relight, 'arcs': arcs, 'strike': strike, 'flip': flip, 'arch_relight': arch_relight, 'arch_arcs': arch_arcs, 'arch_tile': arch_tile, 'plate_ring': plate_ring}
if STYLE == 'ribbon': JOBS.update(arcs=arcs_ribbon, strike=strike_ribbon, arch_arcs=arch_arcs_ribbon, arch_tile=arch_tile_ribbon, plate_ring=plate_ring_ribbon)
JOBS[JOB]()
