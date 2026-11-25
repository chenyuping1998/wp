"""After 3b: cut both candidates of the four in-betweens, then (with --pick mg_f45=a,mg_f56=b,...) swap the redrawn
peak and its in-betweens into sumo_frames/<cast>_shiko as f5 / m_f4_f5 / m_f5_f6 (the replaced drawings go to _r2_old/),
dropping specks and tone-matching each in-between to its two neighbours like round 2.
    python3 finalize_3b.py cut            -> m_f4_f5_r3{a,b}.png, m_f5_r3_f6{a,b}.png + extents
    python3 finalize_3b.py swap mg_f45=a,mg_f56=a,fg_f45=a,fg_f56=a"""
import json, os, shutil, subprocess, sys
from pathlib import Path
import numpy as np
from PIL import Image
from scipy import ndimage as ndi
HERE = Path(__file__).resolve().parent
FR = HERE.parent / 'sumo_frames'
APP = HERE.parents[1]
T = '/Users/stone/stake-engine/wp/.claude/skills/game-reskin/scripts/frame_anim.py'
RS = .62

def extent(act, name):
    meta = json.load(open(APP / 'src/game/sumoFramesMeta.json'))[act]; geo = json.load(open(FR / act / 'frames.json'))
    ox = geo['ax'] + meta['originFromPin'][0] * RS
    a = np.asarray(Image.open(FR / act / f'{name}.png'))[..., 3] > 8; ys, xs = np.nonzero(a)
    return round((xs.min() - ox) / RS / 1400, 3), round((xs.max() - ox) / RS / 1400, 3)

def clean_match(src, dst, refs):
    a = np.array(Image.open(src)).astype(float)
    vis = a[..., 3] > 0; lab, k = ndi.label(vis, structure=np.ones((3, 3))); sizes = ndi.sum(vis, lab, range(1, k + 1)); big = int(np.argmax(sizes)) + 1
    a[np.isin(lab, [i + 1 for i, s in enumerate(sizes) if i + 1 != big and s < 400])] = 0
    ref = np.concatenate([np.asarray(Image.open(r)).astype(float)[..., :3][np.asarray(Image.open(r))[..., 3] > 250] for r in refs])
    op = a[..., 3] > 250; vis = a[..., 3] > 0
    for c in range(3):
        s = np.bincount(a[..., c][op].astype(int), minlength=256).cumsum(); s = s / s[-1]
        r = np.bincount(ref[:, c].astype(int), minlength=256).cumsum(); r = r / r[-1]
        lut = np.interp(s, r, np.arange(256)); ch = a[..., c]; ch[vis] = lut[np.clip(ch[vis], 0, 255).astype(int)]
    Image.fromarray(np.clip(a, 0, 255).round().astype('uint8')).save(dst)

def cut():
    for cast in ('mg', 'fg'):
        act = f'{cast}_shiko'
        for k in 'ab':
            r = subprocess.run([sys.executable, T, 'cut', str(HERE / f'3b_{act}'), '--pick', k], capture_output=True, text=True, check=True)
            print(r.stdout.strip())
            for mid in ('m_f4_f5_r3', 'm_f5_r3_f6'):
                if (FR / act / f'{mid}.png').exists():
                    os.replace(FR / act / f'{mid}.png', FR / act / f'{mid}{k}.png')
                    print(act, mid + k, 'left/right', extent(act, mid + k))

def swap(picks):
    pick = dict(p.split('=') for p in picks.split(','))
    for cast in ('mg', 'fg'):
        act = f'{cast}_shiko'; d = FR / act; old = d / '_r2_old'; old.mkdir(exist_ok=True)
        for n in ('f5', 'm_f4_f5', 'm_f5_f6'):
            if (d / f'{n}.png').exists() and not (old / f'{n}.png').exists():
                shutil.move(d / f'{n}.png', old / f'{n}.png')
        shutil.copy(d / 'f5_r3.png', d / 'f5.png')
        clean_match(d / f"m_f4_f5_r3{pick[cast + '_f45']}.png", d / 'm_f4_f5.png', [d / 'f4.png', d / 'f5.png'])
        clean_match(d / f"m_f5_r3_f6{pick[cast + '_f56']}.png", d / 'm_f5_f6.png', [d / 'f5.png', d / 'f6.png'])
        for n in ('m_f4_f5', 'f5', 'm_f5_f6'):
            print(act, n, extent(act, n))

if __name__ == '__main__':
    cut() if sys.argv[1] == 'cut' else swap(sys.argv[2])
