"""Build and render the nine symbols in one transparent orthographic grid."""
import json
import math
from pathlib import Path
import sys

import bpy
from mathutils import Vector


manifest, destination = map(Path, sys.argv[sys.argv.index("--") + 1:])
data = json.loads(manifest.read_text(encoding="utf-8"))
size = data["frame"]
pieces = data["pieces"]
bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene
scene.render.engine = "BLENDER_EEVEE"
scene.render.resolution_x = scene.render.resolution_y = size * 3
scene.render.resolution_percentage = 100
scene.render.fps = 48
scene.render.film_transparent = True
scene.render.image_settings.file_format = "PNG"
scene.render.image_settings.color_mode = "RGBA"
scene.view_settings.view_transform = "Standard"
scene.frame_start = 1
scene.frame_end = data["frames"]
scene.world = bpy.data.worlds.new("Steel deck bounce")
scene.world.color = (.16, .20, .29)


def enamel(path, name):
    image = bpy.data.images.load(path)
    image.pack()
    image.filepath = "//packed/" + name + ".png"
    material = bpy.data.materials.new(name + " / existing artwork")
    material.use_nodes = True
    material.surface_render_method = "DITHERED"
    nodes = material.node_tree.nodes
    nodes.clear()
    links = material.node_tree.links
    texture = nodes.new("ShaderNodeTexImage")
    texture.image = image
    output = nodes.new("ShaderNodeOutputMaterial")
    emitter = nodes.new("ShaderNodeEmission")
    clear = nodes.new("ShaderNodeBsdfTransparent")
    blend = nodes.new("ShaderNodeMixShader")
    links.new(texture.outputs["Color"], emitter.inputs["Color"])
    links.new(texture.outputs["Alpha"], blend.inputs[0])
    links.new(clear.outputs[0], blend.inputs[1])
    links.new(emitter.outputs[0], blend.inputs[2])
    links.new(blend.outputs[0], output.inputs[0])
    return material


def metal(name, tone, emission, roughness):
    material = bpy.data.materials.new(name)
    material.diffuse_color = (*tone, 1)
    material.use_nodes = True
    surface = material.node_tree.nodes["Principled BSDF"]
    surface.inputs["Base Color"].default_value = (*tone, 1)
    surface.inputs["Metallic"].default_value = .57
    surface.inputs["Roughness"].default_value = roughness
    surface.inputs["Emission Color"].default_value = (*tone, 1)
    surface.inputs["Emission Strength"].default_value = emission
    return material


side = metal("Cast steel shell", (.075, .132, .161), .22, .35)
warm = metal("Exposed copper cut", (.80, .33, .095), .48, .23)
cold = metal("Exposed cyan core", (.11, .56, .73), .49, .24)
rim_metal = metal("Machined fracture lip", (.55, .61, .65), .43, .20)
for cut in (warm, cold, rim_metal):
    lamp = cut.node_tree.nodes["Principled BSDF"].inputs["Emission Strength"]
    for fraction, energy in ((0, .21), (.20, .79), (.47, .56), (1, .16)):
        lamp.default_value = energy
        lamp.keyframe_insert(data_path="default_value", frame=1 + fraction * (data["frames"] - 1))

# Thickness, release travel, tumble angle and downwards acceleration.
CHARACTER = {
    "H1": (10, .69, .94, 24), "H2": (9, .76, 1.05, 22), "H3": (7, .81, 1.26, 16),
    "H4": (7, .83, 1.19, 18), "L1": (6, .86, 1.12, 13), "L2": (8, .72, 1.02, 19),
    "L3": (8, .75, .96, 23), "L4": (6, .88, 1.24, 16), "P": (11, .74, .96, 21),
}


def point_segment_distance(point, first, last):
    line = last - first
    t = max(0, min(1, (point - first).dot(line) / line.length_squared))
    return (point - first - t * line).length


