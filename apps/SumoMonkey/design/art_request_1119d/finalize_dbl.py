"""Round 4 B: cut the doubling in-betweens (dbl_<action>/<name>-a.png) into sumo_frames/<action>/q_<a>__<b>.png,
keeping the raw cut in _raw_q/, dropping specks and tone-matching each to its two neighbours (finalize_3b.clean_match),
and printing each one's left/right extent (rig heights from the origin) to check against the cast bounds.
    python3 finalize_dbl.py [mg_shiko mg_salt fg_shiko fg_salt]"""
import json, shutil, subprocess, sys
from pathlib import Path
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / 'art_request_1119c'))
from finalize_3b import clean_match, extent, FR, T
acts = sys.argv[1:] or ['mg_shiko', 'mg_salt', 'fg_shiko', 'fg_salt']
for act in acts:
    d = FR / act; raw = d / '_raw_q'; raw.mkdir(exist_ok=True)
    r = subprocess.run([sys.executable, T, 'cut', str(HERE / f'dbl_{act}'), '--pick', 'a'], capture_output=True, text=True, check=True)
    for line in r.stdout.strip().splitlines():
        if 'disagree' in line or 'not delivered' in line: print(act, line)
    pj = json.load(open(HERE / f'dbl_{act}' / 'pairs.json'))['pairs']
    for name, p in pj.items():
        q = d / f"{p['mid']}.png"
        if not q.exists(): continue
        shutil.move(q, raw / q.name)
        clean_match(raw / q.name, q, [d / f"{p['a']}.png", d / f"{p['b']}.png"])
        print(act, p['mid'], extent(act, p['mid']))
