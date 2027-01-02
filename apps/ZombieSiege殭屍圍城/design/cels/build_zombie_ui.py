"""Zombie Siege's panels and buttons: supermarket shelving steel, screw heads and the zombie green of the bar, on an
art-pixel grid in the locked palette (design/palette_zombie.json). The bet bar itself is the glass one (bar v5).

Run:  python design/cels/build_zombie_ui.py   ->  static/assets/sprites/zombieSiege/ui/kit/
"""
import json
from pathlib import Path

from PIL import Image, ImageDraw

APP = Path(__file__).resolve().parents[2]
OUT = APP / 'static/assets/sprites/zombieSiege/ui/kit'
C = json.loads((APP / 'design/palette_zombie.json').read_text(encoding='utf-8'))
C = C.get('colors', C)
OUT.mkdir(parents=True, exist_ok=True)


def plate(w, h, fill, hi, lo, border=3, rim=('steel2', 'steel1', 'steel0'), step=2, screws=False, tape=None):
    im = Image.new('RGBA', (w, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.rectangle((0, 0, w - 1, h - 1), fill=C['ink0'])
    d.rectangle((1, 1, w - 2, h - 2), fill=C[rim[1]])
    d.line((1, 1, w - 2, 1), fill=C[rim[0]])
    d.line((1, 1, 1, h - 2), fill=C[rim[0]])
    d.line((1, h - 2, w - 2, h - 2), fill=C[rim[2]])
    d.line((w - 2, 2, w - 2, h - 2), fill=C[rim[2]])
    b = border
    d.rectangle((b, b, w - 1 - b, h - 1 - b), fill=C['ink0'])
    d.rectangle((b + 1, b + 1, w - 2 - b, h - 2 - b), fill=C[fill])
    d.line((b + 1, b + 1, w - 2 - b, b + 1), fill=C[hi])
    d.line((b + 1, h - 2 - b, w - 2 - b, h - 2 - b), fill=C[lo])
    if screws:  # a slotted screw head in each corner
        for x in (2, w - 5):
            for y in (2, h - 5):
                d.rectangle((x, y, x + 2, y + 2), fill=C['steel2'])
                d.line((x, y + 2, x + 2, y), fill=C['ink1'])
    if tape:  # two strips of duct tape hold the notice up
        for x in (18, w - 50):
            d.polygon(((x, 0), (x + 32, 0), (x + 30, 9), (x + 2, 9)), fill=C[tape])
            d.line((x + 1, 1, x + 31, 1), fill=C['white'])
    for i in range(step):
        for j in range(step - i):
            for x, y in ((i, j), (w - 1 - i, j), (i, h - 1 - j), (w - 1 - i, h - 1 - j)):
                im.putpixel((x, y), (0, 0, 0, 0))
    return im


def save(im, name, k=4):
    im.resize((im.width * k, im.height * k), Image.NEAREST).save(OUT / f'{name}.png', optimize=True)


green = ('green2', 'green1', 'green0')
# nine-slice: 24 art px at 4x, slice 32 = 8 art px
save(plate(24, 24, 'ink1', 'ink1', 'ink1', border=5, screws=True), 'frame_panel')
save(plate(24, 24, 'steel0', 'stone0', 'ink1', step=1), 'frame_card')
save(plate(24, 24, 'steel0', 'stone0', 'ink1', rim=green, step=1), 'frame_card_top')
save(plate(24, 24, 'steel1', 'stone1', 'steel0', rim=('white', 'lime', 'green1'), step=1), 'frame_card_lit')
save(plate(24, 24, 'lime', 'yellow', 'green1', border=2, rim=('yellow', 'green1', 'green0'), step=1), 'btn_main')
save(plate(24, 24, 'green2', 'white', 'lime', border=2, rim=('white', 'lime', 'green1'), step=1), 'btn_main_lit')
save(plate(24, 24, 'steel0', 'steel1', 'ink1', border=2, step=1), 'btn_steel')
save(plate(24, 24, 'steel1', 'steel2', 'steel0', border=2, rim=('white', 'steel2', 'steel1'), step=1), 'btn_steel_lit')
save(plate(264, 121, 'steel0', 'stone0', 'ink1', border=5, screws=True, tape='steel2'), 'message', 5)
print(sorted(p.name for p in OUT.iterdir()))
