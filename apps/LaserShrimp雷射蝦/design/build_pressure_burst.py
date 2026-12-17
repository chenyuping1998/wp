"""Build the editable Blender scene and render the in-game pressure burst atlas."""

from array import array
from math import cos, sin, tau
from pathlib import Path
from random import Random
from sys import argv
from tempfile import TemporaryDirectory

import bpy


HERE = Path(__file__).resolve().parent
SOURCE = HERE / "source" / "motion"
SIZE = 208


def light(name, color):
    material = bpy.data.materials.new(name)
    material.use_nodes = True
    nodes = material.node_tree.nodes
    nodes.clear()
    output = nodes.new("ShaderNodeOutputMaterial")
    glow = nodes.new("ShaderNodeEmission")
    glow.inputs["Color"].default_value = (*color, 1)
    glow.inputs["Strength"].default_value = 1.65
    fade = nodes.new("ShaderNodeMixShader")
    links = material.node_tree.links
    links.new(nodes.new("ShaderNodeBsdfTransparent").outputs[0], fade.inputs[1])
    links.new(glow.outputs[0], fade.inputs[2])
    links.new(fade.outputs[0], output.inputs["Surface"])
    return material, fade.inputs[0]


def mesh(name, points, faces, material):
    data = bpy.data.meshes.new(name)
    data.from_pydata(points, [], faces)
    data.update()
    obj = bpy.data.objects.new(name, data)
    bpy.context.collection.objects.link(obj)
    obj.data.materials.append(material)
    return obj


def arc(name, angle, span, depth, thickness, material):
    points = []
    segments = 28
    for i in range(segments + 1):
        t = i / segments
        theta = angle + t * span
        width = thickness * (.24 + .76 * sin(tau * t / 2))
        for r in (1 - width, 1 + width):
            points.append((r * cos(theta), r * sin(theta), depth))
    return mesh(name, points, [(i, i + 1, i + 3, i + 2) for i in range(0, segments * 2, 2)], material)


def keys(target, attribute, values):
    for frame, value in values:
        setattr(target, attribute, value)
        target.keyframe_insert(attribute, frame=frame)


def scale_object(obj, values):
    keys(obj, "scale", [(frame, (size, size, size)) for frame, size in values])


def setup(fps, count, ortho):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    SOURCE.mkdir(parents=True, exist_ok=True)
    scene.render.engine = "BLENDER_EEVEE"
    scene.render.resolution_x = scene.render.resolution_y = SIZE
    scene.render.resolution_percentage = 100
    scene.render.fps = fps
    scene.render.film_transparent = True
    scene.render.image_settings.file_format = "PNG"
    scene.render.image_settings.color_mode = "RGBA"
    scene.view_settings.view_transform = "Standard"
    scene.frame_start = 1
    scene.frame_end = count
    camera = bpy.data.objects.new("Orthographic sprite camera", bpy.data.cameras.new("Sprite camera"))
    bpy.context.collection.objects.link(camera)
    scene.camera = camera
    camera.location.z = 8
    camera.data.type = "ORTHO"
    camera.data.ortho_scale = ortho
    return scene


def save_scene(scene, name):
    scene.frame_set(1)
    scene.render.filepath = f"//{name}-"
    bpy.context.preferences.filepaths.save_version = 0
    bpy.ops.wm.save_as_mainfile(filepath=str(SOURCE / f"{name}.blend"))
    return scene


def build():
    scene = setup(24, 12, 4.35)

    halo, alpha = light("Sea glass halo", (.025, .55, .97))
    keys(alpha, "default_value", [(1, .48), (3, .8), (7, .32), (12, 0)])
    crest, alpha = light("White-cyan pressure rim", (.27, .91, 1.0))
    keys(alpha, "default_value", [(1, .95), (4, .83), (8, .31), (12, .04)])
    spark, alpha = light("Brass sparks", (1, .48, .087))
    keys(alpha, "default_value", [(1, .8), (3, .9), (8, .61), (12, .04)])
    star, alpha = light("Contact flash", (.71, 1, .96))
    keys(alpha, "default_value", [(1, 1), (3, .86), (6, 0), (12, 0)])

    for i, angle in enumerate((.09, 1.62, 3.04, 4.82)):
        rim = arc(f"Pressure rim {i + 1}", angle, 1.18, .09, .014, crest)
        scale_object(rim, [(1, .24), (4, 1.01), (8, 1.55), (12, 1.88)])
        band = arc(f"Halo band {i + 1}", angle - .08, 1.39, .015, .034, halo)
        scale_object(band, [(1, .25), (4, 1.04), (8, 1.58), (12, 1.96)])
    rays = [
        ((.34 if i % 4 == 0 else .21) if i % 2 == 0 else .048, i * tau / 16)
        for i in range(16)
    ]
    flash = mesh("Contact star", [(r * cos(a), r * sin(a), .2) for r, a in rays], [tuple(range(16))], star)
    scale_object(flash, [(1, 1.25), (2, 1.65), (6, .2), (12, .01)])
    rng = Random(71)
    shape = [(-.09, 0, 0), (.12, -.021, 0), (.21, 0, 0), (.1, .022, 0)]
    for i in range(16):
        angle = i * tau / 16 + rng.uniform(-.12, .12)
        distance = rng.uniform(1.15, 1.87)
        shard = mesh(f"Pressure shard {i + 1:02d}", shape, [(0, 1, 2, 3)], spark if i % 3 == 0 else crest)
        shard.rotation_euler.z = angle
        keys(shard, "location", [
            (1, (.13 * cos(angle), .13 * sin(angle), .16)),
            (5, (.77 * distance * cos(angle), .77 * distance * sin(angle), .16)),
            (12, (distance * cos(angle), distance * sin(angle) - .22, .16)),
        ])
        scale_object(shard, [(1, .62), (4, rng.uniform(.65, 1.25)), (12, .13)])

    return save_scene(scene, "pressure-burst")


