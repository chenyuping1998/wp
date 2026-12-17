"""The conversion's colour change, rendered in Blender from each game's own card art (run headless):

    E:/Blender/blender.exe -b --factory-startup --python tools/blender-fx/render_card_morph.py -- <app dir> <work dir>

For the Wild Alchemy reskins (2026-11-23, replacing render_card_flip.py's 3-D turn: the user asked for the colour
change to be more refined). A person card turns into its gold WILD IN PLACE, as alchemy: the gold spreads out from
the chest along an organic front (a radial field broken up by noise), a thin warm molten edge rides the front, the
card lifts a little toward the camera and tips while it changes, then settles at the WILD's size. The WILD of each
person is the same figure in gold, so the morph reads as the person turning to gold, not one picture wiping into
another.

Both textures are sampled raw (Non-Color in, Raw view out) so the first frame IS the flat person card at its board
size (0.94 of a cell) and the last IS the flat WILD (1.08); the mix happens in gamma space like the game's own
sampling. No white sweep (the user rejected light sweeps on tiles): the only light is the edge, warm gold.

v2 (2026-11-25): the gold is metal while it forms (a lit metallic layer, strongest on the raised front, moving
with the card's tip), a heat shimmer bends the art at the front, 30 frames at 256 px.

Writes <work>/<h1..h4>/f_00..f_29.png at 256 px covering 1.4 cells; pack_card_flip.py --morph packs them.
"""
import bpy, math, sys
from pathlib import Path

args = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
APP, WORK = Path(args[0]), Path(args[1])
# --style spray (2026-11-26, Spray Monkey): the WILD is SPRAYED on — a diagonal pass with a speckled spray edge
# and pink overspray, no molten metal; default 'gold' is the v2 alchemy morph
# --style frost (2026-11-27, Fjord Saga — user: no two games the same effect): the change comes in as FROST — a
# narrow ice-blue rime front, glassy cold reflections instead of molten gold, no heat shimmer
STYLE = args[args.index('--style') + 1] if '--style' in args else 'gold'
SYMBOLS = APP / 'static/assets/sprites/wildAlchemy/symbols'
FRAMES = 30
PX = 256
COVER = 1.4
CARD, WILD = 0.94, 1.08
scene = bpy.context.scene


def reset():
    for o in list(bpy.data.objects):
        bpy.data.objects.remove(o, do_unlink=True)
    for m in list(bpy.data.materials):
        bpy.data.materials.remove(m)
    scene.render.engine = 'BLENDER_EEVEE'
    scene.render.film_transparent = True
    scene.render.image_settings.file_format = 'PNG'
    scene.render.image_settings.color_mode = 'RGBA'
    scene.view_settings.view_transform = 'Raw'
    scene.view_settings.look = 'None'
    try:
        scene.eevee.taa_render_samples = 32
    except Exception:
        pass
    scene.world = bpy.data.worlds.new('none')
    scene.world.use_nodes = True
    scene.world.node_tree.nodes['Background'].inputs[0].default_value = (0, 0, 0, 1)
    scene.render.resolution_x = scene.render.resolution_y = PX
    scene.render.resolution_percentage = 100


def node(nt, kind, **inputs):
    n = nt.nodes.new(kind)
    for k, v in inputs.items():
        n.inputs[k].default_value = v
    return n


