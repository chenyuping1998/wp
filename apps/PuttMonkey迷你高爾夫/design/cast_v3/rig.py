"""Layers -> a Spine 4.2 skeleton (cast v3, 2026-12-26).

    python rig.py mg|fg <layer folder> <out folder>

Every layer becomes one mesh over the whole part: a sleeve runs on into the forearm and the hand, a thigh into the
shoe. What a vertex follows comes from smooth fields solved on the part's own pixels between a few places that are
pinned to one bone (`Field.solve`), so a joint bends over a stretch of cloth or fur instead of along a cut. Half-turn
helper bones sit in the shoulder, elbow and wrist: without them a bend pinches the limb.
"""
import importlib
import json
import math
import sys
from pathlib import Path

import cv2
import numpy as np
from scipy import sparse
from scipy.sparse.linalg import splu

from cutlib import along, grow, load, region, shrink, spline

WHO, SRC, OUT = sys.argv[1], Path(sys.argv[2]), Path(sys.argv[3])
OUT.mkdir(parents=True, exist_ok=True)
R = importlib.import_module(f'rig_{WHO}')
TEXEL = getattr(R, 'TEXEL', 1.5)                       # atlas pixels per skeleton unit

# ── coordinates ──────────────────────────────────────────────────────────────
# drawing px (y down) <-> canvas (560x912, y down) <-> skeleton (y up, the ground between the shoes at 0,0)
K, X0, Y0 = R.CANVAS                                   # X = X0 + cx * K
SHEET = 2.918


class Space:
    def __init__(self, k, x0, y0):
        self.k, self.x0, self.y0 = k, x0, y0           # layer px = x0 + canvas * k

    def skel(self, p):
        p = np.asarray(p, float)
        return np.stack([(p[..., 0] - self.x0) / self.k - 280, 904 - (p[..., 1] - self.y0) / self.k], -1)

    def draw(self, p):
        """layer px -> px of the drawing, which all of rig_xx.py is written in"""
        p = np.asarray(p, float)
        return np.stack([X0 + (p[..., 0] - self.x0) / self.k * K, Y0 + (p[..., 1] - self.y0) / self.k * K], -1)


ORIG = Space(K, X0, Y0)
FACE = Space(SHEET, -60 * SHEET, 0)
sk = lambda x, y: ORIG.skel(np.array([x, y], float))

# ── bones ────────────────────────────────────────────────────────────────────
world = {}
bones = []
order = {}
for b in R.BONES:
    name, parent, at = b['name'], b.get('parent'), b.get('at')
    pos = np.array([0.0, 0.0]) if at is None else (world[at][0] if isinstance(at, str) else sk(*at))
    rot = 0.0
    length = 0
    if 'to' in b:
        tip = sk(*b['to'])
        d = tip - pos
        rot, length = math.degrees(math.atan2(d[1], d[0])), float(np.hypot(*d))
    if 'rot' in b:
        rot = b['rot'] if not isinstance(b['rot'], str) else world[b['rot']][1]
    world[name] = (pos, rot, parent, length)
    out = {'name': name}
    if parent:
        out['parent'] = parent
        pp, pr = world[parent][0], world[parent][1]
        a = math.radians(-pr)
        d = pos - pp
        x, y = d[0] * math.cos(a) - d[1] * math.sin(a), d[0] * math.sin(a) + d[1] * math.cos(a)
        r = (rot - pr + 540) % 360 - 180
        for k, v in (('rotation', r), ('x', x), ('y', y)):
            if abs(v) > 1e-4:
                out[k] = round(v, 3)
    if length:
        out['length'] = round(length, 2)
    order[name] = len(bones)
    bones.append(out)


def local(bone, p):
    pos, rot = world[bone][0], world[bone][1]
    a = math.radians(-rot)
    d = np.asarray(p) - pos
    return np.stack([d[..., 0] * math.cos(a) - d[..., 1] * math.sin(a), d[..., 0] * math.sin(a) + d[..., 1] * math.cos(a)], -1)


