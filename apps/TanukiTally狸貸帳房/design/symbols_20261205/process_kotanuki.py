# -*- coding: utf-8 -*-
"""Tanuki Tally: Kotanuki (the BONUS walker) and the key, from the 2026-12-05 sheets (design/art-source-20261205).

    python process_kotanuki.py

The walk (16 drawings, 144 px cells) and the key turn (15 drawings, 208 px cells) arrived as atlases
(motion-atlases/); they are copied as they are. Here the rest pose, the collect (8) and the landing (6) are cut to the
walk's own cell: the same 144 px, the figure as tall as the walk's (121 px: top 14, feet on y = 135) and the feet on
the walk's line (x = 71).

  - kotanuki-rest.png gives the standing pose; collect 1 and 8 and landing 6 ARE that drawing (README).
  - collect-01-04 / -05-08-v2: per sheet, the scale and ground from that sheet's rest drawing (1 / 8); every drawing
    keeps its feet's offset inside its own cell and its height above the ground line.
  - land-01-04 / -05-06 (only the middle two cells of the second sheet): the second sheet's last used cell is the
    standing pose (scale and ground); the first sheet takes the same scale and the same ground line.

Out: static/assets/sprites/kotanuki/{walk,collect,land,key}.webp + rest.webp, src/game/kotanukiFrames.json;
the BONUS tiles ttLoTELLER / ttUpTELLER (Kotanuki standing) and ttUpKEY (the key) on their 400 px canvas.
Contact sheets in D:/stake-tmp/tanuki/kotanuki/.
"""
import os, sys, json, shutil
import numpy as np
import cv2
from PIL import Image
from scipy import ndimage as ndi
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.abspath(os.path.join(HERE, '../../../../.claude/skills/frame-animation/scripts')))
from symbol_frames import load, bbox

APP = os.path.abspath(os.path.join(HERE, '../..'))
SRC = os.path.join(APP, 'design/art-source-20261205')
OUT = os.path.join(APP, 'static/assets/sprites/kotanuki')
TILES = os.path.join(APP, 'static/assets/tunnel')
JSON_OUT = os.path.join(APP, 'src/game/kotanukiFrames.json')
TMP = 'D:/stake-tmp/tanuki/kotanuki'
CELL, TOP, FOOT_Y, FOOT_X = 144, 14, 135, 71
H = FOOT_Y - TOP
os.makedirs(OUT, exist_ok=True); os.makedirs(TMP, exist_ok=True)


def cells(path, n=4, span=False):
    a = load(path, 'key')
    if span:   # only part of the sheet is drawn on: split the drawn span, not the whole width
        bx0, _, bx1, _ = bbox(a[..., 3] > 20); a = a[:, max(0, bx0 - 20):bx1 + 20]
    vis = a[..., 3] > 20; h, w = vis.shape
    cover = ndi.uniform_filter1d(vis.sum(0).astype(float), 7)
    cuts = [0]
    for i in range(1, n):
        c = int(w * i / n); r = int(w * 0.08)
        cuts.append(c - r + int(np.argmin(cover[c - r:c + r])))
    cuts.append(w)
    out = []
    for i in range(n):
        part = a[:, cuts[i]:cuts[i + 1]].copy(); m = part[..., 3] > 20
        lab, k = ndi.label(m)
        if k > 1:
            sizes = ndi.sum(m, lab, range(1, k + 1)); part[~np.isin(lab, [j + 1 for j, z in enumerate(sizes) if z >= 0.01 * sizes.max()])] = 0
        x0, y0, x1, y1 = bbox(part[..., 3] > 20)
        body = part[..., 3] > 20
        fm = body.copy(); fm[: y1 - max(6, int((y1 - y0) * 0.06))] = False
        fx = np.where(fm.any(0))[0]
        out.append({'img': part[y0:y1, x0:x1], 'x0': x0, 'y0': y0, 'y1': y1, 'h': y1 - y0,
                    'feet': (fx.min() + fx.max() + 1) / 2 - x0, 'feet_in_cell': (fx.min() + fx.max() + 1) / 2 - (i + 0.5) * w / n + cuts[i]})
    return out


def single(path):
    a = load(path, 'key'); m = a[..., 3] > 20
    lab, k = ndi.label(m)
    if k > 1:
        sizes = ndi.sum(m, lab, range(1, k + 1)); a[~np.isin(lab, [j + 1 for j, z in enumerate(sizes) if z >= 0.01 * sizes.max()])] = 0
    x0, y0, x1, y1 = bbox(a[..., 3] > 20)
    fm = a[..., 3] > 20; fm[: y1 - max(6, int((y1 - y0) * 0.06))] = False
    fx = np.where(fm.any(0))[0]
    return {'img': a[y0:y1, x0:x1], 'h': y1 - y0, 'feet': (fx.min() + fx.max() + 1) / 2 - x0}


def place(img, s, left, bottom):
    """premultiplied resize by s, its left edge at `left` and its bottom on `bottom` of a CELL x CELL tile"""
    f = img.astype(np.float32); f[..., :3] *= f[..., 3:4] / 255
    sz = (max(1, int(round(img.shape[1] * s))), max(1, int(round(img.shape[0] * s))))
    f = cv2.resize(f, sz, interpolation=cv2.INTER_AREA)
    tile = np.zeros((CELL, CELL, 4), np.float32)
    ox = int(round(left)); oy = int(round(bottom - sz[1]))
    x0, y0 = max(0, ox), max(0, oy); x1, y1 = min(CELL, ox + sz[0]), min(CELL, oy + sz[1])
    if x1 > x0 and y1 > y0:
        tile[y0:y1, x0:x1] = f[y0 - oy:y1 - oy, x0 - ox:x1 - ox]
    a = tile[..., 3:4]; rgb = np.where(a > 0, tile[..., :3] * 255 / np.maximum(a, 1e-6), 0)
    return np.concatenate([rgb, a], 2).round().clip(0, 255).astype(np.uint8)


