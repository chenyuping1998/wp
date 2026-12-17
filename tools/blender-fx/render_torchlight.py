"""Torchlight on the painted tomb (review: "improve background, now it is too static"), headless:

    E:/Blender/blender.exe -b --factory-startup --python tools/blender-fx/render_torchlight.py -- <plate dir> <work dir>

Same method as Fang's candelabras (render_bglight.py fang_candles): each background plate is laid on a plane
whose bump comes from its own shading, and relit by a warm point light where each torch's flame burns, so the
PAINTED stone, reliefs and pillars catch a light that wavers with the fire (the ridges of the reliefs throw the
light about, which a flat additive glow cannot do). 24 looping frames per torch, rendered at half size over a
640 x 640 box round the flame; pack_torchlight.py turns them into the game's add-blended atlases.
"""
import bpy, math, os, sys

args = sys.argv[sys.argv.index('--') + 1:]
PLATES, WORK = args[0], args[1]
TAU = math.tau
N, BOX = 24, 640
# plate -> torches: (name, flame base x, y in the 1920 x 1080 plate, flame height)
TORCHES = {
    'base': ('bg_base_far.webp', [('base_l', 100, 160, 166), ('base_r', 1850, 330, 164)]),
    'feature': ('bg_feature_far.webp', [('feature_l', 375, 600, 114), ('feature_r', 1630, 668, 114)]),
    'hold': ('bg_holdandspin_far.webp', [('hold_l', 487, 90, 96), ('hold_r', 1547, 90, 96)]),
}
scene = bpy.context.scene


def reset():
    for o in list(bpy.data.objects): bpy.data.objects.remove(o, do_unlink=True)
    scene.render.engine = 'BLENDER_EEVEE'; scene.render.film_transparent = False
    scene.render.image_settings.file_format = 'PNG'; scene.render.image_settings.color_mode = 'RGB'
    scene.view_settings.view_transform = 'Standard'
    try: scene.eevee.taa_render_samples = 32
    except Exception: pass
    scene.world = bpy.data.worlds.new('black'); scene.world.use_nodes = True
    scene.world.node_tree.nodes['Background'].inputs[0].default_value = (0, 0, 0, 1)


def boxes():
    for mode, (plate, torches) in TORCHES.items():
        for name, x, y, h in torches:
            cx, cy = x, y - h * 0.45                       # the light sits in the body of the flame
            x0 = int(max(0, min(1920 - BOX, cx - BOX / 2))); y0 = int(max(0, min(1080 - BOX, cy - BOX / 2)))
            yield mode, plate, name, (cx, cy), (x0, y0, x0 + BOX, y0 + BOX)


if __name__ == '__main__':
    os.makedirs(f'{WORK}/torch', exist_ok=True)
    for mode, (plate, torches) in TORCHES.items():
        reset()
        paint = bpy.data.images.load(os.path.join(PLATES, plate))
        cd = bpy.data.cameras.new('cam'); cd.type = 'ORTHO'; cd.ortho_scale = 19.2
        cam = bpy.data.objects.new('cam', cd); scene.collection.objects.link(cam); scene.camera = cam; cam.location = (0, 0, 10)
        m = bpy.data.materials.new('wall'); m.use_nodes = True; nt = m.node_tree; nt.nodes.clear()
        out = nt.nodes.new('ShaderNodeOutputMaterial'); tc = nt.nodes.new('ShaderNodeTexCoord'); tex = nt.nodes.new('ShaderNodeTexImage'); tex.image = paint
        nt.links.new(tc.outputs['UV'], tex.inputs['Vector'])
        gam = nt.nodes.new('ShaderNodeGamma'); gam.inputs[1].default_value = 0.6; nt.links.new(tex.outputs['Color'], gam.inputs[0])
        bw = nt.nodes.new('ShaderNodeRGBToBW'); nt.links.new(tex.outputs['Color'], bw.inputs[0])
        bump = nt.nodes.new('ShaderNodeBump'); bump.inputs['Strength'].default_value = 0.8; bump.inputs['Distance'].default_value = 0.06
        nt.links.new(bw.outputs[0], bump.inputs['Height'])
        d = nt.nodes.new('ShaderNodeBsdfDiffuse'); nt.links.new(gam.outputs[0], d.inputs['Color']); nt.links.new(bump.outputs[0], d.inputs['Normal'])
        nt.links.new(d.outputs[0], out.inputs['Surface'])
        bpy.ops.mesh.primitive_plane_add(size=1); pl = bpy.context.object; pl.scale = (19.2, 10.8, 1); pl.data.materials.append(m)
        scene.render.use_border = True; scene.render.use_crop_to_border = True
        scene.render.resolution_x, scene.render.resolution_y, scene.render.resolution_percentage = 1920, 1080, 50
        for _, _, name, (cx, cy), (x0, y0, x1, y1) in [b for b in boxes() if b[0] == mode]:
            ld = bpy.data.lights.new('torch', 'POINT'); ld.shadow_soft_size = 0.12; ld.color = (1, 0.6, 0.28)
            lamp = bpy.data.objects.new('torch', ld); scene.collection.objects.link(lamp)
            lx, ly = (cx - 960) * 0.01, (540 - cy) * 0.01
            scene.render.border_min_x, scene.render.border_max_x = x0 / 1920, x1 / 1920
            scene.render.border_min_y, scene.render.border_max_y = (1080 - y1) / 1080, (1080 - y0) / 1080
            for f in range(N):
                a = TAU * f / N; ph = len(name) * 0.9
                flick = 1 + 0.17 * math.sin(a * 2 + ph) + 0.1 * math.sin(a * 5 + ph * 2) + 0.06 * math.sin(a * 9 + ph)
                ld.energy = 120 * flick
                lamp.location = (lx + 0.03 * math.sin(a * 3 + ph), ly + 0.025 * math.sin(a * 4 + ph), 0.75)
                scene.render.filepath = f'{WORK}/torch/{name}_{f:02d}.png'; bpy.ops.render.render(write_still=True)
            bpy.data.objects.remove(lamp, do_unlink=True)
        print('TORCH_DONE', mode)