# ── fields ───────────────────────────────────────────────────────────────────
class Field:
    """smooth numbers over a layer, solved on a coarse grid of its own pixels"""

    def __init__(self, mask, space, step):
        self.step, self.space = step, space
        h, w = mask.shape
        self.gh, self.gw = h // step + 3, w // step + 3
        big = np.zeros((self.gh * step, self.gw * step), np.uint8)
        big[:h, :w] = grow(mask, step + 2)
        self.m = big.reshape(self.gh, step, self.gw, step).max((1, 3)) > 0
        gy, gx = np.mgrid[0:self.gh, 0:self.gw]
        self.px = np.stack([(gx + .5) * step, (gy + .5) * step], -1)
        self.XY = space.draw(self.px)                  # each cell in px of the drawing
        self.idx = -np.ones(self.m.shape, int)
        self.idx[self.m] = np.arange(self.m.sum())

    def solve(self, pins, blur=1.6):
        """pins: [(mask over the grid, value)]; harmonic in between; values may be vectors"""
        val = None
        fixed = np.zeros(self.m.shape, bool)
        for pm, v in pins:
            v = np.atleast_1d(np.asarray(v, float))
            if val is None:
                val = np.zeros(self.m.shape + v.shape)
            pm = pm & self.m
            val[pm] = v if v.ndim == 1 and len(v) == val.shape[-1] else v
            fixed |= pm
        n = self.m.sum()
        rows, cols, data = [], [], []
        diag = np.zeros(n)
        for dy, dx in ((0, 1), (1, 0), (0, -1), (-1, 0)):
            a = self.m & np.roll(self.m, (-dy, -dx), (0, 1))
            i, j = self.idx[a], np.roll(self.idx, (-dy, -dx), (0, 1))[a]
            rows.append(i)
            cols.append(j)
            data.append(-np.ones(len(i)))
            np.add.at(diag, i, 1)
        f = fixed[self.m]
        diag = diag + 1e-7
        A = sparse.csr_matrix((np.concatenate(data + [diag]), (np.concatenate(rows + [np.arange(n)]), np.concatenate(cols + [np.arange(n)]))), (n, n))
        v = val[self.m]
        free = np.flatnonzero(~f)
        out = v.copy()
        if len(free):
            lu = splu(A[free][:, free].tocsc())
            out[free] = lu.solve(-(A[free][:, np.flatnonzero(f)] @ v[f]))
        g = np.zeros(self.m.shape + (v.shape[1],))
        g[self.m] = out
        return self.smooth(g, blur)

    def smooth(self, g, s):
        if not s:
            return self.spread(g)
        w = cv2.GaussianBlur(self.m.astype(np.float64), (0, 0), s)
        out = np.stack([cv2.GaussianBlur(g[..., i] * self.m, (0, 0), s) / np.maximum(w, 1e-9) for i in range(g.shape[-1])], -1)
        return self.spread(out * self.m[..., None])

    def spread(self, g):
        """carry the numbers a few cells past the edge, for vertices just outside it"""
        out, m = g.copy(), self.m.copy()
        for _ in range(4):
            w = cv2.blur(m.astype(np.float64), (3, 3))
            s = np.stack([cv2.blur(out[..., i] * m, (3, 3)) for i in range(g.shape[-1])], -1)
            new = ~m & (w > 1e-6)
            out[new] = s[new] / w[new][:, None]
            m |= new
        return out

    def at(self, g, p):
        """read a solved field at layer px p (N,2)"""
        x = np.clip(p[:, 0] / self.step - .5, 0, self.gw - 1.001)
        y = np.clip(p[:, 1] / self.step - .5, 0, self.gh - 1.001)
        i, j = np.floor(y).astype(int), np.floor(x).astype(int)
        fy, fx = (y - i)[:, None], (x - j)[:, None]
        return (g[i, j] * (1 - fx) + g[i, j + 1] * fx) * (1 - fy) + (g[i + 1, j] * (1 - fx) + g[i + 1, j + 1] * fx) * fy


