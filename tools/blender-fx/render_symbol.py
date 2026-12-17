"""A symbol's win animation, made in Blender from the game's own symbol layers (run headless):

    E:/Blender/blender.exe -b --factory-startup --python tools/blender-fx/render_symbol.py -- <sprites dir> <out dir> <name> [<name> ...]

For each <name> it reads <name>_plate, <name>_subject and <name>_shadow (webp or png) from the sprites dir: the art
already shipped. Nothing is redrawn. The layers become real cards at different depths under a perspective camera:
  plate    the tile, at the back; it tips with the move, about a third as far as the subject
  shadow   the subject's silhouette lying on the plate; it slides and fades as the subject leaves the plate
  subject  in front; it draws back, then comes out toward the camera, turning as it comes, and settles in two
           rebounds of decreasing size
A strip light crosses during the first rebound, so the highlight travels over the art and the plate's bevel.
Depth, parallax between the layers, foreshortening and the moving highlight are what a 2D scale-and-rotate cannot do.

36 frames at 24 fps = 1.5 s, the length and three beats (0 / 0.5 / 1.0 s) of the win gesture. Keys are Bezier
F-curves with automatic handles (smooth through every key); frame 36 equals frame 0, so the last rendered frame
hands back to the still symbol without a jump. Each symbol gets its own variation of the same choreography.
Frames are 192 px and show 1.25 cells, so the subject can leave its tile.
"""
import bpy, math, sys, os, hashlib

args = sys.argv[sys.argv.index('--') + 1:]
SRC, OUT, NAMES = args[0], args[1], args[2:]
FRAMES, FPS, SIZE, VIEW = 36, 24, 192, 1.25
scene = bpy.context.scene
scene.render.engine = 'BLENDER_EEVEE'; scene.render.film_transparent = True
scene.render.image_settings.file_format = 'PNG'; scene.render.image_settings.color_mode = 'RGBA'
scene.view_settings.view_transform = 'Standard'
scene.render.resolution_x = scene.render.resolution_y = SIZE; scene.render.resolution_percentage = 100
scene.render.fps = FPS; scene.frame_start = 0; scene.frame_end = FRAMES
try: scene.eevee.taa_render_samples = 32
except Exception: pass


def find(name, layer):
    for ext in ('webp', 'png'):
        p = os.path.join(SRC, f'{name}_{layer}.{ext}')
        if os.path.exists(p): return p
    return None


def card(label, path, z, emission=1.0, coat=0.0, alpha_scale=1.0):
    bpy.ops.mesh.primitive_plane_add(size=2, location=(0, 0, z)); o = bpy.context.object; o.name = label
    m = bpy.data.materials.new(label); m.use_nodes = True; nt = m.node_tree
    b = nt.nodes['Principled BSDF']; tex = nt.nodes.new('ShaderNodeTexImage'); tex.image = bpy.data.images.load(path)
    tex.extension = 'CLIP'
    # the art keeps its own colours (emission); the lights only ADD: a coat for the travelling highlight
    b.inputs['Base Color'].default_value = (0, 0, 0, 1)
    nt.links.new(tex.outputs['Color'], b.inputs['Emission Color']); b.inputs['Emission Strength'].default_value = emission
    b.inputs['Roughness'].default_value = 0.5
    for key, value in (('Specular IOR Level', 0.0), ('Coat Weight', coat), ('Coat Roughness', 0.3)):
        if key in b.inputs: b.inputs[key].default_value = value
    if tex.image.channels == 4 or alpha_scale < 1:
        if alpha_scale < 1:
            mul = nt.nodes.new('ShaderNodeMath'); mul.operation = 'MULTIPLY'; mul.inputs[1].default_value = alpha_scale
            nt.links.new(tex.outputs['Alpha'], mul.inputs[0]); alpha_out = mul.outputs[0]
            o['alpha_node'] = mul.name
        else: alpha_out = tex.outputs['Alpha']
        # cut the WHOLE surface by the art's alpha, highlight included: with the Principled alpha input the coat
        # still drew its highlight across the empty part of the card
        clear = nt.nodes.new('ShaderNodeBsdfTransparent'); cut = nt.nodes.new('ShaderNodeMixShader')
        nt.links.new(alpha_out, cut.inputs['Fac']); nt.links.new(clear.outputs[0], cut.inputs[1]); nt.links.new(b.outputs[0], cut.inputs[2])
        nt.links.new(cut.outputs[0], nt.nodes['Material Output'].inputs['Surface'])
        try: m.surface_render_method = 'BLENDED'
        except Exception: pass
    o.data.materials.append(m)
    return o


def key(obj, path, frame, value, index=-1):
    if index >= 0:
        v = list(getattr(obj, path)); v[index] = value; setattr(obj, path, v)
    else: setattr(obj, path, value)
    obj.keyframe_insert(path, index=index, frame=frame)


