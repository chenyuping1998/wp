"""Paint frames written by runtime.mjs writeFrames().

    python render.py <frames> <out.png> [scale] [x0,y0,x1,y1 in skeleton units] [columns] [ground]
"""
import json
import sys
from pathlib import Path

import cv2
import numpy as np
from numba import njit, prange


@njit(cache=True, fastmath=True, nogil=True)
def raster(canvas, page, P, UV, tri, alpha):
    H, W = canvas.shape[:2]
    PH, PW = page.shape[:2]
    for t in range(tri.shape[0]):
        a, b, c = tri[t]
        ax, ay, bx, by, cx, cy = P[a, 0], P[a, 1], P[b, 0], P[b, 1], P[c, 0], P[c, 1]
        det = (by - cy) * (ax - cx) + (cx - bx) * (ay - cy)
        if abs(det) < 1e-9:
            continue
        x0, x1 = max(0, int(np.floor(min(ax, bx, cx) - .5))), min(W - 1, int(np.ceil(max(ax, bx, cx))))
        y0, y1 = max(0, int(np.floor(min(ay, by, cy) - .5))), min(H - 1, int(np.ceil(max(ay, by, cy))))
        for y in range(y0, y1 + 1):
            py = y + .5
            for x in range(x0, x1 + 1):
                px = x + .5
                l1 = ((by - cy) * (px - cx) + (cx - bx) * (py - cy)) / det
                l2 = ((cy - ay) * (px - cx) + (ax - cx) * (py - cy)) / det
                l3 = 1 - l1 - l2
                # the top-left rule: a pixel on a shared edge belongs to one triangle
                if l1 < 0 or l2 < 0 or l3 < 0:
                    continue
                if l1 == 0 and not (by == cy and bx > cx or by > cy):
                    continue
                u = (l1 * UV[a, 0] + l2 * UV[b, 0] + l3 * UV[c, 0]) * PW - .5
                v = (l1 * UV[a, 1] + l2 * UV[b, 1] + l3 * UV[c, 1]) * PH - .5
                i, j = int(np.floor(v)), int(np.floor(u))
                fy, fx = v - i, u - j
                i0, i1 = min(max(i, 0), PH - 1), min(max(i + 1, 0), PH - 1)
                j0, j1 = min(max(j, 0), PW - 1), min(max(j + 1, 0), PW - 1)
                w00, w01, w10, w11 = (1 - fy) * (1 - fx), (1 - fy) * fx, fy * (1 - fx), fy * fx
                A = (page[i0, j0, 3] * w00 + page[i0, j1, 3] * w01 + page[i1, j0, 3] * w10 + page[i1, j1, 3] * w11) * alpha
                if A <= 0:
                    continue
                for k in range(3):
                    s = (page[i0, j0, k] * w00 + page[i0, j1, k] * w01 + page[i1, j0, k] * w10 + page[i1, j1, k] * w11) * alpha
                    canvas[y, x, k] = canvas[y, x, k] * (1 - A) + s
                canvas[y, x, 3] = canvas[y, x, 3] * (1 - A) + A


class Painter:
    def __init__(self, file):
        self.d = json.loads(Path(str(file) + '.json').read_text(encoding='utf8'))
        self.v = np.fromfile(str(file) + '.bin', np.float32)
        im = cv2.imdecode(np.fromfile(self.d['atlas'], np.uint8), cv2.IMREAD_UNCHANGED).astype(np.float32) / 255
        im = im[..., [2, 1, 0, 3]]
        im[..., :3] *= im[..., 3:]
        self.page = np.ascontiguousarray(im)
        # uvs are read from the atlas regions
        self.reg = {}
        size = None
        lines = Path(self.d['atlas']).with_suffix('.atlas').read_text(encoding='utf8').splitlines()
        self.m = {n: (np.array(m['uvs'], np.float32).reshape(-1, 2), np.array(m['triangles'], np.int64).reshape(-1, 3)) for n, m in self.d['meshes'].items()}

    def frame(self, i, scale, box, ground=(120, 150, 140), ss=2):
        """ss: painted this much bigger and averaged down"""
        x0, y0, x1, y1 = box
        s = scale * ss
        W, H = int(round((x1 - x0) * scale)) * ss, int(round((y1 - y0) * scale)) * ss
        cv = np.zeros((H, W, 4), np.float32)
        if ground is not None:
            cv[..., :3] = np.array(ground, np.float32) / 255
            cv[..., 3] = 1
        for name, a, at, n in self.d['frames'][i]['draws']:
            xy = self.v[at:at + n].reshape(-1, 2)
            P = np.stack([(xy[:, 0] - x0) * s, (y1 - xy[:, 1]) * s], 1).astype(np.float64)
            uv, tri = self.m[name]
            raster(cv, self.page, P, uv.astype(np.float64), tri, float(a))
        return cv2.resize(cv, (W // ss, H // ss), interpolation=cv2.INTER_AREA)


def sheet(painter, out, scale=.5, box=(-300, -30, 300, 940), cols=0, ground=(120, 150, 140), frames=None):
    ids = list(range(len(painter.d['frames']))) if frames is None else frames
    from concurrent.futures import ThreadPoolExecutor

    def cell(i):
        im = np.ascontiguousarray((painter.frame(i, scale, box, ground)[..., :3] * 255).clip(0, 255).astype(np.uint8))
        lab = painter.d['frames'][i]['label']
        cv2.putText(im, lab, (4, 15), cv2.FONT_HERSHEY_SIMPLEX, .42, (0, 0, 0), 3, cv2.LINE_AA)
        cv2.putText(im, lab, (4, 15), cv2.FONT_HERSHEY_SIMPLEX, .42, (255, 255, 255), 1, cv2.LINE_AA)
        return im
    with ThreadPoolExecutor(6) as pool:
        cells = list(pool.map(cell, ids))
    h, w = cells[0].shape[:2]
    cols = cols or max(1, min(len(cells), 1900 // (w + 3)))
    while len(cells) % cols:
        cells.append(np.full((h, w, 3), 255, np.uint8))
    pad = lambda c: cv2.copyMakeBorder(c, 0, 3, 0, 3, cv2.BORDER_CONSTANT, value=(255, 255, 255))
    s = np.vstack([np.hstack([pad(c) for c in cells[i:i + cols]]) for i in range(0, len(cells), cols)])
    ok, buf = cv2.imencode('.png', cv2.cvtColor(s, cv2.COLOR_RGB2BGR))
    buf.tofile(out)
    print(out, s.shape[1], 'x', s.shape[0])


if __name__ == '__main__':
    # several sheets in one go: render.py <frames> <out.png> <scale> <box> <columns> <ground> [-- ...]
    jobs, a = [], []
    for w in sys.argv[1:] + ['--']:
        if w != '--':
            a.append(w)
        elif a:
            jobs.append(a)
            a = []
    for a in jobs:
        box = tuple(map(float, a[3].split(','))) if len(a) > 3 else (-300, -30, 300, 940)
        g = {'mid': (120, 150, 140), 'light': (236, 236, 226), 'dark': (30, 34, 44), 'pink': (255, 80, 220)}[a[5] if len(a) > 5 else 'mid']
        sheet(Painter(a[0]), a[1], float(a[2]) if len(a) > 2 else .5, box, int(a[4]) if len(a) > 4 else 0, g)
