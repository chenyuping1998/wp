"""QA: colour every mesh by its dominant bone (blend = mixed colour) over the
drawing, all slots side by side.  python design/cast_v6/viz_weights.py <who> <out.png>"""
import json, sys, colorsys
from pathlib import Path
import numpy as np
import cv2
from PIL import Image, ImageDraw
D = Path(__file__).resolve().parent
who, out = sys.argv[1], sys.argv[2]
rig = json.loads((D / 'out' / who / 'rig.base.json').read_text())
slots = [s['name'] for s in rig['slots']]
allnames = sorted({n for s in slots for n in json.load(open(D / 'out' / who / f'{s}.mesh.json'))['names']})
col = {n: np.array(colorsys.hsv_to_rgb((i * 0.618) % 1, 0.85, 1.0)) for i, n in enumerate(allnames)}
tiles = []
for s in slots:
  m = json.load(open(D / 'out' / who / f'{s}.mesh.json')); W = np.load(D / 'out' / who / f'{s}.weights.npy')
  V = np.asarray(m['verts']); T = np.asarray(m['tris'])
  C = W @ np.stack([col[n] for n in m['names']])
  img = np.asarray(Image.open(D / 'src' / who / f'{s}.png').convert('RGBA')).astype(float) / 255
  x0, y0 = V.min(0).astype(int) - 4; x1, y1 = V.max(0).astype(int) + 4
  can = np.zeros((y1 - y0, x1 - x0, 3))
  for a, b, c in T:
    pts = np.round((V[[a, b, c]] - (x0, y0)) * 4).astype(np.int32)
    cv2.fillConvexPoly(can, pts, tuple(((C[a] + C[b] + C[c]) / 3).tolist()), shift=2)
  base = img[y0:y1, x0:x1]
  grey = base[..., :3].mean(-1, keepdims=True)
  mix = (0.45 * grey + 0.55 * can) * base[..., 3:4] + 0.15 * (1 - base[..., 3:4])
  tiles.append((s, Image.fromarray((np.clip(mix, 0, 1) * 255).astype(np.uint8))))
H = max(t.height for _, t in tiles); scale = min(1.0, 900 / H)
tiles = [(s, t.resize((max(1, int(t.width * scale)), max(1, int(t.height * scale))))) for s, t in tiles]
W_ = sum(t.width for _, t in tiles) + 10 * len(tiles) + 220
sheet = Image.new('RGB', (W_, int(H * scale) + 30), (30, 30, 30)); dr = ImageDraw.Draw(sheet)
x = 0
for s, t in tiles:
  sheet.paste(t, (x, 25)); dr.text((x + 2, 5), s, fill=(255, 255, 0)); x += t.width + 10
for i, n in enumerate(allnames):
  c = tuple(int(v * 255) for v in col[n]); dr.rectangle([x, 25 + i * 16, x + 12, 37 + i * 16], fill=c); dr.text((x + 16, 25 + i * 16), n, fill=c)
sheet.save(out); print(out, sheet.size)
