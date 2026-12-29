"""Hidden-area fill helpers (Tunnel Teller cast split v2, 2026-11-28). All take/return RGBA uint8 arrays."""
import numpy as np
from PIL import Image, ImageDraw
from scipy import ndimage as ndi
from splitlib import W, H, ink_mask


def translate_fill(L, region, steps, own=None):
    """Fill `region` (bool) of layer L with L's own pixels found at p + d for d in steps (first opaque source wins)."""
    out = L.copy()
    src_ok = (L[..., 3] == 255) if own is None else own
    todo = region & (out[..., 3] == 0)
    ys, xs = np.nonzero(todo)
    done = np.zeros(len(ys), bool)
    for dx, dy in steps:
        sx, sy = xs + dx, ys + dy
        ok = (~done) & (sx >= 0) & (sx < W) & (sy >= 0) & (sy < H)
        ok[ok] &= src_ok[sy[ok], sx[ok]]
        out[ys[ok], xs[ok]] = L[sy[ok], sx[ok]]
        out[ys[ok], xs[ok], 3] = 255
        done |= ok
    return out, int((~done).sum())


def nearest_fill(L, region, src):
    out = L.copy()
    if not region.any() or not src.any():
        return out
    _, (iy, ix) = ndi.distance_transform_edt(~src, return_indices=True)
    out[region, :3] = L[iy[region], ix[region], :3]
    out[region, 3] = 255
    return out


