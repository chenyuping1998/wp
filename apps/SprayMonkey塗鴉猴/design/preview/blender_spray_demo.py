"""Blender (headless) motion study for Spray Monkey's WILD conversion:
a crew card gets sprayed over from the top-right nozzle; a ragged paint front
sweeps across and leaves the gold WILD card, with overspray mist and drips.

blender -b --factory-startup --python blender_spray_demo.py -- <h.png> <w.png> <out_dir> [frames]
Frames are rendered transparent (RGBA) so the same pass can be layered over
the game board later.
"""
import bpy, math, os, random, sys

argv = sys.argv[sys.argv.index('--') + 1:]
SRC, DST, OUT = argv[0], argv[1], argv[2]
N = int(argv[3]) if len(argv) > 3 else 24
os.makedirs(OUT, exist_ok=True)

bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene
sc.render.engine = 'BLENDER_EEVEE'
sc.render.resolution_x = sc.render.resolution_y = 384
sc.render.film_transparent = True
sc.render.image_settings.file_format = 'PNG'
sc.render.image_settings.color_mode = 'RGBA'
sc.view_settings.view_transform = 'Standard'

cam = bpy.data.objects.new('cam', bpy.data.cameras.new('cam'))
cam.data.type = 'ORTHO'; cam.data.ortho_scale = 2.5
cam.location = (0, 0, 10); sc.collection.objects.link(cam); sc.camera = cam

# ── card: two images mixed by a noisy diagonal wipe ──────────────────────
bpy.ops.mesh.primitive_plane_add(size=2)
card = bpy.context.object
mat = bpy.data.materials.new('card'); card.data.materials.append(mat)
nt = mat.node_tree; nt.nodes.clear()
N_ = nt.nodes.new
out = N_('ShaderNodeOutputMaterial'); emit = N_('ShaderNodeEmission')
tA = N_('ShaderNodeTexImage'); tA.image = bpy.data.images.load(SRC)
tB = N_('ShaderNodeTexImage'); tB.image = bpy.data.images.load(DST)
tc = N_('ShaderNodeTexCoord')
sep = N_('ShaderNodeSeparateXYZ'); nt.links.new(tc.outputs['UV'], sep.inputs[0])
diag = N_('ShaderNodeMath'); diag.operation = 'ADD'
nt.links.new(sep.outputs['X'], diag.inputs[0]); nt.links.new(sep.outputs['Y'], diag.inputs[1])
noise = N_('ShaderNodeTexNoise'); noise.inputs['Scale'].default_value = 9; noise.inputs['Detail'].default_value = 6
nt.links.new(tc.outputs['UV'], noise.inputs['Vector'])
nmul = N_('ShaderNodeMath'); nmul.operation = 'MULTIPLY'; nmul.inputs[1].default_value = 0.45
nt.links.new(noise.outputs['Fac'], nmul.inputs[0])
front = N_('ShaderNodeMath'); front.operation = 'ADD'
nt.links.new(diag.outputs[0], front.inputs[0]); nt.links.new(nmul.outputs[0], front.inputs[1])
prog = N_('ShaderNodeValue'); prog.name = 'progress'
# reveal where (2.45 - front) < progress*2.9  -> starts top-right (uv 1,1)
inv = N_('ShaderNodeMath'); inv.operation = 'SUBTRACT'; inv.inputs[0].default_value = 2.45
nt.links.new(front.outputs[0], inv.inputs[1])
scale = N_('ShaderNodeMath'); scale.operation = 'MULTIPLY'; scale.inputs[1].default_value = 2.9
nt.links.new(prog.outputs[0], scale.inputs[0])
step = N_('ShaderNodeMath'); step.operation = 'LESS_THAN'
nt.links.new(inv.outputs[0], step.inputs[0]); nt.links.new(scale.outputs[0], step.inputs[1])
mix = N_('ShaderNodeMix'); mix.data_type = 'RGBA'
nt.links.new(step.outputs[0], mix.inputs['Factor'])
nt.links.new(tA.outputs['Color'], mix.inputs[6]); nt.links.new(tB.outputs['Color'], mix.inputs[7])
# wet edge: a thin bright band right at the front
edge = N_('ShaderNodeMath'); edge.operation = 'SUBTRACT'
nt.links.new(scale.outputs[0], edge.inputs[0]); nt.links.new(inv.outputs[0], edge.inputs[1])
band = N_('ShaderNodeMapRange'); band.inputs['From Min'].default_value = 0; band.inputs['From Max'].default_value = 0.12
band.inputs['To Min'].default_value = 1.6; band.inputs['To Max'].default_value = 1.0; band.clamp = True
nt.links.new(edge.outputs[0], band.inputs['Value'])
gate = N_('ShaderNodeMath'); gate.operation = 'MULTIPLY'
nt.links.new(band.outputs[0], gate.inputs[0]); nt.links.new(step.outputs[0], gate.inputs[1])
strength = N_('ShaderNodeMath'); strength.operation = 'MAXIMUM'; strength.inputs[1].default_value = 1.0
nt.links.new(gate.outputs[0], strength.inputs[0])
nt.links.new(mix.outputs[2], emit.inputs['Color']); nt.links.new(strength.outputs[0], emit.inputs['Strength'])
# keep the card's own alpha
amix = N_('ShaderNodeMix'); amix.data_type = 'FLOAT'
nt.links.new(step.outputs[0], amix.inputs['Factor'])
nt.links.new(tA.outputs['Alpha'], amix.inputs[2]); nt.links.new(tB.outputs['Alpha'], amix.inputs[3])
transp = N_('ShaderNodeBsdfTransparent'); ms = N_('ShaderNodeMixShader')
nt.links.new(amix.outputs[0], ms.inputs[0]); nt.links.new(transp.outputs[0], ms.inputs[1]); nt.links.new(emit.outputs[0], ms.inputs[2])
nt.links.new(ms.outputs[0], out.inputs['Surface'])
mat.surface_render_method = 'BLENDED' if hasattr(mat, 'surface_render_method') else None

