"""Where the head is on each framed symbol's body cut-out (2026-11-23).

    python design/qa_symbols/build_symbol_bodies.py [appDir] [--sheet out.png]

Writes src/game/symbolBodies.json, read by game/symbolBody.ts: per high/wild
symbol the head centre and radius, the neck (chin) line and the frame window,
all in the 512 px rig space. symbolBody.ts bends the body cut-out as a mesh
around these (head turn and nod about the neck, a fake-3D look that slides the
face more than the outline, a torso lean and breath pinned at the bottom and
at the window edges), and carries the parts that sit on the head along.

Found from the cut-out's alpha: the head is the top of the silhouette, its
centre the median of the row midpoints over the top rows, its radius half the
median row width there. OVERRIDES fixes the few the silhouette misleads
(a wide hat brim, hair, a hood). --sheet draws the circles on the art for a
look before trusting them (write it outside the project).
"""
import json, sys
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw

args = [a for a in sys.argv[1:] if not a.startswith('--')]
app = Path(args[0]) if args else Path(__file__).resolve().parents[2]
sheet_out = sys.argv[sys.argv.index('--sheet') + 1] if '--sheet' in sys.argv else None
manifest = json.loads((app / 'src/game/artBriefSymbols.json').read_text('utf8'))
theme = manifest['theme']
base = app / 'static/assets/artBriefSymbols'

# per theme, per symbol: corrections to the detected head {dx, dy, r} (px, 512 space)
OVERRIDES = {
    'spray': {},
    'gallery': {},
    'fjord': {},
}

def window_of(rig):
    poly = rig.get('polygon') or []
    if len(poly) < 6:
        return [0, 0, 512, 512]
    xs, ys = poly[0::2], poly[1::2]
    return [round(min(xs)), round(min(ys)), round(max(xs)), round(max(ys))]

out, drawn = {}, []
for sid, rig in manifest['rigs'].items():
    if rig['kind'] not in ('high', 'wild'):
        continue
    body = next((p for p in rig['parts'] if p['motion'] in ('none', 'awake') and ('_body' in p['file'] or '_subject' in p['file'])), None)
    if body is None:
        continue
    im = Image.open(base / body['file']).convert('RGBA')
    if im.size != (512, 512):
        im = im.resize((512, 512))
    a = np.array(im.getchannel('A')) > 40
    rows = np.where(a.any(axis=1))[0]
    top = int(rows[0])
    mids, widths = [], []
    for y in range(top + 12, min(512, top + 120)):
        xs = np.where(a[y])[0]
        if len(xs) < 4:
            continue
        mids.append((xs[0] + xs[-1]) / 2)
        widths.append(xs[-1] - xs[0])
    hx = float(np.median(mids))
    r = float(np.clip(np.median(widths[18:]) / 2 if len(widths) > 30 else np.median(widths) / 2, 70, 125))
    hy = top + 1.05 * r
    o = OVERRIDES.get(theme, {}).get(sid, {})
    hx += o.get('dx', 0); hy += o.get('dy', 0); r = o.get('r', r)
    neck = hy + 0.95 * r
    out[sid] = {'head': [round(hx, 1), round(hy, 1)], 'r': round(r, 1), 'neck': round(neck, 1), 'window': window_of(rig), 'part': body['file'].split('/')[-1]}
    drawn.append((sid, rig, out[sid]))

dst = app / 'src/game/symbolBodies.json'
dst.write_text(json.dumps({'theme': theme, 'built': '2026-11-23', 'bodies': out}, indent=1) + '\n', 'utf8')
print(dst, len(out), 'bodies')
for sid, _, b in drawn:
    print(f"  {sid:5s} head {b['head']} r {b['r']} neck {b['neck']} window {b['window']}")

if sheet_out:
    tiles = []
    for sid, rig, b in drawn:
        im = Image.open(base / rig['plate']).convert('RGBA').resize((512, 512))
        for p in rig['parts']:
            if p['motion'] != 'eyes':
                im.alpha_composite(Image.open(base / p['file']).convert('RGBA').resize((512, 512)))
        d = ImageDraw.Draw(im)
        (hx, hy), r = b['head'], b['r']
        d.ellipse([hx - r, hy - r, hx + r, hy + r], outline=(0, 255, 0, 255), width=4)
        d.line([hx - 1.3 * r, b['neck'], hx + 1.3 * r, b['neck']], fill=(255, 0, 255, 255), width=4)
        d.rectangle(b['window'], outline=(255, 255, 0, 255), width=3)
        d.text((10, 10), sid, fill=(255, 255, 255, 255))
        tiles.append(im.resize((256, 256)))
    cols = 4
    sh = Image.new('RGBA', (256 * cols, 256 * ((len(tiles) + cols - 1) // cols)), (30, 30, 30, 255))
    for i, t in enumerate(tiles):
        sh.paste(t, (256 * (i % cols), 256 * (i // cols)))
    sh.save(sheet_out)
    print(sheet_out)
