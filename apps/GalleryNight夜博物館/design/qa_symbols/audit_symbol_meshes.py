"""Every frame of every symbol clip, looked at as geometry (2026-12-25):

    python design/qa_symbols/audit_symbol_meshes.py [--dir static/assets/symbolSpine] [--tmp <folder>] [ids ...]

Ink must not turn over while it is drawn, and a clip must end where it began.
The first version of the heads failed the first rule: the top row of their mesh was sewn to the window, so a head that
rose out of its frame folded the crown of the hat under itself. Exit code 1 on a fold or an open end; what is
only crushed is listed.
"""
import concurrent.futures as cf
import json
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

import numpy as np
from PIL import Image

app = Path(__file__).resolve().parents[2]
args = sys.argv[1:]
opt = lambda n, d: args[args.index(n) + 1] if n in args else d
folder = Path(opt('--dir', app / 'static/assets/symbolSpine'))
tmp = Path(opt('--tmp', None) or tempfile.mkdtemp(prefix='symbol-audit-'))
skip = {i + 1 for i, a in enumerate(args) if a in ('--dir', '--tmp')} | {i for i, a in enumerate(args) if a.startswith('--')}
ids = [a for i, a in enumerate(args) if i not in skip] or sorted(p.stem for p in folder.glob('*.json') if p.stem != 'index')
node = str(app.parents[1].parent / 'tools/node-v22.23.1-win-x64/node.exe')
node = node if os.path.exists(node) else shutil.which('node')
CLIPS = {'win': 0.97, 'land': 0.6, 'idle': 1.2}
FPS = 30
SEEN = 60  # card px² of ink (the card is 262144): less than that, turned over or crushed, cannot be made out
# drawn edge-on or from behind on purpose: the turning key, the pages, the doors
TURNS = {('l4', 'glyph'), ('l4', 'rimL'), ('l4', 'rimR'), ('h3', 'page0'), ('h3', 'page1'), ('h3', 'page2')}
S = np.array([[a, b, 1 - a - b] for a in (0.05, 0.35, 0.65, 0.92) for b in (0.04, 0.33, 0.6, 0.9) if a + b < 0.98])
ink_cache = {}


def alpha_of(name):
    if name not in ink_cache:
        ink_cache[name] = np.asarray(Image.open(app / f'static/assets/artBriefSymbols/{name}.png').convert('RGBA'))[..., 3]
    return ink_cache[name]


def area(p):
    a, b, c = p[:, 0], p[:, 1], p[:, 2]
    return ((b[:, 0] - a[:, 0]) * (c[:, 1] - a[:, 1]) - (b[:, 1] - a[:, 1]) * (c[:, 0] - a[:, 0])) / 2


def audit(id_):
    times = {c: [round(i / FPS, 4) for i in range(int(T * FPS) + 1)] + [T] for c, T in CLIPS.items()}
    out = tmp / f'audit_{id_}.json'
    subprocess.run([node, str(app / 'design/qa_cast/cast_poses.mjs'), str(folder / f'{id_}.json'), str(out), 'setup@0',
                    *[f"{c}@{','.join(map(str, t))}" for c, t in times.items()]], check=True, capture_output=True)
    frames = json.load(open(out, encoding='utf8'))['frames']
    out.unlink()
    rest = {q['slot']: np.array(q['w']).reshape(-1, 2) for q in frames[0]['quads'] if q.get('mesh')}
    drawn = {q['slot']: q['alpha'] >= 0.05 for q in frames[0]['quads']}
    mesh = {}
    for q in frames[0]['quads']:
        if not q.get('mesh'):
            continue
        A = alpha_of(q['path'])
        h, w = A.shape
        tri = np.array(q['tris']).reshape(-1, 3)
        uv = np.array(q['uvs']).reshape(-1, 2)[tri]
        pts = np.einsum('sk,tkd->tsd', S, uv)
        px = np.clip((pts[..., 0] * w).astype(int), 0, w - 1)
        py = np.clip((pts[..., 1] * h).astype(int), 0, h - 1)
        a0 = area(rest[q['slot']][tri])
        mesh[q['slot']] = (tri, (A[py, px] > 60).mean(1) * np.abs(a0), a0)
    folds, pinch, ends = {}, {}, []
    for fr in frames[1:]:
        clip, t = fr['label'].split()
        for q in fr['quads']:
            if not q.get('mesh') or q['alpha'] < 0.05:
                continue
            tri, ink, a0 = mesh[q['slot']]
            a = area(np.array(q['w']).reshape(-1, 2)[tri])
            k = a / np.where(np.abs(a0) < 1e-6, 1e-6, a0)
            if (id_, q['slot']) in TURNS:
                continue
            # a sliver turned over by less than an eighth of itself is not seen; from there on it is a fold
            fold = (k < -0.12) & (ink > 0)
            bad, thin = int(ink[fold].sum()), int(ink[(k >= -0.12) & (k < 0.12)].sum())
            if '--where' in args and bad and not q['slot'].startswith('rim'):
                c = rest[q['slot']][tri[fold]].mean(1) * [1, -1] + 256
                print('   ', id_, fr['label'], q['slot'], [tuple(map(int, p)) for p in c])
            for n, d in ((bad, folds), (thin, pinch)):
                if n > SEEN:
                    e = d.setdefault((clip, q['slot']), [0, 0, t])
                    e[0] += 1
                    if n > e[1]:
                        e[1], e[2] = n, t
    for clip, T in CLIPS.items():
        last = [f for f in frames if f['label'] == f'{clip} {T:.2f}'][-1]
        for q in last['quads']:
            # what is only drawn inside the act (the turned sunburst) may stop anywhere: the painted card takes over
            if q.get('mesh') and q['alpha'] >= 0.05 and drawn[q['slot']]:
                d = np.abs(np.array(q['w']).reshape(-1, 2) - rest[q['slot']]).max()
                if d > 0.75:
                    ends.append((clip, q['slot'], round(float(d), 2)))
    return id_, folds, pinch, ends


def main():
    bad = 0
    with cf.ThreadPoolExecutor(6) as ex:
        for id_, folds, pinch, ends in ex.map(audit, ids):
            line = lambda d: '; '.join(f'{c} {s}: {n} frames, worst {m} px of ink at {t}' for (c, s), (n, m, t) in d.items())
            print(f"{id_:5s} {'FOLDS ' + line(folds) if folds else 'ok'}{'  | pinched ' + line(pinch) if pinch else ''}{'  | OPEN END ' + str(ends) if ends else ''}")
            bad += bool(folds) + bool(ends)
    sys.exit(1 if bad else 0)


if __name__ == '__main__':
    main()
