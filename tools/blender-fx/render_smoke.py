"""Torch smoke: a thin trail of smoke curling up off a flame, seamless loop (headless):

    E:/Blender/blender.exe -b --factory-startup --python tools/blender-fx/render_smoke.py -- <out dir>

32 frames (played at 16 fps = 2 s). Three wisps, each a tube whose sideways curl travels up it; the curl's phase
turns exactly once per loop, so frame 32 is frame 0. They thin and fade with height. Rendered white on
transparent: the game tints it to the scene and keeps it faint. Frames: smoke_XX.png, 128 x 256.
"""
import bpy, math, os, sys

OUT = sys.argv[sys.argv.index('--') + 1]
FRAMES = 32
os.makedirs(OUT, exist_ok=True)
scene = bpy.context.scene
for o in list(bpy.data.objects): bpy.data.objects.remove(o, do_unlink=True)
scene.render.engine = 'BLENDER_EEVEE'; scene.render.film_transparent = True
scene.render.image_settings.file_format = 'PNG'; scene.render.image_settings.color_mode = 'RGBA'
scene.view_settings.view_transform = 'Standard'
scene.render.resolution_x, scene.render.resolution_y, scene.render.resolution_percentage = 128, 256, 100
try: scene.eevee.taa_render_samples = 24
except Exception: pass

cam_data = bpy.data.cameras.new('cam'); cam_data.type = 'ORTHO'; cam_data.ortho_scale = 4.0
cam = bpy.data.objects.new('cam', cam_data); scene.collection.objects.link(cam); scene.camera = cam
cam.location = (0, 2.0, 10)                                  # frame: x -1..1, y 0..4 (the flame tip at the bottom)

m = bpy.data.materials.new('smoke'); m.use_nodes = True; nt = m.node_tree; nt.nodes.clear(); N = nt.nodes.new; L = nt.links.new
out = N('ShaderNodeOutputMaterial'); em = N('ShaderNodeEmission'); em.inputs['Color'].default_value = (1, 1, 1, 1)
# opacity is constant here; pack_smoke fades it with height and softens it (a blended gradient on a curve
# came out clipped)
clear = N('ShaderNodeBsdfTransparent'); mix = N('ShaderNodeMixShader')
mix.inputs['Fac'].default_value = 0.9; L(clear.outputs[0], mix.inputs[1]); L(em.outputs[0], mix.inputs[2]); L(mix.outputs[0], out.inputs['Surface'])
try: m.surface_render_method = 'BLENDED'
except Exception: pass

wisps = []
for k in range(2):
    data = bpy.data.curves.new(f'w{k}', 'CURVE'); data.dimensions = '3D'; data.bevel_depth = 0.05; data.bevel_resolution = 3
    o = bpy.data.objects.new(f'w{k}', data); scene.collection.objects.link(o); data.materials.append(m)
    o.scale = (1, 1, 1); wisps.append(o)
for f in range(FRAMES):
    ph = math.tau * f / FRAMES
    for k, o in enumerate(wisps):
        d = o.data
        while d.splines: d.splines.remove(d.splines[0])
        sp = d.splines.new('POLY'); sp.points.add(59)
        for i in range(60):
            y = 4.0 * i / 59; grow = min(1, y / 1.2)
            x = (0.06 + 0.3 * grow) * math.sin(y * 1.25 - ph + k * 2.6) + 0.14 * math.sin(y * 2.7 - 2 * ph + k * 1.3) * grow ** 2 + (k - 0.5) * 0.1 * y
            sp.points[i].co = (x, y, 0, 1); sp.points[i].radius = (0.5 + 0.9 * grow) * (1.1 - 0.35 * k)
    scene.render.filepath = os.path.join(OUT, f'smoke_{f:02d}.png'); bpy.ops.render.render(write_still=True)
print('SMOKE_DONE')
