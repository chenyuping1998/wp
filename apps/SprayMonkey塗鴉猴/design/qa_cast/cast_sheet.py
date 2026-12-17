"""Tile the frames of cast_poses.mjs into one contact sheet (written to the OS temp folder).
usage: python cast_sheet.py <poses.json> <cast_dir> <out.png> [--cols N] [--scale S]
"""
import json, os, sys
from PIL import Image, ImageDraw


def load_regions(cast_dir):
    """Atlas regions by name (same as design/preview/assemble_cast.py, inlined so the tool stands alone)."""
    meta = json.load(open(os.path.join(cast_dir, 'cast_atlas.json')))
    page = Image.open(os.path.join(cast_dir, 'cast_atlas.png')).convert('RGBA')
    out = {}
    for name, f in meta['frames'].items():
        fr = f['frame']
        im = page.crop((fr['x'], fr['y'], fr['x'] + fr['w'], fr['y'] + fr['h']))
        if f.get('rotated'):
            im = im.rotate(90, expand=True)
        out[name] = im
    # v9 (2026-11-25): the Blender form light twins
    # v9 (2026-11-25): the Blender form light twins live in the same sheet (<prefix>rim_*); --no-rim hides them
    if '--no-rim' in sys.argv:
        out = {k: v for k, v in out.items() if '_rim_' not in k}
    return out



def draw_quad(canvas, img, q):
    if q.get('mesh'):
        # a mesh: one affine per triangle, uv triangle -> world triangle, clipped to it
        iw, ih = img.size
        w, uvs, tris = q['w'], q['uvs'], q['tris']
        to = lambda x, y: ((x - S['x']) * scale, ch - (y - S['y']) * scale)
        for t in range(0, len(tris), 3):
            ids = tris[t:t + 3]
            src = [(uvs[2 * i] * iw, uvs[2 * i + 1] * ih) for i in ids]
            dst = [to(w[2 * i], w[2 * i + 1]) for i in ids]
            import numpy as np
            A = np.array([[dx, dy, 1] for dx, dy in dst]); bx = np.array([sx for sx, _ in src]); by = np.array([sy for _, sy in src])
            try:
                cx = np.linalg.solve(A, bx); cy = np.linalg.solve(A, by)
            except np.linalg.LinAlgError:
                continue
            # only the triangle's bounding box (output (x, y) is canvas (x + x0, y + y0))
            xs = [p[0] for p in dst]; ys = [p[1] for p in dst]
            x0, y0 = max(0, int(min(xs)) - 1), max(0, int(min(ys)) - 1)
            x1, y1 = min(cw, int(max(xs)) + 2), min(ch, int(max(ys)) + 2)
            if x1 <= x0 or y1 <= y0:
                continue
            coef = (cx[0], cx[1], cx[0] * x0 + cx[1] * y0 + cx[2], cy[0], cy[1], cy[0] * x0 + cy[1] * y0 + cy[2])
            layer = img.transform((x1 - x0, y1 - y0), Image.AFFINE, coef, resample=Image.BICUBIC)
            m = Image.new('L', (x1 - x0, y1 - y0), 0)
            ImageDraw.Draw(m).polygon([(px - x0, py - y0) for px, py in dst], fill=255)
            layer.putalpha(Image.fromarray(np.minimum(np.array(layer.getchannel('A')), np.array(m))))
            canvas.alpha_composite(layer, (x0, y0))
        return
    v = q['v']
    to = lambda x, y: ((x - S['x']) * scale, ch - (y - S['y']) * scale)
    bl, tl, tr = to(v[0], v[1]), to(v[2], v[3]), to(v[4], v[5])
    iw, ih = img.size
    m0, m1, m2 = (tr[0] - tl[0]) / iw, (bl[0] - tl[0]) / ih, tl[0]
    m3, m4, m5 = (tr[1] - tl[1]) / iw, (bl[1] - tl[1]) / ih, tl[1]
    det = m0 * m4 - m1 * m3
    inv = (m4 / det, -m1 / det, (m1 * m5 - m4 * m2) / det, -m3 / det, m0 / det, (m3 * m2 - m0 * m5) / det)
    canvas.alpha_composite(img.transform((cw, ch), Image.AFFINE, inv, resample=Image.BICUBIC))


a = sys.argv
P = json.load(open(a[1]))
regions = load_regions(a[2])
cols = int(a[a.index('--cols') + 1]) if '--cols' in a else 8
scale = float(a[a.index('--scale') + 1]) if '--scale' in a else 0.22
S = P['skeleton']
cw, ch = int(S['width'] * scale), int(S['height'] * scale)
rows = (len(P['frames']) + cols - 1) // cols
sheet = Image.new('RGB', (cw * cols, (ch + 14) * rows), (54, 54, 64))
d = ImageDraw.Draw(sheet)
for i, f in enumerate(P['frames']):
    canvas = Image.new('RGBA', (cw, ch), (0, 0, 0, 0))
    for q in f['quads']:
        img = regions.get(P['prefix'] + q['path']) or regions.get(P['prefix'] + q.get('attachment', ''))
        if img is None or q.get('alpha', 1) < 0.02:
            continue
        base_canvas = canvas
        if q.get('add'):
            canvas = Image.new('RGBA', (cw, ch), (0, 0, 0, 0))
        draw_quad(canvas, img, q)
        if q.get('add'):
            import numpy as np
            L = np.asarray(canvas).astype(np.float32)
            C = np.asarray(base_canvas).astype(np.float32)
            k = (L[..., 3:] / 255) * np.array(q.get('rgb', [1, 1, 1]), np.float32) * q.get('alpha', 1)
            C[..., :3] = np.clip(C[..., :3] + L[..., :3] * k, 0, 255)
            canvas = Image.fromarray(C.astype(np.uint8), 'RGBA')
        else:
            canvas = base_canvas
    x, y = (i % cols) * cw, (i // cols) * (ch + 14)
    sheet.paste(canvas, (x, y + 14), canvas)
    d.text((x + 3, y + 1), f['label'], fill=(255, 255, 255))
sheet.save(a[3]); print(a[3], sheet.size)
