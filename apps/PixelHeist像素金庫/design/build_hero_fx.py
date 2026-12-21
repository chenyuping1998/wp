"""Hero Squad effects from wp/library/pixelfx (MIT; NOTICE in the library) — 12-11.

Renders each effect with the library's own tool in Hero Squad's colours, snaps every pixel to the game palette
(palette_herosquad.json) with hard alpha (solid, 4x4 ordered dither for the soft edge, or clear: the asset check
wants 0/255 alpha in the palette), keeps every second frame (30 -> 15 fps, the game's pixel beat), trims to the
frames' common box and writes one sheet per effect (<= 2048 px) with the effect's pivot as each frame's anchor.

  python design/build_hero_fx.py            render (node, E:/stake/tools/node-v22.23.1-win-x64) + pack
  python design/build_hero_fx.py --pack     pack the last renders only

Played by game/heroFx.ts (HeroStage, Win, TransitionAnimation, SceneLife). One pixelfx px = one art px
(64 x 42 per cell), so the game scales a sheet by SYMBOL_WIDTH / 64 on the board.
"""
import json
import os
import subprocess
import sys
from pathlib import Path

import numpy as np
from PIL import Image

APP = Path(__file__).resolve().parents[1]
LIB = APP.parents[1] / 'library/pixelfx'
NODE = Path('E:/stake/tools/node-v22.23.1-win-x64')
OUT = APP / 'static/assets/sprites/heroSquad/fx'
TMP = Path('D:/AI-work/temp/hs-fx')

GOLD = ['#1f1214', '#6b3d2e', '#8a5a1c', '#c98a2c', '#e0b04c', '#f2c25a', '#fcf4e6', '#fcf4e6']
LEAF = ['#1f1214', '#3c543c', '#546c54', '#6f6d30', '#9c9a48', '#9cb46c', '#b4e454', '#fcf4e6']
FIRE = ['#1f1214', '#3e2620', '#6e3a2a', '#d8572a', '#d8572a', '#ffa03a', '#f2c25a', '#f0c08a', '#fcf4e6']
VIOLET = ['#0f1626', '#3d1030', '#6e1d45', '#6c549c', '#9c6ccc', '#cc84e4', '#d4d8e6', '#fcf4e6']
DUST = ['#1f1214', '#3e2620', '#3a3c4a', '#6a6c78', '#78809e', '#8f9ab8', '#d4d8e6']
FROST = ['#0f1626', '#243c6c', '#5484b4', '#84e4fc', '#b4cce4', '#d4d8e6', '#fcf4e6']
SPARK_GOLD = ['#8a5a1c', '#e0b04c', '#f2c25a', '#fcf4e6']
SPARK_LEAF = ['#546c54', '#9cb46c', '#b4e454', '#fcf4e6']
SPARK_FIRE = ['#d8572a', '#ffa03a', '#f2c25a', '#fcf4e6']

# game name: (pixelfx id, options, first frame, last frame, step)
EFFECTS = {
    # ① charge at the hero's hand (loops while the charge sound runs)
    'charge_knight': ('lightning/charge-up', {'palette': GOLD, 'sparks': SPARK_GOLD}, 8, 63, 2),
    'charge_archer': ('arcane/spell-charge', {'palette': LEAF}, 0, 47, 2),
    'charge_mage': ('arcane/spell-charge', {'palette': FIRE}, 0, 47, 2),
    # ② the projectile (knight: the sword's crescent flies; archer: an arrow; mage: a fireball)
    'proj_knight': ('melee/sword-slash', {'palette': GOLD}, 1, 9, 2),
    'proj_archer': ('projectiles/arrow', {'palette': ['#3c543c', '#9cb46c', '#e0d2bc', '#fcf4e6']}, 0, 17, 2),
    'proj_mage': ('fire/fireball', {'palette': FIRE}, 0, 35, 2),
    # ③ the hit on the HERO cell
    'hit_knight': ('impacts/crit-hit', {'palette': GOLD}, 0, 27, 2),
    'hit_archer': ('impacts/crit-hit', {'palette': LEAF}, 0, 27, 2),
    'hit_mage': ('impacts/crit-hit', {'palette': FIRE}, 0, 27, 2),
    # ④ every tile: knight slash spark, archer arrow spark, mage fire pop; then the landing dust
    'pave_knight': ('impacts/hit-spark', {'palette': SPARK_GOLD}, 0, 15, 2),
    'pave_archer': ('impacts/hit-spark', {'palette': SPARK_LEAF}, 0, 15, 2),
    'pave_mage': ('explosions/small-explosion', {'palette': FIRE}, 0, 25, 2),
    'dust': ('impacts/heavy-landing', {'palette': DUST}, 0, 33, 2),
    # board hero level-up
    'levelup': ('ui/level-up', {'palette': GOLD}, 0, 89, 3),
    # free-game entry portal (loop) and big-win fireworks / coins
    'portal': ('arcane/portal', {}, 0, 71, 3),
    'firework_gold': ('explosions/firework-burst', {'palette': GOLD}, 12, 99, 3),
    'firework_violet': ('explosions/firework-burst', {'palette': VIOLET, 'seed': 9}, 12, 99, 3),
    'firework_leaf': ('explosions/firework-burst', {'palette': LEAF, 'seed': 21}, 12, 99, 3),
    # backdrop life on the side bands (SceneLife): camp, crystal cave, dragon's hoard
    'bg_campfire': ('fire/campfire', {}, 0, 59, 2),
    'bg_torch': ('fire/torch', {}, 0, 47, 2),
    'bg_fireflies': ('weather/fireflies', {}, 0, 89, 3),
    'bg_leaves': ('weather/falling-leaves', {}, 0, 119, 3),
    'bg_drip': ('water/drip', {'palette': FROST}, 0, 59, 2),
    'bg_crystal': ('ice/ice-crystal', {}, 0, 59, 2),
    'bg_brazier': ('fire/brazier', {}, 0, 59, 2),
    'bg_lava': ('water/bubbles', {'palette': FIRE}, 0, 89, 3),
}
# effects that paint their own dim ambience (night tint, water body): those pixels are dropped
DARK_CUT = {'bg_fireflies': 70, 'bg_leaves': 70, 'bg_lava': 70}
BAYER = np.array([[0, 8, 2, 10], [12, 4, 14, 6], [3, 11, 1, 9], [15, 7, 13, 5]]) / 16.0


