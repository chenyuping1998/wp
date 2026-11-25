"""Export the four big cast moves (frame-by-frame, frame-animation.md) for the game.

For each action: the drawings in play order (keys f1..f8, plus the in-betweens m_fX_fY once round 2 is
cut in; fg_salt has no f6), packed by frame_anim.py atlas into static/assets/sprites/sumoV9/frames/
<action>.json/.webp, and src/game/sumoFramesMeta.json holding what the player needs to stand the
drawings exactly where the skeleton stands:
  originFromPin  the skeleton origin (between the soles) relative to the pinned foot, in RIG units
  pxPerRig       atlas px per rig unit (render scale .62 x atlas scale)
  drawings       how many drawings (the player picks its hold table by this)
  cue            index of the drawing where the stomp lands / the salt leaves the hand
  cuePoint       for salt: the throwing glove at the cue drawing, rig units from the origin
Rest render: rest_frames.py's _rest_<cast>.png (idle frame 0, scale .62, rig origin at (600,1240))."""
import json, subprocess, sys
from pathlib import Path
import numpy as np
from PIL import Image
HERE = Path(__file__).resolve().parent
APP = HERE.parents[1]
T = '/Users/stone/stake-engine/wp/.claude/skills/game-reskin/scripts/frame_anim.py'
OUT = APP / 'static/assets/sprites/sumoV9/frames'
RENDER_SCALE = .62
ATLAS_SCALE = .6
REST_ORIGIN = (600, 1240)
KEYS = {'mg_shiko': ['f1', 'f2', 'f3', 'f4', 'f5', 'f6', 'f7', 'f8'], 'mg_salt': ['f1', 'f2', 'f3', 'f4', 'f5', 'f6', 'f7', 'f8'],
        'fg_shiko': ['f1', 'f2', 'f3', 'f4', 'f5', 'f6', 'f7', 'f8'], 'fg_salt': ['f1', 'f2', 'f3', 'f4', 'f5', 'f7', 'f8']}
CUE_KEY = {'shiko': 'f6', 'salt': 'f5'}

def order(action):
    keys = KEYS[action]; d = HERE / action; base = []
    for a, b in zip(keys, keys[1:]):
        base.append(a)
        if (d / f'm_{a}_{b}.png').exists(): base.append(f'm_{a}_{b}')
    base.append(keys[-1])
    # round 4: q_<a>__<b> between every two neighbours of the base order, when cut in
    out = []
    for a, b in zip(base, base[1:]):
        out.append(a)
        if (d / f'q_{a}__{b}.png').exists(): out.append(f'q_{a}__{b}')
    out.append(base[-1])
    return out

def bottom_left(alpha):
    ys = np.where(alpha.any(1))[0]; h = ys.max() - ys.min() + 1
    band = alpha[ys.max() - max(8, int(h * .05)):ys.max() + 1]
    return int(np.where(band.any(0))[0].min()), int(ys.max())

def bounds(d, names, origin):
    """Silhouette extent of every drawing, in rig heights from the rig origin (castBounds' convention: left < 0 is
    the back, away from the board). Mascot.svelte adds these to the skeleton clips' bounds so a drawn move never
    leaves the screen or reaches the symbols."""
    geo = json.load(open(d / 'frames.json'))
    ox = geo['ax'] + origin[0] * RENDER_SCALE; oy = geo['ground'] + origin[1] * RENDER_SCALE; U = 1400 * RENDER_SCALE
    L = R = T_ = B_ = None
    for n in names:
        ys, xs = np.nonzero(np.asarray(Image.open(d / f'{n}.png'))[..., 3] > 8)
        l, r, t, b = (xs.min() - ox) / U, (xs.max() - ox) / U, (ys.min() - oy) / U, (ys.max() - oy) / U
        L = l if L is None else min(L, l); R = r if R is None else max(R, r); T_ = t if T_ is None else min(T_, t); B_ = b if B_ is None else max(B_, b)
    return {'left': round(L, 4), 'right': round(R, 4), 'top': round(T_, 4), 'bottom': round(B_, 4)}

