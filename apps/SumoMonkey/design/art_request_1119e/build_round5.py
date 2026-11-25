"""Round 5 of the 2026-11-19 art order: the halfway in-betweens of the new drawn cheer and win pump
(round 4 keys, picked and scale-matched by sumo_frames/finalize_cheer_keys.py).
Segments per cast (sumoFrameTimeline cheerTrack / pumpTrack play them forward and back):
  cheer  r-c1 (guard -> crouch), c1-c2 (crouch -> both gloves up), r-c3 (guard -> belly drum), c3-c4 (drum beat)
  pump   r-r1 (guard -> wind-up), r1-r2 (wind-up -> glove punched up)
Writes mid_<cast>_<chain>/<name>-input.png + .txt + pairs.json (mid = m_<a>_<b>, what export_frames.path() reads).
Round 6 will ask for the quarter in-betweens (q_<a>__<m>, q_<m>__<b>) from these."""
import json, subprocess, sys
from pathlib import Path
HERE = Path(__file__).resolve().parent
D = HERE.parent
sys.path.insert(0, str(D / 'art_request_1119')); sys.path.insert(0, str(D / 'art_request_1119b')); sys.path.insert(0, str(D / 'art_request_1119d'))
from build_prompts import MG, FG
import build_inbetweens as R2
from build_round4 import KEYS
FR = D / 'sumo_frames'
T = '/Users/stone/stake-engine/wp/.claude/skills/game-reskin/scripts/frame_anim.py'
POSE = {'r': 'the boxing-guard stance: standing, both gloves up in guard at the face and in front of the chest'}
for move, (_, poses) in KEYS.items():
    POSE.update(dict(poses))
NAME = {'cheer': 'a sumo victory celebration after a huge win', 'pump': "a quick 'yosh!' fist pump after a good win"}
CHAINS = {'cheer': [('a', ['r', 'c1', 'c2']), ('b', ['r', 'c3', 'c4'])], 'pump': [('p', ['r', 'r1', 'r2'])]}

tpl = HERE / '_template.txt'
tpl.write_text(R2.TEMPLATE.replace('{layout_words}', '{layout}').replace('{first}', '{layout}'), encoding='utf-8')
n = 0
for cast, who in (('mg', MG), ('fg', FG)):
    for move, chains in CHAINS.items():
        for tag, order in chains:
            out = HERE / f'mid_{cast}_{move}_{tag}'
            subprocess.run([sys.executable, T, 'pairs', str(FR / f'{cast}_{move}'), '--order', ','.join(order), '--out', str(out),
                            '--template', str(tpl), '--name', f'{cast}{move[:2]}{tag}m'], capture_output=True, text=True, check=True)
            pj = json.load(open(out / 'pairs.json'))
            for p in sorted(out.glob('*.txt')):
                a, b = pj['pairs'][p.stem]['a'], pj['pairs'][p.stem]['b']
                text = p.read_text(encoding='utf-8')
                text = text.replace('THREE equal cols', 'THREE equal columns').replace('THREE equal rows', 'THREE equal rows')
                text = text.replace('(the cols one comes first)', '(the LEFT one comes first)').replace('(the rows one comes first)', '(the TOP one comes first)')
                action = (f"THE ACTION: {who}, performing {NAME[move]}. The first drawing is {POSE[a]}; the second drawing is "
                          f"{POSE[b]}. The new drawing is the natural halfway pose of that movement: limbs travel along smooth arcs "
                          "(an elbow bends on the way, a glove does not slide in a straight line through the body), the head and "
                          "torso turn halfway, and both feet stay planted exactly where they are.")
                p.write_text(text.replace('@@ACTION@@', action), encoding='utf-8')
                n += 1
            print(out.name, list(pj['pairs']))
tpl.unlink()
print(n, 'sheets')
