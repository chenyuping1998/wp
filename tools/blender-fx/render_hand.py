"""Hand poses for Volt Monster's mascot, rendered in Blender to match its painted hand (run headless):

    E:/Blender/blender.exe -b --factory-startup --python tools/blender-fx/render_hand.py -- <out dir> [pose ...]

The hand is built from metaballs (a palm and capsule finger segments that melt into each other at the knuckles,
the chunky blunt fingers of the painting), posed by forward kinematics from per-joint curl angles, then converted
to a mesh and shaded like the art: a soft three-step toon ramp in the painting's olive greens, the cyan rim it has on
its left edges, and a thin dark olive outline (inverted hull).

Frame: the camera looks along +Y; X is right, Z up. The wrist is at the top, the fingers hang down, the palm faces the
camera, the thumb is on the upper left, as in the left arm's painting.
"""
import bpy, math, sys
from mathutils import Vector, Matrix

args = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else ['E:/stake/tmp/bgfx/hand']
OUT = args[0]; WANT = args[1:] or ['open', 'fist', 'point', 'thumb', 'grip']
scene = bpy.context.scene


def srgb(r, g, b): return tuple(((c / 255 + 0.055) / 1.055) ** 2.4 if c / 255 > 0.04045 else c / 255 / 12.92 for c in (r, g, b))


DARK, MID, LIGHT, RIM, LINE = srgb(78, 92, 24), srgb(128, 147, 54), srgb(176, 196, 84), srgb(90, 235, 235), srgb(52, 62, 18)

# fingers: knuckle position on the palm (x, z), base direction (radians from straight down, + toward the thumb side),
# segment lengths, radius
FINGERS = {
    'index': dict(base=(-0.7, -0.62), dir=-0.42, segs=(0.5, 0.4, 0.34), r=0.24),
    'middle': dict(base=(-0.24, -0.78), dir=-0.12, segs=(0.56, 0.44, 0.36), r=0.25),
    'ring': dict(base=(0.24, -0.76), dir=0.14, segs=(0.52, 0.4, 0.33), r=0.24),
    'pinky': dict(base=(0.68, -0.58), dir=0.4, segs=(0.4, 0.32, 0.27), r=0.22),
}
THUMB = dict(base=(-0.74, 0.1), segs=(0.46, 0.4, 0.34), r=0.28)

# poses: per finger the curl of each joint (degrees, toward the palm = toward the camera), plus spread scale;
# the thumb has its own: (swing across the palm, curl1, curl2, curl3)
POSES = {
    'open': dict(curl={'index': (8, 8, 6), 'middle': (6, 8, 6), 'ring': (8, 10, 6), 'pinky': (10, 10, 8)}, spread=1.0, thumb=(0, 10, 10, 8)),
    'fist': dict(curl={f: (88, 100, 70) for f in FINGERS}, spread=0.3, thumb=(95, 25, 35, 15)),
    'point': dict(curl={'index': (4, 4, 2), 'middle': (88, 100, 70), 'ring': (90, 100, 70), 'pinky': (92, 100, 70)}, spread=0.35, thumb=(90, 25, 35, 15)),
    'thumb': dict(curl={f: (88, 100, 70) for f in FINGERS}, spread=0.3, thumb=(-10, 0, 4, 2)),
    'grip': dict(curl={f: (45, 55, 40) for f in FINGERS}, spread=0.6, thumb=(35, 20, 25, 15)),
}


def reset():
    for o in list(bpy.data.objects): bpy.data.objects.remove(o, do_unlink=True)
    for m in list(bpy.data.metaballs): bpy.data.metaballs.remove(m)
    scene.render.engine = 'BLENDER_EEVEE'; scene.render.film_transparent = True
    scene.render.image_settings.file_format = 'PNG'; scene.render.image_settings.color_mode = 'RGBA'
    scene.view_settings.view_transform = 'Standard'
    try: scene.eevee.taa_render_samples = 64
    except Exception: pass
    scene.world = bpy.data.worlds.new('w'); scene.world.use_nodes = True
    scene.world.node_tree.nodes['Background'].inputs[0].default_value = (0, 0, 0, 1)