def shard(collection, label, index, outline, piece, image, home, profile):
    thickness, speed, spin_strength, fall = profile
    coordinates = piece["mask"]
    polygon = [Vector((x, y)) for x, y in zip(coordinates[::2], coordinates[1::2])]
    pivot = sum(polygon, Vector((0, 0))) / len(polygon) * .48
    verts, art_uv, faces, materials = [], [], [], []

    def vertex(point, depth):
        x, y = point
        ix = len(verts)
        verts.append((x - pivot.x, -y + pivot.y, depth))
        art_uv.append((x / size + .5, .5 - y / size))
        return ix

    def face(indices, slot):
        faces.append(indices)
        materials.append(slot)

    front = [vertex(p, 0) for p in polygon]
    back = [vertex(p, -thickness) for p in polygon]
    face(front, 0)
    face(back[::-1], 0)
    for contour in outline:
        loop = [Vector(point) for point in contour]
        lip = [vertex(p, -.10) for p in loop]
        rim = [vertex(p, -thickness * .19) for p in loop]
        underside = [vertex(p, -thickness + .20) for p in loop]
        for i, (p, q) in enumerate(zip(loop, loop[1:] + loop[:1])):
            after = (i + 1) % len(loop)
            center = (p + q) / 2
            cut = any(point_segment_distance(center, a, b) < 1.7 for a, b in zip(polygon, polygon[1:] + polygon[:1]))
            slot = (2 if index % 2 == 0 else 3) if cut else 1
            face([lip[i], rim[i], rim[after], lip[after]], 4 if cut else 1)
            face([rim[i], underside[i], underside[after], rim[after]], slot)

    mesh = bpy.data.meshes.new(label)
    mesh.from_pydata(verts, [], faces)
    mesh.update()
    uv = mesh.uv_layers.new(name="Original painted face")
    for loop in mesh.loops:
        uv.data[loop.index].uv = art_uv[loop.vertex_index]
    for material in (image, side, warm, cold, rim_metal):
        mesh.materials.append(material)
    for poly, slot in zip(mesh.polygons, materials):
        poly.material_index = slot
    obj = bpy.data.objects.new(label, mesh)
    collection.objects.link(obj)
    obj.rotation_mode = "XYZ"
    home = Vector((home[0] + pivot.x, home[1] - pivot.y, 0))
    for frame in range(1, data["frames"] + 1):
        t = (frame - 1) / (data["frames"] - 1)
        drift = 1 - (1 - t) ** 2.5
        roll = (.74 * t + .26 * math.sin(t * math.pi * .5)) * spin_strength
        spin = -1 if index == 1 else 1
        obj.location = home + Vector((piece["x"] * speed * drift,
                                      -piece["y"] * .65 * drift - fall * t*t,
                                      (index - 1) * 7 * drift))
        obj.rotation_euler = ((.86 + .09 * index) * spin * roll, -spin * 1.30 * roll, -piece["turn"] * drift)
        obj.keyframe_insert(data_path="location", frame=frame)
        obj.keyframe_insert(data_path="rotation_euler", frame=frame)


for i, symbol in enumerate(data["symbols"]):
    name = symbol["name"]
    collection = bpy.data.collections.new(name)
    scene.collection.children.link(collection)
    texture = enamel(symbol["texture"], name)
    center = ((i % 3 - 1) * size, (1 - i // 3) * size)
    for index, (piece, contour) in enumerate(zip(pieces, symbol["contours"])):
        shard(collection, f"{name} / fragment {index + 1}", index, contour,
              piece, texture, center, CHARACTER[name])


def area_light(name, location, color, power, width):
    source = bpy.data.lights.new(name, "AREA")
    source.color, source.energy, source.shape, source.size = color, power, "DISK", width
    obj = bpy.data.objects.new(name, source)
    scene.collection.objects.link(obj)
    obj.location = location
    obj.rotation_euler = (-obj.location).to_track_quat("-Z", "Y").to_euler()


camera = bpy.data.objects.new(f"Game view / one cell is {size}px", bpy.data.cameras.new("Orthographic grid"))
scene.collection.objects.link(camera)
camera.location = (0, 0, 500)
camera.data.type, camera.data.ortho_scale = "ORTHO", size * 3
camera.data.clip_end = 1500
scene.camera = camera
area_light("Amber rail", (-145, 95, 240), (1, .52, .21), 350_000, 160)
area_light("Cool rail", (153, -58, 190), (.24, .72, 1), 330_000, 125)
scene.timeline_markers.new("Magnetic release", frame=1)
scene.timeline_markers.new("Inspect cut surfaces", frame=6)
scene.timeline_markers.new("Release tail", frame=data["frames"])
scene.frame_set(6)
scene.render.filepath = "//fracture-"
bpy.context.preferences.filepaths.save_version = 0
bpy.ops.wm.save_as_mainfile(filepath=str(destination))

for frame in range(1, data["frames"] + 1):
    scene.frame_set(frame)
    scene.render.filepath = str(manifest.parent / f"frame-{frame}.png")
    bpy.ops.render.render(write_still=True)
