"""More win-line STYLES for line games, rendered in Blender headless (the library's line catalogue):

    E:/Blender/blender.exe -b --factory-startup --python tools/winline-fx/render_line_styles.py -- <out dir> [style ...]

Every style gives two sequences, on transparent film:
  beam  16 frames, 512 x 128 (4 x 1 units): tiles along x and loops in time (things that flow move exactly one
        tile per loop; things that stay put sway on a whole number of cycles) -> laid along the win line
  node  18 frames, 192 x 192 (2 x 2 units), once: the same material bursting out of a winning cell's centre
Styles (self-coloured unless noted):
  element  fire (+glow), water, ice (+glow)
  object   chain, coins, rope
  nature   vine, petals, sand
  drawn    neon (white core, tinted glow), ink, chalk
Soft and physical: no stars, no hard rings. pack_line_styles.py makes the atlases (and glow where noted).
"""
import bpy, math, os, sys, random

args = sys.argv[sys.argv.index('--') + 1:]
OUT, ONLY = args[0], set(args[1:])
os.makedirs(OUT, exist_ok=True)
TAU = math.tau
scene = bpy.context.scene
scene.render.engine = 'BLENDER_EEVEE'; scene.render.film_transparent = True
scene.render.image_settings.file_format = 'PNG'; scene.render.image_settings.color_mode = 'RGBA'
scene.view_settings.view_transform = 'Standard'
try: scene.eevee.taa_render_samples = 16
except Exception: pass
NB, NN = 16, 18


def lin(c): return tuple(v ** 2.2 for v in c)
def smooth(u): u = max(0.0, min(1.0, u)); return u * u * (3 - 2 * u)


def reset():
    for o in list(bpy.data.objects): bpy.data.objects.remove(o, do_unlink=True)
    for m in list(bpy.data.materials): bpy.data.materials.remove(m)
    for d in (bpy.data.meshes, bpy.data.curves, bpy.data.metaballs):
        for x in list(d): d.remove(x)
    cd = bpy.data.cameras.new('cam'); cd.type = 'ORTHO'
    cam = bpy.data.objects.new('cam', cd); scene.collection.objects.link(cam); scene.camera = cam; cam.location = (0, 0, 10)
    sun = bpy.data.objects.new('sun', bpy.data.lights.new('sun', 'SUN')); scene.collection.objects.link(sun)
    sun.data.energy = 3; sun.rotation_euler = (math.radians(35), math.radians(-30), 0)
    scene.world = bpy.data.worlds.new('w'); scene.world.use_nodes = True; scene.world.node_tree.nodes['Background'].inputs[1].default_value = 0.45
    return cd


def toon(name, color, shade, spec=0.6, alpha=1.0):
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; nt.nodes.clear(); N = nt.nodes.new; L = nt.links.new
    out = N('ShaderNodeOutputMaterial'); diff = N('ShaderNodeBsdfDiffuse'); rgb = N('ShaderNodeShaderToRGB'); ramp = N('ShaderNodeValToRGB')
    ramp.color_ramp.interpolation = 'EASE'; ramp.color_ramp.elements[0].position = 0.3; ramp.color_ramp.elements[1].position = 0.5
    ramp.color_ramp.elements[0].color = (*lin(shade), 1); ramp.color_ramp.elements[1].color = (*lin(color), 1)
    L(diff.outputs[0], rgb.inputs[0]); L(rgb.outputs['Color'], ramp.inputs['Fac'])
    gl = N('ShaderNodeBsdfGlossy'); gl.inputs['Roughness'].default_value = 0.2; g2 = N('ShaderNodeShaderToRGB'); gr = N('ShaderNodeValToRGB')
    gr.color_ramp.elements[0].position = 0.7; gr.color_ramp.elements[1].position = 0.85
    add = N('ShaderNodeMix'); add.data_type = 'RGBA'; add.blend_type = 'ADD'; add.inputs['B'].default_value = (spec, spec, spec, 1)
    L(gl.outputs[0], g2.inputs[0]); L(g2.outputs['Color'], gr.inputs['Fac']); L(ramp.outputs['Color'], add.inputs['A']); L(gr.outputs['Color'], add.inputs['Factor'])
    em = N('ShaderNodeEmission'); L(add.outputs['Result'], em.inputs['Color'])
    if alpha < 1:
        cl = N('ShaderNodeBsdfTransparent'); mx = N('ShaderNodeMixShader'); mx.inputs['Fac'].default_value = alpha
        L(cl.outputs[0], mx.inputs[1]); L(em.outputs[0], mx.inputs[2]); L(mx.outputs[0], out.inputs['Surface'])
        try: m.surface_render_method = 'BLENDED'
        except Exception: pass
    else: L(em.outputs[0], out.inputs['Surface'])
    return m