rest = single(os.path.join(SRC, 'kotanuki-rest.png'))
s_rest = H / rest['h']
rest_tile = place(rest['img'], s_rest, FOOT_X - rest['feet'] * s_rest, FOOT_Y)


def sheet_tiles(sheet, ref, s=None, ground=None):
    """tiles of a sheet's drawings, placed against that sheet's reference drawing `ref`"""
    r = sheet[ref]
    s = s if s is not None else H / r['h']
    ground = ground if ground is not None else r['y1']
    out = []
    for d in sheet:
        dx = (d['feet_in_cell'] - r['feet_in_cell']) * s
        out.append(place(d['img'], s, FOOT_X + dx - d['feet'] * s, FOOT_Y + (d['y1'] - ground) * s))
    return out, s, ground


c1 = cells(os.path.join(SRC, 'kotanuki-collect-01-04.png'))
c2 = cells(os.path.join(SRC, 'kotanuki-collect-05-08-v2.png'))
t1, _, _ = sheet_tiles(c1, 0)
t2, _, _ = sheet_tiles(c2, 3)
collect = [rest_tile] + t1[1:] + t2[:3] + [rest_tile]
l2 = cells(os.path.join(SRC, 'kotanuki-land-05-06.png'), 2, span=True)
tl2, s_land, g_land = sheet_tiles(l2, 1)
l1 = cells(os.path.join(SRC, 'kotanuki-land-01-04.png'))
# the first landing sheet: same scale; its ground is where its landed drawings stand (the lowest feet on the sheet)
tl1, _, _ = sheet_tiles(l1, int(np.argmax([d['y1'] for d in l1])), s=s_land)
land = tl1 + [tl2[0], rest_tile]


def atlas(tiles, cols, name):
    rows = -(-len(tiles) // cols)
    sheet = Image.new('RGBA', (cols * CELL, rows * CELL), (0, 0, 0, 0))
    for i, t in enumerate(tiles):
        sheet.paste(Image.fromarray(t, 'RGBA'), ((i % cols) * CELL, (i // cols) * CELL))
    sheet.save(os.path.join(OUT, f'{name}.webp'), 'WEBP', quality=85, method=6, alpha_quality=90)
    bg = Image.new('RGBA', sheet.size, (27, 42, 82, 255)); bg.alpha_composite(sheet)
    bg.convert('RGB').save(os.path.join(TMP, f'{name}.jpg'), quality=88)
    return {'cell': CELL, 'cols': cols, 'n': len(tiles)}


data = {'foot': [FOOT_X, FOOT_Y], 'collect': atlas(collect, 4, 'collect'), 'land': atlas(land, 3, 'land')}
Image.fromarray(rest_tile, 'RGBA').save(os.path.join(OUT, 'rest.webp'), 'WEBP', quality=88, method=6, alpha_quality=92)
for name, src, cell in (('walk', 'walk-16', 144), ('key', 'key-15', 208)):
    shutil.copy(os.path.join(SRC, 'motion-atlases', f'{src}.webp'), os.path.join(OUT, f'{name}.webp'))
    j = json.load(open(os.path.join(SRC, 'motion-atlases', f'{src}.json'), encoding='utf-8'))
    w = j['meta']['size']['w']
    data[name] = {'cell': cell, 'cols': w // cell, 'n': len(j['frames'])}

# the BONUS tiles: Kotanuki standing and the key, centred on the tiles' 400 canvas
def tile400(img, fit):
    f = img.astype(np.float32); f[..., :3] *= f[..., 3:4] / 255
    s = fit / max(img.shape[:2]); sz = (int(round(img.shape[1] * s)), int(round(img.shape[0] * s)))
    f = cv2.resize(f, sz, interpolation=cv2.INTER_AREA)
    t = np.zeros((400, 400, 4), np.float32); ox, oy = (400 - sz[0]) // 2, (400 - sz[1]) // 2
    t[oy:oy + sz[1], ox:ox + sz[0]] = f
    a = t[..., 3:4]; rgb = np.where(a > 0, t[..., :3] * 255 / np.maximum(a, 1e-6), 0)
    return Image.fromarray(np.concatenate([rgb, a], 2).round().clip(0, 255).astype(np.uint8), 'RGBA')
tile400(rest['img'], 356).save(os.path.join(TILES, 'ttLoTELLER.png'), optimize=True)
tile400(rest['img'], 356).save(os.path.join(TILES, 'ttUpTELLER.png'), optimize=True)
key = single(os.path.join(SRC, 'key-rest.png'))
tile400(key['img'], 340).save(os.path.join(TILES, 'ttUpKEY.png'), optimize=True)
# the key's turn starts and ends on its rest drawing: shown over ttUpKEY at the same ink size and centre
ka = np.array(Image.open(os.path.join(OUT, 'key.webp')).convert('RGBA'))[:208, :208, 3] > 40
kx0, ky0, kx1, ky1 = bbox(ka)
data['key'].update({'fit': round(340 / 400 * 208 / max(kx1 - kx0, ky1 - ky0), 4),
                    'anchor': [round((kx0 + kx1) / 2 / 208, 4), round((ky0 + ky1) / 2 / 208, 4)]})
json.dump(data, open(JSON_OUT, 'w'), indent=1)
print(json.dumps(data), 'rest scale', round(s_rest, 3), 'land scale', round(s_land, 3))
