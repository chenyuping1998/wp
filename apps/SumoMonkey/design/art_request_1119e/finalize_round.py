"""Rounds 5 and 6: cut the delivered in-betweens of the drawn cheer / win pump into sumo_frames/<cast>_<move>/
(name = pairs.json 'mid': m_<a>_<b> in round 5, q_<x>__<y> in round 6), keep the raw cut in _raw/, drop specks,
tone-match to the two neighbours, fit the size to them (art_request_1119d/fit_scale.py) and print the extent.
    python3 finalize_round.py <request dir: art_request_1119e | art_request_1119f>"""
import json, shutil, subprocess, sys
from pathlib import Path
D = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(D / 'art_request_1119c')); sys.path.insert(0, str(D / 'art_request_1119d'))
from finalize_3b import clean_match, T
from fit_scale import fit
req = D / sys.argv[1]
for sub in sorted(p.parent for p in req.glob('*/pairs.json')):
    meta = json.load(open(sub / 'pairs.json')); fr = Path(meta['frames']); act = fr.name
    r = subprocess.run([sys.executable, T, 'cut', str(sub), '--pick', 'a'], capture_output=True, text=True, check=True)
    for line in r.stdout.strip().splitlines():
        if 'disagree' in line or 'not delivered' in line: print(sub.name, line)
    raw = fr / '_raw'; raw.mkdir(exist_ok=True)
    for p in meta['pairs'].values():
        out = fr / f"{p['mid']}.png"
        if not out.exists(): continue   # not delivered yet (cut re-cuts every delivered sheet, so this is idempotent)
        shutil.move(out, raw / out.name)
        clean_match(raw / out.name, out, [fr / f"{p['a']}.png", fr / f"{p['b']}.png"])
        fit(act, p['mid'], p['a'], p['b'], True)
