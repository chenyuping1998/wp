"""Background light passes for the Wild Alchemy reskins, rendered in Blender from each scene's own painting (headless):

    E:/Blender/blender.exe -b --factory-startup --python tools/blender-fx/render_wa_light.py -- <app dir> <game> <work dir>

<game> is spray | gallery | fjord. For both scenes (mg, fg) the painted base (static/assets/artBriefMotion/<scene>/
images/00_base.jpg) goes on a plane at 0.01 units per px with a bump taken from its own luminance, and is relit by
ONLY the light of one source on black (the vfx-from-the-painting trick of render_bglight.py), so the light carries the
painting's colour and texture. Sources sit where the loop's own light objects are: their positions are read from the
scene's tracks (scene.json + tracks.bin, frame 0), so nothing here is hand-placed in pixels.

Per pass: <work>/<scene>/<id>.png (and <id>_b.png for a flicker's second flame position), full 1920x1080 canvas at
half size. pack_wa_light.py crops, fades toward the board, normalises and packs them with sceneLight.json.
"""
import bpy, json, math, struct, sys
from pathlib import Path

args = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
APP, GAME, WORK = Path(args[0]), args[1], Path(args[2])
scene = bpy.context.scene
W, H = 1920, 1080

# light = ([x, y] canvas px, z height in px, colour, energy W, radius px); flicker passes add a 'b' offset in px.
# Positions are the bright cores of the loop's own light objects (alpha/brightness centroid of each mesh's image at
# frame 0, measured 2026-11-23); the board covers x 560-1360 and the cast stands right of it, so most passes light
# the LEFT side and the right-hand ones stay faint (pack_wa_light.py sets crop, fade and strength).
JOBS = {
    'spray': {
        'mg': [
            dict(id='lamp', light=([1638, 300], 90, (1.0, 0.78, 0.5), 900, 40)),           # streetlamp_light, right
            dict(id='sweep', area=True, colour=(1.0, 0.95, 0.85)),                         # passing headlights, left wall
        ],
        'fg': [
            dict(id='neon', light=([210, 790], 80, (1.0, 0.42, 0.8), 700, 80)),            # the SPRAY billboard, left
            dict(id='beacon', light=([1460, 352], 30, (1.0, 0.22, 0.15), 160, 10)),        # antenna_light, right
        ],
    },
    'gallery': {
        'mg': [
            # moonlight through the window (the loop's own flat white beam looked painted-on; the user called it
            # odd, so the game hides that mesh and shows this): a very wide spot at the window with a fully soft
            # cone (blend 1), aimed down-right, no haze — a narrow spot read as a stage light and an area light's
            # back plane cut a hard diagonal across the window
            dict(id='moon', spot=dict(at=[40, 60], z=260, to=[480, 880], angle=70, blend=1.0, energy=5000), colour=(0.66, 0.76, 1.0)),
            dict(id='chandelier', light=([1280, 190], 160, (1.0, 0.8, 0.55), 1100, 60)),   # right, faint
            dict(id='sweep', area=True, colour=(0.85, 0.92, 1.0)),                         # the guard's torch, left wall
        ],
        'fg': [
            dict(id='moon', light=([700, -150], 650, (0.66, 0.76, 1.0), 6000, 300)),       # high moonlight over the left
        ],
    },
    'fjord': {
        'mg': [
            dict(id='hearth', light=([797, 930], 300, (1.0, 0.55, 0.25), 3200, 70), b=(26, -14)),
            dict(id='lamp', light=([1333, 262], 70, (1.0, 0.62, 0.3), 380, 18), b=(-8, -6)),
        ],
        'fg': [
            dict(id='torch1', light=([127, 745], 80, (1.0, 0.58, 0.28), 520, 22), b=(-9, -7)),
            dict(id='torch2', light=([1470, 780], 80, (1.0, 0.58, 0.28), 520, 22), b=(9, -7)),
            dict(id='aurora', light=([560, 200], 600, (0.35, 1.0, 0.72), 5000, 300)),
        ],
    },
}