def smoothstep(x, a, b):
    t = np.clip((x - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


class Weights(dict):
    """bone -> array of weights; what is added takes its share from what is there"""

    def share(self, k, bones_):
        """take the part k (0..1) of everything and give it to `bones_` ({bone: share})"""
        k = np.asarray(k, float)
        for b in list(self):
            self[b] = self[b] * (1 - k)
        for b, s in bones_.items():
            self[b] = self.get(b, 0) + k * s
        return self

    def turn(self, k, a, half, b):
        """hand the part of bone `a` over to `b` as k goes 0 -> 1, through the half-turn bone"""
        w = self.pop(a) if a in self else 0
        self[a] = w * np.clip(1 - 2 * k, 0, 1)
        self[half] = self.get(half, 0) + w * (1 - np.abs(2 * k - 1))
        self[b] = self.get(b, 0) + w * np.clip(2 * k - 1, 0, 1)
        return self


# ── meshes ───────────────────────────────────────────────────────────────────
def grid(mask, cell, origin=None):
    """square cells over everything drawn; returns vertices (layer px), triangles"""
    m = grow(mask, 2)
    ys, xs = np.nonzero(m)
    x0, y0 = (xs.min() - 2, ys.min() - 2) if origin is None else origin
    i0, j0 = math.floor((ys.min() - y0) / cell), math.floor((xs.min() - x0) / cell)
    i1, j1 = math.ceil((ys.max() + 1 - y0) / cell), math.ceil((xs.max() + 1 - x0) / cell)
    H, W = mask.shape
    vid, V, T = {}, [], []

    def v(i, j):
        if (i, j) not in vid:
            vid[i, j] = len(V)
            V.append((x0 + j * cell, y0 + i * cell))
        return vid[i, j]

    for i in range(i0, i1):
        for j in range(j0, j1):
            a, b = int(round(y0 + i * cell)), int(round(y0 + (i + 1) * cell))
            c, d = int(round(x0 + j * cell)), int(round(x0 + (j + 1) * cell))
            q = m[max(0, a):max(0, b), max(0, c):max(0, d)]
            if not q.any():
                continue
            hh, ww = q.shape
            # a cell of which only one corner is drawn is one triangle
            ty, tx = np.mgrid[0:hh, 0:ww]
            u, w_ = (tx + .5) / ww, (ty + .5) / hh
            A, B, C_, D = v(i, j), v(i, j + 1), v(i + 1, j + 1), v(i + 1, j)
            if (i + j) % 2 == 0:
                t1, t2 = (q & (u >= w_)).any(), (q & (u <= w_)).any()
                T += ([(A, B, C_)] if t1 else []) + ([(A, C_, D)] if t2 else [])
            else:
                t1, t2 = (q & (u + w_ <= 1)).any(), (q & (u + w_ >= 1)).any()
                T += ([(A, B, D)] if t1 else []) + ([(B, C_, D)] if t2 else [])
    T = np.array(T)
    used = np.unique(T)
    back = -np.ones(len(V), int)
    back[used] = np.arange(len(used))
    return np.array(V, float)[used], back[T], (x0, y0)


# ── the atlas ────────────────────────────────────────────────────────────────
class Atlas:
    def __init__(self):
        self.items = {}

    def add(self, name, img, space, scale=1.0):
        """crop to what is drawn, bring to the atlas's scale; returns (crop box in layer px)"""
        ys, xs = np.nonzero(img[..., 3] > 0.5)
        x0, y0, x1, y1 = xs.min() - 2, ys.min() - 2, xs.max() + 3, ys.max() + 3
        f = TEXEL / space.k * scale
        w, h = math.ceil((x1 - x0) * f), math.ceil((y1 - y0) * f)
        x1, y1 = x0 + w / f, y0 + h / f
        p = img.copy()
        p[..., :3] *= p[..., 3:] / 255
        # area average on the way down
        s = max(1, int(math.ceil(1 / f * 2)))
        gy, gx = np.mgrid[0:h * s, 0:w * s].astype(np.float32)
        big = cv2.remap(p.astype(np.float32), (x0 + (gx + .5) / (f * s) - .5).astype(np.float32), (y0 + (gy + .5) / (f * s) - .5).astype(np.float32), cv2.INTER_CUBIC, borderMode=cv2.BORDER_CONSTANT)
        small = np.clip(cv2.resize(big, (w, h), interpolation=cv2.INTER_AREA), 0, 255)
        self.items[name] = dict(img=small, w=w, h=h)
        return x0, y0, w / f, h / f

    def pack(self, size, pad=3):
        """max-rects, best short side"""
        W, H = size
        free = [(pad, pad, W - pad, H - pad)]
        for name, it in sorted(self.items.items(), key=lambda kv: -max(kv[1]['w'], kv[1]['h']) * 4 - min(kv[1]['w'], kv[1]['h'])):
            w, h = it['w'] + pad, it['h'] + pad
            best = None
            for fx, fy, fw, fh in free:
                if fw >= w and fh >= h:
                    s = (min(fw - w, fh - h), max(fw - w, fh - h))
                    if best is None or s < best[0]:
                        best = (s, fx, fy)
            if best is None:
                raise SystemExit(f'the page is full at {name} {w}x{h}')
            _, x, y = best
            it['x'], it['y'] = x, y
            new = []
            for fx, fy, fw, fh in free:
                if x >= fx + fw or x + w <= fx or y >= fy + fh or y + h <= fy:
                    new.append((fx, fy, fw, fh))
                    continue
                if x > fx:
                    new.append((fx, fy, x - fx, fh))
                if x + w < fx + fw:
                    new.append((x + w, fy, fx + fw - x - w, fh))
                if y > fy:
                    new.append((fx, fy, fw, y - fy))
                if y + h < fy + fh:
                    new.append((fx, y + h, fw, fy + fh - y - h))
            free = [a for i, a in enumerate(new) if a[2] > 6 and a[3] > 6 and not any(
                i != k and b[0] <= a[0] and b[1] <= a[1] and b[0] + b[2] >= a[0] + a[2] and b[1] + b[3] >= a[1] + a[3] and (b != a or k < i) for k, b in enumerate(new))]
        page = np.zeros((H, W, 4), np.float32)
        for it in self.items.values():
            page[it['y']:it['y'] + it['h'], it['x']:it['x'] + it['w']] = it['img']
        a = page[..., 3:]
        page[..., :3] = np.where(a > 0, np.clip(page[..., :3] / np.maximum(a, 1e-3) * 255, 0, 255), 0)
        return page

    def text(self, page, size):
        out = [page, f'size:{size[0]},{size[1]}', 'filter:Linear,Linear', 'pma:false']
        for n, it in self.items.items():
            out += [n, f"bounds:{it['x']},{it['y']},{it['w']},{it['h']}", 'index:-1']
        return '\n'.join(out) + '\n'


atlas = Atlas()
attachments = {}
stats = []


def mesh(slot, name, img, space, cell, weigh, scale=1.0, origin=None, keep=5):
    """add one mesh attachment. `weigh(P, Q)` -> Weights for vertices P (layer px) = Q (px of the drawing)"""
    box = atlas.add(name, img, space, scale)
    V, T, org = grid(img[..., 3] > 2, cell, origin)
    # never past the picture's own box: beyond it lies the next part on the page
    V = np.stack([np.clip(V[:, 0], box[0], box[0] + box[2]), np.clip(V[:, 1], box[1], box[1] + box[3])], 1)
    Q = space.draw(V)
    S = space.skel(V)
    w = weigh(V, Q)
    names = list(w)
    M = np.stack([np.broadcast_to(np.asarray(w[b], float), len(V)) for b in names], 1).clip(0, None)
    # the few bones that matter
    cut = np.sort(M, 1)[:, ::-1][:, min(keep, M.shape[1]) - 1:][:, :1]
    M = np.where((M >= cut) & (M > 0.012), M, 0)
    M /= M.sum(1, keepdims=True)
    verts = []
    for i in range(len(V)):
        nz = np.flatnonzero(M[i] > 0)
        verts.append(len(nz))
        for j in nz:
            lx, ly = local(names[j], S[i])
            verts += [order[names[j]], round(float(lx), 2), round(float(ly), 2), round(float(M[i, j]), 4)]
    uv = np.stack([(V[:, 0] - box[0]) / box[2], (V[:, 1] - box[1]) / box[3]], 1)
    # skeleton y points up: turn the triangles so that they wind the usual way
    tri = T[:, [0, 2, 1]]
    attachments.setdefault(slot, {})[name] = {'type': 'mesh', 'uvs': [round(float(x), 5) for x in uv.ravel()], 'triangles': [int(x) for x in tri.ravel()],
                                              'vertices': verts, 'hull': 0, 'width': atlas.items[name]['w'], 'height': atlas.items[name]['h']}
    stats.append((name, len(V), len(T)))
    return org


ctx = dict(np=np, cv2=cv2, load=lambda n: load(SRC / f'{n}.png'), ORIG=ORIG, FACE=FACE, Field=Field, Weights=Weights, smoothstep=smoothstep, along=along, region=region, grow=grow, shrink=shrink,
           mesh=mesh, spline=spline)
R.build(**ctx)

# ── write it ─────────────────────────────────────────────────────────────────
page = atlas.pack(R.PAGE)
from PIL import Image

im = Image.fromarray(np.clip(np.round(page), 0, 255).astype(np.uint8), 'RGBA')
im.save(OUT / 'monkey.png')
im.save(OUT / 'monkey.webp', 'WEBP', quality=90, alpha_quality=95, method=6, exact=False)
(OUT / 'monkey.atlas').write_text(atlas.text('monkey.webp', R.PAGE), encoding='utf8')
slots = [{'name': s, 'bone': b, **({'attachment': a} if a else {}), **extra} for s, b, a, extra in R.SLOTS]
tcs = []
for n, c in enumerate(R.CONSTRAINTS):
    kind = c['kind']
    c = {k: v for k, v in c.items() if k != 'kind'}
    c['order'] = n
    if kind == 'follow':                               # a share of another bone's own movement, added on
        tb = next(b for b in bones if b['name'] == c['target'])
        c = {'name': c['name'], 'order': n, 'bones': c['bones'], 'target': c['target'], 'local': True, 'relative': True,
             'rotation': round(-tb.get('rotation', 0), 3), 'x': round(-tb.get('x', 0), 3), 'y': round(-tb.get('y', 0), 3),
             'mixRotate': c.get('rotate', 0), 'mixX': c.get('x', 0), 'mixY': c.get('y', 0), 'mixScaleX': 0, 'mixScaleY': 0, 'mixShearY': 0}
        tcs.append(('transform', c))
    else:
        tcs.append((kind, c))
doc = {'skeleton': {'spine': '4.2.40', 'x': -280, 'y': 0, 'width': 560, 'height': 912},
       'bones': bones, 'slots': slots,
       'ik': [c for k, c in tcs if k == 'ik'], 'transform': [c for k, c in tcs if k == 'transform'], 'physics': [c for k, c in tcs if k == 'physics'],
       'skins': [{'name': 'default', 'attachments': attachments}], 'animations': {}}
doc = {k: v for k, v in doc.items() if v or k in ('bones', 'animations')}
(OUT / 'rig.json').write_text(json.dumps(doc, separators=(',', ':')), encoding='utf8')
print(f"{len(bones)} bones, {sum(s[1] for s in stats)} vertices, {sum(s[2] for s in stats)} triangles, page {R.PAGE}, json {(OUT / 'rig.json').stat().st_size // 1024} KB, webp {(OUT / 'monkey.webp').stat().st_size // 1024} KB")
print('  '.join(f'{n}:{v}' for n, v, t in stats))
