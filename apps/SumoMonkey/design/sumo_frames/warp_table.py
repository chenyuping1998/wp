"""Warp table for the drawn cast moves (2026-11-24, Stone 「一格一格想辦法用程式修到沒破綻」→ picked 「做進遊戲」 after
design/qa/review_1124c/相撲猴_程式補格對照.mp4).

For every two neighbouring drawings of every move (both ways), a coarse displacement mesh (GX x GY over a canvas where
all drawings stand on the same pinned foot) from OpenCV DIS optical flow, reduced per cell and smoothed, then scaled
down until no cell is squashed below DET_FLOOR (no fold, no smear). The game (CastFrames + sumoFrameTimeline.warpAt)
pushes the drawing on screen along it for the last frames before a swap and pulls the next one back along the reverse
mesh for its first frames: one drawing on screen at a time, so no double exposure; the swap lands where both are halfway.
Not warped: the swap INTO the cue drawing of the shiko (stomp landing) and of the salt (the throw) — those stay a snap.

Reads the atlases this script's caller (export_frames.py) just wrote, writes src/game/sumoFrameWarp.json:
  {cast_move: {order, canvas: [CW, CH, PX, PY], grid: [GX, GY], unit, pairs: {'a>b': base64 int8 (GY*GX*2)}}}
    /Applications/anaconda3/bin/python3 design/sumo_frames/warp_table.py"""
import base64, json
from pathlib import Path
import numpy as np, cv2
from PIL import Image

APP = Path(__file__).resolve().parents[2]
FR = APP / 'static/assets/sprites/sumoV9/frames'
META = APP / 'src/game/sumoFramesMeta.json'
OUT = APP / 'src/game/sumoFrameWarp.json'
GX, GY = 28, 40
DET_FLOOR = .4
UNIT = .5          # stored displacement unit, px of the atlas drawing (int8: +-63.5 px)
PAPER = np.array([236, 226, 204], np.float32)
_dis = cv2.DISOpticalFlow_create(cv2.DISOPTICAL_FLOW_PRESET_MEDIUM)
_dis.setFinestScale(1)
_dis.setGradientDescentIterations(25)


def load(move, order):
    j = json.load(open(FR / f'sumo_{move}.json'))
    im = Image.open(FR / f'sumo_{move}.webp').convert('RGBA')
    frames = list(j['frames'].values())
    PX = 30
    PY = int(max(f['anchor']['y'] * f['sourceSize']['h'] for f in frames)) + 20
    CW = int(max(PX + (1 - f['anchor']['x']) * f['sourceSize']['w'] for f in frames)) + 20
    CH = int(max(PY + (1 - f['anchor']['y']) * f['sourceSize']['h'] for f in frames)) + 20
    out = {}
    for name, f in zip(order, frames):
        fr, ss, sz, an = f['frame'], f['spriteSourceSize'], f['sourceSize'], f['anchor']
        c = Image.new('RGBA', (CW, CH), (0, 0, 0, 0))
        ox, oy = round(PX - an['x'] * sz['w']), round(PY - an['y'] * sz['h'])
        c.paste(im.crop((fr['x'], fr['y'], fr['x'] + fr['w'], fr['y'] + fr['h'])), (ox + ss['x'], oy + ss['y']))
        out[name] = np.asarray(c).astype(np.float32)
    return out, [CW, CH, PX, PY]


def grey(a):
    rgb = a[..., :3] * (a[..., 3:] / 255) + PAPER * (1 - a[..., 3:] / 255)
    return cv2.cvtColor(rgb.astype(np.uint8), cv2.COLOR_RGB2GRAY)


def mesh_flow(a, b, CW, CH):
    f = _dis.calc(grey(a), grey(b), None)
    ys = np.linspace(0, CH - 1, GY)
    xs = np.linspace(0, CW - 1, GX)
    g = np.zeros((GY, GX, 2), np.float32)
    ry, rx = CH / (GY - 1) / 2, CW / (GX - 1) / 2
    for j, y in enumerate(ys):
        for i, x in enumerate(xs):
            blk = f[int(max(0, y - ry)):int(y + ry) + 1, int(max(0, x - rx)):int(x + rx) + 1].reshape(-1, 2)
            g[j, i] = np.median(blk, axis=0)
    return cv2.GaussianBlur(g, (3, 3), 0)


def min_det(g, CW, CH):
    sx, sy = (CW - 1) / (GX - 1), (CH - 1) / (GY - 1)
    dxdx = np.gradient(g[..., 0], axis=1) / sx
    dxdy = np.gradient(g[..., 0], axis=0) / sy
    dydx = np.gradient(g[..., 1], axis=1) / sx
    dydy = np.gradient(g[..., 1], axis=0) / sy
    return min(float(((1 + t * dxdx) * (1 + t * dydy) - (t * dxdy) * (t * dydx)).min()) for t in (.25, .5, .75, 1))


def safe(g, CW, CH):
    for s in (1, .9, .8, .7, .6, .5, .4, .3, .2, .1):
        if min_det(g * s, CW, CH) >= DET_FLOOR:
            return g * s, s
    return g * 0, 0.0


