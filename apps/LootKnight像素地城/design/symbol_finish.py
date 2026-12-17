"""Palette and pixel finishes shared by the premium stills and motion artwork."""

import json
from pathlib import Path
from PIL import Image, ImageDraw

COLORS = tuple(bytes.fromhex(color[1:]) for color in
               json.loads(Path(__file__).with_name('palette_master.json').read_text())['colors'])

# Keep each material in one ramp, with its brightest values reserved for the lit edge.
PREMIUM_RAMPS = {
    'H1': {5: 4, 6: 9, 28: 13, 30: 10},
    'H2': {18: 9, 30: 10, 27: 13},
    'H3': {26: 13, 27: 14, 28: 14, 6: 29},
    'H4': {18: 9, 17: 8, 26: 22, 27: 22, 30: 10},
    'H5': {26: 12, 27: 13, 28: 14, 19: 11},
}

# Small, aligned highlights on the photographed face of each material.
FINISH = {
    'H1': [(31, [(18, 18), (18, 24)]), (10, [(20, 23), (20, 29)]),
           (14, [(13, 14), (16, 14)]), (31, [(20, 3), (21, 3)])],
    'H2': [(31, [(10, 17), (13, 14)]), (10, [(10, 34), (14, 36), (19, 35)]),
           (22, [(21, 9), (25, 5), (29, 5)])],
    'H3': [(14, [(14, 16), (16, 16), (17, 13)]), (31, [(24, 14), (26, 13)]),
           (30, [(15, 30), (20, 31), (23, 32)]), (14, [(32, 5), (35, 5)])],
    'H4': [(31, [(11, 23), (13, 20), (16, 18)]), (22, [(16, 24), (22, 24), (25, 23)]),
           (10, [(26, 36), (30, 34), (32, 31)])],
    'H5': [(14, [(9, 24), (12, 20), (15, 19)]), (31, [(11, 33), (15, 32)]),
           (31, [(20, 35), (23, 34)]), (14, [(28, 32), (33, 32)])],
}


def palette_finish(code, image):
    ramp = {COLORS[old]: COLORS[new] for old, new in PREMIUM_RAMPS.get(code, {}).items()}
    if not ramp:
        return image
    result = Image.new('RGBA', image.size)
    result.putdata([(*ramp.get(px[:3], px[:3]), px[3]) if px[3] else (0, 0, 0, 0)
                    for px in image.getdata()])
    return result


def premium_still(code, image):
    result = palette_finish(code, image)
    for color, path in FINISH[code]:
        stroke = Image.new('1', result.size)
        ImageDraw.Draw(stroke).line(path, fill=1)
        for y in range(result.height):
            for x in range(result.width):
                if stroke.getpixel((x, y)) and result.getpixel((x, y))[3] and result.getpixel((x, y))[:3] != COLORS[0]:
                    result.putpixel((x, y), (*COLORS[color], 255))
    return result
