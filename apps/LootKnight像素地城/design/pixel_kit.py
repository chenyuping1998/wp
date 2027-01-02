"""Drawing on the dot grid in the game's 32 colours: shapes, metal, cloth and hand-set dots, lit from the upper left.

Everything returns or fills an RGBA array, a dot a pixel, alpha 0 or 255. Used by build_ui_kit.py, gem_art.py and the
scenes' builders; a letter stands for a colour (`INK_OF`) in the hand-set pieces.
"""

import os
import time
from pathlib import Path

import numpy as np
from PIL import Image

INK_OF = {
    'K': '151321', 'k': '1e2234', 'd': '2c3148', 'D': '3a425e', 'e': '535870', 'E': '747486', 'r': 'a0918a',
    'b': '293c65', 'B': '405988', 's': '637796', 'S': 'a3b7c9',
    'w': '825331', 'W': 'b87b39', 'g': 'e6a64b', 'G': 'ffce73',
    'p': '38203c', 'P': '562b60', 'v': '7e4488', 'V': 'a469a4',
    'm': '681d36', 'M': '9c263d', 'R': 'd34242', 'O': 'ed713e',
    't': '304c49', 'T': '507471', 'n': '7da17f',
    'a': 'ad6552', 'A': 'd38c6c', 'c': 'f3b98b', 'q': 'd4c4a9', 'Q': 'e7d8bc', 'I': 'fff0d2',
}
# from the dark side to the glint
METALS = {
    'gold': 'wWgGI', 'iron': 'dDeES', 'steel': 'bBsSI', 'stone': 'kdDeE', 'bone': 'rqQII', 'ruby': 'pmMRO', 'wood': 'pmwWA', 'cloth': 'pmMRO', 'violet': 'pPvVq', 'paper': 'aAqQI', 'ember': 'mMOgG',
}


def colour(letter):
    return (*bytes.fromhex(INK_OF.get(letter, letter)), 255)


def page(w, h):
    return np.zeros((h, w, 4), np.uint8)


def art(rows, **swap):
    """hand-set dots: a letter a dot ('.' nothing); `swap` gives a letter another colour for a variant"""
    lines = rows.strip('\n').split('\n')
    w = max(len(line) for line in lines)
    out = page(w, len(lines))
    for y, line in enumerate(lines):
        for x, letter in enumerate(line):
            if letter not in '. ':
                out[y, x] = colour(swap.get(letter, letter))
    return out


def bits(rows):
    lines = rows.strip('\n').split('\n')
    w = max(len(line) for line in lines)
    return np.array([[c not in '. ' for c in line.ljust(w)] for line in lines], bool)


def lay(canvas, piece, x, y):
    """a piece over a canvas, its corner at x, y; what hangs over is cut off"""
    h, w = piece.shape[:2]
    H, W = canvas.shape[:2]
    x0, y0, x1, y1 = max(0, x), max(0, y), min(W, x + w), min(H, y + h)
    if x0 >= x1 or y0 >= y1:
        return canvas
    part = piece[y0 - y:y1 - y, x0 - x:x1 - x]
    shown = part[..., 3] > 0
    canvas[y0:y1, x0:x1][shown] = part[shown]
    return canvas


def fill(canvas, where, letter):
    canvas[where] = colour(letter)
    return canvas


def poly(shape, points):
    h, w = shape
    y, x = np.mgrid[0:h, 0:w] + 0.5
    inside = np.zeros((h, w), bool)
    for (x0, y0), (x1, y1) in zip(points, [*points[1:], points[0]]):
        if y0 != y1:
            crosses = (y0 <= y) != (y1 <= y)
            inside ^= crosses & (x < x0 + (y - y0) * (x1 - x0) / (y1 - y0))
    return inside


def oval(shape, cx, cy, rx, ry=None):
    h, w = shape
    y, x = np.mgrid[0:h, 0:w] + 0.5
    ry = rx if ry is None else ry
    return ((x - cx) / rx) ** 2 + ((y - cy) / ry) ** 2 <= 1


def shifted(mask, dx, dy):
    out = np.zeros_like(mask)
    h, w = mask.shape
    out[max(0, dy):h + min(0, dy), max(0, dx):w + min(0, dx)] = mask[max(0, -dy):h + min(0, -dy), max(0, -dx):w + min(0, -dx)]
    return out


