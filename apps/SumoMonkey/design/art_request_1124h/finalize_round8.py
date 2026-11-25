"""Round 8 finalize: cut the picked drawing into sumo_frames/mg_pump/e_r__q.png (costume key), clean + tone-match to its
neighbours (r, q_r__m_r_r1), NO head-read size fit, depink, then print the step sizes r -> e -> q -> m (silhouette
change and rear-glove travel) so the pick is accepted by measurement, not by name: e must split r -> q roughly in half.
export_frames.path() puts e_r__q between r and q_r__m_r_r1 by itself.
    python3 finalize_round8.py <a|b>"""
import os, shutil, subprocess, sys
from pathlib import Path
import numpy as np
from PIL import Image
HERE = Path(__file__).resolve().parent; D = HERE.parent; FR = D / 'sumo_frames'
sys.path.insert(0, str(D / 'art_request_1119c'))
from finalize_3b import clean_match, T
env = dict(os.environ, FRAME_ANIM_KEY='costume')
pick = sys.argv[1]
d = FR / 'mg_pump'; e = d / 'e_r__q.png'
r = subprocess.run([sys.executable, T, 'cut', str(HERE / 'pump_mg'), '--pick', pick], capture_output=True, text=True, check=True, env=env)
print(r.stdout.strip())
(d / '_raw').mkdir(exist_ok=True); shutil.move(e, d / '_raw' / f'e_r__q_r8{pick}.png')
clean_match(d / '_raw' / f'e_r__q_r8{pick}.png', e, [d / 'r.png', d / 'q_r__m_r_r1.png'])
def sil(n):
    a = np.array(Image.open(d / f'{n}.png').getchannel('A')) > 128
    return a
names = ['r', 'e_r__q', 'q_r__m_r_r1', 'm_r_r1', 'q_m_r_r1__r1', 'r1']
S = {n: sil(n) for n in names}
H, W = S['r'].shape
for a, b in zip(names, names[1:]):
    x = (S[a] ^ S[b]).sum() / max(1, (S[a] | S[b]).sum())
    print(f'{a:>14s} -> {b:14s} silhouette change {x:.3f}')
subprocess.run([sys.executable, str(D / 'art_request_1119f/depink_v26.py')], check=True, capture_output=True)
print('depinked; next: sumo_frames/export_frames.py, pnpm build, probe + film the pump (design/qa/review_1124b/tools), stage, preflight, upload')
