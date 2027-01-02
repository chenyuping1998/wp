"""Helpers for taking a figure apart (cast v3, 2026-12-25).

A piece is traced down the MIDDLE of the drawing's ink lines. The piece in front keeps the whole line: `ring` hands it
the far half as well. The piece behind is painted on underneath, so a joint never opens onto nothing.
Everything here works in the pixels of the original drawing (983 px wide, y down).
"""
import math

import cv2
import numpy as np
from scipy.spatial import cKDTree

INK = np.array([7, 21, 15], np.float32)


def load(path):
    im = cv2.imdecode(np.fromfile(str(path), np.uint8), cv2.IMREAD_UNCHANGED)
    return cv2.cvtColor(im, cv2.COLOR_BGRA2RGBA).astype(np.float32)


def save(path, rgba):
    im = cv2.cvtColor(np.clip(np.round(rgba), 0, 255).astype(np.uint8), cv2.COLOR_RGBA2BGRA)
    ok, buf = cv2.imencode('.png', im, [cv2.IMWRITE_PNG_COMPRESSION, 1])
    buf.tofile(str(path))


def spline(points, closed=False, step=3.0):
    """Catmull-Rom through the points; a point given twice in a row is a corner"""
    pts = [np.array(p[:2], float) for p in points]
    runs, cur = [], [pts[0]]
    for a, b in zip(pts, pts[1:] + ([pts[0]] if closed else [])):
        if np.allclose(a, b):
            runs.append(cur)
            cur = [b]
        else:
            cur.append(b)
    runs.append(cur)
    out = []
    for run in runs:
        n = len(run)
        if n < 3:
            out += run
            continue
        for i in range(n - 1):
            p0, p1, p2, p3 = run[max(0, i - 1)], run[i], run[i + 1], run[min(n - 1, i + 2)]
            k = max(2, int(np.linalg.norm(p2 - p1) / step))
            for j in range(k):
                t = j / k
                out.append(0.5 * ((2 * p1) + (-p0 + p2) * t + (2 * p0 - 5 * p1 + 4 * p2 - p3) * t * t + (-p0 + 3 * p1 - 3 * p2 + p3) * t ** 3))
        out.append(run[-1])
    return np.array(out)


def region(shape, points, smooth=True):
    p = spline(points, True) if smooth else np.array(points, float)
    m = np.zeros(shape, np.uint8)
    cv2.fillPoly(m, [np.round(p * 16).astype(np.int32)], 255, cv2.LINE_8, 4)
    return m > 0


def disk(r):
    return cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * r + 1, 2 * r + 1))


def grow(m, r):
    return cv2.dilate(m.astype(np.uint8), disk(r)) > 0


def shrink(m, r):
    return cv2.erode(m.astype(np.uint8), disk(r)) > 0


def soft(m, s=0.8):
    """a mask with a drawn edge: antialiased, not stepped"""
    return np.clip(cv2.GaussianBlur(m.astype(np.float32), (0, 0), s) * 1.5 - 0.25, 0, 1)


def lum(rgb):
    return rgb[..., :3].mean(-1)


def biggest(m, keep=1):
    n, lab, st, _ = cv2.connectedComponentsWithStats(m.astype(np.uint8), connectivity=4)
    if n <= 1:
        return m
    order = np.argsort(-st[1:, cv2.CC_STAT_AREA])[:keep] + 1
    return np.isin(lab, order)


def fill_holes(m, most=10 ** 9):
    n, lab, st, _ = cv2.connectedComponentsWithStats((~m).astype(np.uint8), connectivity=4)
    out = m.copy()
    H, W = m.shape
    for i in range(1, n):
        x, y, w, h, a = st[i]
        if x > 0 and y > 0 and x + w < W and y + h < H and a <= most:
            out |= lab == i
    return out


