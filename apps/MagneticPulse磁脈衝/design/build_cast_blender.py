"""Create the editable cast scene from the game's actual joint coordinates."""

import json
import math
import sys
from pathlib import Path

import bpy


manifest_file, *render_paths = sys.argv[sys.argv.index("--") + 1:]
manifest = json.loads(Path(manifest_file).read_text(encoding="utf-8"))
project = Path(manifest["project"])
output = Path(manifest["output"])
assets = project / "static" / "assets" / "pulse"
fps = manifest["fps"]
units = 0.01

bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene
scene.render.engine = "BLENDER_EEVEE"
scene.render.resolution_x = 820
scene.render.resolution_y = 560
scene.render.resolution_percentage = 100
scene.render.fps = fps
scene.view_settings.view_transform = "Standard"
scene.render.image_settings.file_format = "PNG"
scene.world = bpy.data.worlds.new("Studio")
scene.world.color = (0.045, 0.045, 0.045)


def image_material(label, path, dim=1.0):
    image = bpy.data.images.load(str(path), check_existing=True)
    image.pack()
    material = bpy.data.materials.new(label)
    material.use_nodes = True
    material.surface_render_method = "DITHERED"
    nodes = material.node_tree.nodes
    link = material.node_tree.links.new
    nodes.clear()
    texture = nodes.new("ShaderNodeTexImage")
    texture.image = image
    output_node = nodes.new("ShaderNodeOutputMaterial")
    emission = nodes.new("ShaderNodeEmission")
    emission.inputs["Strength"].default_value = dim
    transparent = nodes.new("ShaderNodeBsdfTransparent")
    mix = nodes.new("ShaderNodeMixShader")
    link(texture.outputs["Color"], emission.inputs["Color"])
    link(texture.outputs["Alpha"], mix.inputs[0])
    link(transparent.outputs[0], mix.inputs[1])
    link(emission.outputs[0], mix.inputs[2])
    link(mix.outputs[0], output_node.inputs[0])
    return material


def sprite_plane(label, width, height, anchor, material, collection):
    ax, ay = anchor["x"], anchor["y"]
    verts = [(width * (u - ax) * units, height * (ay - v) * units, 0)
             for u, v in ((0, 0), (1, 0), (1, 1), (0, 1))]
    mesh = bpy.data.meshes.new(label)
    mesh.from_pydata(verts, [], [(0, 3, 2, 1)])
    uv_layer = mesh.uv_layers.new(name="Artwork")
    uv = ((0, 1), (1, 1), (1, 0), (0, 0))
    for loop in mesh.loops:
        uv_layer.data[loop.index].uv = uv[loop.vertex_index]
    plane = bpy.data.objects.new(label, mesh)
    collection.objects.link(plane)
    mesh.materials.append(material)
    return plane


def energy_arc(label, collection, radius, start, extent, thickness):
    curve = bpy.data.curves.new(label, "CURVE")
    curve.dimensions = "3D"
    curve.resolution_u = 10
    curve.bevel_depth = thickness
    curve.bevel_resolution = 3
    path = curve.splines.new("POLY")
    path.points.add(31)
    for index, p in enumerate(path.points):
        angle = start + index / 31 * extent
        p.co = (math.cos(angle) * radius, math.sin(angle) * radius, 0, 1)
    obj = bpy.data.objects.new(label, curve)
    collection.objects.link(obj)
    material = bpy.data.materials.new(label)
    material.use_nodes = True
    nodes = material.node_tree.nodes
    default_surface = nodes.get("Principled BSDF")
    nodes.remove(default_surface)
    emitter = nodes.new("ShaderNodeEmission")
    material.node_tree.links.new(emitter.outputs[0], nodes["Material Output"].inputs[0])
    curve.materials.append(material)
    return obj, emitter


def set_linear_keys(id_block):
    animation = id_block.animation_data
    if not animation or not animation.action:
        return
    action = animation.action
    for layer in action.layers:
        for strip in layer.strips:
            for channel in strip.channelbags:
                for fcurve in channel.fcurves:
                    for keyframe in fcurve.keyframe_points:
                        keyframe.interpolation = "LINEAR"


