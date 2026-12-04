"""Generate an Effekseer project and its original textures for the local watch trial."""
import math
import random
import sys
import xml.etree.ElementTree as ET
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

output = Path(sys.argv[1])
output.mkdir(parents=True, exist_ok=True)
texture = output / "Texture"
texture.mkdir(exist_ok=True)
rng = random.Random(17441)


def make_arc(filename, rgb, lobes):
    size = 256
    y, x = np.mgrid[:size, :size] / size * 2 - 1
    angle = np.arctan2(y, x)
    radius = np.hypot(x, y)
    line = np.exp(-((radius - .83 - .019 * np.sin(3 * angle + .6)) / .027) ** 2)
    aura = .3 * np.exp(-((radius - .82) / .095) ** 2)
    sections = np.zeros_like(x)
    for heading, span, intensity in lobes:
        distance = (angle - heading + math.pi) % math.tau - math.pi
        sections += intensity * np.exp(-(distance / span) ** 4)
    pixels = np.empty((size, size, 4), dtype=np.uint8)
    pixels[..., :3] = rgb
    pixels[..., 3] = np.clip((line + aura) * sections * 255, 0, 255)
    Image.fromarray(pixels).save(texture / filename)


make_arc("violet.png", (155, 61, 240), [(-2.7, .72, .8), (.75, .67, .76), (-.55, .42, .35)])
make_arc("amber.png", (250, 168, 43), [(-.45, .67, .78), (2.52, .62, .76)])

# Draw at 4× resolution so narrow folds and pointed tips survive the bake.
paper = Image.new("RGBA", (96, 96))
pen = ImageDraw.Draw(paper)
pen.polygon([(39, 5), (64, 19), (54, 65), (33, 91), (30, 51)], fill=(205, 122, 50, 255))
pen.polygon([(39, 5), (64, 19), (46, 45), (30, 51)], fill=(255, 236, 169, 255))
pen.polygon([(46, 45), (54, 65), (33, 91)], fill=(182, 105, 61, 255))
paper.resize((48, 48), Image.Resampling.LANCZOS).save(texture / "paper.png")
spark = Image.new("RGBA", (96, 96))
ImageDraw.Draw(spark).polygon([(48, 4), (56, 35), (89, 48), (58, 56), (48, 92),
                              (39, 58), (7, 48), (39, 39)], fill=(255, 231, 170, 255))
spark.resize((48, 48), Image.Resampling.LANCZOS).save(texture / "spark.png")

project = ET.Element("EffekseerProject")
root = ET.SubElement(project, "Root")
children = ET.SubElement(root, "Children")


def fields(parent, values):
    for tag, value in values.items():
        child = ET.SubElement(parent, tag)
        if isinstance(value, dict):
            fields(child, value)
        else:
            child.text = str(value)


def fixed(value):
    return {"Center": value, "Min": value, "Max": value}


def vector(x=0, y=0, z=0):
    return {axis: fixed(value) for axis, value in zip("XYZ", (x, y, z))}


def sprite(name, filename, life, delay, start, end, scale, turn, opacity, fade):
    node = ET.SubElement(children, "Node")
    fields(node, {
        "Name": name,
        "CommonValues": {
            "MaxGeneration": {"Value": 1}, "Life": fixed(life),
            "GenerationTimeOffset": fixed(delay),
        },
        "LocationValues": {"Type": 2, "Easing": {
            "Start": vector(*start), "End": vector(*end), "StartSpeed": 24, "EndSpeed": -23,
        }},
        "ScalingValues": {"Type": 4, "SingleEasing": {
            "Start": fixed(scale[0]), "End": fixed(scale[1]), "StartSpeed": 19, "EndSpeed": -20,
        }},
        "RotationValues": {"Type": 2, "Easing": {
            "Start": vector(z=turn[0]), "End": vector(z=turn[1]),
        }},
        "RendererCommonValues": {
            "ColorTexture": "Texture/" + filename, "AlphaBlend": 1,
            "ZTest": "False", "FadeOutType": 1, "FadeOut": {"Frame": fade},
        },
        "DrawingValues": {"Type": 2, "Sprite": {"Billboard": 1, "ColorAll_Fixed": {"A": opacity}}},
    })


sprite("Violet recoil", "violet.png", 24, 0, (0, 0), (0, 0), (4.1, 9.8), (13, -8), 238, 23)
sprite("Amber first impact", "amber.png", 15, 0, (0, 0), (0, 0), (3.4, 8.3), (-12, 1), 230, 14)
for index in range(16):
    angle = math.tau * index / 16 + rng.uniform(-.16, .16)
    x, y = math.cos(angle), math.sin(angle)
    radius = rng.uniform(3.1, 4.35)
    shape = "spark.png" if index % 4 == 0 else "paper.png"
    size = rng.uniform(.38, .66)
    tilt = rng.uniform(-160, 160)
    life = rng.randint(17, 25)
    sprite(f"Circus fleck {index + 1}", shape, life, index % 3,
           (x * 1.5, y * 1.5), (x * radius, y * radius - .52),
           (size, size * .48), (tilt, tilt + rng.uniform(-135, 145)), 230, 14)

fields(project, {"ToolVersion": "1.10", "Version": 3, "StartFrame": 0, "EndFrame": 28, "IsLoop": "False"})
ET.indent(project)
ET.ElementTree(project).write(output / "hypno-watch.efkproj", encoding="utf-8", xml_declaration=True)
