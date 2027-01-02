# -*- coding: utf-8 -*-
"""Swing Monkey: the bandleader's two big reactions (cheer, jazzFinale) as twelve hand drawings each (2026-12-05).

    python process_cast.py [a|b]

In: cast-{cheer,finale}-{1to4,5to8,9to12}-<c>.png (build_order.py) and the rig's rest pose rendered by
cast/tools (D:/stake-tmp/swing-cast/rest/out/rest.webp + rest.meta.json: x, y = the image's top-left in rig units,
pixi y down, `scale` = image px per rig unit).

Placement (Putt's sheet placement, per sheet): a sheet's scale comes from its rest drawing (drawing 1 on the first
sheet, 12 on the last; the middle sheet takes their mean), fitted by height to the rendered rest pose. Every drawing
keeps where it stands on its sheet: vertically from the sheet's ground line (the rest drawing's feet), horizontally
from its feet's offset inside its own cell, relative to the rest drawing's. So a jump stays a jump and a lean stays
a lean. Colours are matched to the rig's paint (per channel mean / spread under the figure, gently).

Out (Tunnel's castDrawn, played by components/CastDrawn.svelte):
  static/assets/sprites/castDrawn/rest.webp       the rendered rest pose (drawings 1 and 12 ARE this picture)
  static/assets/sprites/castDrawn/<clip>.webp     drawings 2..11, a 5 x 2 atlas
  src/game/castDrawnData.json                     per clip: cell box in rig units, holds (s, summing to the clip)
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
OUT = os.path.join(APP, 'static/assets/sprites/castDrawn')
JSON_OUT = os.path.join(APP, 'src/game/castDrawnData.json')
REST = 'D:/stake-tmp/swing-cast/rest/out'
TMP = 'D:/AI-work/temp/swing/cast_work'
CAND = sys.argv[1] if len(sys.argv) > 1 else 'a'
PX = 0.8                      # atlas px per rig unit (the figure shows at ~0.5-0.6 of rig size)
COLS = 5
# rig clip -> (sheet stem, duration s, hold weights of drawings 1..12)
CLIPS = {
    'cheer': ('cheer', 1.70, [0.8, 1.0, 1.4, 1.2, 1.1, 1.6, 1.1, 1.6, 1.8, 1.4, 1.0, 0.9]),
    'jazzFinale': ('finale', 1.80, [0.8, 1.1, 1.2, 1.3, 1.0, 1.2, 1.6, 1.4, 1.2, 1.6, 1.1, 0.9]),
}
os.makedirs(OUT, exist_ok=True); os.makedirs(TMP, exist_ok=True)

meta = json.load(open(os.path.join(REST, 'rest.meta.json'), encoding='utf-8'))
rest_img = np.array(Image.open(os.path.join(REST, 'rest.webp')).convert('RGBA'))
rs = meta['scale']
rb = bbox(rest_img[..., 3] > 40)
rest_h = (rb[3] - rb[1]) / rs                                  # rig units
rest_bottom = meta['y'] + rb[3] / rs
ra = rest_img[..., 3] > 40
foot = ra.copy(); foot[: rb[3] - int((rb[3] - rb[1]) * 0.08)] = False
fx = np.where(foot.any(0))[0]
rest_foot_x = meta['x'] + (fx.min() + fx.max() + 1) / 2 / rs
shutil.copy(os.path.join(REST, 'rest.webp'), os.path.join(OUT, 'rest.webp'))


def sheet_drawings(path, n=4):
    a = load(path, 'key'); vis = a[..., 3] > 20; h, w = vis.shape
    cover = ndi.uniform_filter1d(vis.sum(0).astype(float), 5)
    cuts = [0]
    for i in range(1, n):
        c = int(w * i / n); r = int(w * 0.09)
        cuts.append(c - r + int(np.argmin(cover[c - r:c + r])))
    cuts.append(w)
    # a piece belongs whole to the drawing that holds its middle: a straight cut took the fingertips off cheer 4
    piece, k = ndi.label(vis)
    size = ndi.sum(vis, piece, range(1, k + 1)) if k else []
    mid = [c[1] for c in ndi.center_of_mass(vis, piece, range(1, k + 1))] if k else []
    span = ndi.find_objects(piece)
    owner = np.zeros((h, w), int) - 1
    for i in range(n): owner[:, cuts[i]:cuts[i + 1]] = i
    for j in range(k):
        if span[j][1].stop - span[j][1].start < 1.25 * w / n:
            owner[piece == j + 1] = int(np.searchsorted(cuts, mid[j], 'right')) - 1
    out = []
    PADX = int(w * 0.06)
    for i in range(n):
        lo, hi = max(0, cuts[i] - PADX), min(w, cuts[i + 1] + PADX)
        part = a[:, lo:hi].copy(); part[owner[:, lo:hi] != i] = 0; mm = part[..., 3] > 20
        lab, k = ndi.label(mm)
        if k > 1:
            # the hat may be in the air: keep every sizeable piece
            sizes = ndi.sum(mm, lab, range(1, k + 1)); keep = [j + 1 for j, z in enumerate(sizes) if z >= 0.004 * sizes.max()]
            part[~np.isin(lab, keep)] = 0
        x0, y0, x1, y1 = bbox(part[..., 3] > 20)
        body = part[..., 3] > 20
        lab, k = ndi.label(body)
        if k > 1:
            sizes = ndi.sum(body, lab, range(1, k + 1)); body = lab == 1 + int(np.argmax(sizes))
        bx0, by0, bx1, by1 = bbox(body)
        fm = body.copy(); fm[: by1 - int((by1 - by0) * 0.08)] = False
        fxs = np.where(fm.any(0))[0]
        out.append({'img': part, 'box': (x0, y0, x1, y1), 'cut': lo, 'cell_c': (i + 0.5) * w / n - lo,
                    'feet_x': (fxs.min() + fxs.max() + 1) / 2, 'feet_y': by1, 'body_h': by1 - by0})
    return out


manifest = {'restKey': 'castDrawnRest', 'rest': {'x': meta['x'], 'y': meta['y'], 'scale': 1 / rs}, 'clips': {}}
rest_lab = cv2.cvtColor(np.ascontiguousarray(rest_img[..., :3]), cv2.COLOR_RGB2LAB).astype(np.float32)
rest_stats = [(rest_lab[..., c][rest_img[..., 3] > 200].mean(), rest_lab[..., c][rest_img[..., 3] > 200].std()) for c in range(3)]
for clip, (stem, dur, weights) in CLIPS.items():
    sheets = [sheet_drawings(os.path.join(HERE, f'cast-{stem}-{h}-{CAND}.png')) for h in ('1to4', '5to8', '9to12')]
    r1, r12 = sheets[0][0], sheets[2][3]
    k1, k3 = rest_h / r1['body_h'], rest_h / r12['body_h']            # rig units per sheet px
    ref = [(k1, r1), ((k1 + k3) / 2, None), (k3, r12)]
    # colours: drawing 1 against the rig's paint
    a1 = r1['img']; m1 = a1[..., 3] > 200
    l1 = cv2.cvtColor(np.ascontiguousarray(a1[..., :3]), cv2.COLOR_RGB2LAB).astype(np.float32)
    d_stats = [(l1[..., c][m1].mean(), l1[..., c][m1].std()) for c in range(3)]
    placed = []                                                   # (rgba in rig px at PX, x0, y0 in rig units)
    for si, sheet in enumerate(sheets):
        k, rd = ref[si]
        if rd is None:                                            # the middle sheet: the outer sheets' ground and offset
            ground = (r1['feet_y'] + r12['feet_y']) / 2
            off0 = ((r1['feet_x'] - r1['cell_c']) + (r12['feet_x'] - r12['cell_c'])) / 2
        else:
            ground, off0 = rd['feet_y'], rd['feet_x'] - rd['cell_c']
        for j, d in enumerate(sheet):
            n = si * 4 + j + 1
            if n in (1, 12):
                continue
            img = d['img']
            L = cv2.cvtColor(np.ascontiguousarray(img[..., :3]), cv2.COLOR_RGB2LAB).astype(np.float32)
            for c in range(3):
                g = min(1.1, max(0.9, rest_stats[c][1] / max(1, d_stats[c][1])))
                L[..., c] = (L[..., c] - d_stats[c][0]) * g + rest_stats[c][0]
            img = np.dstack([cv2.cvtColor(L.clip(0, 255).astype(np.uint8), cv2.COLOR_LAB2RGB), img[..., 3]])
            x0, y0, x1, y1 = d['box']
            crop = img[y0:y1, x0:x1]
            # sheet px -> rig units: the feet's offset in the cell, the height above the ground line
            dx = (d['feet_x'] - d['cell_c']) - off0
            rx0 = rest_foot_x + (x0 - d['feet_x']) * k + dx * k
            ry0 = rest_bottom + (y0 - ground) * k
            s = k * PX
            sz = (max(1, int(round(crop.shape[1] * s))), max(1, int(round(crop.shape[0] * s))))
            f = crop.astype(np.float32); f[..., :3] *= f[..., 3:4] / 255
            f = cv2.resize(f, sz, interpolation=cv2.INTER_AREA)
            a = f[..., 3:4]; rgb = np.where(a > 0, f[..., :3] * 255 / np.maximum(a, 1e-6), 0)
            placed.append((np.concatenate([rgb, a], 2).round().clip(0, 255).astype(np.uint8), rx0, ry0))
    # one cell box (rig units) for all ten, 16 px aligned in the atlas
    X0 = min(p[1] for p in placed); Y0 = min(p[2] for p in placed)
    X1 = max(p[1] + p[0].shape[1] / PX for p in placed); Y1 = max(p[2] + p[0].shape[0] / PX for p in placed)
    cw = -(-int(np.ceil((X1 - X0) * PX + 4)) // 16) * 16; ch = -(-int(np.ceil((Y1 - Y0) * PX + 4)) // 16) * 16
    rows = -(-len(placed) // COLS)
    sheet = Image.new('RGBA', (COLS * cw, rows * ch), (0, 0, 0, 0))
    for i, (im, x, y) in enumerate(placed):
        px, py = int(round((x - X0) * PX)) + 2, int(round((y - Y0) * PX)) + 2
        sheet.alpha_composite(Image.fromarray(im, 'RGBA'), ((i % COLS) * cw + px, (i // COLS) * ch + py))
    path = os.path.join(OUT, f'{clip}.webp')
    sheet.save(path, 'WEBP', quality=85, method=6, alpha_quality=90)
    w = np.array(weights, float); holds = np.round(w / w.sum() * dur * 60) / 60
    holds[-1] = round(dur - holds[:-1].sum(), 4)
    manifest['clips'][clip] = {'key': f'castDrawn_{clip}', 'x': round(float(X0 - 2 / PX), 2), 'y': round(float(Y0 - 2 / PX), 2),
                               'w': cw, 'h': ch, 'cols': COLS, 'scale': 1 / PX, 'holds': [round(float(h), 4) for h in holds]}
    print(clip, sheet.size, os.path.getsize(path) // 1024, 'KB', 'k', round(k1, 3), round(k3, 3), 'holds', holds.round(3).tolist())

    # preview: the twelve on one ground, rig units -> 0.5 px
    P = 0.5; W_, H_ = 900, 700; ox, oy = 450, 600
    tiles = []
    for n in range(12):
        t = np.full((H_, W_, 3), (60, 30, 45), np.uint8)
        if n in (0, 11):
            im = cv2.resize(rest_img, (int(rest_img.shape[1] * P / rs), int(rest_img.shape[0] * P / rs)), interpolation=cv2.INTER_AREA); x, y = meta['x'], meta['y']
        else:
            im0, x, y = placed[n - 1]; im = cv2.resize(im0, (max(1, int(im0.shape[1] * P / PX)), max(1, int(im0.shape[0] * P / PX))), interpolation=cv2.INTER_AREA)
        px, py = int(ox + x * P), int(oy + y * P)
        T = Image.fromarray(t).convert('RGBA'); T.alpha_composite(Image.fromarray(im, 'RGBA'), (max(0, px), max(0, py)))
        T = np.array(T.convert('RGB')); T[oy, :] = (200, 200, 200)
        tiles.append(T[:, 150:750])
    Image.fromarray(np.hstack(tiles)).resize((600 * 12 // 2, H_ // 2)).save(os.path.join(TMP, f'{clip}_{CAND}.jpg'), quality=85)
json.dump(manifest, open(JSON_OUT, 'w'), indent=1)
print('rest', meta, 'rest foot x', round(rest_foot_x, 1), 'bottom', round(rest_bottom, 1))
