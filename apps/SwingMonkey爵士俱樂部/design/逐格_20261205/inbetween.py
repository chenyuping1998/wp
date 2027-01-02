# -*- coding: utf-8 -*-
"""Moves between two consecutive drawings, for the player to show the frames the generator did not draw (2026-12-26).

    from inbetween import grid_points, register, warp_mesh

Eight drawings in 0.8 s are ten pictures a second: every act stepped. A new drawing for each step would need three to four
times the atlas, so the missing pictures are made from the two neighbours instead: a coarse grid laid over drawing A is
registered onto drawing B (and one over B onto A), and the player moves the grid. Half way it swaps from A pushed toward B
to B pushed back toward A. Both stand at the same place there, so nothing is blended and the ink stays crisp.

register(A, B) returns, for the grid points on A, where the paint under them is in B, as offsets. It is a free-form
deformation: Gauss-Newton on the picture difference (colour, alpha and the distance to the outline, which pulls from far
away), coarse to fine, held together by a bending penalty; a grid that folds is solved again, stiffer.
"""
import numpy as np
import cv2
from scipy import ndimage as ndi
from scipy import sparse

REACH = 60.0          # px at full size: how far the outline's pull reaches


def each(fn, a):
    """OpenCV 5 takes at most four channels in resize / remap: run fn on the picture and the outline channel apart"""
    return np.dstack([fn(a[..., :4]), fn(a[..., 4])])


def premul(a):
    f = a.astype(np.float32) / 255
    f[..., :3] *= f[..., 3:4]
    return f


def channels(a):
    """premultiplied RGB, alpha, and the signed distance to the outline (clipped)"""
    f = premul(a)
    m = f[..., 3] > 0.5
    if not m.any():
        return np.dstack([f, np.full(m.shape, -1, np.float32)])
    d = np.where(m, ndi.distance_transform_edt(m), -ndi.distance_transform_edt(~m)).astype(np.float32)
    return np.dstack([f, np.clip(d / REACH, -1, 1)])


def grid_points(box, n):
    """(n+1)^2 points over box = (x0, y0, x1, y1), rows first"""
    x0, y0, x1, y1 = box
    gx, gy = np.meshgrid(np.linspace(x0, x1, n + 1), np.linspace(y0, y1, n + 1))
    return np.stack([gx, gy], -1).reshape(-1, 2).astype(np.float32)


def basis(xs, ys, box, n):
    """bilinear weights of the grid at the given points, sparse (points x (n+1)^2)"""
    x0, y0, x1, y1 = box
    u = np.clip((xs - x0) / (x1 - x0) * n, 0, n - 1e-4); v = np.clip((ys - y0) / (y1 - y0) * n, 0, n - 1e-4)
    i, j = np.floor(u).astype(int), np.floor(v).astype(int); fu, fv = u - i, v - j
    k = np.arange(len(xs)); s = n + 1
    rows = np.concatenate([k] * 4)
    cols = np.concatenate([j * s + i, j * s + i + 1, (j + 1) * s + i, (j + 1) * s + i + 1])
    vals = np.concatenate([(1 - fu) * (1 - fv), fu * (1 - fv), (1 - fu) * fv, fu * fv])
    return sparse.csr_matrix((vals.astype(np.float64), (rows, cols)), shape=(len(xs), s * s))


def stiffness(n):
    """bending (second differences: an affine move costs nothing) plus a little stretching"""
    s = n + 1; rows = []
    idx = lambda i, j: j * s + i
    def add(pairs, w):
        r = np.zeros(s * s);
        for k, c in pairs: r[k] += c * w
        rows.append(r)
    for j in range(s):
        for i in range(s):
            if 0 < i < n: add([(idx(i - 1, j), 1), (idx(i, j), -2), (idx(i + 1, j), 1)], 1)
            if 0 < j < n: add([(idx(i, j - 1), 1), (idx(i, j), -2), (idx(i, j + 1), 1)], 1)
            if i < n and j < n: add([(idx(i, j), 1), (idx(i + 1, j), -1), (idx(i, j + 1), -1), (idx(i + 1, j + 1), 1)], 1.2)
            if i < n: add([(idx(i, j), 1), (idx(i + 1, j), -1)], 0.16)
            if j < n: add([(idx(i, j), 1), (idx(i, j + 1), -1)], 0.16)
    D = np.array(rows)
    return D.T @ D


