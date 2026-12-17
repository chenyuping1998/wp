"""Dense contact sheets of the mascot's moves, from the frames mascot-rig already computed.

usage: python tools/mascot-rig/py/sheet.py <built dir> <layers dir> <out.png> <anim[,anim...]> [frames per move=8] [s=0.5]
Reuses tools/mascot-rig/py/render.py's rasterizer (everything above its contact-sheet section).
"""
import json, os, sys
from pathlib import Path
D = Path(__file__).resolve().parent
ARGV = list(sys.argv)
WORK = Path(sys.argv[1]) / '_work'
LAYERS = Path(sys.argv[2])
out_png, names = sys.argv[3], sys.argv[4].split(',')
per = int(sys.argv[5]) if len(sys.argv) > 5 and sys.argv[5].isdigit() else 8
src = (D / 'render.py').resolve().read_text(encoding='utf-8')
src = src[:src.index('if "--stills" in args:')]
sys.argv = ['render.py', str(WORK), str(LAYERS), str(WORK.parent)]
exec(compile(src, 'render.py', 'exec'))
meta = json.load(open(WORK / 'meta.json', encoding='utf-8'))
rows = []
for name in names:
    seg = next((s for s in meta['segments'] if s['anim'] == name), None)
    if seg is None: raise SystemExit(f'no segment {name}')
    picks = [seg['start'] + round(i * (seg['n'] - 1) / (per - 1)) for i in range(per)]
    rows.append([render(i) for i in picks])
w, h = rows[0][0].size
S = float(next((a[2:] for a in ARGV if a.startswith("s=")), 0.5))
sheet = Image.new('RGB', (int(w * S) * per, int(h * S) * len(rows)), (20, 20, 24))
for r, row in enumerate(rows):
    for c, im in enumerate(row):
        sheet.paste(im.resize((int(w * S), int(h * S)), Image.LANCZOS), (c * int(w * S), r * int(h * S)))
sheet.save(out_png)
print(out_png, sheet.size)
