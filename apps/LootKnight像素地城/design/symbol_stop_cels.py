"""Compact touchdown drawings. Each ends on the resting art without a cross-fade."""

from PIL import Image

from gem_art import GEMS, gleam
from symbol_finish import COLORS

STOP_CODES = ('H1', 'H2', 'H3', 'H4', 'H5', *GEMS, 'W', 'CAR')

# Bright pixels are drawn along the part that reacts to the stop: edge, visor,
# foil, liquid, and coins. Coordinates are on the native 42 px grid.
STOPS = {
    'H1': ((19, 25), (19, 18), (16, 14), (21, 14), (25, 14)),
    'H2': ((10, 18), (13, 15), (16, 14), (20, 15), (22, 16)),
    'H3': ((13, 16), (15, 15), (17, 14), (24, 14), (27, 15)),
    'H4': ((13, 24), (16, 23), (20, 24), (24, 24), (28, 23)),
    'H5': ((9, 33), (14, 32), (20, 35), (24, 34), (30, 32)),
    'W': ((9, 17), (13, 17), (17, 17), (21, 17), (28, 15)),
    'CAR': ((24, 9), (26, 10), (28, 11), (30, 12), (32, 13)),
}


def stop_frames(code, still):
    for index in range(5):
        sprite = still.copy()
        if code in GEMS:
            gleam(code, sprite, index / 4)
        else:
            x, y = STOPS[code][index]
            light = COLORS[14 if code in ('H3', 'H5', 'W', 'CAR') else 31]
            for dx, dy in ((0, 0), (1, 0), (0, 1)):
                px, py = x + dx, y + dy
                r, g, b, alpha = sprite.getpixel((px, py))
                if alpha and max(r, g, b) >= 115:
                    sprite.putpixel((px, py), (*light, 255))

        # The next reel's stop can overlap this settle. Displacements are whole
        # art pixels and return to zero before the static sprite takes over.
        recoil = (1, -2, -2, -1, 0) if code in GEMS else (1, -1, -1, 0, 0)
        canvas = Image.new('RGBA', (70, 70))
        margin = (70 - sprite.width) // 2
        canvas.paste(sprite, (margin, margin + recoil[index]))
        yield f'hh{code}l{index + 1:02d}', canvas