def morph_material(front_img, back_img, seed):
    """mix(person, wild) by a front over a radial+noise field; a warm edge on the front; strengths set per frame"""
    m = bpy.data.materials.new('morph')
    m.use_nodes = True
    nt = m.node_tree
    nt.nodes.clear()
    out = nt.nodes.new('ShaderNodeOutputMaterial')
    tc = nt.nodes.new('ShaderNodeTexCoord')
    texs = []
    for img in (front_img, back_img):
        img.colorspace_settings.name = 'Non-Color'
        t = nt.nodes.new('ShaderNodeTexImage')
        t.image = img
        t.interpolation = 'Cubic'
        texs.append(t)
    # field: distance from the chest (u 0.5, v 0.42 from the bottom), broken up by noise
    sep = nt.nodes.new('ShaderNodeSeparateXYZ')
    nt.links.new(tc.outputs['UV'], sep.inputs[0])
    dx = node(nt, 'ShaderNodeMath'); dx.operation = 'SUBTRACT'; dx.inputs[1].default_value = 0.5
    nt.links.new(sep.outputs['X'], dx.inputs[0])
    dy = node(nt, 'ShaderNodeMath'); dy.operation = 'SUBTRACT'; dy.inputs[1].default_value = 0.42
    nt.links.new(sep.outputs['Y'], dy.inputs[0])
    comb = nt.nodes.new('ShaderNodeCombineXYZ')
    nt.links.new(dx.outputs[0], comb.inputs['X']); nt.links.new(dy.outputs[0], comb.inputs['Y'])
    ln = nt.nodes.new('ShaderNodeVectorMath'); ln.operation = 'LENGTH'
    nt.links.new(comb.outputs[0], ln.inputs[0])
    noise = nt.nodes.new('ShaderNodeTexNoise')
    noise.inputs['Scale'].default_value = 5.5
    noise.inputs['Detail'].default_value = 2.0
    noise.inputs['Roughness'].default_value = 0.55
    try:
        noise.inputs['W'].default_value = seed
        noise.noise_dimensions = '4D'
    except Exception:
        pass
    nt.links.new(tc.outputs['UV'], noise.inputs['Vector'])
    # field = 1.05 * radius + 0.32 * (noise - 0.5)
    r = node(nt, 'ShaderNodeMath'); r.operation = 'MULTIPLY'; r.inputs[1].default_value = 1.05
    nt.links.new(ln.outputs['Value'], r.inputs[0])
    if STYLE == 'spray':
        # a spray pass: left to right, a little downward (x * 0.85 + (1 - y) * 0.3), the edge broken into dots
        sx = node(nt, 'ShaderNodeMath'); sx.operation = 'MULTIPLY'; sx.inputs[1].default_value = 0.85
        nt.links.new(sep.outputs['X'], sx.inputs[0])
        sy = node(nt, 'ShaderNodeMath'); sy.operation = 'MULTIPLY_ADD'; sy.inputs[1].default_value = -0.3; sy.inputs[2].default_value = 0.3
        nt.links.new(sep.outputs['Y'], sy.inputs[0])
        r = node(nt, 'ShaderNodeMath'); r.operation = 'ADD'
        nt.links.new(sx.outputs[0], r.inputs[0]); nt.links.new(sy.outputs[0], r.inputs[1])
        speck = nt.nodes.new('ShaderNodeTexNoise'); speck.inputs['Scale'].default_value = 90.0; speck.inputs['Detail'].default_value = 0.0
        nt.links.new(tc.outputs['UV'], speck.inputs['Vector'])
        sp = node(nt, 'ShaderNodeMath'); sp.operation = 'MULTIPLY_ADD'; sp.inputs[1].default_value = 0.3; sp.inputs[2].default_value = -0.15
        nt.links.new(speck.outputs['Fac'], sp.inputs[0])
        r2 = node(nt, 'ShaderNodeMath'); r2.operation = 'ADD'
        nt.links.new(r.outputs[0], r2.inputs[0]); nt.links.new(sp.outputs[0], r2.inputs[1])
        r = r2
    nz = node(nt, 'ShaderNodeMath'); nz.operation = 'MULTIPLY_ADD'; nz.inputs[1].default_value = 0.32; nz.inputs[2].default_value = -0.16
    nt.links.new(noise.outputs['Fac'], nz.inputs[0])
    field = node(nt, 'ShaderNodeMath'); field.operation = 'ADD'
    nt.links.new(r.outputs[0], field.inputs[0]); nt.links.new(nz.outputs[0], field.inputs[1])
    # reveal = 1 - smoothstep(front - w, front + w, field)
    front = nt.nodes.new('ShaderNodeValue'); front.name = 'front'
    lo = node(nt, 'ShaderNodeMath'); lo.operation = 'SUBTRACT'; lo.inputs[1].default_value = 0.018
    hi = node(nt, 'ShaderNodeMath'); hi.operation = 'ADD'; hi.inputs[1].default_value = 0.018
    nt.links.new(front.outputs[0], lo.inputs[0]); nt.links.new(front.outputs[0], hi.inputs[0])
    mr = nt.nodes.new('ShaderNodeMapRange'); mr.interpolation_type = 'SMOOTHSTEP'
    nt.links.new(field.outputs[0], mr.inputs['Value'])
    nt.links.new(lo.outputs[0], mr.inputs['From Min']); nt.links.new(hi.outputs[0], mr.inputs['From Max'])
    mr.inputs['To Min'].default_value = 1.0; mr.inputs['To Max'].default_value = 0.0
    # v2: heat shimmer — the art bends a little where the molten front is (uv + edge * noise)
    ed = node(nt, 'ShaderNodeMath'); ed.operation = 'SUBTRACT'
    nt.links.new(field.outputs[0], ed.inputs[0]); nt.links.new(front.outputs[0], ed.inputs[1])
    edd = node(nt, 'ShaderNodeMath'); edd.operation = 'DIVIDE'; edd.inputs[1].default_value = 0.05
    nt.links.new(ed.outputs[0], edd.inputs[0])
    esq = node(nt, 'ShaderNodeMath'); esq.operation = 'POWER'; esq.inputs[1].default_value = 2.0
    nt.links.new(edd.outputs[0], esq.inputs[0])
    eng = node(nt, 'ShaderNodeMath'); eng.operation = 'MULTIPLY'; eng.inputs[1].default_value = -1.0
    nt.links.new(esq.outputs[0], eng.inputs[0])
    band = node(nt, 'ShaderNodeMath'); band.operation = 'EXPONENT'
    nt.links.new(eng.outputs[0], band.inputs[0])
    heat = nt.nodes.new('ShaderNodeTexNoise'); heat.inputs['Scale'].default_value = 26.0; heat.inputs['Detail'].default_value = 2.0
    nt.links.new(tc.outputs['UV'], heat.inputs['Vector'])
    hc = nt.nodes.new('ShaderNodeVectorMath'); hc.operation = 'SUBTRACT'; hc.inputs[1].default_value = (0.5, 0.5, 0.5)
    nt.links.new(heat.outputs['Color'], hc.inputs[0])
    hamt = nt.nodes.new('ShaderNodeValue'); hamt.name = 'heat'
    hk = node(nt, 'ShaderNodeMath'); hk.operation = 'MULTIPLY'
    nt.links.new(band.outputs[0], hk.inputs[0]); nt.links.new(hamt.outputs[0], hk.inputs[1])
    hs = nt.nodes.new('ShaderNodeVectorMath'); hs.operation = 'SCALE'
    nt.links.new(hc.outputs[0], hs.inputs[0]); nt.links.new(hk.outputs[0], hs.inputs['Scale'])
    uvw = nt.nodes.new('ShaderNodeVectorMath'); uvw.operation = 'ADD'
    nt.links.new(tc.outputs['UV'], uvw.inputs[0]); nt.links.new(hs.outputs[0], uvw.inputs[1])
    for t in texs:
        nt.links.new(uvw.outputs[0], t.inputs['Vector'])
    mix = nt.nodes.new('ShaderNodeMix'); mix.data_type = 'RGBA'
    nt.links.new(mr.outputs['Result'], mix.inputs['Factor'])
    nt.links.new(texs[0].outputs['Color'], mix.inputs['A']); nt.links.new(texs[1].outputs['Color'], mix.inputs['B'])
    # edge = exp(-((field - front) / 0.03)^2) * edgeK, warm gold
    d = node(nt, 'ShaderNodeMath'); d.operation = 'SUBTRACT'
    nt.links.new(field.outputs[0], d.inputs[0]); nt.links.new(front.outputs[0], d.inputs[1])
    dd = node(nt, 'ShaderNodeMath'); dd.operation = 'DIVIDE'; dd.inputs[1].default_value = 0.06 if STYLE == 'spray' else 0.03 if STYLE == 'frost' else 0.022
    nt.links.new(d.outputs[0], dd.inputs[0])
    sq = node(nt, 'ShaderNodeMath'); sq.operation = 'POWER'; sq.inputs[1].default_value = 2.0
    nt.links.new(dd.outputs[0], sq.inputs[0])
    neg = node(nt, 'ShaderNodeMath'); neg.operation = 'MULTIPLY'; neg.inputs[1].default_value = -1.0
    nt.links.new(sq.outputs[0], neg.inputs[0])
    ex = node(nt, 'ShaderNodeMath'); ex.operation = 'EXPONENT'
    nt.links.new(neg.outputs[0], ex.inputs[0])
    edgeK = nt.nodes.new('ShaderNodeValue'); edgeK.name = 'edgeK'
    ek = node(nt, 'ShaderNodeMath'); ek.operation = 'MULTIPLY'
    nt.links.new(ex.outputs[0], ek.inputs[0]); nt.links.new(edgeK.outputs[0], ek.inputs[1])
    gold = nt.nodes.new('ShaderNodeMix'); gold.data_type = 'RGBA'; gold.blend_type = 'ADD'
    gold.inputs['B'].default_value = (1.0, 0.31, 0.55, 1) if STYLE == 'spray' else (0.62, 0.88, 1.0, 1) if STYLE == 'frost' else (1.0, 0.8, 0.42, 1)
    nt.links.new(ek.outputs[0], gold.inputs['Factor'])
    nt.links.new(mix.outputs['Result'], gold.inputs['A'])
    em = nt.nodes.new('ShaderNodeEmission'); em.name = 'emit'
    em.inputs['Strength'].default_value = 1.0
    nt.links.new(gold.outputs['Result'], em.inputs['Color'])
    # v2: the gold is METAL while it forms. A metallic Principled layer, lit by one warm area light, is added
    # where the gold already is (reveal) and strongest on the raised molten front (a bump band), so as the card
    # tips its reflection travels over the new gold — a real highlight, not a painted sweep. specK takes it to
    # 0 at both ends, so the first frame is still the flat person card and the last the flat WILD.
    metal = nt.nodes.new('ShaderNodeBsdfPrincipled')
    metal.inputs['Base Color'].default_value = (0.78, 0.92, 1.0, 1) if STYLE == 'frost' else (1.0, 0.76, 0.34, 1)
    metal.inputs['Metallic'].default_value = 0.35 if STYLE == 'frost' else 1.0
    metal.inputs['Roughness'].default_value = 0.1 if STYLE == 'frost' else 0.2
    grain = nt.nodes.new('ShaderNodeTexNoise'); grain.inputs['Scale'].default_value = 60.0; grain.inputs['Detail'].default_value = 3.0
    nt.links.new(tc.outputs['UV'], grain.inputs['Vector'])
    gh = node(nt, 'ShaderNodeMath'); gh.operation = 'MULTIPLY_ADD'; gh.inputs[1].default_value = 0.02
    nt.links.new(grain.outputs['Fac'], gh.inputs[0]); nt.links.new(band.outputs[0], gh.inputs[2])
    bump = nt.nodes.new('ShaderNodeBump'); bump.inputs['Strength'].default_value = 0.7; bump.inputs['Distance'].default_value = 0.02
    nt.links.new(gh.outputs[0], bump.inputs['Height'])
    nt.links.new(bump.outputs['Normal'], metal.inputs['Normal'])
    # where: the formed gold a little, the front fully
    rv = node(nt, 'ShaderNodeMath'); rv.operation = 'MULTIPLY_ADD'; rv.inputs[1].default_value = 0.2
    nt.links.new(mr.outputs['Result'], rv.inputs[0]); nt.links.new(band.outputs[0], rv.inputs[2])
    specK = nt.nodes.new('ShaderNodeValue'); specK.name = 'specK'
    sk = node(nt, 'ShaderNodeMath'); sk.operation = 'MULTIPLY'; sk.use_clamp = True
    nt.links.new(rv.outputs[0], sk.inputs[0]); nt.links.new(specK.outputs[0], sk.inputs[1])
    add = nt.nodes.new('ShaderNodeAddShader')
    nt.links.new(em.outputs[0], add.inputs[0]); nt.links.new(metal.outputs[0], add.inputs[1])
    mixs = nt.nodes.new('ShaderNodeMixShader')
    nt.links.new(sk.outputs[0], mixs.inputs['Fac'])
    nt.links.new(em.outputs[0], mixs.inputs[1]); nt.links.new(add.outputs[0], mixs.inputs[2])
    nt.links.new(mixs.outputs[0], out.inputs['Surface'])
    return m


