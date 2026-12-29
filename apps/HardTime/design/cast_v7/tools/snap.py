"""Snap a hand-drawn ownership boundary to the master's ink line (Hard Time cast v7, 12-21).

The masters are inked, but the outline between two overlapping parts is not a closed ring, so ink-bounded pieces
(splitlib.outlined) leak into the whole body. Here only a band round the polygon boundary is looked at: the ink in
the band cuts its non-ink pixels into pieces; a piece that touches only one side's interior goes to that side, a
piece that touches both (no ink there: a cut through cloth or skin) keeps the polygon split pixel by pixel. Ink
pixels go to the FRONT part when they touch pieces of both sides (the outline belongs to the part drawn over),
otherwise to the side whose pieces they touch."""
import numpy as np
from scipy import ndimage as ndi
from splitlib import ink_mask

N8 = np.ones((3, 3), bool)


def snap_pair(S, a, b, w=14, ink_thr=70, zone=None):
    ia, ib = S.idx[a], S.idx[b]
    front, back = (ia, ib) if ia > ib else (ib, ia)
    own = S.owner
    A_, B_ = own == ia, own == ib
    da = ndi.distance_transform_edt(~A_)
    db = ndi.distance_transform_edt(~B_)
    band = ((A_ & (db <= w)) | (B_ & (da <= w)))
    if zone is not None:
        band &= zone
    if not band.any():
        return 0
    ink = ink_mask(S.M[..., :3], ink_thr) & S.A
    edgeA = ndi.binary_dilation(A_ & ~band, N8) & band
    edgeB = ndi.binary_dilation(B_ & ~band, N8) & band
    free = band & ~ink
    lab, n = ndi.label(free, structure=N8)
    if n == 0:
        return 0
    ta = np.bincount(lab[edgeA & free], minlength=n + 1) > 0
    tb = np.bincount(lab[edgeB & free], minlength=n + 1) > 0
    new = own.copy()
    only_a = ta & ~tb; only_b = tb & ~ta
    only_a[0] = only_b[0] = False
    new[only_a[lab] & free] = ia
    new[only_b[lab] & free] = ib
    # ink in the band
    pa = ndi.binary_dilation(free & (new == ia), N8, iterations=2)
    pb = ndi.binary_dilation(free & (new == ib), N8, iterations=2)
    ib_ = band & ink
    new[ib_ & pa & pb] = front
    new[ib_ & pa & ~pb] = ia
    new[ib_ & pb & ~pa] = ib
    changed = int((new != own).sum())
    S.owner[:] = new
    S.report.setdefault('snap', {})[f'{a}|{b}'] = changed
    return changed
