"""KO Arcade 12-20 上機回饋 (S 沒底板怪怪的，要醒目顏色): the ring bell's own card. Same pegboard as the other cards
(cards/card_SP.png: ink outline, top light, peg dots, bottom shade) recoloured hot magenta, with a gold inner rim
and gold corner studs so the scatter reads as the special one. Writes cards/card_S.png (64×42)."""
from pathlib import Path
from PIL import Image

ROOT = Path(__file__).resolve().parents[2]
CARDS = ROOT / 'static/assets/sprites/koArcade/cards'
src = Image.open(CARDS / 'card_SP.png').convert('RGBA')
MAP = {
    (21, 2, 28): (21, 2, 28),        # ink outline
    (70, 84, 154): (255, 140, 214),  # top light
    (46, 52, 112): (226, 36, 138),   # face: hot magenta
    (30, 30, 72): (150, 14, 92),     # peg holes
    (37, 5, 42): (96, 8, 62),        # bottom shade
}
GOLD, GOLD_HI, GOLD_LO = (252, 169, 18), (255, 226, 120), (176, 96, 10)
img = Image.new('RGBA', src.size)
W, H = src.size
for y in range(H):
    for x in range(W):
        r, g, b, a = src.getpixel((x, y))
        img.putpixel((x, y), (*MAP.get((r, g, b), (r, g, b)), a))
# gold inner rim, one pixel inside the outline: lit on top and left, dark on bottom and right
for x in range(1, W - 1):
    img.putpixel((x, 1), GOLD_HI)
    img.putpixel((x, H - 3), GOLD_LO)
for y in range(1, H - 2):
    img.putpixel((1, y), GOLD_HI if y < H // 2 else GOLD)
    img.putpixel((W - 2, y), GOLD if y < H // 2 else GOLD_LO)
# the old top light now sits just under the rim
for x in range(2, W - 2):
    img.putpixel((x, 2), (255, 140, 214))
# gold corner studs (2×2 with a lit pixel)
for cx, cy in ((3, 3), (W - 5, 3), (3, H - 6), (W - 5, H - 6)):
    for dx in (0, 1):
        for dy in (0, 1):
            img.putpixel((cx + dx, cy + dy), GOLD if (dx, dy) != (0, 0) else GOLD_HI)
    img.putpixel((cx + 1, cy + 1), GOLD_LO)
img.save(CARDS / 'card_S.png', optimize=True)
prev = Image.new('RGBA', (W, H), (0, 0, 0, 0)); prev.alpha_composite(img)
s = Image.open(ROOT / 'static/assets/sprites/koArcade/symbols/S.png').convert('RGBA')
prev.alpha_composite(s, ((W - s.width) // 2, 0))
prev.resize((W * 5, H * 5), Image.NEAREST).save('D:/stake-tmp/ko/card_s_preview.png')
print('card_S.png', img.size)
