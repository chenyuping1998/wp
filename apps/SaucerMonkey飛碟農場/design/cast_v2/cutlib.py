"""Cutting and painting tools for the layered cast (2026-12-25).

The two figures are single screen-print drawings with a thick ink line round everything. A piece is cut by rough
points: between two points of an `i` run the cut follows the middle of the ink (a cheapest path through the dark
pixels), so both pieces keep an ink edge; a `c` run is a straight cut (through cloth, or outside the drawing).

What a piece hid is painted from the drawing itself: `synth` grows the neighbouring print into the hole patch by
patch (halftone, fur, check and denim carry on with their own grain), `ink` draws the line that closes it.
"""
import cv2
import numpy as np
from PIL import Image
from skimage.graph import route_through_array

INK = np.array([10, 14, 38], np.float32)


def load(path):
    return np.asarray(Image.open(path).convert('RGBA'), np.float32)


def disc_k(r):
    return cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * r + 1, 2 * r + 1))


def dilate(m, r):
    return m.copy() if r <= 0 else cv2.dilate(m.astype(np.uint8), disc_k(r)) > 0


def erode(m, r):
    # outside the canvas counts as outside the piece
    if r <= 0:
        return m.copy()
    p = np.pad(m, r)
    return (cv2.erode(p.astype(np.uint8), disc_k(r)) > 0)[r:-r, r:-r]


def blur(a, s):
    return cv2.GaussianBlur(a.astype(np.float32), (0, 0), s)


class Sheet:
    """one drawing: its pixels, where its ink is, and the cheapest-path cutter"""

    def __init__(self, path, ink_max=62):
        self.img = load(path)
        self.h, self.w = self.img.shape[:2]
        self.alpha = self.img[..., 3] > 100
        # the cut-out's faint halo (a few levels of alpha round everything) is not part of the drawing
        self.img[..., 3] = np.where(dilate(self.alpha, 2), self.img[..., 3], 0)
        self.ink = (self.img[..., :3].max(-1) < ink_max) & self.alpha
        dt = cv2.distanceTransform(self.ink.astype(np.uint8), cv2.DIST_L2, 5)
        light = self.img[..., :3].max(-1) / 255
        # the middle of a stroke is cheapest; bare paper outside the figure is dear but passable
        self.cost = np.where(self.ink, 0.06 + 0.5 / (1 + np.minimum(dt, 6)), 1.6 + 5 * light)
        self.cost[~self.alpha] = 2.5

    def snap(self, p, r=9):
        x, y = int(round(p[0])), int(round(p[1]))
        x0, x1, y0, y1 = max(0, x - r), min(self.w, x + r + 1), max(0, y - r), min(self.h, y + r + 1)
        if x1 <= x0 or y1 <= y0:
            return x, y
        c = self.cost[y0:y1, x0:x1].copy()
        yy, xx = np.mgrid[y0:y1, x0:x1]
        c += 0.02 * np.hypot(xx - x, yy - y)
        j, i = np.unravel_index(np.argmin(c), c.shape)
        return x0 + i, y0 + j

    def wire(self, a, b, pad=26):
        x0, x1 = max(0, min(a[0], b[0]) - pad), min(self.w, max(a[0], b[0]) + pad + 1)
        y0, y1 = max(0, min(a[1], b[1]) - pad), min(self.h, max(a[1], b[1]) + pad + 1)
        path, _ = route_through_array(self.cost[y0:y1, x0:x1], (a[1] - y0, a[0] - x0), (b[1] - y0, b[0] - x0), fully_connected=True, geometric=True)
        return [(x + x0, y + y0) for y, x in path]

    def trace(self, runs):
        """[('i', pts), ('c', pts), ...] -> a closed outline"""
        out = []
        for kind, pts in runs:
            if kind == 'i':
                q = [self.snap(p) for p in pts]
                for a, b in zip(q, q[1:]):
                    out += self.wire(a, b)
                if len(q) == 1:
                    out.append(q[0])
            else:
                out += [tuple(p) for p in pts]
        return out

    def region(self, runs, keep_ink=7):
        """the pixels inside the outline, plus the other half of the ink it was cut through"""
        m = poly((self.h, self.w), self.trace(runs))
        if keep_ink:
            # the far half of the stroke, without the teeth of whatever else is black next to it
            ext = m | (dilate(m, keep_ink) & self.ink)
            m = m | (blur(ext, 3.0) > 0.55)
        return m & (self.img[..., 3] > 0)


