"""Paint bake_golfer_frames.mjs's triangles into one sprite sheet per clip.

    python -I design/frames/render_golfer_frames.py <bakeDir> <outDir> [scale] [clip ...]

Each frame is rasterised at 2x the shipped scale (premultiplied alpha, bilinear
texel; the atlas is ~1 texel per skeleton unit, so 2 x 0.6 still oversamples)
and reduced with Lanczos. All frames of a clip share one box (the union of the
clip's vertices) so a frame's offset is the clip's offset. Writes
<outDir>/<clip>.webp (frames in a grid, row-major) and returns the box and
grid in <outDir>/<clip>.meta.json; build_golfer_manifest.py joins them.
"""
import json
import math
import sys
from pathlib import Path

import numpy as np
from PIL import Image

bake, out = Path(sys.argv[1]), Path(sys.argv[2])
SCALE = float(sys.argv[3]) if len(sys.argv) > 3 else 0.6
only = set(sys.argv[4:])
SS = 2
QUALITY = int(__import__('os').environ.get('QUALITY', 85))  # 72 shimmered (2026-12-05)
PAD = 4  # skeleton units round the union box
out.mkdir(parents=True, exist_ok=True)
index = json.loads((bake / 'index.json').read_text(encoding='utf-8'))
page = np.asarray(Image.open(index['page']).convert('RGBA'), np.float32) / 255
page[..., :3] *= page[..., 3:4]  # premultiply
PH, PW = page.shape[:2]


def raster(canvas, P, UV, alpha):
    x0, y0 = np.floor(P.min(0)).astype(int)
    x1, y1 = np.ceil(P.max(0)).astype(int)
    x0, y0 = max(x0, 0), max(y0, 0)
    x1, y1 = min(x1, canvas.shape[1] - 1), min(y1, canvas.shape[0] - 1)
    if x1 < x0 or y1 < y0:
        return
    (ax, ay), (bx, by), (cx, cy) = P
    det = (by - cy) * (ax - cx) + (cx - bx) * (ay - cy)
    if abs(det) < 1e-9:
        return
    ys, xs = np.mgrid[y0:y1 + 1, x0:x1 + 1]
    px, py = xs + 0.5, ys + 0.5
    l1 = ((by - cy) * (px - cx) + (cx - bx) * (py - cy)) / det
    l2 = ((cy - ay) * (px - cx) + (ax - cx) * (py - cy)) / det
    l3 = 1 - l1 - l2
    m = (l1 >= -1e-6) & (l2 >= -1e-6) & (l3 >= -1e-6)
    if not m.any():
        return
    u = l1 * UV[0, 0] + l2 * UV[1, 0] + l3 * UV[2, 0]
    v = l1 * UV[0, 1] + l2 * UV[1, 1] + l3 * UV[2, 1]
    # bilinear, like the Spine runtime's linear filter. Nearest texel (until
    # 2026-12-05) picked a different texel as a part moved by a fraction of a
    # pixel, so fine detail (the plaid, the halftone) shimmered from frame to
    # frame: the golfer seemed to flicker.
    fx = u * PW - 0.5
    fy = v * PH - 0.5
    x0f = np.floor(fx)
    y0f = np.floor(fy)
    ax_ = (fx - x0f)[..., None]
    ay_ = (fy - y0f)[..., None]
    xa = np.clip(x0f.astype(int), 0, PW - 1)
    xb = np.clip(x0f.astype(int) + 1, 0, PW - 1)
    ya = np.clip(y0f.astype(int), 0, PH - 1)
    yb = np.clip(y0f.astype(int) + 1, 0, PH - 1)
    texel = ((page[ya, xa] * (1 - ax_) + page[ya, xb] * ax_) * (1 - ay_)
             + (page[yb, xa] * (1 - ax_) + page[yb, xb] * ax_) * ay_)
    texel = texel * (alpha * m)[..., None]
    reg = canvas[y0:y1 + 1, x0:x1 + 1]
    reg *= 1 - texel[..., 3:4]
    reg += texel


for clip in index['clips']:
    if only and clip not in only:
        continue
    d = json.loads((bake / f'{clip}.json').read_text(encoding='utf-8'))
    allxy = np.concatenate([np.array(dr['xy']).reshape(-1, 2) for f in d['frames'] for dr in f['draws']])
    X0, Y0 = allxy.min(0) - PAD
    X1, Y1 = allxy.max(0) + PAD
    # cells padded to whole 16 px blocks: the encoder then cuts every frame
    # at the same places, so a frame that barely moved gets the same
    # compression noise as the last one instead of a fresh pattern (with
    # cells at odd offsets the noise changed every frame and shimmered)
    W, H = math.ceil((X1 - X0) * SCALE / 16) * 16, math.ceil((Y1 - Y0) * SCALE / 16) * 16
    n = len(d['frames'])
    cols = max(1, min(n, int(4096 // W)))
    rows = math.ceil(n / cols)
    sheet = Image.new('RGBA', (cols * W, rows * H), (0, 0, 0, 0))
    s = SCALE * SS
    for i, f in enumerate(d['frames']):
        cv = np.zeros((H * SS, W * SS, 4), np.float32)
        for dr in f['draws']:
            xy = np.array(dr['xy']).reshape(-1, 2)
            # skeleton y is up; image y is down
            P = np.stack([(xy[:, 0] - X0) * s, (Y1 - xy[:, 1]) * s], 1)
            UV = np.array(dr['uv']).reshape(-1, 2)
            for t in np.array(dr['tri']).reshape(-1, 3):
                raster(cv, P[t], UV[t], dr['a'])
        # reduce premultiplied, then straighten
        big = Image.fromarray((cv * 255).clip(0, 255).astype(np.uint8), 'RGBA')
        small = np.asarray(big.resize((W, H), Image.LANCZOS), np.float32)
        a = small[..., 3:4]
        rgb = np.where(a > 0, small[..., :3] * 255 / np.maximum(a, 1), 0)
        frame = np.concatenate([rgb, a], 2).clip(0, 255).astype(np.uint8)
        sheet.paste(Image.fromarray(frame, 'RGBA'), ((i % cols) * W, (i // cols) * H))
    sheet.save(out / f'{clip}.webp', 'WEBP', quality=QUALITY, method=6, alpha_quality=80)
    meta = {'clip': clip, 'x': float(X0), 'y': float(-Y1), 'w': W, 'h': H, 'cols': cols, 'n': n, 'scale': SCALE}
    (out / f'{clip}.meta.json').write_text(json.dumps(meta), encoding='utf-8')
    print(clip, n, f'{W}x{H}', f'{(out / f"{clip}.webp").stat().st_size // 1024}KB', flush=True)
