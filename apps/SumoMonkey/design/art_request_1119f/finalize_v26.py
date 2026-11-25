"""v26 (2026-11-20): cut rounds 5 + 6 into sumo_frames with the costume key (FRAME_ANIM_KEY=costume: magenta trapped
in hair gaps goes transparent; the 11-19 round-5 cut left 3-110 pink px per drawing at hair tips / between gloves).
Before overwriting, the current drawing is kept in <action>/_pre_v26/ (round-5 first cut, round-4 doubling q_ for redo).
Then clean_match (specks + tone to the two neighbours) and fit_scale.fit (size to the two neighbours), as finalize_round.
    python3 finalize_v26.py art_request_1119e art_request_1119f"""
import json, os, shutil, subprocess, sys
from pathlib import Path
D = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(D / 'art_request_1119c')); sys.path.insert(0, str(D / 'art_request_1119d'))
from finalize_3b import clean_match, T
from fit_scale import fit
env = dict(os.environ, FRAME_ANIM_KEY='costume')
for req in sys.argv[1:]:
    for sub in sorted(p.parent for p in (D / req).glob('*/pairs.json')):
        meta = json.load(open(sub / 'pairs.json')); fr = Path(meta['frames']); act = fr.name
        pre = fr / '_pre_v26'; pre.mkdir(exist_ok=True)
        for p in meta['pairs'].values():
            cur = fr / f"{p['mid']}.png"
            if cur.exists() and not (pre / cur.name).exists(): shutil.copy(cur, pre / cur.name)
        r = subprocess.run([sys.executable, T, 'cut', str(sub), '--pick', 'a'], capture_output=True, text=True, check=True, env=env)
        for line in r.stdout.strip().splitlines(): print(' ', sub.name, line.strip())
        raw = fr / '_raw'; raw.mkdir(exist_ok=True)
        for p in meta['pairs'].values():
            out = fr / f"{p['mid']}.png"
            shutil.move(out, raw / out.name)
            clean_match(raw / out.name, out, [fr / f"{p['a']}.png", fr / f"{p['b']}.png"])
            fit(act, p['mid'], p['a'], p['b'], True)
