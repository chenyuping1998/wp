"""Rail WILD layout guide for the generator (attach to RAIL-parts / RAIL-pave prompts).

Half tile 32x42 art px drawn at 5 image px per art px. The rail top sits at mid-height (y=21) where every
part meets the tile centre; a slope part runs from the centre to a corner (y=0 or y=42 at the outer edge),
so two cells one row apart join exactly. Grey = rail line, dark = tile area, magenta = background.
    python design/make_rail_guide.py
"""
from pathlib import Path
from PIL import Image, ImageDraw

P = 5
HW, HH = 32 * P, 42 * P
GAP = 24 * P
OUT = Path(__file__).parent / 'source/mine-rail/rail-guide.png'
# part: (x_in, y_in) -> (x_out, y_out) in half-tile art px; 'stop' adds the buffer block
PARTS = [((0, 21), (32, 21)), ((0, 42), (32, 21)), ((0, 0), (32, 21)), 'stop',
         ((0, 21), (32, 21)), ((0, 21), (32, 0)), ((0, 21), (32, 42))]
W = 7 * HW + 8 * GAP
H = 2 * HH + 3 * GAP
im = Image.new('RGB', (W, H), (255, 0, 255))
d = ImageDraw.Draw(im)


def tile(x0, y0, w):
    d.rectangle([x0, y0, x0 + w - 1, y0 + HH - 1], fill=(70, 45, 30))


for i, p in enumerate(PARTS):
    x0, y0 = GAP + i * (HW + GAP), GAP
    tile(x0, y0, HW)
    if p == 'stop':
        d.line([x0 + 16 * P, y0 + 21 * P, x0 + HW, y0 + 21 * P], fill=(200, 200, 200), width=3 * P)
        d.rectangle([x0 + 10 * P, y0 + 11 * P, x0 + 16 * P, y0 + 24 * P], fill=(170, 120, 60))
    else:
        (ax, ay), (bx, by) = p
        d.line([x0 + ax * P, y0 + ay * P, x0 + bx * P, y0 + by * P], fill=(200, 200, 200), width=3 * P)
x0, y0 = (W - 2 * HW) // 2, 2 * GAP + HH
d.rectangle([x0, y0, x0 + 2 * HW - 1, y0 + HH - 1], fill=(230, 160, 40))
d.line([x0, y0 + 21 * P, x0 + 2 * HW, y0 + 21 * P], fill=(200, 200, 200), width=3 * P)
OUT.parent.mkdir(parents=True, exist_ok=True)
im.save(OUT)
print(OUT, im.size)
