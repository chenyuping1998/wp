#!/usr/bin/env python3
"""Hidden contours set back by the rig's real motion (Starboard Sweetheart cast, 12-05).

A part painted on under the part in front of it (a thigh's top under the trousers' seat, a neck under the beard,
a sock under the trouser hem) was filled right out to the FRONT part's outer contour. In idle the two parts shift
against each other by 1.5-8 px, and that fill then showed outside the figure as a light, un-inked sliver (captain's
right hip 0.48-0.96 s, host's jaw 1.44-1.92 s, host's ankles).

inset_hidden(...) works only on pixels layer n holds UNDER the cover (owner == cover, never n's own pixels) near the
figure's outer air:
  - shift(p): the largest move of p toward the outside, against the cover, over every idle frame
    (motion_reach.shifts, projected on the outward normal of the master's silhouette);
  - inset(p) = min(shift(p) + 1, distance to n's own visible pixels / taper): 0 where the part comes out from under
    the cover, so the hidden contour runs straight into the visible one;
  - pixels within inset of the outer air are cleared (anti-aliased), the next `band` px get the contour's ink.
Use only where the hidden part lies INSIDE the cover (body in clothes, neck behind beard); at a shoulder the part
behind must fill the gap the arm leaves, and clearing there would open a notch.
At rest the cover's opaque pixels hide every pixel touched here, so the assembly is unchanged."""
import numpy as np
from scipy import ndimage as ndi
from motion_reach import shifts


def outer_air(A, holes=None):
    """Air connected to the canvas border; with holes=N also every enclosed air pocket of at least N px (the
    triangle inside an arm akimbo is air too: Fishnet headliner 12-13, the leotard fill poked out there)."""
    lab, k = ndi.label(~A)
    border = np.unique(np.concatenate([lab[0], lab[-1], lab[:, 0], lab[:, -1]]))
    keep = set(int(b) for b in border[border > 0])
    if holes:
        sz = ndi.sum(np.ones(lab.shape), lab, range(1, k + 1))
        keep |= {i + 1 for i in range(k) if sz[i] >= holes}
    return np.isin(lab, sorted(keep))


def inset_hidden(L, owner, idx, M, A, n, cover, who, zone, ink, taper=4.0, extra=1.0, band=6.5, reach=14, holes=None):
    air = outer_air(A, holes)
    dair = ndi.distance_transform_edt(~air)
    own_n = owner == idx[n]
    dseam = ndi.distance_transform_edt(~own_n)
    Ln = L[n]
    cand = (Ln[..., 3] > 0) & (owner == idx[cover]) & zone & (dair < reach + band)
    ys, xs = np.nonzero(cand)
    if not len(ys):
        return dict(px=0)
    sh = shifts(who, n, cover, np.stack([xs, ys], 1))              # (K, N, 2)
    g = ndi.gaussian_filter(dair, 1.5)
    gy, gx = np.gradient(g)
    nx, ny = -gx[ys, xs], -gy[ys, xs]                               # outward
    nn = np.maximum(np.hypot(nx, ny), 1e-6); nx /= nn; ny /= nn
    out = (sh[..., 0] * nx + sh[..., 1] * ny).max(0)
    ins = np.minimum(extra + np.maximum(out, 0), dseam[ys, xs] / taper)
    d = dair[ys, xs]
    cov = np.clip(d - ins, 0, 1)
    soft = M[ys, xs, 3] < 255
    clear = (cov <= 0) | soft
    inkb = ~clear & (d - ins < band)
    Ln[ys[clear], xs[clear]] = 0
    Ln[ys[inkb], xs[inkb], :3] = ink
    Ln[ys[inkb], xs[inkb], 3] = np.round(255 * cov[inkb]).astype(np.uint8)
    return dict(px=int(clear.sum() + inkb.sum()), cleared=int(clear.sum()), inked=int(inkb.sum()),
                max_shift=round(float(out.max()), 2), max_inset=round(float(ins.max()), 2))
