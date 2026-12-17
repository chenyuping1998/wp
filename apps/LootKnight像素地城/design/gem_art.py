"""Restore the approved native-grid gems and animate those exact facet shapes."""

from pathlib import Path
from PIL import Image, ImageDraw

GEMS = ('L1', 'L2', 'L3', 'L4')
SOURCE = Path(__file__).resolve().parent / 'source/loot-knight/production/gems'
# Original top-face colour, body, soft rim, and the lit bevel's endpoints.
TOP_FACES = {
    'L2': ('a3b7c9', '637796', 'a3b7c9', (15, 7), (10, 16)),
    'L3': ('d4c4a9', '7da17f', 'd4c4a9', (17, 8), (11, 16)),
    'L4': ('d4c4a9', 'a469a4', 'd4c4a9', (14, 11), (10, 16)),
}
REFLECTIONS = {
    'L1': ((10, 15), (19, 8), '#ffce73'),
    'L2': ((10, 15), (15, 8), '#e7d8bc'),
    'L3': ((12, 15), (17, 8), '#fff0d2'),
    'L4': ((11, 16), (15, 11), '#fff0d2'),
}
ACT_LIFT = (0, 2, 0, -4, -8, -11, -12, -12, -8, -4, 1, 2, 0)
ACT_DRIFT = {'L1': 0, 'L2': -4, 'L3': -2, 'L4': 4}


def gem(code):
    with Image.open(SOURCE / f'{code}.png') as image:
        result = image.convert('RGBA')
    if code not in TOP_FACES:
        return result

    original, body, rim, start, end = TOP_FACES[code]
    old_facet = {bytes.fromhex(original), bytes.fromhex('fff0d2')}
    bevel = Image.new('L', result.size)
    draw = ImageDraw.Draw(bevel)
    draw.line([start, end], fill=1, width=4)
    dx, dy = end[0] - start[0], end[1] - start[1]
    draw.line([(start[0] + round(dx * .15), start[1] + round(dy * .15)),
               (start[0] + round(dx * .65), start[1] + round(dy * .65))], fill=2, width=2)
    top = result.getbbox()[1]
    for y in range(top, 19):
        for x in range(result.width):
            px = result.getpixel((x, y))
            if not px[3] or bytes(px[:3]) not in old_facet:
                continue
            shade = (body, rim, 'fff0d2')[bevel.getpixel((x, y))]
            result.putpixel((x, y), (*bytes.fromhex('151321' if y == top else shade), 255))
    return result


def gleam(code, image, step):
    """A two-pixel reflection travels across the original lit facet."""
    (x0, y0), (x1, y1), light = REFLECTIONS[code]
    x = round(x0 + (x1 - x0) * step)
    y = round(y0 + (y1 - y0) * step)
    for px, py in ((x, y), (x + 1, y)):
        r, g, b, alpha = image.getpixel((px, py))
        if alpha and max(r, g, b) >= 125:
            image.putpixel((px, py), (*bytes.fromhex(light[1:]), 255))


def frames(code):
    still = gem(code)
    for kind, lifts in (('a', (0, *ACT_LIFT)), ('i', (0,) * 11)):
        for index, lift in enumerate(lifts):
            if not index and kind == 'i':
                continue
            image = still.copy()
            if 1 < index < len(lifts) - 1:
                gleam(code, image, (index - 1) / (len(lifts) - 2))
            canvas = Image.new('RGBA', (70, 70))
            drift = round(ACT_DRIFT[code] * max(0, -lift) / 12)
            canvas.paste(image, (14 + drift, 14 + lift))
            yield f'{kind}{index:02d}', canvas