def glow(name, color, strength=1.0, alpha=1.0):
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; nt.nodes.clear()
    out = nt.nodes.new('ShaderNodeOutputMaterial'); em = nt.nodes.new('ShaderNodeEmission')
    em.inputs['Color'].default_value = (*lin(color), 1); em.inputs['Strength'].default_value = strength
    if alpha < 1:
        cl = nt.nodes.new('ShaderNodeBsdfTransparent'); mx = nt.nodes.new('ShaderNodeMixShader'); mx.inputs['Fac'].default_value = alpha
        nt.links.new(cl.outputs[0], mx.inputs[1]); nt.links.new(em.outputs[0], mx.inputs[2]); nt.links.new(mx.outputs[0], out.inputs['Surface'])
        try: m.surface_render_method = 'BLENDED'
        except Exception: pass
    else: nt.links.new(em.outputs[0], out.inputs['Surface'])
    return m


def mesh(name, verts, faces, mat):
    me = bpy.data.meshes.new(name); me.from_pydata(verts, [], faces); me.update()
    o = bpy.data.objects.new(name, me); scene.collection.objects.link(o); o.data.materials.append(mat); return o


def prim(op, mat, **kw):
    getattr(bpy.ops.mesh, op)(**kw); o = bpy.context.object; o.data.materials.append(mat); return o


def curve(name, mat, bevel, pts_list, fill_caps=True, extrude=0.0):
    d = bpy.data.curves.new(name, 'CURVE'); d.dimensions = '3D'; d.bevel_depth = bevel; d.bevel_resolution = 3; d.extrude = extrude; d.use_fill_caps = fill_caps
    for pts in pts_list:
        sp = d.splines.new('POLY'); sp.points.add(len(pts) - 1)
        for i, p in enumerate(pts): sp.points[i].co = (p[0], p[1], p[2] if len(p) > 2 else 0, 1); sp.points[i].radius = p[3] if len(p) > 3 else 1
    o = bpy.data.objects.new(name, d); scene.collection.objects.link(o); d.materials.append(mat); return o


def balls(name, mat, items, res=0.03, thr=0.6):
    d = bpy.data.metaballs.new(name); d.resolution = res; d.render_resolution = res; d.threshold = thr
    o = bpy.data.objects.new(name, d); scene.collection.objects.link(o); d.materials.append(mat)
    for x, y, r in items:
        if r <= 0.004: continue
        e = d.elements.new(); e.co = (x, y, 0); e.radius = r * 2
    return o


def shoot(cd, name, kind, f):
    w, h, ortho = (512, 128, 4.0) if kind == 'beam' else (192, 192, 2.0)
    scene.render.resolution_x, scene.render.resolution_y, scene.render.resolution_percentage = w, h, 100
    cd.ortho_scale = ortho; scene.render.filepath = os.path.join(OUT, f'{name}_{kind}_{f:02d}.png'); bpy.ops.render.render(write_still=True)


def wrapx(x): return ((x + 2) % 4) - 2


def flow(n, seed):
    rng = random.Random(seed); return [dict(x=rng.uniform(-2, 2), y=rng.uniform(-0.25, 0.25), s=rng.uniform(0.7, 1.2), p=rng.uniform(0, TAU), k=i) for i in range(n)]


def burst(n, seed):
    rng = random.Random(seed); return [dict(a=rng.uniform(0, TAU), v=rng.uniform(0.55, 1.0), s=rng.uniform(0.7, 1.2), p=rng.uniform(0, TAU), k=i) for i in range(n)]


def radial(e, f, reach=0.85):
    """Where a burst element is at frame f (of NN): fast out, slowing, fading."""
    u = f / (NN - 1); d = reach * e['v'] * (1 - (1 - u) ** 2.2)
    return math.cos(e['a']) * d, math.sin(e['a']) * d, (1 - smooth((u - 0.45) / 0.55))


