"""The face, in parts (cast v3, 2026-12-26).

The head is the open-eyed smile, whole. Its eyes are holes: behind them a white, a pupil that can look about and a lid
that slides down. Every other expression is a soft-edged patch over the eyes or over the mouth, so eyes and mouths go
together freely and nothing round them moves when they change.

Works in the pixels of the expression sheets (1284x1225, 2.918 px per canvas px).
    python face.py mg|fg <layer folder>
"""
import importlib
import json
import sys
from pathlib import Path

import cv2
import numpy as np

from cutlib import INK, grow, load, region, save, shrink, soft

HERE = Path(__file__).resolve().parent
WHO = sys.argv[1]
OUT = Path(sys.argv[2])
CAST = HERE.parent / 'source/putt/cast'
F = importlib.import_module(f'face_{WHO}')
S = 2.918
H, W = 1225, 1284
yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)


def original():
    """the drawing itself, brought onto the same pixels"""
    raw = load(CAST / f'{WHO}.png')
    k, x0, y0 = F.CANVAS
    X = x0 + ((60 + (xx + .5) / S) - 0) * k - .5
    Y = y0 + ((yy + .5) / S) * k - .5
    p = raw.copy()
    p[..., :3] *= p[..., 3:] / 255
    g = np.clip(cv2.remap(p, X, Y, cv2.INTER_CUBIC), 0, 255)
    g[..., :3] = np.where(g[..., 3:] > 1, np.clip(g[..., :3] / np.maximum(g[..., 3:], 1) * 255, 0, 255), 0)
    return g


names = sorted({n for n in list(F.EYES.values()) + list(F.MOUTHS.values()) + [F.BASE]})
ims = {n: original() if n == 'neutral' else load(CAST / WHO / 'expressions' / f'{n}.png') for n in names}
base = ims[F.BASE]
grey = lambda im: cv2.cvtColor((im[..., :3] * im[..., 3:] / 255 + 128 * (1 - im[..., 3:] / 255)).astype(np.uint8), cv2.COLOR_RGB2GRAY)
E = region((H, W), F.EYES_PATCH)
M = region((H, W), F.MOUTH_PATCH)
CHIN = region((H, W), F.HEAD, False)