def boxes(sc):
    base = APP / 'static/assets/artBriefMotion' / sc
    meta = json.loads((base / 'scene.json').read_text('utf8'))
    raw = (base / 'tracks.bin').read_bytes()
    vals = struct.unpack(f"<{meta['stride']}f", raw[: meta['stride'] * 4])   # frame 0 only
    out = {}
    for m in meta['meshes']:
        v = vals[m['offset']:m['offset'] + m['count']]
        xs, ys = v[0::2], v[1::2]
        out[m['name']] = (min(xs), min(ys), max(xs), max(ys))
    return out


def reset():
    for o in list(bpy.data.objects):
        bpy.data.objects.remove(o, do_unlink=True)
    scene.render.engine = 'BLENDER_EEVEE'
    scene.render.film_transparent = False
    scene.render.image_settings.file_format = 'PNG'
    scene.render.image_settings.color_mode = 'RGB'
    scene.view_settings.view_transform = 'Standard'
    try:
        scene.eevee.taa_render_samples = 32
    except Exception:
        pass
    scene.world = bpy.data.worlds.new('black')
    scene.world.use_nodes = True
    scene.world.node_tree.nodes['Background'].inputs[0].default_value = (0, 0, 0, 1)
    scene.render.resolution_x, scene.render.resolution_y = W // 2, H // 2
    scene.render.resolution_percentage = 100


def wall(sc):
    paint = bpy.data.images.load(str(APP / 'static/assets/artBriefMotion' / sc / 'images/00_base.jpg'))
    m = bpy.data.materials.new('wall')
    m.use_nodes = True
    nt = m.node_tree
    nt.nodes.clear()
    out = nt.nodes.new('ShaderNodeOutputMaterial')
    tex = nt.nodes.new('ShaderNodeTexImage')
    tex.image = paint
    bw = nt.nodes.new('ShaderNodeRGBToBW')
    nt.links.new(tex.outputs['Color'], bw.inputs[0])
    bump = nt.nodes.new('ShaderNodeBump')
    bump.inputs['Strength'].default_value = 0.6
    bump.inputs['Distance'].default_value = 0.04
    nt.links.new(bw.outputs[0], bump.inputs['Height'])
    d = nt.nodes.new('ShaderNodeBsdfDiffuse')
    nt.links.new(tex.outputs['Color'], d.inputs['Color'])
    nt.links.new(bump.outputs[0], d.inputs['Normal'])
    nt.links.new(d.outputs[0], out.inputs['Surface'])
    bpy.ops.mesh.primitive_plane_add(size=1)
    pl = bpy.context.object
    pl.scale = (W * 0.01, H * 0.01, 1)
    pl.data.materials.append(m)
    cd = bpy.data.cameras.new('cam')
    cd.type = 'ORTHO'
    cd.ortho_scale = W * 0.01
    cam = bpy.data.objects.new('cam', cd)
    scene.collection.objects.link(cam)
    cam.location = (0, 0, 20)
    scene.camera = cam


def world_xy(x, y):
    return ((x - W / 2) * 0.01, (H / 2 - y) * 0.01)


def point(x, y, z, colour, energy, radius):
    d = bpy.data.lights.new('l', 'POINT')
    d.color = colour
    d.energy = energy
    d.shadow_soft_size = radius * 0.01
    o = bpy.data.objects.new('l', d)
    scene.collection.objects.link(o)
    wx, wy = world_xy(x, y)
    o.location = (wx, wy, z * 0.01)
    return o


def area_front(colour):
    """an even frontal light over the whole painting: the lit wall a moving spot reveals"""
    d = bpy.data.lights.new('a', 'AREA')
    d.shape = 'RECTANGLE'
    d.size, d.size_y = W * 0.012, H * 0.012
    d.color = colour
    d.energy = 4000
    o = bpy.data.objects.new('a', d)
    scene.collection.objects.link(o)
    o.location = (0, 0, 8)


def spot(at, z, to, angle, blend, energy, colour):
    d = bpy.data.lights.new('s', 'SPOT')
    d.color = colour
    d.energy = energy
    d.spot_size = math.radians(angle)
    d.spot_blend = blend
    d.shadow_soft_size = 0.3
    o = bpy.data.objects.new('s', d)
    scene.collection.objects.link(o)
    wx, wy = world_xy(*at)
    tx, ty = world_xy(*to)
    o.location = (wx, wy, z * 0.01)
    from mathutils import Vector
    o.rotation_euler = (Vector((tx, ty, 0.0)) - Vector(o.location)).to_track_quat('-Z', 'Y').to_euler()