def along(path, xy):
    """for pixels xy (N,2): arc length of the nearest point of the path, the signed distance from it, the distance, the whole length"""
    p = spline(path, False, 2.0)
    keep = np.concatenate([[True], np.hypot(*np.diff(p, axis=0).T) > 1e-6])
    p = p[keep]
    d = np.diff(p, axis=0)
    seg = np.hypot(*d.T)
    t = d / seg[:, None]
    s = np.concatenate([[0], np.cumsum(seg)])
    _, near = cKDTree(p).query(xy)
    best = np.full(len(xy), 1e9)
    S = np.zeros(len(xy))
    V = np.zeros(len(xy))
    for k in (-1, 0):
        i = np.clip(near + k, 0, len(d) - 1)
        rel = xy - p[i]
        u = (rel * t[i]).sum(1)
        u = np.where(i == 0, np.minimum(u, seg[i]), np.where(i == len(d) - 1, np.maximum(u, 0), np.clip(u, 0, seg[i])))
        foot = rel - u[:, None] * t[i]
        q = np.hypot(*foot.T)
        m = q < best
        best[m] = q[m]
        S[m] = (s[i] + u)[m]
        V[m] = (t[i][:, 0] * rel[:, 1] - t[i][:, 1] * rel[:, 0])[m]
    return S, V, best, s[-1]


def at(path, s):
    p = spline(path, False, 2.0)
    d = np.diff(p, axis=0)
    seg = np.hypot(*d.T)
    c = np.concatenate([[0], np.cumsum(seg)])
    s = np.asarray(s, float)
    i = np.clip(np.searchsorted(c, s, 'right') - 1, 0, len(d) - 1)
    t = d[i] / seg[i][..., None]
    pos = p[i] + t * (s - c[i])[..., None]
    return pos, t


def sample(img, x, y):
    return cv2.remap(img, x.astype(np.float32), y.astype(np.float32), cv2.INTER_LINEAR, borderMode=cv2.BORDER_CONSTANT)


def tube(img, known, path, spans, half):
    """Paint the missing stretches of a tube-shaped part (a tail, a grip) by mirroring what is drawn next to them.

    path   the tube's centre line; known  mask of the pixels that really are the tube
    spans  [(s0, s1, from_left, from_right)]: stretch to paint, and the arc lengths its two mirrors start from (None = no such side)
    """
    H, W = known.shape
    out = img.copy()
    pts = spline(path, False, 2.0)
    x0, y0 = np.floor(pts.min(0) - half - 3).astype(int).clip(0)
    x1, y1 = np.ceil(pts.max(0) + half + 4).astype(int)
    x1, y1 = min(W, x1), min(H, y1)
    yy, xx = np.mgrid[y0:y1, x0:x1]
    xy = np.stack([xx.ravel(), yy.ravel()], 1).astype(float)
    S, V, D, total = along(path, xy)
    painted = np.zeros(known.shape, bool)
    src = img.copy()
    src[..., 3] = np.where(known, img[..., 3], 0)
    src[..., :3] *= src[..., 3:] / 255
    for s0, s1, left, right in spans:
        pick = (S >= s0) & (S <= s1) & (np.abs(V) <= half)
        s, v = S[pick], V[pick]
        acc = np.zeros((len(s), 4), np.float32)
        wsum = np.zeros(len(s), np.float32)
        for start, sign, usable in ((left, -1, 27), (right, 1, 27 if left is None else 60)):
            if start is None:
                continue
            u = np.abs(s - start)
            # bounce back and forth inside the drawn stretch
            u = np.abs((u + usable) % (2 * usable) - usable)
            pos, t = at(path, start + sign * u)
            n = np.stack([-t[:, 1], t[:, 0]], 1)
            q = pos + n * v[:, None]
            c = sample(src, q[:, 0][None], q[:, 1][None])[0]
            if left is not None and right is not None:
                k = np.clip((s - s0) / max(1, s1 - s0), 0, 1)
                w = (1 - k) if sign < 0 else k
                w = w * w * (3 - 2 * w)
            else:
                w = np.ones(len(s))
            acc += c * w[:, None]
            wsum += w.astype(np.float32)
        acc /= np.maximum(wsum, 1e-6)[:, None]
        a = acc[:, 3:]
        rgb = np.where(a > 1, acc[:, :3] / np.maximum(a, 1) * 255, 0)
        idx = np.flatnonzero(pick)
        yy_, xx_ = xy[idx, 1].astype(int), xy[idx, 0].astype(int)
        out[yy_, xx_, :3] = rgb
        out[yy_, xx_, 3] = np.clip(a[:, 0] * 1.0, 0, 255)
        painted[yy_, xx_] = True
    return out, painted


