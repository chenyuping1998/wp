"""(Hard Time batch 2 copy of Delft 11-25 tools/fit_hole.py, 12-21.)
Fit a Codex delivery to the master around each hole before taking the hole content.

Codex redraws the whole canvas: inside a hole its stripes / folds continue ITS OWN drawing, which is a few px
off the master's and a few levels off in colour (MG blacks come back greener). Pasting the hole as is leaves
a visible patch outline at the hole edge, exactly where a moving part bares the underpaint.
Per hole component:
  1. colour: affine RGB map delivery -> master fitted on figure pixels in a 60 px ring outside the hole
     (robust: refit without the 20 % worst pixels);
  2. position: local shifts measured by masked cross-correlation of 56 px windows on a line 14 px outside
     the hole (kept only when they lower the error), interpolated across the hole and smoothed, so the
     content in the hole lines up with the master at the edge and bends smoothly inside (TV-L1 flow only
     moved 1-4 px: it cannot follow a 10-15 px stripe offset);
  3. paste the hole (dilated 1, 1 px feather) into the input.
  /Applications/anaconda3/bin/python3 -I tools/fit_hole.py <name> [...]
Writes review/accept/<name>-fitted.png (merged) and adds 'fit' to review/accept/report.json:
ring step (mean |diff| in a 3 px ring outside the hole) before / after.
"""
import sys, json
from pathlib import Path
import numpy as np
from PIL import Image
from scipy import ndimage as ndi
from skimage.registration import optical_flow_tvl1, phase_cross_correlation
from skimage.transform import warp
from scipy.interpolate import griddata

HERE = Path(__file__).resolve().parents[1]
DL, INP, OUT = HERE / 'delivery', HERE / 'inputs', HERE / 'review' / 'accept'


def rgb(p):
    return np.asarray(Image.open(p).convert('RGB')).astype(np.float32)


def green(a):
    return (a[..., 1] > 200) & (a[..., 0] < 80) & (a[..., 2] < 80)


def magenta(a):
    return (a[..., 0] > 190) & (a[..., 2] > 190) & (a[..., 1] < 90)


def gray(a):
    return (0.299 * a[..., 0] + 0.587 * a[..., 1] + 0.114 * a[..., 2]) / 255


def fit_colour(src, dst, sel):
    X = np.c_[src[sel], np.ones(sel.sum())]
    Y = dst[sel]
    A = np.linalg.lstsq(X, Y, rcond=None)[0]
    r = np.abs(X @ A - Y).sum(1)
    keep = r <= np.quantile(r, 0.8)
    A = np.linalg.lstsq(X[keep], Y[keep], rcond=None)[0]
    return A


