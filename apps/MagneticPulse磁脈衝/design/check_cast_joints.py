"""Audit overlapping painted pixels where the corrected rig joins, then package editor art."""

import json
import math
import sys
from pathlib import Path

from PIL import Image

manifest = json.loads(Path(sys.argv[1]).read_text(encoding="utf-8"))
source = Path(manifest["project"]) / "static" / "assets" / "pulse"
destination = Path(manifest["output"]) / "images"
destination.mkdir(parents=True, exist_ok=True)


def alpha_at(image, layer, center, radius):
    """Output subregion in game rig units using the same affine basis as Pixi."""
    sx, sy = layer["width"] / image.width, layer["height"] / image.height
    angle, skew = layer["angle"], layer["skew"]
    a, b = math.cos(angle) * sx, -math.sin(angle - skew) * sy
    c, d = math.sin(angle) * sx, math.cos(angle - skew) * sy
    ox = layer["x"] - a * image.width * layer["anchor"]["x"] - b * image.height * layer["anchor"]["y"]
    oy = layer["y"] - c * image.width * layer["anchor"]["x"] - d * image.height * layer["anchor"]["y"]
    dx, dy = center["x"] - radius - ox, center["y"] - radius - oy
    det = a * d - b * c
    inverse = (d / det, -b / det, (d * dx - b * dy) / det,
               -c / det, a / det, (a * dy - c * dx) / det)
    return image.transform((radius * 2, radius * 2), Image.Transform.AFFINE,
                           inverse, Image.Resampling.BILINEAR)


def coverage(rig, textures, joint, inner, outer, radius):
    layers = {layer["name"]: layer for layer in rig["layers"]}
    inside = alpha_at(textures[inner], layers[inner], rig[joint], radius)
    outside = alpha_at(textures[outer], layers[outer], rig[joint], radius)
    count, area = 0, 0
    for y in range(2 * radius):
        for x in range(2 * radius):
            if (x - radius + .5) ** 2 + (y - radius + .5) ** 2 <= radius ** 2:
                area += 1
                if inside.getpixel((x, y)) >= 128 and outside.getpixel((x, y)) >= 128:
                    count += 1
    return count / area


for character in manifest["characters"]:
    role = character["role"]
    textures = {}
    for layer, filename in character["files"].items():
        with Image.open(source / (filename + ".webp")) as image:
            rgba = image.convert("RGBA")
            textures[layer] = rgba.getchannel("A")
            rgba.save(destination / (filename + ".png"), optimize=True)

    for joint, a, b, radius, minimum in (
        ("shoulder", "body", "sleeve", 14, .68),
        ("elbow", "sleeve", "gauntlet", 10, .58),
    ):
        frames = character["frames"] + character.get("alternate", [])
        quality, worst = min(
            (coverage(frame["rig"], textures, joint, a, b, radius), frame["time"])
            for frame in frames
        )
        assert quality >= minimum, f"{role} {joint} at {worst:.3f}s: overlap {quality:.1%}"
        print(f"{role} {joint}: minimum {quality:.1%} over {len(frames)} frames")