# ── spray particles: emissive dots streaming from the nozzle ─────────────
COLS = [(1, 0.82, 0.25), (1, 0.93, 0.6), (1, 0.24, 0.55)]
pmats = []
for i, c in enumerate(COLS):
    m = bpy.data.materials.new(f'mist{i}'); m.use_nodes = True
    e = m.node_tree.nodes; e.clear()
    em = e.new('ShaderNodeEmission'); em.inputs['Color'].default_value = (*c, 1); em.inputs['Strength'].default_value = 1.4
    o = e.new('ShaderNodeOutputMaterial'); m.node_tree.links.new(em.outputs[0], o.inputs[0]); pmats.append(m)
rnd = random.Random(3)
NOZ = (1.2, 1.2)
dots = []
for k in range(110):
    bpy.ops.mesh.primitive_uv_sphere_add(radius=rnd.uniform(0.02, 0.055), segments=10, ring_count=6)
    d = bpy.context.object; d.data.materials.append(pmats[k % 3])
    dots.append((d, rnd.uniform(0, 1), rnd.uniform(-0.35, 0.35), rnd.uniform(0.7, 1.15)))

# drips: capsules that grow down from the paint front
drips = []
for x in (-0.55, 0.15, 0.62):
    bpy.ops.mesh.primitive_cylinder_add(radius=0.035, depth=1, vertices=12)
    dr = bpy.context.object; dr.data.materials.append(pmats[1]); drips.append((dr, x))


def ease(t):
    return t * t * (3 - 2 * t)


for f in range(N):
    t = f / (N - 1)
    sweep = ease(min(1, max(0, (t - 0.08) / 0.8)))
    nt.nodes['progress'].outputs[0].default_value = sweep
    aim = (1.0 - 2.1 * sweep, 1.0 - 2.1 * sweep)  # where the jet hits the card
    for d, ph, spread, sp in dots:
        u = (t * 3.2 * sp + ph) % 1.0
        on = t < 0.82
        tx, ty = aim[0] + spread * 0.6, aim[1] - spread * 0.6
        d.location = (NOZ[0] + (tx - NOZ[0]) * u, NOZ[1] + (ty - NOZ[1]) * u, 0.4)
        d.scale = (1, 1, 1) if on else (0, 0, 0)
    for dr, x in drips:
        top = 1.0 - (x + 1)  # crude: drip starts after the front passes x
        grow = max(0, min(1, (sweep * 2.9 - (2.45 - (x + 1) - 0.8)) / 1.2))
        ln = 0.35 * ease(grow)
        dr.scale = (1, 1, max(ln, 0.0001))
        dr.location = (x, -0.62 - ln / 2, 0.2)
    sc.render.filepath = os.path.join(OUT, f'f{f:02d}.png')
    bpy.ops.render.render(write_still=True)
print('done', N)
