"""Intake generated Brick Hogs in-betweens while keeping source cels intact."""

import argparse
import json
import os
from pathlib import Path

import numpy as np
from PIL import Image, ImageChops

import pig_common as mc


INBETWEEN = Path(os.environ.get("PIGS_SRC") or mc.SRC) / "inbetween"


def panel_boxes(size, cols, rows):
    width, height = size
    return [
        (round(x * width / cols), round(y * height / rows),
         round((x + 1) * width / cols), round((y + 1) * height / rows))
        for y in range(rows)
        for x in range(cols)
    ]


def drawing_box(alpha, index):
    bounds = alpha.getbbox()
    if bounds is None or min(bounds[2] - bounds[0], bounds[3] - bounds[1]) < 6:
        raise ValueError(f"panel {index + 1} is empty")
    if min(bounds[0], bounds[1], alpha.width - bounds[2], alpha.height - bounds[3]) <= 0:
        raise ValueError(f"drawing reaches the edge of panel {index + 1}")
    return bounds


def background_alpha(panel, color):
    pixels = np.asarray(panel.convert("RGB"), dtype=np.int16)
    red, green, blue = pixels.transpose(2, 0, 1)
    if color == (0, 255, 0):
        key = green - np.maximum(red, blue) > 60
    else:
        key = (red > 180) & (blue > 180) & (np.minimum(red, blue) - green > 120)
    return Image.fromarray(np.where(key, 0, 255).astype(np.uint8))


def trim_white_matte(sheet, background):
    """Trim a white edge only when a clean chroma-key border follows it."""
    rgb = np.asarray(sheet.convert("RGB"), dtype=np.int16)
    white = (rgb.min(axis=2) >= 235) & (np.ptp(rgb, axis=2) <= 20)
    keyed = np.asarray(background_alpha(sheet, background)) == 0

    def edge_bounds(white_share, key_share):
        size = len(white_share)
        key_lines = np.flatnonzero(key_share >= 0.985)
        if not len(key_lines):
            return 0, size
        first, last = key_lines[0], key_lines[-1] + 1
        empty_share = white_share + key_share
        trim_start = white_share[0] >= 0.995 and first < size / 3 and np.all(empty_share[:max(0, first - 2)] >= 0.985)
        trim_end = white_share[-1] >= 0.995 and size - last < size / 3 and np.all(empty_share[last + 2:] >= 0.985)
        return first if trim_start else 0, last if trim_end else size

    top, bottom = edge_bounds(white.mean(axis=1), keyed.mean(axis=1))
    left, right = edge_bounds(white[top:bottom].mean(axis=0), keyed[top:bottom].mean(axis=0))
    return sheet.crop((left, top, right, bottom))


def anchor(alpha, index):
    left, top, right, bottom = drawing_box(alpha, index)
    return np.array([(left + right) / 2, bottom]), bottom - top


def new_panels(meta, panel_count):
    if meta["mode"] == "pair":
        last = meta["count"] + 1
        return [0, last], range(1, last)
    if meta["mode"] == "all":
        return ([i for i, key in enumerate(meta["seq"]) if key],
                [i for i, key in enumerate(meta["seq"]) if not key])
    return [0], range(1, panel_count)


# Regions enclose the visible eyelid in the locked blink input, in image pixels.
BLINK_REGIONS = {
    "P1-blink": (288, 204, 402, 252),
    "P2-blink": (304, 216, 432, 296),
    "P3-blink": (300, 180, 396, 240),
}


