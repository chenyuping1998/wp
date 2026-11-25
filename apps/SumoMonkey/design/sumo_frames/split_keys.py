"""Split the 11-19 Codex key sheets (art_request_1119/raw/k01-k12) into aligned frames.
   One folder per action and candidate chain: sumo_frames/<cast>_<action>_<a|b>/f2..f7.png
   Anchor back_left: the foot on the left of the image is planted for the whole action."""
import subprocess, sys, glob
from pathlib import Path
HERE = Path(__file__).resolve().parent
RAW = HERE.parent / 'art_request_1119/raw'
T = '/Users/stone/stake-engine/wp/.claude/skills/game-reskin/scripts/frame_anim.py'
ACTIONS = {'mg_shiko': ['k01', 'k02', 'k03'], 'mg_salt': ['k04', 'k05', 'k06'], 'fg_shiko': ['k07', 'k08', 'k09'], 'fg_salt': ['k10', 'k11', 'k12']}
OPTS = ['--canvas', '1500x1150', '--ground', '1110', '--ax', '330', '--anchor', 'back_left']
for name, keys in ACTIONS.items():
    for v in 'ab':
        out = HERE / f'{name}_{v}'
        if out.exists():
            sys.exit(f'{out} exists; move it aside first')
        for i, k in enumerate(keys):
            sheet = next(iter(sorted(RAW.glob(f'{k}-*-{v}.png'))))
            r = subprocess.run([sys.executable, T, 'split', str(sheet), '2', '--out', str(out), '--prefix', 'f', '--start', str(2 + 2 * i), *OPTS], capture_output=True, text=True)
            print(name, v, k, (r.stdout + r.stderr).strip().splitlines()[-3:])
