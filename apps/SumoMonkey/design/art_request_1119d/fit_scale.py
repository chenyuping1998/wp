"""Scale check for in-betweens: the generator often draws the middle figure 1-5% smaller than its neighbours
(a size pulse in play: Stone 11-19 「有點卡」). For each in-between, find the scale about the pinned foot (ax, ground)
that best overlaps BOTH neighbours (sum of silhouette IoU) and apply it when it is off by 0.5% or more.
    python3 fit_scale.py m [--apply]   round-2 mids m_<a>_<b> against their keys (backup in <action>/_pre_fit_m/)
    python3 fit_scale.py q [--apply]   round-4 doubling q_<a>__<b>: re-made from _raw_q (clean + tone match), then fitted"""
import json, shutil, sys
from pathlib import Path
import numpy as np
from PIL import Image
D = Path(__file__).resolve().parent
FR = D.parent / 'sumo_frames'
AX, GROUND = 330, 1110
ACTS = ['mg_shiko', 'mg_salt', 'fg_shiko', 'fg_salt']

def sc_img(im, s, resample=Image.BICUBIC):
    a = 1 / s   # x' = AX + (x - AX) * s, likewise y about GROUND
    return im.transform(im.size, Image.AFFINE, (a, 0, AX - AX * a, 0, a, GROUND - GROUND * a), resample=resample)

def mask(im): return np.asarray(im.getchannel('A').resize((im.width // 4, im.height // 4))) > 128
def iou(a, b): return (a & b).sum() / (a | b).sum()

sys.path.insert(0, str(FR))
from head_scale import scale as head_scale

def fit(act, mid, a, b, apply):
    """Two independent reads of the size, because each fails somewhere: the head (SIFT on the top 38%, like the
    keys) is trusted when it matches both neighbours on 20+ points each and the two reads agree within 3% (averaged with
    the silhouette when that disagrees by over 2%); otherwise
    the silhouette fit (overlap with both neighbours, biased when the pose changes a lot) is used only when it gains
    clearly. Prints both so a disagreement is visible."""
    pa, pb = (FR / act / f'{k}.png' for k in (a, b))
    A, B = mask(Image.open(pa)), mask(Image.open(pb))
    Q = Image.open(FR / act / f'{mid}.png')
    ss = list(np.round(np.arange(.94, 1.0601, .0025), 4))
    sc = [iou(mask(sc_img(Q, s, Image.NEAREST)), A) + iou(mask(sc_img(Q, s, Image.NEAREST)), B) for s in ss]
    sf = float(ss[int(np.argmax(sc))]); gain = max(sc) - sc[ss.index(1.0)]
    (ra, na), (rb, nb) = head_scale(str(pa), str(FR / act / f'{mid}.png')), head_scale(str(pb), str(FR / act / f'{mid}.png'))
    head_ok = ra and rb and na >= 20 and nb >= 20 and abs(ra - rb) <= .03
    sh = 1 / float(np.sqrt(ra * rb)) if head_ok else None
    if head_ok and gain > .002 and abs(sh - sf) > .02: s, how = (sh + sf) / 2, 'head+silhouette'
    elif head_ok: s, how = sh, 'head'
    elif gain > .01: s, how = sf, 'silhouette'
    else: s, how = 1.0, 'none'
    fix = abs(s - 1) >= .005
    print(act, mid, 'head %s (%s,%s) silhouette %.4f gain %.3f -> %s %.4f' % (
        '%.4f' % sh if sh else '-', ra and round(ra, 3), rb and round(rb, 3), sf, gain, how, s), '<-- fix' if fix else '')
    if fix and apply:
        sc_img(Q, s).save(FR / act / f'{mid}.png')
    return s if fix else 1.0

if __name__ == '__main__':
    what, apply = sys.argv[1], '--apply' in sys.argv
    for act in ACTS:
        if what == 'm':
            if apply:
                bk = FR / act / '_pre_fit_m'; bk.mkdir(exist_ok=True)
            for m in sorted((FR / act).glob('m_*.png')):
                _, a, b = m.stem.split('_')
                if apply:
                    if not (bk / m.name).exists(): shutil.copy(m, bk / m.name)
                    shutil.copy(bk / m.name, m)   # always fit from the drawing as it was before any fit
                fit(act, m.stem, a, b, apply)
        else:
            sys.path.insert(0, str(D.parent / 'art_request_1119c'))
            from finalize_3b import clean_match
            for p in json.load(open(D / f'dbl_{act}' / 'pairs.json'))['pairs'].values():
                if apply:
                    clean_match(FR / act / '_raw_q' / f"{p['mid']}.png", FR / act / f"{p['mid']}.png",
                                [FR / act / f"{p['a']}.png", FR / act / f"{p['b']}.png"])
                fit(act, p['mid'], p['a'], p['b'], apply)
