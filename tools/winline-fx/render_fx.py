"""Win-line FX sequences, rendered in Blender (run headless):

    E:/Blender/blender.exe -b --factory-startup --python tools/winline-fx/render_fx.py -- <out dir>

Three neutral, white-hot sequences on transparent film; the game tints them per theme and pack_fx.py adds the bloom
and packs the atlases.
  beam    16 frames, 512x128, tileable along x: a hot core with four filaments twisting round it (real 3D helices,
          so they pass in front of and behind the core), looping in time
  strike  18 frames, 256x256, one-shot: forked bolts thrown out of a point and a flash
  orb     16 frames, 128x128, loop: a small core with three orbiting rings (the live contact)
Geometry is rebuilt per frame from periodic functions, so loops close exactly.
"""
import bpy, math, sys, random
from mathutils import Vector

OUT = sys.argv[sys.argv.index('--') + 1] if '--' in sys.argv else 'E:/stake/tmp/blender_fx'
TAU = math.tau
scene = bpy.context.scene
for o in list(bpy.data.objects): bpy.data.objects.remove(o, do_unlink=True)
scene.render.engine = 'BLENDER_EEVEE'
scene.render.film_transparent = True
scene.render.image_settings.file_format = 'PNG'
scene.render.image_settings.color_mode = 'RGBA'
scene.render.image_settings.color_depth = '16'
scene.view_settings.view_transform = 'Standard'
scene.world = bpy.data.worlds.new('void'); scene.world.use_nodes = True
scene.world.node_tree.nodes['Background'].inputs[1].default_value = 0

cam_data = bpy.data.cameras.new('cam'); cam_data.type = 'ORTHO'
cam = bpy.data.objects.new('cam', cam_data); scene.collection.objects.link(cam); scene.camera = cam
cam.location = (0, -10, 0); cam.rotation_euler = (math.pi / 2, 0, 0)


def emission(name, strength, depth_fade=0.0):
    """White emission. With depth_fade the far side of a helix is dimmer than the near side: that is what makes
    the filaments read as wrapped round the core instead of drawn across it."""
    m = bpy.data.materials.new(name); m.use_nodes = True
    nt = m.node_tree; nt.nodes.clear()
    out = nt.nodes.new('ShaderNodeOutputMaterial'); em = nt.nodes.new('ShaderNodeEmission')
    em.inputs['Strength'].default_value = strength
    if depth_fade:
        geo = nt.nodes.new('ShaderNodeNewGeometry'); sep = nt.nodes.new('ShaderNodeSeparateXYZ'); ramp = nt.nodes.new('ShaderNodeMapRange')
        nt.links.new(geo.outputs['Position'], sep.inputs[0]); nt.links.new(sep.outputs['Y'], ramp.inputs['Value'])
        ramp.inputs['From Min'].default_value = -depth_fade; ramp.inputs['From Max'].default_value = depth_fade
        ramp.inputs['To Min'].default_value = strength; ramp.inputs['To Max'].default_value = strength * 0.28
        nt.links.new(ramp.outputs['Result'], em.inputs['Strength'])
    nt.links.new(em.outputs[0], out.inputs['Surface'])
    return m


def curve(name, material, bevel):
    data = bpy.data.curves.new(name, 'CURVE'); data.dimensions = '3D'; data.bevel_depth = bevel; data.bevel_resolution = 3
    data.use_fill_caps = True
    obj = bpy.data.objects.new(name, data); scene.collection.objects.link(obj); data.materials.append(material)
    return obj


def set_lines(obj, lines, radii=None):
    data = obj.data
    while data.splines: data.splines.remove(data.splines[0])
    for k, pts in enumerate(lines):
        sp = data.splines.new('POLY'); sp.points.add(len(pts) - 1)
        for i, p in enumerate(pts):
            sp.points[i].co = (p[0], p[1], p[2], 1)
            sp.points[i].radius = radii[k][i] if radii else 1
    data.update_tag()


def render(path, w, h, ortho):
    scene.render.resolution_x = w; scene.render.resolution_y = h; scene.render.resolution_percentage = 100
    cam_data.ortho_scale = ortho; scene.render.filepath = path
    bpy.ops.render.render(write_still=True)


HOT = emission('hot', 6.0); WRAP = emission('wrap', 3.2, 0.2); SPARK = emission('spark', 4.5)

# ───────── beam: world x spans [-4, 4] = one tile; everything is periodic in x over 8 units and in time over 16 frames
FRAMES = 16
core = curve('core', HOT, 0.05); fil = curve('filaments', WRAP, 0.017)
for f in range(FRAMES):
    t = f / FRAMES
    N = 220; xs = [-4.4 + 8.8 * i / (N - 1) for i in range(N)]
    kx = lambda n: TAU * n / 8          # n whole waves per tile
    # the core breathes and shivers a little
    core_pts = [(x, 0, 0.035 * math.sin(kx(3) * x - TAU * t) + 0.02 * math.sin(kx(7) * x + TAU * 2 * t)) for x in xs]
    core_r = [1 + 0.25 * math.sin(kx(2) * x - TAU * t) for x in xs]
    set_lines(core, [core_pts], [core_r])
    lines, radii = [], []
    for s in range(4):
        waves = [3, 4, 5, 3][s]; phase = s * TAU / 4; direction = 1 if s % 2 == 0 else -1
        pts, rr = [], []
        for x in xs:
            a = kx(waves) * x + phase - direction * TAU * t
            r = 0.2 + 0.07 * math.sin(kx(2) * x + TAU * t + s) + 0.04 * math.sin(kx(9) * x - TAU * 2 * t + s * 1.7)
            pts.append((x, r * math.cos(a), r * math.sin(a)))
            rr.append(0.6 + 0.4 * abs(math.sin(kx(4) * x + s + TAU * t)))
        lines.append(pts); radii.append(rr)
    set_lines(fil, lines, radii)
    render(f'{OUT}/beam_{f:02d}.png', 512, 128, 8.0)      # 8 units wide, so 8:2 = 512:128
