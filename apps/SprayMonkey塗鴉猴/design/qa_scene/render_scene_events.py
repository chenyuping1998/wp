"""Check sheet for sceneEvents.json: pivots marked on frame 0, then each act at its peak.

    python design/qa_scene/render_scene_events.py [appDir] [mg|fg]

Composes the backdrop like SceneLife.svelte (plate + every part on its quad,
affine from TL/TR/BL) and applies the same transforms as src/game/sceneEvents.ts.
Output goes to the OS temp folder (previews are not kept in the project).
"""
import json
import math
import sys
import tempfile
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

APP = Path(sys.argv[1] if len(sys.argv) > 1 else Path(__file__).resolve().parents[2])
SCENE = sys.argv[2] if len(sys.argv) > 2 else 'mg'
base = APP / 'static/assets/artBriefMotion' / SCENE
meta = json.loads((base / 'scene.json').read_text(encoding='utf-8'))
values = np.fromfile(base / 'tracks.bin', dtype='<f4').reshape(meta['frames'], meta['stride'])
ev = json.loads((APP / 'src/game/sceneEvents.json').read_text(encoding='utf-8'))
acts = ev['scenes'].get(SCENE, [])
cache = {}


def img(p):
    if p not in cache:
        cache[p] = Image.open(base / p).convert('RGBA')
    return cache[p]


def quads(frame):
    out = {}
    for m in meta['meshes']:
        o, c = m['offset'], m['count']
        out[m['name']] = [values[frame, o:o + c].astype(float).copy(), float(values[frame, o + c])]
    return out


def curve(ch, u):
    if u <= 0 or u >= 1:
        return 0.0
    n = ch.get('cycles', 2)
    k, a = ch['kind'], ch['amp']
    if k == 'swing':
        return a * math.sin(2 * math.pi * n * u) * (1 - u) ** 1.6 * min(1, u * 10)
    if k == 'hold':
        e = lambda x: (lambda u: u * u * u * (u * (u * 6 - 15) + 10))(max(0, min(1, x)))
        return a * (e(u / 0.25) if u < 0.25 else 1 if u < 0.7 else 1 - e((u - 0.7) / 0.3))
    if k == 'pulse':
        return a * math.sin(math.pi * u) ** 2
    if k == 'beats':
        return a * max(0, math.sin(math.pi * n * u)) ** 2
    if k == 'flicker':
        return a * (1 if math.sin(math.pi * n * 2 * u) > 0.2 else 0) * (1 if u < 0.92 else 0)


def pivot_of(q, uv):
    v = q
    pu, pv = uv
    px = v[0] * (1 - pu) * (1 - pv) + v[2] * pu * (1 - pv) + v[4] * (1 - pu) * pv + v[6] * pu * pv
    py = v[1] * (1 - pu) * (1 - pv) + v[3] * pu * (1 - pv) + v[5] * (1 - pu) * pv + v[7] * pu * pv
    return px, py


def apply(Q, a, u):
    px, py = pivot_of(Q[a['pivot']['part']][0], a['pivot']['uv'])
    ch = a['channels']
    g = lambda k, d=0.0: curve(ch[k], u) if k in ch else d
    rot, dx, dy = g('rot'), g('dx'), g('dy')
    sx, sy, al = 1 + g('sx'), 1 + g('sy'), 1 + g('alpha')
    c, s = math.cos(rot), math.sin(rot)
    for name in a['parts']:
        q = Q[name][0]
        for j in range(0, len(q), 2):
            x, y = (q[j] - px) * sx, (q[j + 1] - py) * sy
            q[j], q[j + 1] = px + x * c - y * s + dx, py + x * s + y * c + dy
        Q[name][1] = max(0, min(1, Q[name][1] * al))


def compose(Q):
    canvas = Image.new('RGBA', tuple(meta['canvas']), (0, 0, 0, 255))
    for m in meta['meshes']:
        q, alpha = Q[m['name']]
        if alpha <= 0.01:
            continue
        im = img(m['image'])
        w, h = im.size
        tl, tr, bl = (q[0], q[1]), (q[2], q[3]), (q[4], q[5])
        a0, a1, a2 = (tr[0] - tl[0]) / w, (bl[0] - tl[0]) / h, tl[0]
        b0, b1, b2 = (tr[1] - tl[1]) / w, (bl[1] - tl[1]) / h, tl[1]
        det = a0 * b1 - a1 * b0
        if abs(det) < 1e-9:
            continue
        inv = (b1 / det, -a1 / det, (a1 * b2 - b1 * a2) / det, -b0 / det, a0 / det, (b0 * a2 - a0 * b2) / det)
        layer = im.transform(canvas.size, Image.AFFINE, inv, resample=Image.BILINEAR)
        if alpha < 0.999:
            layer.putalpha(layer.getchannel('A').point(lambda v: int(v * alpha)))
        canvas.alpha_composite(layer)
    return canvas


out_dir = Path(tempfile.gettempdir()) / 'scene_qa' / ev['theme']
out_dir.mkdir(parents=True, exist_ok=True)
Q0 = quads(0)
frame0 = compose(Q0)
d = ImageDraw.Draw(frame0)
for a in acts:
    px, py = pivot_of(Q0[a['pivot']['part']][0], a['pivot']['uv'])
    d.ellipse((px - 7, py - 7, px + 7, py + 7), outline=(255, 0, 255, 255), width=3)
    d.text((px + 9, py - 9), a['pivot']['part'], fill=(255, 0, 255, 255))
frame0.convert('RGB').resize((960, 540)).save(out_dir / f'{SCENE}_pivots.jpg', quality=88)
# each act at its peak (u where the summed channel magnitude is largest), cropped round its pivot
tiles = []
for a in acts:
    best = max((sum(abs(curve(c, u / 40)) for c in a['channels'].values()), u / 40) for u in range(1, 40))[1]
    Q = quads(0)
    apply(Q, a, best)
    px, py = pivot_of(Q0[a['pivot']['part']][0], a['pivot']['uv'])
    box = (int(px - 220), int(py - 220), int(px + 220), int(py + 220))
    rest = frame0.crop(box) if False else compose(quads(0)).crop(box)
    peak = compose(Q).crop(box)
    tile = Image.new('RGB', (880, 460), (30, 30, 36))
    tile.paste(rest.convert('RGB'), (0, 20))
    tile.paste(peak.convert('RGB'), (440, 20))
    ImageDraw.Draw(tile).text((4, 2), f"{', '.join(a['parts'])[:60]}  rest | peak u={best:.2f}", fill=(255, 255, 255))
    tiles.append(tile.resize((440, 230)))
if tiles:
    cols = 3
    sheet = Image.new('RGB', (440 * cols, 230 * ((len(tiles) + cols - 1) // cols)), (20, 20, 24))
    for i, t in enumerate(tiles):
        sheet.paste(t, ((i % cols) * 440, (i // cols) * 230))
    sheet.save(out_dir / f'{SCENE}_acts.jpg', quality=88)
print(out_dir)
