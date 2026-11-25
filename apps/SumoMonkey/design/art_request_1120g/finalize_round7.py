"""Round 7 finalize: cut the picked half-crouch into sumo_frames/<cast>_cheer/q_m_r_c1__c1.png (costume key), clean +
tone-match to its neighbours, NO head-read size fit (it misreads leaning / roaring heads, v27), depink, then print the
r -> c1 path: head-top height and planted-feet stance per drawing (stance must stay within ~2 % of the neighbours).
    python3 finalize_round7.py <fg pick a|b|-> <mg pick a|b|->      (- = keep that cast as it is)"""
import json, os, shutil, subprocess, sys
from pathlib import Path
import numpy as np
from PIL import Image
from scipy import ndimage as ndi
HERE = Path(__file__).resolve().parent; D = HERE.parent; FR = D / 'sumo_frames'
sys.path.insert(0, str(D / 'art_request_1119c'))
from finalize_3b import clean_match, T
env = dict(os.environ, FRAME_ANIM_KEY='costume')
def height_stance(p):
    a = np.array(Image.open(p).getchannel('A')) > 128; ys = np.where(a.any(1))[0]; b = ys.max()
    lab, k = ndi.label(a[b - 35:b + 1]); sl = ndi.find_objects(lab)
    ws = sorted([(s[1].start, s[1].stop) for s in sl if s[1].stop - s[1].start > 20])
    return int(b - ys.min()), (ws[-1][1] - ws[0][0]) if len(ws) > 1 else None
for cast, pick in zip(('fg', 'mg'), sys.argv[1:3]):
    act = f'{cast}_cheer'; d = FR / act
    if pick != '-':
        sub = HERE / f'crouch_{cast}'; q = d / 'q_m_r_c1__c1.png'
        (d / '_pre_r7').mkdir(exist_ok=True)
        if q.exists() and not (d / '_pre_r7' / q.name).exists(): shutil.copy(q, d / '_pre_r7' / q.name)
        r = subprocess.run([sys.executable, T, 'cut', str(sub), '--pick', pick], capture_output=True, text=True, check=True, env=env)
        print(r.stdout.strip())
        (d / '_raw').mkdir(exist_ok=True); shutil.move(q, d / '_raw' / f'q_m_r_c1__c1_r7{pick}.png')
        clean_match(d / '_raw' / f'q_m_r_c1__c1_r7{pick}.png', q, [d / 'm_r_c1.png', d / 'c1.png'])
    print(act, [(n, *height_stance(d / f'{n}.png')) for n in ['r', 'q_r__m_r_c1', 'm_r_c1', 'q_m_r_c1__c1', 'c1'] if (d / f'{n}.png').exists()])
subprocess.run([sys.executable, str(D / 'art_request_1119f/depink_v26.py')], check=True, capture_output=True)
print('depinked; next: sumo_frames/export_frames.py, pnpm build, packaged-build checks, stage_v28, preflight, upload')
