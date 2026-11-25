"""Round 4 keys (cheer c1..c4, pump r1 r2): match the drawings' ink and paper tones to the skeleton rest render r,
which the moves start and end on (otherwise the switch skeleton -> drawing flashes: FG belly-drum skin came back
~11 levels warmer, MG cheer fur ~8 levels darker). Per channel, a linear map fitted on the mean of the light
(paper/skin/glove) and dark (fur/ink) pixels; originals kept in <dir>/_pre_tone/.
    python3 tone_keys.py"""
import shutil
from pathlib import Path
import numpy as np
from PIL import Image
HERE = Path(__file__).resolve().parent

def clusters(a):
    c = a[..., :3][a[..., 3] > 250].astype(float); L = c.mean(1)
    return c[L > 190].mean(0), c[L < 80].mean(0)

for cast in ('mg', 'fg'):
    rl, rd = clusters(np.asarray(Image.open(HERE / f'{cast}_cheer/r.png')))
    for move, keys in (('cheer', 'c1 c2 c3 c4'), ('pump', 'r1 r2')):
        d = HERE / f'{cast}_{move}'; bk = d / '_pre_tone'; bk.mkdir(exist_ok=True)
        for k in keys.split():
            src = bk / f'{k}.png'
            if not src.exists(): shutil.copy(d / f'{k}.png', src)
            a = np.asarray(Image.open(src)).astype(float)
            kl, kd = clusters(a)
            gain = (rl - rd) / (kl - kd); off = rd - kd * gain
            out = a.copy(); vis = a[..., 3] > 0
            out[..., :3][vis] = np.clip(a[..., :3][vis] * gain + off, 0, 255)
            Image.fromarray(out.round().astype('uint8')).save(d / f'{k}.png')
            nl, nd = clusters(out)
            print(cast, move, k, 'light', kl.round().astype(int), '->', nl.round().astype(int), 'dark', kd.round().astype(int), '->', nd.round().astype(int))
    print(cast, 'rest light', rl.round().astype(int), 'dark', rd.round().astype(int))
