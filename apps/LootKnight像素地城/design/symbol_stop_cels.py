"""Compact touchdown drawings of the WILD lettering and the knight on the reel: a bright spot runs along the part that
reacts to the stop. Each ends on the resting art without a cross-fade. (Until 12-25 every symbol had these; the others
now land with their own act, symbolFrameAct.ts.)"""

from PIL import Image

from symbol_finish import COLORS

STOP_CODES = ('W', 'CAR')
# where the spot is in each drawing, on the native 42 px grid
STOPS = {
    'W': ((9, 17), (13, 17), (17, 17), (21, 17), (28, 15)),
    'CAR': ((24, 9), (26, 10), (28, 11), (30, 12), (32, 13)),
}
# The next reel's stop can overlap this settle. Displacements are whole art pixels and return to zero before the static
# sprite takes over.
RECOIL = (1, -1, -1, 0, 0)


def stop_frames(code, still):
    for index in range(5):
        sprite = still.copy()
        x, y = STOPS[code][index]
        for dx, dy in ((0, 0), (1, 0), (0, 1)):
            px, py = x + dx, y + dy
            r, g, b, alpha = sprite.getpixel((px, py))
            if alpha and max(r, g, b) >= 115:
                sprite.putpixel((px, py), (*COLORS[14], 255))
        canvas = Image.new('RGBA', (70, 70))
        margin = (70 - sprite.width) // 2
        canvas.paste(sprite, (margin, margin + RECOIL[index]))
        yield f'hh{code}l{index + 1:02d}', canvas
