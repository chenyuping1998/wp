"""The WILD conversion's cover and landing, rendered in Blender from each game's own art (run headless):

    E:/Blender/blender.exe -b --factory-startup --python tools/blender-fx/render_cover_reveal.py -- <app dir> <work dir> <style>

style:
  curtain  Gallery Night (2026-11-27). The hall's velvet (gn_drape_l/r, cut from the background's curtains) as two
           hanging cloth meshes pinned along the top: frame 0 drawn shut with soft folds, the last gathered to the
           sides in deep folds, the hems trailing the tops as they go. 16 frames, 1.2 cells across, 256 px.
  shield   Fjord Saga. A longhouse wall shield (wall_shield_1-3) as a domed disc flung up off the card in 3-D: it
           lifts toward the camera, tips back over its top edge and spins a little as it leaves; the dome catches
           the light as it turns. Frame 0 is the flat shield at rest. 16 frames, 2.4 cells across, 384 px, x3.
  splash   Spray Monkey. Wet paint thrown off a new WILD as it lands: round drops in the three paint colours
           (metaballs, so they pull into blobs and strings) flung outward from the card's edge, stretched along
           their path, falling and shrinking. No sparkle: soft toon light and one low gloss. 14 frames, 2.4 cells,
           320 px.

Shading is the art itself (Non-Color in, Raw out, as render_card_morph) multiplied by a light term from the mesh
normal — amb + dif * max(0, N.L) — set so a flat face toward the camera keeps the art's own colours. That is what
puts the folds, the dome and the drops in relief without moving the game's palette.

Writes <work>/<name>/f_00.png ...; pack_cover_reveal.py packs them into <app>/static/assets/sprites/wildAlchemyFx.
"""
import bpy, bmesh, math, random, sys
from pathlib import Path
from mathutils import Vector

args = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
APP, WORK, STYLE = Path(args[0]), Path(args[1]), args[2]
FX = APP / 'static/assets/sprites/wildAlchemyFx'
BG = APP / 'static/assets/artBriefMotion/mg/images'
scene = bpy.context.scene
LIGHT = Vector((-0.45, 0.55, 0.7)).normalized()


def reset(px, field, persp=False):
    for o in list(bpy.data.objects):
        bpy.data.objects.remove(o, do_unlink=True)
    for m in list(bpy.data.materials):
        bpy.data.materials.remove(m)
    for m in list(bpy.data.meshes):
        bpy.data.meshes.remove(m)
    scene.render.engine = 'BLENDER_EEVEE'
    scene.render.film_transparent = True
    scene.render.image_settings.file_format = 'PNG'
    scene.render.image_settings.color_mode = 'RGBA'
    scene.render.image_settings.color_depth = '8'
    scene.view_settings.view_transform = 'Raw'
    scene.view_settings.look = 'None'
    try:
        scene.eevee.taa_render_samples = 32
    except Exception:
        pass
    scene.world = bpy.data.worlds.new('none')
    scene.world.use_nodes = True
    scene.world.node_tree.nodes['Background'].inputs[0].default_value = (0, 0, 0, 1)
    scene.render.resolution_x = scene.render.resolution_y = px
    scene.render.resolution_percentage = 100
    cd = bpy.data.cameras.new('cam')
    cam = bpy.data.objects.new('cam', cd)
    scene.collection.objects.link(cam)
    scene.camera = cam
    if persp:
        cd.lens = 50
        cd.sensor_width = 36
        cd.sensor_fit = 'HORIZONTAL'
        cam.location = (0, 0, (field / 2) / math.tan(math.atan(18 / 50)))
    else:
        cd.type = 'ORTHO'
        cd.ortho_scale = field
        cam.location = (0, 0, 5)
    cd.clip_end = 100


