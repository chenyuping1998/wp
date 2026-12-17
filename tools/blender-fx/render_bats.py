"""The Count's bat burst, rendered in Blender from the game's own bat (bat_body + bat_wing_l/r) (headless):

    E:/Blender/blender.exe -b --factory-startup --python tools/blender-fx/render_bats.py -- <parts dir> <out dir> <spec json>

spec: { "canvas": [w, h], "origin": [x, y], "spread": px } in the character's delivery canvas pixels.
32 frames at 24 fps, once: a dozen bats burst out of the cape at `origin`, each on its own curving path out and
up, wings beating at their own rate, growing as they come toward the camera, turning to fly away, and gone by the
end. Rendered at quarter canvas size so the game lays it over the character in canvas space.
"""
import bpy, math, sys, os, random, json

a = sys.argv[sys.argv.index('--') + 1:]
PARTS, OUT, SPEC = a[0], a[1], json.loads(open(a[2], encoding='utf-8').read())
os.makedirs(OUT, exist_ok=True)
W, H = SPEC['canvas']; S = 1 / 256
def P(x, y, z=0.0): return ((x - W / 2) * S, (H / 2 - y) * S, z)
scene = bpy.context.scene
for o in list(bpy.data.objects): bpy.data.objects.remove(o, do_unlink=True)
scene.render.engine = 'BLENDER_EEVEE'; scene.render.film_transparent = True
scene.render.image_settings.file_format = 'PNG'; scene.render.image_settings.color_mode = 'RGBA'
scene.view_settings.view_transform = 'Standard'
scene.render.resolution_x, scene.render.resolution_y = W // 4, H // 4
try: scene.eevee.taa_render_samples = 24
except Exception: pass
cam_data = bpy.data.cameras.new('cam'); cam_data.type = 'ORTHO'; cam_data.ortho_scale = W * S
cam = bpy.data.objects.new('cam', cam_data); scene.collection.objects.link(cam); scene.camera = cam; cam.location = (0, 0, 20)


def card(path, parent, pivot=None, z=0.0):
    bpy.ops.mesh.primitive_plane_add(size=1); o = bpy.context.object
    m = bpy.data.materials.new('c'); m.use_nodes = True; nt = m.node_tree; nt.nodes.clear()
    out = nt.nodes.new('ShaderNodeOutputMaterial'); em = nt.nodes.new('ShaderNodeEmission'); tex = nt.nodes.new('ShaderNodeTexImage')
    tex.image = bpy.data.images.load(path); tex.extension = 'CLIP'
    clear = nt.nodes.new('ShaderNodeBsdfTransparent'); mix = nt.nodes.new('ShaderNodeMixShader')
    nt.links.new(tex.outputs['Color'], em.inputs['Color']); nt.links.new(tex.outputs['Alpha'], mix.inputs['Fac'])
    nt.links.new(clear.outputs[0], mix.inputs[1]); nt.links.new(em.outputs[0], mix.inputs[2]); nt.links.new(mix.outputs[0], out.inputs['Surface'])
    try: m.surface_render_method = 'BLENDED'
    except Exception: pass
    o.data.materials.append(m)
    if pivot:   # pivot in the part's own 256 px canvas; the card is 1 unit = 256 px
        hinge = bpy.data.objects.new('h', None); scene.collection.objects.link(hinge); hinge.parent = parent
        hinge.location = (pivot[0] / 256 - 0.5, 0.5 - pivot[1] / 256, z); o.parent = hinge; o.location = (0.5 - pivot[0] / 256, pivot[1] / 256 - 0.5, 0)
        return hinge
    o.parent = parent; o.location.z = z
    return o


def show(root, visible):
    root.hide_render = not visible
    for c in root.children_recursive: c.hide_render = not visible


rng = random.Random(7)
ox, oy, _ = P(*SPEC['origin']); spread = SPEC.get('spread', 300) * S
bats = []
for k in range(12):
    root = bpy.data.objects.new('bat', None); scene.collection.objects.link(root)
    wl = card(os.path.join(PARTS, 'bat_wing_l.png'), root, (103, 146), -0.01)
    wr = card(os.path.join(PARTS, 'bat_wing_r.png'), root, (153, 146), -0.01)
    card(os.path.join(PARTS, 'bat_body.png'), root, None, 0.0)
    side = -1 if k % 2 else 1
    ang = math.radians(rng.uniform(35, 145)) if k > 1 else math.radians(90 + side * 20)
    bats.append(dict(root=root, wl=wl, wr=wr, delay=k * 0.9 + rng.uniform(0, 0.8), ang=ang, dist=rng.uniform(1.6, 2.6),
                     curl=rng.uniform(-0.9, 0.9), size=rng.uniform(0.55, 0.95), rate=rng.uniform(1.4, 1.9), phase=rng.uniform(0, 6), z=k * 0.02))
N = 32
for f in range(N):
    for b in bats:
        u = (f - b['delay']) / 18
        show(b['root'], 0 < u < 1)
        if not 0 < u < 1: continue
        e = 1 - (1 - u) ** 2.2                                  # thrown out fast, then cruising
        d = b['dist'] * e
        a_ = b['ang'] + b['curl'] * e
        x, y = ox + math.cos(a_) * d * spread / 1.0, oy + math.sin(a_) * d * spread * 0.9 + 0.35 * e
        b['root'].location = (x, y, b['z'])
        s = b['size'] * (0.25 + 0.75 * min(1, u * 4)) * (1 + 0.35 * e) * 0.95
        b['root'].scale = (s, s, 1)
        b['root'].rotation_euler = (0, 0, math.cos(a_) * -0.5 + 0.1 * math.sin(f * 0.7 + b['phase']))
        beat = math.radians(48 * math.sin(f * b['rate'] + b['phase']))
        b['wl'].rotation_euler = (0, 0, -beat); b['wr'].rotation_euler = (0, 0, beat)
    scene.render.filepath = os.path.join(OUT, f'bats_{f:02d}.png'); bpy.ops.render.render(write_still=True)
print('BATS_DONE')
