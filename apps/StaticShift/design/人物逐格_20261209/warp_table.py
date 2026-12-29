# -*- coding: utf-8 -*-
"""In-between warps for the hand-drawn cast moves (2026-12-28), Sumo Monkey's method (approved 12-03, its cast has 0 jumps by
motion_life.py; ours had 14-30 per win): for every two drawings that follow each other, a coarse displacement mesh (DIS
optical flow on the shipped atlases). The game pushes the drawing on screen along it for the last frames before a swap and
starts the next one pulled back along the reverse mesh (src/game/castWarp.ts, castSpine43.ts): one drawing on screen at a
time, never a blend of two, no new art.

Reads static/assets/castSpine43/<who>/ss_<who>_<move>.{json,webp} and the holds in src/game/castBigWin.ts,
writes static/assets/castSpine43/<who>/warp.json. Re-run after any atlas is rebuilt; design/check_cast_warp.mjs (build
gate) fails a stale table.
    /Applications/anaconda3/bin/python3 warp_table.py            (about 40 s)
"""
import base64, hashlib, importlib.util, json, re, sys
from pathlib import Path
import cv2
import numpy as np
from PIL import Image

APP = Path(__file__).resolve().parents[2]
ART = APP / 'static/assets/castSpine43'
_s = importlib.util.spec_from_file_location('sumo_warp', APP.parent / 'SumoMonkey/design/sumo_frames/warp_table.py')
W = importlib.util.module_from_spec(_s); _s.loader.exec_module(W)          # flow, mesh, fold guard, the inverse warp: read only
NAMES = 'REST M_R2 F2 M_23 F3 M_34 F4 M_45 F5 M_56 F6 M_67 F7 M_7R'.split()
EDGE = 3


def steps(text): return [(NAMES.index(a), int(b)) for a, b in re.findall(r'\[(\w+), (\d+)\]', text)]


def tracks():
    src = (APP / 'src/game/castBigWin.ts').read_text()
    out = {m: [(0, 0)] + steps(re.search(m + r': \[(.*)\],\n', src).group(1)) for m in ('pump', 'trigger', 'collect')}
    b = {k: steps(re.search('BIG_' + k + r'.*?= \[(.*)\];', src).group(1)) for k in ('IN', 'LOOP', 'OUT')}
    out['win_big'] = b['IN'] + b['LOOP'] + b['OUT'] + [(0, 0)]
    return out


def load(who, move):
    base = ART / who / f'ss_{who}_{move}'
    raw = Path(f'{base}.webp').read_bytes()
    im = Image.open(f'{base}.webp').convert('RGBA')
    fr = list(json.loads(Path(f'{base}.json').read_text())['frames'].values())
    px = int(max(f['anchor']['x'] * f['frame']['w'] for f in fr)) + 20
    py = int(max(f['anchor']['y'] * f['frame']['h'] for f in fr)) + 20
    cw = int(max(px + (1 - f['anchor']['x']) * f['frame']['w'] for f in fr)) + 20
    ch = int(max(py + (1 - f['anchor']['y']) * f['frame']['h'] for f in fr)) + 20
    out = []
    for f in fr:
        a = f['frame']; c = Image.new('RGBA', (cw, ch), (0, 0, 0, 0))
        c.paste(im.crop((a['x'], a['y'], a['x'] + a['w'], a['y'] + a['h'])), (round(px - f['anchor']['x'] * a['w']), round(py - f['anchor']['y'] * a['h'])))
        out.append(np.asarray(c).astype(np.float32))
    return out, [cw, ch, px, py], hashlib.sha256(raw).hexdigest()[:16]


def share(hold_a, hold_b):
    """how far the drawing before / after a swap stands along the mesh when the swap lands (castWarp.ts warpAt)"""
    ma, mb = min(EDGE, hold_a / 2), min(EDGE, hold_b / 2)
    return (ma / (ma + mb), mb / (ma + mb)) if ma + mb else (0, 0)


