"""Heads: the face cels in the drawing's own pixels, split into eyes and mouth, and eyes that can look around."""
import cv2
import numpy as np
from PIL import Image

from cutlib import INK, Piece, blur, dilate, erode, poly, soft, spline


def cel(src_dir, cast, name, geo, size, shift=(0, 0)):
    """an expression drawing laid over the master, in the master's pixels -> RGB, alpha"""
    ox, k, cx, cy = geo
    e = np.asarray(Image.open(src_dir / cast / 'expressions' / f'{name}.png').convert('RGBA'), np.float32)
    kx, ky = 440 / e.shape[1], 420 / e.shape[0]
    M = np.array([[kx / k, 0, (60 - cx) / k + ox + shift[0]], [0, ky / k, (0 - cy) / k + shift[1]]], np.float32)
    # shrink with proper averaging: pre-blur by half the ratio
    pre = cv2.GaussianBlur(e, (0, 0), 0.5 * k / kx * 0.62)
    w = cv2.warpAffine(pre, M, size, flags=cv2.INTER_CUBIC)
    return w[..., :3].clip(0, 255), w[..., 3] / 255


def register(ref, img, box, reach=40):
    """how far `img` must move so that what is in `box` of `ref` lies on itself"""
    x0, y0, x1, y1 = box
    T = ref[y0:y1, x0:x1].mean(-1).astype(np.float32)
    W = img[y0 - reach:y1 + reach, x0 - reach:x1 + reach].mean(-1).astype(np.float32)
    r = cv2.matchTemplate(W, T, cv2.TM_CCOEFF_NORMED)
    _, best, _, (i, j) = cv2.minMaxLoc(r)
    return reach - i, reach - j, best


def skin_match(img, ref, zone):
    """the cel's flat skin brought to the master's skin tone (inks, teeth and tongue keep theirs)"""
    def tone(a):
        px = a[zone]
        m = (px[:, 0] > 215) & (px[:, 1] > 130) & (px[:, 1] < 205) & (px[:, 2] < 150)
        return np.median(px[m], 0)
    a, b = tone(img), tone(ref)
    d = np.linalg.norm(img - a, axis=-1)
    w = np.clip(1 - (d - 30) / 60, 0, 1)
    return img + (b - a) * w[..., None], a, b


def patch(img, zone, feather=4.0, alpha=None):
    """a feathered patch of a cel: solid inside, gone at the outline"""
    inner = erode(zone, int(round(feather)))
    a = np.clip(blur(inner.astype(np.float32), feather / 2), 0, 1) * zone
    if alpha is not None:
        a = a * alpha
    return Piece(img, a)


def ellipse_pts(c, a, b, deg, n=60):
    t = np.linspace(0, 2 * np.pi, n, endpoint=False)
    ca, sa = np.cos(np.radians(deg)), np.sin(np.radians(deg))
    x, y = a * np.cos(t), b * np.sin(t)
    return [(c[0] + ca * u - sa * v, c[1] + sa * u + ca * v) for u, v in zip(x, y)]


def smooth_poly(shape, pts, s=4):
    """an anti-aliased filled closed curve through the points"""
    P = np.array(spline(pts, 10, closed=True))
    big = np.zeros((shape[0] * s, shape[1] * s), np.uint8) if shape[0] * shape[1] < 4e5 else None
    x0, y0 = np.floor(P.min(0) - 3).astype(int)
    x1, y1 = np.ceil(P.max(0) + 3).astype(int)
    big = np.zeros(((y1 - y0) * s, (x1 - x0) * s), np.uint8)
    cv2.fillPoly(big, [np.round((P - (x0, y0)) * s).astype(np.int32)], 255, cv2.LINE_AA)
    out = np.zeros(shape, np.float32)
    out[y0:y1, x0:x1] = cv2.resize(big, (x1 - x0, y1 - y0), interpolation=cv2.INTER_AREA) / 255
    return out
