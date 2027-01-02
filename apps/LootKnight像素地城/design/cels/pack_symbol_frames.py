"""Pack the symbols' drawings into ONE atlas (12-12, 「逐格圖片太多，上傳很久、進遊戲很卡」): 276 single webp were 276
requests and 276 GPU textures.

Drawings per symbol, 70 x 70 art px round the 42 x 42 resting art: a00 the resting art itself, a01..a13 the act,
i01..i10 the idle; the gems (design/gem_art.py) also p01..p08, what goes on while they are up; the WILD lettering and
the knight only five touchdown drawings, l01..l05 (design/symbol_stop_cels.py).

Two atlases, frame names hh<code><drawing> in both:
  design/cels/symbol_frames.webp + .json    the drawings as they are: the ONLY copy of H1-H5, S, KILL and VS (their
                                            source images are gone), so keep it
  static/.../symbolFrames/sym_frames.*      what the game loads: the same drawings with their outline drawn in
12-25: the outline (one dot of ink) used to be scaled copies of the art, made in SymbolArt.svelte: two or three more
sprites for every cell, thicker on one side of a drawing that had left the middle. Now it is part of every drawing.

    python design/cels/pack_symbol_frames.py

takes any single <code>_<drawing>.webp it finds in symbolFrames/ in place of the stored drawing, and deletes it.
"""
import json
import re
import sys
from pathlib import Path

from PIL import Image, ImageChops

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
from gem_art import GEMS
from pixel_kit import replaced
from symbol_stop_cels import STOP_CODES, stop_frames

ART = HERE.parents[1] / 'static/assets/sprites/lootKnight'
SHIPPED = ART / 'symbolFrames/sym_frames.webp'
STORE = HERE / 'symbol_frames.webp'
CODES = ('H1', 'H2', 'H3', 'H4', 'H5', 'L1', 'L2', 'L3', 'L4', 'S', 'KILL', 'VS')
RAW, CELL, GAP, COLS = 70, 72, 2, 16
INK = (0x15, 0x13, 0x21, 255)


def crop(sheet, entry):
    f = entry['frame']
    return sheet.crop((f['x'], f['y'], f['x'] + f['w'], f['y'] + f['h']))


def ring(image, colour):
    """one dot of `colour` all round it (straight neighbours only: corners stay open, as a pen would draw them)"""
    mask = image.getchannel('A').point(lambda a: 255 if a else 0)
    grown = mask
    for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
        moved = Image.new('L', mask.size)
        moved.paste(mask, (dx, dy))
        grown = ImageChops.lighter(grown, moved)
    out = Image.new('RGBA', image.size)
    out.paste(colour, (0, 0), grown)
    out.paste(image, (0, 0), mask)
    return out


def outlined(name, drawing):
    canvas = Image.new('RGBA', (CELL, CELL))
    canvas.paste(drawing, ((CELL - drawing.width) // 2, (CELL - drawing.height) // 2))
    if any(name.startswith(f'hh{code}l0') for code in STOP_CODES):  # these two keep the edge SymbolArt gives them
        return canvas
    return ring(canvas, INK)


def save(path, cell, drawings):
    rows = -(-len(drawings) // COLS)
    w, h = COLS * (cell + GAP), rows * (cell + GAP)
    sheet, frames = Image.new('RGBA', (w, h)), {}
    for k, (name, im) in enumerate(drawings.items()):
        assert im.size == (cell, cell), (name, im.size)
        x, y = (k % COLS) * (cell + GAP), (k // COLS) * (cell + GAP)
        sheet.paste(im, (x, y))
        frames[name] = {'frame': {'x': x, 'y': y, 'w': cell, 'h': cell}, 'rotated': False, 'trimmed': False,
                        'spriteSourceSize': {'x': 0, 'y': 0, 'w': cell, 'h': cell}, 'sourceSize': {'w': cell, 'h': cell}}
    replaced(path, lambda to: sheet.save(to, lossless=True, exact=True, quality=100, method=6))
    meta = {'image': path.name, 'format': 'RGBA8888', 'size': {'w': w, 'h': h}, 'scale': '1'}
    text = json.dumps({'frames': frames, 'meta': meta}, separators=(',', ':'))
    replaced(path.with_suffix('.json'), lambda to: to.write_text(text, encoding='utf-8'))
    back = Image.open(path).convert('RGBA')
    for name, im in drawings.items():
        assert crop(back, frames[name]).tobytes() == im.tobytes(), name
    print(f'{path.name}: {len(drawings)} frames, {w}x{h}, {path.stat().st_size // 1024} KB')


def main():
    stored, entries = Image.open(STORE).convert('RGBA'), json.loads(STORE.with_suffix('.json').read_text(encoding='utf-8'))['frames']
    drawings, singles = {}, []
    for code in CODES:
        rest = Image.new('RGBA', (RAW, RAW))
        rest.paste(Image.open(ART / f'symbols/{code}.png').convert('RGBA'), (14, 14))
        drawings[f'hh{code}a00'] = rest
        for kind, n in (('a', 13), ('i', 10), ('p', 8 if code in GEMS else 0)):
            for i in range(1, n + 1):
                name, single = f'hh{code}{kind}{i:02d}', SHIPPED.parent / f'{code}_{kind}{i:02d}.webp'
                if single.exists():
                    singles.append(single)
                    drawings[name] = Image.open(single).convert('RGBA')
                else:
                    drawings[name] = crop(stored, entries[name])
    for code in STOP_CODES:
        still = Image.open(ART / ('car/car_rest.png' if code == 'CAR' else f'symbols/{code}.png')).convert('RGBA')
        drawings.update(stop_frames(code, still))
    save(STORE, RAW, drawings)
    # (the paying symbols' idles are design/build_symbol_stops.py's since 2027-01-01: theirs stay in the store only)
    shipped = {name: im for name, im in drawings.items() if not re.match(r'hh[HL]\d+i', name)}
    save(SHIPPED, CELL, {name: outlined(name, im) for name, im in shipped.items()})
    for single in singles:
        single.unlink()


if __name__ == '__main__':
    main()