def material():
    m = bpy.data.materials.new('skin'); m.use_nodes = True; nt = m.node_tree; nt.nodes.clear()
    out = nt.nodes.new('ShaderNodeOutputMaterial')
    d = nt.nodes.new('ShaderNodeBsdfDiffuse'); s2r = nt.nodes.new('ShaderNodeShaderToRGB'); nt.links.new(d.outputs[0], s2r.inputs[0])
    ramp = nt.nodes.new('ShaderNodeValToRGB'); ramp.color_ramp.interpolation = 'EASE'
    e = ramp.color_ramp.elements; e[0].position = 0.05; e[0].color = (*DARK, 1); e[1].position = 0.5; e[1].color = (*LIGHT, 1)
    mid = e.new(0.22); mid.color = (*MID, 1)
    bw = nt.nodes.new('ShaderNodeRGBToBW'); nt.links.new(s2r.outputs[0], bw.inputs[0]); nt.links.new(bw.outputs[0], ramp.inputs[0])
    # cyan rim on the left edges: fresnel, kept to normals facing left
    lw = nt.nodes.new('ShaderNodeLayerWeight'); lw.inputs['Blend'].default_value = 0.35
    geo = nt.nodes.new('ShaderNodeNewGeometry'); sep = nt.nodes.new('ShaderNodeSeparateXYZ'); nt.links.new(geo.outputs['Normal'], sep.inputs[0])
    left = nt.nodes.new('ShaderNodeMapRange'); left.inputs['From Min'].default_value = 0.0; left.inputs['From Max'].default_value = -0.6
    nt.links.new(sep.outputs['X'], left.inputs['Value'])
    rimk = nt.nodes.new('ShaderNodeMath'); rimk.operation = 'MULTIPLY'; nt.links.new(lw.outputs['Facing'], rimk.inputs[0]); nt.links.new(left.outputs['Result'], rimk.inputs[1])
    rims = nt.nodes.new('ShaderNodeMapRange'); rims.inputs['From Min'].default_value = 0.45; rims.inputs['From Max'].default_value = 0.75
    nt.links.new(rimk.outputs[0], rims.inputs['Value'])
    mix = nt.nodes.new('ShaderNodeMix'); mix.data_type = 'RGBA'; nt.links.new(rims.outputs['Result'], mix.inputs['Factor'])
    nt.links.new(ramp.outputs['Color'], mix.inputs['A']); mix.inputs['B'].default_value = (*RIM, 1)
    em = nt.nodes.new('ShaderNodeEmission'); nt.links.new(mix.outputs['Result'], em.inputs['Color'])
    nt.links.new(em.outputs[0], out.inputs['Surface'])
    line = bpy.data.materials.new('line'); line.use_nodes = True; lt = line.node_tree; lt.nodes.clear()
    lo = lt.nodes.new('ShaderNodeOutputMaterial'); le = lt.nodes.new('ShaderNodeEmission'); le.inputs['Color'].default_value = (*LINE, 1)
    lt.links.new(le.outputs[0], lo.inputs['Surface']); line.use_backface_culling = True
    return m, line


def chain(start, direction, segs, curls, axis):
    """Forward kinematics in the hand's plane plus depth: each joint bends `curl` degrees about `axis`."""
    pts = [Vector(start)]; d = Vector(direction).normalized(); total = 0
    for L, c in zip(segs, curls):
        total += math.radians(c)
        dd = (Matrix.Rotation(total, 3, axis) @ d)
        pts.append(pts[-1] + dd * L)
    return pts


