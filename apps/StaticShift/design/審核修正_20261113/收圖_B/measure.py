#!/usr/bin/env python3
"""Stage-B symbol cards: frame band per side, ground uniformity, subject box, mean luma."""
import sys, glob, json
import numpy as np
from PIL import Image
from pathlib import Path
H = Path(__file__).resolve().parents[1]
out = {}
for f in sorted(glob.glob(str(H / '生圖/B/B_[HLP]*.png'))):
    a = np.asarray(Image.open(f).convert('RGB')).astype(np.float32)
    n = a.shape[0]
    lo, hi = int(n * .08), int(n * .92)
    ring = np.concatenate([a[lo:lo+8, lo:hi].reshape(-1, 3), a[hi-8:hi, lo:hi].reshape(-1, 3),
                           a[lo:hi, lo:lo+8].reshape(-1, 3), a[lo:hi, hi-8:hi].reshape(-1, 3)])
    q = (ring // 8).astype(int)
    vals, cnt = np.unique(q[:, 0] * 10000 + q[:, 1] * 100 + q[:, 2], return_counts=True)
    m = vals[cnt.argmax()]; sel = (q[:, 0] * 10000 + q[:, 1] * 100 + q[:, 2]) == m
    ground = ring[sel].mean(0)
    dist = np.sqrt(((a - ground) ** 2).sum(-1))
    isg = dist < 28
    # band: the frame is outer ink line, band, inner ink line; the band edge is the
    # end of the 2nd dark run from the edge (dark = clearly darker than both band and field)
    luma0 = 0.299 * a[..., 0] + 0.587 * a[..., 1] + 0.114 * a[..., 2]
    def band(line):
        dark = line < 36
        runs, i, lim = 0, 0, int(n * 0.12)
        while i < lim:
            if dark[i]:
                j = i
                while j < lim and dark[j]: j += 1
                runs += 1
                if runs == 2: return j
                i = j
            else: i += 1
        return -1
    cols = range(n // 3, 2 * n // 3, 9)
    sides = {
        'top': int(np.median([band(luma0[:, c]) for c in cols])),
        'bottom': int(np.median([band(luma0[::-1, c]) for c in cols])),
        'left': int(np.median([band(luma0[r, :]) for r in cols])),
        'right': int(np.median([band(luma0[r, ::-1]) for r in cols])),
    }
    b = max(sides.values()) + int(n * 0.012)
    field = isg[b:n - b, b:n - b]
    gpx = a[b:n - b, b:n - b][field]
    subj = ~field
    ys, xs = np.where(subj)
    fh = n - 2 * b
    luma = (0.299 * a[..., 0] + 0.587 * a[..., 1] + 0.114 * a[..., 2])
    out[Path(f).stem] = {
        'size': n, 'band_px': sides, 'band_pct': round(np.mean(list(sides.values())) / n * 100, 2),
        'ground_rgb': [int(v) for v in ground], 'ground_std': round(float(gpx.std(0).mean()), 2),
        'ground_share': round(float(field.mean()), 3),
        'subject_box_pct': [round(xs.min() / fh * 100), round(ys.min() / fh * 100), round(xs.max() / fh * 100), round(ys.max() / fh * 100)],
        'subject_h_pct': round((ys.max() - ys.min()) / fh * 100), 'subject_w_pct': round((xs.max() - xs.min()) / fh * 100),
        'mean_L': round(float(luma.mean()), 1),
    }
for k, v in out.items(): print(k, json.dumps(v, ensure_ascii=False))
(H / '收圖_B/measure.json').write_text(json.dumps(out, ensure_ascii=False, indent=1))
