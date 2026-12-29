#!/usr/bin/env python3
"""Key an INKED cast master off its magenta ground (Hard Time 12-21).
  /Applications/anaconda3/bin/python3 -I tools/key_ink.py <raw png> <who>   -> <who>/approved/full.png, key_report.json

clean_master.py (Tan Lines) is for painted art without a contour: it recolours every edge pixel from paint 3 px
inside, which on Hard Time's carbon-ink outline replaced the outer half of the line with skin (the digger's cheek
under the lens turned into a red-brown band), and its strand opening removed the far lens rim (87 px). Here:
  1. solid = not magenta-tinted (min(R,B) - G < 20): ink, skin, cloth, metal -- ink keeps its own colour;
  2. every other pixel is a mix of the nearest solid colour F and the ground K: alpha is the projection of
     (C - K) on (F - K), its colour F -- so the outer edge of the outline is the outline's own ink;
  3. only the figure's main piece (and pieces of 400 px or more) stays; nothing is opened, so thin wire survives;
  4. solid pixels with a magenta cast (R and B both 8 above G) within 4 px of the outside: dark ones are the outline
     with a cast and take the nearest clean ink; light ones (reflected magenta in paint) take paint from further in."""
import sys, json
from pathlib import Path
import numpy as np
from PIL import Image
from scipy import ndimage as ndi

raw, who = sys.argv[1], sys.argv[2]
out = Path(__file__).resolve().parents[1] / who / 'approved'
C = np.asarray(Image.open(raw).convert('RGB')).astype(np.float32)
r, g, b = C[..., 0], C[..., 1], C[..., 2]
corners = np.concatenate([C[:8, :8].reshape(-1, 3), C[:8, -8:].reshape(-1, 3), C[-8:, :8].reshape(-1, 3), C[-8:, -8:].reshape(-1, 3)])
K = np.median(corners, axis=0)
m = np.minimum(r, b) - g
solid = m < 20
ground = (np.abs(C - K).max(-1) < 24)
_, (iy, ix) = ndi.distance_transform_edt(~solid, return_indices=True)
F = C[iy, ix]
FK = F - K
alpha = np.where(solid, 1.0, np.clip(((C - K) * FK).sum(-1) / np.maximum((FK * FK).sum(-1), 1.0), 0, 1))
alpha[ground] = 0.0
alpha[alpha < 0.04] = 0.0
# 3. keep the figure
lab, n = ndi.label(alpha > 0, structure=np.ones((3, 3)))
sz = ndi.sum(np.ones_like(alpha), lab, range(1, n + 1))
keep = np.isin(lab, 1 + np.nonzero(sz >= 400)[0])
alpha = np.where(keep, alpha, 0.0)
rgb = np.where(solid[..., None], C, F)
# 4. reflected magenta in solid paint at the very edge
dout = ndi.distance_transform_edt(alpha > 0)
tint = solid & keep & (dout <= 4) & (b - g > 8) & (r - g > 8)
lum = C @ np.array([0.299, 0.587, 0.114], np.float32)
# dark tinted pixels are the outline itself with a magenta cast (raw 12,2,12; the far lens rim 41,9,21): they take
# the nearest clean INK (first pass replaced them with skin from further in -> bright specks along the contour)
cink = solid & keep & ~tint & (lum < 70)
dark_t = tint & (lum < 90)
if dark_t.any():
    _, (ky, kx) = ndi.distance_transform_edt(~cink, return_indices=True)
    rgb[dark_t] = C[ky[dark_t], kx[dark_t]]
light_t = tint & ~dark_t
clean = solid & keep & ~tint & (dout > 4)
if light_t.any():
    _, (ty, tx) = ndi.distance_transform_edt(~clean, return_indices=True)
    rgb[light_t] = C[ty[light_t], tx[light_t]]
# the edge pixels' colour F was taken before this fix: an edge pixel whose F was a tinted dark pixel takes that
# pixel's new colour
mixed = ~solid & keep & (alpha > 0)
rgb[mixed] = rgb[iy[mixed], ix[mixed]]
rgba = np.dstack([np.clip(rgb, 0, 255), alpha * 255]).round().astype(np.uint8)
out.mkdir(parents=True, exist_ok=True)
Image.fromarray(rgba).save(out / 'full.png')
rep = {'raw': str(raw), 'ground': K.round().tolist(), 'pieces_kept': int((sz >= 400).sum()), 'pieces_dropped': int((sz < 400).sum()),
       'px_dropped': int(((lab > 0) & ~keep).sum()), 'edge_px': int(((alpha > 0) & (alpha < 1)).sum()), 'tint_px': int(tint.sum()), 'tint_dark_to_ink': int(dark_t.sum()),
       'opaque_px': int((alpha > 0).sum())}
(out / 'key_report.json').write_text(json.dumps(rep, indent=1))
(out / 'clean_report.json').unlink(missing_ok=True)
print(rep)
