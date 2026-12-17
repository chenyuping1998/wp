"""Pack the symbols' drawn acts and idles into ONE atlas (12-12, 「逐格圖片太多，上傳很久、進遊戲很卡」).

round2_symbols.py writes 23 single 70x70 webp per symbol (a01..a13 act, i01..i10 idle): 276 files, 276 requests
and 276 GPU textures. Reads unchanged drawings from the prior atlas on partial rebuilds.
Packs those, the compact touchdown drawings, and each symbol's resting art on the same 70x70 canvas (hh<code>a00, used
by the HTML panels), into symbolFrames/sym_frames.webp (lossless) + sym_frames.json, a pixi spritesheet whose frame
names ARE the old asset keys (hhH1a01 ...). Registered as type 'sprites', pixi-svelte spreads the frames into
loadedAssets under those names, so every lookup in the game is unchanged and the pixels are identical (no trim,
no rotation, 2 px transparent gutter).

Run after round2_symbols.py:  python design/cels/pack_symbol_frames.py   (it deletes the single files it packed)
"""
import json, os, sys
from pathlib import Path
from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from symbol_stop_cels import STOP_CODES, stop_frames

ROOT = os.path.join(os.path.dirname(__file__), '..', '..')
DIR = os.path.join(ROOT, 'static/assets/sprites/lootKnight/symbolFrames')
SYM = os.path.join(ROOT, 'static/assets/sprites/lootKnight/symbols')
CODES = ['H1', 'H2', 'H3', 'H4', 'H5', 'L1', 'L2', 'L3', 'L4', 'S', 'KILL', 'VS']
STILL = {'S': 'S', 'KILL': 'KILL', 'VS': 'VS'}
CELL, GAP, COLS = 70, 2, 16

def main(keep=False):
    names, imgs, packed = [], [], []
    atlas = Path(DIR) / 'sym_frames.webp'
    previous = Image.open(atlas).convert('RGBA') if atlas.exists() else None
    entries = json.loads(atlas.with_suffix('.json').read_text())['frames'] if previous else {}
    for code in CODES:
        still = Image.new('RGBA', (CELL, CELL), (0, 0, 0, 0))
        s = Image.open(os.path.join(SYM, f'{STILL.get(code, code)}.png')).convert('RGBA')
        still.paste(s, (14, 14))
        names.append(f'hh{code}a00'); imgs.append(still)
        for kind, n in (('a', 13), ('i', 10)):
            for i in range(1, n + 1):
                p = os.path.join(DIR, f'{code}_{kind}{i:02d}.webp')
                name = f'hh{code}{kind}{i:02d}'
                if os.path.exists(p):
                    im = Image.open(p).convert('RGBA')
                    packed.append(p)
                else:
                    f = entries[name]['frame']
                    im = previous.crop((f['x'], f['y'], f['x'] + CELL, f['y'] + CELL))
                assert im.size == (CELL, CELL), (name, im.size)
                names.append(name)
                imgs.append(im)
    for code in STOP_CODES:
        asset = Path(SYM) / f'{code}.png'
        if code == 'CAR':
            asset = Path(DIR).parent / 'car/car_rest.png'
        with Image.open(asset) as still:
            for name, drawing in stop_frames(code, still.convert('RGBA')):
                names.append(name)
                imgs.append(drawing)
    rows = -(-len(imgs) // COLS)
    W, H = COLS * (CELL + GAP), rows * (CELL + GAP)
    sheet = Image.new('RGBA', (W, H), (0, 0, 0, 0))
    frames = {}
    for k, (name, im) in enumerate(zip(names, imgs)):
        x, y = (k % COLS) * (CELL + GAP), (k // COLS) * (CELL + GAP)
        sheet.paste(im, (x, y))
        frames[name] = {'frame': {'x': x, 'y': y, 'w': CELL, 'h': CELL}, 'rotated': False, 'trimmed': False,
                        'spriteSourceSize': {'x': 0, 'y': 0, 'w': CELL, 'h': CELL}, 'sourceSize': {'w': CELL, 'h': CELL}}
    sheet.save(os.path.join(DIR, 'sym_frames.webp'), lossless=True, exact=True, quality=100, method=6)
    meta = {'image': 'sym_frames.webp', 'format': 'RGBA8888', 'size': {'w': W, 'h': H}, 'scale': '1'}
    json.dump({'frames': frames, 'meta': meta}, open(os.path.join(DIR, 'sym_frames.json'), 'w'), separators=(',', ':'))
    # check: every frame reads back identical
    back = Image.open(os.path.join(DIR, 'sym_frames.webp')).convert('RGBA')
    for name, im in zip(names, imgs):
        f = frames[name]['frame']
        assert back.crop((f['x'], f['y'], f['x'] + CELL, f['y'] + CELL)).tobytes() == im.tobytes(), name
    if not keep:
        for p in packed: os.remove(p)
    print(f'packed {len(imgs)} frames into {W}x{H} sym_frames.webp ({os.path.getsize(os.path.join(DIR, "sym_frames.webp")) // 1024} KB), removed {0 if keep else len(packed)} files')

if __name__ == '__main__':
    main(keep='--keep' in sys.argv)
