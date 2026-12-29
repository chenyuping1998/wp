# -*- coding: utf-8 -*-
"""Static Shift side cast: win pump / FG trigger / collect, round 1 (the 8 keys of each action, 12-09 sheets).

- frames/<who>_<act>/: f2..f7 cut from the two 4-drawing sheets and scaled onto the rig's rest drawing
  (scale per sheet = best silhouette overlap of that sheet's generated rest drawing on the rig's rest,
  cut/fit.json; feet anchored, no sideways shift), rest = the rig's own rest drawing (pitfall 11, same file
  the 11-19 big win uses), colours pulled onto the rest drawing (as 11-19 color_match.py).
- review/keys8_<who>_<act>.jpg strips and review/keys8.mp4 (game size on the wall colour).

    FRAME_ANIM_KEY=costume /Applications/anaconda3/bin/python3 build_keys.py
"""
import os, json, shutil, subprocess
import numpy as np, cv2
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
PY = '/Applications/anaconda3/bin/python3'
T = '/Users/stone/stake-engine/wp/.claude/skills/game-reskin/scripts/frame_anim.py'
REST = os.path.join(os.path.dirname(HERE), '人物逐格_20261119', 'frames')
WALL = (0x56, 0x54, 0x8c)
R = 55.0
WHO = ('dj', 'host')
ACTS = ('pump', 'trigger', 'collect')
FIT = json.load(open(os.path.join(HERE, 'cut', 'fit.json')))


def sheet(who, act, half):
    if half == 1:
        return os.path.join(HERE, 'delivery', 'host-trigger-1to4-v2-a.png' if (who, act) == ('host', 'trigger')
                            else f'{who}-{act}-1to4-a.png')
    return os.path.join(HERE, 'delivery', f'{who}-{act}-5to8-a.png')


def load(p):
    a = np.asarray(Image.open(p)).astype(float)
    m = a[..., 3] > 250
    return a, m, np.nonzero(m.any(1))[0].max()


def classes(rgb, m, bot):
    leg = np.zeros_like(m); leg[int(bot - 0.45 * 870):int(bot - 0.1 * 870)] = True
    trousers = m & leg & (rgb.sum(-1) > 150)
    skin = m & (rgb[..., 0] > 180) & (rgb[..., 1] > 110) & (rgb[..., 2] < 120) & (rgb[..., 0] - rgb[..., 2] > 80)
    return {'trousers': rgb[trousers].mean(0), 'skin': rgb[skin].mean(0)}


def colour(path, target):
    a, m, bot = load(path)
    rgb = a[..., :3].copy(); mine = classes(rgb, m, bot); out = rgb.copy()
    for k in mine:
        w = np.clip(1 - np.linalg.norm(rgb - mine[k], axis=-1) / R, 0, 1)[..., None] * (a[..., 3:] > 0)
        out += w * (target[k] - mine[k])
    a[..., :3] = np.clip(out, 0, 255)
    Image.fromarray(a.round().astype('uint8')).save(path)
    return {k: (target[k] - mine[k]).round().tolist() for k in mine}


def build_frames():
    env = dict(os.environ, FRAME_ANIM_KEY='costume')
    for who in WHO:
        ra, rm, rb = load(os.path.join(REST, who, 'rest.png'))
        target = classes(ra[..., :3], rm, rb)
        for act in ACTS:
            d = os.path.join(HERE, 'frames', f'{who}_{act}')
            os.makedirs(d, exist_ok=True)
            for half, key, start in ((1, 'f1', 1), (2, 'f8', 5)):
                s = FIT[f'{who}_{act}_{key}'][1]
                r = subprocess.run([PY, T, 'split', sheet(who, act, half), '4', '--out', d, '--prefix', 'f',
                                    '--start', str(start), '--anchor', 'base_mid', '--canvas', '1000x1000',
                                    '--ground', '960', '--ax', '500', '--scale', str(s)],
                                   capture_output=True, text=True, env=env)
                if r.returncode:
                    raise SystemExit(r.stdout + r.stderr)
            for k in ('f1', 'f8'):
                os.replace(os.path.join(d, k + '.png'), os.path.join(d, f'_gen_{k}.png'))
            shutil.copy(os.path.join(REST, who, 'rest.png'), os.path.join(d, 'rest.png'))
            for i in range(2, 8):
                print(who, act, f'f{i}', colour(os.path.join(d, f'f{i}.png'), target))


ORDER = ['rest', 'f2', 'f3', 'f4', 'f5', 'f6', 'f7', 'rest']
HOLD = [24, 10, 8, 10, 10, 10, 10, 30]   # first look at the keys only; real timing after the in-betweens
H = 540


def tile(who, act, name):
    im = Image.open(os.path.join(HERE, 'frames', f'{who}_{act}', f'{name}.png'))
    bg = Image.new('RGB', im.size, WALL); bg.paste(im, (0, 0), im)
    return bg.resize((H, H), Image.LANCZOS)


def review():
    os.makedirs(os.path.join(HERE, 'review'), exist_ok=True)
    vw = cv2.VideoWriter(os.path.join(HERE, 'review', 'keys8.mp4'), cv2.VideoWriter_fourcc(*'mp4v'), 60, (H * 2, H))
    for act in ACTS:
        tiles = {w: {n: tile(w, act, n) for n in set(ORDER)} for w in WHO}
        for _ in range(2):
            for name, hold in zip(ORDER, HOLD):
                fr = Image.new('RGB', (H * 2, H), WALL)
                fr.paste(tiles['dj'][name], (0, 0)); fr.paste(tiles['host'][name], (H, 0))
                arr = cv2.cvtColor(np.asarray(fr), cv2.COLOR_RGB2BGR)
                for _ in range(hold):
                    vw.write(arr)
        for who in WHO:
            s = Image.new('RGB', (H * len(ORDER) // 2, H // 2), WALL)
            for i, n in enumerate(ORDER):
                s.paste(tiles[who][n].resize((H // 2, H // 2)), (i * H // 2, 0))
            s.save(os.path.join(HERE, 'review', f'keys8_{who}_{act}.jpg'), quality=88)
    vw.release()


if __name__ == '__main__':
    build_frames()
    review()
    print('ok')
