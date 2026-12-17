"""A themed win-line strip for Mummy Mayhem: a linen bandage, rendered in Blender (headless):

    E:/Blender/blender.exe -b --factory-startup --python tools/winline-fx/render_bandage.py -- <out dir>

16 frames, 512 x 128, tileable along x like render_fx.py's beam, so WinBeams lays it along the line the same way.
The strip ripples (a wave travelling along it) and twists a little, showing its paler underside on the turns; a
second, narrower strip winds round it, as a bandage overlaps itself. Toon-shaded to match the symbol art.
Everything is periodic in x over the 8-unit tile and in time over the 16 frames.
"""
import bpy, math, sys
ARGS = sys.argv[sys.argv.index('--') + 1:]
OUT = ARGS[0]
PALETTE = ARGS[1] if len(ARGS) > 1 else 'linen'      # 'velvet': Fang Frenzy's blood-red ribbon with a silver hem
TAU = math.tau
scene = bpy.context.scene
for o in list(bpy.data.objects): bpy.data.objects.remove(o, do_unlink=True)
scene.render.engine = 'BLENDER_EEVEE'; scene.render.film_transparent = True
scene.render.image_settings.file_format = 'PNG'; scene.render.image_settings.color_mode = 'RGBA'
scene.view_settings.view_transform = 'Standard'
scene.render.resolution_x, scene.render.resolution_y = 512, 128
try: scene.eevee.taa_render_samples = 32
except Exception: pass
scene.world = bpy.data.worlds.new('w'); scene.world.use_nodes = True; scene.world.node_tree.nodes['Background'].inputs[1].default_value = 0.4
cam_data = bpy.data.cameras.new('cam'); cam_data.type = 'ORTHO'; cam_data.ortho_scale = 8
cam = bpy.data.objects.new('cam', cam_data); scene.collection.objects.link(cam); scene.camera = cam; cam.location = (0, 0, 10)
sun = bpy.data.objects.new('sun', bpy.data.lights.new('sun', 'SUN')); scene.collection.objects.link(sun); sun.data.energy = 3; sun.rotation_euler = (math.radians(35), math.radians(-20), 0)


def lin(c): return tuple(v ** 2.2 for v in c)
def toon(name, color, shade, back):
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; nt.nodes.clear(); N = nt.nodes.new; L = nt.links.new
    out = N('ShaderNodeOutputMaterial'); diff = N('ShaderNodeBsdfDiffuse'); rgb = N('ShaderNodeShaderToRGB'); ramp = N('ShaderNodeValToRGB')
    ramp.color_ramp.interpolation = 'EASE'; ramp.color_ramp.elements[0].position = 0.3; ramp.color_ramp.elements[1].position = 0.5
    ramp.color_ramp.elements[0].color = (*lin(shade), 1); ramp.color_ramp.elements[1].color = (*lin(color), 1)
    L(diff.outputs[0], rgb.inputs[0]); L(rgb.outputs['Color'], ramp.inputs['Fac'])
    geo = N('ShaderNodeNewGeometry'); mix = N('ShaderNodeMix'); mix.data_type = 'RGBA'; mix.inputs['B'].default_value = (*lin(back), 1)
    L(geo.outputs['Backfacing'], mix.inputs['Factor']); L(ramp.outputs['Color'], mix.inputs['A'])
    em = N('ShaderNodeEmission'); L(mix.outputs['Result'], em.inputs['Color']); L(em.outputs[0], out.inputs['Surface'])
    return m


def strip(name, mat, width):
    d = bpy.data.curves.new(name, 'CURVE'); d.dimensions = '3D'; d.extrude = width; d.twist_mode = 'MINIMUM'
    o = bpy.data.objects.new(name, d); scene.collection.objects.link(o); d.materials.append(mat)
    return o


COL = {'linen': [((0.97, 0.91, 0.77), (0.72, 0.6, 0.45), (0.88, 0.8, 0.64)), ((0.93, 0.85, 0.68), (0.66, 0.53, 0.38), (0.82, 0.72, 0.55)), ((0.55, 0.42, 0.28), (0.38, 0.28, 0.18), (0.5, 0.4, 0.28))],
       'velvet': [((0.82, 0.1, 0.22), (0.42, 0.03, 0.12), (0.6, 0.08, 0.18)), ((0.86, 0.88, 0.94), (0.5, 0.52, 0.62), (0.7, 0.72, 0.8)), ((0.2, 0.06, 0.14), (0.12, 0.03, 0.08), (0.18, 0.05, 0.12))]}[PALETTE]
main = strip('main', toon('linen', *COL[0]), 0.36)
wrap = strip('wrap', toon('wrap', *COL[1]), 0.12 if PALETTE == 'velvet' else 0.16)
edge = strip('edge', toon('edge', *COL[2]), 0.42)      # a darker hem just behind, the strip's outline
edge.location.z = -0.05
K = lambda n: TAU * n / 8
for f in range(16):
    t = f / 16
    for o, pts in ((main, None), (edge, None), (wrap, None)):
        d = o.data
        while d.splines: d.splines.remove(d.splines[0])
    xs = [-4.4 + 8.8 * i / 199 for i in range(200)]
    def put(o, fn):
        sp = o.data.splines.new('POLY'); sp.points.add(len(xs) - 1)
        for i, x in enumerate(xs):
            y, z, tilt = fn(x); sp.points[i].co = (x, y, z, 1); sp.points[i].tilt = tilt
    ripple = lambda x: 0.12 * math.sin(K(3) * x - TAU * t) + 0.05 * math.sin(K(7) * x + TAU * 2 * t)
    twist = lambda x: 0.55 * math.sin(K(2) * x - TAU * t)
    put(main, lambda x: (ripple(x), 0, twist(x)))
    put(edge, lambda x: (ripple(x), 0, twist(x)))
    # the narrower strip winds round the main one, three turns a tile
    put(wrap, lambda x: (ripple(x) + 0.16 * math.sin(K(3) * x + TAU * t), 0.2 * math.cos(K(3) * x + TAU * t), K(3) * x + TAU * t))
    scene.render.filepath = f'{OUT}/bandage_{f:02d}.png'; bpy.ops.render.render(write_still=True)
print('BANDAGE_DONE')