def shaded(name, img=None, color=None, amb=0.62, dif=0.55, gloss=0.0, soft=0.0):
    """emission = art * (amb + dif * max(0, N.L)) [+ gloss * spec], alpha from the art"""
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    try:
        m.surface_render_method = 'BLENDED'
    except Exception:
        pass
    nt = m.node_tree
    nt.nodes.clear()
    L = nt.links
    out = nt.nodes.new('ShaderNodeOutputMaterial')
    geo = nt.nodes.new('ShaderNodeNewGeometry')
    dot = nt.nodes.new('ShaderNodeVectorMath'); dot.operation = 'DOT_PRODUCT'
    L.new(geo.outputs['Normal'], dot.inputs[0])
    dot.inputs[1].default_value = tuple(LIGHT)
    mx = nt.nodes.new('ShaderNodeMath'); mx.operation = 'MAXIMUM'; mx.inputs[1].default_value = 0.0
    L.new(dot.outputs['Value'], mx.inputs[0])
    lit = nt.nodes.new('ShaderNodeMath'); lit.operation = 'MULTIPLY_ADD'
    lit.inputs[1].default_value = dif; lit.inputs[2].default_value = amb
    L.new(mx.outputs[0], lit.inputs[0])
    if img is not None:
        img.colorspace_settings.name = 'Non-Color'
        tex = nt.nodes.new('ShaderNodeTexImage'); tex.image = img; tex.interpolation = 'Cubic'
        tex.extension = 'CLIP'
        col_out, alpha_out = tex.outputs['Color'], tex.outputs['Alpha']
    else:
        rgb = nt.nodes.new('ShaderNodeRGB'); rgb.outputs[0].default_value = (*color, 1)
        col_out, alpha_out = rgb.outputs[0], None
    mul = nt.nodes.new('ShaderNodeVectorMath'); mul.operation = 'SCALE'
    L.new(col_out, mul.inputs[0]); L.new(lit.outputs[0], mul.inputs['Scale'])
    col = mul.outputs[0]
    if gloss > 0:
        # a low, broad gloss toward the light (wet paint), not a sparkle
        hv = (LIGHT + Vector((0, 0, 1))).normalized()
        d2 = nt.nodes.new('ShaderNodeVectorMath'); d2.operation = 'DOT_PRODUCT'
        L.new(geo.outputs['Normal'], d2.inputs[0]); d2.inputs[1].default_value = tuple(hv)
        m2 = nt.nodes.new('ShaderNodeMath'); m2.operation = 'MAXIMUM'; m2.inputs[1].default_value = 0.0
        L.new(d2.outputs['Value'], m2.inputs[0])
        pw = nt.nodes.new('ShaderNodeMath'); pw.operation = 'POWER'; pw.inputs[1].default_value = 14.0
        L.new(m2.outputs[0], pw.inputs[0])
        sc = nt.nodes.new('ShaderNodeMath'); sc.operation = 'MULTIPLY'; sc.inputs[1].default_value = gloss
        L.new(pw.outputs[0], sc.inputs[0])
        add = nt.nodes.new('ShaderNodeVectorMath'); add.operation = 'ADD'
        L.new(col, add.inputs[0]); L.new(sc.outputs[0], add.inputs[1])
        col = add.outputs[0]
    em = nt.nodes.new('ShaderNodeEmission'); em.inputs['Strength'].default_value = 1.0
    L.new(col, em.inputs['Color'])
    if alpha_out is None and soft > 0:
        # a soft puff: opaque where it faces the camera, thinning to nothing at its rim (N.z falloff)
        sz = nt.nodes.new('ShaderNodeSeparateXYZ'); L.new(geo.outputs['Normal'], sz.inputs[0])
        cz = nt.nodes.new('ShaderNodeMath'); cz.operation = 'MAXIMUM'; cz.inputs[1].default_value = 0.0
        L.new(sz.outputs['Z'], cz.inputs[0])
        pz = nt.nodes.new('ShaderNodeMath'); pz.operation = 'POWER'; pz.inputs[1].default_value = 2.6
        L.new(cz.outputs[0], pz.inputs[0])
        kz = nt.nodes.new('ShaderNodeMath'); kz.operation = 'MULTIPLY'; kz.inputs[1].default_value = soft
        L.new(pz.outputs[0], kz.inputs[0])
        tr = nt.nodes.new('ShaderNodeBsdfTransparent')
        ms = nt.nodes.new('ShaderNodeMixShader')
        L.new(kz.outputs[0], ms.inputs['Fac']); L.new(tr.outputs[0], ms.inputs[1]); L.new(em.outputs[0], ms.inputs[2])
        L.new(ms.outputs[0], out.inputs['Surface'])
    elif alpha_out is None:
        L.new(em.outputs[0], out.inputs['Surface'])
    else:
        tr = nt.nodes.new('ShaderNodeBsdfTransparent')
        ms = nt.nodes.new('ShaderNodeMixShader')
        L.new(alpha_out, ms.inputs['Fac']); L.new(tr.outputs[0], ms.inputs[1]); L.new(em.outputs[0], ms.inputs[2])
        L.new(ms.outputs[0], out.inputs['Surface'])
    return m


