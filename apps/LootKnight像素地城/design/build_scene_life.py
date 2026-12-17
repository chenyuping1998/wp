"""Loot Knight backdrop life (2026-12-05, "背景動態不夠多") -> scene/<scene>/life_<orient>.json + src/game/sceneLife.json.

Everything is cut from the plate's own pixels or drawn on the 32-colour palette, on whole plate pixels:
  flame   the plate's flame pixels re-drawn in 6 drawings (rows sway, the tip stretches); vacated pixels take the
          colour of the nearest non-flame pixel
  glow    the warm-lit pixels around a flame, one ramp step brighter; the game breathes its alpha (stepped)
  lava    colour cycling on the lava falls / pools (6 drawings, bands run down the falls)
  critters a bat (2 wing drawings) and a rat (2 run drawings) for the main game, drawn here pixel by pixel
Placement is plate px (512x288 landscape, 240x427 portrait). Background.svelte plays it (BackgroundLife.svelte).

    python design/build_scene_life.py
"""
import json
from pathlib import Path

import numpy as np
from PIL import Image
from scipy import ndimage as ndi

APP = Path(__file__).resolve().parents[1]
ART = APP / 'static/assets/sprites/lootKnight/scene'
PAL = [c[1:] for c in json.loads((APP / 'design/palette_master.json').read_text(encoding='utf-8'))['colors']]
RGB = {h: tuple(int(h[i:i + 2], 16) for i in (0, 2, 4)) for h in PAL}
HOT = {'fff0d2', 'ffce73', 'e6a64b', 'ed713e'}
# one step brighter on the warm ramps (glow)
UP = {'825331': 'b87b39', 'b87b39': 'e6a64b', 'e6a64b': 'ffce73', 'ffce73': 'fff0d2', 'ad6552': 'd38c6c',
      'd38c6c': 'f3b98b', 'f3b98b': 'fff0d2', '9c263d': 'd34242', 'd34242': 'ed713e', 'ed713e': 'e6a64b',
      '681d36': '9c263d', 'a0918a': 'd4c4a9', 'd4c4a9': 'e7d8bc'}
LAVA = ['9c263d', 'd34242', 'ed713e', 'e6a64b', 'ffce73', 'fff0d2']
FRAMES = 6

# flame boxes (x, y, w, h) and glow radius per plate; lava zones (x0, y0, x1, y1)
SCENES = {
    ('mg', 'land'): {'flames': [(35, 76, 25, 30)], 'glow': [(47, 92, 46)], 'lava': []},
    ('mg', 'port'): {'flames': [], 'glow': [(0, 150, 40)], 'lava': []},
    ('fg', 'land'): {'flames': [(27, 34, 16, 19), (99, 132, 19, 20), (391, 133, 19, 20), (396, 91, 11, 14)],
                     'glow': [(35, 44, 30), (108, 142, 34), (400, 143, 34)],
                     'lava': [(0, 86, 82, 288), (436, 98, 512, 288)]},
    ('fg', 'port'): {'flames': [(51, 199, 23, 26)], 'glow': [(62, 212, 40)], 'lava': [(0, 250, 40, 427)]},
    ('sfg', 'land'): {'flames': [(35, 76, 25, 30), (145, 103, 23, 16), (356, 105, 23, 15)],
                      'glow': [(47, 92, 46), (156, 111, 22), (367, 113, 22)], 'lava': []},
    ('sfg', 'port'): {'flames': [], 'glow': [], 'lava': []},
}


def hexes(a):
    return np.array([['%02x%02x%02x' % tuple(p[:3]) for p in row] for row in a])