class Cut:
    """one figure being taken apart"""

    def __init__(self, img):
        self.N = img
        self.A = img[..., 3] > 8
        self.lum = lum(img)
        self.shape = img.shape[:2]

    def region(self, pts, smooth=True):
        return region(self.shape, pts, smooth)

    def piece(self, mask, ring=6, against=None, inside=2, near=None, reach=0, smooth=0.0):
        """The piece itself. `against`: the pixels it was cut from (where its edge has to be inked); default everything
        drawn that is not in the mask. `near` = (pixels, ring): a thinner ring against those. `reach`: how much further
        the ring may follow real ink. `smooth`: rounds the steps out of the traced edge."""
        m = mask & self.A
        other = self.A & ~m if against is None else against & self.A & ~m
        band = grow(m, ring) & other
        if reach:
            ink = grow(m, ring + reach) & other & (self.lum < 34)
            n, lab = cv2.connectedComponents((ink | grow(m, 2)).astype(np.uint8), connectivity=4)
            on = np.unique(lab[m])
            band |= ink & np.isin(lab, on[on > 0])
        if near is not None:
            band &= ~near[0] | grow(m, near[1])
        full = m | band
        if smooth:
            blurred = cv2.GaussianBlur(full.astype(np.float32), (0, 0), smooth) > 0.5
            zone = grow(band, 3)
            full = np.where(zone, blurred & (m | other), full)
            band = full & ~m
        out = self.N.copy()
        rgb = out[..., :3]
        # the far half of the line: what is not ink there belongs to the neighbour
        k = np.clip((self.lum - 24) / 14, 0, 1)
        rgb[band] = rgb[band] * (1 - k[band, None]) + INK * k[band, None]
        edge = m & grow(band, inside)
        k2 = np.clip((self.lum - 40) / 30, 0, 1)
        rgb[edge] = rgb[edge] * (1 - k2[edge, None]) + INK * k2[edge, None]
        a = soft(full) * 1.0
        # where the piece ends against the open air the drawing's own edge stays
        a = np.where(grow(~full & self.A, 3), a, full)
        out[..., 3] = self.N[..., 3] * a
        return out, full


def over(dst, src):
    a = src[..., 3:] / 255
    da = dst[..., 3:] / 255
    oa = a + da * (1 - a)
    rgb = np.where(oa > 0, (src[..., :3] * a + dst[..., :3] * da * (1 - a)) / np.maximum(oa, 1e-6), 0)
    return np.concatenate([rgb, oa * 255], -1)


def paste(dst, src):
    """over(), only where there is something to paste"""
    ys, xs = np.nonzero(src[..., 3] > 0)
    y0, y1, x0, x1 = ys.min(), ys.max() + 1, xs.min(), xs.max() + 1
    dst[y0:y1, x0:x1] = over(dst[y0:y1, x0:x1], src[y0:y1, x0:x1])
    return dst


def ink_line(shape, points, width, blur=0.7):
    """an ink line's mask, drawn smooth"""
    p = spline(points, False, 2)
    m = np.zeros(shape, np.float32)
    cv2.polylines(m, [np.round(p * 16).astype(np.int32)], False, 1.0, int(width), cv2.LINE_AA, 4)
    return cv2.GaussianBlur(m, (0, 0), blur)


def mix(rgb, colour, k):
    k = np.clip(k, 0, 1)[..., None]
    return rgb * (1 - k) + np.asarray(colour, np.float32) * k