def neighbours(key, m):
    """every pair of drawings that can follow each other on screen, both ways"""
    order = m['order']
    paths = list(m['segments'].values()) if m.get('segments') else [order]
    pairs = set()
    for p in paths:
        for a, b in zip(p, p[1:]):
            if a != b:
                pairs.add((a, b)); pairs.add((b, a))
    move = key.split('_')[1]
    if move in ('shiko', 'salt') and m.get('cue', -1) > 0:
        snap = (order[m['cue'] - 1], order[m['cue']])
        pairs.discard(snap); pairs.discard(snap[::-1])
    return sorted(pairs)


# ── acceptance by measurement (v37 review): a warp is kept only where it beats what v36 showed on that swap — a
# hard swap with the lean-in where the pair has one. Per swap as the tracks play it (tracks.mjs runs the game's own
# timeline code), silhouette jump at the swap, frames sampled mid-frame. A pair whose swap jumps more than WORSE x the
# v36 jump either way is dropped (both directions): it keeps its lean, as before.
WORSE, LEAN_FRAMES, EDGE = 1.05, 4, 3


def push(img, g, t, CW, CH, iters=6):
    if t <= 0:
        return img
    D = cv2.resize(g, (CW, CH), interpolation=cv2.INTER_LINEAR)
    X, Y = np.meshgrid(np.arange(CW, dtype=np.float32), np.arange(CH, dtype=np.float32))
    sx, sy = X.copy(), Y.copy()
    for _ in range(iters):
        d = cv2.remap(D, sx, sy, cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)
        sx, sy = X - t * d[..., 0], Y - t * d[..., 1]
    return cv2.remap(img, sx, sy, cv2.INTER_LINEAR, borderValue=(0, 0, 0, 0))


def lean_img(img, sy, shear, base):
    H, W = img.shape[:2]
    Y, X = np.mgrid[0:H, 0:W].astype(np.float32)
    return cv2.remap(img, X - shear * (base - Y), base + (Y - base) / sy, cv2.INTER_LINEAR, borderValue=(0, 0, 0, 0))


def drop_worse(key, m, D, canvas, grids, track):
    CW, CH, PX, PY = canvas
    names, holds, lean = track['names'], track['holds'], m.get('lean', {})
    def lean_at(a, b, c, h):
        v = lean.get(f'{a}>{b}')
        if not v:
            return None
        start = max(0, h - LEAN_FRAMES)
        u = min(1, max(0, (c - start) / (h - start))) if h > start else 0
        return 1 + (v[0] - 1) * u, v[1] * u
    def frame(warp, i, c):
        a, h = names[i], holds[i]
        nxt = names[i + 1] if i + 1 < len(names) else None
        prv = names[i - 1] if i > 0 else None
        if warp:
            if prv is not None and (a, prv) in grids:
                ma, mb = min(EDGE, holds[i - 1] / 2), min(EDGE, h / 2)
                if c < mb:
                    return push(D[a], grids[(a, prv)], 1 - (ma + c) / (ma + mb), CW, CH)
            if nxt is not None and (a, nxt) in grids:
                ma, mb = min(EDGE, h / 2), min(EDGE, holds[i + 1] / 2)
                return push(D[a], grids[(a, nxt)], min(1, (c - (h - ma)) / (ma + mb)), CW, CH) if c > h - ma else D[a]
        lv = lean_at(a, nxt, c, h) if nxt else None
        return lean_img(D[a], lv[0], lv[1], PY) if lv else D[a]
    sil = lambda im: im[..., 3] > 128
    dropped = set()
    for i in range(len(names) - 1):
        a, b = names[i], names[i + 1]
        if a == b or (a, b) not in grids:
            continue
        j6 = int((sil(frame(False, i, holds[i] - .5)) ^ sil(frame(False, i + 1, .5))).sum())
        j7 = int((sil(frame(True, i, holds[i] - .5)) ^ sil(frame(True, i + 1, .5))).sum())
        if j7 > j6 * WORSE:
            dropped.add(tuple(sorted((a, b))))
    return dropped


def build():
    meta = json.load(open(META))
    import subprocess
    subprocess.run(['node', str(Path(__file__).with_name('tracks.mjs'))], check=True, capture_output=True)
    tracks = json.load(open(Path(__file__).with_name('_tracks.json')))
    table = {}
    for key, m in meta.items():
        D, canvas = load(key, m['order'])
        CW, CH = canvas[0], canvas[1]
        grids, scales = {}, []
        for a, b in neighbours(key, m):
            g, s = safe(mesh_flow(D[a], D[b], CW, CH), CW, CH)
            grids[(a, b)] = np.clip(np.round(g / UNIT), -127, 127) * UNIT   # exactly what the game will read
            scales.append(s)
        dropped = drop_worse(key, m, D, canvas, grids, tracks[key])
        pairs = {f'{a}>{b}': base64.b64encode(np.round(g / UNIT).astype(np.int8).tobytes()).decode()
                 for (a, b), g in grids.items() if tuple(sorted((a, b))) not in dropped}
        table[key] = {'order': m['order'], 'canvas': canvas, 'grid': [GX, GY], 'unit': UNIT, 'pairs': pairs,
                      'dropped': sorted(f'{a}>{b}' for a, b in dropped)}
        print(key, len(pairs), 'pairs; mesh scale min %.1f mean %.2f; dropped (v36 lean better)' % (min(scales), float(np.mean(scales))), sorted(dropped))
    OUT.write_text(json.dumps(table, separators=(',', ':')))
    print(OUT, round(OUT.stat().st_size / 1024), 'KB')


if __name__ == '__main__':
    build()
