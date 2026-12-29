"""sheet.py <dir> <out.jpg> [t0 t1 step] [crop x0,y0,x1,y1] [cols] — frames nearest each time, labelled."""
import json, sys, os
from PIL import Image, ImageDraw
d, out = sys.argv[1], sys.argv[2]
t0, t1, step = (int(x) for x in (sys.argv[3:6] if len(sys.argv) > 5 else (0, 3000, 100)))
crop = tuple(int(v) for v in sys.argv[6].split(',')) if len(sys.argv) > 6 and sys.argv[6] != '-' else None
cols = int(sys.argv[7]) if len(sys.argv) > 7 else 6
idx = sorted(json.load(open(os.path.join(d, 'index.json'))))
picks = []
for t in range(t0, t1 + 1, step):
    m = min(idx, key=lambda x: abs(x - t)); picks.append(m)
ims = []
for m in picks:
    im = Image.open(os.path.join(d, (f'f_{m:05d}.jpg' if os.path.exists(os.path.join(d, f'f_{m:05d}.jpg')) else f'f_{m:06d}.jpg'))).convert('RGB')
    if crop: im = im.crop(crop)
    ims.append((m, im))
w, h = ims[0][1].size
sc = min(1.0, 1800 / (w * cols))
tw, th = int(w * sc), int(h * sc)
rows = (len(ims) + cols - 1) // cols
S = Image.new('RGB', (cols * tw, rows * (th + 18)), 'white')
dr = ImageDraw.Draw(S)
for i, (m, im) in enumerate(ims):
    x, y = (i % cols) * tw, (i // cols) * (th + 18)
    S.paste(im.resize((tw, th)), (x, y + 18)); dr.text((x + 4, y + 2), f'{m} ms', fill='black')
S.save(out, quality=85); print(out, S.size)
