"""QA: joint close-ups at the key frames of each reaction (rest, deepest load,
strike, hold), as the game draws them (sim.mjs = the game's CastDirector,
render.py's Pixi-equivalent rasteriser), on a light and a dark ground.

  python design/cast_v6/qa_zoom.py <who> <outdir>
"""
import json, subprocess, sys
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw
D = Path(__file__).resolve().parent
sys.path.insert(0, str(D))
from render import load_tex, render_frame

who, out = sys.argv[1], Path(sys.argv[2]); out.mkdir(parents=True, exist_ok=True)
ONLY = sys.argv[3].split(',') if len(sys.argv) > 3 else None
MAXH = int(sys.argv[4]) if len(sys.argv) > 4 else 150
REG = {
  'prisoner': {'capL': (300, 400, 420, 500), 'capR': (680, 390, 800, 500), 'head': (430, 150, 650, 450), 'shoulderL': (250, 380, 450, 600), 'shoulderR': (640, 360, 840, 600),
               'arms': (270, 520, 800, 790), 'towel': (600, 360, 820, 870), 'hips': (400, 860, 680, 1140),
               'knees': (340, 1240, 760, 1480), 'feet': (260, 1600, 840, 1790)},
  'warden': {'batJoint': (150, 330, 420, 700), 'head': (370, 50, 620, 420), 'batArm': (60, 200, 470, 720), 'shoulderR': (600, 340, 860, 600),
             'elbowR': (700, 680, 880, 880), 'handR': (700, 860, 880, 1090), 'cord': (550, 330, 720, 780),
             'belt': (290, 700, 640, 980), 'crotch': (380, 960, 620, 1180), 'knees': (260, 1250, 760, 1500),
             'feet': (230, 1680, 840, 1880)},
}[who]
if ONLY: REG = {k: v for k, v in REG.items() if k in ONLY}
KEYS = {'win': [0.28, 0.40, 0.56], 'winBig': [0.24, 0.34, 1.10], 'trigger': [0.30, 0.46, 1.30], 'wild': [0.12, 0.24, 0.40]}
rig = D / 'out' / who
frames = []
labels = []
tmp = out / f'_{who}.json'
for ev, ts in KEYS.items():
  subprocess.run(['node', str(D / 'sim.mjs'), str(rig), str(tmp), '--fps', '60', '--dur', str(max(ts) + 0.02), '--events', f'{ev}@0.0'],
                 check=True, capture_output=True)
  data = json.loads(tmp.read_text())
  if not frames:
    frames.append(data['frames'][0]); labels.append('rest')
  for t in ts:
    f = min(data['frames'], key=lambda f: abs(f['t'] - t)); frames.append(f); labels.append(f'{ev}@{t:.2f}')
tmp.unlink()
header = data['header']
texs = [load_tex(rig / f"{h['name']}.png", 1.0) for h in header]
for bgname, bg in (('dark', (40, 42, 48)), ('light', (232, 229, 221))):
  rows = []
  for name, (x0, y0, x1, y1) in REG.items():
    s = min(4.0, MAXH / (y1 - y0), MAXH * 1.5 / (x1 - x0))
    tiles = [Image.fromarray(render_frame(f['slots'], header, texs, (x0, y0, x1, y1), s, bg)) for f in frames]
    w, h = tiles[0].size
    row = Image.new('RGB', (len(tiles) * (w + 4) + 90, h + 4), (20, 20, 20))
    ImageDraw.Draw(row).text((4, 4), name, fill=(255, 220, 0))
    for i, t in enumerate(tiles):
      row.paste(t, (90 + i * (w + 4), 2))
    rows.append(row)
  W = max(r.width for r in rows); H = sum(r.height for r in rows) + 20
  sheet = Image.new('RGB', (W, H), (20, 20, 20)); y = 20
  dr = ImageDraw.Draw(sheet)
  tw = (rows[0].width - 90) // len(frames)
  for i, l in enumerate(labels):
    dr.text((90 + i * tw, 4), l, fill=(255, 255, 255))
  for r in rows:
    sheet.paste(r, (0, y)); y += r.height
  tag = ('_' + '_'.join(ONLY)) if ONLY else ''
  sheet.save(out / f'{who}_zoom{tag}_{bgname}.jpg', quality=92)
  print(out / f'{who}_zoom{tag}_{bgname}.jpg', sheet.size)
