"""Chosen chains (Claude acceptance 2026-11-19, all candidate b): per-sheet scale normalised to the
skeleton rest head (head_scale.py), keys 1/8 = the skeleton rest render (rest_frames.py's _rest_<cast>.png).
Writes sumo_frames/<cast>_<action>/f1..f8.png + frames.json (canvas/anchor reused by pairs/cut/atlas)."""
import json, subprocess, sys, shutil
from pathlib import Path
from head_scale import scale as head_scale
HERE = Path(__file__).resolve().parent
RAW = HERE.parent / 'art_request_1119/raw'
T = '/Users/stone/stake-engine/wp/.claude/skills/game-reskin/scripts/frame_anim.py'
OPTS = ['--canvas', '1500x1150', '--ground', '1110', '--ax', '330', '--anchor', 'back_left']
CHAINS = {'mg_shiko': ('b', ['k01', 'k02', 'k03']), 'mg_salt': ('b', ['k04', 'k05', 'k06']),
          'fg_shiko': ('b', ['k07', 'k08', 'k09']), 'fg_salt': ('b', ['k10', 'k11', 'k12'])}
def split(sheet, n, out, start, prefix='f', sc=None):
    cmd = [sys.executable, T, 'split', str(sheet), str(n), '--out', str(out), '--prefix', prefix, '--start', str(start), *OPTS]
    if sc: cmd += ['--scale', f'{sc:.4f}']
    subprocess.run(cmd, check=True, capture_output=True)
for name, (v, keys) in CHAINS.items():
    cast = name.split('_')[0]
    out = HERE / name
    if out.exists(): sys.exit(f'{out} exists')
    split(HERE / f'_rest_{cast}.png', 1, out, 1, prefix='r')
    ref = out / 'r1.png'
    for i, k in enumerate(keys):
        sheet = next(iter(sorted(RAW.glob(f'{k}-*-{v}.png'))))
        probe = HERE / f'_probe_{name}_{k}'
        split(sheet, 2, probe, 2 + 2 * i)
        ratios = [head_scale(str(ref), str(probe / f'f{2 + 2 * i + j}.png'))[0] for j in (0, 1)]
        sc = 1 / (sum(ratios) / 2)
        split(sheet, 2, out, 2 + 2 * i, sc=sc)
        shutil.rmtree(probe)
        print(name, k, 'head ratios', [round(r, 3) for r in ratios], 'scale', round(sc, 3))
    shutil.copy(ref, out / 'f1.png'); shutil.copy(ref, out / 'f8.png'); (out / 'r1.png').unlink()
    meta = json.load(open(out / 'frames.json')); h = meta['heights'].pop('r1'); meta['heights']['f1'] = meta['heights']['f8'] = h
    json.dump(meta, open(out / 'frames.json', 'w'), indent=1)
    print(name, 'check', [ (f, round(head_scale(str(out / 'f1.png'), str(out / f'{f}.png'))[0], 3)) for f in ('f2','f3','f4','f5','f6','f7')])
