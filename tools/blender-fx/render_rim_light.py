"""Blender side of rim_light.py (2026-11-25): light flat game art as if it had relief (run headless):

    E:/Blender/blender.exe -b --factory-startup --python tools/blender-fx/render_rim_light.py -- <job.json>

job.json: {"items": [{"albedo": png, "height": png16, "w": px, "h": px, "out": {"<name>": {"az": deg, "el": deg,
"bump": 0|1}}}]}. Each item is a plane with the art as base colour (Non-Color, Raw view: the output is linear in the
art's own values) and the prepared height through a Bump node into a Principled BSDF (roughness 0.42), lit by one sun
with no world light. `bump` 0 renders the same light on the flat plane: rim_light.py subtracts it, keeping only the
light the relief adds (bright on slopes facing the sun, the speculars of round forms). 8-bit PNG out (PIL drops 16-bit RGBA to 8 bits silently).
"""
import bpy, json, math, sys
from pathlib import Path

job = json.loads(Path(sys.argv[sys.argv.index('--') + 1]).read_text('utf8'))
scene = bpy.context.scene


def reset():
    for o in list(bpy.data.objects):
        bpy.data.objects.remove(o, do_unlink=True)
    for m in list(bpy.data.materials):
        bpy.data.materials.remove(m)
    for im in list(bpy.data.images):
        bpy.data.images.remove(im)
    scene.render.engine = 'BLENDER_EEVEE'
    scene.render.film_transparent = True
    scene.render.image_settings.file_format = 'PNG'
    scene.render.image_settings.color_mode = 'RGBA'
    scene.render.image_settings.color_depth = '8'
    scene.view_settings.view_transform = 'Raw'
    scene.view_settings.look = 'None'
    try:
        scene.eevee.taa_render_samples = 16
    except Exception:
        pass
    scene.world = bpy.data.worlds.new('dark')
    scene.world.use_nodes = True
    scene.world.node_tree.nodes['Background'].inputs[1].default_value = 0.0


for item in job['items']:
    w, h = item['w'], item['h']
    for name, spec in item['out'].items():
        reset()
        scene.render.resolution_x, scene.render.resolution_y = w, h
        scene.render.resolution_percentage = 100
        bpy.ops.mesh.primitive_plane_add(size=1)
        plane = bpy.context.object
        plane.scale = (w / max(w, h), h / max(w, h), 1)
        m = bpy.data.materials.new('art')
        m.use_nodes = True
        nt = m.node_tree
        bsdf = nt.nodes['Principled BSDF']
        bsdf.inputs['Roughness'].default_value = 0.42
        tc = nt.nodes.new('ShaderNodeTexCoord')
        alb = nt.nodes.new('ShaderNodeTexImage')
        alb.image = bpy.data.images.load(item['albedo'])
        alb.image.colorspace_settings.name = 'Non-Color'
        alb.interpolation = 'Cubic'
        nt.links.new(tc.outputs['UV'], alb.inputs['Vector'])
        nt.links.new(alb.outputs['Color'], bsdf.inputs['Base Color'])
        nt.links.new(alb.outputs['Alpha'], bsdf.inputs['Alpha'])
        hgt = nt.nodes.new('ShaderNodeTexImage')
        hgt.image = bpy.data.images.load(item['height'])
        hgt.image.colorspace_settings.name = 'Non-Color'
        hgt.interpolation = 'Cubic'
        nt.links.new(tc.outputs['UV'], hgt.inputs['Vector'])
        bump = nt.nodes.new('ShaderNodeBump')
        bump.inputs['Strength'].default_value = 1.0 if spec.get('bump', 1) else 0.0
        bump.inputs['Distance'].default_value = spec.get('distance', 0.06)
        nt.links.new(hgt.outputs['Color'], bump.inputs['Height'])
        nt.links.new(bump.outputs['Normal'], bsdf.inputs['Normal'])
        plane.data.materials.append(m)
        sun_d = bpy.data.lights.new('sun', 'SUN')
        sun_d.energy = 3.0
        sun_d.angle = math.radians(6)
        sun = bpy.data.objects.new('sun', sun_d)
        scene.collection.objects.link(sun)
        # az: 0 = from the right, 90 = from the top (image space); el: degrees above the plane
        az, el = math.radians(spec['az']), math.radians(spec['el'])
        d = (math.cos(el) * math.cos(az), math.cos(el) * math.sin(az), math.sin(el))
        sun.rotation_euler = (0, 0, 0)
        sun.rotation_mode = 'QUATERNION'
        from mathutils import Vector
        sun.rotation_quaternion = Vector(d).to_track_quat('Z', 'Y')
        cd = bpy.data.cameras.new('cam')
        cd.type = 'ORTHO'
        cd.ortho_scale = 1.0
        cam = bpy.data.objects.new('cam', cd)
        scene.collection.objects.link(cam)
        cam.location = (0, 0, 2)
        scene.camera = cam
        scene.render.filepath = spec['path']
        bpy.ops.render.render(write_still=True)
print('rim renders done', len(job['items']))