# the sheets sit a pixel or two apart: lay every one on the base by what does not change (cap, ears, fur, nose)
still = (CHIN & ~grow(E, 10) & ~grow(M, 10)) | region((H, W), F.NOSE)
for n in names:
    if n == F.BASE:
        continue
    warp = np.eye(2, 3, dtype=np.float32)
    x0, y0, x1, y1 = F.BOX
    half = lambda im: cv2.resize(im[y0:y1, x0:x1], None, fx=.5, fy=.5, interpolation=cv2.INTER_AREA)
    how = cv2.MOTION_EUCLIDEAN
    if hasattr(F, 'START'):                            # sheets drawn at another size than the base: scale as well
        k_, tx, ty = F.START
        warp = np.array([[k_, 0, (k_ * x0 + tx - x0) / 2], [0, k_, (k_ * y0 + ty - y0) / 2]], np.float32)
        how = cv2.MOTION_AFFINE
    cc, warp = cv2.findTransformECC(half(grey(base)), half(grey(ims[n])), warp, how,
                                    (cv2.TERM_CRITERIA_EPS | cv2.TERM_CRITERIA_COUNT, 50, 1e-5), half((still * 255).astype(np.uint8)) // 200 * 200, 5)
    warp[:, 2] = warp[:, 2] * 2 + .5 * (warp[:, 0] + warp[:, 1] - np.array([1, 1])[:]) * 0
    T = np.eye(3)
    T[:2] = warp
    O = np.array([[1, 0, x0], [0, 1, y0], [0, 0, 1.0]])
    T = O @ T @ np.linalg.inv(O)
    im = ims[n].copy()
    im[..., :3] *= im[..., 3:] / 255
    im = cv2.warpAffine(im, T[:2].astype(np.float32), (W, H), flags=cv2.INTER_CUBIC | cv2.WARP_INVERSE_MAP)
    im = np.clip(im, 0, 255)
    im[..., :3] = np.where(im[..., 3:] > 1, np.clip(im[..., :3] / np.maximum(im[..., 3:], 1) * 255, 0, 255), 0)
    c = np.array([*F.EYES_PATCH[0], 1.0])
    print(f'{n:13s} cc {cc:.4f}  moved {np.round((T @ c - c)[:2], 2)}')
    ims[n] = im

# the drawings differ a little in tone: bring every one's skin to the base's
skin = lambda im: (im[..., 0] > 205) & (im[..., 1] > 120) & (im[..., 1] < 205) & (im[..., 2] < 150) & (im[..., 0] - im[..., 2] > 70)
for n in names:
    if n == F.BASE:
        continue
    for zone in (E, M):
        both = zone & skin(base) & skin(ims[n])
        gain = np.median(base[both][:, :3], 0) / np.median(ims[n][both][:, :3], 0)
        z = cv2.GaussianBlur(grow(zone, 6).astype(np.float32), (0, 0), 4)[..., None]
        # skin takes the whole correction, ink and teeth next to none of it
        w = np.clip((ims[n][..., :1] - 120) / 80, 0, 1) * np.clip((ims[n][..., :1] - ims[n][..., 2:3] - 30) / 50, 0, 1)
        ims[n][..., :3] = np.clip(ims[n][..., :3] * (1 + (gain - 1) * z * w), 0, 255)
    print(f'{n:13s} tone {np.round(gain, 3)}')

layers = {}


def feather(m, r):
    return np.clip(cv2.GaussianBlur(shrink(m, r).astype(np.float32), (0, 0), r * 0.62), 0, 1)


# ── the head, with holes for the eyes ────────────────────────────────────────
head = base.copy()
a = soft(CHIN) if F.HEAD_SOFT else CHIN.astype(np.float32)
near = grow(~CHIN & (base[..., 3] > 8), 3)
head[..., 3] = base[..., 3] * np.where(near, a, CHIN)
ink = CHIN & grow(~CHIN & (base[..., 3] > 8), 4)
lumi = base[..., :3].mean(-1)
k = np.clip((lumi - 26) / 20, 0, 1) * ink
head[..., :3] = head[..., :3] * (1 - k[..., None]) + INK * k[..., None]
holes = {s: region((H, W), F.HOLE[s]) for s in 'LR'}
for s in 'LR':
    head[..., 3] *= 1 - soft(holes[s], 0.9)
layers['head'] = head

# ── behind the holes ─────────────────────────────────────────────────────────
rng = np.random.default_rng(3)
grain = cv2.GaussianBlur(rng.normal(0, 1, (H, W)).astype(np.float32), (0, 0), 1.1)
grain /= grain.std()
back = np.zeros((H, W, 4), np.float32)
for s in 'LR':
    m = grow(holes[s], 7)
    # a soft shade under the upper lid
    top = np.zeros((H, W), np.float32)
    ys = np.where(holes[s].any(0), holes[s].argmax(0), 0)
    d = yy - ys[None]
    shade = np.clip(1 - d / 9, 0, 1) * holes[s].any(0)[None]
    c = np.array(getattr(F, 'WHITE', (253, 251, 238)), np.float32) * (1 - 0.16 * shade[..., None]) + grain[..., None] * 1.2
    back[m, :3] = np.clip(c, 0, 255)[m]
    back[m, 3] = 255
layers['eyeback'] = back
for s in 'LR':
    cx, cy, rx, ry, tilt = F.PUPIL[s]
    ca, sa = np.cos(np.radians(tilt)), np.sin(np.radians(tilt))
    u = ((xx - cx) * ca + (yy - cy) * sa) / rx
    v = (-(xx - cx) * sa + (yy - cy) * ca) / ry
    r = np.hypot(u, v)
    px = 1 / rx
    im = np.zeros((H, W, 4), np.float32)
    brown = np.array(F.IRIS, np.float32)
    iris = np.clip((r - 0.66) / 0.10, 0, 1) * np.clip((0.90 - r) / 0.06, 0, 1) * np.clip(0.55 + 0.6 * v, 0.12, 1)
    im[..., :3] = np.array([4, 8, 7], np.float32) * (1 - iris[..., None]) + brown * iris[..., None]
    gx, gy, gr = F.GLINT[s]
    g = np.clip((gr - np.hypot(xx - gx, yy - gy)) + .5, 0, 1)
    im[..., :3] = im[..., :3] * (1 - g[..., None]) + np.array([246, 247, 246], np.float32) * g[..., None]
    im[..., 3] = 255 * np.clip((1 - r) / px + .5, 0, 1)
    layers[f'pupil{s}'] = im
    # the lid: skin with a lash line along its lower edge, drawn where it is when shut
    lo = np.array(F.LID[s], float)
    line = np.interp(xx[0], lo[:, 0], lo[:, 1])[None] - 2.0
    x0, x1 = lo[0, 0], lo[-1, 0]
    skin = np.array(F.LIDSKIN, np.float32) + grain[..., None] * 3.0
    tone = np.clip((line - yy) / F.TRAVEL[s], 0, 1)[..., None]
    skin = skin * (0.90 + 0.10 * tone)
    im = np.zeros((H, W, 4), np.float32)
    m = (yy < line + 4.5) & (yy > line - F.TRAVEL[s] - 16) & (xx > x0) & (xx < x1)
    lash = np.clip((yy - (line - 5.0)) / 1.6, 0, 1)
    im[..., :3] = np.clip(skin, 0, 255) * (1 - lash[..., None]) + INK * lash[..., None]
    im[..., 3] = 255 * soft(m)
    layers[f'lid{s}'] = im

# ── the patches ──────────────────────────────────────────────────────────────
fe, fm = feather(E, F.SOFT), feather(M, F.SOFT)
inside = shrink(base[..., 3] > 250, 2).astype(np.float32)
for part, f, table in (('eyes', fe, F.EYES), ('mouth', fm, F.MOUTHS)):
    for name, src in table.items():
        im = ims[src].copy()
        own = getattr(F, 'OWN_PATCH', {}).get(name)       # an expression whose lines run elsewhere
        g = f if own is None else feather(region((H, W), own), F.SOFT)
        im[..., 3] = 255 * g * inside * np.clip(ims[src][..., 3] / 255, 0, 1)
        layers[f'{part}_{name}'] = im
for k, im in layers.items():
    im[..., :3] = np.where(im[..., 3:] > 0, im[..., :3], 0)
    save(OUT / f'{k}.png', im)
json.dump({'face': sorted(layers)}, open(OUT / 'face.json', 'w'))
