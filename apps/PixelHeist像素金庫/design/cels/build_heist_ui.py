"""Pixel Heist's own bar, buttons, panels and menu icons: brushed steel, rivets and brass, drawn on an art-pixel grid
in the locked palette (design/palette_heist.json) and exported in whole blocks.

Run:  python design/cels/build_heist_ui.py   ->  static/assets/sprites/pixelHeist/ui/kit/
"""
import json
from pathlib import Path

from PIL import Image, ImageDraw

APP = Path(__file__).resolve().parents[2]
OUT = APP / 'static/assets/sprites/pixelHeist/ui/kit'
C = json.loads((APP / 'design/palette_heist.json').read_text(encoding='utf-8'))
C = C.get('colors', C)
OUT.mkdir(parents=True, exist_ok=True)


def new(w, h):
    im = Image.new('RGBA', (w, h), (0, 0, 0, 0))
    return im, ImageDraw.Draw(im)


def save(im, name, k):
    im.resize((im.width * k, im.height * k), Image.NEAREST).save(OUT / f'{name}.png', optimize=True)


def notch(im, n=1):
    """Stepped corners."""
    w, h = im.size
    for i in range(n):
        for j in range(n - i):
            for x, y in ((i, j), (w - 1 - i, j), (i, h - 1 - j), (w - 1 - i, h - 1 - j)):
                im.putpixel((x, y), (0, 0, 0, 0))


def plate(w, h, fill, hi, lo, border=3, rim=('steel3', 'steel1', 'steel0'), step=2, rivets=True, seam=None):
    """A framed plate: ink line, a lit steel rim, an ink seam, the field with a light top edge."""
    im, d = new(w, h)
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
    if seam:
        s = b + 3
        d.rectangle((s, s, w - 1 - s, h - 1 - s), outline=C[seam])
    if rivets and border >= 4:
        for x in (2, w - 4):
            for y in (2, h - 4):
                d.rectangle((x, y, x + 1, y + 1), fill=C['ink1'])
                d.point((x, y), fill=C['white'])
    notch(im, step)
    return im


def disc(size, face, light, dark, notches, rim=('steel3', 'steel1', 'steel0')):
    """A vault wheel seen from the front: toothed steel rim, ink seam, a plain face for the bar's own mark."""
    im, _ = new(size, size)
    c = (size - 1) / 2
    r = size / 2
    import math
    for y in range(size):
        for x in range(size):
            dx, dy = x - c, y - c
            q = math.hypot(dx, dy)
            if q > r - 0.2:
                continue
            up = -(dx + dy) / max(1e-6, q) / 1.414  # 1 at the top left
            if q > r - 1.4:
                col = 'ink0'
            elif q > r - 4.6:
                a = (math.atan2(dy, dx) / (2 * math.pi) * notches) % 1
                col = 'ink1' if a < 0.16 and q > r - 3.6 else rim[0] if up > 0.45 else rim[2] if up < -0.35 else rim[1]
            elif q > r - 5.7:
                col = 'ink0'
            elif q > r - 7.2:
                col = light if up > 0.3 else dark if up < -0.3 else face
            else:
                col = face
            im.putpixel((x, y), tuple(bytes.fromhex(C[col][1:])) + (255,))
    return im


# ── bar and buttons ──────────────────────────────────────────────────────────
bar = plate(385, 66, 'night0', 'night1', 'ink1', border=4)
d = ImageDraw.Draw(bar)
for x in (12, 370):  # lock bolts at the two ends, inside the caps
    for y in (12, 30, 48):
        d.rectangle((x, y, x + 2, y + 5), fill=C['ink0'])
        d.rectangle((x, y, x + 1, y + 4), fill=C['gold0'])
        d.point((x, y), fill=C['gold1'])
save(bar, 'bar', 4)
save(disc(57, 'red1', 'red2', 'red0', 16), 'spin', 8)
save(disc(57, 'red2', 'orange2', 'red1', 16, ('white', 'steel3', 'steel1')), 'spin_lit', 8)
save(disc(39, 'steel3', 'white', 'steel2', 12), 'disc', 8)
save(disc(39, 'gold1', 'cream', 'gold0', 12, ('white', 'steel3', 'steel1')), 'disc_lit', 8)
brass = ('gold1', 'gold0', 'orange1')
save(plate(66, 66, 'steel3', 'white', 'steel2', border=5), 'crew_plate', 12)
save(plate(66, 66, 'gold1', 'cream', 'gold0', border=5, rim=('white', 'steel3', 'steel1')), 'crew_plate_lit', 12)
save(plate(73, 73, 'night1', 'marble0', 'night0', border=5, rim=brass), 'buy_plate', 8)
save(plate(73, 73, 'gold0', 'gold1', 'orange2', border=5, rim=('white', 'cream', 'gold0')), 'buy_plate_lit', 8)

