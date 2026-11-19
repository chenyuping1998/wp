"""11-18 review art -> runtime background objects for BackgroundFx (plate px sizes).
Keys the picked Codex raws (magenta), trims, splits sheets/hands, scales to the size each
object has on the 1920x1080 plate, and writes static/assets/pickle/bgobj_*.png plus the two
portrait plates. Re-runnable: always reads raw/."""
import json, os, subprocess, sys
import numpy as np
from PIL import Image
from scipy import ndimage as ndi
H = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(H, '../../static/assets/pickle')
KEY = '/Users/stone/stake-engine/new-games/wild-alchemy/art/tools/key_magenta.py'
PY = '/Applications/anaconda3/bin/python3'
PICK = {'lamp': 'b1a-a', 'clock': 'b2a-a', 'hands': 'b2b-a', 'saucer': 'b3-a', 'steam': 'b4-a',
        'worklamp': 'b5a-a', 'fan': 'b6a-b', 'grille': 'b6b-b', 'drip': 'b7-a'}
os.makedirs(os.path.join(H, 'picked'), exist_ok=True)
def keyed(name):
    src = os.path.join(H, 'raw', PICK[name] + '.png'); dst = os.path.join(H, 'picked', name + '.png')
    subprocess.run([PY, KEY, src, dst], check=True)
    return Image.open(dst).convert('RGBA')
def trim(im):
    return im.crop(im.getbbox())
def fit_h(im, h):
    return im.resize((max(1, round(im.width * h / im.height)), h), Image.LANCZOS)
def fit_w(im, w):
    return im.resize((w, max(1, round(im.height * w / im.width))), Image.LANCZOS)
meta = {}
def save(im, name, **m):
    im.save(os.path.join(OUT, f'bgobj_{name}.png'), optimize=True); meta[name] = {'w': im.width, 'h': im.height, **m}
# single objects
save(fit_h(trim(keyed('lamp')), 300), 'lamp', pivot=[0.5, 0.0])
save(fit_w(trim(keyed('clock')), 160), 'clock', pivot=[0.5, 0.5])
save(fit_w(trim(keyed('saucer')), 180), 'saucer', pivot=[0.5, 0.5])
save(fit_h(trim(keyed('worklamp')), 270), 'worklamp', pivot=[0.5, 0.0])
fan = trim(keyed('fan')); grille = trim(keyed('grille'))
save(fit_w(grille, 176), 'grille', pivot=[0.5, 0.5])
save(fit_w(fan, round(176 * 0.8)), 'fan', pivot=[0.5, 0.5])
# clock hands: two components, left = hour, right = minute; pivot = hub centre at the bottom
hands = keyed('hands'); a = np.asarray(hands)[..., 3] > 20
lab, n = ndi.label(a); objs = ndi.find_objects(lab)
big = sorted([(o[1].start, o) for o, i in zip(objs, range(1, n + 1)) if (o[0].stop - o[0].start) > 100], key=lambda t: t[0])
clock_px = 160 / trim(keyed('clock')).width  # raw->runtime scale is per object; size hands by the face
face_raw_w = trim(Image.open(os.path.join(H, 'picked', 'clock.png'))).width
for (x0, sl), nm, frac in zip(big[:2], ['hand_h', 'hand_m'], [0.30, 0.42]):
    piece = hands.crop((sl[1].start, sl[0].start, sl[1].stop, sl[0].stop))
    target_h = round(160 * frac * 1.15)
    piece = fit_h(piece, target_h)
    hub_r = piece.width / 2
    save(piece, nm, pivot=[0.5, 1 - hub_r / piece.height])
# 6-frame sheets: equal cells, keep registration (union bbox per sheet)
def sheet(name, frames, cell_h, anchor):
    im = keyed(name); W = im.width // frames
    cells = [im.crop((i * W, 0, (i + 1) * W, im.height)) for i in range(frames)]
    boxes = [c.getbbox() for c in cells]
    u = (min(b[0] for b in boxes), min(b[1] for b in boxes), max(b[2] for b in boxes), max(b[3] for b in boxes))
    for i, c in enumerate(cells):
        save(fit_h(c.crop(u), cell_h), f'{name}_{i}', pivot=anchor)
sheet('steam', 6, 150, [0.5, 1.0])
sheet('drip', 6, 120, [0.5, 0.0])
# portrait plates 1080x1920
for src, dst in [('b8-a', 'bg_base_portrait.webp'), ('b9-a', 'bg_feature_portrait.webp')]:
    p = Image.open(os.path.join(H, 'raw', src + '.png')).convert('RGB').resize((1080, 1920), Image.LANCZOS)
    p.save(os.path.join(OUT, dst), quality=86, method=6)
json.dump(meta, open(os.path.join(OUT, 'bgobj_meta.json'), 'w'), indent=1)
print(json.dumps(meta))
