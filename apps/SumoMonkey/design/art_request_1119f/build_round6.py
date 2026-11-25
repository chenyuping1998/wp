"""Round 6 of the 2026-11-19 art order: the quarter in-betweens of the drawn cheer and win pump, between each key and
the round-5 mid (sumo_frames/<cast>_<move>/m_<a>_<b>.png must be cut in first):
  a -> q_<a>__m_<a>_<b> -> m_<a>_<b> -> q_m_<a>_<b>__<b> -> b      (export_frames.path() reads these names)
Writes q_<cast>_<move>/<name>-input.png + .txt + pairs.json (mid = q_<x>__<y>); 24 sheets."""
import json, subprocess, sys
from pathlib import Path
HERE = Path(__file__).resolve().parent
D = HERE.parent
sys.path.insert(0, str(D / 'art_request_1119')); sys.path.insert(0, str(D / 'art_request_1119b')); sys.path.insert(0, str(D / 'art_request_1119e'))
from build_prompts import MG, FG
import build_inbetweens as R2
FR = D / 'sumo_frames'
T = '/Users/stone/stake-engine/wp/.claude/skills/game-reskin/scripts/frame_anim.py'
SEGS = {'cheer': [('r', 'c1'), ('c1', 'c2'), ('r', 'c3'), ('c3', 'c4')], 'pump': [('r', 'r1'), ('r1', 'r2')]}
NAME = {'cheer': 'a sumo victory celebration after a huge win', 'pump': "a quick 'yosh!' fist pump after a good win"}
tpl = HERE / '_template.txt'
tpl.write_text(R2.TEMPLATE.replace('{layout_words}', '{layout}').replace('{first}', '{layout}'), encoding='utf-8')
n = 0
for cast, who in (('mg', MG), ('fg', FG)):
    for move, segs in SEGS.items():
        d = FR / f'{cast}_{move}'
        for a, b in segs:
            m = f'm_{a}_{b}'
            if not (d / f'{m}.png').exists():
                print('missing', d.name, m); continue
            out = HERE / f'q_{cast}_{move}_{a}{b}'
            subprocess.run([sys.executable, T, 'pairs', str(d), '--order', f'{a},{m},{b}', '--out', str(out), '--template', str(tpl),
                            '--name', f'{cast}{move[:2]}{a}{b}q'], capture_output=True, text=True, check=True)
            pj = json.load(open(out / 'pairs.json'))
            for p in pj['pairs'].values():
                p['mid'] = f"q_{p['a']}__{p['b']}"
            json.dump(pj, open(out / 'pairs.json', 'w'), indent=1)
            for p in sorted(out.glob('*.txt')):
                text = p.read_text(encoding='utf-8').replace('THREE equal cols', 'THREE equal columns')
                text = text.replace('(the cols one comes first)', '(the LEFT one comes first)').replace('(the rows one comes first)', '(the TOP one comes first)')
                action = (f"THE ACTION: {who}, performing {NAME[move]}. This sheet shows two NEIGHBOURING drawings that are already "
                          "close to each other: the new one sits exactly halfway, a small step from each; limbs travel along smooth "
                          "arcs and both feet stay planted exactly where they are.")
                p.write_text(text.replace('@@ACTION@@', action), encoding='utf-8'); n += 1
            print(out.name, list(pj['pairs']))
tpl.unlink()
print(n, 'sheets')