def flows(a, b):
    """the same pair read five ways: a fist that travels a long way is found better on a smaller picture"""
    A, B = W.grey(a), W.grey(b); h, w = A.shape
    small = lambda k: [cv2.resize(x, None, fx=k, fy=k, interpolation=cv2.INTER_AREA) for x in (A, B)]
    full = lambda f, k: cv2.resize(f, (w, h)) / k
    yield W._dis.calc(A, B, None)
    for k, fine, patch in ((.5, 1, 8), (.25, 0, 8), (.5, 1, 12)):
        d = cv2.DISOpticalFlow_create(cv2.DISOPTICAL_FLOW_PRESET_MEDIUM)
        d.setFinestScale(fine); d.setGradientDescentIterations(40); d.setPatchSize(patch)
        yield full(d.calc(*small(k), None), k)
    yield full(cv2.calcOpticalFlowFarneback(*small(.5), None, .5, 6, 31, 8, 7, 1.5, cv2.OPTFLOW_FARNEBACK_GAUSSIAN), .5)


def mesh(f, cw, ch):
    g = np.zeros((W.GY, W.GX, 2), np.float32); ry, rx = ch / (W.GY - 1) / 2, cw / (W.GX - 1) / 2
    for j, y in enumerate(np.linspace(0, ch - 1, W.GY)):
        for i, x in enumerate(np.linspace(0, cw - 1, W.GX)):
            g[j, i] = np.median(f[int(max(0, y - ry)):int(y + ry) + 1, int(max(0, x - rx)):int(x + rx) + 1].reshape(-1, 2), axis=0)
    g, _ = W.safe(cv2.GaussianBlur(g, (3, 3), 0), cw, ch)
    return np.clip(np.round(g / W.UNIT), -127, 127) * W.UNIT      # what the game will read


def left_over(x, y):
    """what still changes at once when the swap lands, by motion_life.py's own measure"""
    l = lambda im: cv2.GaussianBlur(W.grey(im), (3, 3), 0).astype(np.int16)
    return float((np.abs(l(x) - l(y)) > 14).mean())


def build(whos):
    T = tracks()
    for who in whos:
        table = {}
        for move, S in T.items():
            D, canvas, sha = load(who, move); cw, ch = canvas[:2]
            grid, best, dropped = {}, {}, set()
            for (a, ha), (b, hb) in zip(S, S[1:]):
                if a == b: continue
                sa, sb = share(ha, hb)
                for f, r in zip(flows(D[a], D[b]), flows(D[b], D[a])):
                    g, back = mesh(f, cw, ch), mesh(r, cw, ch)
                    left = left_over(W.push(D[a], g, sa, cw, ch), W.push(D[b], back, sb, cw, ch))
                    if left < best.get(frozenset((a, b)), 9): best[frozenset((a, b))] = left; grid[a, b], grid[b, a] = g, back
                if best[frozenset((a, b))] > left_over(D[a], D[b]): dropped.add(tuple(sorted((a, b))))   # a plain cut is better
            table[move] = {'atlas': sha, 'canvas': canvas, 'grid': [W.GX, W.GY], 'unit': W.UNIT,
                           'pairs': {f'{a}>{b}': base64.b64encode(np.round(g / W.UNIT).astype(np.int8).tobytes()).decode()
                                     for (a, b), g in grid.items() if tuple(sorted((a, b))) not in dropped},
                           'dropped': [f'{a}>{b}' for a, b in sorted(dropped)]}
            print(who, move, len(table[move]['pairs']), 'warps, dropped', table[move]['dropped'])
        out = ART / who / 'warp.json'
        out.write_text(json.dumps(table, separators=(',', ':'))); print(out.relative_to(APP), round(out.stat().st_size / 1024), 'KB')


if __name__ == '__main__':
    build(sys.argv[1:] or ('dj', 'host'))
