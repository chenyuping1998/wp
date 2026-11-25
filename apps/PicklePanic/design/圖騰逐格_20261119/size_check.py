# -*- coding: utf-8 -*-
"""Pickle Panic: is each drawing drawn at the resting art's size? (frame-animation.md: the generator draws the subject
a few % off). Measured on the REGISTERED drawings (work/reg_<SYM>.npz from prep_frames.py, before the library puts
the game art's own pixels into the static areas, which would hide the error), on parts that do not move.

Two independent measures (Plumed Altar rescale_subjects.py: ECC alone misread one symbol there):
  ecc         affine ECC of drawing n onto the rest art, masked to the non-moving parts -> scale, sx, sy
  silhouette  the non-moving part's opaque width (a row band) and height (column strips), drawing / rest
Correction is applied only where BOTH say > TOL, per axis, about the centre of the non-moving parts.

The outline jump at the swaps (rest -> drawing 2, drawing 7 -> rest) is measured on the composed drawings as they will
ship (work/final_<SYM>.npz): for every outline pixel of one picture inside the non-moving region, the distance to the
nearest outline pixel of the other, in 512-px art pixels.

    /Applications/anaconda3/bin/python3 size_check.py            # measure -> work/size_report.json
    /Applications/anaconda3/bin/python3 size_check.py --fix      # + rescale what both measures flag
"""
import os, sys, json, shutil
import numpy as np, cv2
from scipy import ndimage as ndi
sys.path.insert(0, '/Users/stone/stake-engine/wp/.claude/skills/game-reskin/scripts')
from symbol_frames import rects, outside_circle, bbox, ecc, warp, compose, static_weight, lerp
import symbol_frames as sf

HERE = os.path.dirname(os.path.abspath(__file__)); WORK = os.path.join(HERE, 'work')
TOL = 0.02
# what never moves, as fractions of the rest art's bounding box
MEASURE = {'H1': rects((0, 0.80, 1, 1)),                   # bottom bun
           'H2': rects((0, 0.70, 1, 1)),                   # lower bun
           'H3': rects((0, 0.70, 1, 1)),                   # lower basket (the rings leave the top of it)
           'H4': rects((0, 0.70, 1, 1)),                   # paper tray
           'W': outside_circle(0.40),                      # starburst rim
           'S': rects((0, 0.58, 1, 0.74)),                 # base of the bell (the ticket below flutters)
           'P': rects((0.05, 0.42, 0.95, 1))}              # jar body (the lid moves)
# silhouette: (row band for the width), (column strips for the height), as fractions of the rest box
SIL = {'H1': ((0.86, 0.96), ((0.3, 0.7),)), 'H2': ((0.80, 0.92), ()), 'H3': ((0.80, 0.92), ()), 'H4': ((0.80, 0.92), ()),
       'W': ((0.45, 0.55), ((0.45, 0.55),)), 'S': ((0.62, 0.72), ()), 'P': ((0.55, 0.75), ())}
CODES = ['H1', 'H2', 'H3', 'H4', 'W', 'S', 'P']


def mask_of(code, rest):
    S = rest.shape[0]
    return MEASURE[code]((S, S), bbox(rest[..., 3] > 40)) & ndi.binary_dilation(rest[..., 3] > 40, iterations=6)


def ecc_scale(rest, d, m):
    Wm, cc = ecc(rest, d, m, cv2.MOTION_AFFINE)
    if cc <= 0:
        return (1.0, 1.0, 1.0), cc
    A = np.linalg.inv(Wm[:2, :2].astype(np.float64))
    return (float(np.sqrt(abs(np.linalg.det(A)))), float(np.hypot(A[0, 0], A[1, 0])), float(np.hypot(A[0, 1], A[1, 1]))), float(cc)


def silhouette(code, img, rest):
    a = img[..., 3] > 128; x0, y0, x1, y1 = bbox(rest[..., 3] > 128); w, h = x1 - x0, y1 - y0
    (b0, b1), cols = SIL[code]
    rows = a[int(y0 + b0 * h):int(y0 + b1 * h)]; xs = np.where(rows.any(0))[0]
    width = float(xs.max() - xs.min() + 1) if len(xs) else 0.0
    hs = []
    for c0, c1 in cols:
        st = a[:, int(x0 + c0 * w):int(x0 + c1 * w)]; ys = np.where(st.any(1))[0]
        hs.append(float(ys.max() - ys.min() + 1) if len(ys) else 0.0)
    return width, (float(np.mean(hs)) if hs else None)


def outline(img):
    a = img[..., 3] > 128
    return a & ~ndi.binary_erosion(a, iterations=1)