peaks = []
for character, center in zip(manifest["characters"], (-1.72, 1.79)):
    role = character["role"]
    frames = character["frames"]
    collection = bpy.data.collections.new(role.title())
    scene.collection.children.link(collection)
    deck = "reactor-deck" if role == "operator" else "coolant-deck"
    background = sprite_plane(
        role + " / deck", 349, 493, {"x": .5, "y": .5},
        image_material(role + " deck", assets / (deck + ".webp"), .48), collection)
    background.location = (center, 2.23, -.15)
    parts = {}
    for layer in frames[0]["rig"]["layers"]:
        name = layer["name"]
        path = output / "images" / (character["files"][name] + ".png")
        sprite = sprite_plane(role + " / " + name, layer["width"], layer["height"],
                              layer["anchor"], image_material(role + " " + name, path), collection)
        sprite.rotation_mode = "XYZ"
        shear = None
        if name == "body":
            sprite.shape_key_add(name="Base")
            shear = sprite.shape_key_add(name="Torso shear")
            shear.slider_min, shear.slider_max = -1, 1
            for original, point in zip(sprite.data.vertices, shear.data):
                point.co.x += original.co.y
        parts[name] = (sprite, shear, layer["height"])
    outer, outer_light = energy_arc(role + " / coil arc", collection, .19, -.4, 4.8, .014)
    inner, inner_light = energy_arc(role + " / discharge ring", collection, .18, 0, math.tau, .010)

    last_phase = None
    measured = []
    for entry in frames:
        frame = 1 + entry["time"] * fps
        phase = entry["phase"]
        if role == "operator" and phase != last_phase:
            scene.timeline_markers.new(phase, frame=round(frame))
        last_phase = phase
        rig = entry["rig"]
        for z, layer in enumerate(rig["layers"], 1):
            obj, shear, height = parts[layer["name"]]
            obj.location = (center + layer["x"] * units, -layer["y"] * units, z * .008)
            obj.rotation_euler.z = -layer["angle"]
            stretch = layer["height"] / height
            obj.scale.y = stretch * math.cos(layer["skew"])
            if shear is not None:
                shear.value = -math.sin(layer["skew"]) * stretch
                shear.keyframe_insert("value", frame=frame)
            obj.keyframe_insert("location", frame=frame)
            obj.keyframe_insert("rotation_euler", frame=frame)
            obj.keyframe_insert("scale", frame=frame)

        tint = (1.0, .32, .065, 1) if phase in {"charge", "warm", "sweepCharge", "sweep", "ready"} else (.085, .78, 1.0, 1)
        for obj, light, point, amount in (
            (outer, outer_light, rig["emitter"], entry["energy"]),
            (inner, inner_light, rig["muzzle"], entry["flash"]),
        ):
            obj.location = (center + point["x"] * units, -point["y"] * units, .055)
            obj.rotation_euler.z = entry["time"] * 3.4
            size = (.72 + .55 * amount) if amount > .065 else .001
            obj.scale = (size, size, size)
            obj.keyframe_insert("location", frame=frame)
            obj.keyframe_insert("rotation_euler", frame=frame)
            obj.keyframe_insert("scale", frame=frame)
            light.inputs["Color"].default_value = tint
            light.inputs["Strength"].default_value = 4 * amount
            light.inputs["Color"].keyframe_insert("default_value", frame=frame)
            light.inputs["Strength"].keyframe_insert("default_value", frame=frame)
        if role == "operator" and phase == "cold" and entry["flash"] >= .99:
            peaks.append(frame)
        if entry["flash"] >= .99 or entry is frames[0]:
            measured.append((frame, rig))

    for obj, _, _ in parts.values():
        set_linear_keys(obj)
        if obj.data.shape_keys:
            set_linear_keys(obj.data.shape_keys)
    for obj, light in ((outer, outer_light), (inner, inner_light)):
        set_linear_keys(obj)
        set_linear_keys(light.id_data)

    # Validate the evaluated Blender objects at the authored impacts.
    for frame, rig in measured:
        whole = math.floor(frame)
        scene.frame_set(whole, subframe=frame-whole)
        for layer in rig["layers"]:
            obj = parts[layer["name"]][0]
            evaluated = obj.evaluated_get(bpy.context.evaluated_depsgraph_get())
            for vertex, (u, v) in zip(evaluated.data.vertices, ((0, 0), (1, 0), (1, 1), (0, 1))):
                dx = (u - layer["anchor"]["x"]) * layer["width"]
                dy = (v - layer["anchor"]["y"]) * layer["height"]
                expected_x = center + (layer["x"] + math.cos(layer["angle"]) * dx
                                       - math.sin(layer["angle"] - layer["skew"]) * dy) * units
                expected_y = -(layer["y"] + math.sin(layer["angle"]) * dx
                               + math.cos(layer["angle"] - layer["skew"]) * dy) * units
                actual = evaluated.matrix_world @ vertex.co
                assert math.hypot(actual.x - expected_x, actual.y - expected_y) < .001
    print(role, len(frames), "animated poses and joint anchors verified in Blender")


camera = bpy.data.objects.new("Review camera", bpy.data.cameras.new("Review camera"))
scene.collection.objects.link(camera)
camera.location = (0.04, 2.23, 15)
camera.data.type = "ORTHO"
camera.data.ortho_scale = 7.37
scene.camera = camera
scene.frame_start = 1
scene.frame_end = math.ceil(1 + max(c["frames"][-1]["time"] for c in manifest["characters"]) * fps)
scene.frame_set(1)
scene["source"] = "Magnetic Pulse joint transforms with separate animated forearm and shoulder."
bpy.context.preferences.filepaths.save_version = 0
bpy.ops.wm.save_as_mainfile(filepath=str(output / "MagneticPulse-arm-motion.blend"))

for path, frame in zip(render_paths, (1, round(peaks[0]))):
    scene.frame_set(frame)
    scene.render.filepath = path
    bpy.ops.render.render(write_still=True)
