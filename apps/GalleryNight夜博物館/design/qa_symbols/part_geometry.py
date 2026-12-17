"""Shape of every framed-symbol part, for build_symbol_spine.mjs (2026-11-23):

    python design/qa_symbols/part_geometry.py [appDir]

Writes design/qa_symbols/part_geometry.json: per rig id, per part file, the alpha bbox (512 px rig space), the
alpha centroid, and the reach from the part's pivot (the unit direction toward the far side of its ink and how far
the ink goes that way) — the line a soft part's bone chain runs along.
"""
import json
import sys
from pathlib import Path

import numpy as np
from PIL import Image

app = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(__file__).resolve().parents[2]
manifest = json.loads((app / 'src/game/artBriefSymbols.json').read_text('utf8'))
base = app / 'static/assets/artBriefSymbols'
out = {}
for sid, rig in manifest['rigs'].items():
    parts = {}
    for p in rig['parts']:
        im = Image.open(base / p['file']).convert('RGBA')
        if im.size != (512, 512):
            im = im.resize((512, 512))
        a = np.array(im.getchannel('A')) > 40
        ys, xs = np.where(a)
        if not len(xs):
            continue
        px, py = p['pivot']
        cx, cy = float(xs.mean()), float(ys.mean())
        d = np.array([cx - px, cy - py])
        n = float(np.hypot(*d))
        direction = (d / n).tolist() if n > 12 else [0.0, 1.0]
        # how far the ink reaches along that direction from the pivot
        proj = (xs - px) * direction[0] + (ys - py) * direction[1]
        reach = float(np.percentile(proj, 98))
        parts[p['file']] = {
            'bbox': [int(xs.min()), int(ys.min()), int(xs.max()), int(ys.max())],
            'centroid': [round(cx, 1), round(cy, 1)],
            'dir': [round(direction[0], 4), round(direction[1], 4)],
            'reach': round(max(reach, 30.0), 1),
        }
    out[sid] = parts
dst = Path(__file__).with_name('part_geometry.json')
dst.write_text(json.dumps(out, indent=1), 'utf8')
print(dst, sum(len(v) for v in out.values()), 'parts')
