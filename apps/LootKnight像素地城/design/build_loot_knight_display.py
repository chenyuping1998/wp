"""The display face for the game (lk_display_face.py): every letter lit at every size it is used at, as the steps of a ramp.

    python design/build_loot_knight_display.py [preview.png]

writes src/game/displayGlyphs.ts; src/game/displayText.ts sets lines from it, in pixi and on a canvas for the menus.
Sizes, in 14ths of a capital's height: 1 and 2 for words, 3 and 4 for amounts, 6 for a count of free spins. Each is cut
anew (the bevel as wide as the size), none is another one enlarged.
"""

import os
import sys
import time
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import lk_display_face as face  # noqa: E402

APP = Path(__file__).resolve().parents[1]
LETTERS = [c for c in face.FACE if c != '\u00a0'] + [c for letters, _ in face.WORN.values() for c in letters] + list(face.HUNG)
AMOUNT = "0123456789.,$€£¥₹₽₩× +"
#: the names of the win levels (Win.svelte)
TITLES = sorted(set('LEVEL UP BOSS CLEAR LEGENDARY MAX WIN') - {' '})
SIZES = {1: LETTERS, 2: LETTERS, 3: [*AMOUNT, *TITLES], 4: AMOUNT, 6: '0123456789+'}
CODE = '0123456789abcdefghijklmnopqrstuvwxyz'


def packed(steps):
    """each row as runs: the step, then how long (base 36); what is empty at its end is left out"""
    rows = []
    for row in steps:
        runs, x = [], 0
        end = len(row) - (np.argmax(row[::-1] > 0) if row.any() else len(row))
        while x < end:
            start = x
            while x < end and row[x] == row[start] and x - start < 35:
                x += 1
            runs.append(f'{row[start]}{CODE[x - start]}')
        rows.append(''.join(runs))
    return '/'.join(rows)


def lit(character, size):
    rows, up = face.drawn(character)
    return face.chisel(face.smooth(rows, size), size, up=up), up


def main():
    lines = []
    for c in LETTERS:
        rows, up = face.drawn(c)
        cuts = ', '.join(f"{size}: '{packed(lit(c, size)[0])}'" for size, letters in SIZES.items() if c in letters)
        key = {"'": '"\'"'}.get(c, f"'{c}'")
        lines.append(f"\t{key}: {{ w: {rows.shape[1]}, up: {up}, {cuts} }},")
    kern = ', '.join(f'{k}: {v}' for k, v in face.KERN.items() if v)
    ramps = '\n'.join(f"\t{name}: [{', '.join('0x' + c for c in colours)}]," for name, colours in face.RAMPS.items())
    text = (
        '/** The display face: a letter\'s width in dots, the rows of an accent above it, and for each size its rows as runs of\n'
        ' *  ramp steps ("5c": step 5, twelve dots). Written by design/build_loot_knight_display.py. */\n'
        'export type DisplayGlyph = { w: number; up: number } & { [size: number]: string };\n'
        'export const DISPLAY_GLYPHS: Record<string, DisplayGlyph> = {\n' + '\n'.join(lines) + '\n};\n'
        '/** dots taken out between two letters */\n'
        f'export const DISPLAY_KERN: Record<string, number> = {{ {kern} }};\n'
        '/** the seven steps of a metal, from the edge in shadow to the glint */\n'
        'export const DISPLAY_RAMPS = {\n' + ramps + '\n} as const;\n')
    path = APP / 'src/game/displayGlyphs.ts'
    fresh = path.with_name(path.name + '.new')
    fresh.write_text(text, encoding='utf-8', newline='\n')
    for _ in range(20):
        try:
            os.replace(fresh, path)
            break
        except OSError:
            time.sleep(0.25)
    print(path.name, len(LETTERS), 'letters', path.stat().st_size // 1024, 'KB')


def preview(out):
    from PIL import Image
    rows = [face.lettering('$12,845.60', 3, 'gold'), face.lettering('×25', 4, 'gold'), face.lettering('0123456789', 6, 'gold'), face.lettering('10', 6, 'arcane')]
    line = np.zeros((26, 900, 4), np.uint8)
    x = 2
    for c in '¥₹₽₩Ł₺₱₦₫ÁÉÜÖİŞÇĄĘŹÑÅĞŐ':
        steps, up = lit(c, 1)
        art = face.paint(steps, 'steel')
        line[5 - up:5 - up + art.shape[0], x:x + art.shape[1]] = art
        x += art.shape[1] + 3
    rows.append(line[:, :x])
    page = Image.new('RGB', (max(a.shape[1] for a in rows) + 8, sum(a.shape[0] + 4 for a in rows) + 4), (44, 49, 72))
    y = 3
    for a in rows:
        im = Image.fromarray(a)
        page.paste(im, (4, y), im)
        y += a.shape[0] + 4
    page.resize((page.width * 2, page.height * 2), Image.NEAREST).save(out)


if __name__ == '__main__':
    preview(sys.argv[1]) if len(sys.argv) > 1 else main()
