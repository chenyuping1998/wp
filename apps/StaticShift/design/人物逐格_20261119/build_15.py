# -*- coding: utf-8 -*-
"""Round 2: cut the 7 in-betweens per character into frames/<who>/m_*.png, pull their colours onto the rest
drawing (same as color_match.py), and build the review: onion strips + review/big15.mp4 (game size, wall colour:
the one-shot big win, then the mega+ hold looping on the beat, then the way out).

    /Applications/anaconda3/bin/python3 build_15.py
"""
import os, json, shutil, subprocess
import numpy as np, cv2
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
PY = '/Applications/anaconda3/bin/python3'
T = '/Users/stone/stake-engine/wp/.claude/skills/game-reskin/scripts/frame_anim.py'
WALL = (0x56, 0x54, 0x8c)
R = 55.0

# ---- cut
for who, pre in (('dj', 'di'), ('host', 'hi')):
    shutil.copy(os.path.join(HERE, 'inb', f'pairs_{who}.json'), os.path.join(HERE, 'inb', 'pairs.json'))
    meta = json.load(open(os.path.join(HERE, 'inb', 'pairs.json')))
    meta['frames'] = os.path.join(HERE, 'frames', who)
    json.dump(meta, open(os.path.join(HERE, 'inb', 'pairs.json'), 'w'), indent=1)
    print(subprocess.run([PY, T, 'cut', os.path.join(HERE, 'inb')], capture_output=True, text=True).stdout)
os.remove(os.path.join(HERE, 'inb', 'pairs.json'))


# ---- colour (classes as color_match.py)
def load(p):
    a = np.asarray(Image.open(p)).astype(float)
    m = a[..., 3] > 250
    return a, m, np.nonzero(m.any(1))[0].max()


def classes(rgb, m, bot):
    leg = np.zeros_like(m); leg[int(bot - 0.45 * 870):int(bot - 0.1 * 870)] = True
    trousers = m & leg & (rgb.sum(-1) > 150)
    skin = m & (rgb[..., 0] > 180) & (rgb[..., 1] > 110) & (rgb[..., 2] < 120) & (rgb[..., 0] - rgb[..., 2] > 80)
    return {'trousers': rgb[trousers].mean(0), 'skin': rgb[skin].mean(0)}


for who in ('dj', 'host'):
    d = os.path.join(HERE, 'frames', who)
    ra, rm, rb = load(os.path.join(d, 'rest.png'))
    target = classes(ra[..., :3], rm, rb)
    for f in sorted(os.listdir(d)):
        if not (f.startswith('m_') and f.endswith('.png')):
            continue
        p = os.path.join(d, f)
        a, m, bot = load(p)
        rgb = a[..., :3].copy(); mine = classes(rgb, m, bot); out = rgb.copy()
        for k in mine:
            w = np.clip(1 - np.linalg.norm(rgb - mine[k], axis=-1) / R, 0, 1)[..., None] * (a[..., 3:] > 0)
            out += w * (target[k] - mine[k])
        a[..., :3] = np.clip(out, 0, 255)
        Image.fromarray(a.round().astype('uint8')).save(p)
        print(who, f, {k: mine[k].round().tolist() for k in mine})

# ---- sequence (60 fps holds). IN plays for every big win; LOOP repeats while a mega+ win counts; OUT ends it.
IN = [('rest', 4), ('m_rest_f2', 4), ('f2', 9), ('m_f2_f3', 3), ('f3', 3), ('m_f3_f4', 2), ('f4', 10), ('m_f4_f5', 4), ('f5', 16)]
LOOP = [('m_f5_f6', 4), ('f6', 8), ('m_f5_f6', 4), ('f5', 12)]
OUT = [('m_f5_f6', 3), ('f6', 4), ('m_f6_f7', 4), ('f7', 7), ('m_f7_rest', 5), ('rest', 30)]
H = 540


def tile(who, name):
    im = Image.open(os.path.join(HERE, 'frames', who, f'{name}.png'))
    bg = Image.new('RGB', im.size, WALL); bg.paste(im, (0, 0), im)
    return bg.resize((H, H), Image.LANCZOS)


names = sorted({n for n, _ in IN + LOOP + OUT})
tiles = {w: {n: tile(w, n) for n in names} for w in ('dj', 'host')}
vw = cv2.VideoWriter(os.path.join(HERE, 'review', 'big15.mp4'), cv2.VideoWriter_fourcc(*'mp4v'), 60, (H * 2, H))


def put(seq):
    for name, hold in seq:
        fr = Image.new('RGB', (H * 2, H), WALL)
        fr.paste(tiles['dj'][name], (0, 0)); fr.paste(tiles['host'][name], (H, 0))
        arr = cv2.cvtColor(np.asarray(fr), cv2.COLOR_RGB2BGR)
        for _ in range(hold):
            vw.write(arr)


put(IN + OUT)            # a big win
put(IN + LOOP * 4 + OUT)  # a mega+ win holding the cheer
vw.release()

order = ['rest', 'm_rest_f2', 'f2', 'm_f2_f3', 'f3', 'm_f3_f4', 'f4', 'm_f4_f5', 'f5', 'm_f5_f6', 'f6', 'm_f6_f7', 'f7', 'm_f7_rest', 'rest']
for who in ('dj', 'host'):
    subprocess.run([PY, T, 'strip', os.path.join(HERE, 'frames', who), '--order', ','.join(order),
                    '--out', os.path.join(HERE, 'review', f'strip15_{who}.jpg'), '--onion'])
print('ok', sum(h for _, h in IN + OUT) / 60, 's one-shot')
