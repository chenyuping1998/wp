"""Hero Squad 12-12: store the upscaled pixel sheets at one atlas px per drawn pixel in build/ (讀取太重、進遊戲卡).

The cels are drawn on an art-pixel grid and written blown up (castbig at 3 atlas px per art px, the car at 2): every
frame is exact k x k blocks. Decoded, those 28 sheets were 487 MB of the game's 650 MB of textures. This writes each
such sheet back at 1x and tells Pixi the sheet's resolution (meta.scale = 1/k), so every texture keeps its logical
size (frame / resolution); the game samples nearest (stateApp.ts TextureStyle.defaultOptions), and nearest from the
1x texel is the same colour as nearest from its k x k block, so the screen is unchanged. HeroPickCards draws the
frames itself from the JSON: it reads meta.artFactor (art px per atlas px), divided by k here, so its canvas scale
follows.

Runs on build/ only (static/ and the cel builders keep the k x sheets): `vite build` -> prune_build -> this.
A frame that is not exact blocks keeps its sheet as it is. Lossless webp (exact), so not one pixel changes.

python design/pack_pixel_1x.py [--dry]
"""

import json
import sys
from pathlib import Path

import numpy as np
from PIL import Image

APP = Path(__file__).resolve().parents[1]
BUILD = APP / 'build'
DRY = '--dry' in sys.argv
MAX_W = 2048
PAD = 2


def block_factor(a):
    for k in (6, 5, 4, 3, 2):
        if a.shape[0] % k or a.shape[1] % k:
            continue
        s = a[::k, ::k]
        if np.array_equal(np.repeat(np.repeat(s, k, 0), k, 1), a):
            return k
    return 1


def pack(sheet_json):
    doc = json.loads(sheet_json.read_text(encoding='utf-8'))
    if not (isinstance(doc, dict) and isinstance(doc.get('meta'), dict) and 'image' in doc['meta'] and isinstance(doc.get('frames'), dict)):
        return None
    if float(doc['meta'].get('scale', 1)) != 1:
        return None  # already packed
    image = sheet_json.parent / doc['meta']['image']
    if not image.exists():
        return None
    a = np.asarray(Image.open(image).convert('RGBA'))
    crops = {}
    for name, entry in doc['frames'].items():
        r = entry['frame']
        if entry.get('rotated') or entry.get('trimmed'):
            return None
        crops[name] = a[r['y']:r['y'] + r['h'], r['x']:r['x'] + r['w']]
    k = min(block_factor(c) for c in crops.values())
    if k == 1:
        return None
    # shelf-pack the 1x frames in the sheet's own order
    small = {n: c[::k, ::k] for n, c in crops.items()}
    x = y = row = 0
    place = {}
    for n, c in small.items():
        h, w = c.shape[:2]
        if x and x + w > MAX_W:
            x, y, row = 0, y + row + PAD, 0
        place[n] = (x, y)
        x += w + PAD
        row = max(row, h)
    W = max(px + small[n].shape[1] for n, (px, _) in place.items())
    H = max(py + small[n].shape[0] for n, (_, py) in place.items())
    out = np.zeros((H, W, 4), np.uint8)
    for n, (px, py) in place.items():
        c = small[n]
        out[py:py + c.shape[0], px:px + c.shape[1]] = c
        e = doc['frames'][n]
        e['frame'] = {'x': px, 'y': py, 'w': int(c.shape[1]), 'h': int(c.shape[0])}
        if 'spriteSourceSize' in e:
            e['spriteSourceSize'] = {'x': 0, 'y': 0, 'w': int(c.shape[1]), 'h': int(c.shape[0])}
        if 'sourceSize' in e:
            e['sourceSize'] = {'w': int(c.shape[1]), 'h': int(c.shape[0])}
    before = a.shape[0] * a.shape[1] * 4
    after = H * W * 4
    if not DRY:
        target = image.with_suffix('.webp')
        Image.fromarray(out, 'RGBA').save(target, 'WEBP', lossless=True, quality=100, method=6, exact=True)
        # the round trip must give the same pixels back
        assert np.array_equal(np.asarray(Image.open(target).convert('RGBA')), out), target
        if target != image:
            image.unlink()
        doc['meta']['image'] = target.name
        doc['meta']['size'] = {'w': W, 'h': H}
        doc['meta']['scale'] = repr(1 / k)
        if 'artFactor' in doc['meta']:
            doc['meta']['artFactor'] = doc['meta']['artFactor'] / k
        sheet_json.write_text(json.dumps(doc), encoding='utf-8')
    return k, before, after


def main():
    total_before = total_after = 0
    n = 0
    for sheet_json in sorted((BUILD / 'assets/sprites').rglob('*.json')):
        result = pack(sheet_json)
        if not result:
            continue
        k, before, after = result
        n += 1
        total_before += before
        total_after += after
    print(f"pack_pixel_1x{' (dry)' if DRY else ''}: {n} sheets at 1x, decoded {total_before / 1e6:.0f} MB -> {total_after / 1e6:.0f} MB")


if __name__ == '__main__':
    main()
