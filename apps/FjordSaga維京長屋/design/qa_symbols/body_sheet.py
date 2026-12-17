"""Draw body_frames.mjs output as a contact sheet (write it outside the project).

    python design/qa_symbols/body_sheet.py <frames.json> <out.png> [--scale 0.5] [--diff]

--diff adds a row under each symbol with |frame - first frame| in red, to see
what the bend moved and catch tears at the window edges.
"""
import json
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

app = Path(__file__).resolve().parents[2]
base = app / 'static/assets/artBriefSymbols'
data = json.load(open(sys.argv[1], encoding='utf8'))
out = sys.argv[2]
scale = float(sys.argv[sys.argv.index('--scale') + 1]) if '--scale' in sys.argv else 0.5
diff = '--diff' in sys.argv
cache = {}


def img(f):
    if f not in cache:
        cache[f] = Image.open(base / f).convert('RGBA').resize((512, 512))
    return cache[f]


def mul(p, q):
    """2x3 affine p after q"""
    a, b, c, d, tx, ty = p
    A, B, C, D, TX, TY = q
    return [a * A + c * B, b * A + d * B, a * C + c * D, b * C + d * D, a * TX + c * TY + tx, b * TX + d * TY + ty]


def inv(m):
    a, b, c, d, tx, ty = m
    det = a * d - b * c
    return [d / det, -b / det, -c / det, a / det, (c * ty - d * tx) / det, (b * tx - a * ty) / det]


def draw_affine(canvas, im, m, alpha=1.0):
    i = inv(m)
    layer = im.transform((512, 512), Image.AFFINE, (i[0], i[2], i[4], i[1], i[3], i[5]), resample=Image.BICUBIC)
    if alpha < 1:
        layer.putalpha(layer.getchannel('A').point(lambda v: int(v * alpha)))
    canvas.alpha_composite(layer)


def draw_mesh(canvas, im, mesh, m):
    pos, uvs, tris = mesh['pos'], mesh['uvs'], mesh['tris']

    def world(k):
        x, y = pos[2 * k], pos[2 * k + 1]
        return (m[0] * x + m[2] * y + m[4], m[1] * x + m[3] * y + m[5])

    acc = np.zeros((512, 512, 4), np.uint8)
    src_a = np.array(im)
    for t in range(0, len(tris), 3):
        ids = tris[t:t + 3]
        src = [(uvs[2 * k] * 512, uvs[2 * k + 1] * 512) for k in ids]
        # a fully transparent triangle draws nothing
        sx = [int(s[0]) for s in src]; sy = [int(s[1]) for s in src]
        if src_a[max(0, min(sy)):min(512, max(sy) + 1), max(0, min(sx)):min(512, max(sx) + 1), 3].max(initial=0) == 0:
            continue
        dst = [world(k) for k in ids]
        A = np.array([[x, y, 1] for x, y in dst])
        try:
            cx = np.linalg.solve(A, np.array([s[0] for s in src]))
            cy = np.linalg.solve(A, np.array([s[1] for s in src]))
        except np.linalg.LinAlgError:
            continue
        # only the triangle's bounding box: output (x, y) is canvas (x + bx, y + by)
        xs = [p[0] for p in dst]; ys = [p[1] for p in dst]
        bx, by = max(0, int(min(xs)) - 1), max(0, int(min(ys)) - 1)
        ex, ey = min(512, int(max(xs)) + 2), min(512, int(max(ys)) + 2)
        if ex <= bx or ey <= by:
            continue
        coef = (cx[0], cx[1], cx[0] * bx + cx[1] * by + cx[2], cy[0], cy[1], cy[0] * bx + cy[1] * by + cy[2])
        layer = im.transform((ex - bx, ey - by), Image.AFFINE, coef, resample=Image.BICUBIC)
        mk = Image.new('L', (ex - bx, ey - by), 0)
        ImageDraw.Draw(mk).polygon([(x - bx, y - by) for x, y in dst], fill=255, outline=255)
        sel = np.array(mk) > 0
        region = acc[by:ey, bx:ex]
        region[sel] = np.array(layer)[sel]
    canvas.alpha_composite(Image.fromarray(acc))


def render(f):
    canvas = img(f['plate']).copy()
    content = Image.new('RGBA', (512, 512), (0, 0, 0, 0))
    for p in f['parts']:
        m = mul(f['group'], p['m'])
        if p.get('mesh'):
            draw_mesh(content, img(p['file']), p['mesh'], m)
        else:
            draw_affine(content, img(p['file']), m, p['alpha'])
    if f['polygon']:
        mk = Image.new('L', (512, 512), 0)
        ImageDraw.Draw(mk).polygon(list(zip(f['polygon'][0::2], f['polygon'][1::2])), fill=255)
        content.putalpha(Image.fromarray(np.minimum(np.array(content.getchannel('A')), np.array(mk))))
    canvas.alpha_composite(content)
    if f['frame']:
        canvas.alpha_composite(img(f['frame']))
    return canvas


cols = data['cols']
frames = data['frames']
rows = (len(frames) + cols - 1) // cols
T = int(512 * scale)
per = (T + 18) * (2 if diff else 1)
sheet = Image.new('RGBA', (cols * T, rows * per), (34, 34, 38, 255))
d = ImageDraw.Draw(sheet)
first = {}
for i, f in enumerate(frames):
    im = render(f)
    r, c = divmod(i, cols)
    y0 = r * per
    sheet.paste(im.resize((T, T)), (c * T, y0 + 18))
    d.text((c * T + 4, y0 + 3), f['label'], fill=(230, 230, 230, 255))
    if diff:
        arr = np.array(im).astype(int)
        if c == 0:
            first[f['id']] = arr
        dd = np.abs(arr - first[f['id']])[:, :, :3].sum(axis=2)
        vis = np.zeros((512, 512, 4), np.uint8)
        vis[:, :, 0] = np.clip(dd, 0, 255)
        vis[:, :, 3] = 255
        sheet.paste(Image.fromarray(vis).resize((T, T)), (c * T, y0 + 18 + T))
sheet.save(out)
print(out, sheet.size)