# ───────────────────────── element
def fire(cd):
    def tongue(name, x, y, s, h, mat, z):
        pts = [(x - 0.12 * s, y, z), (x + 0.12 * s, y, z)]
        for i in range(1, 7):
            u = i / 6; wd = 0.12 * s * (1 - u) ** 0.8; ox = 0.05 * s * math.sin(u * 4 + h * 3)
            pts.insert(len(pts) // 2, (x - wd + ox, y + h * u, z)); pts.insert(len(pts) // 2 + 1, (x + wd + ox, y + h * u, z))
        verts = [(x, y, z)] + [p for p in pts]
        return mesh(name, verts, [tuple(range(1, len(verts)))], mat)
    outer, inner = glow('fo', (1.0, 0.42, 0.08)), glow('fi', (1.0, 0.86, 0.35))
    E = flow(18, 1)
    for f in range(NB):
        for o in [o for o in bpy.data.objects if o.name.startswith('t')]: bpy.data.objects.remove(o, do_unlink=True)
        for e in E:
            x = wrapx(e['x'] + 4 * f / NB)
            h = 0.32 * e['s'] * (0.75 + 0.25 * math.sin(TAU * f / NB * 2 + e['p']))
            for dx in (0, 4, -4):
                if abs(x + dx) > 2.4: continue
                tongue(f't{e["k"]}o{dx}', x + dx, -0.18 + e['y'] * 0.2, e['s'], h, outer, 0)
                tongue(f't{e["k"]}i{dx}', x + dx, -0.17 + e['y'] * 0.2, e['s'] * 0.55, h * 0.6, inner, 0.01)
        shoot(cd, 'fire', 'beam', f)
    B = burst(14, 2)
    for f in range(NN):
        for o in [o for o in bpy.data.objects if o.name.startswith('t')]: bpy.data.objects.remove(o, do_unlink=True)
        for e in B:
            x, y, k = radial(e, f, 0.7)
            if k < 0.03: continue
            tongue(f't{e["k"]}o', x, y - 0.1, e['s'] * k, 0.35 * k * e['s'], outer, 0)
            tongue(f't{e["k"]}i', x, y - 0.09, e['s'] * 0.55 * k, 0.2 * k * e['s'], inner, 0.01)
        shoot(cd, 'fire', 'node', f)


def water(cd):
    mat = toon('water', (0.45, 0.82, 1.0), (0.12, 0.42, 0.78), 0.0, 0.92)   # no gloss: on metaballs it streaks
    E = flow(26, 3)
    for f in range(NB):
        for o in [o for o in bpy.data.objects if o.name.startswith('w')]: bpy.data.objects.remove(o, do_unlink=True)
        items = []
        for e in E:
            x = wrapx(e['x'] + 4 * f / NB)
            for dx in (0, 4, -4):
                items.append((x + dx, 0.08 * math.sin(TAU * (x + dx) / 2 + e['p']) + e['y'] * 0.25, 0.1 * e['s']))
        balls('w', mat, items, 0.012); shoot(cd, 'water', 'beam', f)
    B = burst(16, 4)
    for f in range(NN):
        for o in [o for o in bpy.data.objects if o.name.startswith('w')]: bpy.data.objects.remove(o, do_unlink=True)
        items = []
        for e in B:
            x, y, k = radial(e, f, 0.8); items.append((x, y - 0.25 * (f / NN) ** 2, 0.11 * e['s'] * k))
        items.append((0, 0, 0.22 * (1 - smooth(f / 8))))
        balls('w', mat, items, 0.01); shoot(cd, 'water', 'node', f)


def ice(cd):
    mat = toon('ice', (0.86, 0.97, 1.0), (0.45, 0.72, 0.92), 1.0, 0.9)
    def shard(name, x, y, ang, L, w):
        c, s = math.cos(ang), math.sin(ang)
        tip = (x + c * L, y + s * L, 0.05); l = (x - s * w, y + c * w, 0); r = (x + s * w, y - c * w, 0); top = (x + c * L * 0.3, y + s * L * 0.3, 0.12)
        return mesh(name, [tip, l, r, top], [(0, 1, 3), (0, 3, 2), (1, 2, 3), (0, 2, 1)], mat)
    rng = random.Random(5); S = [(rng.uniform(-2, 2), rng.uniform(-0.6, 0.6) + math.pi / 2 * rng.choice((1, -1)), rng.uniform(0.18, 0.38), rng.uniform(0, TAU)) for _ in range(20)]
    for f in range(NB):
        for o in [o for o in bpy.data.objects if o.name.startswith('s')]: bpy.data.objects.remove(o, do_unlink=True)
        mesh('spine', [(-2.5, -0.03, 0), (2.5, -0.03, 0), (2.5, 0.03, 0), (-2.5, 0.03, 0)], [(0, 1, 2, 3)], mat)
        for i, (x, a, L, p) in enumerate(S):
            for dx in (0, 4, -4):
                shard(f's{i}{dx}', x + dx, 0, a, L * (0.9 + 0.1 * math.sin(TAU * f / NB + p)), 0.05)
        shoot(cd, 'ice', 'beam', f)
    B = burst(12, 6)
    for f in range(NN):
        for o in [o for o in bpy.data.objects if o.name.startswith('s')]: bpy.data.objects.remove(o, do_unlink=True)
        grow = smooth(f / 6); fade = 1 - smooth((f - 11) / 6)
        for e in B:                                          # a cluster growing UP out of the cell (not a radial star)
            a = math.pi / 2 + (e['a'] / TAU - 0.5) * 1.3
            shard(f's{e["k"]}', (e['a'] / TAU - 0.5) * 0.5, -0.55, a, 0.95 * e['v'] * grow * (0.5 + 0.5 * fade), 0.09 * e['s'] * fade + 0.001)
        shoot(cd, 'ice', 'node', f)


# ───────────────────────── object
def chain(cd):
    mat = toon('steel', (0.82, 0.84, 0.88), (0.35, 0.38, 0.45), 1.0)
    for f in range(NB):
        for o in [o for o in bpy.data.objects if o.name.startswith('Torus')]: bpy.data.objects.remove(o, do_unlink=True)
        shift = 0.5 * f / NB                                   # 8 links per tile, two link spacings per... one spacing per loop
        for i in range(-1, 10):
            x = -2 + i * 0.5 + shift
            o = prim('primitive_torus_add', mat, major_radius=0.2, minor_radius=0.045, major_segments=24, minor_segments=8, location=(x, 0, 0))
            o.scale = (1.35, 0.85, 1); o.rotation_euler = (math.pi / 2 if i % 2 else 0, 0, 0)
        shoot(cd, 'chain', 'beam', f)
    B = burst(8, 7)
    for f in range(NN):
        for o in [o for o in bpy.data.objects if o.name.startswith('Torus')]: bpy.data.objects.remove(o, do_unlink=True)
        for e in B:
            x, y, k = radial(e, f, 0.75)
            if k < 0.05: continue
            o = prim('primitive_torus_add', mat, major_radius=0.13 * e['s'] * k, minor_radius=0.032 * k, major_segments=20, minor_segments=8, location=(x, y, 0))
            o.rotation_euler = (e['p'] + f * 0.4, e['a'], 0)
        shoot(cd, 'chain', 'node', f)


def coins(cd):
    gold = toon('gold', (1.0, 0.82, 0.3), (0.72, 0.45, 0.1), 1.0)
    for f in range(NB):
        for o in [o for o in bpy.data.objects if o.name.startswith('Cyl')]: bpy.data.objects.remove(o, do_unlink=True)
        for i in range(8):
            x = -1.75 + i * 0.5
            o = prim('primitive_cylinder_add', gold, radius=0.17, depth=0.04, vertices=28, location=(x, 0.03 * math.sin(TAU * (f / NB) + i), 0))
            o.rotation_euler = (0, TAU * (f / NB) + i * TAU / 8, 0)     # each coin flips face-on to edge-on, a wave down the row
        shoot(cd, 'coins', 'beam', f)
    B = burst(10, 8)
    for f in range(NN):
        for o in [o for o in bpy.data.objects if o.name.startswith('Cyl')]: bpy.data.objects.remove(o, do_unlink=True)
        for e in B:
            x, y, k = radial(e, f, 0.8)
            if k < 0.05: continue
            o = prim('primitive_cylinder_add', gold, radius=0.13 * e['s'], depth=0.03, vertices=24, location=(x, y + 0.5 * math.sin(math.pi * f / NN) * e['v'] * 0.6, 0))
            o.rotation_euler = (0, e['p'] + f * 0.6, 0); o.scale = (k, k, k)
        shoot(cd, 'coins', 'node', f)


def rope(cd):
    a, b = toon('ropeA', (0.86, 0.68, 0.42), (0.5, 0.34, 0.18), 0.2), toon('ropeB', (0.78, 0.58, 0.34), (0.44, 0.28, 0.14), 0.2)
    for f in range(NB):
        for o in [o for o in bpy.data.objects if o.name.startswith('strand')]: bpy.data.objects.remove(o, do_unlink=True)
        ph = TAU * f / NB
        for k, m in ((0, a), (1, b), (2, a)):
            pts = [(x, 0.07 * math.cos(x * TAU / 0.5 + k * TAU / 3 + ph), 0.07 * math.sin(x * TAU / 0.5 + k * TAU / 3 + ph)) for x in [-2.2 + i * 0.02 for i in range(221)]]
            curve(f'strand{k}', m, 0.055, [pts])
        shoot(cd, 'rope', 'beam', f)
    for f in range(NN):
        for o in [o for o in bpy.data.objects if o.name.startswith('strand')]: bpy.data.objects.remove(o, do_unlink=True)
        un = smooth(f / 10); fade = 1 - smooth((f - 12) / 6)
        pts = [(math.cos(t) * (0.08 + 0.075 * t) * (1 + un * 0.3), math.sin(t) * (0.08 + 0.075 * t) * (1 + un * 0.3), 0, fade) for t in [i * 0.08 for i in range(int(30 + 90 * un))]]
        if len(pts) > 2: curve('strand', a, 0.06, [pts])
        shoot(cd, 'rope', 'node', f)


# ───────────────────────── nature
def leaf_mesh(name, x, y, ang, s, mat):
    c, sn = math.cos(ang), math.sin(ang); pts = []
    for i in range(13):
        u = i / 12; w = math.sin(math.pi * u) * 0.08 * s
        pts.append((u * 0.26 * s, w));
    pts += [(u * 0.26 * s, -math.sin(math.pi * u) * 0.08 * s) for u in [i / 12 for i in range(11, 0, -1)]]
    verts = [(x + px * c - py * sn, y + px * sn + py * c, 0.01) for px, py in pts]
    return mesh(name, verts, [tuple(range(len(verts)))], mat)


def vine(cd):
    stem, leaf = toon('stem', (0.42, 0.66, 0.24), (0.2, 0.38, 0.12), 0.2), toon('leaf', (0.5, 0.82, 0.32), (0.22, 0.5, 0.16), 0.3)
    for f in range(NB):
        for o in list(bpy.data.objects):
            if o.name.startswith(('stem', 'leaf')): bpy.data.objects.remove(o, do_unlink=True)
        ph = TAU * f / NB
        y = lambda x: 0.12 * math.sin(x * TAU / 2)
        curve('stem', stem, 0.03, [[(x, y(x), 0) for x in [-2.2 + i * 0.04 for i in range(111)]]])
        for i in range(8):
            x = -1.75 + i * 0.5; side = 1 if i % 2 else -1
            leaf_mesh(f'leaf{i}', x, y(x), side * (math.pi / 2.6) + 0.15 * math.sin(ph + i), 1.0, leaf)
        shoot(cd, 'vine', 'beam', f)
    petal = toon('bloom', (1.0, 0.72, 0.82), (0.86, 0.4, 0.56), 0.4)
    for f in range(NN):
        for o in list(bpy.data.objects):
            if o.name.startswith(('stem', 'leaf', 'p')): bpy.data.objects.remove(o, do_unlink=True)
        op = smooth(f / 9); fade = 1 - smooth((f - 12) / 6)
        for i in range(6):
            leaf_mesh(f'p{i}', 0, 0, i * TAU / 6 + 0.3, (0.6 + 1.4 * op) * fade + 0.01, petal)
        prim('primitive_uv_sphere_add', toon('core', (1.0, 0.86, 0.4), (0.8, 0.6, 0.2), 0.3), radius=0.07 * op * fade + 0.001, location=(0, 0, 0.05)).name = 'pc'
        shoot(cd, 'vine', 'node', f)


def petal_mesh(name, x, y, ang, s, mat, z=0):
    c, sn = math.cos(ang), math.sin(ang); pts = []
    for i in range(16):
        t = i / 15 * math.pi; r = 0.09 * s * (0.6 + 0.4 * math.sin(t))
        pts.append((math.cos(t * 2) * r * 0.7, math.sin(t * 2) * r))
    verts = [(x + px * c - py * sn, y + px * sn + py * c, z) for px, py in pts]
    return mesh(name, verts, [tuple(range(len(verts)))], mat)


def petals(cd):
    mats = [toon('pa', (1.0, 0.78, 0.86), (0.88, 0.48, 0.62), 0.3), toon('pb', (1.0, 0.88, 0.92), (0.9, 0.6, 0.72), 0.3)]
    E = flow(22, 9)
    for f in range(NB):
        for o in [o for o in bpy.data.objects if o.name.startswith('pt')]: bpy.data.objects.remove(o, do_unlink=True)
        for e in E:
            x = wrapx(e['x'] + 4 * f / NB)
            for dx in (0, 4, -4):
                if abs(x + dx) > 2.3: continue
                petal_mesh(f'pt{e["k"]}{dx}', x + dx, e['y'] * 0.8 + 0.06 * math.sin(TAU * f / NB * 2 + e['p']), e['p'] + TAU * f / NB, e['s'], mats[e['k'] % 2])
        shoot(cd, 'petals', 'beam', f)
    B = burst(16, 10)
    for f in range(NN):
        for o in [o for o in bpy.data.objects if o.name.startswith('pt')]: bpy.data.objects.remove(o, do_unlink=True)
        for e in B:
            x, y, k = radial(e, f, 0.85)
            if k < 0.05: continue
            petal_mesh(f'pt{e["k"]}', x, y - 0.15 * (f / NN) ** 2, e['p'] + f * 0.3, e['s'] * k, mats[e['k'] % 2])
        shoot(cd, 'petals', 'node', f)


def sand(cd):
    mat = toon('sand', (0.95, 0.8, 0.52), (0.7, 0.5, 0.3), 0.2)
    E = flow(70, 11)
    for f in range(NB):
        for o in [o for o in bpy.data.objects if o.name.startswith('Ico')]: bpy.data.objects.remove(o, do_unlink=True)
        for e in E:
            x = wrapx(e['x'] + 4 * f / NB)
            for dx in (0, 4, -4):
                if abs(x + dx) > 2.1: continue
                prim('primitive_ico_sphere_add', mat, subdivisions=1, radius=0.025 * e['s'], location=(x + dx, e['y'] * 0.45 + 0.04 * math.sin(TAU * (x + dx) / 4 * 2 + e['p']), 0))
        shoot(cd, 'sand', 'beam', f)
    B = burst(40, 12)
    for f in range(NN):
        for o in [o for o in bpy.data.objects if o.name.startswith('Ico')]: bpy.data.objects.remove(o, do_unlink=True)
        for e in B:
            x, y, k = radial(e, f, 0.9)
            if k < 0.05: continue
            prim('primitive_ico_sphere_add', mat, subdivisions=1, radius=0.03 * e['s'] * (0.5 + 0.5 * k), location=(x, y * 0.6 - 0.3 * (f / NN) ** 2, 0))
        shoot(cd, 'sand', 'node', f)


# ───────────────────────── drawn
def neon(cd):
    core = glow('neon', (1, 1, 1), 1.0)
    for f in range(NB):
        for o in [o for o in bpy.data.objects if o.name.startswith('tube')]: bpy.data.objects.remove(o, do_unlink=True)
        hum = 0.96 + 0.04 * math.sin(TAU * f / NB * 4)
        curve('tube', core, 0.03 * hum, [[(x, 0, 0) for x in (-2.2, 2.2)]])
        shoot(cd, 'neon', 'beam', f)
    for f in range(NN):
        for o in [o for o in bpy.data.objects if o.name.startswith('tube')]: bpy.data.objects.remove(o, do_unlink=True)
        on = 1.0 if f in (1, 3, 4) or f >= 6 else 0.0          # it flickers on, like a tube striking
        fade = 1 - smooth((f - 11) / 6)
        if on and fade > 0.02:
            # a short sign-tube flourish under the cell (an open wave, not a ring: closed rings read as cheap)
            pts = [(x, -0.45 + 0.08 * math.sin(x * 7), 0, fade) for x in [-0.55 + i * 0.022 for i in range(51)]]
            curve('tube', core, 0.03, [pts])
        shoot(cd, 'neon', 'node', f)


def ink(cd):
    mat = toon('ink', (0.12, 0.11, 0.13), (0.04, 0.04, 0.05), 0.0)
    rng = random.Random(13); R = [rng.uniform(0.7, 1.3) for _ in range(81)]
    for f in range(NB):
        for o in [o for o in bpy.data.objects if o.name.startswith('ink')]: bpy.data.objects.remove(o, do_unlink=True)
        items = [(-2.2 + i * 0.055, 0.03 * math.sin(i * 0.37), 0.085 * R[i] * (1 + 0.04 * math.sin(TAU * f / NB + i))) for i in range(81)]
        balls('ink', mat, items, 0.02, 0.6)
        shoot(cd, 'ink', 'beam', f)
    B = burst(14, 14)
    for f in range(NN):
        for o in [o for o in bpy.data.objects if o.name.startswith('ink')]: bpy.data.objects.remove(o, do_unlink=True)
        spread = smooth(f / 5); fade = 1 - smooth((f - 12) / 6)
        items = [(0, 0, 0.26 * spread * fade)]
        for e in B:
            d = 0.25 + 0.4 * e['v'] * spread
            items.append((math.cos(e['a']) * d, math.sin(e['a']) * d, 0.06 * e['s'] * spread * fade))
        balls('ink', mat, items, 0.015, 0.6)
        shoot(cd, 'ink', 'node', f)


def chalk(cd):
    mat = toon('chalk', (0.97, 0.96, 0.93), (0.82, 0.8, 0.76), 0.0, 0.85)
    rng = random.Random(15); G = [(rng.uniform(-2.2, 2.2), rng.gauss(0, 0.035), rng.uniform(0.012, 0.03)) for _ in range(900)]
    for f in range(NB):
        for o in [o for o in bpy.data.objects if o.name.startswith('chalk')]: bpy.data.objects.remove(o, do_unlink=True)
        jit = random.Random(f % 4)                              # the grain re-draws on fours: hand-drawn boil
        verts, faces = [], []
        for x, y, s in G:
            x += jit.uniform(-0.006, 0.006); y += jit.uniform(-0.006, 0.006); b = len(verts)
            verts += [(x - s, y - s * 0.6, 0), (x + s, y - s * 0.6, 0), (x + s, y + s * 0.6, 0), (x - s, y + s * 0.6, 0)]; faces.append((b, b + 1, b + 2, b + 3))
        mesh('chalk', verts, faces, mat)
        shoot(cd, 'chalk', 'beam', f)
    B = burst(120, 16)
    for e in B: e['v'] = random.Random(e['k'] * 7).uniform(0.1, 1.0) ** 1.5      # a puff, not a ring
    for f in range(NN):
        for o in [o for o in bpy.data.objects if o.name.startswith('chalk')]: bpy.data.objects.remove(o, do_unlink=True)
        verts, faces = [], []
        for e in B:
            x, y, k = radial(e, f, 0.75)
            if k < 0.05: continue
            s = 0.02 * e['s'] * k; b = len(verts); y -= 0.2 * (f / NN) ** 2
            verts += [(x - s, y - s, 0), (x + s, y - s, 0), (x + s, y + s, 0), (x - s, y + s, 0)]; faces.append((b, b + 1, b + 2, b + 3))
        if verts: mesh('chalk', verts, faces, mat)
        shoot(cd, 'chalk', 'node', f)


STYLES = dict(fire=fire, water=water, ice=ice, chain=chain, coins=coins, rope=rope, vine=vine, petals=petals, sand=sand, neon=neon, ink=ink, chalk=chalk)
for name, fn in STYLES.items():
    if ONLY and name not in ONLY: continue
    cd = reset(); fn(cd); print('STYLE_DONE', name)