OUT.mkdir(parents=True, exist_ok=True)
meta = {}
for action in KEYS:
    cast, move = action.split('_')
    geo = json.load(open(HERE / action / 'frames.json'))
    seq = order(action)
    subprocess.run([sys.executable, T, 'atlas', str(HERE / action), '--order', ','.join(seq), '--action', f'sumo_{action}',
                    '--out', str(OUT), '--scale', str(ATLAS_SCALE), '--meta-scale', '1'], check=True)
    rest = np.array(Image.open(HERE / f'_rest_{cast}.png').convert('RGB')).astype(int)
    alpha = ~((rest[..., 0] > 235) & (rest[..., 2] > 235) & (rest[..., 1] < 40))
    bx, by = bottom_left(alpha)
    # the pinned point on the canvas is (ax, ground); the rig origin sits (600-bx, 1240-(by+1)) render px from it
    origin = [(REST_ORIGIN[0] - bx) / RENDER_SCALE, (REST_ORIGIN[1] - (by + 1)) / RENDER_SCALE]
    cue = seq.index(CUE_KEY[move])
    entry = {'key': f'v9Frames{cast.capitalize()}{move.capitalize()}', 'drawings': len(seq), 'order': seq, 'cue': cue,
             'originFromPin': [round(v, 2) for v in origin], 'pxPerRig': RENDER_SCALE * ATLAS_SCALE,
             'bounds': bounds(HERE / action, seq, origin)}
    if move == 'salt':
        a = np.array(Image.open(HERE / action / f'{CUE_KEY[move]}.png'))[..., 3] > 40
        ys, xs = np.where(a)
        # the throwing glove: the right-most opaque point in the top 45% of the figure
        top, bot = ys.min(), ys.max()
        sel = ys < top + (bot - top) * .45
        i = int(np.argmax(xs[sel]))
        gx, gy = float(xs[sel][i] - 30), float(ys[sel][i])
        # rig units from the rig origin: canvas point - (pin + origin)
        ox = geo['ax'] + origin[0] * RENDER_SCALE; oy = geo['ground'] + origin[1] * RENDER_SCALE
        entry['cuePoint'] = [round((gx - ox) / RENDER_SCALE, 1), round((gy - oy) / RENDER_SCALE, 1)]
    else:
        a = np.array(Image.open(HERE / action / f'{CUE_KEY[move]}.png'))[..., 3] > 40
        ys, xs = np.where(a)
        band = ys > ys.max() - 30
        fx = float(xs[band].max() - 40)
        ox = geo['ax'] + origin[0] * RENDER_SCALE
        entry['cuePoint'] = [round((fx - ox) / RENDER_SCALE, 1), 0]
    meta[action] = entry
    print(action, entry)
# round 4: the drawn cheer (big-win loop) and win pump, played by sumoFrameTimeline cheerTrack / pumpTrack from
# key-to-key segments; r = the rest render (keys + m_<a>_<b> + q_ in-betweens, whichever are cut in)
SEGS = {'cheer': [('r', 'c1'), ('c1', 'c2'), ('r', 'c3'), ('c3', 'c4')], 'pump': [('r', 'r1'), ('r1', 'r2')]}
def path(d, a, b):
    out = [a]; m = f'm_{a}_{b}'
    if (d / f'{m}.png').exists():
        for x, y in ((a, m), (m, b)):
            # round 8 (2026-11-24): e_<a>__q, an extra drawing halfway between the key and its first quarter, where
            # that quarter came out too far from the key (the MG pump: art_request_1124h)
            if x == a and (d / f'e_{a}__q.png').exists(): out.append(f'e_{a}__q')
            if (d / f'q_{x}__{y}.png').exists(): out.append(f'q_{x}__{y}')
            if y == m: out.append(m)
    elif (d / f'q_{a}__{b}.png').exists():
        out.append(f'q_{a}__{b}')
    return out + [b]
for cast in ('mg', 'fg'):
    for move, segs in SEGS.items():
        action = f'{cast}_{move}'; d = HERE / action
        if not all((d / f'{k}.png').exists() for s in segs for k in s):
            continue
        segments = {f'{a}-{b}': path(d, a, b) for a, b in segs}
        seq = list(dict.fromkeys(n for p in segments.values() for n in p))
        subprocess.run([sys.executable, T, 'atlas', str(d), '--order', ','.join(seq), '--action', f'sumo_{action}',
                        '--out', str(OUT), '--scale', str(ATLAS_SCALE), '--meta-scale', '1'], check=True)
        rest = np.array(Image.open(HERE / f'_rest_{cast}.png').convert('RGB')).astype(int)
        alpha = ~((rest[..., 0] > 235) & (rest[..., 2] > 235) & (rest[..., 1] < 40))
        bx, by = bottom_left(alpha)
        origin = [(REST_ORIGIN[0] - bx) / RENDER_SCALE, (REST_ORIGIN[1] - (by + 1)) / RENDER_SCALE]
        meta[action] = {'key': f'v9Frames{cast.capitalize()}{move.capitalize()}', 'drawings': len(seq), 'order': seq, 'cue': -1,
                        'originFromPin': [round(v, 2) for v in origin], 'pxPerRig': RENDER_SCALE * ATLAS_SCALE, 'cuePoint': [0, 0],
                        'segments': segments, 'bounds': bounds(d, seq, origin)}
        print(action, len(seq), 'drawings', {k: len(v) for k, v in segments.items()})
json.dump(meta, open(APP / 'src/game/sumoFramesMeta.json', 'w'), indent=1)
# 2026-11-23: the player's lean-in table is built from the drawings and the bounds just written
subprocess.run([sys.executable, str(HERE / 'lean_table.py')], check=True)

# 2026-11-24: the warp meshes between neighbouring drawings are built from these very atlases (design/check_frame_warp.mjs
# fails the build when they are stale)
subprocess.run([sys.executable, str(HERE / 'warp_table.py')], check=True)