def grid(name, nx, ny):
    me = bpy.data.meshes.new(name)
    bm = bmesh.new()
    bm.loops.layers.uv.new('UVMap')
    bmesh.ops.create_grid(bm, x_segments=nx, y_segments=ny, size=0.5, calc_uvs=True)
    bm.to_mesh(me)
    bm.free()
    ob = bpy.data.objects.new(name, me)
    scene.collection.objects.link(ob)
    return ob


def smooth(v):
    v = max(0.0, min(1.0, v))
    return v * v * (3 - 2 * v)


def shot(path):
    scene.render.filepath = str(path)
    bpy.ops.render.render(write_still=True)


# ── curtain ──────────────────────────────────────────────────────────────────────────────────────────────
def curtain():
    FRAMES, FIELD, PX = 16, 1.2, 256
    reset(PX, FIELD)
    halves = []
    for side, file in ((-1, 'gn_drape_l.png'), (1, 'gn_drape_r.png')):
        ob = grid(f'drape{side}', 48, 40)
        ob.data.materials.append(shaded(f'velvet{side}', bpy.data.images.load(str(FX / file)), amb=0.45, dif=0.8))
        # rest positions as (u outer->inner, v bottom->top) from the grid's own UVs
        uv = ob.data.uv_layers.active.data
        uvs = [None] * len(ob.data.vertices)
        for poly in ob.data.polygons:
            for li in poly.loop_indices:
                uvs[ob.data.loops[li].vertex_index] = tuple(uv[li].uv)
        halves.append((side, ob, uvs))
    out = WORK / 'curtain'
    out.mkdir(parents=True, exist_ok=True)
    for f in range(FRAMES):
        o = f / (FRAMES - 1)
        for side, ob, uvs in halves:
            for i, vtx in enumerate(ob.data.vertices):
                iu, v = uvs[i]
                # the image's outer edge is its left for the left half, its right for the right half
                u = iu if side < 0 else 1 - iu
                # the hem trails the rod: the lower the cloth, the later it opens
                ov = smooth((o - 0.3 * (1 - v)) / 0.7)
                width = 0.62 * (1 - 0.76 * ov)
                # accordion: the same cloth packed into less width bunches at the creases and opens on the
                # faces (x along the arc length, k < 1 keeps it in order), and stands out in depth by as much
                # as the width it lost — the faces tip toward and away from the light
                N = 6
                k = 0.85 * ov
                x = -0.5 + width * (u - k * math.sin(2 * math.pi * N * u) / (2 * math.pi * N))
                depth = 0.01 + math.sqrt(max(0.0, 0.62 ** 2 - width ** 2)) / (2 * N)
                z = depth * math.cos(2 * math.pi * N * u) * (0.6 + 0.4 * v)
                # the hem swings inward behind the top while it travels, settles at the end
                x += 0.1 * math.sin(math.pi * o) * (1 - v) ** 2 * u
                y = 0.53 - (1 - v) * 1.06
                vtx.co = ((x if side < 0 else -x), y, z)
            ob.data.update()
        shot(out / f'f_{f:02d}.png')