def jump(a_img, b_img, region, k):
    """outline of b vs outline of a inside region: distances (art px = canvas px / k)"""
    oa, ob = outline(a_img), outline(b_img) & region
    if not ob.any():
        return [0.0, 0.0]
    dist = ndi.distance_transform_edt(~oa)[ob] / k
    return [round(float(np.median(dist)), 2), round(float(np.percentile(dist, 95)), 2)]


def measure(code):
    z = np.load(os.path.join(WORK, f'reg_{code}.npz'))
    rest = z['orig']; m = mask_of(code, rest)
    W0, H0 = silhouette(code, rest, rest)
    out = {}
    for n in range(2, 8):
        (s, sx, sy), cc = ecc_scale(rest, z[f'r{n}'], m)
        w, h = silhouette(code, z[f'r{n}'], rest)
        out[n] = dict(ecc=[round(s, 4), round(sx, 4), round(sy, 4)], ecc_cc=round(cc, 3),
                      sil_w=round(w / W0, 4), sil_h=(round(h / H0, 4) if h else None))
    return out


def swap_jumps(code, finals_path):
    z = np.load(finals_path); rest = z['orig']; m = ndi.binary_dilation(mask_of(code, rest), iterations=4)
    k = 1.5      # canvas px per 512-art px (384-px game_size at 2x = 768 for the 512 art)
    return {'rest_to_f2': jump(rest, z['f2'], m, k), 'f7_to_rest': jump(z['f7'], rest, m, k)}


# How each flagged symbol is corrected (decided from the measures above and the outline overlays):
#   'uniform'  both axes by the silhouette width of the non-moving part (H1 bun, S bell base, H3 basket): the overlay
#              shows the whole subject drawn smaller, and the bands are too thin for a trustworthy ECC height
#   'axes'     P: the generator drew the whole jar narrower and taller, in every drawing including its own rest
#              drawing (label box 0.93 wide x 1.05 tall vs the game art), so x by the silhouette width and y by the
#              label box height
#   absent     H2: ECC ~1.00 wide, silhouette band 0.93-1.05; the orange lower-bun box itself is 0.96-1.01 wide with
#              its right end on the same pixel in every drawing, so the outline difference at the right is the
#              pickle's pose, not size (an affine fit on the bun was tried and made the silhouette worse: kept as
#              delivered). H4 and W: within 2 % on the silhouette.
#   ('affine' is kept below for the record, not used)
#   'axes_s'   S: uniform by the base width made the dome 5-33 % too TALL (dome height in strips right of the knob,
#              independent of the width; work/s_modes.jpg compared uniform / geometric mean / per axis): x by the base
#              width, y by the bell's height in the strip right of the knob (rows below the flag)
METHOD = {'H1': 'uniform', 'S': 'axes_s', 'H3': 'uniform', 'P': 'axes'}


def p_label_h(img):
    a = img.astype(int); m = (a[..., 0] > 215) & (a[..., 1] > 195) & (a[..., 2] > 140) & (a[..., 2] < 215) & (a[..., 3] > 200)
    m = ndi.binary_opening(m, iterations=2); lab, k = ndi.label(m); s = ndi.sum(m, lab, range(1, k + 1)); i = 1 + int(np.argmax(s))
    ys, xs = np.where(lab == i); return float(ys.max() - ys.min())


def s_height(img, rest):
    """S: the bell's height (dome edge to base bottom) in the strip 0.55-0.62 of the rest box, below the flag"""
    x0, y0, x1, y1 = bbox(rest[..., 3] > 128); w, h = x1 - x0, y1 - y0
    st = (img[..., 3] > 128)[int(y0 + 0.30 * h):, int(x0 + 0.55 * w):int(x0 + 0.62 * w)]
    ys = np.where(st.any(1))[0]
    return float(ys.max() - ys.min() + 1)


