"""Contact sheets of the layered symbol motion, composed like ArtBriefSymbol.svelte.

    python design/qa_symbols/render_gestures.py [appDir] [win|idle] [ids...]

Reads <temp>/symbol_qa/<theme>/poses.json (sample_gestures.mjs) and the PNG parts in
static/assets/artBriefSymbols/, composes plate -> masked content (group
transform about (256,480), each part about its pivot with pixi's
rotation/skew/scale order) -> frame, and writes sheet_<mode>.png: one row per
symbol, 13 frames across the act, with the rest pose (frame 0) differenced in
the last column so any change at rest shows up. Sheets go to the same temp
folder: previews are not kept in the project (wp/AGENTS.md).
"""
import json
import math
import sys
import tempfile
from pathlib import Path

from PIL import Image, ImageChops, ImageDraw

APP = Path(sys.argv[1] if len(sys.argv) > 1 else Path(__file__).resolve().parents[2])
MODE = sys.argv[2] if len(sys.argv) > 2 else 'win'
ONLY = sys.argv[3:]
ASSETS = APP / 'static/assets/artBriefSymbols'
THEME = json.loads((APP / 'src/game/artBriefSymbols.json').read_text(encoding='utf-8'))['theme']
OUT = Path(tempfile.gettempdir()) / 'symbol_qa' / THEME
data = json.loads((OUT / 'poses.json').read_text(encoding='utf-8'))
cache = {}


def img(name):
    if name not in cache:
        cache[name] = Image.open(ASSETS / name).convert('RGBA')
    return cache[name]


def mat_mul(a, b):
    return [[sum(a[i][k] * b[k][j] for k in range(3)) for j in range(3)] for i in range(3)]


def T(x, y):
    return [[1, 0, x], [0, 1, y], [0, 0, 1]]


def sprite_matrix(pivot, m):
    # pixi: a=cos(r)*sx, b=sin(r)*sx, c=-sin(r-kx)*sy, d=cos(r-kx)*sy (skewY = 0)
    r, kx, sx, sy = m['rotation'], m['skew'], m['sx'], m['sy']
    a, b = math.cos(r) * sx, math.sin(r) * sx
    c, d = -math.sin(r - kx) * sy, math.cos(r - kx) * sy
    A = [[a, c, 0], [b, d, 0], [0, 0, 1]]
    return mat_mul(T(pivot[0] + m['dx'], pivot[1] + m['dy']), mat_mul(A, T(-pivot[0], -pivot[1])))


def group_matrix(g):
    r = g['rotation']
    R = [[math.cos(r), -math.sin(r), 0], [math.sin(r), math.cos(r), 0], [0, 0, 1]]
    return mat_mul(T(256, 480 + g['dy']), mat_mul(R, T(-256, -480)))


def inverse(m):
    a, b, c = m[0]
    d, e, f = m[1]
    det = a * e - b * d
    ia, ib, id_, ie = e / det, -b / det, -d / det, a / det
    return (ia, ib, -(ia * c + ib * f), id_, ie, -(id_ * c + ie * f))


def compose(rig, pose):
    canvas = Image.new('RGBA', (512, 512), (0, 0, 0, 0))
    canvas.alpha_composite(img(rig['plate']))
    content = Image.new('RGBA', (512, 512), (0, 0, 0, 0))
    G = group_matrix(pose['group'])
    for part, m in zip(rig['parts'], pose['parts']):
        if m['alpha'] <= 0.001:
            continue
        M = mat_mul(G, sprite_matrix(part['pivot'], m))
        layer = img(part['file']).transform((512, 512), Image.AFFINE, inverse(M), resample=Image.BICUBIC)
        if m['alpha'] < 0.999:
            alpha = layer.getchannel('A').point(lambda v: int(v * m['alpha']))
            layer.putalpha(alpha)
        content.alpha_composite(layer)
    if rig.get('polygon'):
        mask = Image.new('L', (512, 512), 0)
        pts = rig['polygon']
        ImageDraw.Draw(mask).polygon([(pts[i], pts[i + 1]) for i in range(0, len(pts), 2)], fill=255)
        content.putalpha(ImageChops.multiply(content.getchannel('A'), mask))
    canvas.alpha_composite(content)
    if rig.get('frame'):
        canvas.alpha_composite(img(rig['frame']))
    return canvas


S = 150
rows = [(k, v) for k, v in data['rigs'].items() if not ONLY or k in ONLY]
frames = len(next(iter(data['rigs'].values()))[MODE])
sheet = Image.new('RGB', (S * (frames + 1), (S + 16) * len(rows)), (36, 36, 44))
draw = ImageDraw.Draw(sheet)
for r, (key, entry) in enumerate(rows):
    rig = entry['rig']
    seq = entry[MODE]
    rest = compose(rig, seq[0])
    biggest = None
    for i, pose in enumerate(seq):
        im = compose(rig, pose)
        sheet.paste(im.resize((S, S)), (i * S, r * (S + 16) + 16), im.resize((S, S)))
        diff = ImageChops.difference(im, rest).convert('L')
        if biggest is None or sum(diff.histogram()[24:]) > sum(biggest.histogram()[24:]):
            biggest = diff
    sheet.paste(biggest.point(lambda v: min(255, v * 3)).convert('RGB').resize((S, S)), (frames * S, r * (S + 16) + 16))
    draw.text((4, r * (S + 16) + 2), f"{data['theme']} {key} ({MODE})", fill=(255, 255, 255))
out = OUT / f'sheet_{MODE}.png'
sheet.save(out)
print(out)