def flame_frames(plate, box):
    x, y, w, h = box
    crop = plate[y:y + h, x:x + w].copy()
    hx = hexes(crop)
    hot = np.isin(hx, list(HOT))
    # the flame = hot pixels connected to the brightest ones
    lab, n = ndi.label(hot)
    core = np.isin(hx, ['fff0d2', 'ffce73'])
    keep = np.unique(lab[core & (lab > 0)])
    mask = np.isin(lab, keep) & (lab > 0)
    ys, xs = np.nonzero(mask)
    bottom, top = ys.max(), ys.min()
    # background behind the flame: the nearest non-flame pixel (2D)
    _, (iy, ix) = ndi.distance_transform_edt(mask, return_indices=True)
    bg = crop[iy, ix]
    out = []
    stretch = [0, 0.08, 0.14, 0.06, 0.0, 0.04]
    for f in range(FRAMES):
        frame = bg.copy()
        for r in range(h):
            if r > bottom:
                continue
            rel = (bottom - r) / max(1, bottom - top)          # 0 at the base, 1 at the tip
            src_r = bottom - round((bottom - r) / (1 + stretch[f]))
            if not 0 <= src_r < h:
                continue
            shift = round(1.6 * rel * np.sin(2 * np.pi * f / FRAMES + rel * 2.4))
            for c in range(w):
                sc = c - shift
                if 0 <= sc < w and mask[src_r, sc]:
                    frame[r, c] = crop[src_r, sc]
        out.append(frame)
    return out


def glow_frame(plate, cx, cy, rad):
    hgt, wid = plate.shape[:2]
    yy, xx = np.mgrid[0:hgt, 0:wid]
    near = (xx - cx) ** 2 + (yy - cy) ** 2 <= rad * rad
    hx = hexes(plate)
    out = np.zeros_like(plate)
    for h0, h1 in UP.items():
        m = near & (hx == h0)
        out[m] = (*RGB[h1], 255)
    ys, xs = np.nonzero(out[..., 3])
    if not len(xs):
        return None, None
    x0, y0 = xs.min(), ys.min()
    return out[y0:ys.max() + 1, x0:xs.max() + 1], (int(x0), int(y0))


def lava_frames(plate, zones, avoid):
    hgt, wid = plate.shape[:2]
    hx = hexes(plate)
    ramp = {c: i for i, c in enumerate(LAVA)}
    zone = np.zeros((hgt, wid), bool)
    for x0, y0, x1, y1 in zones:
        zone[y0:y1, x0:x1] = True
    for x, y, w, h in avoid:
        zone[y - 4:y + h + 4, x - 4:x + w + 4] = False
    idx = np.full((hgt, wid), -1)
    for c, i in ramp.items():
        idx[(hx == c) & zone] = i
    m = idx >= 0
    # only big connected runs of lava colours (not lit stone edges): components of >= 40 px
    lab, n = ndi.label(m)
    if n:
        sizes = ndi.sum(m, lab, range(1, n + 1))
        m &= np.isin(lab, np.nonzero(sizes >= 40)[0] + 1)
    ys, xs = np.nonzero(m)
    if not len(xs):
        return [], None
    x0, y0, x1, y1 = xs.min(), ys.min(), xs.max() + 1, ys.max() + 1
    frames = []
    yy, xx = np.mgrid[0:hgt, 0:wid]
    for f in range(FRAMES):
        # bands run down: +1 / 0 / -1 ramp steps on a wave of (y - t)
        wave = np.round(np.sin(2 * np.pi * ((yy + xx * 0.25) / 12 - f / FRAMES)) * 1.0).astype(int)
        new = np.clip(idx + wave, 0, len(LAVA) - 1)
        out = np.zeros((hgt, wid, 4), np.uint8)
        for i, c in enumerate(LAVA):
            out[m & (new == i)] = (*RGB[c], 255)
        frames.append(out[y0:y1, x0:x1])
    return frames, (int(x0), int(y0))


def pixel_art(rows, colours):
    h, w = len(rows), max(len(r) for r in rows)
    a = np.zeros((h, w, 4), np.uint8)
    for y, row in enumerate(rows):
        for x, ch in enumerate(row):
            if ch in colours:
                a[y, x] = (*RGB[colours[ch]], 255)
    return a


BAT = [
    ['k.......k', 'kk.....kk', 'kkk.e.kkk', '.kkkkkkk.', '...kkk...'],
    ['.........', '....e....', 'kkkkkkkkk', 'k.kkkkk.k', '...k.k...'],
]
RAT = [
    ['.....gg.', '.gggggge', 'ggggggg.', 'p.g..g..'],
    ['.....gg.', '.gggggge', 'ggggggg.', '.g.gg...'],
]
CRITTER_COLOURS = {'k': '1e2234', 'e': 'd34242', 'g': '535870', 'p': 'ad6552'}


