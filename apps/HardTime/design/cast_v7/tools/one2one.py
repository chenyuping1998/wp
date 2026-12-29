"""one2one.py <out> who:x0,y0,x1,y1 ... -- 1:1 crops at rest + 0.44/0.60/0.72 s, light row and dark row."""
import sys, json
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
import render as R
from PIL import Image
D = Path(__file__).resolve().parents[1]
rows = []
for spec in sys.argv[2:]:
    spec, _, ts = spec.partition('@'); ts = [float(v) for v in ts.split(',')] if ts else [0.44, 0.6, 0.72]
    who, b = spec.split(':'); box = tuple(int(v) for v in b.split(','))
    fr = json.load(open(D / who / 'spine' / 'idle_frames.json')); lst = fr['clips']['idle']
    for bg in ((236, 226, 204), (27, 37, 70)):
        tiles = [Image.alpha_composite(Image.new('RGBA', Image.open(D / who / 'assembled.png').size, bg + (255,)), Image.open(D / who / 'assembled.png').convert('RGBA')).crop(box).convert('RGB')]
        for t in ts:
            tiles.append(R.render_frame(D / who / 'spine' / 'images', lst[round(t * fr['fps'])]['slots'], 1, box, bg=bg))
        rows.append(tiles)
w = sum(t.width + 6 for t in rows[0]); h = sum(r[0].height + 6 for r in rows)
o = Image.new('RGB', (w, h), 'white'); y = 0
for r in rows:
    x = 0
    for t in r: o.paste(t, (x, y)); x += t.width + 6
    y += r[0].height + 6
o.save(sys.argv[1]); print(o.size)