def build(pose):
    """Primitives (an ellipsoid palm, a wrist, capsule segments) joined, voxel-remeshed into one skin and smoothed:
    knuckles melt together like the painting's, and every size is exactly what the tables say."""
    reset()
    parts = []

    def add(o): parts.append(o); return o

    def capsule(a, b, r):
        v = b - a; q = Vector((0, 0, 1)).rotation_difference(v.normalized())
        bpy.ops.mesh.primitive_cylinder_add(vertices=24, radius=r, depth=v.length, location=(a + b) / 2, rotation=q.to_euler()); add(bpy.context.object)
        for c in (a, b):
            bpy.ops.mesh.primitive_uv_sphere_add(segments=24, ring_count=12, radius=r, location=c); add(bpy.context.object)
    # palm: a rounded slab, and the wrist above it
    bpy.ops.mesh.primitive_uv_sphere_add(segments=32, ring_count=16, radius=1, location=(0, 0, -0.08)); palm = add(bpy.context.object)
    palm.scale = (1.0, 0.36, 0.86)
    bpy.ops.mesh.primitive_cone_add(vertices=32, radius1=0.7, radius2=0.58, depth=0.9, location=(0.05, 0.03, 0.95)); wr = add(bpy.context.object); wr.scale = (1, 0.6, 1)
    spread = pose['spread']
    for name, f in FINGERS.items():
        ang = f['dir'] * spread
        start = Vector((f['base'][0] * 1.08, -0.04, f['base'][1]))
        direction = Vector((-math.sin(ang), 0, -math.cos(ang)))
        axis = direction.cross(Vector((0, -1, 0))).normalized()
        pts = chain(start, direction, f['segs'], pose['curl'][name], axis)   # +axis bends toward the camera
        for i, (a, b) in enumerate(zip(pts, pts[1:])): capsule(a, b, f['r'] * (1 - 0.04 * i))
    sw, c1, c2, c3 = pose['thumb']
    tdir = Vector((-0.75, -0.25, 0.62)).normalized()
    tdir = Matrix.Rotation(math.radians(sw), 3, Vector((0, 0, 1))) @ tdir
    tdir = (Matrix.Rotation(math.radians(sw * 0.9), 3, Vector((0, 1, 0))) @ tdir).normalized()
    taxis = tdir.cross(Vector((0, -1, 0))).normalized()
    pts = chain(Vector((THUMB['base'][0], -0.1, THUMB['base'][1])), tdir, THUMB['segs'], (c1, c2, c3), taxis)
    for i, (a, b) in enumerate(zip(pts, pts[1:])): capsule(a, b, THUMB['r'] * (1 - 0.06 * i))
    bpy.ops.object.select_all(action='DESELECT')
    for o in parts: o.select_set(True)
    bpy.context.view_layer.objects.active = parts[0]
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    bpy.ops.object.join(); me = bpy.context.object
    rm = me.modifiers.new('fuse', 'REMESH'); rm.mode = 'VOXEL'; rm.voxel_size = 0.022
    sm = me.modifiers.new('soften', 'SMOOTH'); sm.factor = 0.6; sm.iterations = 3
    bpy.ops.object.modifier_apply(modifier='fuse'); bpy.ops.object.modifier_apply(modifier='soften')
    bpy.ops.object.shade_smooth()
    skin, line = material(); me.data.materials.append(skin); me.data.materials.append(line)
    sol = me.modifiers.new('outline', 'SOLIDIFY'); sol.thickness = 0.022; sol.offset = 1; sol.use_flip_normals = True; sol.material_offset = 1
    return me


def lights_camera():
    sun = bpy.data.lights.new('key', 'SUN'); sun.energy = 3.2; so = bpy.data.objects.new('key', sun); scene.collection.objects.link(so)
    so.rotation_euler = Vector((0.55, 0.85, -0.5)).to_track_quat('-Z', 'Y').to_euler()          # from upper right, in front
    cd = bpy.data.cameras.new('cam'); cd.type = 'ORTHO'; cd.ortho_scale = 4.4
    c = bpy.data.objects.new('cam', cd); scene.collection.objects.link(c); scene.camera = c
    c.location = (0, -10, -0.55); c.rotation_euler = (math.pi / 2, 0, 0)


for name in WANT:
    build(POSES[name]); lights_camera()
    scene.render.resolution_x = scene.render.resolution_y = 512
    scene.render.filepath = f'{OUT}/hand_{name}.png'; bpy.ops.render.render(write_still=True)
