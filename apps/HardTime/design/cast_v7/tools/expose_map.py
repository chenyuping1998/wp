#!/usr/bin/env python3
"""Which HIDDEN paint of each layer ever shows, over every frame of every clip (Hard Time cast v7, 12-21).

A layer's hidden pixels are the ones the master does not show on it (owner.npy): fills under the parts in front.
In the rough split they are placeholders, so every hidden pixel that becomes visible in any frame is something the
underpaint batch must paint for real -- this is that list. Per frame, each layer's hidden mask is warped to the
screen with its slot's affine, the layers drawn after it are unioned as cover, the uncovered part is warped back to
the layer and accumulated. Works in half resolution.
  python3 tools/expose_map.py <who> [--frames qa/rough1/frames.json] [--step 2] [--out qa/rough1/expose]
writes <out>/<layer>.png (layer art, exposed hidden paint in red, never-shown hidden paint in blue, HOLES in yellow)
and report.json.
HOLES (advisor 12-21): a layer with no paint at all under a part in front (the jacket where the digger's hand and
spoon are) shows background when that part moves, and the hidden-paint count cannot see it. Per layer the hole
candidates are pixels inside its own outline (filled holes + a 15 px closing) that it does not paint; a candidate
that shows background (no layer covers it) in a frame is a hole. Exposed / hole clusters under --min px (full res)
are resampling noise at part edges and are dropped."""
import sys, json, argparse
from pathlib import Path
import numpy as np
from PIL import Image
from scipy import ndimage as ndi

ap = argparse.ArgumentParser(); ap.add_argument('who')
ap.add_argument('--frames', default='qa/rough1/frames.json'); ap.add_argument('--step', type=int, default=2)
ap.add_argument('--out', default='qa/rough1/expose'); ap.add_argument('--spine', default='spine')
ap.add_argument('--min', type=int, default=40)
a = ap.parse_args()
W = Path(__file__).resolve().parent.parent / a.who
owner = np.load(W / 'owner.npy'); names = json.load(open(W / 'owner_names.json'))
fr = json.load(open(W / a.frames))
S = 0.5
CW, CH = 1024, 1536
# screen raster: canvas -400..1424 x -300..1636 at half scale
SX0, SY0, SW, SH = -400, -300, 1824, 1936
sw, sh = int(SW * S), int(SH * S)
lw, lh = int(CW * S), int(CH * S)
layers = {}
for f in (W / a.spine / 'images').glob('*.png'):
    n = f.stem
    L = np.array(Image.open(f).convert('RGBA').resize((lw, lh), Image.BILINEAR))
    al = L[..., 3] > 128
    own = np.array(Image.fromarray(((owner == names.index(n)) * 255).astype(np.uint8)).resize((lw, lh), Image.NEAREST)) > 0 \
        if n in names else np.zeros((lh, lw), bool)
    cand = (ndi.binary_fill_holes(al) | ndi.binary_closing(al, iterations=8)) & ~al
    layers[n] = dict(alpha=al, hidden=al & ~own, holes=cand, art=f)
acc = {n: np.zeros((lh, lw), np.int32) for n in layers}
hacc = {n: np.zeros((lh, lw), np.int32) for n in layers}
first = {n: None for n in layers}


def affine(c):
    """layer px (half) -> screen px (half): 2x3"""
    UL = np.array(c[0:2]); UR = np.array(c[2:4]); BL = np.array(c[4:6])
    M = np.stack([(UR - UL) / CW, (BL - UL) / CH], 1)       # canvas layer px -> canvas screen px
    t = UL - np.array([SX0, SY0])
    return M, t


def warp(mask, M, t, out_wh):
    """mask in layer half-px -> screen half-px (forward map via PIL inverse affine)."""
    Mi = np.linalg.inv(M); off = -Mi @ (t * S)
    im = Image.fromarray(mask.astype(np.uint8) * 255).transform(out_wh, Image.AFFINE,
                                                                  (Mi[0, 0], Mi[0, 1], off[0], Mi[1, 0], Mi[1, 1], off[1]), resample=Image.NEAREST)
    return np.asarray(im) > 0


