"""The alchemist's BREW before a reel blast (Go Banalchemy), rendered in Blender (run headless):

    E:/Blender/blender.exe -b --factory-startup --python tools/blender-fx/render_brew.py -- <potion_vapor.png> <out dir>

So that the smoke round the character is the SAME smoke that then covers the reel, it is made of the game's own
potion_vapor.png: cards of that painting, orbiting him in 3D. Blender gives the motion and the depth; the look is the
art's. 24 frames at 24 fps (1 s), in skeleton units (y up, feet at 0), frame x -560..340, y 0..960:
  0-250 ms   vapour curls up off the flask at his hip and swirls round him, widening
  250-380 ms it gathers at his casting hand and SHOOTS off to the left, toward the board (the reel blows at 380 ms,
             ReelBlast's charge beat; the game carries the jet the rest of the way with the same sprite)
  380 ms-1 s what stayed behind thins out and drifts up
Two passes: `back` (cards behind him, drawn under the character) and `front` (in front of him). RGBA.
"""
import bpy, math, sys, os, random

args = sys.argv[sys.argv.index('--') + 1:]
VAPOR, OUT = args[0], args[1]; os.makedirs(OUT, exist_ok=True)
scene = bpy.context.scene
for o in list(bpy.data.objects): bpy.data.objects.remove(o, do_unlink=True)
scene.render.engine = 'BLENDER_EEVEE'; scene.render.film_transparent = True
scene.render.image_settings.file_format = 'PNG'; scene.render.image_settings.color_mode = 'RGBA'
scene.view_settings.view_transform = 'Standard'
try: scene.eevee.taa_render_samples = 24
except Exception: pass
U = 0.01                                               # world units per skeleton unit
X0, X1, Y0, Y1 = -560, 340, 0, 960
d = bpy.data.cameras.new('cam'); d.type = 'ORTHO'; d.ortho_scale = (Y1 - Y0) * U
cam = bpy.data.objects.new('cam', d); scene.collection.objects.link(cam); scene.camera = cam
cam.location = ((X0 + X1) / 2 * U, (Y0 + Y1) / 2 * U, 20)
scene.render.resolution_x, scene.render.resolution_y = 270, 288
img = bpy.data.images.load(VAPOR)


def card(name):
    bpy.ops.mesh.primitive_plane_add(size=1); o = bpy.context.object; o.name = name
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; nt.nodes.clear()
    out = nt.nodes.new('ShaderNodeOutputMaterial'); em = nt.nodes.new('ShaderNodeEmission'); tex = nt.nodes.new('ShaderNodeTexImage')
    tex.image = img; tex.extension = 'CLIP'; nt.links.new(tex.outputs['Color'], em.inputs['Color'])
    mul = nt.nodes.new('ShaderNodeMath'); mul.operation = 'MULTIPLY'; mul.inputs[1].default_value = 1.0
    nt.links.new(tex.outputs['Alpha'], mul.inputs[0])
    tr = nt.nodes.new('ShaderNodeBsdfTransparent'); mix = nt.nodes.new('ShaderNodeMixShader')
    nt.links.new(mul.outputs[0], mix.inputs['Fac']); nt.links.new(tr.outputs[0], mix.inputs[1]); nt.links.new(em.outputs[0], mix.inputs[2])
    nt.links.new(mix.outputs[0], out.inputs['Surface'])
    try: m.surface_render_method = 'BLENDED'
    except Exception: pass
    o.data.materials.append(m); return o


def opacity(o, v): o.data.materials[0].node_tree.nodes['Math'].inputs[1].default_value = max(0.0, min(1.0, v))
def ease(u): u = max(0.0, min(1.0, u)); return u * u * (3 - 2 * u)


FLASK, HAND, BODY = (147, 423), (-250, 540), (0, 520)
rng = random.Random(11)
CARDS = []
for i in range(16):
    CARDS.append(dict(o=card(f'v{i}'), th0=rng.uniform(0, math.tau), w=rng.uniform(5.5, 8.0) * rng.choice((1, 1, -1)),
                      rise=rng.uniform(40, 220), size=rng.uniform(190, 290), spin=rng.uniform(-2.5, 2.5),
                      jet=(i % 3 != 2), delay=rng.uniform(0, 0.06), drift=rng.uniform(-30, 30)))

for f in range(24):
    t = f / 24
    for c in CARDS:
        o = c['o']; u = max(0.0, t - c['delay'])
        grow = ease(u / 0.25)
        th = c['th0'] + c['w'] * u
        rx, rz = 60 + 190 * grow, 1.0
        x = FLASK[0] + (BODY[0] - FLASK[0]) * grow + rx * math.cos(th)
        y = FLASK[1] + (BODY[1] + c['rise'] - FLASK[1]) * grow
        z = rz * math.sin(th)                                         # in front of him (z>0) or behind
        k = (0.35 + 0.65 * grow) * c['size']
        alpha = ease(u / 0.12) * 0.58
        sx = 1.0
        if c['jet'] and u > 0.24:                                     # to the hand, then away to the board
            g = ease((u - 0.24) / 0.06)
            x, y, z = x + (HAND[0] - x) * g, y + (HAND[1] - y) * g, z * (1 - g) + 0.6 * g
            j = max(0.0, (u - 0.29) / 0.12)
            x -= 900 * j * j; sx = 1 + 1.4 * min(1, j * 2); k *= 1 - 0.25 * min(1, j)
            alpha *= 1 if j < 0.7 else max(0, 1 - (j - 0.7) / 0.3)
        elif not c['jet']:                                            # what stays behind thins out and drifts up
            fade = ease((u - 0.38) / 0.55)
            y += 160 * fade; x += c['drift'] * fade; k *= 1 + 0.5 * fade; alpha *= 1 - fade
        elif u > 0.6: alpha = 0
        o.location = (x * U, y * U, z); o.scale = (k * U * sx, k * U, 1); o.rotation_euler = (0, 0, c['spin'] * u + c['th0'])
        opacity(o, alpha); o['z'] = z
    for layer in ('back', 'front'):
        for c in CARDS: c['o'].hide_render = (c['o']['z'] > 0) if layer == 'back' else (c['o']['z'] <= 0)
        scene.render.filepath = os.path.join(OUT, f'brew_{layer}_{f:02d}.png'); bpy.ops.render.render(write_still=True)
print('BREW_DONE')
