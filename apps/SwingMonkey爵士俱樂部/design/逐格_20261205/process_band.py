# -*- coding: utf-8 -*-
"""Swing Monkey: the band corner as eight drawings on a clean plate (2026-12-05).

    python process_band.py [a|b]

1. The plate (band-plate-<c>.png, an image edit of the backdrop with the bass, its stool and the drum kit removed) is
   registered to bg_base.png (ECC on the curtains, away from the band) and blended in over the band corner only, with
   a feathered mask round where the backdrop and the plate differ. bg_feature.png is a linear grade of bg_base.png
   (per channel gain + offset, residual ~2 levels), so its plate is the same patch through that grade.
2. The drawings (band-band-swing-1to4-<c>.png, -5to8-<c>.png) are cut from their magenta sheets and placed by where
   they stand ON THE SHEET (Putt's sheet placement): drawing 1 is fitted to the backdrop's own instruments (height,
   bottom and right edge of the difference mask), drawing 8 to drawing 1, and every other drawing keeps that sheet's
   scale and its offset inside its own cell. Colours are matched to the painted instruments (mean / spread per
   channel under the mask).
3. Out: the two backgrounds (originals kept in this folder as orig_bg_*.png), the atlas
   static/assets/sprites/bandFrames/band.webp (drawing 1 = the resting band, then 2..7) and src/game/bandFrames.json
   (cell box in the 1920 x 1080 backdrop, holds, the FG tint).

Previews go to D:/stake-tmp/swingframes/band.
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
BG = os.path.join(APP, 'static/assets/sprites/sushiBackground')
OUT = os.path.join(APP, 'static/assets/sprites/bandFrames')
JSON_OUT = os.path.join(APP, 'src/game/bandFrames.json')
TMP = 'D:/stake-tmp/swingframes/band'
CAND = sys.argv[1] if len(sys.argv) > 1 else 'a'
BAND = (0, 100, 470, 780)          # the band corner in the 1920 x 1080 backdrop (build_order.py BAND_BOX, a little wider)
HOLDS = [120, 110, 120, 170, 170, 120, 110, 120]
COLS = 4
os.makedirs(TMP, exist_ok=True); os.makedirs(OUT, exist_ok=True)

# the originals stay in the design folder: re-runs always start from them
for n in ('bg_base', 'bg_feature'):
    keep = os.path.join(HERE, f'orig_{n}.png')
    if not os.path.exists(keep):
        shutil.copy(os.path.join(BG, f'{n}.png'), keep)
base = np.array(Image.open(os.path.join(HERE, 'orig_bg_base.png')).convert('RGB'))
feat = np.array(Image.open(os.path.join(HERE, 'orig_bg_feature.png')).convert('RGB'))
H, W = base.shape[:2]

# ---- 1. the plate -----------------------------------------------------------------------------------------------
plate = np.array(Image.open(os.path.join(HERE, f'band-plate-{CAND}.png')).convert('RGB').resize((W, H), Image.LANCZOS))
g0 = cv2.cvtColor(base, cv2.COLOR_RGB2GRAY).astype(np.float32); g1 = cv2.cvtColor(plate, cv2.COLOR_RGB2GRAY).astype(np.float32)
m = np.zeros((H, W), np.uint8); m[0:720, 480:1300] = 1
Wm = np.eye(2, 3, dtype=np.float32)
cc, Wm = cv2.findTransformECC(cv2.GaussianBlur(g0, (0, 0), 2), cv2.GaussianBlur(g1, (0, 0), 2), Wm, cv2.MOTION_AFFINE,
                              (cv2.TERM_CRITERIA_EPS | cv2.TERM_CRITERIA_COUNT, 200, 1e-6), m, 5)
plate = cv2.warpAffine(plate, Wm, (W, H), flags=cv2.INTER_LINEAR | cv2.WARP_INVERSE_MAP, borderMode=cv2.BORDER_REFLECT)
print('plate ECC', round(float(cc), 3), Wm.round(4).tolist())

# levels: the editor re-rendered the whole picture; match the plate to the backdrop round the band (outside it)
ring = np.zeros((H, W), bool); ring[BAND[1]:BAND[3] + 120, BAND[0]:BAND[2] + 160] = True; ring[BAND[1]:BAND[3], BAND[0]:BAND[2]] = False
p = plate.astype(np.float32)
for c in range(3):
    a = base[..., c][ring].astype(float); b = p[..., c][ring]
    p[..., c] = (p[..., c] - b.mean()) * (a.std() / max(1, b.std())) + a.mean()
plate = p.clip(0, 255).astype(np.uint8)

diff = cv2.GaussianBlur(np.abs(base.astype(np.int16) - plate.astype(np.int16)).max(2).astype(np.float32), (0, 0), 3)
inst = np.zeros((H, W), bool); inst[BAND[1]:BAND[3], BAND[0]:BAND[2]] = diff[BAND[1]:BAND[3], BAND[0]:BAND[2]] > 38
lab, k = ndi.label(inst)
if k > 1:
    sizes = ndi.sum(inst, lab, range(1, k + 1)); inst = np.isin(lab, [i + 1 for i, s in enumerate(sizes) if s > 0.03 * sizes.max()])
inst = ndi.binary_closing(inst, iterations=6); inst = ndi.binary_fill_holes(inst)
mask = cv2.GaussianBlur(ndi.binary_dilation(inst, iterations=26).astype(np.float32), (0, 0), 14)
mask[:, BAND[2] + 60:] = 0
mask = cv2.GaussianBlur(mask, (0, 0), 6)[..., None]
new_base = (base * (1 - mask) + plate * mask).round().astype(np.uint8)

# FG: the same grade the original pair has
X = base.reshape(-1, 3).astype(float); Y = feat.reshape(-1, 3).astype(float)
grade = []
for c in range(3):
    A = np.vstack([X[::7, c], np.ones(len(X[::7]))]).T; sol = np.linalg.lstsq(A, Y[::7, c], rcond=None)[0]; grade.append(sol)
graded = np.dstack([plate[..., c] * grade[c][0] + grade[c][1] for c in range(3)]).clip(0, 255)
new_feat = (feat * (1 - mask) + graded * mask).round().astype(np.uint8)
print('grade', [[round(float(v), 3) for v in g] for g in grade])

# ---- 2. the drawings ----------------------------------------------------------------------------------------------
def sheet_drawings(path, n=4):
    a = load(path, 'key'); vis = a[..., 3] > 20; h, w = vis.shape
    cover = ndi.uniform_filter1d(vis.sum(0).astype(float), 5)
    cuts = [0]
    for i in range(1, n):
        c = int(w * i / n); r = int(w * 0.09)
        cuts.append(c - r + int(np.argmin(cover[c - r:c + r])))
    cuts.append(w)
    out = []
    for i in range(n):
        part = a[:, cuts[i]:cuts[i + 1]].copy(); mm = part[..., 3] > 20
        lab, k = ndi.label(mm)
        if k > 1:
            sizes = ndi.sum(mm, lab, range(1, k + 1)); keep = [j + 1 for j, z in enumerate(sizes) if z >= 0.02 * sizes.max()]
            part[~np.isin(lab, keep)] = 0
        x0, y0, x1, y1 = bbox(part[..., 3] > 20)
        out.append((part[y0:y1, x0:x1], (cuts[i] + x0, y0, cuts[i] + x1, y1), (i + 0.5) * w / n))
    return out


def warp(img, M, size):
    f = img.astype(np.float32); f[..., :3] *= f[..., 3:4] / 255
    o = cv2.warpAffine(f, M, size, flags=cv2.INTER_AREA if M[0, 0] < 1 else cv2.INTER_LINEAR, borderValue=(0, 0, 0, 0))
    a = o[..., 3:4]
    rgb = np.where(a > 0, o[..., :3] * 255 / np.maximum(a, 1e-6), 0)
    return np.concatenate([rgb, a], 2).round().clip(0, 255).astype(np.uint8)


# The painted group, measured on the backdrop by eye (the difference mask misses the bass's scroll, which the editor
# left on the plate too, and takes in the amp behind the kit): scroll top, the kit's right-hand stand legs, the floor.
TARGET = (0, 112, 412, 745)
regs = {}
target = TARGET
for si, half_ in enumerate(('1to4', '5to8')):
    ds = sheet_drawings(os.path.join(HERE, f'band-band-swing-{half_}-{CAND}.png'))
    ri = 0 if si == 0 else 3
    rest, (rx0, ry0, rx1, ry1), rc = ds[ri]
    tx0, ty0, tx1, ty1 = target
    s0 = (ty1 - ty0) / (ry1 - ry0)                     # height decides the scale (the bass is cut by the left edge)
    M = np.array([[s0, 0, tx1 - s0 * rx1], [0, s0, ty1 - s0 * ry1]], np.float32)   # right edge and floor line
    rcx = (rx0 + rx1) / 2 - rc
    for j, (d, (x0, y0, x1, y1), cc_) in enumerate(ds):
        n = (1 + j) if si == 0 else (5 + j)
        dx = ((x0 + x1) / 2 - cc_) - rcx
        Mj = M.copy(); Mj[0, 2] = M[0, 2] + s0 * ((rx0 + rx1) / 2 - (x0 + x1) / 2 + dx)
        Mj = Mj @ np.array([[1, 0, x0], [0, 1, y0], [0, 0, 1]], np.float32)
        regs[n] = warp(d, Mj[:2], (W, H))
    if si == 0:
        target = bbox(regs[1][..., 3] > 40)            # drawing 8 is fitted to drawing 1, not to the painting

# colours: drawing 1 against the painted instruments
src = regs[1]; sm = src[..., 3] > 200; tm = inst & (diff > 60)
lab_t = cv2.cvtColor(base, cv2.COLOR_RGB2LAB).astype(np.float32)
stats = []
for c in range(3):
    t = lab_t[..., c][tm]; stats.append((t.mean(), t.std()))
lab_s1 = cv2.cvtColor(np.ascontiguousarray(src[..., :3]), cv2.COLOR_RGB2LAB).astype(np.float32)
ref = [(lab_s1[..., c][sm].mean(), lab_s1[..., c][sm].std()) for c in range(3)]
for n in range(1, 9):
    r = regs[n]; L = cv2.cvtColor(np.ascontiguousarray(r[..., :3]), cv2.COLOR_RGB2LAB).astype(np.float32)
    for c in range(3):
        k_ = stats[c][1] / max(1, ref[c][1]); k_ = min(1.15, max(0.75, k_))
        L[..., c] = (L[..., c] - ref[c][0]) * k_ + stats[c][0]
    regs[n] = np.dstack([cv2.cvtColor(L.clip(0, 255).astype(np.uint8), cv2.COLOR_LAB2RGB), r[..., 3]])

# the bass's old scroll, which the editor left on the plate (it shows while the drawn bass leans away): filled in
scroll = np.zeros((H, W), np.uint8); cv2.ellipse(scroll, (22, 160), (34, 58), 0, 0, 360, 1, -1)
new_base = cv2.inpaint(new_base, scroll, 9, cv2.INPAINT_TELEA)
new_feat = cv2.inpaint(new_feat, scroll, 9, cv2.INPAINT_TELEA)

# the floor under the drawn band: a soft contact shadow from drawing 1's feet, baked into both plates
a1 = regs[1][..., 3].astype(np.float32) / 255
fy1 = bbox(a1 > 0.5)[3]
feet = np.zeros_like(a1); feet[fy1 - 40:fy1, :] = a1[fy1 - 40:fy1, :]
shadow = cv2.GaussianBlur(cv2.dilate(feet, np.ones((5, 31), np.uint8)), (0, 0), 9)
shadow = np.roll(shadow, 6, axis=0)
shadow = (shadow / max(1e-6, shadow.max())).clip(0, 1)[..., None] * 0.38
new_base = (new_base * (1 - shadow)).round().astype(np.uint8)
new_feat = (new_feat * (1 - shadow)).round().astype(np.uint8)
Image.fromarray(new_base).save(os.path.join(BG, 'bg_base.png'), optimize=True)
Image.fromarray(new_feat).save(os.path.join(BG, 'bg_feature.png'), optimize=True)

# ---- 3. out -----------------------------------------------------------------------------------------------------
cells = [regs[1]] + [regs[n] for n in range(2, 8)]
vis = np.zeros((H, W), bool)
for c in cells: vis |= c[..., 3] > 0
x0, y0, x1, y1 = bbox(vis)
x0, y0 = max(0, x0 - 4) // 16 * 16, max(0, y0 - 4) // 16 * 16
x1, y1 = min(W, -(-(x1 + 4) // 16) * 16), min(H, -(-(y1 + 4) // 16) * 16)
w, h = x1 - x0, y1 - y0
rows = -(-len(cells) // COLS)
sheet = Image.new('RGBA', (COLS * w, rows * h), (0, 0, 0, 0))
for i, c in enumerate(cells):
    sheet.paste(Image.fromarray(c[y0:y1, x0:x1], 'RGBA'), ((i % COLS) * w, (i // COLS) * h))
path = os.path.join(OUT, 'band.webp')
sheet.save(path, 'WEBP', quality=85, method=6, alpha_quality=90)
gain = [min(1.0, (grade[c][0] * 140 + grade[c][1]) / 140) for c in range(3)]
tint = int(round(gain[0] * 255)) << 16 | int(round(gain[1] * 255)) << 8 | int(round(gain[2] * 255))
json.dump({'canvas': [W, H], 'x': int(x0), 'y': int(y0), 'w': int(w), 'h': int(h), 'cols': COLS, 'holds': HOLDS, 'featureTint': tint},
          open(JSON_OUT, 'w'), indent=1)
print('atlas', sheet.size, os.path.getsize(path) // 1024, 'KB', 'box', (x0, y0, w, h), 'tint', hex(tint))

# previews: the new plates, and the eight drawings on the plate
Image.fromarray(new_base).resize((960, 540)).save(os.path.join(TMP, f'plate_base_{CAND}.jpg'), quality=85)
Image.fromarray(np.hstack([base[0:800, 0:600], new_base[0:800, 0:600]])).save(os.path.join(TMP, f'plate_cmp_{CAND}.jpg'), quality=85)
tiles = []
for n in [1, 2, 3, 4, 5, 6, 7, 1]:
    c = cells[0] if n == 1 else regs[n]
    bgc = new_base.astype(np.float32); a = c[..., 3:4] / 255.0
    o = (bgc * (1 - a) + c[..., :3] * a)[0:800, 0:560]
    tiles.append(o.astype(np.uint8))
strip = np.hstack(tiles)
Image.fromarray(strip).resize((strip.shape[1] // 2, strip.shape[0] // 2)).save(os.path.join(TMP, f'band_strip_{CAND}.jpg'), quality=85)
Image.fromarray(np.hstack([base[0:800, 0:560], tiles[0]])).save(os.path.join(TMP, f'rest_vs_orig_{CAND}.jpg'), quality=88)