core.hide_render = fil.hide_render = True

# ───────── strike: bolts thrown out of the contact
bolts = curve('bolts', SPARK, 0.02); flash = curve('flash', HOT, 0.0)
rng = random.Random(7)
SPECS = []
for b in range(7):
    angle = b * TAU / 7 + rng.uniform(-0.25, 0.25); length = rng.uniform(0.55, 0.95)
    kinks = [(rng.uniform(-0.09, 0.09), rng.uniform(-0.09, 0.09)) for _ in range(9)]
    fork_at = rng.randint(3, 6); fork_angle = angle + rng.choice([-1, 1]) * rng.uniform(0.5, 0.9)
    SPECS.append((angle, length, kinks, fork_at, fork_angle, rng.uniform(0, 0.12)))
STRIKE = 18
for f in range(STRIKE):
    u = f / (STRIKE - 1)
    grow = min(1, u / 0.28) ** 0.6                      # out fast
    fade = 1 if u < 0.35 else max(0, 1 - (u - 0.35) / 0.65)
    lines, radii = [], []
    for angle, length, kinks, fork_at, fork_angle, delay in SPECS:
        g = max(0, min(1, (u - delay) / 0.26)) ** 0.6
        if g <= 0 or fade <= 0: continue
        pts, rr = [], []
        n = len(kinks)
        for i in range(n + 1):
            d = length * g * i / n
            jx, jz = (0, 0) if i == 0 else kinks[i - 1]
            # the bolt re-strikes: its kinks jump every other frame
            jitter = 1 + 0.5 * math.sin(f * 2.4 + i)
            px = math.cos(angle) * d - math.sin(angle) * jx * jitter; pz = math.sin(angle) * d + math.cos(angle) * jx * jitter
            pts.append((px, jz * 0.5, pz)); rr.append(fade * (1.3 - 1.0 * i / n))
        lines.append(pts); radii.append(rr)
        if g > fork_at / n:
            base = pts[fork_at]; fl = length * 0.34 * min(1, (g - fork_at / n) * 3)
            fork = [base, (base[0] + math.cos(fork_angle) * fl * 0.5, 0.03, base[2] + math.sin(fork_angle) * fl * 0.5 + 0.03), (base[0] + math.cos(fork_angle) * fl, 0, base[2] + math.sin(fork_angle) * fl)]
            lines.append(fork); radii.append([fade * 0.8, fade * 0.55, fade * 0.2])
    set_lines(bolts, lines or [[(0, 0, 0), (0, 0, 0.001)]], radii or [[0, 0]])
    # no shock ring: a hard-edged circle reads as cheap (user feedback); the bolts and the flash carry the hit
    # flash: a bright disc for the first frames only (a short thick stub seen end-on)
    fl = max(0, 1 - u / 0.2)
    flash.data.bevel_depth = 0.26 * fl + 0.0001
    set_lines(flash, [[(0, -0.3, 0), (0, -0.31, 0)]])
    render(f'{OUT}/strike_{f:02d}.png', 256, 256, 2.2)
bolts.hide_render = flash.hide_render = True

# ───────── orb: the live contact
nucleus = curve('nucleus', HOT, 0.0); rings = curve('rings', WRAP, 0.022)
for f in range(FRAMES):
    t = f / FRAMES
    nucleus.data.bevel_depth = 0.2 + 0.03 * math.sin(TAU * t)
    set_lines(nucleus, [[(0, -0.3, 0), (0, -0.31, 0)]])
    lines = []
    for k in range(3):
        tilt = k * TAU / 3 + TAU * t * (1 if k != 1 else -1) / 1; lean = 0.32 + 0.16 * k   # seen nearly edge-on: ellipses, not circles
        pts = []
        for a in range(65):
            ang = a * TAU / 64; x, y, z = 0.62 * math.cos(ang), 0.62 * math.sin(ang), 0
            # tilt the ring out of the view plane, then spin it about the view axis
            y2, z2 = y * math.cos(lean) - z * math.sin(lean), y * math.sin(lean) + z * math.cos(lean)
            x3, z3 = x * math.cos(tilt) - z2 * math.sin(tilt), x * math.sin(tilt) + z2 * math.cos(tilt)
            pts.append((x3, y2 * 0.3, z3))
        lines.append(pts)
    set_lines(rings, lines)
    render(f'{OUT}/orb_{f:02d}.png', 128, 128, 1.8)
print('FX_DONE', OUT)