def render(only=None):
    env = dict(os.environ, PATH=str(NODE) + os.pathsep + os.environ['PATH'])
    for name, (fx_id, opts, *_rest) in EFFECTS.items():
        if only and name not in only:
            continue
        cmd = [str(NODE / 'node.exe'), 'tools/render.mjs', fx_id, '--sheet', '--no-actor', '--out', str(TMP / name)]
        if opts:
            cmd += ['--opts', json.dumps(opts)]
        subprocess.run(cmd, cwd=LIB, env=env, check=True, capture_output=True)


def snap(img, palette, dark_cut=0):
    a = np.asarray(img.convert('RGBA')).astype(np.float32)
    h, w = a.shape[:2]
    alpha = a[..., 3] / 255.0
    if dark_cut:
        lum = a[..., :3] @ np.array([0.3, 0.59, 0.11], np.float32)
        alpha = np.where(lum < dark_cut, 0, np.maximum(alpha, 0.7))
    thresh = np.tile(BAYER, (h // 4 + 1, w // 4 + 1))[:h, :w]
    # solid above 0.62, dithered between 0.18 and 0.62, clear below
    keep = (alpha >= 0.62) | ((alpha >= 0.18) & (((alpha - 0.18) / 0.44) > thresh))
    rgb = a[..., :3]
    d = ((rgb[:, :, None, :] - palette[None, None, :, :]) ** 2).sum(-1)
    idx = d.argmin(-1)
    out = np.zeros((h, w, 4), np.uint8)
    out[..., :3] = palette[idx].astype(np.uint8)
    out[..., 3] = np.where(keep, 255, 0)
    return Image.fromarray(out, 'RGBA')


def pack():
    pal = json.loads((APP / 'design/palette_herosquad.json').read_text(encoding='utf-8'))['colors']
    palette = np.array([[int(c[i:i + 2], 16) for i in (1, 3, 5)] for c in pal], np.float32)
    OUT.mkdir(parents=True, exist_ok=True)
    report = {}
    for name, (fx_id, _opts, first, last, step) in EFFECTS.items():
        stem = fx_id.split('/')[1]
        folder = TMP / name / fx_id
        meta = json.loads((folder / f'{stem}.json').read_text(encoding='utf-8'))
        sheet = Image.open(folder / f'{stem}.png').convert('RGBA')
        rects = [f['frame'] for f in meta['frames']][first: last + 1: step]
        crops = [snap(sheet.crop((r['x'], r['y'], r['x'] + r['w'], r['y'] + r['h'])), palette, DARK_CUT.get(name, 0)) for r in rects]
        while crops and not crops[-1].getchannel('A').getbbox():
            crops.pop()
        while crops and not crops[0].getchannel('A').getbbox():
            crops.pop(0)
        crops = [c for c in crops if c.getchannel('A').getbbox()]
        boxes = [c.getbbox() for c in crops]
        box = (min(b[0] for b in boxes), min(b[1] for b in boxes), max(b[2] for b in boxes), max(b[3] for b in boxes))
        w, h = box[2] - box[0], box[3] - box[1]
        per_row = max(1, 2048 // w)
        rows = -(-len(crops) // per_row)
        out = Image.new('RGBA', (min(len(crops), per_row) * w, rows * h))
        px, py = meta['meta']['pixelfx']['pivot']
        frames = {}
        for i, c in enumerate(crops):
            x, y = i % per_row * w, i // per_row * h
            out.alpha_composite(c.crop(box), (x, y))
            frames[f'hsfx_{name}_{i:02d}'] = {
                'frame': {'x': x, 'y': y, 'w': w, 'h': h}, 'rotated': False, 'trimmed': False,
                'spriteSourceSize': {'x': 0, 'y': 0, 'w': w, 'h': h}, 'sourceSize': {'w': w, 'h': h},
                'anchor': {'x': round((px - box[0]) / w, 5), 'y': round((py - box[1]) / h, 5)},
            }
        assert out.width <= 2048 and out.height <= 2048, (name, out.size)
        out.save(OUT / f'{name}.png', optimize=True)
        (OUT / f'{name}.json').write_text(json.dumps({
            'frames': frames, 'animations': {name: list(frames)},
            'meta': {'image': f'{name}.png', 'size': {'w': out.width, 'h': out.height}, 'scale': '1',
                     'fps': 15, 'source': f'pixelfx {fx_id} (MIT)'},
        }, separators=(',', ':')), encoding='utf-8')
        report[name] = (len(crops), out.size, (OUT / f'{name}.png').stat().st_size // 1024, (w, h))
        print(name, len(crops), 'frames', out.size, report[name][2], 'KB', 'box', (w, h))
    return report


if __name__ == '__main__':
    if '--pack' not in sys.argv:
        render([a for a in sys.argv[1:] if not a.startswith('--')] or None)
    pack()