# ── nine-slice frames: 24 art px at 4x, slice 32 = 8 art px ──────────────────
save(plate(24, 24, 'ink1', 'ink1', 'ink1', border=5), 'frame_panel', 4)
save(plate(24, 24, 'night0', 'night1', 'night0', border=3, step=1), 'frame_card', 4)
save(plate(24, 24, 'night0', 'night1', 'night0', border=3, rim=brass, step=1), 'frame_card_top', 4)
save(plate(24, 24, 'night1', 'marble0', 'night1', border=3, rim=('white', 'cyan2', 'cyan1'), step=1), 'frame_card_lit', 4)
save(plate(24, 24, 'gold0', 'gold1', 'orange2', border=2, rim=('cream', 'orange2', 'orange1'), step=1), 'btn_gold', 4)
save(plate(24, 24, 'gold1', 'cream', 'gold0', border=2, rim=('white', 'gold0', 'orange2'), step=1), 'btn_gold_lit', 4)
save(plate(24, 24, 'steel0', 'steel1', 'night0', border=2, step=1), 'btn_steel', 4)
save(plate(24, 24, 'steel1', 'steel2', 'steel0', border=2, rim=('white', 'steel3', 'steel1'), step=1), 'btn_steel_lit', 4)
save(plate(264, 121, 'night0', 'night1', 'ink1', border=5, seam='night1'), 'message', 5)


# ── menu icons: a 44 px key cap, one light and one dark ─────────────────────
def spokes(d, cx, cy, r, col):
    for x0, y0, x1, y1 in ((-2, -r - 3, 2, r + 3), (-r - 3, -2, r + 3, 2)):
        d.rectangle((cx + x0, cy + y0, cx + x1, cy + y1), fill=col)
    q = round(r * 0.8)
    for sx in (-1, 1):
        for sy in (-1, 1):
            d.rectangle((cx + sx * q - 2, cy + sy * q - 2, cx + sx * q + 2, cy + sy * q + 2), fill=col)


def glyph(name, d, ink, field, accent):
    c = 21
    if name == 'menu':
        for y in (13, 20, 27):
            d.rectangle((12, y, 31, y + 3), fill=ink)
    elif name == 'exit':
        for i in range(17):
            d.rectangle((13 + i, 13 + i, 16 + i, 14 + i), fill=ink)
            d.rectangle((13 + i, 30 - i, 16 + i, 31 - i), fill=ink)
    elif name == 'settings':
        spokes(d, c, c, 8, ink)
        d.ellipse((c - 8, c - 8, c + 8, c + 8), fill=ink)
        d.ellipse((c - 4, c - 4, c + 4, c + 4), fill=field)
        d.rectangle((c - 1, c - 1, c + 1, c + 1), fill=accent)
    elif name == 'info':
        d.rectangle((19, 11, 23, 15), fill=accent)
        d.rectangle((17, 18, 23, 21), fill=ink)
        d.rectangle((19, 18, 23, 31), fill=ink)
        d.rectangle((16, 28, 26, 31), fill=ink)
    elif name == 'paytable':  # a ledger: a gem, a coin, a bar and what each pays
        for i, y in enumerate((12, 19, 26)):
            d.rectangle((11, y, 16, y + 4), fill=accent if i % 2 == 0 else ink)
            d.rectangle((20, y + 1, 32 - 3 * i, y + 3), fill=ink)
    elif name in ('sound', 'mute'):
        d.rectangle((10, 18, 14, 25), fill=ink)
        for i in range(7):
            d.rectangle((15 + i, 17 - i, 15 + i, 26 + i), fill=ink)
        if name == 'sound':
            d.rectangle((25, 18, 26, 25), fill=accent)
            d.rectangle((29, 15, 30, 28), fill=accent)
        else:
            for i in range(8):
                d.rectangle((25 + i, 18 + i, 26 + i, 18 + i), fill=accent)
                d.rectangle((25 + i, 25 - i, 26 + i, 25 - i), fill=accent)
    elif name == 'auto':
        d.arc((11, 11, 31, 31), 200, 340, fill=ink, width=3)
        d.arc((11, 11, 31, 31), 20, 160, fill=ink, width=3)
        d.polygon(((26, 17), (34, 17), (31, 23)), fill=ink)
        d.polygon(((8, 25), (16, 25), (11, 19)), fill=ink)
        d.rectangle((19, 18, 21, 24), fill=accent)
        d.rectangle((22, 20, 23, 22), fill=accent)
    elif name in ('plus', 'minus'):
        d.rectangle((12, 19, 31, 23), fill=ink)
        if name == 'plus':
            d.rectangle((19, 12, 23, 30), fill=ink)


for name in ('menu', 'exit', 'settings', 'info', 'paytable', 'sound', 'mute', 'auto', 'plus', 'minus'):
    for tone, field, hi, lo, ink, accent in (('', 'steel0', 'steel1', 'night0', 'cream', 'gold0'), ('_light', 'steel3', 'white', 'steel2', 'ink1', 'red1')):
        if tone and name not in ('info', 'paytable', 'settings', 'sound'):
            continue
        im = plate(43, 43, field, hi, lo, border=3)
        glyph(name, ImageDraw.Draw(im), C[ink], C[field], C[accent])
        save(im, f'icon_{name}{tone}', 7)

files = sorted(OUT.glob('*.png'))
allowed = {tuple(bytes.fromhex(v[1:])) for v in C.values() if isinstance(v, str)}
for f in files:
    assert all(px[3] == 0 or px[:3] in allowed for _, px in Image.open(f).convert('RGBA').getcolors(4096)), f.name
sheet = Image.new('RGBA', (1500, 900), (110, 110, 120, 255))
x = y = 0
for f in files:
    im = Image.open(f).convert('RGBA')
    im.thumbnail((200, 160), Image.NEAREST)
    if x + 210 > 1500:
        x, y = 0, y + 170
    sheet.alpha_composite(im, (x + 4, y + 4))
    x += 210
sheet.save('D:/AI-work/temp/heist/ui_new.png')
print(len(files), 'files', sum(f.stat().st_size for f in files) // 1024, 'KB')
