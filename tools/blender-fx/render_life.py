"""Background life, modelled and animated in Blender, rendered as looping sprite sequences (run headless):

    E:/Blender/blender.exe -b --factory-startup --python tools/blender-fx/render_life.py -- <out dir> [name ...]

  scarab   24 frames, 192x192, seen from above, walking toward +Y (up): a tripod gait, antennae feeling ahead
  fish     24 frames, 224x128, side on, swimming toward +X: the body yaws, the tail sweeps, the fins feather
  jelly    32 frames, 160x256, side on: the bell contracts and relaxes, the tentacles trail a travelling wave
  moth     12 frames, 128x128, from above: two wing pairs beating
Everything is driven by periodic functions of the frame, so each loop closes exactly. Real geometry and lights give
what vector silhouettes cannot: form shading, a moving highlight, foreshortening as parts turn.
"""
import bpy, math, sys
from mathutils import Vector, Euler

args = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else ['E:/stake/tmp/blender_fx/life']
OUT, ONLY = args[0], set(args[1:])
TAU = math.tau
scene = bpy.context.scene
scene.render.engine = 'BLENDER_EEVEE'
scene.render.film_transparent = True
scene.render.image_settings.file_format = 'PNG'; scene.render.image_settings.color_mode = 'RGBA'
scene.view_settings.view_transform = 'Standard'
try: scene.eevee.taa_render_samples = 32
except Exception: pass
scene.world = bpy.data.worlds.new('amb'); scene.world.use_nodes = True
scene.world.node_tree.nodes['Background'].inputs[0].default_value = (0.55, 0.62, 0.7, 1)
scene.world.node_tree.nodes['Background'].inputs[1].default_value = 0.55


def reset():
    for o in list(bpy.data.objects): bpy.data.objects.remove(o, do_unlink=True)


def camera(location, rotation, ortho):
    data = bpy.data.cameras.new('cam'); data.type = 'ORTHO'; data.ortho_scale = ortho
    cam = bpy.data.objects.new('cam', data); scene.collection.objects.link(cam); scene.camera = cam
    cam.location = location; cam.rotation_euler = rotation
    return cam


def light(kind, location, energy, rotation=(0, 0, 0), color=(1, 1, 1), size=3):
    data = bpy.data.lights.new(kind, kind); data.energy = energy; data.color = color
    if kind == 'AREA': data.size = size
    o = bpy.data.objects.new(kind, data); scene.collection.objects.link(o); o.location = location; o.rotation_euler = rotation
    return o


def lin(c):
    """Colours below are written as they should LOOK (sRGB); Blender wants them linear."""
    return tuple(v ** 2.2 for v in c)