def build_wild():
    scene = setup(30, 18, 5)
    halo, alpha = light("Copper pressure wake", (.99, .18, .028))
    keys(alpha, "default_value", [(1, .15), (3, .94), (8, .68), (18, 0)])
    gold, alpha = light("Golden fracture rim", (1, .58, .10))
    keys(alpha, "default_value", [(1, .32), (4, 1), (10, .73), (18, 0)])
    edge, alpha = light("Ivory crest", (1, .91, .48))
    keys(alpha, "default_value", [(1, 1), (5, .97), (11, .36), (18, 0)])
    teal, alpha = light("Ion trails", (.08, .96, .89))
    keys(alpha, "default_value", [(1, .16), (6, .94), (13, .45), (18, 0)])

    for i in range(6):
        angle = i * tau / 6 + .1
        for layer, material, width, span, depth in (
            ("outer", halo, .055, .93, .02), ("fracture", gold, .025, .77, .045), ("crest", edge, .009, .58, .07)
        ):
            ring = arc(f"Wild {layer} {i + 1:02d}", angle, span, depth, width, material)
            scale_object(ring, [(1, .29), (3, .73), (6, 1.42), (11, 1.93), (18, 2.22)])
            keys(ring, "rotation_euler", [(1, (0, 0, -.16)), (6, (0, 0, .05)), (18, (0, 0, .41))])
        wave = arc(f"Trailing ion sweep {i + 1:02d}", angle + .2, .39, .12, .026, teal)
        scale_object(wave, [(1, .12), (4, .5), (9, 1.45), (18, 2.16)])
        keys(wave, "rotation_euler", [(1, (0, 0, .2)), (18, (0, 0, -.59))])

    points = []
    for i in range(16):
        angle = i * tau / 16
        radius = (.88 if i % 4 == 0 else .49) if i % 2 == 0 else .102
        points.append((cos(angle) * radius, sin(angle) * radius, .24))
    flash = mesh("Wild contact star", points, [tuple(range(16))], edge)
    scale_object(flash, [(1, .55), (2, 1.07), (5, .19), (9, 0)])

    rng = Random(410)
    for i in range(21):
        angle = i * tau / 21 + rng.uniform(-.13, .14)
        speed = rng.uniform(1.43, 2.28)
        shard = mesh(f"Wild foil shard {i + 1:02d}", [
            (-.17, 0, 0), (.02, -.044, 0), (.24, 0, 0), (.025, .049, 0),
        ], [(0, 1, 2, 3)], teal if i % 6 == 0 else gold if i % 3 else edge)
        keys(shard, "location", [
            (1, (.23 * cos(angle), .23 * sin(angle), .16)),
            (5, (.63 * speed * cos(angle), .63 * speed * sin(angle), .16)),
            (10, (.84 * speed * cos(angle), .84 * speed * sin(angle) - .12, .16)),
            (18, (speed * cos(angle), .95 * speed * sin(angle) - .45, .16)),
        ])
        keys(shard, "rotation_euler", [(1, (0, 0, angle)), (18, (0, 0, angle + rng.uniform(-1.2, 1.2)))])
        scale_object(shard, [(1, .54), (4, rng.uniform(.85, 1.52)), (10, .61), (18, .08)])
    return save_scene(scene, "wild-overload")


def render_sheet(scene, name, cols, rows):
    width, height = SIZE * cols, SIZE * rows
    pixels = array("f", [0]) * (width * height * 4)
    with TemporaryDirectory(prefix=f"{name}-frames-", dir=SOURCE) as temp:
        for index in range(cols * rows):
            scene.frame_set(index + 1)
            target = Path(temp) / f"{index:02d}.png"
            scene.render.filepath = str(target)
            bpy.ops.render.render(write_still=True)
            tile = bpy.data.images.load(str(target))
            data = array("f", [0]) * (SIZE * SIZE * 4)
            tile.pixels.foreach_get(data)
            row, col = divmod(index, cols)
            for y in range(SIZE):
                offset = ((rows - row - 1) * SIZE + y) * width * 4 + col * SIZE * 4
                pixels[offset:offset + SIZE * 4] = data[y * SIZE * 4:(y + 1) * SIZE * 4]
            bpy.data.images.remove(tile)
    sheet = bpy.data.images.new(name, width, height, alpha=True)
    sheet.pixels.foreach_set(pixels)
    sheet.filepath_raw = str(SOURCE / f"{name}-atlas.png")
    sheet.file_format = "PNG"
    sheet.save()


if __name__ == "__main__":
    wild = "--wild-burst" in argv
    factory = build_wild if wild else build
    scene = bpy.context.scene if "--render-existing" in argv else factory()
    render_sheet(scene, "wild-overload" if wild else "pressure-burst", 6 if wild else 4, 3)
