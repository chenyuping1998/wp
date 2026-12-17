"""The conversion's card flip, rendered in Blender from each game's own card art (run headless):

    E:/Blender/blender.exe -b --factory-startup --python tools/blender-fx/render_card_flip.py -- <app dir> <work dir>

For the Wild Alchemy reskins (SprayMonkey / GalleryNight / FjordSaga, 2026-11-23). When the cast's swarm
converts a person card, the card now turns over in 3-D and comes up WILD: a thin card with the person's art on
the front and that person's WILD card on the back, rotated 180 degrees about its vertical axis, lifting toward
the camera and tipping a little at mid-turn, growing from the person card's size in the cell (0.94) to the WILD's
(1.08) so both ends match what the board draws. The art is emitted unlit (raw sRGB values in and out), so the first
frame IS the flat person card and the last IS the flat WILD card; only the turn in between is shaded (faces dim
as they turn edge-on, uniformly per frame; the edge is the card's dark core). No glint or sheen (the user rejected light sweeps on tiles).

Writes <work>/<h1..h4>/f_00..f_17.png at 224 px covering 1.4 cells; pack_card_flip.py packs them into the game.
"""
import bpy, math, sys
from pathlib import Path

args = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
APP, WORK = Path(args[0]), Path(args[1])
SYMBOLS = APP / 'static/assets/sprites/wildAlchemy/symbols'
FRAMES = 18
PX = 224
COVER = 1.4          # cells across the frame
CARD, WILD = 0.94, 1.08
scene = bpy.context.scene


def reset():
    for o in list(bpy.data.objects):
        bpy.data.objects.remove(o, do_unlink=True)
    scene.render.engine = 'BLENDER_EEVEE'
    scene.render.film_transparent = True
    scene.render.image_settings.file_format = 'PNG'
    scene.render.image_settings.color_mode = 'RGBA'
    # raw sRGB numbers in and out: the texture is filtered in gamma space like the game's WebGL sampling
    # (a linear-space downscale of line art came out ~6 levels brighter than the flat card)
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


def face_material(name, image):
    """the art, unlit; the whole face dims with the turn (set per frame), so face-on is exactly the art"""
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    nt.nodes.clear()
    out = nt.nodes.new('ShaderNodeOutputMaterial')
    tex = nt.nodes.new('ShaderNodeTexImage')
    tex.image = image
    image.colorspace_settings.name = 'Non-Color'
    tex.interpolation = 'Cubic'
    em = nt.nodes.new('ShaderNodeEmission')
    em.name = 'emit'
    em.inputs['Strength'].default_value = 1.0
    nt.links.new(tex.outputs['Color'], em.inputs['Color'])
    nt.links.new(em.outputs[0], out.inputs['Surface'])
    return m


def edge_material():
    m = bpy.data.materials.new('edge')
    m.use_nodes = True
    nt = m.node_tree
    nt.nodes.clear()
    out = nt.nodes.new('ShaderNodeOutputMaterial')
    em = nt.nodes.new('ShaderNodeEmission')
    em.inputs['Color'].default_value = (0.05, 0.035, 0.03, 1)
    nt.links.new(em.outputs[0], out.inputs['Surface'])
    return m


def plane(name, material, flip):
    bpy.ops.mesh.primitive_plane_add(size=1)
    p = bpy.context.object
    p.name = name
    p.data.materials.append(material)
    if flip:
        p.rotation_euler = (0, math.pi, 0)
    return p


def ease(u):
    u = max(0.0, min(1.0, u))
    return u * u * u * (u * (u * 6 - 15) + 10)


def render(person):
    reset()
    front_img = bpy.data.images.load(str(SYMBOLS / f'{person}.png'))
    back_img = bpy.data.images.load(str(SYMBOLS / f'w_{person}.png'))
    card = bpy.data.objects.new('card', None)
    scene.collection.objects.link(card)
    thick = 0.012
    front = plane('front', face_material('front', front_img), False)
    front.location = (0, 0, thick / 2)
    back = plane('back', face_material('back', back_img), True)
    back.location = (0, 0, -thick / 2)
    bpy.ops.mesh.primitive_cube_add(size=1)
    core = bpy.context.object
    core.scale = (0.985, 0.985, thick * 0.98)
    core.data.materials.append(edge_material())
    for o in (front, back, core):
        o.parent = card
    # a perspective camera framing COVER cells at the card's plane
    cd = bpy.data.cameras.new('cam')
    cd.lens = 50
    cd.sensor_width = 36
    cd.sensor_fit = 'HORIZONTAL'
    cam = bpy.data.objects.new('cam', cd)
    scene.collection.objects.link(cam)
    scene.camera = cam
    dist = (COVER / 2) / math.tan(math.atan(18 / 50))
    cam.location = (0, 0, dist)
    out = WORK / person
    out.mkdir(parents=True, exist_ok=True)
    for f in range(FRAMES):
        e = ease(f / (FRAMES - 1))
        lift = math.sin(math.pi * e)
        s = CARD + (WILD - CARD) * e
        card.scale = (s, s, s)
        card.location = (0, 0, 0.16 * lift)
        card.rotation_euler = (0.08 * lift, math.pi * e, 0)
        # dim with the turn (edge-on darkest), exactly 1 face-on at both ends
        k = 1 - 0.42 * math.sin(math.pi * e) ** 2
        for o in (front, back):
            o.active_material.node_tree.nodes['emit'].inputs['Strength'].default_value = k
        scene.render.filepath = str(out / f'f_{f:02d}.png')
        bpy.ops.render.render(write_still=True)


for person in ('h1', 'h2', 'h3', 'h4'):
    render(person)
print('card flips done', APP.name)