def window_light(at, size, z, to, energy, colour):
    """a soft area light the size of the window, just off the wall, facing down toward `to`"""
    d = bpy.data.lights.new('w', 'AREA')
    d.shape = 'RECTANGLE'
    d.size, d.size_y = size[0] * 0.01, size[1] * 0.01
    d.color = colour
    d.energy = energy
    o = bpy.data.objects.new('w', d)
    scene.collection.objects.link(o)
    wx, wy = world_xy(*at)
    tx, ty = world_xy(*to)
    o.location = (wx, wy, z * 0.01)
    from mathutils import Vector
    o.rotation_euler = (Vector((tx, ty, 0.0)) - Vector(o.location)).to_track_quat('-Z', 'Y').to_euler()


def haze(density):
    """a thin scattering slab in front of the wall: the spot's cone shows as a soft shaft"""
    bpy.ops.mesh.primitive_cube_add(size=1)
    c = bpy.context.object
    c.scale = (W * 0.01, H * 0.01, 1.2)
    c.location = (0, 0, 0.62)
    m = bpy.data.materials.new('haze')
    m.use_nodes = True
    nt = m.node_tree
    nt.nodes.clear()
    out = nt.nodes.new('ShaderNodeOutputMaterial')
    v = nt.nodes.new('ShaderNodeVolumePrincipled')
    v.inputs['Density'].default_value = density
    v.inputs['Anisotropy'].default_value = 0.35
    nt.links.new(v.outputs[0], out.inputs['Volume'])
    c.data.materials.append(m)
    try:
        scene.eevee.volumetric_tile_size = '4'
        scene.eevee.volumetric_samples = 96
    except Exception:
        pass


def source_xy(spec, bx, at):
    names = spec if isinstance(spec, list) else [spec]
    if isinstance(spec, list) and len(spec) == 2 and all(isinstance(v, (int, float)) for v in spec):
        return spec
    pts = [bx[n] for n in names if n in bx]
    if not pts:
        raise SystemExit(f'{GAME}: no mesh {names}')
    x0 = min(p[0] for p in pts); y0 = min(p[1] for p in pts); x1 = max(p[2] for p in pts); y1 = max(p[3] for p in pts)
    return ((x0 + x1) / 2, y1 - 0.08 * (y1 - y0)) if at == 'bottom' else ((x0 + x1) / 2, (y0 + y1) / 2)


report = {}
for sc, passes in JOBS[GAME].items():
    bx = boxes(sc)
    (WORK / sc).mkdir(parents=True, exist_ok=True)
    for p in passes:
        variants = [('', (0, 0))] + ([('_b', p['b'])] if 'b' in p else [])
        for suffix, (dx, dy) in variants:
            reset()
            wall(sc)
            if p.get('area'):
                area_front(p['colour'])
                xy = None
            elif p.get('window'):
                wl = p['window']
                window_light(wl['at'], wl['size'], wl['z'], wl['to'], wl['energy'], p['colour'])
                if p.get('haze'):
                    haze(p['haze'])
                xy = wl['at']
            elif p.get('spot'):
                sp = p['spot']
                spot(sp['at'], sp['z'], sp['to'], sp['angle'], sp['blend'], sp['energy'], p['colour'])
                if p.get('haze'):
                    haze(p['haze'])
                xy = sp['at']
            else:
                spec, z, colour, energy, radius = p['light']
                xy = source_xy(spec, bx, p.get('at'))
                point(xy[0] + dx, xy[1] + dy, z, colour, energy, radius)
            scene.render.filepath = str(WORK / sc / f"{p['id']}{suffix}.png")
            bpy.ops.render.render(write_still=True)
        report[f"{sc}/{p['id']}"] = [round(v) for v in xy] if xy else 'area'
(WORK / 'sources.json').write_text(json.dumps(report, indent=1), 'utf8')
print('wa light done', GAME, report)
