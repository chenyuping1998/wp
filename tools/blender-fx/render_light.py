"""Light and dust passes, rendered in Blender (run headless):

    E:/Blender/blender.exe -b --factory-startup --python tools/blender-fx/render_light.py -- <out dir>

  sheen  24 frames, 256x256: the highlight a moving lamp leaves on a glossy, bevelled tile. Rendered on black from a
         mirror-dark surface, so the image IS the highlight: it bends round the bevel and flares on the far edge the
         way a flat gradient band never does. Used over a symbol (win, and the idle visit).
  dust   20 frames, 384x192, side on: puffs thrown out along the floor from a landing, rolling, rising and thinning.
         Used under the character when it lands.
Both come out as luminance; pack_life.py turns luminance into alpha so the game can tint them.
"""
import bpy, math, sys, random
from mathutils import Euler

OUT = sys.argv[sys.argv.index('--') + 1] if '--' in sys.argv else 'E:/stake/tmp/blender_fx/light'
TAU = math.tau
scene = bpy.context.scene
for o in list(bpy.data.objects): bpy.data.objects.remove(o, do_unlink=True)
scene.render.engine = 'BLENDER_EEVEE'; scene.render.film_transparent = False
scene.render.image_settings.file_format = 'PNG'; scene.render.image_settings.color_mode = 'RGB'
scene.view_settings.view_transform = 'Standard'
try: scene.eevee.taa_render_samples = 48
except Exception: pass
scene.world = bpy.data.worlds.new('black'); scene.world.use_nodes = True
scene.world.node_tree.nodes['Background'].inputs[0].default_value = (0, 0, 0, 1)
cam_data = bpy.data.cameras.new('cam'); cam_data.type = 'ORTHO'
cam = bpy.data.objects.new('cam', cam_data); scene.collection.objects.link(cam); scene.camera = cam


def shoot(name, frame, w, h):
    scene.render.resolution_x = w; scene.render.resolution_y = h; scene.render.resolution_percentage = 100
    scene.render.filepath = f'{OUT}/{name}_{frame:02d}.png'; bpy.ops.render.render(write_still=True)


# ───────── sheen
cam.location = (0, -10, 0); cam.rotation_euler = (math.pi / 2, 0, 0); cam_data.ortho_scale = 2.0
bpy.ops.mesh.primitive_cube_add(size=1); tile = bpy.context.object; tile.scale = (0.92, 0.1, 0.92)       # the tile fills 92 % of the frame
bpy.ops.object.transform_apply(scale=True)
bev = tile.modifiers.new('bevel', 'BEVEL'); bev.width = 0.07; bev.segments = 8
bpy.ops.object.shade_smooth()
m = bpy.data.materials.new('mirror'); m.use_nodes = True
b = m.node_tree.nodes['Principled BSDF']
b.inputs['Base Color'].default_value = (0, 0, 0, 1); b.inputs['Metallic'].default_value = 0.0; b.inputs['Roughness'].default_value = 0.2
for name in ('Specular IOR Level', 'Specular'):
    if name in b.inputs: b.inputs[name].default_value = 1.0
tile.data.materials.append(m)
lamp_data = bpy.data.lights.new('lamp', 'AREA'); lamp_data.shape = 'RECTANGLE'; lamp_data.size = 0.16; lamp_data.size_y = 3.2; lamp_data.energy = 300
lamp = bpy.data.objects.new('lamp', lamp_data); scene.collection.objects.link(lamp)
N = 24
for f in range(N):
    u = f / (N - 1)
    e = u * u * (3 - 2 * u)                               # ease in and out: the light arrives, crosses, leaves
    x = -2.6 + 5.2 * e
    lamp.location = (x, -2.2, 0.5 + 0.4 * math.sin(math.pi * u))
    # a slanted strip light, always aimed at the tile
    lamp.rotation_euler = Euler((math.radians(90), math.radians(-24), math.atan2(x, 2.2)))
    lamp_data.energy = 300 * math.sin(math.pi * u) ** 0.7
    shoot('sheen', f, 256, 256)
bpy.data.objects.remove(tile, do_unlink=True); bpy.data.objects.remove(lamp, do_unlink=True)

# ───────── dust
cam.location = (0, -10, 0.55); cam_data.ortho_scale = 4.6
dust = bpy.data.materials.new('dust'); dust.use_nodes = True
d = dust.node_tree.nodes['Principled BSDF']; d.inputs['Base Color'].default_value = (0.9, 0.9, 0.9, 1); d.inputs['Roughness'].default_value = 1.0
sun_data = bpy.data.lights.new('sun', 'SUN'); sun_data.energy = 3.0
sun = bpy.data.objects.new('sun', sun_data); scene.collection.objects.link(sun); sun.rotation_euler = (math.radians(50), 0, math.radians(15))
scene.world.node_tree.nodes['Background'].inputs[0].default_value = (0, 0, 0, 1)
rng = random.Random(11); puffs = []
for i in range(18):
    side = -1 if i % 2 else 1
    bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=3, radius=1); o = bpy.context.object
    o.data.materials.append(dust); bpy.ops.object.shade_smooth()
    # lumpy, not a ball: a displace modifier with its own noise
    tex = bpy.data.textures.new(f'n{i}', 'CLOUDS'); tex.noise_scale = 0.9
    disp = o.modifiers.new('lump', 'DISPLACE'); disp.texture = tex; disp.strength = 0.5
    puffs.append(dict(o=o, side=side, speed=rng.uniform(1.0, 2.1), rise=rng.uniform(0.15, 0.6), size=rng.uniform(0.2, 0.42), delay=rng.uniform(0, 0.16), depth=rng.uniform(-0.5, 0.5), spin=rng.uniform(-2, 2)))
N = 20
for f in range(N):
    u = f / (N - 1)
    for p in puffs:
        a = max(0.0, (u - p['delay']) / (1 - p['delay']))
        travel = 1 - (1 - a) ** 2.4                       # thrown out fast, dragging to a stop
        grow = (1 - (1 - a) ** 3) * (1 - a ** 2.2)        # swell, then thin away to nothing
        o = p['o']
        o.location = (p['side'] * (0.15 + p['speed'] * travel), p['depth'], 0.12 + p['rise'] * travel + p['size'] * grow * 0.6)
        s = max(0.0001, p['size'] * (0.35 + 1.3 * travel) * grow)
        o.scale = (s * 1.25, s, s); o.rotation_euler = Euler((0, p['side'] * p['spin'] * a, 0))
    shoot('dust', f, 384, 192)
print('LIGHT_DONE', OUT)