def ease(u):
    u = max(0.0, min(1.0, u))
    return u * u * u * (u * (u * 6 - 15) + 10)


def render(person, seed):
    reset()
    front_img = bpy.data.images.load(str(SYMBOLS / f'{person}.png'))
    back_img = bpy.data.images.load(str(SYMBOLS / f'w_{person}.png'))
    bpy.ops.mesh.primitive_plane_add(size=1)
    card = bpy.context.object
    mat = morph_material(front_img, back_img, seed)
    card.data.materials.append(mat)
    nodes = mat.node_tree.nodes
    cd = bpy.data.cameras.new('cam')
    cd.lens = 50
    cd.sensor_width = 36
    cd.sensor_fit = 'HORIZONTAL'
    cam = bpy.data.objects.new('cam', cd)
    scene.collection.objects.link(cam)
    scene.camera = cam
    cam.location = (0, 0, (COVER / 2) / math.tan(math.atan(18 / 50)))
    ld = bpy.data.lights.new('key', 'AREA')
    ld.energy = 22.0
    ld.size = 0.45
    ld.color = (0.8, 0.9, 1.0) if STYLE == 'frost' else (1.0, 0.9, 0.75)
    key = bpy.data.objects.new('key', ld)
    scene.collection.objects.link(key)
    key.location = (-0.9, 1.0, 1.3)
    from mathutils import Vector
    key.rotation_mode = 'QUATERNION'
    key.rotation_quaternion = (Vector((0, 0, 0)) - key.location).to_track_quat('-Z', 'Y')
    out = WORK / person
    out.mkdir(parents=True, exist_ok=True)
    for f in range(FRAMES):
        u = f / (FRAMES - 1)
        # the gold front sweeps the whole field (-0.16..0.91 with the noise), starting and ending outside it
        # so frame 0 is all person and the last frame all gold;
        # the front is a growing circle, so its area goes with the radius squared: the radius runs as the
        # square root of time, so the gold covers the card at an even rate instead of all at once mid-way
        v = max(0.0, min(1.0, (u - 0.06) / 0.84))
        nodes['front'].outputs[0].default_value = -0.18 + 1.18 * math.sqrt(v) if v > 0 else -0.25
        if STYLE == 'spray':
            # the pass sweeps the field (-0.3..1.45) at an even speed, eased in and out like an arm swing
            w = max(0.0, min(1.0, (u - 0.05) / 0.85))
            nodes['front'].outputs[0].default_value = -0.32 + 1.8 * (w * w * (3 - 2 * w))
        # the edge glows while the front moves, nothing at either end
        nodes['edgeK'].outputs[0].default_value = 0.5 * math.sin(math.pi * min(1.0, max(0.0, (u - 0.08) / 0.8)))
        # the card: a small dip, lifts and tips while it changes, settles at the WILD's size
        lift = math.sin(math.pi * min(1.0, u / 0.9)) if u < 0.9 else 0.0
        s = CARD + (WILD - CARD) * ease((u - 0.2) / 0.75) - 0.02 * math.sin(math.pi * min(1.0, u / 0.15)) * (u < 0.15)
        card.scale = (s, s, s)
        card.location = (0, 0, 0.05 * lift)
        # v2: a little more tip, so the reflection travels across the forming gold
        card.rotation_euler = (0.1 * lift, -0.15 * lift, 0)
        nodes['emit'].inputs['Strength'].default_value = 1.0
        nodes['specK'].outputs[0].default_value = 0.6 * math.sin(math.pi * min(1.0, max(0.0, (u - 0.06) / 0.86)))
        nodes['heat'].outputs[0].default_value = 0.012 * math.sin(math.pi * min(1.0, max(0.0, (u - 0.06) / 0.8)))
        if STYLE == 'frost':
            # rime, not molten metal: no heat shimmer, a cold glassy glint, a thin bright front
            nodes['heat'].outputs[0].default_value = 0.0
            nodes['specK'].outputs[0].default_value = 0.45 * math.sin(math.pi * min(1.0, max(0.0, (u - 0.06) / 0.86)))
            nodes['edgeK'].outputs[0].default_value = 0.65 * math.sin(math.pi * min(1.0, max(0.0, (u - 0.08) / 0.8)))
        if STYLE == 'spray':
            # paint, not metal: no reflection, no heat; a pink overspray haze rides the pass
            nodes['specK'].outputs[0].default_value = 0.0
            nodes['heat'].outputs[0].default_value = 0.0
            nodes['edgeK'].outputs[0].default_value = 0.4 * math.sin(math.pi * min(1.0, max(0.0, (u - 0.05) / 0.85)))
        scene.render.filepath = str(out / f'f_{f:02d}.png')
        bpy.ops.render.render(write_still=True)


for k, person in enumerate(('h1', 'h2', 'h3', 'h4')):
    render(person, 1.7 * k + 0.3)
print('card morphs done', APP.name)
