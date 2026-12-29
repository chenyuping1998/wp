"""render_pose.py <who> <quads.json> <out.png> [scale] — draw the runtime quads with the game's atlas crops
(the same pixels the game samples). Corners: computeWorldVertices order BL, UL, UR, BR (y up)."""
import json, sys, os
from PIL import Image, ImageDraw
APP = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..', '..'))
who, qf, out = sys.argv[1:4]
scale = float(sys.argv[4]) if len(sys.argv) > 4 else 0.35
d = os.path.join(APP, 'static/assets/castSpine43', who)
rig = json.load(open(os.path.join(d, 'cast.json')))
sheet = json.load(open(os.path.join(d, 'cast_atlas.json')))
page = Image.open(os.path.join(d, sheet['meta']['image'])).convert('RGBA')
prefix = rig['staticShift']['prefix']
frames = json.load(open(qf))
W, H = int(1000 * scale), int(1500 * scale)
OX, OY = 500, 1400  # world origin (feet) on the canvas, in rig units
tiles = []
for fr in frames:
    canvas = Image.new("RGBA", (W, H), tuple(int(v) for v in os.environ.get("BG", "226,228,235").split(",")) + (255,))
    for q in fr['quads']:
        f = sheet['frames'][prefix + q['name']]['frame']
        crop = page.crop((f['x'], f['y'], f['x'] + f['w'], f['y'] + f['h']))
        v = q['v']
        pts = [((v[i] + OX) * scale, (OY - v[i + 1]) * scale) for i in range(0, 8, 2)]
        # image corners: (0,h) bl, (w,h) br, (w,0) tr, (0,0) tl  -> affine from 3 points (bl, br, tl)
        (x0, y0), (x1, y1), _, (x3, y3) = pts  # BL, UL, UR, BR (spine RegionAttachment order)
        w, h = crop.size
        # dest = A*src + b ; solve inverse map for PIL (src = M*dest + c)
        import numpy as np
        src = np.array([[0, h], [0, 0], [w, h]], float)
        dst = np.array([[x0, y0], [x1, y1], [x3, y3]], float)
        A = np.c_[dst, np.ones(3)]
        mx = np.linalg.solve(A, src[:, 0]); my = np.linalg.solve(A, src[:, 1])
        layer = crop.transform((W, H), Image.AFFINE, (mx[0], mx[1], mx[2], my[0], my[1], my[2]), resample=Image.BILINEAR)
        canvas.alpha_composite(layer)
    dr = ImageDraw.Draw(canvas)
    dr.line([(0, OY * scale), (W, OY * scale)], fill=(200, 60, 60, 255))
    dr.text((4, 4), f"{fr['t']:.2f}s", fill=(0, 0, 0, 255))
    tiles.append(canvas)
cols = len(tiles)
S = Image.new('RGBA', (W * cols, H), 'white')
for i, t in enumerate(tiles): S.paste(t, (i * W, 0))
S.convert('RGB').save(out, quality=90)
print(out, S.size)
