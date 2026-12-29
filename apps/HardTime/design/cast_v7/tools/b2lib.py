"""Batch-2 deliveries back on the master canvas (Hard Time inmates, 12-21).

Every batch-2 input is the master (or a crop of it, scaled) on magenta with the region to paint pure green; the
placement record says where each panel came from: source_xy = crop_xy0 + (canvas_xy - offset) / scale.
`back(name)` takes the accepted, hole-fitted delivery (review/accept/<name>-fitted.png, made by
batch2/tools/fit_hole.py) and returns it on the master canvas, plus the hole mask there:
  rgba  (H + top, W, 4) uint8: the delivery's figure (magenta keyed out), only inside each panel's crop
  hole  (H + top, W) bool: the green hole mapped back
`top` pads the canvas above y = 0 (the raised arms go past the master's top edge; placement crops start at y < 0).
The split scripts take hidden fills from `rgba` with Split.fill_src (only where a layer in front covers the pixel at
rest, so the assembly stays the master)."""
import json
from pathlib import Path
import numpy as np
from PIL import Image
from scipy import ndimage as ndi
from splitlib import W, H
from fills import key_magenta

B2 = Path(__file__).resolve().parents[2] / 'cast_brief' / 'inmates_1221' / 'batch2'
PLACE = json.load(open(B2 / 'placement.json'))
ACC = B2 / 'review' / 'accept'


def green(a):
    return (a[..., 1] > 200) & (a[..., 0] < 80) & (a[..., 2] < 80)


def despill(img):
    """Key the magenta background, then unmix the magenta out of the edge pixels: Codex anti-aliases its dark contour
    against magenta, and those purple pixels key as opaque (first merge 12-21: a purple fringe along every edge the
    delivery drew against the background). Near the background a pixel P = a*F + (1-a)*magenta, and no figure colour
    here has blue above green (khaki, skin, steel, cream: B <= G + 4), so 1 - a >= (B - G - 4) / 255."""
    f = img.astype(np.float32)
    key = key_magenta(f)
    near = ndi.binary_dilation(key < 0.5, iterations=5) & (key > 0)
    spill = np.clip((f[..., 2] - f[..., 1] - 4) / 255, 0, 0.95) * near
    a = np.minimum(key, 1 - spill)
    mag = np.array([255, 0, 255], np.float32)
    k = 1 - a
    F = np.where(a[..., None] > 0.02, (f - k[..., None] * mag) / np.maximum(a[..., None], 0.02), f)
    F = np.where(near[..., None], np.clip(F, 0, 255), f)
    return F.round().astype(np.uint8), (a * 255).round().astype(np.uint8)


def back(name, top=0, src=None):
    """name: '<item>-<cand>' (fitted delivery) ; src overrides the image file."""
    item = name.rsplit('-', 1)[0]
    rec = PLACE[f'{item}-input.png']
    inp = np.asarray(Image.open(B2 / 'inputs' / f'{item}-input.png').convert('RGB'))
    img = np.asarray(Image.open(src or (ACC / f'{name}-fitted.png')).convert('RGB'))
    if img.shape != inp.shape:
        img = np.asarray(Image.fromarray(img).resize((inp.shape[1], inp.shape[0]), Image.LANCZOS))
    img, alpha = despill(img)
    hole_c = green(inp)
    out = np.zeros((H + top, W, 4), np.uint8)
    hole = np.zeros((H + top, W), bool)
    for p in rec['panels']:
        x0, y0, x1, y1 = p['crop']
        ox, oy = p['offset']
        sw, sh = p['size']
        cw, ch = x1 - x0, y1 - y0
        rgba = np.dstack([img[oy:oy + sh, ox:ox + sw], alpha[oy:oy + sh, ox:ox + sw]])
        # premultiply before resampling so magenta never bleeds into the edge
        pm = rgba.astype(np.float32)
        pm[..., :3] *= pm[..., 3:4] / 255
        r = np.stack([np.asarray(Image.fromarray(pm[..., k]).resize((cw, ch), Image.LANCZOS)) for k in range(4)], -1)
        a = np.clip(r[..., 3], 0, 255)
        rgb = np.where(a[..., None] > 0, r[..., :3] * 255 / np.maximum(a[..., None], 1e-3), 0)
        hm = np.asarray(Image.fromarray(hole_c[oy:oy + sh, ox:ox + sw].astype(np.uint8) * 255).resize((cw, ch), Image.BILINEAR)) > 127
        # paste, clipped to the (padded) master canvas
        ty0, tx0 = y0 + top, x0
        sy0, sx0 = max(0, -ty0), max(0, -tx0)
        ty0c, tx0c = max(0, ty0), max(0, tx0)
        ty1c, tx1c = min(H + top, ty0 + ch), min(W, tx0 + cw)
        if ty1c <= ty0c or tx1c <= tx0c:
            continue
        sl = (slice(ty0c, ty1c), slice(tx0c, tx1c))
        ss = (slice(sy0, sy0 + ty1c - ty0c), slice(sx0, sx0 + tx1c - tx0c))
        out[sl][..., :3] = np.clip(rgb[ss], 0, 255).round().astype(np.uint8)
        out[sl][..., 3] = np.clip(a[ss], 0, 255).round().astype(np.uint8)
        hole[sl] |= hm[ss]
    return out, hole


