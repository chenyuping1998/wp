"""The figures' act sheets (castbig/<who>_<act>), cleaned in place. 12-26, after Stake's "low quality asset".

    python -X utf8 design/clean_cast_sheets.py [who_act]

What the image generator left in them: green and grey dots along the outline and in the armour, the boss's orb half red
in `small`, speckled capes, the plume turning orange for a drawing, gold in the knight's face. Every drawing keeps its
canvas, its anchor and its name; the sheet is packed again. It can be run on its own output.
"""
import json
import sys
from pathlib import Path

import numpy as np
from PIL import Image
from scipy import ndimage as nd

sys.path.insert(0, str(Path(__file__).resolve().parent))
from build_cast_idle import crisp, is_, rgb  # noqa: E402
from pixel_kit import replaced  # noqa: E402

HERE = Path(__file__).resolve().parents[1] / 'static/assets/sprites/lootKnight/castbig'
REDS = ['681d36', '9c263d', 'd34242']
BLUES = ['2c3148', '3a425e', '293c65', '405988', '637796', 'a3b7c9', '535870']
SKIN = ['f3b98b', 'd38c6c']
GOLD = ['e6a64b', 'ffce73']
mask = lambda a, names: is_(a, [rgb(c) for c in names])
near = lambda m, n: np.rint(nd.uniform_filter(m.astype(float), n, mode='constant') * n * n)


def swap(a, where, table):
    out = a.copy()
    for frm, to in table:
        out[where & mask(a, [frm])] = (*rgb(to), 255)
    return out


def calm(a, where, turns=2):
    """a cape's shading without the speckle: each dot what most of the cloth round it is"""
    for _ in range(turns):
        votes = np.stack([near(mask(a, [c]), 5) + 0.5 * mask(a, [c]) for c in REDS])
        red = mask(a, REDS) & where & (near(mask(a, REDS), 5) > 12)
        best = votes.argmax(0)
        for i, c in enumerate(REDS):
            a[red & (best == i)] = (*rgb(c), 255)
    return a


def fix(who, act, i, a):
    h, w = a.shape[:2]
    y, x = np.mgrid[:h, :w]
    everywhere = np.ones((h, w), bool)
    # neither of them wears green
    a = swap(a, everywhere, [('7da17f', '637796'), ('507471', '637796'), ('304c49', '2c3148')])
    if who == 'driver':
        a = swap(a, near(mask(a, BLUES), 3) >= 4, [('a0918a', '637796'), ('a469a4', '637796'), ('7e4488', '405988')])
        if (act, i) in (('getup', 5), ('getup', 6), ('getup', 7), ('win_big', 26)):
            cloth = (near(mask(a, REDS + ['ed713e']), 5) >= 10) & (near(mask(a, SKIN + GOLD), 5) == 0)
            a = swap(a, cloth, [('ed713e', 'd34242')])
        if act == 'lose' and i >= 7:
            a = swap(a, (near(mask(a, SKIN), 7) >= 7) & (near(mask(a, BLUES), 3) == 0), [('e6a64b', 'd38c6c'), ('ffce73', 'f3b98b')])
        if (act, i) == ('win_big', 10):
            # the cape came out from behind the shield like a board
            a[(x > 124) & (y < 149 + (x - 126) * 1.0) & (y > 146) & (mask(a, REDS) | mask(a, ['151321']))] = 0
            a = calm(a, (x > 118) & (y > 145), 3)
        if act == 'flourish' and i in (9, 10, 13):
            a = calm(a, y > 110)
    else:
        if act == 'small' and 9 <= i <= 13:
            a = swap(a, ((y < 72) & (x < 84)) | ((y < 57) & (x < 96)), [('d34242', '7e4488'), ('9c263d', '562b60'), ('681d36', '38203c')])
            a = swap(a, (x < 46) & (y < 128), [('d34242', '7e4488'), ('9c263d', '7e4488'), ('681d36', '562b60')])
        if act == 'small' and i in (12, 13):
            a = swap(a, (x > 100) & (x < 133) & (y > 76) & (y < 104), [('e6a64b', 'd38c6c'), ('ffce73', 'f3b98b')])
        if (act, i) == ('small', 9):
            a = swap(a, (x > 66) & (x < 93) & (y > 94) & (y < 114), [('d38c6c', 'a0918a'), ('ad6552', '747486'), ('f3b98b', 'd4c4a9')])
        if act == 'win_big' and 4 <= i <= 9:
            a = calm(a, (y > 118) & ((x < 62) | (x > 100)), 3)
    return crisp(a)


def main():
    out, only = HERE, sys.argv[1] if len(sys.argv) > 1 else ''
    for path in sorted(HERE.glob(f'{only}*.json')):
        who, act = path.stem.split('_', 1)
        meta = json.loads(path.read_text('utf-8'))
        sheet = Image.open(HERE / meta['meta']['image']).convert('RGBA')
        drawings = []
        for i, (name, f) in enumerate(meta['frames'].items()):
            r, s = f['frame'], f['spriteSourceSize']
            cel = Image.new('RGBA', (f['sourceSize']['w'], f['sourceSize']['h']))
            cel.paste(sheet.crop((r['x'], r['y'], r['x'] + r['w'], r['y'] + r['h'])), (s['x'], s['y']))
            a = fix(who, act, i, np.array(cel))
            solid = np.nonzero(a[..., 3])
            x0, x1, y0, y1 = solid[1].min(), solid[1].max() + 1, solid[0].min(), solid[0].max() + 1
            drawings.append((name, f, Image.fromarray(a[y0:y1, x0:x1]), x0, y0))
        # shelves, the tallest first
        place, px, py, row, wide = {}, 0, 0, 0, 0
        for name, _, cel, _, _ in sorted(drawings, key=lambda d: -d[2].height):
            if px + cel.width > 1600:
                px, py, row = 0, py + row + 2, 0
            place[name] = (px, py)
            px, row = px + cel.width + 2, max(row, cel.height)
            wide = max(wide, px - 2)
        packed = Image.new('RGBA', (wide, py + row))
        frames = {}
        for name, f, cel, x0, y0 in drawings:
            packed.paste(cel, place[name])
            frames[name] = {**f, 'frame': {'x': place[name][0], 'y': place[name][1], 'w': cel.width, 'h': cel.height}, 'trimmed': True,
                            'spriteSourceSize': {'x': int(x0), 'y': int(y0), 'w': cel.width, 'h': cel.height}}
        meta['frames'] = frames
        meta['meta']['size'] = {'w': packed.width, 'h': packed.height}
        replaced(out / meta['meta']['image'], lambda p: packed.save(p, 'WEBP', lossless=True, quality=100, method=6, exact=True))
        replaced(out / path.name, lambda p: p.write_text(json.dumps(meta), 'utf-8'))
        print(path.stem, len(frames), sheet.size, '->', packed.size)


if __name__ == '__main__':
    main()
