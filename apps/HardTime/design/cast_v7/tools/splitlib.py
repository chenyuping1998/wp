"""Shared helpers for the cast split (Tunnel Teller 2026-11-28 → Starboard 12-04 → Fishnet Fatale 12-13)."""
from pathlib import Path
import json
import numpy as np
from PIL import Image, ImageDraw
from scipy import ndimage as ndi

ROOT = Path(__file__).resolve().parents[1]
W, H = 1024, 1536


def load(p):
    return np.array(Image.open(p).convert('RGBA'))


def save(arr, p):
    Path(p).parent.mkdir(parents=True, exist_ok=True)
    Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8), 'RGBA').save(p)


def poly(points, size=(W, H)):
    im = Image.new('L', size, 0)
    ImageDraw.Draw(im).polygon([tuple(map(float, p)) for p in points], fill=255)
    return np.array(im) > 0


def polys(lst):
    m = np.zeros((H, W), bool)
    for p in lst:
        m |= poly(p)
    return m


def ink_mask(rgb, thr=70):
    """Carbon-black ink (#1c1a18) and very dark strokes."""
    r, g, b = rgb[..., 0].astype(int), rgb[..., 1].astype(int), rgb[..., 2].astype(int)
    return (np.maximum(np.maximum(r, g), b) < thr)


def nearest_fill(rgba, region, source):
    """Paint region with the colour of the nearest source pixel (alpha 255)."""
    out = rgba.copy()
    if not source.any() or not region.any():
        return out
    _, (iy, ix) = ndi.distance_transform_edt(~source, return_indices=True)
    out[region, :3] = rgba[iy[region], ix[region], :3]
    out[region, 3] = 255
    return out


def composite(layers, order):
    """Straight-alpha 'over' in order (back to front) at rest."""
    acc = np.zeros((H, W, 4), np.float32)
    for n in order:
        if n not in layers:
            continue
        L = layers[n].astype(np.float32) / 255
        a = L[..., 3:4]
        acc[..., :3] = L[..., :3] * a + acc[..., :3] * (1 - a)
        acc[..., 3:4] = a + acc[..., 3:4] * (1 - a)
    out = acc.copy()
    nz = acc[..., 3] > 1e-6
    out[nz, :3] = acc[nz, :3] / acc[nz, 3:4]
    out[~nz] = 0
    return (np.clip(out, 0, 1) * 255).round().astype(np.uint8)


def biggest(mask):
    lab, n = ndi.label(mask, structure=np.ones((3, 3)))
    if n <= 1:
        return mask
    sizes = ndi.sum(mask, lab, range(1, n + 1))
    return lab == (1 + int(np.argmax(sizes)))


def outlined(M, poly_mask, ink_reach=7, frac=0.85, ink_thr=70):
    """Pixels of a part bounded by its own ink outline inside a rough polygon: every non-ink connected piece that lies
    mostly (>= frac) inside the polygon, plus the ink inside the polygon within ink_reach px of those pieces."""
    A = M[..., 3] > 0
    ink = ink_mask(M[..., :3], ink_thr) & A
    free = A & ~ink
    lab, n = ndi.label(free, structure=np.ones((3, 3)))
    if n == 0:
        return np.zeros_like(poly_mask)
    tot = np.bincount(lab.ravel(), minlength=n + 1)
    inside = np.bincount(lab.ravel(), weights=poly_mask.ravel().astype(float), minlength=n + 1)
    keep = (inside / np.maximum(tot, 1)) >= frac
    keep[0] = False
    reg = keep[lab]
    near = ndi.distance_transform_edt(~reg) <= ink_reach
    out = reg | (ink & poly_mask & near)
    return out & poly_mask | reg
