#!/usr/bin/env python3
"""Every frame of the shipping clips, rendered from the rig: (1) outer contour without ink (check_outline_ink's rule), (2) loose
islands, (3) pinholes / slits of background inside the figure that the rest picture does not have.
  /Applications/anaconda3/bin/python3 -I tools/frame_check.py <who> <frames.json> clip[,clip] [--step 1] [--scale .75]"""
import sys, json, argparse
from pathlib import Path
import numpy as np
from scipy import ndimage as ndi
sys.path.insert(0, str(Path(__file__).resolve().parent)); import render
ap = argparse.ArgumentParser(); ap.add_argument('who'); ap.add_argument('frames'); ap.add_argument('clips'); ap.add_argument('--step', type=int, default=1); ap.add_argument('--scale', type=float, default=.75)
ap.add_argument('--hole', type=int, default=200, help='alpha below this inside the figure is a hole; 241 also finds half-transparent spots (a layer fading out)'); ap.add_argument('--box', default='0,-340,1300,1536')
a = ap.parse_args(); R = Path(__file__).resolve().parents[1]; F = json.load(open(a.frames))['clips']; s = a.scale; bad = 0; BX = tuple(map(int, a.box.split(',')))
r_ = max(2, round(5 * s)); g = np.ogrid[-r_:r_ + 1, -r_:r_ + 1]; disk = g[0] ** 2 + g[1] ** 2 <= r_ * r_
for c in a.clips.split(','):
    for k in range(0, len(F[c]), a.step):
        im = np.asarray(render.render_frame(R / a.who / 'spine/images', F[c][k]['slots'], s, BX)).astype(np.float32); al = im[..., 3]
        lum = im[..., :3] @ np.array([.299, .587, .114], np.float32); solid = al > 160; clear = al < 40
        bg, _ = ndi.label(clear); outside = bg == bg[0, 0]
        edge = solid & ndi.binary_dilation(clear, iterations=2); no = edge & ~ndi.binary_dilation(solid & (lum < 90), structure=disk)
        lab, n = ndi.label(no, structure=np.ones((3, 3))); out = []
        for i, o in enumerate(ndi.find_objects(lab)):
            q = int((lab[o] == i + 1).sum())
            if q >= 9 * s: out.append(('no-ink', round(o[1].start / s) + BX[0], round(o[0].start / s) + BX[1], q))
        lb, n = ndi.label(al >= 40, structure=np.ones((3, 3)))
        if n > 1:
            z = np.bincount(lb.ravel())[1:]; m = z.argmax()
            for i, o in enumerate(ndi.find_objects(lb)):
                if i != m: out.append(('island', round(o[1].start / s) + BX[0], round(o[0].start / s) + BX[1], int(z[i])))
        hl, n = ndi.label((al < a.hole) & ~ndi.binary_dilation(outside, iterations=2))
        for i, o in enumerate(ndi.find_objects(hl)):
            q = int((hl[o] == i + 1).sum())
            if 2 <= q < 400: out.append(('hole', round(o[1].start / s) + BX[0], round(o[0].start / s) + BX[1], q))
        if out: bad += 1; print(c, k, out)
print('frames with findings:', bad)