for name in NAMES:
    for o in list(bpy.data.objects): bpy.data.objects.remove(o, do_unlink=True)
    plate_path, subject_path, shadow_path = find(name, 'plate'), find(name, 'subject'), find(name, 'shadow')
    if not plate_path or not subject_path: print('SKIP', name, 'needs _plate and _subject'); continue
    seed = int(hashlib.sha256(name.encode()).hexdigest()[:6], 16)
    side = 1 if seed % 2 else -1                       # which way it turns first
    reach = 0.85 + (seed >> 3) % 5 * 0.06              # how far it comes out
    twist = ((seed >> 7) % 5 - 2) * 0.5                # a little spin of its own

    cam_data = bpy.data.cameras.new('cam'); cam_data.lens = 70; cam_data.sensor_width = 36
    cam = bpy.data.objects.new('cam', cam_data); scene.collection.objects.link(cam); scene.camera = cam
    # frame VIEW cells: the plate is 2 units wide; distance from the lens geometry
    distance = (2 * VIEW / 2) / math.tan(math.atan(18 / 70)); cam.location = (0, 0, distance)

    tile = bpy.data.objects.new('tile', None); scene.collection.objects.link(tile)
    plate = card('plate', plate_path, 0.0, 1.0, 0.22); plate.parent = tile
    shadow = card('shadow', shadow_path, 0.02, 0.0, 0.0, 0.5) if shadow_path else None
    if shadow: shadow.parent = tile
    subject = card('subject', subject_path, 0.1, 1.0, 0.9); subject.parent = tile

    lamp_data = bpy.data.lights.new('strip', 'AREA'); lamp_data.shape = 'RECTANGLE'; lamp_data.size = 0.5; lamp_data.size_y = 4; lamp_data.energy = 0
    lamp = bpy.data.objects.new('strip', lamp_data); scene.collection.objects.link(lamp); lamp.rotation_euler = (0, 0, math.radians(-24))
    scene.world = bpy.data.worlds.new('dark'); scene.world.use_nodes = True
    scene.world.node_tree.nodes['Background'].inputs[1].default_value = 0

    # (frame, tile tip x, tile tip y, subject depth, subject scale, subject roll): anticipate, come out, two rebounds, home
    R = math.radians
    moves = [
        (0, 0, 0, 0.10, 1.00, 0),
        (4, 5, -3 * side, 0.04, 0.955, -1.5 * side),             # draws back and tips away
        (10, -11, 15 * side, 0.10 + 0.72 * reach, 1.10, 5 * side + twist),   # out, toward the camera, turning
        (16, 5, -10 * side, 0.42, 1.03, -3 * side),              # swings through to the other side
        (23, -6, 9 * side, 0.10 + 0.46 * reach, 1.07, 3 * side + twist * 0.5),  # second, smaller rebound
        (30, 2.5, -4 * side, 0.22, 1.015, -1.2 * side),
        (36, 0, 0, 0.10, 1.00, 0),
    ]
    for f, tx, ty, depth, sc, roll in moves:
        key(tile, 'rotation_euler', f, R(tx) * 0.35, 0); key(tile, 'rotation_euler', f, R(ty) * 0.35, 1)
        key(subject, 'location', f, depth, 2)
        key(subject, 'rotation_euler', f, R(tx) * 0.65, 0); key(subject, 'rotation_euler', f, R(ty) * 0.65, 1); key(subject, 'rotation_euler', f, R(roll), 2)
        key(subject, 'scale', f, sc, 0); key(subject, 'scale', f, sc, 1)
        if shadow:
            away = (depth - 0.1)                               # further from the plate: the shadow slides down-right, grows, pales
            key(shadow, 'location', f, 0.16 * away, 0); key(shadow, 'location', f, -0.2 * away, 1)
            key(shadow, 'scale', f, sc * (1 + 0.12 * away), 0); key(shadow, 'scale', f, sc * (1 + 0.12 * away), 1)
            node = shadow.data.materials[0].node_tree.nodes[shadow['alpha_node']]
            node.inputs[1].default_value = 0.5 * (1 - 0.55 * min(1, away / 0.7)); node.inputs[1].keyframe_insert('default_value', frame=f)
    # the highlight crosses once, during the first rebound
    for f, x, energy in ((5, -3.2 * side, 0), (8, -1.6 * side, 110), (13, 0.6 * side, 140), (18, 2.4 * side, 90), (21, 3.4 * side, 0)):
        lamp.location = (x, 0.3, 2.4); lamp.keyframe_insert('location', frame=f)
        lamp_data.energy = energy; lamp_data.keyframe_insert('energy', frame=f)

    os.makedirs(OUT, exist_ok=True)
    for f in range(FRAMES):
        scene.frame_set(f)
        scene.render.filepath = os.path.join(OUT, f'{name}_{f:02d}.png')
        bpy.ops.render.render(write_still=True)
    print('SYMBOL_DONE', name)
