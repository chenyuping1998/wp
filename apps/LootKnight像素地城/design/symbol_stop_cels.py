"""Compact touchdown drawings. Each ends on the resting art without a cross-fade."""

from PIL import Image, ImageDraw

from gem_art import GEMS, gleam
from symbol_finish import COLORS

STOP_CODES = ('H1', 'H2', 'H3', 'H4', 'H5', *GEMS, 'W', 'CAR')

# Bright pixels are drawn along the part that reacts to the stop: edge, visor,
# foil, liquid, and coins. Coordinates are on the native 42 px grid.
STOPS = {
    'H2': ((10, 18), (13, 15), (16, 14), (20, 15), (22, 16)),
    'H4': ((13, 24), (16, 23), (20, 24), (24, 24), (28, 23)),
    'W': ((9, 17), (13, 17), (17, 17), (21, 17), (28, 15)),
    'CAR': ((24, 9), (26, 10), (28, 11), (30, 12), (32, 13)),
}


def squash(still, wide, short):
    cropped = still.crop(still.getbbox())
    size = cropped.width + wide, cropped.height - short
    return cropped.resize(size, Image.Resampling.NEAREST)


def coin(draw, x, y, edge=False):
    draw.rectangle((x, y, x + (1 if edge else 3), y + 3), fill=(*COLORS[11], 255))
    draw.line((x, y, x + (0 if edge else 2), y), fill=(*COLORS[14], 255))
    draw.point((x + 1, y + 1), fill=(*COLORS[13], 255))


def premium_stop(code, still, index):
    canvas = Image.new('RGBA', (70, 70))
    if index in (0, 4):
        canvas.paste(still, (14, 14))
        return canvas
    if code == 'H1':
        # The planted stone stays at the point of contact while the steel recoils.
        dx, dy = [(-1, 0), (1, -4), (0, -1)][index - 1]
        canvas.paste(still.crop((0, 30, 42, 42)), (14, 44))
        canvas.alpha_composite(still.crop((0, 0, 42, 30)), (14 + dx, 14 + dy))
        draw = ImageDraw.Draw(canvas)
        for side in (-1, 1):
            x = 35 + side * (7 + 4 * index)
            draw.rectangle((x, 50 - index, x + 1, 51 - index), fill=(*COLORS[9], 255))
    elif code == 'H3':
        # Hinge the cover from the lower-left spine. The exposed page edge
        # opens under the lifted right corner before the cover closes.
        dy = (2, 5, 2)[index - 1]
        canvas.paste(still, (14, 14))
        cover = still.crop((7, 2, 39, 27))
        stencil = Image.new('L', cover.size)
        ImageDraw.Draw(stencil).polygon([(0, 22), (10, 0), (31, 4), (24, 23)], fill=255)
        cover.putalpha(Image.frombytes('L', cover.size, bytes(
            min(a, b) for a, b in zip(cover.getchannel('A').tobytes(), stencil.tobytes())
        )))
        canvas.alpha_composite(cover, (21, 16 - dy))
        draw = ImageDraw.Draw(canvas)
        draw.line((29, 36, 44, 40, 48, 34), fill=(*COLORS[30], 255), width=2)
        if index == 2:
            draw.point((46, 32), fill=(*COLORS[31], 255))
    else:
        wide, short, lift = [(4, 4, 0), (-2, -2, 4), (2, 2, 0)][index - 1]
        sprite = squash(still, wide, short)
        bottom = 14 + still.getbbox()[3] - lift
        canvas.paste(sprite, ((70 - sprite.width) // 2, bottom - sprite.height))
        coin(ImageDraw.Draw(canvas), 41 + 2 * index, (21, 9, 20)[index - 1], edge=index != 2)
    return canvas


def stop_frames(code, still):
    for index in range(5):
        if code in ('H1', 'H3', 'H5'):
            yield f'hh{code}l{index + 1:02d}', premium_stop(code, still, index)
            continue
        sprite = still.copy()
        if code in GEMS:
            gleam(code, sprite, index / 4)
        else:
            x, y = STOPS[code][index]
            light = COLORS[14 if code in ('W', 'CAR') else 31]
            for dx, dy in ((0, 0), (1, 0), (0, 1)):
                px, py = x + dx, y + dy
                r, g, b, alpha = sprite.getpixel((px, py))
                if alpha and max(r, g, b) >= 115:
                    sprite.putpixel((px, py), (*light, 255))

        # The next reel's stop can overlap this settle. Displacements are whole
        # art pixels and return to zero before the static sprite takes over.
        recoil = (2, -3, -5, -2, 0) if code in GEMS else (1, -1, -1, 0, 0)
        canvas = Image.new('RGBA', (70, 70))
        margin = (70 - sprite.width) // 2
        canvas.paste(sprite, (margin, margin + recoil[index]))
        yield f'hh{code}l{index + 1:02d}', canvas