def toon(name, color, shade, spec=0.7, alpha=1.0, band=(0.34, 0.5), rim=None):
    """Cel shading in the style of the painted backgrounds: two tones with a soft edge between them (the lit
    colour and a HUE-SHIFTED shadow colour, never just darker), plus one small cartoon highlight. No PBR."""
    m = bpy.data.materials.new(name); m.use_nodes = True
    nt = m.node_tree; nt.nodes.clear(); N = nt.nodes.new; L = nt.links.new
    out = N('ShaderNodeOutputMaterial'); diff = N('ShaderNodeBsdfDiffuse'); to_rgb = N('ShaderNodeShaderToRGB')
    ramp = N('ShaderNodeValToRGB'); ramp.color_ramp.interpolation = 'EASE'
    ramp.color_ramp.elements[0].position = band[0]; ramp.color_ramp.elements[1].position = band[1]
    mix = N('ShaderNodeMix'); mix.data_type = 'RGBA'
    mix.inputs['A'].default_value = (*lin(shade), 1); mix.inputs['B'].default_value = (*lin(color), 1)
    L(diff.outputs[0], to_rgb.inputs[0]); L(to_rgb.outputs['Color'], ramp.inputs['Fac']); L(ramp.outputs['Color'], mix.inputs['Factor'])
    gloss = N('ShaderNodeBsdfGlossy'); gloss.inputs['Roughness'].default_value = 0.22
    g_rgb = N('ShaderNodeShaderToRGB'); g_ramp = N('ShaderNodeValToRGB'); g_ramp.color_ramp.interpolation = 'EASE'
    g_ramp.color_ramp.elements[0].position = 0.72; g_ramp.color_ramp.elements[1].position = 0.86
    L(gloss.outputs[0], g_rgb.inputs[0]); L(g_rgb.outputs['Color'], g_ramp.inputs['Fac'])
    add = N('ShaderNodeMix'); add.data_type = 'RGBA'; add.blend_type = 'ADD'
    add.inputs['B'].default_value = (spec, spec, spec * 0.92, 1)
    L(mix.outputs['Result'], add.inputs['A']); L(g_ramp.outputs['Color'], add.inputs['Factor'])
    result = add.outputs['Result']
    if rim:   # the light of the scene catching the edge: what ties a pasted-in object to the painting behind it
        lw = N('ShaderNodeLayerWeight'); lw.inputs['Blend'].default_value = 0.45
        r_ramp = N('ShaderNodeValToRGB'); r_ramp.color_ramp.interpolation = 'EASE'
        r_ramp.color_ramp.elements[0].position = 0.5; r_ramp.color_ramp.elements[1].position = 0.8
        r_add = N('ShaderNodeMix'); r_add.data_type = 'RGBA'; r_add.blend_type = 'ADD'; r_add.inputs['B'].default_value = (*lin(rim), 1)
        L(lw.outputs['Facing'], r_ramp.inputs['Fac']); L(add.outputs['Result'], r_add.inputs['A']); L(r_ramp.outputs['Color'], r_add.inputs['Factor'])
        result = r_add.outputs['Result']
    em = N('ShaderNodeEmission'); L(result, em.inputs['Color'])
    if alpha < 1:
        tr = N('ShaderNodeBsdfTransparent'); ms = N('ShaderNodeMixShader'); ms.inputs['Fac'].default_value = alpha
        L(tr.outputs[0], ms.inputs[1]); L(em.outputs[0], ms.inputs[2]); L(ms.outputs[0], out.inputs['Surface'])
        try: m.surface_render_method = 'BLENDED'
        except Exception: pass
    else: L(em.outputs[0], out.inputs['Surface'])
    return m


def flat(name, color):
    m = bpy.data.materials.new(name); m.use_nodes = True
    nt = m.node_tree; nt.nodes.clear()
    out = nt.nodes.new('ShaderNodeOutputMaterial'); em = nt.nodes.new('ShaderNodeEmission'); em.inputs['Color'].default_value = (*lin(color), 1)
    nt.links.new(em.outputs[0], out.inputs['Surface']); m.use_backface_culling = True
    return m


INK = None
def outline(obj, width):
    """A drawn line round the form: the mesh again, pushed out along its normals and shown from the inside."""
    if INK is None: return
    obj.data.materials.append(INK)
    mod = obj.modifiers.new('ink', 'SOLIDIFY'); mod.thickness = width; mod.offset = 1; mod.use_flip_normals = True
    mod.material_offset = len(obj.data.materials) - 1; mod.use_rim = False


def sphere(name, mat, scale, location=(0, 0, 0), segments=32):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=segments, ring_count=segments // 2, location=location)
    o = bpy.context.object; o.name = name; o.scale = scale; o.data.materials.append(mat)
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)      # so the ink line is even
    bpy.ops.object.shade_smooth()
    outline(o, LINE)
    return o


def curve(name, mat, bevel):
    data = bpy.data.curves.new(name, 'CURVE'); data.dimensions = '3D'; data.bevel_depth = bevel; data.bevel_resolution = 3; data.use_fill_caps = True
    o = bpy.data.objects.new(name, data); scene.collection.objects.link(o); data.materials.append(mat)
    return o