def patch_shifts(I, Dc, H, F, dist=14, step=12, r=28, lim=24):
    """local shifts measured on figure pixels just outside the hole: for points on the line `dist` px outside
    it, masked normalised cross-correlation of a (2r)^2 window; kept only when the shift really lowers the error."""
    band = ndi.binary_dilation(H, iterations=dist)
    line = band & ~ndi.binary_erosion(band) & F
    ys, xs = np.where(line)
    order = np.lexsort((xs, ys))
    pts, taken = [], np.zeros(I.shape[:2], bool)
    gI, gD = gray(I), gray(Dc)
    for y, x in zip(ys[order], xs[order]):
        if taken[max(0, y - step // 2):y + step // 2 + 1, max(0, x - step // 2):x + step // 2 + 1].any():
            continue
        taken[y, x] = True
        y0, y1, x0, x1 = y - r, y + r, x - r, x + r
        if y0 < 0 or x0 < 0 or y1 > I.shape[0] or x1 > I.shape[1]:
            continue
        m = F[y0:y1, x0:x1]
        if m.mean() < 0.3 or gI[y0:y1, x0:x1][m].std() < 0.03:
            continue
        a, b = gI[y0:y1, x0:x1], gD[y0:y1, x0:x1]
        sh = phase_cross_correlation(a, b, reference_mask=m, moving_mask=m, overlap_ratio=0.5)
        sh = sh[0] if isinstance(sh, tuple) else sh
        dy, dx = float(sh[0]), float(sh[1])
        if abs(dy) > lim or abs(dx) > lim:
            continue
        # error before / after on the (inner) masked window
        e0 = np.abs(a - b)[m].mean()
        bs = ndi.shift(gD, (dy, dx), order=1, mode='nearest')[y0:y1, x0:x1]
        e1 = np.abs(a - bs)[m].mean()
        if e1 < 0.85 * e0:
            pts.append((y, x, dy, dx))
        else:
            pts.append((y, x, 0.0, 0.0))
    return np.array(pts, np.float32).reshape(-1, 4)


def ring_step(a, b, hole, fig):
    ring = ndi.binary_dilation(hole, iterations=4) & ~ndi.binary_dilation(hole, iterations=1) & fig
    return float(np.abs(a - b).mean(-1)[ring].mean()) if ring.any() else 0.0


def fit(name, pad=90):
    item = name.rsplit('-', 1)[0]
    inp, dl = rgb(INP / f'{item}-input.png'), rgb(DL / f'{name}.png')
    if dl.shape != inp.shape:   # Codex sometimes returns another size (12-21 copy)
        dl = np.asarray(Image.fromarray(dl.astype(np.uint8)).resize((inp.shape[1], inp.shape[0]), Image.LANCZOS)).astype(np.float32)
    hole_all = green(inp)
    fig_in = ~magenta(inp) & ~hole_all
    out = inp.copy()
    lab, n = ndi.label(ndi.binary_dilation(hole_all, iterations=2))
    rep = []
    for i in range(1, n + 1):
        comp = (lab == i) & hole_all
        if comp.sum() < 50:
            continue
        ys, xs = np.where(comp)
        y0, y1 = max(0, ys.min() - pad), min(inp.shape[0], ys.max() + pad)
        x0, x1 = max(0, xs.min() - pad), min(inp.shape[1], xs.max() + pad)
        I, D, H = inp[y0:y1, x0:x1], dl[y0:y1, x0:x1], comp[y0:y1, x0:x1]
        F = fig_in[y0:y1, x0:x1] & ~ndi.binary_dilation(hole_all[y0:y1, x0:x1], iterations=2)
        dmag = magenta(D)
        # 1. colour
        ring = ndi.binary_dilation(H, iterations=60) & F & ~dmag
        A = fit_colour(D, I, ring)
        Dc = D.copy()
        figd = ~dmag
        Dc[figd] = np.c_[D[figd], np.ones(figd.sum())] @ A
        Dc = np.clip(Dc, 0, 255)
        # 2. position: local shifts measured just outside the hole, interpolated across it
        rr, cc = np.meshgrid(np.arange(I.shape[0]), np.arange(I.shape[1]), indexing='ij')
        P = patch_shifts(I, Dc, H, F)
        if len(P) >= 3:
            dy = griddata(P[:, :2], P[:, 2], (rr, cc), method='linear')
            dx = griddata(P[:, :2], P[:, 3], (rr, cc), method='linear')
            nn_y = griddata(P[:, :2], P[:, 2], (rr, cc), method='nearest')
            nn_x = griddata(P[:, :2], P[:, 3], (rr, cc), method='nearest')
            dy = np.where(np.isnan(dy), nn_y, dy); dx = np.where(np.isnan(dx), nn_x, dx)
            v, u = ndi.gaussian_filter(-dy, 5), ndi.gaussian_filter(-dx, 5)
        else:
            v = u = np.zeros(I.shape[:2], np.float32)
        W = np.stack([warp(Dc[..., k], np.array([rr + v, cc + u]), mode='edge', preserve_range=True)
                      for k in range(3)], -1)
        # 3. paste (hole + 1 px, 1 px feather)
        m = ndi.gaussian_filter(ndi.binary_dilation(H, iterations=1).astype(np.float32), 0.7)[..., None]
        m[ndi.binary_dilation(H, iterations=1)] = 1
        before = ring_step(D, I, H, F)
        after = ring_step(W, I, H, F)
        o = out[y0:y1, x0:x1]
        out[y0:y1, x0:x1] = o * (1 - m) + W * m
        rep.append({'bbox': [int(x0), int(y0), int(x1), int(y1)], 'px': int(H.sum()),
                    'ring_before': round(before, 1), 'ring_after': round(after, 1),
                    'shift_max': round(float(np.hypot(v, u)[H].max()), 1), 'shift_mean': round(float(np.hypot(v, u)[H].mean()), 1),
                    'points': int(len(P)), 'points_moved': int((np.abs(P[:, 2:]).sum(1) > 0).sum()) if len(P) else 0})
    Image.fromarray(np.clip(out, 0, 255).astype(np.uint8)).save(OUT / f'{name}-fitted.png')
    return rep


if __name__ == '__main__':
    rp = OUT / 'report.json'
    allrep = json.loads(rp.read_text()) if rp.exists() else {}
    for nm in sys.argv[1:]:
        r = fit(nm)
        allrep.setdefault(nm, {})['fit'] = r
        print(nm, r)
    rp.write_text(json.dumps(allrep, indent=1))
