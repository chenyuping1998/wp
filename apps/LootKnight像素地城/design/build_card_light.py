"""The light on a paying cell's card: cards/card_light.png, 64 x 42, one colour, dithered from the middle outwards the way
the cards' own pool of light is (SymbolWinAnim.svelte tints it in the symbol's colour and beats it in time).

    python design/build_card_light.py
"""
from pathlib import Path

from PIL import Image

OUT = Path(__file__).resolve().parents[1] / 'static/assets/sprites/lootKnight/cards/card_light.png'
BAYER = ((0, 8, 2, 10), (12, 4, 14, 6), (3, 11, 1, 9), (15, 7, 13, 5))
W, H = 64, 42

card = Image.new('RGBA', (W, H))
for y in range(3, H - 3):
    for x in range(3, W - 3):
        far = (((x - 31.5) / 30) ** 2 + ((y - 20.5) / 18.5) ** 2) ** 0.5
        strength = min(1.0, max(0.0, (1.02 - far) / 0.5))
        if strength > (BAYER[y % 4][x % 4] + 0.5) / 16:
            card.putpixel((x, y), (0xFF, 0xF0, 0xD2, 255))
card.save(OUT)
print(OUT.name, sum(1 for a in card.getchannel('A').tobytes() if a), 'pixels')
