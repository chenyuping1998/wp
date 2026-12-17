"""A low whirl of sand round the character's feet, for the ANTICIPATION loop (headless):

    E:/Blender/blender.exe -b --factory-startup --python tools/blender-fx/render_swirl.py -- <out dir> [sand r g b]

32 frames at 24 fps, seamless: three sand ribbons climb a shallow cone round the feet and the whole whirl turns
240 degrees per loop (two thirds of a turn: with three ribbons that is the same picture again). Grains ride the
same helix. Painted look: two tones and a soft edge, like the dust the character kicks up when it lands.
Seen from slightly above, so the ring reads as a ring; the back half is dimmer and the front half passes in
front of the legs (the game draws this layer in two halves; see MummyCharacterFx).

Frames: swirl_back_XX.png and swirl_front_XX.png, 384 x 192.
"""
import bpy, math, os, sys, random

a = sys.argv[sys.argv.index('--') + 1:]
OUT = a[0]; SAND = tuple(float(v) for v in a[1:4]) if len(a) >= 4 else (0.95, 0.82, 0.56)
SHADE = tuple(c * 0.68 for c in SAND)
FRAMES, TURN = 32, math.tau * 2 / 3
os.makedirs(OUT, exist_ok=True)
scene = bpy.context.scene
for o in list(bpy.data.objects): bpy.data.objects.remove(o, do_unlink=True)
scene.render.engine = 'BLENDER_EEVEE'; scene.render.film_transparent = True
scene.render.image_settings.file_format = 'PNG'; scene.render.image_settings.color_mode = 'RGBA'
scene.view_settings.view_transform = 'Standard'
scene.render.resolution_x, scene.render.resolution_y, scene.render.resolution_percentage = 384, 192, 100
try: scene.eevee.taa_render_samples = 24
except Exception: pass
scene.world = bpy.data.worlds.new('w'); scene.world.use_nodes = True; scene.world.node_tree.nodes['Background'].inputs[1].default_value = 0.4


def lin(c): return tuple(v ** 2.2 for v in c)


def toon(name, color, shade, alpha):
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; nt.nodes.clear(); N = nt.nodes.new; L = nt.links.new
    out = N('ShaderNodeOutputMaterial'); diff = N('ShaderNodeBsdfDiffuse'); rgb = N('ShaderNodeShaderToRGB'); ramp = N('ShaderNodeValToRGB')
    ramp.color_ramp.interpolation = 'EASE'; ramp.color_ramp.elements[0].position = 0.25; ramp.color_ramp.elements[1].position = 0.45
    ramp.color_ramp.elements[0].color = (*lin(shade), 1); ramp.color_ramp.elements[1].color = (*lin(color), 1)
    em = N('ShaderNodeEmission'); L(diff.outputs[0], rgb.inputs[0]); L(rgb.outputs['Color'], ramp.inputs['Fac']); L(ramp.outputs['Color'], em.inputs['Color'])
    clear = N('ShaderNodeBsdfTransparent'); mix = N('ShaderNodeMixShader'); mix.inputs['Fac'].default_value = alpha
    L(clear.outputs[0], mix.inputs[1]); L(em.outputs[0], mix.inputs[2]); L(mix.outputs[0], out.inputs['Surface'])
    try: m.surface_render_method = 'BLENDED'
    except Exception: pass
    return m


cam_data = bpy.data.cameras.new('cam'); cam_data.type = 'ORTHO'; cam_data.ortho_scale = 4.0
cam = bpy.data.objects.new('cam', cam_data); scene.collection.objects.link(cam); scene.camera = cam
tilt = math.radians(68)                                     # looking down a little: 90 would be level
cam.location = (0, -10 * math.sin(tilt), 10 * math.cos(tilt) + 0.55); cam.rotation_euler = (tilt, 0, 0)
sun = bpy.data.objects.new('sun', bpy.data.lights.new('sun', 'SUN')); scene.collection.objects.link(sun); sun.data.energy = 3
sun.rotation_euler = (math.radians(40), math.radians(-30), 0)

mat = toon('sand', SAND, SHADE, 0.85); grain_mat = toon('grain', SAND, SHADE, 1.0)
ribbons = []
for k in range(3):
    data = bpy.data.curves.new(f'r{k}', 'CURVE'); data.dimensions = '3D'; data.extrude = 0.07; data.twist_mode = 'MINIMUM'
    o = bpy.data.objects.new(f'r{k}', data); scene.collection.objects.link(o); data.materials.append(mat); ribbons.append(o)
rng = random.Random(5)
grains = []
for g in range(30):
    bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=1, radius=1); o = bpy.context.object; o.data.materials.append(grain_mat)
    grains.append((o, rng.uniform(0, math.tau), rng.uniform(0.05, 0.95), rng.uniform(0.025, 0.05), rng.randint(1, 2)))


def helix(u, phase):
    """u 0..1 along a ribbon: from the floor, out and up a shallow cone."""
    ang = phase + u * math.tau * 0.55
    r = 1.05 + 0.5 * u; h = 0.05 + 0.75 * u ** 1.3
    return math.cos(ang) * r * 1.25, math.sin(ang) * r * 0.9, h


def side_of(y): return 'front' if y < 0 else 'back'


for f in range(FRAMES):
    spin = TURN * f / FRAMES
    for half in ('back', 'front'):
        for k, o in enumerate(ribbons):
            d = o.data
            while d.splines: d.splines.remove(d.splines[0])
            phase = spin + k * math.tau / 3
            run = []
            for i in range(48):
                u = i / 47; x, y, z = helix(u, phase)
                if side_of(y) == half:
                    run.append((x, y, z, u))
                elif run:
                    sp = d.splines.new('POLY'); sp.points.add(len(run) - 1)
                    for j, (px, py, pz, pu) in enumerate(run): sp.points[j].co = (px, py, pz, 1); sp.points[j].radius = math.sin(math.pi * pu) ** 0.7 * (0.55 if half == 'back' else 1)
                    run = []
            if len(run) > 1:
                sp = d.splines.new('POLY'); sp.points.add(len(run) - 1)
                for j, (px, py, pz, pu) in enumerate(run): sp.points[j].co = (px, py, pz, 1); sp.points[j].radius = math.sin(math.pi * pu) ** 0.7 * (0.55 if half == 'back' else 1)
        for o, a0, u, r, _ in grains:
            x, y, z = helix(u, spin + a0)
            o.location = (x, y, z + 0.06 * math.sin(a0 * 3 + spin * 3)); s = r * (0.6 if side_of(y) == 'back' else 1)
            o.scale = (s, s, s); o.hide_render = side_of(y) != half
        scene.render.filepath = os.path.join(OUT, f'swirl_{half}_{f:02d}.png'); bpy.ops.render.render(write_still=True)
print('SWIRL_DONE')
