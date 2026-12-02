"""Fit one Codex delivery to the input around the green hole (colour + local position, after Delft/Tunnel fit_hole.py)
and key the new arm off magenta. usage: python3 -I tools/fit_arm.py <cast> <letter>
writes review/fit/<cast>-<letter>-fitted.png (input render with the hole filled), <cast>-<letter>-arm.npz
(premultiplied-free RGBA of the hole content in input pixels) and adds the ring numbers to review/fit/report.json."""
import sys, json
from pathlib import Path
import numpy as np
from PIL import Image
from scipy import ndimage as ndi
from scipy.interpolate import griddata
from skimage.registration import phase_cross_correlation
from skimage.transform import warp

HERE = Path(__file__).resolve().parents[1]
OUT = HERE / 'review' / 'fit'; OUT.mkdir(parents=True, exist_ok=True)
MAG = np.array([255., 0., 255.])

def rgb(p, size=None):
    im = Image.open(p).convert('RGB')
    if size and im.size != size: im = im.resize(size, Image.LANCZOS)
    return np.asarray(im).astype(np.float32)

def gray(a): return (0.299 * a[..., 0] + 0.587 * a[..., 1] + 0.114 * a[..., 2]) / 255
def magenta(a): return (a[..., 0] > 190) & (a[..., 2] > 190) & (a[..., 1] < 90)

def fit_colour(src, dst, sel):
    X = np.c_[src[sel], np.ones(sel.sum())]; Y = dst[sel]
    A = np.linalg.lstsq(X, Y, rcond=None)[0]
    r = np.abs(X @ A - Y).sum(1); keep = r <= np.quantile(r, 0.8)
    return np.linalg.lstsq(X[keep], Y[keep], rcond=None)[0]

