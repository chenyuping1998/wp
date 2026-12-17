"""Cut a symbol's painted subject into movable parts, from polygon outlines (system Python + Pillow):

    python tools/blender-fx/prep_parts.py <parts.json> <sprites dir> <out dir>

parts.json: { "h3": { "parts": [ { "name": "cork", "outline": [x, y, ...] (on a 256 px grid), "fill": "erase" | "inpaint" } ] } }
For each symbol it writes
  <name>_base.png          the subject with every part removed: erased to transparent, or (for something INSIDE
                           the object, like the brain in its jar) painted over with the colours around the hole
  <name>_part_<part>.png   that part alone, same canvas
so Blender can move the parts as separate cards over a base that has no ghost of them.
"""
import json, sys
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw, ImageFilter
from scipy.ndimage import gaussian_filter

SPEC, SRC, OUT = json.loads(Path(sys.argv[1]).read_text(encoding='utf-8')), Path(sys.argv[2]), Path(sys.argv[3])
OUT.mkdir(parents=True, exist_ok=True)
for name, spec in SPEC.items():
    src = next((SRC / f'{name}_subject.{e}' for e in ('webp', 'png') if (SRC / f'{name}_subject.{e}').exists()), None)
    if not src: print('skip', name); continue
    art = Image.open(src).convert('RGBA'); W, H = art.size; k = W / 256
    base = art.copy()
    for part in spec.get('parts', []):
        pts = [(part['outline'][i] * k, part['outline'][i + 1] * k) for i in range(0, len(part['outline']), 2)]
        mask = Image.new('L', (W, H), 0); ImageDraw.Draw(mask).polygon(pts, fill=255)
        soft = mask.filter(ImageFilter.GaussianBlur(max(1, k * 0.8)))
        piece = art.copy(); piece.putalpha(Image.fromarray((np.asarray(art.getchannel('A'), np.float32) * np.asarray(soft, np.float32) / 255).astype(np.uint8)))
        piece.save(OUT / f'{name}_part_{part["name"]}.png')
        grown = mask.filter(ImageFilter.MaxFilter(int(k * 3) | 1))
        if part.get('fill') == 'inpaint':
            # paint the hole with what surrounds it: repeated blurring of the picture with the hole masked out
            a = np.asarray(base, np.float32); hole = np.asarray(grown, np.float32)[..., None] / 255
            rgb, weight = a[..., :3] * (1 - hole), 1 - hole[..., 0]
            for radius in (k * 18, k * 9, k * 4):
                br = np.stack([gaussian_filter(rgb[..., c], radius) for c in range(3)], axis=2)
                bw = gaussian_filter(weight, radius)[..., None]
                fill = br / np.maximum(bw, 1e-4)
                rgb = a[..., :3] * (1 - hole) + fill * hole; weight = np.ones_like(weight)
            a[..., :3] = rgb; base = Image.fromarray(a.astype(np.uint8), 'RGBA')
        else:
            alpha = np.asarray(base.getchannel('A'), np.float32) * (1 - np.asarray(grown.filter(ImageFilter.GaussianBlur(k * 0.6)), np.float32) / 255)
            base.putalpha(Image.fromarray(alpha.astype(np.uint8)))
    base.save(OUT / f'{name}_base.png')
    print(name, [p['name'] for p in spec.get('parts', [])])
