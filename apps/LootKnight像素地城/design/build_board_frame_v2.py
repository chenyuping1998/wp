"""Draw the Loot Knight board housing at its 1:1 art resolution."""

import json
from pathlib import Path

from PIL import Image, ImageDraw

APP = Path(__file__).resolve().parents[1]
PALETTE = json.loads((APP / 'design/palette_master.json').read_text(encoding='utf-8'))['colors']
INK, SEAM, DARK, SHADE, STONE, BEVEL, CHIP, RAIL_DARK, _, RAIL_LIGHT = PALETTE[:10]
STEEL = PALETTE[10]
RUBY, RUBY_LIGHT, RIVET = PALETTE[20], PALETTE[22], PALETTE[29]

image = Image.new('RGBA', (350, 238))
draw = ImageDraw.Draw(image)


def stone(box, face=STONE):
    x, y, r, b = box
    draw.rectangle(box, fill=face)
    draw.line([(x, b), (x, y), (r, y)], fill=BEVEL)
    draw.line([(x + 1, b), (r, b), (r, y + 1)], fill=DARK)


def rail_stones():
    # Top and bottom share their joints; the vertical rails share a separate course.
    widths = [27, 35, 32, 38, 33, 33, 38, 32, 35, 27]
    x = 10
    for i, width in enumerate(widths):
        for y in (2, 224):
            draw.rectangle((x, y, x + width - 1, y + 11), fill=SEAM)
            stone((x, y + 1, x + width - 2, y + 10), STONE if i in (1, 3, 6, 8) else SHADE)
        if i in (1, 3, 6, 8):
            draw.line([(x + 7, 6), (x + 8, 7), (x + 10, 7)], fill=SHADE)
            draw.line([(x + 7, 228), (x + 8, 229), (x + 10, 229)], fill=SHADE)
        x += width

    y = 11
    for i, height in enumerate((27, 35, 32, 28, 35, 34, 24)):
        for x in (2, 335):
            draw.rectangle((x, y, x + 12, y + height - 1), fill=SEAM)
            stone((x + 1, y, x + 10, y + height - 2), STONE if i in (0, 2, 4) else SHADE)
            if i in (0, 2, 4):
                draw.line([(x + 4, y + 12), (x + 5, y + 13), (x + 5, y + 14)], fill=DARK)
        y += height


def capital(x, y, flip_x, flip_y):
    def position(pt):
        a, b = pt
        return x + (23 - a if flip_x else a), y + (23 - b if flip_y else b)

    silhouette = [(3, 0), (20, 0), (20, 2), (23, 2), (23, 13), (14, 13),
                  (14, 23), (2, 23), (2, 20), (0, 20), (0, 3), (3, 3)]
    shape = Image.new('1', image.size)
    ImageDraw.Draw(shape).polygon([position(p) for p in silhouette], fill=1)
    # Relight after placing mirrored corners: left and upper edges always catch the light.
    for py in range(y, y + 24):
        for px in range(x, x + 24):
            if not shape.getpixel((px, py)):
                continue
            def inside(a, b):
                return 0 <= a < 350 and 0 <= b < 238 and shape.getpixel((a, b))

            if any(not inside(px + dx, py + dy) for dx, dy in ((-1, 0), (0, -1), (1, 0), (0, 1))):
                color = INK
            elif not inside(px - 2, py) or not inside(px, py - 2):
                color = BEVEL
            elif not inside(px + 2, py) or not inside(px, py + 2):
                color = DARK
            else:
                color = STONE
            draw.point((px, py), fill=color)

    spiral = [(18, 4), (6, 4), (6, 18), (10, 18), (10, 8), (14, 8), (14, 10)]
    line = [position(p) for p in spiral]
    draw.line([(a, b + 1) for a, b in line], fill=BEVEL)
    draw.line(line, fill=DARK)
    gem = [position((a, b)) for a in range(9, 12) for b in range(8, 11)]
    draw.point(gem, fill=RUBY)
    draw.point((min(a for a, _ in gem), min(b for _, b in gem)), fill=RUBY_LIGHT)


def keystone(y, bottom=False):
    draw.polygon([(157, y + 1), (161, y), (188, y), (192, y + 1),
                  (189, y + 13), (160, y + 13)], fill=INK)
    draw.polygon([(159, y + 2), (163, y + 1), (186, y + 1), (190, y + 2),
                  (188, y + 12), (161, y + 12)], fill=SHADE)
    draw.line([(160, y + 4), (161, y + 2), (186, y + 2)], fill=BEVEL)
    sy = y + (5 if bottom else 3)
    points = [(171, sy), (177, sy), (177, sy + 4), (174, sy + 7), (171, sy + 4)]
    draw.polygon(points, fill=DARK, outline=BEVEL)
    draw.line([(174, sy + 2), (174, sy + 5)], fill=STONE)


draw.rectangle((2, 2, 347, 235), outline=INK, width=12)
rail_stones()
keystone(0)
keystone(224, bottom=True)

# The rail borders the aperture on four sides without entering it.
draw.rectangle((13, 12, 336, 225), outline=RAIL_DARK, width=2)
draw.line([(14, 12), (335, 12)], fill=STEEL)
draw.line([(14, 224), (335, 224)], fill=RAIL_LIGHT)
draw.line([(13, 13), (13, 224)], fill=RAIL_LIGHT)
draw.line([(335, 13), (335, 224)], fill=RAIL_LIGHT)
for x in range(28, 325, 32):
    for y in (12, 224):
        draw.rectangle((x, y, x + 1, y + 1), fill=RAIL_DARK)
        draw.point((x, y), fill=RIVET)
for y in range(33, 210, 32):
    for x in (13, 335):
        draw.rectangle((x, y, x + 1, y + 1), fill=RAIL_DARK)
        draw.point((x, y), fill=RIVET)

for x, fx in ((0, False), (326, True)):
    for y, fy in ((0, False), (214, True)):
        capital(x, y, fx, fy)

# The two-pixel inward cast shadow is the aperture's sole nonzero alpha.
draw.rectangle((15, 14, 334, 223), fill=(0, 0, 0, 0))
shadow = (*bytes.fromhex(INK[1:]), 128)
draw.rectangle((15, 14, 334, 15), fill=shadow)
draw.rectangle((15, 16, 16, 223), fill=shadow)
image.save(APP / 'static/assets/sprites/lootKnight/hud/board_frame_v2.png')
