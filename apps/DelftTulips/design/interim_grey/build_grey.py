"""Obsidian Sun interim art (house rule D5, 2026-11-12): every image inherited from Dragon Tide is
turned to greyscale in place, so no jade/gold Dragon Tide colour stays on screen until the new
painted art arrives. Alpha, size and file format are kept (atlas regions stay valid).

Run once after the fork; re-running is harmless (grey stays grey). Real art replaces each file.
  /Applications/anaconda3/bin/python3 design/interim_grey/build_grey.py
"""
import json, pathlib
from PIL import Image

APP = pathlib.Path(__file__).resolve().parents[2]
ROOTS = [APP / 'static/assets/sprites', APP / 'static/assets/spines']
done = []
for root in ROOTS:
    for p in sorted(root.rglob('*')):
        if p.suffix.lower() not in ('.png', '.webp', '.jpg', '.jpeg'):
            continue
        im = Image.open(p)
        mode = im.mode
        rgba = im.convert('RGBA')
        r, g, b, a = rgba.split()
        lum = Image.merge('RGB', (r, g, b)).convert('L')
        out = Image.merge('RGBA', (lum, lum, lum, a))
        if p.suffix.lower() in ('.jpg', '.jpeg'):
            out.convert('RGB').save(p, quality=90)
        elif p.suffix.lower() == '.webp':
            out.save(p, lossless=True)
        else:
            out.save(p, optimize=True)
        done.append(str(p.relative_to(APP)))
(APP / 'design/interim_grey/manifest.json').write_text(json.dumps({'greyed': done}, indent=1))
print(f'greyed {len(done)} images')