def blink_cel(source, cel, index, region, background, art_pixel):
    target, target_height = anchor(background_alpha(source, background), index)
    drawn, drawn_height = anchor(cel.getchannel("A"), index)
    scale = target_height / drawn_height
    offset_x, offset_y = target - drawn * scale
    align = cel.convert("RGB").transform(
        source.size, Image.Transform.AFFINE,
        (1 / scale, 0, -offset_x / scale, 0, 1 / scale, -offset_y / scale),
        Image.Resampling.NEAREST, fillcolor=background,
    )
    left, top, right, bottom = region
    margin = 3 * art_pixel
    context = (left - margin, top - margin, right + margin, bottom + margin)
    source_pixels = np.asarray(source.crop(context), dtype=np.int16)
    unchanged = np.ones(source_pixels.shape[:2], dtype=bool)
    unchanged[margin:-margin, margin:-margin] = False
    offsets = range(-margin, margin + 1)
    best = None
    for dy in offsets:
        for dx in offsets:
            area = tuple(value + (dx if j % 2 == 0 else dy) for j, value in enumerate(context))
            sample = np.asarray(align.crop(area), dtype=np.int16)
            error = np.abs(source_pixels[unchanged] - sample[unchanged]).mean()
            if best is None or error < best[0]:
                best = (error, dx, dy)
    _, dx, dy = best
    eye = align.crop((left + dx, top + dy, right + dx, bottom + dy))
    eye = eye.resize((eye.width // art_pixel, eye.height // art_pixel), Image.Resampling.NEAREST)
    return eye.resize((right - left, bottom - top), Image.Resampling.NEAREST)

def receive(name):
    meta = json.loads((INBETWEEN / f"{name}.json").read_text(encoding="utf-8"))
    cols, rows = meta["cols"], meta["rows"]
    with Image.open(INBETWEEN / f"{name}-input.png") as source:
        original = source.convert("RGB")
    with Image.open(INBETWEEN / f"{name}-raw.png") as output:
        redrawn = output.convert("RGBA")

    boxes = panel_boxes(original.size, cols, rows)
    background = original.getpixel((0, 0))
    if background not in ((0, 255, 0), (255, 0, 255)):
        raise ValueError(f"unsupported source background {background}")
    locked, fresh = new_panels(meta, len(boxes))

    redrawn = trim_white_matte(redrawn, background)
    redrawn.putalpha(background_alpha(redrawn, background))
    art = [redrawn.crop(box) for box in panel_boxes(redrawn.size, cols, rows)]
    if name in BLINK_REGIONS:
        recovered = original.copy()
        region = BLINK_REGIONS[name]
        for i in fresh:
            source_cell = original.crop(boxes[i])
            patch = blink_cel(source_cell, art[i], i, region, background, meta["z"])
            recovered.paste(patch, (boxes[i][0] + region[0], boxes[i][1] + region[1]))
        difference = ImageChops.difference(original, recovered)
        for i, box in enumerate(boxes):
            panel = difference.crop(box)
            if i in fresh:
                panel.paste((0, 0, 0), region)
            if panel.getbbox():
                raise ValueError(f"blink changed pixels outside the eye in panel {i + 1}")
        recovered.save(INBETWEEN / f"{name}-a.png")
        print(f"{name}: eye regions only, original drawing unchanged elsewhere")
        return

    transforms = {}
    for i in locked:
        src_point, src_height = anchor(background_alpha(original.crop(boxes[i]), background), i)
        out_point, out_height = anchor(art[i].getchannel("A"), i)
        factor = src_height / out_height
        transforms[i] = factor, src_point - out_point * factor

    recovered = original.copy()
    for i in fresh:
        before = max((key for key in locked if key < i), default=locked[0])
        after = min((key for key in locked if key > i), default=len(boxes))
        ratio = (i - before) / (after - before)
        scale_a, offset_a = transforms[before]
        scale_b, offset_b = transforms[after if after < len(boxes) else locked[0]]
        scale = (1 - ratio) * scale_a + ratio * scale_b
        offset = (1 - ratio) * offset_a + ratio * offset_b
        left, top, right, bottom = drawing_box(art[i].getchannel("A"), i)
        cel = art[i].crop((left, top, right, bottom))
        cel = cel.resize((round(cel.width * scale), round(cel.height * scale)), Image.Resampling.NEAREST)
        x, y = np.rint(offset + np.array([left, top]) * scale).astype(int)
        x0, y0, x1, y1 = boxes[i]
        if x < 0 or y < 0 or x + cel.width > x1 - x0 or y + cel.height > y1 - y0:
            raise ValueError(f"aligned drawing does not fit panel {i + 1}")
        panel = Image.new("RGB", (x1 - x0, y1 - y0), background)
        panel.paste(cel, (x, y), cel)
        recovered.paste(panel, (x0, y0))

    unchanged = set(range(len(boxes))) - set(fresh)
    for i in unchanged:
        if ImageChops.difference(original.crop(boxes[i]), recovered.crop(boxes[i])).getbbox():
            raise ValueError(f"locked panel {i + 1} was modified")
    recovered.save(INBETWEEN / f"{name}-a.png")
    print(f"{name}: {len(fresh)} new, {len(unchanged)} unchanged")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("names", nargs="+")
    args = parser.parse_args()
    failures = 0
    for name in args.names:
        try:
            receive(name)
        except (OSError, ValueError) as exc:
            print(f"{name}: {exc}")
            failures += 1
    return bool(failures)


if __name__ == "__main__":
    raise SystemExit(main())

