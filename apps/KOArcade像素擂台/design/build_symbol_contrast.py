"""12-06 "The dark symbols blend into the reels": lift the dark symbols off the dark cell cards.

Two changes, both on the 32-colour master palette with binary alpha (check_loot_knight_assets.py):
  1. the three cut gems (L2 sapphire, L3 emerald, L4 amethyst) were drawn with the DARKEST step of their ramp as
     the body, the same value as the card face (NIGHT 1e2234), so only the small top facet read. The body now uses
     the ramp's light step, the lower face the step below (the shadow side) and the top facet a pale cream / steel,
     with an ivory glint;
  2. every card (cards/ and cards_dark/, not W's road tile) gets a soft pool of light behind the object: SLATE in an
     ellipse with a checker-dithered rim, STONE in its core. The objects' ink outline now stands on a lighter field.

Re-run after build_loot_knight_art.py (which writes the old gems and the flat cards).
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import build_loot_knight_art as art  # noqa: E402

GEMS = {
    # body, lower face (shadow side), top facet, glint
    'L2': ([(13, 4), (28, 4), (37, 17), (29, 32), (21, 38), (8, 28), (5, 16)], (9, 8, 10, 31)),
    'L3': ([(14, 5), (29, 5), (35, 13), (35, 29), (23, 37), (7, 29), (7, 13)], (25, 24, 29, 31)),
    'L4': ([(10, 8), (32, 8), (38, 21), (31, 33), (21, 37), (10, 31), (4, 21)], (18, 17, 29, 31)),
}


def rgb(index):
    return tuple(bytes.fromhex(art.PALETTE[index]))


STRAY = (38, 10, 50, 22)
"""a blot left over from the source card (dark-cell-card.png), right of the object: painted over with the face"""


def base_card():
    """the card exactly as build_loot_knight_art.board() makes it"""
    src = art.source(art.APPROVED / 'dark-cell-card.png')
    return art.quantize(src.crop(art.ink_bounds(src)), (64, 42))


def lit_card(card):
    """A dithered pool of light inside the card's opening (the frame ring is left as it is)."""
    out = card.copy()
    px = out.load()
    w, h = out.size
    face = rgb(art.NIGHT)
    for y in range(STRAY[1], STRAY[3]):
        for x in range(STRAY[0], STRAY[2]):
            px[x, y] = face + (255,)
    cx, cy = (w - 1) / 2, (h - 1) / 2
    rx, ry = w * 0.36, h * 0.36
    for y in range(h):
        for x in range(w):
            if px[x, y][:3] != face:
                continue  # only the flat face: the frame, rivets and bevel keep their colours
            d = ((x - cx) / rx) ** 2 + ((y - cy) / ry) ** 2
            checker = (x + y) % 2 == 0
            if d < 0.45 or (d < 0.62 and checker):
                px[x, y] = rgb(art.STONE) + (255,)
            elif d < 0.85 or (d < 1.08 and checker):
                px[x, y] = rgb(art.SLATE) + (255,)
    return out


def main():
    for name, (shape, ramp) in GEMS.items():
        art.emit(art.gem(shape, ramp), f'symbols/{name}.png')
    card = lit_card(base_card())
    for directory in ('cards', 'cards_dark'):
        for name in ('H1', 'H2', 'H3', 'H4', 'H5', 'L', 'SP'):
            art.emit(card, f'{directory}/card_{name}.png')


if __name__ == '__main__':
    main()