def nearest_part(owner, idx, names, zone):
    """Split a zone between the given layers: each pixel goes to the layer whose own (visible) pixels are nearest."""
    ids = np.array([idx[n] for n in names])
    mine = np.isin(owner, ids)
    _, (iy, ix) = ndi.distance_transform_edt(~mine, return_indices=True)
    near = owner[iy, ix]
    return {n: zone & (near == idx[n]) for n in names}


B4 = B2.parent / 'batch4'


def back_frame(name, rec, corners, raw=False):
    """Batch-4 deliveries painted on a POSED frame (order4b / order4c, 12-22) back on one layer's canvas.
    rec: crop + scale of the order (frame px = crop_xy0 + canvas_xy / scale); corners: that layer's slot corners in the frame.
    raw: the delivery itself instead of its hole-fitted version.
    Returns rgba (H, W, 4) of the hole-fitted delivery and the hole mask, both sampled at the layer's pixel centres."""
    item = name.rsplit('-', 1)[0]
    inp = np.asarray(Image.open(B4 / 'inputs' / f'{item}-input.png').convert('RGB'))
    img, al = despill(np.asarray(Image.open(B4 / 'delivery' / f'{name}.png' if raw else B4 / 'review/accept' / f'{name}-fitted.png').convert('RGB')))
    sc = rec['scale']; x0, y0 = rec['crop'][:2]
    pm = np.dstack([img.astype(np.float32) * (al[..., None] / 255.0), al.astype(np.float32)])
    pm = np.stack([ndi.gaussian_filter(pm[..., k], sc * 0.42) for k in range(4)], -1)
    UL, UR, BL = (np.array(corners[i:i + 2], float) for i in (0, 2, 4))
    M = np.stack([(UR - UL) / W, (BL - UL) / H], 1)
    Y, X = np.mgrid[0:H, 0:W]
    fx = M[0, 0] * (X + .5) + M[0, 1] * (Y + .5) + UL[0]; fy = M[1, 0] * (X + .5) + M[1, 1] * (Y + .5) + UL[1]
    cx, cy = (fx - x0) * sc - .5, (fy - y0) * sc - .5
    inside = (cx > 1) & (cy > 1) & (cx < inp.shape[1] - 2) & (cy < inp.shape[0] - 2)
    out = np.zeros((H, W, 4), np.float32); pts = np.stack([cy[inside], cx[inside]])
    for k in range(4):
        out[..., k][inside] = ndi.map_coordinates(pm[..., k], pts, order=1)
    a = out[..., 3]
    rgb = np.where(a[..., None] > 1, out[..., :3] * 255 / np.maximum(a[..., None], 1), 0)
    hole = np.zeros((H, W), bool); hole[inside] = ndi.map_coordinates(green(inp).astype(np.float32), pts, order=1) > 0.5
    return np.dstack([np.clip(rgb, 0, 255), np.clip(a, 0, 255)]).round().astype(np.uint8), hole
