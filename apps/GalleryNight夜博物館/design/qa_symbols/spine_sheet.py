"""Contact sheet of the Spine symbols (2026-11-23; write it outside the project):

    node design/qa_cast/cast_poses.mjs static/assets/symbolSpine/<id>.json <poses.json> win@0,0.2,... [idle@...]
    python design/qa_symbols/spine_sheet.py <poses.json> [more.json ...] <out.png> [--scale 0.5]

cast_poses.mjs poses the skeleton on the game's own vendored Spine 4.3 runtime (physics on); this draws every
region and mesh from static/assets/artBriefSymbols/<path>.png. One row per poses file.
"""
import json
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

app = Path(__file__).resolve().parents[2]
base = app / 'static/assets/artBriefSymbols'
args = [a for a in sys.argv[1:] if not a.startswith('--')]
scale = float(sys.argv[sys.argv.index('--scale') + 1]) if '--scale' in sys.argv else 0.5
if '--scale' in sys.argv:
    args = [a for a in args if a != sys.argv[sys.argv.index('--scale') + 1]]
inputs, out = args[:-1], args[-1]
cache = {}


def tex(name):
    if name not in cache:
        cache[name] = Image.open(base / f'{name}.png').convert('RGBA').resize((512, 512))
    return cache[name]


def to_img(x, y):
    return (x + 256, 256 - y)


def tri(canvas, im, src, dst):
    A = np.array([[x, y, 1] for x, y in dst])
    try:
        cx = np.linalg.solve(A, np.array([s[0] for s in src]))
        cy = np.linalg.solve(A, np.array([s[1] for s in src]))
    except np.linalg.LinAlgError:
        return
    xs = [p[0] for p in dst]; ys = [p[1] for p in dst]
    x0, y0 = max(0, int(min(xs)) - 1), max(0, int(min(ys)) - 1)
    x1, y1 = min(512, int(max(xs)) + 2), min(512, int(max(ys)) + 2)
    if x1 <= x0 or y1 <= y0:
        return
    coef = (cx[0], cx[1], cx[0] * x0 + cx[1] * y0 + cx[2], cy[0], cy[1], cy[0] * x0 + cy[1] * y0 + cy[2])
    layer = im.transform((x1 - x0, y1 - y0), Image.AFFINE, coef, resample=Image.BICUBIC)
    m = Image.new('L', (x1 - x0, y1 - y0), 0)
    ImageDraw.Draw(m).polygon([(px - x0, py - y0) for px, py in dst], fill=255, outline=255)
    layer.putalpha(Image.fromarray(np.minimum(np.array(layer.getchannel('A')), np.array(m))))
    canvas.alpha_composite(layer, (x0, y0))


def render(frame):
    canvas = Image.new('RGBA', (512, 512), (34, 34, 38, 255))
    for q in frame['quads']:
        im = tex(q['path'])
        alpha = q.get('alpha', 1)
        if alpha < 0.02:
            continue
        if q.get('add'):
            # additive slot (the Blender form light): drawn on a black layer, then added, tinted
            layer = Image.new('RGBA', (512, 512), (0, 0, 0, 0))
            draw_into(layer, im, q)
            L = np.asarray(layer).astype(np.float32)
            rgb = np.array(q.get('rgb', [1, 1, 1]), np.float32)
            C = np.asarray(canvas).astype(np.float32)
            C[..., :3] = np.clip(C[..., :3] + L[..., :3] * (L[..., 3:] / 255) * rgb * alpha, 0, 255)
            canvas = Image.fromarray(C.astype(np.uint8), 'RGBA')
            continue
        if alpha < 0.99:
            im = im.copy(); im.putalpha(im.getchannel('A').point(lambda v: int(v * alpha)))
        draw_into(canvas, im, q)
    return canvas


def draw_into(canvas, im, q):
    if True:
        if q.get('mesh'):
            w, uvs, tris = q['w'], q['uvs'], q['tris']
            for t in range(0, len(tris), 3):
                ids = tris[t:t + 3]
                tri(canvas, im, [(uvs[2 * i] * 512, uvs[2 * i + 1] * 512) for i in ids], [to_img(w[2 * i], w[2 * i + 1]) for i in ids])
        else:
            v = q['v']
            bl, ul, ur, br = [to_img(v[k], v[k + 1]) for k in (0, 2, 4, 6)]
            tri(canvas, im, [(0, 512), (0, 0), (512, 0)], [bl, ul, ur])
            tri(canvas, im, [(0, 512), (512, 0), (512, 512)], [bl, ur, br])


rows = []
for f in inputs:
    data = json.load(open(f, encoding='utf8'))
    rows.append(data['frames'])
T = int(512 * scale)
cols = max(len(r) for r in rows)
sheet = Image.new('RGBA', (cols * T, len(rows) * (T + 16)), (20, 20, 24, 255))
d = ImageDraw.Draw(sheet)
for r, frames in enumerate(rows):
    for c, fr in enumerate(frames):
        sheet.paste(render(fr).resize((T, T)), (c * T, r * (T + 16) + 16))
        d.text((c * T + 3, r * (T + 16) + 2), fr['label'], fill=(230, 230, 230, 255))
sheet.save(out)
print(out, sheet.size)
