# -*- coding: utf-8 -*-
"""Static Shift side cast big win, round 1 (8 keys, picked set a).

- frames/<who>/: f2..f7 from cut/<who>_a; rest = the rig's own rest drawing (pitfall 11), scaled to the
  generated figure (height/feet ratio measured: dj 0.636, host 0.622) and set on the same anchor.
- review/keys8_<who>.jpg: onion strip; review/keys8.mp4: the 8-key animatic at game size on the wall colour,
  next to the rig's rest (left) for scale.

    /Applications/anaconda3/bin/python3 build_keys.py
"""
import os, json, shutil
import numpy as np, cv2
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
CAST = os.path.join(os.path.dirname(HERE), 'cast_v3_加粗_20261110', '拆層')
SCALE = {'dj': 0.636, 'host': 0.622}
CANVAS, GROUND, AX = 1000, 960, 500
WALL = (0x56, 0x54, 0x8c)


def rest(who):
    im = Image.open(os.path.join(CAST, who, 'assembled.png')).convert('RGBA')
    im = im.resize((round(im.width * SCALE[who]), round(im.height * SCALE[who])), Image.LANCZOS)
    a = np.asarray(im)[..., 3] > 128
    ys = np.nonzero(a.any(1))[0]; bot = ys.max()
    xs = np.nonzero(a[bot - 25:bot + 1].any(0))[0]; mid = (xs.min() + xs.max()) / 2
    out = Image.new('RGBA', (CANVAS, CANVAS))
    out.alpha_composite(im, (round(AX - mid), GROUND - bot))
    return out


for who in ('dj', 'host'):
    d = os.path.join(HERE, 'frames', who)
    os.makedirs(d, exist_ok=True)
    rest(who).save(os.path.join(d, 'rest.png'))
    for i in range(2, 8):
        shutil.copy(os.path.join(HERE, 'cut', f'{who}_a', f'f{i}.png'), os.path.join(d, f'f{i}.png'))
    # generated rest kept for comparison only
    shutil.copy(os.path.join(HERE, 'cut', f'{who}_a', 'f1.png'), os.path.join(d, '_gen_f1.png'))

# colour drift between generated drawings -> rest colours
exec(open(os.path.join(HERE, 'color_match.py'), encoding='utf-8').read())

# ---- animatic: hold per drawing in 60 fps frames (first pass, Stone judges; in-betweens next round)
ORDER = ['rest', 'f2', 'f3', 'f4', 'f5', 'f6', 'f5', 'f6', 'f5', 'f7', 'rest']
HOLD = [30, 10, 8, 6, 14, 8, 14, 8, 14, 10, 40]
H = 540  # figure box height on a 1920x1080 game ~ half the screen
W = 1000


def tile(who, name):
    im = Image.open(os.path.join(HERE, 'frames', who, f'{name}.png'))
    bg = Image.new('RGB', im.size, WALL); bg.paste(im, (0, 0), im)
    return bg.resize((H, H), Image.LANCZOS)


tiles = {w: {n: tile(w, n) for n in set(ORDER)} for w in ('dj', 'host')}
vw = cv2.VideoWriter(os.path.join(HERE, 'review', 'keys8.mp4'), cv2.VideoWriter_fourcc(*'mp4v'), 60, (H * 2, H))
for _ in range(2):
    for name, hold in zip(ORDER, HOLD):
        fr = Image.new('RGB', (H * 2, H), WALL)
        fr.paste(tiles['dj'][name], (0, 0)); fr.paste(tiles['host'][name], (H, 0))
        arr = cv2.cvtColor(np.asarray(fr), cv2.COLOR_RGB2BGR)
        for _ in range(hold):
            vw.write(arr)
vw.release()

for who in ('dj', 'host'):
    names = ['rest', 'f2', 'f3', 'f4', 'f5', 'f6', 'f7', 'rest']
    s = Image.new('RGB', (H * len(names) // 2, H // 2), WALL)
    for i, n in enumerate(names):
        s.paste(tiles[who][n].resize((H // 2, H // 2)), (i * H // 2, 0))
    s.save(os.path.join(HERE, 'review', f'keys8_{who}.jpg'), quality=88)
    # overlay check: rig rest vs generated rest
    a = Image.open(os.path.join(HERE, 'frames', who, 'rest.png')); b = Image.open(os.path.join(HERE, 'frames', who, '_gen_f1.png'))
    ov = Image.new('RGB', (CANVAS * 2, CANVAS), WALL)
    ov.paste(a, (0, 0), a); ov.paste(b, (CANVAS, 0), b)
    mix = Image.blend(Image.new('RGBA', a.size), a, 1).copy(); mix.alpha_composite(b.copy().point(lambda v: v) if False else b)
    ov.save(os.path.join(HERE, 'review', f'rest_vs_gen_{who}.jpg'), quality=85)
print('ok')
