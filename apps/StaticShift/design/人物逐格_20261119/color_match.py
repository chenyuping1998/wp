# -*- coding: utf-8 -*-
"""Pull each generated drawing's trouser and skin colour onto the rig's rest drawing (the generator drifts:
host trousers +10..33 in red from drawing to drawing, which flashes when played). A soft shift per colour
class, weighted by how close a pixel is to that class's mean in this drawing; lines and other colours untouched.

    /Applications/anaconda3/bin/python3 color_match.py      (after build_keys.py; rewrites frames/<who>/f2..f7)
"""
import os
import numpy as np
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
R = 55.0  # class radius in RGB


def classes(rgb, m, bot):
    leg = np.zeros_like(m); leg[int(bot - 0.45 * 870):int(bot - 0.1 * 870)] = True
    trousers = m & leg & (rgb.sum(-1) > 150)
    skin = m & (rgb[..., 0] > 180) & (rgb[..., 1] > 110) & (rgb[..., 2] < 120) & (rgb[..., 0] - rgb[..., 2] > 80)
    return {'trousers': rgb[trousers].mean(0), 'skin': rgb[skin].mean(0)}


def load(p):
    a = np.asarray(Image.open(p)).astype(float)
    m = a[..., 3] > 250
    return a, m, np.nonzero(m.any(1))[0].max()


for who in ('dj', 'host'):
    d = os.path.join(HERE, 'frames', who)
    ra, rm, rb = load(os.path.join(d, 'rest.png'))
    target = classes(ra[..., :3], rm, rb)
    for i in range(2, 8):
        src = os.path.join(HERE, 'cut', f'{who}_a', f'f{i}.png')
        a, m, bot = load(src)
        rgb = a[..., :3].copy()
        mine = classes(rgb, m, bot)
        out = rgb.copy()
        for k in ('trousers', 'skin'):
            dist = np.linalg.norm(rgb - mine[k], axis=-1)
            w = np.clip(1 - dist / R, 0, 1)[..., None] * (a[..., 3:] > 0)
            out += w * (target[k] - mine[k])
        a[..., :3] = np.clip(out, 0, 255)
        Image.fromarray(a.round().astype('uint8')).save(os.path.join(d, f'f{i}.png'))
        after = classes(a[..., :3], m, bot)
        print(who, i, {k: (mine[k].round().tolist(), after[k].round().tolist()) for k in mine}, 'target', {k: v.round().tolist() for k, v in target.items()})
