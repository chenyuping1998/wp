"""Hero Squad 12-12: one atlas per symbol act instead of one file per drawing (上傳太久、讀取太多檔).

The symbol acts were registered one drawing per key (463 files: hsL1f2..f14, hsIdleH1f1..f12, hhWildPennant2..,
...). This packs every run of keys `<prefix><n>` that point into a symbolFrames/ folder into one sheet,
symbolFrames/sheets/<prefix>.json + .webp, with each frame NAMED BY ITS OLD KEY, and registers the sheet as
pixi-svelte's `sprites` type: its loader spreads a sheet's textures into loadedAssets by frame name
(packages/pixi-svelte assetLoad.ts `sprites: rawAsset.textures`), so every `loadedAssets[key]` the game reads
is still there, and nothing that draws them changes. Frames keep their size, no anchor (as the single files
had none), 2 px transparent gutters; lossless webp, exact.

The single files stay in static/ (the cel builders write them); prune_build drops them from build/ since the
code no longer names them. Rerun this after design/cels/build_hero_cels.py rewrites any symbol frame.

python design/pack_symbol_frames.py
"""

import json
import re
from collections import OrderedDict
from pathlib import Path

import numpy as np
from PIL import Image

APP = Path(__file__).resolve().parents[1]
STATIC = APP / 'static'
REGISTRIES = [APP / 'src/game/assets.ts', APP / 'src/game/assetsBounty.ts']
LINE = re.compile(
    r"^\t(?P<key>[A-Za-z][A-Za-z0-9_]*?)(?P<n>\d+): \{ type: 'sprite', src: new URL\('\.\./\.\./(?P<path>assets/sprites/(?P<game>[A-Za-z]+)/symbolFrames/[^']+)', import\.meta\.url\)\.href, preload: (?P<pre>false|true) \},(?P<tail>[^\n]*)$",
    re.M,
)
MAX_W = 2048
PAD = 2


def pack_group(game, prefix, items):
    crops = OrderedDict()
    for key, path in items:
        crops[key] = np.asarray(Image.open(STATIC / path).convert('RGBA'))
    x = y = row = 0
    place = {}
    for k, c in crops.items():
        h, w = c.shape[:2]
        if x and x + w > MAX_W:
            x, y, row = 0, y + row + PAD, 0
        place[k] = (x, y)
        x += w + PAD
        row = max(row, h)
    W = max(px + crops[k].shape[1] for k, (px, _) in place.items())
    H = max(py + crops[k].shape[0] for k, (_, py) in place.items())
    out = np.zeros((H, W, 4), np.uint8)
    frames = OrderedDict()
    for k, (px, py) in place.items():
        c = crops[k]
        h, w = c.shape[:2]
        out[py:py + h, px:px + w] = c
        frames[k] = {'frame': {'x': px, 'y': py, 'w': w, 'h': h}, 'rotated': False, 'trimmed': False,
                     'spriteSourceSize': {'x': 0, 'y': 0, 'w': w, 'h': h}, 'sourceSize': {'w': w, 'h': h}}
    folder = STATIC / f'assets/sprites/{game}/symbolFrames/sheets'
    folder.mkdir(parents=True, exist_ok=True)
    image = folder / f'{prefix}.webp'
    Image.fromarray(out, 'RGBA').save(image, 'WEBP', lossless=True, quality=100, method=6, exact=True)
    back = np.asarray(Image.open(image).convert('RGBA'))
    for k, (px, py) in place.items():
        c = crops[k]
        assert np.array_equal(back[py:py + c.shape[0], px:px + c.shape[1]], c), k
    doc = {'frames': frames, 'meta': {'image': image.name, 'size': {'w': W, 'h': H}, 'scale': '1',
                                      'note': 'pack_symbol_frames.py: one frame per former registry key'}}
    (folder / f'{prefix}.json').write_text(json.dumps(doc), encoding='utf-8')
    return f'assets/sprites/{game}/symbolFrames/sheets/{prefix}.json'


def main():
    total = 0
    for registry in REGISTRIES:
        text = registry.read_text(encoding='utf-8')
        groups = OrderedDict()
        for m in LINE.finditer(text):
            groups.setdefault((m['game'], m['key']), []).append(m)
        if not groups:
            continue
        for (game, prefix), matches in groups.items():
            items = [(m['key'] + m['n'], m['path']) for m in matches]
            sheet = pack_group(game, prefix, items)
            preload = 'true' if any(m['pre'] == 'true' for m in matches) else 'false'
            entry = (f"\t{prefix}Sheet: {{ type: 'sprites', src: new URL('../../{sheet}', import.meta.url).href, preload: {preload} }}, "
                     f"// 12-12 pack_symbol_frames.py: {len(items)} drawings, frames named {items[0][0]}..{items[-1][0]}")
            # the group's first line becomes the sheet, the rest go
            first = True
            for m in matches:
                text = text.replace(m.group(0), entry if first else '\x00', 1)
                first = False
            total += len(items)
        text = re.sub(r'^\x00\n', '', text, flags=re.M)
        registry.write_text(text, encoding='utf-8')
        print(f'{registry.name}: {len(groups)} sheets')
    print(f'packed {total} drawings')


if __name__ == '__main__':
    main()