def line_mask(points, width, ss=4):
    """Anti-aliased polyline coverage in [0,1] (supersampled)."""
    im = Image.new('L', (W * ss // 2, H * ss // 2), 0)
    d = ImageDraw.Draw(im)
    pts = [(x * ss / 2, y * ss / 2) for x, y in points]
    d.line(pts, fill=255, width=int(round(width * ss / 2)), joint='curve')
    r = width * ss / 4
    for x, y in pts:
        d.ellipse([x - r, y - r, x + r, y + r], fill=255)
    return np.asarray(im.resize((W, H), Image.LANCZOS)).astype(np.float32) / 255


INK = np.array([28, 26, 24], np.float32)


def add_ink(L, cov, within=None):
    """Paint ink with coverage cov (0..1) over layer L; only where L is opaque (and inside `within`)."""
    out = L.astype(np.float32)
    c = cov.copy()
    if within is not None:
        c = c * within
    c = c * (out[..., 3] / 255)
    out[..., :3] = out[..., :3] * (1 - c[..., None]) + INK * c[..., None]
    return np.clip(out.round(), 0, 255).astype(np.uint8)


def key_magenta(rgb):
    """Alpha from a flat-magenta background (Delft prep_repaint)."""
    R, G, B = rgb[..., 0].astype(np.float32), rgb[..., 1].astype(np.float32), rgb[..., 2].astype(np.float32)
    bg = np.clip((np.minimum(R, B) - G - 70) / 120, 0, 1) * (np.abs(R - B) < 70)
    a = 1 - bg
    return np.where(a > 0.92, 1.0, np.where(a < 0.08, 0.0, a))


def decontaminate(L):
    """Semi-transparent pixels take the colour of the nearest solid pixel."""
    out = L.copy()
    solid = ndi.binary_erosion(L[..., 3] == 255, iterations=1)
    if not solid.any():
        return out
    edge = (L[..., 3] > 0) & (L[..., 3] < 255)
    _, (iy, ix) = ndi.distance_transform_edt(~solid, return_indices=True)
    out[edge, :3] = L[iy[edge], ix[edge], :3]
    return out


def mirror_fill(L, region, d, own, kmax=300):
    """Fill region by reflecting the layer's own pixels across the visible boundary along direction d (unit-ish
    vector): a hidden pixel t px from the boundary takes the own pixel 2t px along d (texture stays continuous at the
    boundary, where a moving part first bares it). Falls back to the boundary pixel itself."""
    out = L.copy()
    ys, xs = np.nonzero(region & (L[..., 3] == 0))
    if not len(ys):
        return out, 0
    d = np.asarray(d, float); d /= np.linalg.norm(d)
    t = np.full(len(ys), -1)
    for k in range(1, kmax):
        qx = np.round(xs + k * d[0]).astype(int); qy = np.round(ys + k * d[1]).astype(int)
        ok = (t < 0) & (qx >= 0) & (qx < W) & (qy >= 0) & (qy < H)
        ok[ok] &= own[qy[ok], qx[ok]]
        t[ok] = k
        if (t >= 0).all():
            break
    has = t > 0
    sx = np.round(xs + 2 * t * d[0]).astype(int); sy = np.round(ys + 2 * t * d[1]).astype(int)
    good = has & (sx >= 0) & (sx < W) & (sy >= 0) & (sy < H)
    good[good] &= own[sy[good], sx[good]]
    bx = np.round(xs + t * d[0]).astype(int); by = np.round(ys + t * d[1]).astype(int)
    fb = has & ~good
    out[ys[good], xs[good]] = L[sy[good], sx[good]]
    out[ys[fb], xs[fb]] = L[by[fb], bx[fb]]
    out[ys[has], xs[has], 3] = 255
    return out, int((~has).sum())


def clean_fragments(owner, idx_of, A, min_keep=0):
    """Per layer keep the biggest 8-connected piece of its owned pixels; every other piece goes to the neighbouring
    layer it touches most (the composite is unchanged). Returns the number of pixels moved."""
    moved = 0
    st = np.ones((3, 3))
    for i in idx_of:
        m = (owner == i) & A
        lab, n = ndi.label(m, structure=st)
        if n <= 1:
            continue
        sizes = ndi.sum(m, lab, range(1, n + 1))
        big = 1 + int(np.argmax(sizes))
        for j in range(1, n + 1):
            if j == big or sizes[j - 1] >= min_keep > 0:
                continue
            piece = lab == j
            ring = ndi.binary_dilation(piece, structure=st) & ~piece & A
            nb = owner[ring]; nb = nb[(nb != i) & (nb >= 0)]
            if len(nb):
                owner[piece] = np.bincount(nb).argmax(); moved += int(piece.sum())
    return moved


def ink_to_front(owner, M, idx, fronts, backs, reach=12, ink_thr=80):
    """Outline ink that the polygons left on a layer behind (hand outline on the skirt, cuff outline on the waist):
    an ink pixel owned by a `backs` layer goes to the `fronts` layer whose non-ink fill is nearer than its own
    layer's fill (and within `reach`). Returns pixels moved."""
    A = M[..., 3] > 0
    ink = (M[..., :3].max(-1) < ink_thr) & A
    moved = 0
    dist_back = {}
    for b in backs:
        fill_b = (owner == idx[b]) & ~ink
        dist_back[b] = ndi.distance_transform_edt(~fill_b) if fill_b.any() else np.full(owner.shape, 1e9)
    for f in fronts:
        fill_f = (owner == idx[f]) & ~ink
        if not fill_f.any():
            continue
        df = ndi.distance_transform_edt(~fill_f)
        for b in backs:
            cand = ink & (owner == idx[b]) & (df <= reach) & (df < dist_back[b] - 1)
            # keep only ink connected (through ink) to the front part's own outline
            lab, n = ndi.label(cand | (ink & (owner == idx[f])), structure=np.ones((3, 3)))
            keep = np.isin(lab, np.unique(lab[ink & (owner == idx[f])]))
            m = cand & keep
            owner[m] = idx[f]; moved += int(m.sum())
    return moved


def paint_tube(L, p0, p1, w0, w1, region, base, ink=(28, 26, 24), hatch=3, seed=0, top_open=True):
    """Paint a sleeve tube (woodcut style) from p0 (open end, hidden under the part it continues) to p1 (round cap):
    flat base colour, `hatch` short dark strokes on the shadow side, a bold ink outline on both sides and the cap.
    Only into `region` (pixels hidden at rest) where L is empty. Returns L and the painted pixel count."""
    ss = 4
    p0 = np.asarray(p0, float); p1 = np.asarray(p1, float)
    u = (p1 - p0) / np.linalg.norm(p1 - p0); n = np.array([-u[1], u[0]])
    def shape(grow):
        im = Image.new('L', (W * ss // 2, H * ss // 2), 0); d = ImageDraw.Draw(im)
        a0, a1 = w0 + grow, w1 + grow
        q = [p0 + n * a0 - u * 30, p1 + n * a1, p1 - n * a1, p0 - n * a0 - u * 30]
        d.polygon([(x * ss / 2, y * ss / 2) for x, y in q], fill=255)
        r = a1 * ss / 2; c = p1 * ss / 2
        d.ellipse([c[0] - r, c[1] - r, c[0] + r, c[1] + r], fill=255)
        return np.asarray(im.resize((W, H), Image.LANCZOS)).astype(np.float32) / 255
    outer = shape(0); inner = shape(-5)
    out = L.astype(np.float32)
    put = region & (L[..., 3] == 0) & (outer > 0.5)
    col = np.zeros((H, W, 3), np.float32); col[:] = base
    # shadow-side hatching: short strokes parallel-ish to the tube, on the -n side
    rng = np.random.default_rng(seed)
    hm = Image.new('L', (W, H), 0); hd = ImageDraw.Draw(hm)
    Lt = np.linalg.norm(p1 - p0)
    for k in range(hatch):
        t = 0.2 + 0.6 * (k + 0.5) / hatch + rng.uniform(-0.05, 0.05)
        c = p0 + (p1 - p0) * t - n * (w0 * 0.45)
        a = c - u * Lt * 0.12 + n * 3; b = c + u * Lt * 0.12 - n * 6
        hd.line([tuple(a), tuple(b)], fill=255, width=5)
    hmask = np.asarray(hm) > 0
    col[hmask] = ink
    edge = (outer > 0.5) & (inner < 0.5)
    if top_open:   # no outline across the open end
        yy, xx = np.mgrid[0:H, 0:W]
        tpos = (xx - p0[0]) * u[0] + (yy - p0[1]) * u[1]
        edge &= tpos > 8
    col[edge] = ink
    out[put, :3] = col[put]; out[put, 3] = 255
    return np.clip(out.round(), 0, 255).astype(np.uint8), int(put.sum())
