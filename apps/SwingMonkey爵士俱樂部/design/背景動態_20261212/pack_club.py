"""Pack the 2026-12-12 club backdrop delivery into the game.

  delivery/bg_<v>_far.png + the props that never move  ->  sushiBackground/bg_<v>.png
  every prop that moves, the band cels, the mirror-ball cels  ->  clubProps/club_<v>.webp
  where each piece sits on the 1920x1080 plate              ->  src/game/clubProps.json

Rerun after a new delivery:  python design/背景動態_20261212/pack_club.py
"""
import glob
import json
import os
import shutil

from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
APP = os.path.abspath(os.path.join(HERE, '..', '..'))
DEL = os.path.join(HERE, 'delivery')
BG_OUT = os.path.join(APP, 'static', 'assets', 'sprites', 'sushiBackground')
ATLAS_OUT = os.path.join(APP, 'static', 'assets', 'sprites', 'clubProps')
JSON_OUT = os.path.join(APP, 'src', 'game', 'clubProps.json')
BACKUP = os.path.join(APP, 'design', 'source', 'backgrounds', '_pre_20261212')

layout = json.load(open(os.path.join(DEL, 'layout.json'), encoding='utf-8'))
ORDER = layout['layer_order_back_to_front']
BOUNDS = layout['bounds']

# baked into the plate: they never move and nothing that moves passes behind them
BAKED = {'tieback', 'palm', 'sconce', 'table', 'mirror_mount', 'spot_mount'}
# drawn by the cels, not by a layer
BY_CELS = {'band', 'mirrorball'}
# the moving layers, back to front (neon_off sits under the lit segments)
MOVING = [n for n in ORDER if n not in BAKED and n not in BY_CELS and not n.startswith('neon_')]
NEON = ['neon_sax', 'neon_note1', 'neon_note2', 'neon_note3']
CEL_MODES = {'band_idle': 12, 'band_win': 15, 'band_big': 16, 'mirrorball': 12}


def pack(pieces, width=2048, pad=2):
    """shelf packer: pieces = [(name, image)] -> placements, atlas size"""
    pieces = sorted(pieces, key=lambda p: -p[1].height)
    x = y = shelf = 0
    placed = {}
    for name, im in pieces:
        if x + im.width > width:
            x, y, shelf = 0, y + shelf + pad, 0
        placed[name] = (x, y, im.width, im.height)
        x += im.width + pad
        shelf = max(shelf, im.height)
    return placed, (width, y + shelf)


def main():
    os.makedirs(ATLAS_OUT, exist_ok=True)
    os.makedirs(BACKUP, exist_ok=True)
    meta = {'canvas': layout['canvas'], 'pivots': layout['pivots_xy'], 'variants': {}}
    for v in ('base', 'feature'):
        old = os.path.join(BG_OUT, f'bg_{v}.png')
        if os.path.exists(old) and not os.path.exists(os.path.join(BACKUP, f'bg_{v}.png')):
            shutil.copy2(old, BACKUP)

        plate = Image.open(os.path.join(DEL, f'bg_{v}_far.png')).convert('RGBA')
        for n in ORDER:
            if n in BAKED:
                plate.alpha_composite(Image.open(os.path.join(DEL, f'bg_{v}_obj_{n}.png')).convert('RGBA'))
        plate.convert('RGB').save(old, optimize=True)

        pieces, where = [], {}
        layer_names = MOVING + ['neon_off'] + NEON
        for n in layer_names:
            src = f'bg_{v}_{n}.png' if n.startswith('neon_') else f'bg_{v}_obj_{n}.png'
            im = Image.open(os.path.join(DEL, src)).convert('RGBA')
            box = im.getbbox()
            pieces.append((n, im.crop(box)))
            where[n] = list(box[:2])

        bx, by, _, _ = layout['band_crop_xywh']
        mx, my, _, _ = layout['mirrorball_crop_xywh']
        cels = {}
        for mode, count in CEL_MODES.items():
            files = sorted(glob.glob(os.path.join(DEL, v, f'{mode}_*.png')))
            assert len(files) == count, (v, mode, len(files))
            ims = [Image.open(f).convert('RGBA') for f in files]
            union = ims[0].getbbox()
            for im in ims[1:]:
                b = im.getbbox()
                union = (min(union[0], b[0]), min(union[1], b[1]), max(union[2], b[2]), max(union[3], b[3]))
            ox, oy = (bx, by) if mode.startswith('band') else (mx, my)
            cels[mode] = {'x': ox + union[0], 'y': oy + union[1], 'frames': []}
            for i, im in enumerate(ims):
                name = f'{mode}_{i + 1:02d}'
                pieces.append((name, im.crop(union)))
                cels[mode]['frames'].append(name)

        placed, size = pack(pieces)
        atlas = Image.new('RGBA', size, (0, 0, 0, 0))
        lookup = dict(pieces)
        for name, (x, y, w, h) in placed.items():
            atlas.paste(lookup[name], (x, y))
        atlas.save(os.path.join(ATLAS_OUT, f'club_{v}.webp'), quality=90, method=6)

        meta['variants'][v] = {
            'atlas': list(size),
            'frames': placed,
            'layers': {n: where[n] for n in layer_names},
            'cels': cels,
        }
        kb = os.path.getsize(os.path.join(ATLAS_OUT, f'club_{v}.webp')) // 1024
        print(f'{v}: plate ok, atlas {size[0]}x{size[1]} {kb} KB, {len(pieces)} pieces')

    meta['order'] = MOVING + ['neon_off'] + NEON
    json.dump(meta, open(JSON_OUT, 'w', encoding='utf-8'), indent=1)
    print('wrote', JSON_OUT)


if __name__ == '__main__':
    main()
