"""Option B prototype: elbow linear-blend skinning for the front arm (upper + lower layers as weighted grid meshes).
blend(frame) returns a frame dict whose arm_front_upper/lower are meshes with per-vertex LBS positions."""
import json, numpy as np
from PIL import Image

def W(m): a, b, c, d, x, y = m; return np.array([[a, b, x], [c, d, y], [0, 0, 1.]])
F = np.diag([1, -1, 1.])

def canvas_mats(D, f, side='F'):
    sk = D['skeleton']
    C = np.array([[1, 0, sk['x']], [0, 1, -(sk['y'] + sk['height'])], [0, 0, 1.]])
    Mu = F @ W(f['bm'][f'upperArm{side}']) @ np.linalg.inv(W(D['setup'][f'upperArm{side}'])) @ F @ C
    Mf = F @ W(f['bm'][f'foreArm{side}']) @ np.linalg.inv(W(D['setup'][f'foreArm{side}'])) @ F @ C
    return Mu, Mf

def rig_geom(D, side='F'):
    sk = D['skeleton']
    def canv(m): a, b, c, d, x, y = m; return np.array([x - sk['x'], (sk['y'] + sk['height']) - y]), np.array([a, -c])
    S, u = canv(D['setup'][f'upperArm{side}']); E, f = canv(D['setup'][f'foreArm{side}'])
    return S, E, u / np.linalg.norm(u), f / np.linalg.norm(f)

def smooth(x):
    x = np.clip(x, 0, 1); return x * x * (3 - 2 * x)

def grid(alpha, step=6):
    ys, xs = np.nonzero(alpha > 0)
    x0, x1, y0, y1 = xs.min() - step, xs.max() + step, ys.min() - step, ys.max() + step
    gx = np.arange(x0, x1 + step, step); gy = np.arange(y0, y1 + step, step)
    X, Y = np.meshgrid(gx, gy); nx = len(gx); ny = len(gy)
    uv = np.c_[X.ravel(), Y.ravel()].astype(float)
    idx = []
    for j in range(ny - 1):
        for i in range(nx - 1):
            a = j * nx + i; b = a + 1; c = a + nx; d = c + 1
            idx += [a, b, c, b, d, c]
    return uv, np.array(idx)

def blend(D, f, L, r_up=70, r_lo=40, side='F'):
    """upper layer: forearm weight ramps across the elbow along the upper-arm axis (0 at E - r_up .. 0.5 at E .. 1 at E + r_up);
    lower layer: upper-arm weight ramps the same way along the forearm axis (r_lo)."""
    Mu, Mf = canvas_mats(D, f, side); S, E, u, fd = rig_geom(D, side)
    out = dict(f); parts = []
    sfx = 'front' if side == 'F' else 'back'
    for p in f['parts']:
        n = p['name']
        if n in (f'arm_{sfx}_upper', f'arm_{sfx}_lower'):
            uv, idx = grid(L[n][..., 3])
            nb = (fd + u) / np.linalg.norm(fd + u)
            s = (uv - E) @ nb; w = smooth((s + r_up) / (2 * r_up))
            h = np.c_[uv, np.ones(len(uv))].T
            pu = (Mu @ h).T[:, :2]; pf = (Mf @ h).T[:, :2]
            v = (1 - w)[:, None] * pu + w[:, None] * pf
            parts.append({'name': n, 'M': p.get('M'), 'mesh': {'v': v.ravel().tolist(), 'uv': uv.ravel().tolist(), 'idx': idx.tolist()}})
        else:
            parts.append(p)
    out['parts'] = parts
    return out