def unwarp(mask, M, t):
    """screen half-px -> layer half-px."""
    # layer->screen: s = M l + t*S  (l, s in half px since M is scale-free)
    im = Image.fromarray(mask.astype(np.uint8) * 255).transform((lw, lh), Image.AFFINE,
                                                                  (M[0, 0], M[0, 1], t[0] * S, M[1, 0], M[1, 1], t[1] * S), resample=Image.NEAREST)
    return np.asarray(im) > 0


nfr = 0
for clip, lst in fr['clips'].items():
    for k in range(0, len(lst), a.step):
        slots = [(n, c) for n, c in lst[k]['slots'] if n in layers]
        nfr += 1
        cover = np.zeros((sh, sw), bool)
        # walk front to back: cover grows
        for n, c in reversed(slots):
            M, t = affine(c)
            hid = warp(layers[n]['hidden'], M, t, (sw, sh))
            vis = hid & ~cover
            if vis.any():
                back = unwarp(vis, M, t) & layers[n]['hidden']
                if back.any():
                    acc[n] += back
                    if first[n] is None:
                        first[n] = f'{clip}@{lst[k]["t"]:.2f}'
            cover |= warp(layers[n]['alpha'], M, t, (sw, sh))
        # holes: candidates of every layer that nothing covers in this frame
        for n, c in slots:
            if not layers[n]['holes'].any():
                continue
            M, t = affine(c)
            hv = warp(layers[n]['holes'], M, t, (sw, sh)) & ~cover
            if hv.any():
                hacc[n] += unwarp(hv, M, t) & layers[n]['holes']
out = W / a.out; out.mkdir(parents=True, exist_ok=True)
rep = {'frames': nfr, 'step': a.step, 'layers': {}}
for n, L in layers.items():
    def keep_big(m):
        lab, k = ndi.label(m, structure=np.ones((3, 3)))
        if k == 0:
            return m
        sz = ndi.sum(np.ones_like(lab), lab, range(1, k + 1)) / S / S
        return np.isin(lab, 1 + np.nonzero(sz >= a.min)[0])
    ex = keep_big(acc[n] > 0)
    ho = keep_big(hacc[n] > 0)
    art = np.array(Image.open(L['art']).convert('RGBA').resize((lw, lh), Image.BILINEAR)).astype(np.float32)
    bg = np.full((lh, lw, 3), 60, np.float32); al = art[..., 3:4] / 255
    img = art[..., :3] * al + bg * (1 - al)
    img[L['hidden'] & ~ex] = img[L['hidden'] & ~ex] * 0.4 + np.array([40, 90, 255]) * 0.6
    img[ex] = img[ex] * 0.3 + np.array([255, 30, 30]) * 0.7
    img[ho] = np.array([255, 230, 0])
    Image.fromarray(img.clip(0, 255).astype(np.uint8)).save(out / f'{n}.png')
    rep['layers'][n] = {'hidden_px': int(L['hidden'].sum() / S / S), 'exposed_px': int(ex.sum() / S / S), 'hole_px': int(ho.sum() / S / S), 'first': first[n],
                        'max_frames': int(acc[n].max())}
(out / 'report.json').write_text(json.dumps(rep, indent=1))
_m = {}
for n in layers:   # half-res masks for follow-up checks (exposed paint vs what the split painted for real)
    _m[f'{n}_ex'] = keep_big(acc[n] > 0); _m[f'{n}_ho'] = keep_big(hacc[n] > 0)
np.savez_compressed(out / 'masks.npz', **_m)
for n, r in sorted(rep['layers'].items(), key=lambda x: -x[1]['exposed_px']):
    print(f"{n:18s} hidden {r['hidden_px']:7d}  exposed {r['exposed_px']:7d}  holes {r['hole_px']:7d}")
