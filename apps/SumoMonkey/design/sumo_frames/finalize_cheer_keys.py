"""Round 4 keys (art_request_1119d/keys): the cheer (c1..c4) and the win pump (r1, r2), MG and FG.
Same rules as finalize_keys.py: each sheet split on the shared canvas (anchor = the foot on the LEFT of the image),
scale normalised to the skeleton rest head (head_scale.py), and r = the skeleton rest render, so the move starts
and ends exactly on the rig.
    python3 finalize_cheer_keys.py mg_cheer_c1c2=a,mg_cheer_c3c4=b,mg_pump_r1r2=a,fg_cheer_c1c2=a,...
Writes sumo_frames/<cast>_<move>/{r,c1..}.png + frames.json."""
import json, shutil, subprocess, sys
from pathlib import Path
from head_scale import scale as head_scale
HERE = Path(__file__).resolve().parent
KEYS = HERE.parent / 'art_request_1119d/keys'
T = '/Users/stone/stake-engine/wp/.claude/skills/game-reskin/scripts/frame_anim.py'
OPTS = ['--canvas', '1500x1150', '--ground', '1110', '--ax', '330', '--anchor', 'back_left']
SHEETS = {'mg': [('cheer', 'c1', 'c2'), ('cheer', 'c3', 'c4'), ('pump', 'r1', 'r2')],
          'fg': [('cheer', 'c1', 'c2'), ('cheer', 'c3', 'c4'), ('pump', 'r1', 'r2')]}

def split(sheet, n, out, prefix, sc=None):
    cmd = [sys.executable, T, 'split', str(sheet), str(n), '--out', str(out), '--prefix', prefix, '--start', '1', *OPTS]
    if sc: cmd += ['--scale', f'{sc:.4f}']
    subprocess.run(cmd, check=True, capture_output=True)

pick = dict(p.split('=') for p in sys.argv[1].split(','))
for cast, sheets in SHEETS.items():
    for move in ('cheer', 'pump'):
        out = HERE / f'{cast}_{move}'; out.mkdir(exist_ok=True)
        if not (out / 'r.png').exists():
            split(HERE / f'_rest_{cast}.png', 1, out, 'rest'); (out / 'rest1.png').rename(out / 'r.png')
    for i, (move, a, b) in enumerate(sheets):
        k = pick.get(f'{cast}_{move}_{a}{b}')
        if not k: continue
        # 'a@0.87' forces the sheet scale: fg cheer c1c2-a draws the head ~5% larger relative to the body than
        # every other sheet (feet/legs 5% small at the head scale), so it is matched on the body instead
        k, _, forced = k.partition('@')
        out = HERE / f'{cast}_{move}'
        sheet = next(iter(sorted(KEYS.glob(f'k*-{cast}-{move}-{a}{b}-{k}.png'))))
        probe = HERE / f'_probe_{cast}_{a}{b}'
        split(sheet, 2, probe, 'p')
        # weighted by SIFT inliers: a head thrown back roaring (c2) or a fist over the head (r2) moves the
        # top-38% crop off the face and gives few, unreliable matches; both columns share one sheet scale
        fits = [head_scale(str(out / 'r.png'), str(probe / f'p{j}.png')) for j in (1, 2)]
        ratios = [f[0] for f in fits]
        w = [f[1] if f[0] else 0 for f in fits]
        if max(w) >= 12: w = [n if n >= 12 else 0 for n in w]   # a fit on a handful of points is noise
        sc = sum(w) / sum(r * n for r, n in zip(ratios, w) if n)
        if forced: sc = float(forced)
        split(sheet, 2, probe, 'p', sc=sc)
        for j, name in ((1, a), (2, b)):
            shutil.move(probe / f'p{j}.png', out / f'{name}.png')
        shutil.rmtree(probe)
        print(cast, move, a, b, 'sheet', sheet.name, 'head ratios', [round(r, 3) for r in ratios], 'inliers', w, 'scale', round(sc, 3))
    for move in ('cheer', 'pump'):
        out = HERE / f'{cast}_{move}'
        geo = {'canvas': [1500, 1150], 'ground': 1110, 'ax': 330, 'anchor': 'back_left'}
        json.dump(geo, open(out / 'frames.json', 'w'), indent=1)