def poly(shape, pts):
    m = np.zeros(shape, np.uint8)
    cv2.fillPoly(m, [np.round(np.array(pts, float)).astype(np.int32)], 1)
    return m > 0


def disc(shape, c, r):
    yy, xx = np.mgrid[0:shape[0], 0:shape[1]]
    return (xx - c[0]) ** 2 + (yy - c[1]) ** 2 <= r * r


def ellipse(shape, c, ax, deg=0):
    m = np.zeros(shape, np.uint8)
    cv2.ellipse(m, (int(round(c[0])), int(round(c[1]))), (int(ax[0]), int(ax[1])), deg, 0, 360, 1, -1)
    return m > 0


def spline(pts, n=24, closed=False):
    """a smooth line through the points (Catmull-Rom)"""
    P = [np.array(p, float) for p in pts]
    Q = ([P[-1]] + P + [P[0], P[1]]) if closed else ([2 * P[0] - P[1]] + P + [2 * P[-1] - P[-2]])
    out = []
    for i in range(1, len(Q) - 2):
        a, b, c, d = Q[i - 1], Q[i], Q[i + 1], Q[i + 2]
        for k in range(n):
            t = k / n
            out.append(tuple(0.5 * ((2 * b) + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t * t + (3 * b - a - 3 * c + d) * t ** 3)))
    if not closed:
        out.append(tuple(P[-1]))
    return out


def stroke(shape, pts, width):
    """coverage 0..1 of a line `width` px wide (a list: the width at each end, tapered between), 4x supersampled"""
    S = 4
    pts = np.array(pts, float)
    x0, y0 = np.floor(pts.min(0) - 20).astype(int)
    x1, y1 = np.ceil(pts.max(0) + 20).astype(int)
    x0, y0, x1, y1 = max(0, x0), max(0, y0), min(shape[1], x1), min(shape[0], y1)
    big = np.zeros(((y1 - y0) * S, (x1 - x0) * S), np.uint8)
    q = (pts - (x0, y0)) * S
    ws = np.interp(np.linspace(0, 1, len(q)), np.linspace(0, 1, len(width)), width) if isinstance(width, (list, tuple)) else np.full(len(q), width)
    for a, b, w in zip(q, q[1:], ws):
        cv2.line(big, tuple(np.round(a).astype(int)), tuple(np.round(b).astype(int)), 255, max(1, int(round(w * S))), cv2.LINE_AA)
    out = np.zeros(shape, np.float32)
    out[y0:y1, x0:x1] = cv2.resize(big, (x1 - x0, y1 - y0), interpolation=cv2.INTER_AREA) / 255
    return out


def synth(rgb, known, target, source, patch=21, guide=None, weight=0.0, seed=1):
    """fill `target` with print grown from `source` (exemplar patches matched to what is already there).

    guide: the brightness wanted at each pixel (0..255); weight: how much it counts against the match."""
    todo0 = target & ~known
    if not todo0.any():
        return rgb.copy()
    ys, xs = np.nonzero(todo0)
    pad = patch + 4
    y0, y1, x0, x1 = max(0, ys.min() - pad), min(rgb.shape[0], ys.max() + pad + 1), max(0, xs.min() - pad), min(rgb.shape[1], xs.max() + pad + 1)
    win = np.s_[y0:y1, x0:x1]
    ys, xs = np.nonzero(source)
    sy0, sy1, sx0, sx1 = ys.min(), ys.max() + 1, xs.min(), xs.max() + 1
    src = rgb[sy0:sy1, sx0:sx1].astype(np.float32)
    out = rgb.copy()
    out[win] = _grow(out[win].astype(np.float32), known[win].copy(), todo0[win].copy(), src, source[sy0:sy1, sx0:sx1], patch, None if guide is None else guide[win], weight, seed)
    return out


