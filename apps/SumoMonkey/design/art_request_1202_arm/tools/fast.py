"""fast compositor limited to a world window. render(frame, L, win=(x0,y0,x1,y1) world coords y-down, S) -> PIL RGB (unmirrored)"""
import numpy as np
from PIL import Image

def load_layers(d, names=None):
    import os
    out = {}
    for f in os.listdir(d):
        if f.endswith('.png') and (names is None or f[:-4] in names):
            out[f[:-4]] = np.asarray(Image.open(os.path.join(d, f)).convert('RGBA')).astype(np.float32) / 255
    return out

def sample(img, X, Y):
    h, w = img.shape[:2]
    x0 = np.floor(X).astype(np.int32); y0 = np.floor(Y).astype(np.int32); fx = (X - x0)[..., None]; fy = (Y - y0)[..., None]
    def px(xi, yi):
        ok = (xi >= 0) & (xi < w) & (yi >= 0) & (yi < h)
        o = np.zeros(X.shape + (4,), np.float32); o[ok] = img[yi[ok], xi[ok]]
        o[..., :3] *= o[..., 3:4]; return o
    return px(x0, y0) * (1 - fx) * (1 - fy) + px(x0 + 1, y0) * fx * (1 - fy) + px(x0, y0 + 1) * (1 - fx) * fy + px(x0 + 1, y0 + 1) * fx * fy

def over(dst, src):
    a = src[..., 3:4]; dst[..., :3] = src[..., :3] + dst[..., :3] * (1 - a)

TINT = {}

def render(frame, L, win, S=0.6, bg=(236, 228, 212), tint=None, skip=()):
    x0w, y0w, x1w, y1w = win
    W, H = int((x1w - x0w) * S), int((y1w - y0w) * S)
    dst = np.ones((H, W, 3), np.float32) * (np.array(bg, np.float32) / 255)
    for p in frame['parts']:
        n = p['name']
        if n in skip or n not in L: continue
        img = L[n]
        if tint and n in tint:
            img = img.copy(); c = np.array(tint[n], np.float32) / 255; img[..., :3] = img[..., :3] * 0.45 + c * 0.55
        if 'mesh' in p:
            v = np.array(p['mesh']['v']).reshape(-1, 2); uv = np.array(p['mesh']['uv']).reshape(-1, 2); idx = np.array(p['mesh']['idx']).reshape(-1, 3)
            acc = np.zeros((H, W, 4), np.float32); cov = np.zeros((H, W), bool)
            for t in idx:
                P = (v[t] - [x0w, y0w]) * S; U = uv[t]
                bx0 = max(0, int(P[:, 0].min()) - 1); bx1 = min(W, int(P[:, 0].max()) + 2); by0 = max(0, int(P[:, 1].min()) - 1); by1 = min(H, int(P[:, 1].max()) + 2)
                if bx1 <= bx0 or by1 <= by0: continue
                gy, gx = np.mgrid[by0:by1, bx0:bx1].astype(np.float32); gx += .5; gy += .5
                Tm = np.array([[P[0, 0] - P[2, 0], P[1, 0] - P[2, 0]], [P[0, 1] - P[2, 1], P[1, 1] - P[2, 1]]])
                if abs(np.linalg.det(Tm)) < 1e-9: continue
                inv = np.linalg.inv(Tm)
                l1 = inv[0, 0] * (gx - P[2, 0]) + inv[0, 1] * (gy - P[2, 1]); l2 = inv[1, 0] * (gx - P[2, 0]) + inv[1, 1] * (gy - P[2, 1]); l3 = 1 - l1 - l2
                m = (l1 >= -1e-4) & (l2 >= -1e-4) & (l3 >= -1e-4) & ~cov[by0:by1, bx0:bx1]
                if not m.any(): continue
                u = l1 * U[0, 0] + l2 * U[1, 0] + l3 * U[2, 0]; w = l1 * U[0, 1] + l2 * U[1, 1] + l3 * U[2, 1]
                s = sample(img, u[m], w[m])
                sub = acc[by0:by1, bx0:bx1]; sub[m] = s; cov[by0:by1, bx0:bx1] |= m
            over(dst, acc)
        else:
            a, c, tx, b, d, ty = p['M']
            ys, xs = np.nonzero(img[..., 3] > 0)
            if len(xs) == 0: continue
            cx = np.array([xs.min(), xs.max() + 1, xs.min(), xs.max() + 1]); cy = np.array([ys.min(), ys.min(), ys.max() + 1, ys.max() + 1])
            sxw = a * cx + c * cy + tx; syw = b * cx + d * cy + ty
            bx0 = max(0, int((sxw.min() - x0w) * S) - 1); bx1 = min(W, int((sxw.max() - x0w) * S) + 2)
            by0 = max(0, int((syw.min() - y0w) * S) - 1); by1 = min(H, int((syw.max() - y0w) * S) + 2)
            if bx1 <= bx0 or by1 <= by0: continue
            gy, gx = np.mgrid[by0:by1, bx0:bx1].astype(np.float32)
            X = (gx + .5) / S + x0w; Y = (gy + .5) / S + y0w
            inv = np.linalg.inv(np.array([[a, c], [b, d]]))
            u = inv[0, 0] * (X - tx) + inv[0, 1] * (Y - ty); w = inv[1, 0] * (X - tx) + inv[1, 1] * (Y - ty)
            src = sample(img, u, w)
            over(dst[by0:by1, bx0:bx1], src)
    return Image.fromarray((np.clip(dst, 0, 1) * 255 + .5).astype(np.uint8))