# ── shield ───────────────────────────────────────────────────────────────────────────────────────────────
def shield():
    FRAMES, FIELD, PX = 16, 2.4, 384
    for n in (1, 2, 3):
        reset(PX, FIELD, persp=True)
        ob = grid('shield', 40, 40)
        ob.data.materials.append(shaded('shield', bpy.data.images.load(str(BG / f'wall_shield_{n}.png')), amb=0.66, dif=0.5))
        # a gentle dome: the boss toward the camera, the rim back
        for vtx in ob.data.vertices:
            r2 = (vtx.co.x ** 2 + vtx.co.y ** 2) / 0.25
            vtx.co.z = 0.07 * max(0.0, 1 - r2)
        ob.data.update()
        rnd = random.Random(n * 7)
        turn = rnd.choice((-1, 1))
        out = WORK / f'shield{n}'
        out.mkdir(parents=True, exist_ok=True)
        for f in range(FRAMES):
            u = f / (FRAMES - 1)
            e = 1 - (1 - u) ** 2.2
            s = 1.04 * (1 + 0.22 * math.sin(math.pi * min(1.0, u / 0.7)))
            ob.scale = (s, s, s)
            # up and a little aside, toward the camera first, then away as it tips over
            ob.location = (0.18 * turn * e, 0.95 * e, 0.35 * math.sin(math.pi * min(1.0, u / 0.8)))
            ob.rotation_euler = (-1.25 * e, 0.25 * turn * e, 0.55 * turn * e)
            shot(out / f'f_{f:02d}.png')


# ── splash ───────────────────────────────────────────────────────────────────────────────────────────────
def splash():
    FRAMES, FIELD, PX = 14, 2.4, 320
    reset(PX, FIELD)
    paints = [(1.0, 0.31, 0.545), (0.18, 0.77, 0.9), (1.0, 0.82, 0.25)]
    rnd = random.Random(11)
    groups = []
    for k, rgb in enumerate(paints):
        mb = bpy.data.metaballs.new(f'paint{k}')
        mb.resolution = 0.012
        mb.render_resolution = 0.008
        mb.threshold = 0.5
        ob = bpy.data.objects.new(f'paint{k}', mb)
        scene.collection.objects.link(ob)
        ob.data.materials.append(shaded(f'paint{k}', color=rgb, amb=0.66, dif=0.5, gloss=0.28))
        groups.append(mb)
    drops = []
    n = 11
    for i in range(n):
        a = (i + rnd.uniform(-0.3, 0.3)) / n * math.tau
        speed = rnd.uniform(0.9, 1.45)
        size = rnd.uniform(0.085, 0.13)
        grp = groups[i % 3]
        # each drop: a head and four trailing beads close enough to merge into one teardrop along its path
        els = [grp.elements.new() for _ in range(5)]
        drops.append((a, speed, size, els))
    out = WORK / 'splash'
    out.mkdir(parents=True, exist_ok=True)
    for f in range(FRAMES):
        u = f / (FRAMES - 1)
        t = 0.5 * u
        for a, speed, size, els in drops:
            r0 = 0.5
            # thrown hard, slowed by the air
            d = r0 + 0.42 * speed * (1 - math.exp(-t * 5.5))
            gx, gy = math.cos(a), math.sin(a)
            fall = -0.9 * t * t
            shrink = max(0.0, 1 - u ** 1.6)
            for j, el in enumerate(els):
                lag = j * 0.02 * (1 - 0.55 * u)
                dj = max(r0, d - lag * speed * 2.2)
                el.co = (gx * dj, gy * dj + fall, 0)
                el.radius = size * shrink * (1 - 0.16 * j) * (1.0 if u > 0.02 else 0.0001)
        shot(out / f'f_{f:02d}.png')