def _grow(out, have, todo, src, smask, patch, guide, weight, seed):
    rng = np.random.default_rng(seed)
    r = patch // 2
    ok = erode(smask, r)
    if not ok.any():
        raise ValueError('no whole patch fits in the source')
    tone = blur(src.mean(-1), r / 1.5)
    H, W = have.shape
    ref_ok = ok[r:ok.shape[0] - r, r:ok.shape[1] - r]
    ref_tone = tone[r:tone.shape[0] - r, r:tone.shape[1] - r]
    k3 = np.ones((3, 3), np.uint8)
    first = have.copy()
    ramp = np.minimum(np.minimum(*np.mgrid[0:patch, 0:patch]), np.minimum(*(patch - 1 - np.mgrid[0:patch, 0:patch])))
    ramp = np.clip((ramp + 0.5) / 5, 0, 1).astype(np.float32)[..., None]
    while todo.any():
        conf = cv2.boxFilter(have.astype(np.float32), -1, (patch, patch), normalize=False, borderType=cv2.BORDER_CONSTANT)
        front = todo & (cv2.dilate(have.astype(np.uint8), k3) > 0)
        if not front.any():
            front = todo
        k = int(np.argmax(np.where(front, conf, -1)))
        y, x = divmod(k, W)
        y, x = min(max(y, r), H - r - 1), min(max(x, r), W - r - 1)
        ty, tx = slice(y - r, y + r + 1), slice(x - r, x + r + 1)
        put = todo[ty, tx]
        if not put.any():
            out.reshape(-1, 3)[k] = src[ok].mean(0)
            have.reshape(-1)[k], todo.reshape(-1)[k] = True, False
            continue
        M = have[ty, tx].astype(np.float32)
        if M.sum() < 4:
            res = np.zeros(ref_ok.shape, np.float32)
        else:
            res = cv2.matchTemplate(src, out[ty, tx], cv2.TM_SQDIFF, mask=np.dstack([M] * 3)) / (M.sum() * 3)
        if guide is not None and weight:
            res = res + weight * (ref_tone - guide[y, x]) ** 2
        res = np.where(ref_ok, res, np.inf)
        pick = np.flatnonzero(res.ravel() <= res.min() * 1.06 + 1e-3)
        j, i = divmod(int(rng.choice(pick)), res.shape[1])
        P = src[j:j + patch, i:i + patch]
        mine = (have[ty, tx] & ~first[ty, tx])[..., None]
        block = out[ty, tx]
        out[ty, tx] = np.where(put[..., None], P, np.where(mine, block * (1 - ramp) + P * ramp, block))
        have[ty, tx] |= put
        todo[ty, tx] = False
    return out


def rim(mask, width):
    """the band just inside a mask's edge"""
    return mask & ~erode(mask, width)


def soft(mask, s=0.7):
    """anti-aliased alpha of a mask"""
    return np.clip(blur(mask.astype(np.float32), s), 0, 1)


class Piece:
    def __init__(self, rgb, alpha):
        self.rgb, self.a = rgb.astype(np.float32), alpha.astype(np.float32)

    def ink(self, cover, only=None):
        c = cover if only is None else cover * only
        self.rgb = self.rgb * (1 - c[..., None]) + INK * c[..., None]
        self.a = np.maximum(self.a, c)
        return self

    def rgba(self):
        return np.dstack([self.rgb, self.a * 255]).round().clip(0, 255).astype(np.uint8)


def over(dst, src, x=0, y=0):
    """straight-alpha composite of an RGBA array on an RGBA float canvas"""
    h, w = src.shape[:2]
    d = dst[y:y + h, x:x + w]
    s = src.astype(np.float32)
    a = s[..., 3:] / 255
    da = d[..., 3:] / 255
    oa = a + da * (1 - a)
    d[..., :3] = np.where(oa > 0, (s[..., :3] * a + d[..., :3] * da * (1 - a)) / np.maximum(oa, 1e-6), 0)
    d[..., 3:] = oa * 255