def grown(mask, round_=False):
    out = mask | shifted(mask, 1, 0) | shifted(mask, -1, 0) | shifted(mask, 0, 1) | shifted(mask, 0, -1)
    if round_:
        for dx, dy in ((1, 1), (-1, 1), (1, -1), (-1, -1)):
            out |= shifted(mask, dx, dy)
    return out


def emboss(canvas, where, metal='gold', face=2):
    """a raised flat piece: a lit edge up and left, a shaded one down and right"""
    ramp = METALS[metal]
    up, left = where & ~shifted(where, 0, 1), where & ~shifted(where, 1, 0)
    down, right = where & ~shifted(where, 0, -1), where & ~shifted(where, -1, 0)
    fill(canvas, where, ramp[face])
    fill(canvas, down | right, ramp[max(0, face - 1)])
    fill(canvas, up | left, ramp[min(4, face + 1)])
    fill(canvas, down & right, ramp[max(0, face - 2)])
    fill(canvas, (up & left) & ~(down | right), ramp[4])
    return canvas


def sink(canvas, where, metal='stone', face=1):
    """a hollow: shaded above and left, lit below and right"""
    ramp = METALS[metal]
    fill(canvas, where, ramp[face])
    fill(canvas, where & (~shifted(where, 0, 1) | ~shifted(where, 1, 0)), ramp[max(0, face - 1)])
    return canvas


def ink(canvas, letter='K', round_=False):
    """a line of ink round what is drawn"""
    solid = canvas[..., 3] > 0
    canvas[grown(solid, round_) & ~solid] = colour(letter)
    return canvas


BAYER = np.array([[0, 8, 2, 10], [12, 4, 14, 6], [3, 11, 1, 9], [15, 7, 13, 5]]) / 16 - 0.47


def lit(canvas, where, light, ramp, dither=0.0):
    """`light` 0..1 over `where` in the flat steps of a ramp (letters, dark to bright); `dither` steps mixed at the seams"""
    h, w = where.shape
    noise = np.tile(BAYER, (h // 4 + 1, w // 4 + 1))[:h, :w] * dither
    step = np.clip(np.floor(light * len(ramp) + noise), 0, len(ramp) - 1).astype(int)
    for i, letter in enumerate(ramp):
        fill(canvas, where & (step == i), letter)
    return canvas


def ball(canvas, cx, cy, r, ramp, glint=None, dither=0.0, light=(-0.5, -0.65, 0.6)):
    """a round boss, a stone, a berry of light"""
    h, w = canvas.shape[:2]
    y, x = np.mgrid[0:h, 0:w] + 0.5
    nx, ny = (x - cx) / r, (y - cy) / r
    inside = nx * nx + ny * ny <= 1
    nz = np.sqrt(np.clip(1 - nx * nx - ny * ny, 0, 1))
    lx, ly, lz = light
    shade = np.clip((nx * lx + ny * ly + nz * lz) * 0.72 + 0.28, 0, 0.999)
    lit(canvas, inside, shade, ramp, dither)
    if glint:
        gx, gy = int(cx - r * 0.42), int(cy - r * 0.45)
        if 0 <= gy < h and 0 <= gx < w:
            canvas[gy, gx] = colour(glint)
    return canvas


def flipped(piece):
    return piece[:, ::-1].copy()


def image(piece):
    return Image.fromarray(piece)


def replaced(path, write):
    """write(new path), then in place of the old file: a server that has the old one open does not stop it"""
    path = Path(path)
    new = path.with_name(path.stem + '.new' + path.suffix)
    write(new)
    for _ in range(40):
        try:
            os.replace(new, path)
            return path
        except OSError:
            time.sleep(0.25)
    raise OSError(f'{path} is held open by another program; the new one is {new}')


def show(pieces, path, zoom=4, width=360, ground='3a425e'):
    """a sheet of pieces to look at: {name: piece} or a list"""
    items = list(pieces.items()) if isinstance(pieces, dict) else list(enumerate(pieces))
    x = y = 4
    row, places = 0, []
    for _, piece in items:
        h, w = piece.shape[:2]
        if x + w + 4 > width and x > 4:
            x, y, row = 4, y + row + 4, 0
        places.append((piece, x, y))
        x, row = x + w + 4, max(row, h)
    sheet = Image.new('RGB', (width, y + row + 4), tuple(bytes.fromhex(ground)))
    for piece, px, py in places:
        im = image(piece)
        sheet.paste(im, (px, py), im)
    sheet.resize((sheet.width * zoom, sheet.height * zoom), Image.NEAREST).save(path)