# ── splat ────────────────────────────────────────────────────────────────────────────────────────────────
def splat():
    """Spray Monkey's cover (round 29): a blob of paint hits the card and spreads into a splat with fingers
    and a few round satellites, then three drips run down from its lower edge. Rendered WHITE with soft toon
    light and a low gloss; the game tints it with each cell's paint colour (pixi tint multiplies), so one
    sheet serves all three colours. 16 frames, 1.5 cells across, 256 px."""
    FRAMES, FIELD, PX = 16, 1.5, 256
    reset(PX, FIELD)
    mb = bpy.data.metaballs.new('splat')
    mb.resolution = 0.01
    mb.render_resolution = 0.006
    mb.threshold = 0.5
    ob = bpy.data.objects.new('splat', mb)
    scene.collection.objects.link(ob)
    # paint lies flat on the wall: the field is squashed in depth, so only the rims round off in the light
    ob.scale = (1, 1, 0.22)
    ob.data.materials.append(shaded('splat', color=(0.96, 0.96, 0.96), amb=0.78, dif=0.3, gloss=0.16))
    rnd = random.Random(29)
    core = mb.elements.new()
    fingers = []
    for i in range(10):
        a = (i + rnd.uniform(-0.25, 0.25)) / 10 * math.tau
        reach = rnd.uniform(0.36, 0.52)
        fingers.append((a, reach, rnd.uniform(0.08, 0.11), [mb.elements.new() for _ in range(6)]))
    sats = []
    for i in range(4):
        a = rnd.uniform(0, math.tau)
        sats.append((a, rnd.uniform(0.6, 0.68), rnd.uniform(0.05, 0.065), mb.elements.new()))
    drips = []
    for x in (-0.22, 0.04, 0.26):
        drips.append((x + rnd.uniform(-0.04, 0.04), rnd.uniform(0.22, 0.36), [mb.elements.new() for _ in range(14)]))
    out = WORK / 'splat'
    out.mkdir(parents=True, exist_ok=True)
    for f in range(FRAMES):
        u = f / (FRAMES - 1)
        hit = smooth(u / 0.35)          # the blob lands and spreads in the first third
        run = smooth((u - 0.3) / 0.7)   # then the drips run
        # the core: arrives small and round, flattens out wide (a quick overshoot past its rest size)
        core.co = (0, 0, 0)
        core.radius = 0.16 + 0.3 * hit + 0.03 * math.sin(math.pi * min(1.0, u / 0.4))
        for a, reach, size, els in fingers:
            # a continuous tongue: overlapping elements from the body out to its tip, tapering
            for j, el in enumerate(els):
                along = j / (len(els) - 1)
                d = reach * hit * (0.35 + 0.65 * along)
                el.co = (math.cos(a) * d, math.sin(a) * d, 0)
                el.radius = size * (1 - 0.45 * along) * (0.3 + 0.7 * hit)
        for a, d, size, el in sats:
            k = smooth((u - 0.08) / 0.3)
            el.co = (math.cos(a) * d * k, math.sin(a) * d * k, 0)
            el.radius = size * (k > 0.05)
        for x, length, els in drips:
            for j, el in enumerate(els):
                along = j / (len(els) - 1)
                y = -0.3 - length * run * along
                el.co = (x, y, 0)
                # a thin unbroken run (spacing under the radius) with a fat bead at its end
                el.radius = (0.062 if j == len(els) - 1 else 0.042) * (run > 0.02)
        shot(out / f'f_{f:02d}.png')