def pack(name, frames):
    """frames: {frame name: RGBA array} -> one webp + pixi JSON at plate scale (1 px = 1 plate px)"""
    pad = 1
    width = 0
    rows, x, y, rowh = [], 0, 0, 0
    places = {}
    for k, a in frames.items():
        h, w = a.shape[:2]
        if x + w > 1024:
            x, y, rowh = 0, y + rowh + pad, 0
        places[k] = (x, y, w, h)
        x += w + pad
        rowh = max(rowh, h)
        width = max(width, x)
    sheet = Image.new('RGBA', (width, y + rowh))
    meta = {}
    # Pixi caches frame names globally, so include the atlas path in the key.
    prefix = 'lk_' + name.replace('/', '_')
    for k, a in frames.items():
        px, py, w, h = places[k]
        sheet.alpha_composite(Image.fromarray(a), (px, py))
        meta[f'{prefix}_{k}'] = {'frame': {'x': px, 'y': py, 'w': w, 'h': h}, 'rotated': False, 'trimmed': False,
                   'spriteSourceSize': {'x': 0, 'y': 0, 'w': w, 'h': h}, 'sourceSize': {'w': w, 'h': h},
                   'anchor': {'x': 0, 'y': 0}}
    target = ART / f'{name}.json'
    target.parent.mkdir(parents=True, exist_ok=True)
    sheet.save(target.with_suffix('.webp'), lossless=True)
    target.write_text(json.dumps({'frames': meta, 'meta': {'image': target.with_suffix('.webp').name,
                      'size': {'w': sheet.width, 'h': sheet.height}, 'scale': '1'}}, separators=(',', ':')),
                      encoding='utf-8')
    print(f'  {name}: {len(frames)} frames, {sheet.size}, {target.with_suffix(".webp").stat().st_size // 1024} KB')


def main():
    layout = {}
    for (scene, orient), spec in SCENES.items():
        plate = np.asarray(Image.open(ART / scene / ('base.png' if orient == 'land' else 'base_portrait.png')).convert('RGBA'))
        frames, items = {}, []
        for i, box in enumerate(spec['flames']):
            for f, a in enumerate(flame_frames(plate, box)):
                frames[f'flame{i}_{f}'] = a
            items.append({'type': 'flame', 'frames': [f'flame{i}_{f}' for f in range(FRAMES)], 'x': box[0], 'y': box[1],
                          'fps': [9, 11, 10, 8][i % 4], 'phase': i * 2, 'emberX': box[0] + box[2] // 2, 'emberY': box[1]})
        for i, (cx, cy, rad) in enumerate(spec['glow']):
            a, at = glow_frame(plate, cx, cy, rad)
            if a is None:
                continue
            frames[f'glow{i}'] = a
            items.append({'type': 'glow', 'frames': [f'glow{i}'], 'x': at[0], 'y': at[1], 'phase': i * 0.37})
        if spec['lava']:
            lf, at = lava_frames(plate, spec['lava'], spec['flames'])
            for f, a in enumerate(lf):
                frames[f'lava_{f}'] = a
            if lf:
                items.append({'type': 'lava', 'frames': [f'lava_{f}' for f in range(FRAMES)], 'x': at[0], 'y': at[1], 'fps': 6})
        order = list(frames)
        for it in items:
            it['frames'] = [order.index(n) for n in it['frames']]
        if frames:
            pack(f'{scene}/life_{orient}', frames)
        layout[f'{scene}_{orient}'] = {'sheet': f'{scene}/life_{orient}' if frames else None, 'items': items}
    crit = {}
    for i, rows in enumerate(BAT):
        crit[f'bat_{i}'] = pixel_art(rows, CRITTER_COLOURS)
    for i, rows in enumerate(RAT):
        crit[f'rat_{i}'] = pixel_art(rows, CRITTER_COLOURS)
    pack('critters', crit)
    layout['critters'] = {'sheet': 'critters', 'bat': [0, 1], 'rat': [2, 3]}
    (APP / 'src/game/sceneLife.json').write_text(json.dumps(layout, indent=1), encoding='utf-8')


if __name__ == '__main__':
    main()