def set_lines(obj, lines, radii=None):
    data = obj.data
    while data.splines: data.splines.remove(data.splines[0])
    for k, pts in enumerate(lines):
        sp = data.splines.new('POLY'); sp.points.add(len(pts) - 1)
        for i, p in enumerate(pts):
            sp.points[i].co = (p[0], p[1], p[2], 1); sp.points[i].radius = radii[k][i] if radii else 1


LINE = 0.03
def mesh(name, mat, verts, faces):
    data = bpy.data.meshes.new(name); data.from_pydata(verts, [], faces); data.update()
    o = bpy.data.objects.new(name, data); scene.collection.objects.link(o); data.materials.append(mat)
    for p in data.polygons: p.use_smooth = True
    return o


def shoot(name, frame, w, h):
    scene.render.resolution_x = w; scene.render.resolution_y = h; scene.render.resolution_percentage = 100
    scene.render.filepath = f'{OUT}/{name}_{frame:02d}.png'
    bpy.ops.render.render(write_still=True)


def want(name): return not ONLY or name in ONLY


# ───────────────────────── scarab (top view, heading +Y)
if want('scarab'):
    reset(); camera((0, 0, 10), (0, 0, 0), 3.0)
    light('SUN', (2, -2, 6), 3.2, (math.radians(35), math.radians(20), 0)); light('AREA', (-2.5, 2.5, 3), 260, (math.radians(-40), math.radians(-35), 0), (1.0, 0.82, 0.5), 4)
    INK = flat('sepia', (0.16, 0.08, 0.04)); LINE = 0.06
    WARM = (0.9, 0.5, 0.18)
    shell = toon('shell', (0.22, 0.34, 0.52), (0.11, 0.15, 0.3), 0.55, rim=WARM); gold = toon('gold', (0.96, 0.7, 0.24), (0.68, 0.38, 0.12), 0.6); dark = toon('dark', (0.2, 0.58, 0.54), (0.09, 0.34, 0.38), 0.4, rim=WARM)
    abdomen = sphere('abdomen', shell, (0.62, 0.78, 0.34), (0, -0.22, 0))
    thorax = sphere('thorax', shell, (0.52, 0.34, 0.28), (0, 0.5, 0))
    head = sphere('head', dark, (0.3, 0.22, 0.2), (0, 0.86, 0))
    collar = sphere('collar', gold, (0.5, 0.07, 0.25), (0, 0.27, 0.04))            # the gold band between thorax and wing cases
    seam = curve('seam', flat('seamline', (0.9, 0.62, 0.2)), 0.02); set_lines(seam, [[(0, 0.26, 0.34), (0, -0.3, 0.345), (0, -0.98, 0.1)]])
    legs = curve('legs', flat('legline', (0.17, 0.09, 0.05)), 0.066); feelers = curve('feelers', flat('feelline', (0.17, 0.09, 0.05)), 0.03)
    N = 24
    for f in range(N):
        t = f / N; lines, radii = [], []
        for i in range(6):
            side = 1 if i % 2 else -1; row = i // 2 - 1                              # rows -1 (hind), 0, 1 (fore)
            # tripod gait: fore and hind of one side move with the middle of the other
            phase = t + (0.5 if (i + (i // 2)) % 2 else 0)
            swing = math.sin(TAU * phase)                                            # +1 = reaching forward
            lift = max(0, math.cos(TAU * phase)) * 0.16                              # lifted while it swings forward
            hip = (side * 0.44, 0.22 + row * 0.42, 0.05)
            knee = (side * 0.92, hip[1] + row * 0.16 + swing * 0.1, 0.22 + lift)
            foot = (side * 1.24, hip[1] + row * 0.3 + swing * 0.3, -0.12 + lift * 0.8)
            claw = (side * 1.32, foot[1] + 0.06 * (1 if row >= 0 else -1), -0.18 + lift * 0.8)
            lines.append([hip, knee, foot, claw]); radii.append([1.25, 1.0, 0.75, 0.3])
        set_lines(legs, lines, radii)
        # the body rides the gait: a small roll and a bob at twice the stride rate
        roll = 0.035 * math.sin(TAU * t); bob = 0.012 * math.sin(TAU * 2 * t)
        for o, base in ((abdomen, (0, -0.22, 0)), (thorax, (0, 0.5, 0)), (head, (0, 0.86, 0)), (collar, (0, 0.27, 0.04))):
            o.rotation_euler = Euler((0, roll, 0)); o.location = (base[0], base[1] + bob, base[2])
        head.rotation_euler = Euler((0, roll, 0.09 * math.sin(TAU * t + 0.6)))
        set_lines(feelers, [[(s * 0.12, 1.0, 0.05), (s * (0.26 + 0.05 * math.sin(TAU * t + s)), 1.2, 0.08), (s * (0.36 + 0.09 * math.sin(TAU * t + s + 0.8)), 1.34, 0.02)] for s in (-1, 1)], [[1, 0.7, 0.3]] * 2)
        shoot('scarab', f, 192, 192)

# ───────────────────────── fish (side view, heading +X)
if want('fish'):
    reset(); camera((0, -10, 0), (math.pi / 2, 0, 0), 3.5)
    light('SUN', (0, -4, 6), 3.0, (math.radians(50), 0, 0), (0.9, 1.0, 1.0)); light('AREA', (0, -3, -3), 120, (math.radians(125), 0, 0), (0.3, 0.75, 0.85), 5)
    INK = flat('deep', (0.05, 0.2, 0.28)); LINE = 0.05
    SEA = (0.25, 0.6, 0.6)
    orange = toon('orange', (1.0, 0.5, 0.13), (0.82, 0.25, 0.12), 0.6, rim=SEA); white = toon('white', (1.0, 0.96, 0.88), (0.6, 0.8, 0.84), 0.4, rim=SEA); fin = toon('fin', (1.0, 0.66, 0.24), (0.86, 0.36, 0.14), 0.2); ink = flat('pupil', (0.05, 0.14, 0.2))
    root = bpy.data.objects.new('root', None); scene.collection.objects.link(root)
    # body: three sections, so the yaw can travel down it as a wave
    parts = []
    for name, mat, sc, x in (('front', orange, (0.52, 0.2, 0.36), 0.42), ('band', white, (0.3, 0.215, 0.375), 0.02), ('rear', orange, (0.5, 0.17, 0.3), -0.42), ('stalk', white, (0.2, 0.09, 0.16), -0.9)):
        o = sphere(name, mat, sc, (x, 0, 0)); o.parent = root; parts.append((o, x))
    eye = sphere('eye', ink, (0.1, 0.08, 0.14), (0.68, -0.17, 0.08), 16); eye.parent = parts[0][0]
    eye.location = (0.5, -0.82, 0.24)                    # in the front section's (scaled) space
    tail = mesh('tail', fin, [(0, 0, 0), (-0.5, 0, 0.42), (-0.36, 0, 0), (-0.5, 0, -0.42)], [(0, 1, 2), (0, 2, 3)])
    dorsal = mesh('dorsal', fin, [(0.35, 0, 0.3), (-0.05, 0, 0.62), (-0.5, 0, 0.26)], [(0, 1, 2)])
    pect = mesh('pect', fin, [(0, 0, 0), (-0.34, -0.02, -0.08), (-0.26, -0.02, -0.3)], [(0, 1, 2)])
    for o in (tail, dorsal, pect):
        o.parent = root
        mod = o.modifiers.new('thick', 'SOLIDIFY'); mod.thickness = 0.02
    N = 24
    for f in range(N):
        t = f / N
        # a travelling wave: each section yaws a little later and a little further than the one in front
        for k, (o, x) in enumerate(parts):
            yaw = math.radians(4 + k * 5) * math.sin(TAU * t - k * 0.75)
            o.rotation_euler = Euler((0, 0, yaw)); o.location = (x, math.radians(k * 2.2) * math.sin(TAU * t - k * 0.75 + 0.5), 0)
        tail_yaw = math.radians(34) * math.sin(TAU * t - 3.2)
        tail.location = (-1.02, 0.1 * math.sin(TAU * t - 2.6), 0); tail.rotation_euler = Euler((0, 0, tail_yaw))
        dorsal.rotation_euler = Euler((math.radians(10) * math.sin(TAU * t - 1.0), 0, 0))
        pect.location = (0.3, -0.19, -0.12); pect.rotation_euler = Euler((math.radians(-25 + 22 * math.sin(TAU * t + 0.4)), 0, math.radians(8 * math.sin(TAU * t))))
        root.rotation_euler = Euler((0, 0, math.radians(3) * math.sin(TAU * t + 1.2))); root.location = (0.08, 0, 0.03 * math.sin(TAU * t))
        shoot('fish', f, 224, 128)

# ───────────────────────── jellyfish (side view, drifting up)
if want('jelly'):
    reset(); camera((0, -10, 0), (math.pi / 2, 0, 0), 4.0)
    light('SUN', (0, -3, 6), 1.3, (math.radians(40), 0, 0)); light('AREA', (0, -4, 0), 35, (math.radians(90), 0, 0), (0.8, 0.7, 1.0), 4)
    INK = None
    bell_mat = toon('bell', (0.98, 0.62, 0.84), (0.62, 0.4, 0.86), 0.8, 0.82, (0.2, 0.6), rim=(0.5, 0.45, 0.5)); arm_mat = toon('arm', (1.0, 0.78, 0.92), (0.7, 0.5, 0.9), 0.2, 0.85)
    RINGS, SEG = 14, 28
    def bell_verts(squeeze):
        v = []
        for r in range(RINGS + 1):
            a = (r / RINGS) * (math.pi * 0.58)                  # from the crown down past the equator
            rad = math.sin(a) * (0.86 - 0.2 * squeeze * (r / RINGS) ** 1.5); z = math.cos(a) * (0.74 + 0.16 * squeeze) + 0.9
            if r == RINGS: rad *= 0.9 - 0.12 * squeeze            # the rim curls in as it closes
            for s in range(SEG): v.append((rad * math.cos(s * TAU / SEG), rad * math.sin(s * TAU / SEG), z))
        return v
    faces = [(r * SEG + s, r * SEG + (s + 1) % SEG, (r + 1) * SEG + (s + 1) % SEG, (r + 1) * SEG + s) for r in range(RINGS) for s in range(SEG)]
    bell = mesh('bell', bell_mat, bell_verts(0), faces)
    bell.modifiers.new('thick', 'SOLIDIFY').thickness = 0.03
    arms = curve('arms', arm_mat, 0.03); frills = curve('frills', bell_mat, 0.07)
    N = 32
    for f in range(N):
        t = f / N
        # contract quickly, relax slowly: that asymmetry is what makes it read as swimming
        ph = t % 1; squeeze = (math.sin(math.pi * ph / 0.3) ** 2 if ph < 0.3 else 0) if False else max(0, math.sin(TAU * ph)) ** 0.7 * (1 if ph < 0.5 else 0) + 0
        squeeze = 0.5 - 0.5 * math.cos(TAU * min(ph / 0.36, 1) * 0.5) if ph < 0.36 else 0.5 + 0.5 * math.cos(math.pi * (ph - 0.36) / 0.64)
        for vert, co in zip(bell.data.vertices, bell_verts(squeeze)): vert.co = co
        bell.data.update()
        rim = 0.86 * math.sin(math.pi * 0.58) * (0.9 - 0.12 * squeeze) * (0.86 - 0.2 * squeeze) / 0.86
        rim_z = math.cos(math.pi * 0.58) * (0.74 + 0.16 * squeeze) + 0.9
        lines, radii = [], []
        for k in range(8):
            ang = k * TAU / 8 + 0.2; bx, by = rim * 0.8 * math.cos(ang), rim * 0.8 * math.sin(ang)
            pts, rr = [], []
            for i in range(14):
                u = i / 13; lag = TAU * (t - u * 0.55) + k * 0.6
                sway = 0.16 * u * math.sin(lag); spread = 1 + 0.25 * u * math.sin(TAU * (t - 0.2 - u * 0.4))
                pts.append((bx * spread + sway * math.cos(ang + 1.5), by * spread + sway * math.sin(ang + 1.5), rim_z - u * (1.75 + 0.2 * math.sin(TAU * (t - 0.3)))))
                rr.append(1.0 - 0.75 * u)
            lines.append(pts); radii.append(rr)
        set_lines(arms, lines, radii)
        # four short oral arms, thicker, under the middle
        set_lines(frills, [[(0.14 * math.cos(q * TAU / 4) * (1 + u), 0.14 * math.sin(q * TAU / 4) * (1 + u) + 0.05 * u * math.sin(TAU * (t - u * 0.5) + q), rim_z + 0.25 - u * 0.95) for u in (0, 0.25, 0.5, 0.75, 1)] for q in range(4)], [[1, 0.9, 0.75, 0.5, 0.2]] * 4)
        shoot('jelly', f, 160, 256)

# ───────────────────────── moth (top view, heading +Y)
if want('moth'):
    reset(); camera((0, 0, 10), (0, 0, 0), 2.6)
    light('SUN', (1, -2, 6), 3.0, (math.radians(30), math.radians(10), 0), (1.0, 0.9, 0.75)); light('AREA', (0, 0, 4), 80, (0, 0, 0), (1.0, 0.8, 0.5), 4)
    INK = flat('night', (0.05, 0.07, 0.11)); LINE = 0.035
    LAMP = (0.7, 0.5, 0.22)
    fur = toon('fur', (0.46, 0.4, 0.36), (0.22, 0.21, 0.29), 0.15, rim=LAMP); wing_mat = toon('wing', (0.66, 0.6, 0.52), (0.34, 0.33, 0.42), 0.15, rim=LAMP); spot = toon('spot', (0.36, 0.26, 0.24), (0.2, 0.17, 0.22), 0.1)
    body = sphere('body', fur, (0.13, 0.46, 0.13)); head = sphere('mhead', fur, (0.11, 0.1, 0.1), (0, 0.5, 0))
    feel = curve('feel', fur, 0.012); set_lines(feel, [[(s * 0.05, 0.56, 0.02), (s * 0.2, 0.82, 0.05), (s * 0.3, 0.9, 0.02)] for s in (-1, 1)])
    wings = []
    for s in (-1, 1):
        fore = mesh('fore', wing_mat, [(0, 0.3, 0), (s * 1.02, 0.62, 0), (s * 1.12, 0.14, 0), (s * 0.5, -0.16, 0), (0, -0.02, 0)], [(0, 1, 2, 3, 4)] if s > 0 else [(4, 3, 2, 1, 0)])
        hind = mesh('hind', wing_mat, [(0, 0, 0), (s * 0.56, -0.12, 0), (s * 0.74, -0.52, 0), (s * 0.3, -0.72, 0), (0, -0.34, 0)], [(0, 1, 2, 3, 4)] if s > 0 else [(4, 3, 2, 1, 0)])
        eye_spot = sphere('spot', spot, (0.12, 0.09, 0.012), (s * 0.7, 0.3, 0.012), 16); eye_spot.parent = fore
        for w in (fore, hind): w.modifiers.new('thick', 'SOLIDIFY').thickness = 0.012
        wings.append((fore, hind, s))
    N = 12
    for f in range(N):
        t = f / N
        beat = math.sin(TAU * t)                                   # +1 = wings up
        for fore, hind, s in wings:
            fore.rotation_euler = Euler((0, -s * math.radians(8 + 52 * (0.5 + 0.5 * beat)), 0))
            hind.rotation_euler = Euler((0, -s * math.radians(6 + 44 * (0.5 + 0.5 * math.sin(TAU * t - 0.5))), 0))
        body.location = (0, 0, -0.05 * beat); head.location = (0, 0.5, -0.05 * beat)
        shoot('moth', f, 128, 128)
print('LIFE_DONE', OUT)