def upgrade(u, box, n0, n1):
    """a grid's offsets on a finer grid"""
    if n0 == n1: return u
    p = grid_points(box, n1)
    return basis(p[:, 0], p[:, 1], box, n0) @ u


LEVELS = [(8, 2, 3.0, 14), (8, 4, 1.6, 12), (4, 6, 0.9, 12), (4, 10, 0.5, 12), (2, 10, 0.3, 8)]     # (shrink, grid, outline weight, steps)


def solve(Fa, Fb, box, n, lam):
    H, W = Fa.shape[:2]
    u = None; n0 = None
    for shrink, g, wd, steps in LEVELS:
        g = min(g, n)
        size = (W // shrink, H // shrink)
        a, b = (each(lambda c: cv2.resize(c, size, interpolation=cv2.INTER_AREA), F) for F in (Fa, Fb))
        sig = 1.2 if shrink > 2 else 0.8
        a, b = (each(lambda c: cv2.GaussianBlur(c, (0, 0), sig), F) for F in (a, b))
        w = np.array([1, 1, 1, 1.4, wd], np.float32); a = a * w; b = b * w
        gx, gy = (each(lambda c: cv2.Sobel(c, cv2.CV_32F, dx, 1 - dx, ksize=3) / 8, b) for dx in (1, 0))
        bx = tuple(v / shrink for v in box)
        ys, xs = np.mgrid[0:size[1], 0:size[0]].astype(np.float32)
        near = cv2.dilate((np.maximum(a[..., 3], b[..., 3]) > 0.05).astype(np.uint8), np.ones((9, 9), np.uint8)) > 0
        inside = near & (xs + 0.5 >= bx[0]) & (xs + 0.5 <= bx[2]) & (ys + 0.5 >= bx[1]) & (ys + 0.5 <= bx[3])
        px, py = xs[inside], ys[inside]
        P = basis(px + 0.5, py + 0.5, bx, g)
        R = stiffness(g)
        if u is None:
            u = np.zeros(((g + 1) ** 2, 2)); n0 = g
        elif n0 != g:
            u = upgrade(u, box, n0, g); n0 = g
        a_in = a[inside]
        lam_l = lam * len(px) / ((g + 1) ** 2) * 0.02
        for _ in range(steps):
            d = (P @ u) / shrink
            mx = (xs * 0).copy(); my = mx.copy()
            mx[inside] = px + d[:, 0]; my[inside] = py + d[:, 1]
            s, sx, sy = (each(lambda c: cv2.remap(c, mx, my, cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE), F)[inside] for F in (b, gx, gy))
            r = s - a_in
            # a robust weight: parts with no partner (a note that appears) must not drag the grid
            rob = 1 / (1 + (r[:, :4] ** 2).sum(1) / 0.35)
            wxx = (sx * sx).sum(1) * rob; wxy = (sx * sy).sum(1) * rob; wyy = (sy * sy).sum(1) * rob
            Pt = P.T.tocsr()
            Hxx = (Pt @ P.multiply(wxx[:, None]).tocsr()).toarray(); Hxy = (Pt @ P.multiply(wxy[:, None]).tocsr()).toarray(); Hyy = (Pt @ P.multiply(wyy[:, None]).tocsr()).toarray()
            k = len(R); ul = u / shrink
            A = np.block([[Hxx + lam_l * R, Hxy], [Hxy, Hyy + lam_l * R]]); A[np.arange(2 * k), np.arange(2 * k)] += 1e-3 + 1e-4 * np.trace(A) / (2 * k)
            g1 = Pt @ ((sx * r).sum(1) * rob) + lam_l * (R @ ul[:, 0]); g2 = Pt @ ((sy * r).sum(1) * rob) + lam_l * (R @ ul[:, 1])
            step = -np.linalg.solve(A, np.concatenate([g1, g2])).reshape(2, k).T
            m = np.abs(step).max(); step *= min(1, 3.0 / max(m, 1e-6))
            u = u + step * shrink
            if m < 0.02: break
    return upgrade(u, box, n0, n)


def folds(p, q, n):
    """the smallest triangle area ratio of the moved grid (<= 0: folded)"""
    s = n + 1; P0 = p.reshape(s, s, 2); P1 = q.reshape(s, s, 2)
    def area(a, b, c): return (b[..., 0] - a[..., 0]) * (c[..., 1] - a[..., 1]) - (b[..., 1] - a[..., 1]) * (c[..., 0] - a[..., 0])
    out = []
    for (i, j, k) in (((0, 0), (0, 1), (1, 0)), ((1, 1), (1, 0), (0, 1))):
        t = lambda G, o: G[o[0]:s - 1 + o[0], o[1]:s - 1 + o[1]]
        out.append(area(t(P1, i), t(P1, j), t(P1, k)) / area(t(P0, i), t(P0, j), t(P0, k)))
    return float(min(o.min() for o in out))


def register(A, B, box, n=10, lam=1.0, min_area=0.12):
    """offsets (grid points of A -> the same paint in B), the smallest triangle ratio half way, and the stiffness used"""
    Fa, Fb = channels(A), channels(B)
    p = grid_points(box, n)
    for _ in range(6):
        u = solve(Fa, Fb, box, n, lam)
        f = min(folds(p, p + 0.55 * u, n), folds(p, p + 0.3 * u, n))
        if f > min_area: break
        lam *= 2.6
    return u.astype(np.float32), f, lam


def warp_mesh(img, p, q, n, size):
    """draw img (RGBA) with the grid p moved to q (review only; the game does this on the GPU)"""
    H, W = size; out = np.zeros((H, W, 4), np.float32); src = premul(img)
    s = n + 1
    for j in range(n):
        for i in range(n):
            a, b, c, d = j * s + i, j * s + i + 1, (j + 1) * s + i, (j + 1) * s + i + 1
            for tri in ((a, b, c), (d, c, b)):
                P = p[list(tri)].astype(np.float32); Q = q[list(tri)].astype(np.float32)
                x0, y0 = np.floor(Q.min(0)).astype(int) - 1; x1, y1 = np.ceil(Q.max(0)).astype(int) + 2
                x0, y0 = max(0, x0), max(0, y0); x1, y1 = min(W, x1), min(H, y1)
                if x1 <= x0 or y1 <= y0: continue
                M = cv2.getAffineTransform((Q - np.array([x0, y0], np.float32)).astype(np.float32), P)
                ys, xs = np.mgrid[0:y1 - y0, 0:x1 - x0].astype(np.float32); xs += 0.5; ys += 0.5
                e = lambda u, v: (v[0] - u[0]) * (ys + y0 - u[1]) - (v[1] - u[1]) * (xs + x0 - u[0])
                s1, s2, s3 = e(Q[0], Q[1]), e(Q[1], Q[2]), e(Q[2], Q[0])
                inside = ((s1 >= -1e-3) & (s2 >= -1e-3) & (s3 >= -1e-3)) | ((s1 <= 1e-3) & (s2 <= 1e-3) & (s3 <= 1e-3))
                if not inside.any(): continue
                mx = (M[0, 0] * xs + M[0, 1] * ys + M[0, 2] - 0.5).astype(np.float32); my = (M[1, 0] * xs + M[1, 1] * ys + M[1, 2] - 0.5).astype(np.float32)
                smp = cv2.remap(src, mx, my, cv2.INTER_LINEAR, borderMode=cv2.BORDER_CONSTANT, borderValue=0)
                out[y0:y1, x0:x1][inside] = smp[inside]
    al = out[..., 3:4]; rgb = np.where(al > 0, out[..., :3] / np.maximum(al, 1e-6), 0)
    return (np.concatenate([rgb, al], 2) * 255).round().clip(0, 255).astype(np.uint8)