# ── puff ─────────────────────────────────────────────────────────────────────────────────────────────────
def puff():
    """Gallery Night / Fjord Saga's landing (round 30): a ring of soft puffs breathes out from the card's
    edge as a new WILD lands — museum dust in Gallery Night, frost in Fjord Saga (the game tints the white
    render). Soft-edged (alpha falls off with the surface's turn from the camera), no sparkle, no hard ring.
    14 frames, 2.2 cells across, 288 px."""
    FRAMES, FIELD, PX = 14, 2.2, 288
    reset(PX, FIELD)
    rnd = random.Random(30)
    puffs = []
    mat = shaded('puff', color=(0.97, 0.97, 0.97), amb=0.8, dif=0.25, soft=0.75)
    for i in range(20):
        a = (i + rnd.uniform(-0.3, 0.3)) / 20 * math.tau
        mb = bpy.data.metaballs.new(f'puff{i}')
        mb.resolution = 0.012
        mb.render_resolution = 0.008
        mb.threshold = 0.5
        ob = bpy.data.objects.new(f'puff{i}', mb)
        scene.collection.objects.link(ob)
        ob.data.materials.append(mat)
        els = [mb.elements.new() for _ in range(3)]
        puffs.append((a, rnd.uniform(0.22, 0.36), rnd.uniform(0.11, 0.15), [(rnd.uniform(-0.04, 0.04), rnd.uniform(-0.04, 0.04)) for _ in els], els))
    out = WORK / 'puff'
    out.mkdir(parents=True, exist_ok=True)
    for f in range(FRAMES):
        u = f / (FRAMES - 1)
        go = 1 - math.exp(-u * 4.2)
        for a, reach, size, jit, els in puffs:
            d = 0.52 + reach * go
            for (jx, jy), el in zip(jit, els):
                g = 1 + 1.1 * go
                el.co = (math.cos(a) * d + jx * g, math.sin(a) * d + jy * g + 0.06 * go, 0)
                el.radius = size * (0.5 + 1.1 * go) * (1 if u > 0.0 else 0.001)
        shot(out / f'f_{f:02d}.png')


# ── toonsmoke ────────────────────────────────────────────────────────────────────────────────────────────
def toon_material():
    """2-tone cel shading (lit top / shadow bottom by N.L through a constant ramp) and an EROSION dissolve:
    alpha = noise > erode, with `erode` raised per frame, so the puff breaks up from its thin parts inward
    instead of fading as a whole (the stylized-smoke technique, 2026-11-27 research)."""
    m = bpy.data.materials.new('toonsmoke')
    m.use_nodes = True
    # alpha is all-or-nothing here: dithered (clip-like) with back faces culled — blended transparency drew
    # the inside faces through and striped the shading
    try:
        m.surface_render_method = 'DITHERED'
    except Exception:
        pass
    m.use_backface_culling = True
    nt = m.node_tree
    nt.nodes.clear()
    L = nt.links
    out = nt.nodes.new('ShaderNodeOutputMaterial')
    geo = nt.nodes.new('ShaderNodeNewGeometry')
    dot = nt.nodes.new('ShaderNodeVectorMath'); dot.operation = 'DOT_PRODUCT'
    L.new(geo.outputs['Normal'], dot.inputs[0]); dot.inputs[1].default_value = tuple(LIGHT)
    ramp = nt.nodes.new('ShaderNodeValToRGB')
    ramp.color_ramp.interpolation = 'CONSTANT'
    ramp.color_ramp.elements[0].position = 0.0
    ramp.color_ramp.elements[0].color = (0.6, 0.6, 0.64, 1)
    ramp.color_ramp.elements[1].position = 0.42
    ramp.color_ramp.elements[1].color = (1.0, 1.0, 1.0, 1)
    mid = ramp.color_ramp.elements.new(0.16)
    mid.color = (0.8, 0.8, 0.83, 1)
    L.new(dot.outputs['Value'], ramp.inputs['Fac'])
    em = nt.nodes.new('ShaderNodeEmission'); L.new(ramp.outputs['Color'], em.inputs['Color'])
    tc = nt.nodes.new('ShaderNodeTexCoord')
    noise = nt.nodes.new('ShaderNodeTexNoise'); noise.inputs['Scale'].default_value = 3.2; noise.inputs['Detail'].default_value = 2.0
    L.new(tc.outputs['Object'], noise.inputs['Vector'])
    # the rims go first: what survives is noise weighted toward the parts that face the camera (N.z)
    sz = nt.nodes.new('ShaderNodeSeparateXYZ'); L.new(geo.outputs['Normal'], sz.inputs[0])
    wn = nt.nodes.new('ShaderNodeMath'); wn.operation = 'MULTIPLY'; wn.inputs[1].default_value = 0.6
    L.new(noise.outputs['Fac'], wn.inputs[0])
    wz = nt.nodes.new('ShaderNodeMath'); wz.operation = 'MULTIPLY_ADD'; wz.inputs[1].default_value = 0.4
    L.new(sz.outputs['Z'], wz.inputs[0]); L.new(wn.outputs[0], wz.inputs[2])
    erode = nt.nodes.new('ShaderNodeValue'); erode.name = 'erode'
    gt = nt.nodes.new('ShaderNodeMath'); gt.operation = 'GREATER_THAN'
    L.new(wz.outputs[0], gt.inputs[0]); L.new(erode.outputs[0], gt.inputs[1])
    tr = nt.nodes.new('ShaderNodeBsdfTransparent')
    ms = nt.nodes.new('ShaderNodeMixShader')
    L.new(gt.outputs[0], ms.inputs['Fac']); L.new(tr.outputs[0], ms.inputs[1]); L.new(em.outputs[0], ms.inputs[2])
    L.new(ms.outputs[0], out.inputs['Surface'])
    return m