def patch_shifts(I, Dc, H, F, dist=14, step=12, r=28, lim=24):
    band = ndi.binary_dilation(H, iterations=dist); line = band & ~ndi.binary_erosion(band) & F
    ys, xs = np.where(line); order = np.lexsort((xs, ys)); pts = []; taken = np.zeros(I.shape[:2], bool)
    gI, gD = gray(I), gray(Dc)
    for y, x in zip(ys[order], xs[order]):
        if taken[max(0, y - step // 2):y + step // 2 + 1, max(0, x - step // 2):x + step // 2 + 1].any(): continue
        taken[y, x] = True
        y0, y1, x0, x1 = y - r, y + r, x - r, x + r
        if y0 < 0 or x0 < 0 or y1 > I.shape[0] or x1 > I.shape[1]: continue
        m = F[y0:y1, x0:x1]
        if m.mean() < 0.3 or gI[y0:y1, x0:x1][m].std() < 0.03: continue
        a, b = gI[y0:y1, x0:x1], gD[y0:y1, x0:x1]
        sh = phase_cross_correlation(a, b, reference_mask=m, moving_mask=m, overlap_ratio=0.5)
        sh = sh[0] if isinstance(sh, tuple) else sh
        dy, dx = float(sh[0]), float(sh[1])
        if abs(dy) > lim or abs(dx) > lim: continue
        e0 = np.abs(a - b)[m].mean(); e1 = np.abs(a - ndi.shift(gD, (dy, dx), order=1, mode='nearest')[y0:y1, x0:x1])[m].mean()
        pts.append((y, x, dy, dx) if e1 < 0.85 * e0 else (y, x, 0., 0.))
    return np.array(pts, np.float32).reshape(-1, 4)

def ring_step(a, b, hole, fig):
    ring = ndi.binary_dilation(hole, iterations=4) & ~ndi.binary_dilation(hole, iterations=1) & fig
    return float(np.abs(a - b).mean(-1)[ring].mean()) if ring.any() else 0.

def fit(cast, letter, pad=90):
    rend = rgb(HERE / 'inputs' / f'{cast}-render.png'); hole = np.load(HERE / 'inputs' / f'{cast}-hole.npy')
    D = rgb(HERE / 'delivery' / f'{cast}-arm-{letter}.png', (rend.shape[1], rend.shape[0]))
    fig = ~magenta(rend)
    ys, xs = np.where(hole); y0, y1 = max(0, ys.min() - pad), min(rend.shape[0], ys.max() + pad); x0, x1 = max(0, xs.min() - pad), min(rend.shape[1], xs.max() + pad)
    I, Dw, H = rend[y0:y1, x0:x1], D[y0:y1, x0:x1], hole[y0:y1, x0:x1]
    F = fig[y0:y1, x0:x1] & ~ndi.binary_dilation(H, iterations=2)
    dmag = magenta(Dw)
    A = fit_colour(Dw, I, ndi.binary_dilation(H, iterations=60) & F & ~dmag)
    Dc = np.clip(np.c_[Dw.reshape(-1, 3), np.ones(Dw.shape[0] * Dw.shape[1])] @ A, 0, 255).reshape(Dw.shape)
    rr, cc = np.meshgrid(np.arange(I.shape[0]), np.arange(I.shape[1]), indexing='ij')
    P = patch_shifts(I, Dc, H, F)
    if len(P) >= 3:
        dy = griddata(P[:, :2], P[:, 2], (rr, cc), method='linear'); dx = griddata(P[:, :2], P[:, 3], (rr, cc), method='linear')
        dy = np.where(np.isnan(dy), griddata(P[:, :2], P[:, 2], (rr, cc), method='nearest'), dy)
        dx = np.where(np.isnan(dx), griddata(P[:, :2], P[:, 3], (rr, cc), method='nearest'), dx)
        v, u = ndi.gaussian_filter(-dy, 5), ndi.gaussian_filter(-dx, 5)
    else:
        v = u = np.zeros(I.shape[:2], np.float32)
    wp = lambda X: np.stack([warp(X[..., k], np.array([rr + v, cc + u]), mode='edge', preserve_range=True) for k in range(3)], -1)
    Wc, Wr = wp(Dc), wp(Dw)
    # alpha against magenta from the raw (shifted, not recoloured) delivery: distance from pure magenta
    dist = np.linalg.norm(Wr - MAG, axis=-1)
    a = np.clip((dist - 60) / (200 - 60), 0, 1)
    a = np.where(magenta(Wr), 0, a)
    # colour: un-blend the magenta from the recoloured pixels (recolour magenta with the same affine for the blend term)
    Mc = np.clip(np.r_[MAG, 1] @ A, 0, 255)
    col = np.where(a[..., None] > 0.02, (Wc - (1 - a[..., None]) * Mc) / np.maximum(a[..., None], 0.02), Wc)
    col = np.clip(col, 0, 255)
    full = np.zeros(rend.shape[:2] + (4,), np.float32)
    # alpha kept beyond the hole (Codex painted the whole canvas): build_ext lays it under the kept pixels at the hole edge
    full[y0:y1, x0:x1, :3] = col; full[y0:y1, x0:x1, 3] = a * ndi.binary_dilation(H, iterations=6)
    fitted = rend.copy()
    comp = col * a[..., None] + I * 0 + (1 - a[..., None]) * MAG
    blend = I.copy(); blend[H] = comp[H]
    fitted[y0:y1, x0:x1] = blend
    rep = {'ring_before': round(ring_step(Dw, I, H, F), 1), 'ring_after': round(ring_step(Wc, I, H, F), 1),
           'shift_max': round(float(np.hypot(v, u)[H].max()), 1), 'points': int(len(P))}
    Image.fromarray(fitted.astype(np.uint8)).save(OUT / f'{cast}-{letter}-fitted.png')
    np.savez_compressed(OUT / f'{cast}-{letter}-arm.npz', rgba=full.astype(np.float32))
    return rep

if __name__ == '__main__':
    cast, letters = sys.argv[1], sys.argv[2]
    rp = OUT / 'report.json'; allrep = json.loads(rp.read_text()) if rp.exists() else {}
    for L in letters:
        r = fit(cast, L); allrep[f'{cast}-{L}'] = r; print(cast, L, r, flush=True)
    rp.write_text(json.dumps(allrep, indent=1))
