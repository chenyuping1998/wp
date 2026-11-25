"""Lean-in table for the drawn cast moves (review 2026-11-23, Stone: 「逐格影片角色再順暢一點（可以用程式修）」).

Some swaps between two drawings are big steps (a crouch that lands in one drawing, a sink held for 2 frames).
Blending two drawings is a double exposure (frame-animation.md: optical-flow / code in-betweens were tried and
rejected), so the player never shows two drawings at once. Instead, over the last frames of a drawing's hold it
squashes about the ground line toward the next drawing's head height and shears (feet fixed) toward the next
drawing's upper-body position, closing K of the gap; the swap then only has the rest to jump.

Writes `lean` into src/game/sumoFramesMeta.json: {"a>b": [sy, shear, big]}
  sy     scale y about the ground line, at the end of a's hold
  shear  sideways shift at the head / a's head height (drawing x direction; the player mirrors it)
  big    1 when the step is large enough for the player to give a 2-frame hold one more frame
Only pairs that actually play (atlas order for shiko/salt, every segment both ways for cheer/pump). Every value
is clamped so the deformed silhouette stays inside the move's union bounds (Mascot places the figure by them).
The stomp landing (into f6) stays a snap: the cue fires there.
Run after export_frames.py (it rewrites the meta)."""
import json
from pathlib import Path
import numpy as np
from PIL import Image
HERE = Path(__file__).resolve().parent
APP = HERE.parents[1]
META = APP / 'src/game/sumoFramesMeta.json'
RENDER_SCALE = .62
K, CAP_SY, CAP_SH = .65, .09, 45   # share of the gap, max squash, max head shift (canvas px)
BIG_TOP, BIG_CX = 40, 45

meta = json.load(open(META))
cache = {}
def metrics(action, n):
    if (action, n) not in cache:
        alpha = np.asarray(Image.open(HERE / action / f'{n}.png').getchannel('A'))
        a = alpha > 128
        ys, xs = np.nonzero(a)
        top = ys.min()
        geo = json.load(open(HERE / action / 'frames.json'))
        ground = geo['ground']
        h = ground - top
        up = a[top: top + int(.35 * (ys.max() - top))]
        cx = np.nonzero(up)[1].mean()
        tx = xs[ys < top + 12].mean()
        headish = abs(tx - xs.mean()) < .18 * (xs.max() - xs.min())
        cache[(action, n)] = dict(a=a, any=alpha > 8, top=int(top), ground=ground, h=float(h), cx=float(cx), headish=bool(headish), ax=geo['ax'])
    return cache[(action, n)]

def inside(action, m, sy, sh):
    """deformed silhouette of drawing m inside the move's union bounds (canvas px)?"""
    e = meta[action]; b = e['bounds']; U = 1400 * RENDER_SCALE
    ox = m['ax'] + e['originFromPin'][0] * RENDER_SCALE; oy = m['ground'] + e['originFromPin'][1] * RENDER_SCALE
    ys, xs = np.nonzero(m['any'])  # every visible pixel, as export_frames' bounds count them
    up = m['ground'] - ys
    y2 = m['ground'] - up * sy
    x2 = xs + sh * up
    # the union bounds, or the drawing's own edge where it already touches them (rounding in the meta)
    L = min(ox + b['left'] * U, xs.min()); R = max(ox + b['right'] * U, xs.max()); T = min(oy + b['top'] * U, ys.min())
    return x2.min() >= L and x2.max() <= R and y2.min() >= T

def lean(action, a, b):
    if action.endswith('shiko') and b == 'f6':
        return None
    ma, mb = metrics(action, a), metrics(action, b)
    sy = 1.0
    if ma['headish'] and mb['headish']:
        sy = 1 + max(-CAP_SY, min(CAP_SY, ((ma['ground'] - mb['top']) / ma['h'] - 1) * K))
    sh = max(-CAP_SH, min(CAP_SH, (mb['cx'] - ma['cx']) * K)) / ma['h']
    for f in (1, .9, .8, .7, .6, .5, .4, .3, .2, .1, 0):
        if f == 0 or inside(action, ma, 1 + (sy - 1) * f, sh * f):
            sy, sh = 1 + (sy - 1) * f, sh * f
            break
    big = abs(ma['top'] - mb['top']) > BIG_TOP or abs(ma['cx'] - mb['cx']) > BIG_CX
    if abs(sy - 1) < .004 and abs(sh) < .004 and not big:
        return None
    return [round(sy, 4), round(sh, 4), int(big)]

for action, e in meta.items():
    pairs = []
    if e.get('segments'):
        for seg in e['segments'].values():
            pairs += list(zip(seg, seg[1:])) + list(zip(seg[1:], seg))
    else:
        pairs = list(zip(e['order'], e['order'][1:]))
    table = {}
    for a, b in dict.fromkeys(pairs):
        v = lean(action, a, b)
        if v: table[f'{a}>{b}'] = v
    e['lean'] = table
    big = sum(v[2] for v in table.values())
    print(f'{action}: {len(table)} leaning swaps, {big} big, max |sy-1| {max([abs(v[0]-1) for v in table.values()] or [0]):.3f}, max |shear| {max([abs(v[1]) for v in table.values()] or [0]):.3f}')
json.dump(meta, open(META, 'w'), indent=1)
