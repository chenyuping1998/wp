"""The boss's puff of smoke without the library effect's white flash and its little stars (2027-01-01): only the cloud is kept,
and its first drawings, which were the flash, are the cloud coming up. Run once on the stock sheet.

    python design/clean_duel_poof.py
"""
import json
import sys
from pathlib import Path

import numpy as np
from PIL import Image
from scipy.ndimage import label

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from pixel_kit import replaced  # noqa: E402

PATH = HERE.parent / 'static/assets/sprites/lootKnight/fx/duel/boss_poof.webp'
meta = json.loads(PATH.with_suffix('.json').read_text(encoding='utf-8'))
sheet = np.asarray(Image.open(PATH).convert('RGBA')).copy()
names = list(meta['frames'])
boxes = [meta['frames'][n]['frame'] for n in names]
cells = [sheet[b['y']:b['y'] + b['h'], b['x']:b['x'] + b['w']].copy() for b in boxes]


def cloud(cell):
    solid = cell[..., 3] > 40
    parts, n = label(solid, np.ones((3, 3)))
    sizes = np.bincount(parts.ravel())
    out = cell.copy()
    for i in range(1, n + 1):
        if sizes[i] < 26:
            out[parts == i] = 0
    out[~solid] = 0
    out[solid & (out[..., 3] > 0), 3] = 255
    return out


if 'cleaned' in meta['meta']:
    sys.exit('already done')
clean = [cloud(c) for c in cells]
full = clean[4]
ys, xs = np.nonzero(full[..., 3])
cy, cx = ys.max(), (xs.min() + xs.max()) / 2
for k, size in ((0, 0.35), (1, 0.6), (2, 0.85)):
    h, w = clean[k].shape[:2]
    Y, X = np.mgrid[0:h, 0:w]
    iy, ix = np.round(cy + (Y - cy) / size).astype(int), np.round(cx + (X - cx) / size).astype(int)
    ok = (iy >= 0) & (iy < full.shape[0]) & (ix >= 0) & (ix < full.shape[1])
    made = np.zeros_like(clean[k])
    made[ok] = full[iy[ok], ix[ok]]
    clean[k] = made
for b, c in zip(boxes, clean):
    sheet[b['y']:b['y'] + b['h'], b['x']:b['x'] + b['w']] = c
art = Image.fromarray(sheet)
replaced(PATH, lambda to: art.save(to, lossless=True, exact=True, quality=100, method=6))
meta['meta']['cleaned'] = True
text = json.dumps(meta, separators=(',', ':'))
replaced(PATH.with_suffix('.json'), lambda to: to.write_text(text, encoding='utf-8'))
back = Image.new('RGBA', art.size, (40, 46, 70, 255))
back.alpha_composite(art)
if len(sys.argv) > 1:
    back.convert('RGB').save(sys.argv[1])
print('done', {(b['w'], b['h']) for b in boxes})
