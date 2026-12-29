"""Intake check for the Hard Time inmates batch-2 delivery (copied from Delft Tulips 2026-11-25 tools/accept.py, 12-21).

  /Applications/anaconda3/bin/python3 -I tools/accept.py [name ...]     # default: every delivery/*.png

For each delivery/<item>-<x>.png against inputs/<item>-input.png:
- hole = the pure-green area of the input.
- shift: masked phase correlation on the figure outside the hole (Codex redraws the whole canvas;
  we only take the hole, so the hole content must sit where the input expects it).
- drift: share of figure pixels outside the hole whose colour moved > 48 (after the shift).
- green: green-like pixels left in the hole; magenta: hole share painted back to background.
- seam: mean colour step between delivered hole content and the input on the 3-px ring around the hole.
Writes review/accept/<name>.png (input | delivery | merged, native size; eyes x3) and review/accept/report.json.
The merged image is the input with only the hole taken from the delivery (what the split will use).
"""
import sys, json
from pathlib import Path
import numpy as np
from PIL import Image
from scipy import ndimage as ndi
from skimage.registration import phase_cross_correlation

HERE = Path(__file__).resolve().parents[1]
DL, INP, OUT = HERE / 'delivery', HERE / 'inputs', HERE / 'review' / 'accept'
OUT.mkdir(parents=True, exist_ok=True)


def rgb(p):
    return np.asarray(Image.open(p).convert('RGB')).astype(np.float32)


def green_mask(a):
    return (a[..., 1] > 200) & (a[..., 0] < 80) & (a[..., 2] < 80)


def magenta_mask(a):
    return (a[..., 0] > 200) & (a[..., 2] > 200) & (a[..., 1] < 80)


def greenish(a):
    return (a[..., 1] > 170) & (a[..., 1] - a[..., 0] > 90) & (a[..., 1] - a[..., 2] > 90)


def skin(a):
    r, g, b = a[..., 0], a[..., 1], a[..., 2]
    return (r > 195) & (g > 140) & (g < 215) & (b > 90) & (b < 180) & (r - b > 55) & (r - g > 20)


def lum(a):
    return 0.299 * a[..., 0] + 0.587 * a[..., 1] + 0.114 * a[..., 2]


def check(name):
    item = name.rsplit('-', 1)[0]
    inp, dl = rgb(INP / f'{item}-input.png'), rgb(DL / f'{name}.png')
    if dl.shape != inp.shape:   # Codex sometimes returns another size: scale back to the input canvas first
        dl = np.asarray(Image.fromarray(dl.astype(np.uint8)).resize((inp.shape[1], inp.shape[0]), Image.LANCZOS)).astype(np.float32)
    hole = green_mask(inp)
    holeD = ndi.binary_dilation(hole, iterations=1)
    fig = ~magenta_mask(inp) & ~ndi.binary_dilation(hole, iterations=6)
    m = fig.astype(float)
    r = phase_cross_correlation(lum(inp), lum(dl), reference_mask=m, moving_mask=m)
    shift = r[0] if isinstance(r, tuple) else r   # masked mode returns the shift alone in skimage 0.19
    dy, dx = [int(round(float(s))) for s in shift]
    dls = np.roll(dl, (dy, dx), axis=(0, 1))   # delivery moved onto the input grid
    diff = np.abs(dls - inp).max(-1)
    drift = float((diff[fig] > 48).mean())
    g = greenish(dls) & ndi.binary_dilation(hole, iterations=2)
    mag = float(magenta_mask(dls)[hole].mean())
    ring = ndi.binary_dilation(hole, iterations=4) & ~ndi.binary_dilation(hole, iterations=1) & ~magenta_mask(inp)
    seam = float(np.abs(dls - inp).mean(-1)[ring].mean()) if ring.any() else 0.0
    # per hole: skin pixels painted inside it (a body-noarms hole must not get a hand / wrist stub)
    hl, nh = ndi.label(hole)
    holes = []
    for i in range(1, nh + 1):
        h = hl == i
        if h.sum() < 300:
            continue
        hy, hx = np.where(h)
        holes.append({'bbox': [int(hx.min()), int(hy.min()), int(hx.max()), int(hy.max())], 'px': int(h.sum()),
                      'skin_px': int((skin(dls) & h).sum()), 'magenta': round(float(magenta_mask(dls)[h].mean()), 3)})
    merged = inp.copy()
    merged[holeD] = dls[holeD]
    # crop around the hole
    ys, xs = np.where(hole)
    pad = 40
    y0, y1 = max(0, ys.min() - pad), min(inp.shape[0], ys.max() + pad)
    x0, x1 = max(0, xs.min() - pad), min(inp.shape[1], xs.max() + pad)
    # eye holes: two small blobs -> crop each blob's union, upscale
    tiles = [inp[y0:y1, x0:x1], dls[y0:y1, x0:x1], merged[y0:y1, x0:x1]]
    k = 3 if (y1 - y0) * (x1 - x0) < 200 * 200 else 1
    ims = [Image.fromarray(np.clip(t, 0, 255).astype(np.uint8)) for t in tiles]
    if k > 1:
        ims = [im.resize((im.width * k, im.height * k), Image.NEAREST) for im in ims]
    W = sum(im.width for im in ims) + 20 * (len(ims) - 1)
    sheet = Image.new('RGB', (W, ims[0].height), (40, 40, 40))
    x = 0
    for im in ims:
        sheet.paste(im, (x, 0)); x += im.width + 20
    sheet.save(OUT / f'{name}.png')
    Image.fromarray(np.clip(merged, 0, 255).astype(np.uint8)).save(OUT / f'{name}-merged.png')
    return {'shift_xy': [dx, dy], 'drift': round(drift, 4), 'green_px': int(g.sum()),
            'hole_px': int(hole.sum()), 'hole_magenta': round(mag, 3), 'seam': round(seam, 1), 'holes': holes,
            'crop': [int(x0), int(y0), int(x1), int(y1)]}


names = sys.argv[1:] or sorted(p.stem for p in DL.glob('*-[a-z].png'))
rp = OUT / 'report.json'
rep = json.loads(rp.read_text()) if rp.exists() else {}
for n in names:
    rep[n] = check(n)
    print(n, rep[n])
rp.write_text(json.dumps(rep, indent=1))