def fix(code, rec):
    """rescale the registered drawings about the centre of the non-moving parts, recompose like the library"""
    z = np.load(os.path.join(WORK, f'reg_{code}.npz')); rest = z['orig']; S = rest.shape[0]
    m = mask_of(code, rest); ys, xs = np.where(m); cx, cy = float(xs.mean()), float(ys.mean())
    regs = {n: z[f'r{n}'] for n in range(1, 9)}; log = {'method': METHOD[code], 'anchor': [round(cx, 1), round(cy, 1)]}
    for n in range(2, 8):
        w = rec[n]['sil_w']
        if METHOD[code] == 'affine':
            Wm, cc = ecc(rest, regs[n], ndi.binary_dilation(m, iterations=4), cv2.MOTION_AFFINE)
            if cc > 0.6:
                regs[n] = warp(regs[n], np.vstack([Wm[:2], [0, 0, 1]]).astype(np.float32), (S, S))
                log[n] = dict(affine=np.round(Wm[:2], 4).tolist(), ecc_cc=round(cc, 3))
            else:
                log[n] = f'kept (ecc {cc:.2f})'
            continue
        if METHOD[code] == 'uniform':
            if abs(w - 1) <= TOL:
                log[n] = 'kept'; continue
            kx = ky = 1 / w
        elif METHOD[code] == 'axes_s':
            kx = 1 / w if abs(w - 1) > TOL else 1.0
            hs = s_height(regs[n], rest) / s_height(rest, rest)
            ky = 1 / hs if abs(hs - 1) > TOL else 1.0
        else:
            kx = 1 / w if abs(w - 1) > TOL else 1.0
            hl = p_label_h(regs[n]) / p_label_h(rest)
            ky = 1 / hl if abs(hl - 1) > TOL else 1.0
        M = np.array([[kx, 0, cx - kx * cx], [0, ky, cy - ky * cy]], np.float32)
        moved = warp(regs[n], M, (S, S))
        # re-place on the non-moving parts: masked template match (any distance), then translation ECC
        tx, ty, _ = sf.match(moved, rest, m, 1.0)
        M = compose(np.array([[1, 0, tx], [0, 1, ty]], np.float32), M); moved = warp(regs[n], M, (S, S))
        Wm, cc2 = ecc(rest, moved, m, cv2.MOTION_TRANSLATION)
        if cc2 > 0.5 and np.hypot(Wm[0, 2], Wm[1, 2]) < 12:
            M = compose(Wm, M); moved = warp(regs[n], M, (S, S))
        shift = [round(float(M[0, 2] - (cx - kx * cx)), 2), round(float(M[1, 2] - (cy - ky * cy)), 2)]
        regs[n] = moved; log[n] = dict(applied=[round(kx, 4), round(ky, 4)], nudge_px=shift)
    wgt, _ = static_weight([regs[n] for n in range(2, 8)], regs[1], rest)
    finals = {n: lerp(rest, regs[n], wgt) for n in range(2, 8)}
    for n in range(2, 8):
        regs[n] = regs[n]
    np.savez_compressed(os.path.join(WORK, f'reg_{code}.fixed.npz'), orig=rest, margin=int(z['margin']), **{f'r{n}': regs[n] for n in range(1, 9)})
    return finals, log, int(z['margin'])


if __name__ == '__main__':
    report = json.load(open(os.path.join(WORK, 'size_report.json'))) if os.path.exists(os.path.join(WORK, 'size_report.json')) else {}
    codes = [a for a in sys.argv[1:] if not a.startswith('-')] or CODES
    for code in codes:
        rec = measure(code)
        worst = max(abs(r['sil_w'] - 1) for r in rec.values())
        report[code] = {'drawings': rec, 'worst_silhouette': round(worst, 4), 'swap_jump_delivered': swap_jumps(code, os.path.join(WORK, f'final_{code}.npz'))}
        print(code, 'sil_w', [r['sil_w'] for r in rec.values()], 'ecc', [r['ecc'] for r in rec.values()])
        if '--fix' in sys.argv and code in METHOD:
            finals, log, margin = fix(code, {int(k): v for k, v in rec.items()})
            src = os.path.join(WORK, f'final_{code}.npz'); keep = os.path.join(WORK, f'final_{code}.unscaled.npz')
            if not os.path.exists(keep):
                shutil.copy(src, keep)            # the delivered drawings (process.py, 19:25), untouched
            z = np.load(os.path.join(WORK, f'reg_{code}.npz'))
            np.savez_compressed(src, orig=z['orig'], margin=margin, **{f'f{n}': f for n, f in finals.items()})
            # re-measure the corrected registered drawings
            zf = np.load(os.path.join(WORK, f'reg_{code}.fixed.npz')); rest = zf['orig']; W0, _ = silhouette(code, rest, rest)
            after = {}
            for n in range(2, 8):
                (s_, sx, sy), cc = ecc_scale(rest, zf[f'r{n}'], mask_of(code, rest))
                after[n] = dict(ecc=[round(s_, 4), round(sx, 4), round(sy, 4)], sil_w=round(silhouette(code, zf[f'r{n}'], rest)[0] / W0, 4))
            report[code]['fixed'] = log; report[code]['after'] = after
            report[code]['swap_jump_fixed'] = swap_jumps(code, src)
            print('  fixed', json.dumps(log)); print('  after sil_w', [a['sil_w'] for a in after.values()])
        elif code == 'H3' or '--fix' not in sys.argv:
            pass
    json.dump(report, open(os.path.join(WORK, 'size_report.json'), 'w'), indent=1)