def toonsmoke():
    """One stylized smoke puff (round 42, user: the smoke looked odd — find how games do it): a clump of
    cloud lobes that bursts out fast (ease-out), drifts up, then erodes away from its thin parts. White and
    grey cel tones; the game tints it and throws several at different sizes and angles. 16 frames, 256 px,
    1.6 units across (the puff at full size fills ~85%)."""
    FRAMES, FIELD, PX = 16, 1.6, 256
    reset(PX, FIELD)
    mb = bpy.data.metaballs.new('smoke')
    mb.resolution = 0.008
    mb.render_resolution = 0.0035
    mb.threshold = 0.8
    ob = bpy.data.objects.new('smoke', mb)
    scene.collection.objects.link(ob)
    mat = toon_material()
    ob.data.materials.append(mat)
    rnd = random.Random(42)
    # distinct cloud lobes: a body and a ring of rounder bumps pushed out to its edge
    lobes = [(0.0, 0.0, 0.36)]
    for i in range(7):
        a = i / 7 * math.tau + rnd.uniform(-0.25, 0.25)
        d = rnd.uniform(0.27, 0.33)
        lobes.append((math.cos(a) * d, math.sin(a) * d * 0.85 + 0.03, rnd.uniform(0.2, 0.26)))
    lobes.append((0.03, 0.27, 0.24))
    els = [mb.elements.new() for _ in lobes]
    nodes = mat.node_tree.nodes
    out = WORK / 'toonsmoke'
    out.mkdir(parents=True, exist_ok=True)
    phases = [rnd.uniform(0, math.tau) for _ in lobes]
    for f in range(FRAMES):
        u = f / (FRAMES - 1)
        grow = 0.35 + 0.65 * (1 - (1 - min(1.0, u / 0.45)) ** 3)
        # 11-27 (user: the smoke needs enough motion): it rises further, the clump turns as it goes, the lobes
        # boil (each swells and shrinks on its own beat and wanders round its place) and drift apart as the
        # puff thins, so the erosion takes a cloud that is already breaking up
        rise = 0.22 * (1 - (1 - u) ** 2)
        turn = 0.45 * u
        spread = 1.12 + 0.14 * u * u
        for (x, y, r), el, ph in zip(lobes, els, phases):
            boil = 1 + 0.12 * math.sin(u * 9.5 + ph)
            wx = 0.025 * math.sin(u * 7 + ph * 1.7)
            wy = 0.025 * math.cos(u * 6 + ph)
            px, py = x * grow * spread + wx, y * grow * spread + wy
            el.co = (px * math.cos(turn) - py * math.sin(turn), px * math.sin(turn) + py * math.cos(turn) + rise, 0)
            el.radius = r * grow * boil
        # erosion starts a third of the way in and eats the whole puff by the last frame
        e = max(0.0, (u - 0.4) / 0.6)
        nodes['erode'].outputs[0].default_value = 0.3 + 0.56 * e ** 1.15 if u > 0.4 else 0.0
        shot(out / f'f_{f:02d}.png')


{'curtain': curtain, 'shield': shield, 'splash': splash, 'splat': splat, 'puff': puff, 'toonsmoke': toonsmoke}[STYLE]()
print('cover reveal done', STYLE, APP.name)
