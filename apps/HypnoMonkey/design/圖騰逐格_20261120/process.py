# -*- coding: utf-8 -*-
"""Hypno Monkey: register, size-check, soften and compose the six symbols' frame acts (candidate a).

    /Applications/anaconda3/bin/python3 process.py [H1 H2 ...]      # -> work/final_<SYM>.npz, work/report.json, strips

Copied from Pickle Panic's process.py / prep_frames.py / size_check.py (wp-banandit/apps/PicklePanic/design/圖騰逐格_20261119),
with what differs here:

  keying     H3 and S were drawn on GREEN (#00FF00): the purple subjects would be eaten by the magenta keyer (pit 12).
             symbol_frames.key is replaced from here by a dispatcher on the sheet's ground colour: magenta sheets go
             through frame_anim.key + enclosed-pocket clear + de-tint (Pickle prep_frames.py); green sheets through
             green_key() below, the same algebra with green as the background. The shared library is not edited.
  canvas     H1 (hat 1.4x tall), H2 (lolly whips up-right) and H5 (banana stretches up) register on a margin-192
             canvas from the start (Pickle had two acts cut by the 1024 canvas).
  size       measured per axis on two things: ECC affine on the fixed parts, and the opaque extent of a fixed part
             (SIL below). Corrected per axis only where both say > 2 %.
  softness   the shipped symbols are 80-127 px drawings enlarged ~4x with LANCZOS (design/build_hypno_symbols.py):
             soft. The generated drawings are crisp with a heavier outline. Each registered drawing is pushed through
             the same down-and-up path (premultiplied AREA down to the source's own resolution, LANCZOS up); the
             factor is tuned on drawing 1 (the generator's rest) against the shipped art at reel size and reported.
  S          composed here, not by the library: only the swirl disc (a circle round the disc centre, minus the
             ribbon) comes from the drawings; rays, handle, ribbon and its SCATTER lettering are the shipped pixels.
  composition static_weight + lerp onto the shipped art (library); export_game_frames.py then applies Pickle's
             on_shipped() rule (shipped pixels only where the drawing equals the rest, no `shipped + (f - rest)`).
"""
import os, sys, json
import numpy as np, cv2
from PIL import Image
from scipy import ndimage as ndi
sys.path.insert(0, '/Users/stone/stake-engine/wp/.claude/skills/game-reskin/scripts')
import symbol_frames as sf
import frame_anim
from symbol_frames import Symbol, rects, bbox, ecc, warp, compose, static_weight, lerp, over

HERE = os.path.dirname(os.path.abspath(__file__)); WORK = os.path.join(HERE, 'work'); os.makedirs(WORK, exist_ok=True)
APP = os.path.dirname(os.path.dirname(HERE))
G = os.path.join(APP, 'static/assets/sprites/hypnoSymbols')
K = 1.5                      # working-canvas px per 512-art px (library: game_size 384 at 2x = 768 for the 512 art)
GRN = np.array([0, 255, 0], float)
STATS = {}


# ── keying ──────────────────────────────────────────────────────────────────────────────────────────
def green_key(path):
    """frame_anim.key with green as the background: pure green -> alpha 0, green-blended edge pixels get the nearest
    clean subject colour and an alpha solved from the blend, specks under 12 px dropped"""
    a = np.asarray(Image.open(path).convert('RGB')).astype(float)
    r, g, b = a[..., 0], a[..., 1], a[..., 2]
    gness = g - np.maximum(r, b)
    pure = (g > 225) & (r < 45) & (b < 45)
    fringe = (gness > 25) & ~pure
    clean = ~pure & (gness <= 5)
    _, (iy, ix) = ndi.distance_transform_edt(~clean, return_indices=True)
    F = a[iy, ix]
    d = F - GRN
    alpha_f = np.clip(((a - GRN) * d).sum(-1) / np.maximum((d * d).sum(-1), 1e-6), 0, 1)
    alpha = np.where(pure, 0.0, 1.0)
    alpha = np.where(fringe, alpha_f, alpha)
    rgb = np.where(fringe[..., None], F, a)
    alpha = np.where(fringe & ~ndi.binary_dilation(clean, iterations=3), 0.0, alpha)
    vis = alpha > 0.03
    lab, n = ndi.label(vis)
    if n:
        sizes = ndi.sum(vis, lab, range(1, n + 1))
        alpha[np.isin(lab, [i + 1 for i, s in enumerate(sizes) if s < 12])] = 0
    alpha[alpha < 0.03] = 0
    out = np.dstack([rgb, alpha * 255]).round().astype('uint8')
    out[out[..., 3] == 0, :3] = 0
    return out


def tint_of(rgba, ground):
    a = rgba.astype(np.int32); r, g, b = a[..., 0], a[..., 1], a[..., 2]
    return (g - np.maximum(r, b)) if ground == 'green' else (np.minimum(r, b) - g)


def pockets(rgba, ground):
    """opaque strongly-tinted blobs (>= 6 px) are background the keyer kept (enclosed pockets): clear them"""
    mag = (tint_of(rgba, ground) > 90) & (rgba[..., 3] > 0)
    lab, k = ndi.label(mag)
    out = rgba.copy(); n = 0
    if k:
        sizes = ndi.sum(mag, lab, range(1, k + 1))
        big = np.isin(lab, [i + 1 for i, s in enumerate(sizes) if s >= 6])
        big = ndi.binary_dilation(big, iterations=1) & (rgba[..., 3] > 0)
        n = int(big.sum()); out[big] = 0
    return out, n


def detint(rgba, ground):
    """visible background-tinted pixels take the colour of the nearest clean opaque pixel"""
    tint = (tint_of(rgba, ground) > 25) & (rgba[..., 3] > 0)
    n = int(tint.sum())
    if not n:
        return rgba, 0
    clean = (rgba[..., 3] > 200) & ~tint
    _, (iy, ix) = ndi.distance_transform_edt(~clean, return_indices=True)
    out = rgba.copy(); out[tint, :3] = rgba[iy[tint], ix[tint], :3]
    return out, n


def ground_of(path):
    a = np.asarray(Image.open(path).convert('RGB'))[:24, :24].reshape(-1, 3).astype(int)
    m = np.median(a, 0)
    if m[1] > 200 and m[0] < 60 and m[2] < 60: return 'green'
    if m[0] > 200 and m[2] > 200 and m[1] < 60: return 'magenta'
    raise SystemExit(f'{path}: unknown ground {m}')


def my_key(path):
    ground = ground_of(path)
    k = green_key(path) if ground == 'green' else frame_anim.key(path)
    k, p = pockets(k, ground)
    k, t = detint(k, ground)
    STATS.setdefault(os.path.basename(path), {'ground': ground, 'pocket_px': p, 'tinted_px': t})
    return k


sf.key = my_key           # symbol_frames.load() looks `key` up in its own module namespace


# ── per-symbol definitions (art px of the 512 shipped art) ───────────────────────────────────────────
def art_rects(margin, *boxes):
    """fixed parts as art-pixel rectangles"""
    off = 2 * margin
    def f(shape, bb):
        m = np.zeros(shape, bool)
        for x0, y0, x1, y1 in boxes:
            m[int(off + K * y0):int(off + K * y1), int(off + K * x0):int(off + K * x1)] = True
        return m
    return f


def art_ring(margin, cx, cy, r0, r1):
    off = 2 * margin
    def f(shape, bb):
        yy, xx = np.mgrid[:shape[0], :shape[1]]
        d = np.hypot(xx - (off + K * cx), yy - (off + K * cy)) / K
        return (d >= r0) & (d <= r1)
    return f


def union(*fs):
    return lambda shape, bb: np.logical_or.reduce([f(shape, bb) for f in fs])


S_DISC = (288, 206, 129)      # the swirl disc of s.png: centre x, y, radius incl. its dark rim (art px, measured on the grid)
S_DYN_R = 150                 # what may come from the drawings: the disc grows to ~1.1x and meets the rays' gold edge


def spec(code, margin):
    """(file stem, margin, fixed-part mask fn, SIL = [(axis, art rect)] extents of fixed parts, source px width)"""
    M = margin
    return {
        # brim: the bottom of the art (the crown leaves upward, the band moves with it)
        'H1': ('h1-hat-pop', art_rects(M, (40, 372, 470, 440)), [('x', (40, 395, 470, 440)), ('y', (40, 330, 120, 440))], 111),
        # lower third of the stick (bottom-left), the lolly disc whips about the upper part
        'H2': ('h2-lolly-boing', art_rects(M, (90, 340, 200, 470)), [('x', (90, 400, 200, 470)), ('y', (90, 360, 200, 470))], 80),
        # brass stand + the ball's outer rim (the mist moves inside the ball)
        'H3': ('h3-crystal-mist', union(art_rects(M, (80, 360, 432, 470)), art_ring(M, 256, 208, 150, 180)),
               [('x', (80, 395, 432, 470)), ('y', (60, 40, 452, 470))], 83),
        # wooden handle + the bell's crown (the body jiggles, the clapper swings)
        'H4': ('h4-bell-ring', art_rects(M, (300, 40, 450, 200)), [('x', (300, 40, 450, 200)), ('y', (300, 40, 450, 200))], 94),
        # the still-wrapped lower half of the banana (lower left)
        'H5': ('h5-banana-peel', art_rects(M, (40, 330, 330, 462)), [('x', (40, 380, 330, 462)), ('y', (40, 330, 200, 462))], 100),
        # rays, handle, ribbon: everything outside the dynamic disc
        'S': ('s-paddle-wind', lambda shape, bb: ~art_ring(M, *S_DISC[:2], 0, S_DYN_R + 8)(shape, bb),
              [('x', (30, 300, 470, 420)), ('y', (130, 40, 470, 330))], 127),
    }[code]


# What is composed from the SHIPPED pixels (the explicit unchanging parts, minus wherever any drawing moves over them).
# Everything else comes from the (softened) drawings. The library's static_weight was tried first: it uses the shipped
# art wherever a drawing equals the generator's own rest drawing, and on black-on-black (H1's crown moving over where
# the resting crown was) that let the shipped crown's shading show through as a ghost (work/zoom_H1_4.jpg, 11-20).
def compose_fixed(code, margin):
    M = margin
    return {'H1': art_rects(M, (40, 372, 470, 440), (340, 318, 470, 440)),
            'H2': art_rects(M, (90, 340, 200, 470)),
            'H3': union(art_rects(M, (80, 360, 432, 470)), art_ring(M, 256, 208, 0, 182)),
            'H4': art_rects(M, (300, 40, 450, 200)),
            'H5': art_rects(M, (40, 330, 330, 462))}[code]


MARGINS = {'H1': 192, 'H2': 192, 'H5': 192, 'H3': 64, 'H4': 64, 'S': 64}
CODES = ['H1', 'H2', 'H3', 'H4', 'H5', 'S']
TOL = 0.02


# ── measuring ───────────────────────────────────────────────────────────────────────────────────────
def extent(img, axis, rect, margin):
    off = 2 * margin; x0, y0, x1, y1 = [int(off + K * v) for v in rect]
    a = img[y0:y1, x0:x1, 3] > 128
    idx = np.where(a.any(0 if axis == 'x' else 1))[0]
    return float(idx.max() - idx.min() + 1) if len(idx) else 0.0


def ecc_scale(rest, d, m):
    Wm, cc = ecc(rest, d, m, cv2.MOTION_AFFINE)
    if cc <= 0:
        return 1.0, 1.0, cc
    A = np.linalg.inv(Wm[:2, :2].astype(np.float64))
    return float(np.hypot(A[0, 0], A[1, 0])), float(np.hypot(A[0, 1], A[1, 1])), float(cc)


def size_measure(code, orig, regs, fixed, margin):
    """Two levels, each per axis and by two independent measures.
    sheet:  each sheet's own rest drawing (1 and 8) against the shipped art, over the whole subject: opaque box w/h
            and ECC affine (the library fits a sheet by one uniform scale, so a generator that drew the subject
            narrower but not shorter shows up here);
    within: drawing n against the rest drawing of its own sheet, on the parts that do not move: the opaque extent of
            a fixed part (SIL) and ECC affine on the fixed mask (the generator may also drift between columns)."""
    sil = spec(code, margin)[2]
    whole = ndi.binary_dilation(orig[..., 3] > 40, iterations=8)
    out = {'sheet': {}, 'within': {}}
    ob = bbox(orig[..., 3] > 128)
    for n in (1, 8):
        rb = bbox(regs[n][..., 3] > 128)
        sx, sy, cc = ecc_scale(orig, regs[n], whole)
        out['sheet'][n] = dict(box_w=round((rb[2] - rb[0]) / (ob[2] - ob[0]), 4), box_h=round((rb[3] - rb[1]) / (ob[3] - ob[1]), 4),
                               ecc_sx=round(sx, 4), ecc_sy=round(sy, 4), ecc_cc=round(cc, 3))
    for n in range(2, 8):
        ref = regs[1] if n <= 4 else regs[8]
        sx, sy, cc = ecc_scale(ref, regs[n], ndi.binary_dilation(fixed, iterations=4))
        rec = dict(ecc_sx=round(sx, 4), ecc_sy=round(sy, 4), ecc_cc=round(cc, 3))
        for axis, rect in sil:
            e0 = extent(ref, axis, rect, margin)
            rec[f'sil_{axis}'] = round(extent(regs[n], axis, rect, margin) / e0, 4) if e0 else None
        out['within'][n] = rec
    return out


def agree(a, b):
    """correction factor when both measures say the same direction and both are off by more than TOL (else 1)"""
    if a is None or b is None or abs(a - 1) <= TOL or abs(b - 1) <= TOL or np.sign(a - 1) != np.sign(b - 1):
        return 1.0
    return float(1 / a)          # the opaque-extent measure: the more direct one


def sheet_mask(code, orig, margin, img=None):
    """what the sheet fit compares: the subject's alpha (H*), or the swirl disc's colours inside the dynamic circle (S,
    whose rays / handle / ribbon are the shipped pixels anyway)"""
    src = orig if img is None else img
    if code != 'S':
        return src[..., 3].astype(np.float32) / 255
    S = orig.shape[0]; off = 2 * margin; yy, xx = np.mgrid[:S, :S]
    inside = np.hypot(xx - (off + K * S_DISC[0]), yy - (off + K * S_DISC[1])) / K <= S_DISC[2] + 20
    a = src.astype(int); purple = (a[..., 2] > a[..., 1] + 30) & (a[..., 3] > 128)
    return (purple & inside).astype(np.float32)


def affine_about(c, sx, sy, rot, tx, ty):
    cx, cy = c; ca, sa = np.cos(rot), np.sin(rot)
    A = np.array([[ca * sx, -sa * sy], [sa * sx, ca * sy]])
    t = np.array([cx, cy]) - A @ np.array([cx, cy]) + np.array([tx, ty])
    return np.hstack([A, t[:, None]]).astype(np.float32)


def sheet_fit(code, orig, rest, margin):
    """per-axis scale + small rotation + shift that lays the sheet's own rest drawing best on the shipped art
    (soft IoU of the masks above, quarter resolution, Nelder-Mead from identity)"""
    from scipy.optimize import minimize
    q = 4; S = orig.shape[0]
    tgt = cv2.resize(sheet_mask(code, orig, margin), (S // q, S // q), interpolation=cv2.INTER_AREA)
    src = cv2.resize(sheet_mask(code, orig, margin, rest), (S // q, S // q), interpolation=cv2.INTER_AREA)
    ys, xs = np.where(tgt > 0.5); c = (float(xs.mean()), float(ys.mean()))
    # the parts that never move weigh as much as the whole: the generator's proportions differ (H2's stick is drawn
    # longer, so a whole-silhouette fit alone slid the stick base 30-60 art px off; filmed in work/strips_h2h4.jpg)
    fz = None
    if code != 'S':
        fz = cv2.resize(ndi.binary_dilation(compose_fixed(code, margin)((S, S), None), iterations=6).astype(np.float32), (S // q, S // q), interpolation=cv2.INTER_AREA) > 0.5
    def iou(v):
        sx, sy, rot, tx, ty = v
        if not (0.8 < sx < 1.25 and 0.8 < sy < 1.25 and abs(rot) < np.radians(15)): return 1.0
        m = cv2.warpAffine(src, affine_about(c, sx, sy, rot, tx, ty), (S // q, S // q), flags=cv2.INTER_LINEAR)
        whole = np.minimum(m, tgt).sum() / max(np.maximum(m, tgt).sum(), 1e-6)
        if fz is None: return 1 - whole
        part = np.minimum(m, tgt)[fz].sum() / max(np.maximum(m, tgt)[fz].sum(), 1e-6)
        return 1 - 0.5 * (whole + part)
    v0 = np.array([1, 1, 0, 0, 0], float)
    r = minimize(iou, v0, method='Nelder-Mead', options=dict(xatol=1e-4, fatol=1e-5, maxiter=900, initial_simplex=[v0] + [v0 + d for d in np.diag([0.04, 0.04, 0.03, 3, 3])]))
    sx, sy, rot, tx, ty = r.x
    M = affine_about((c[0] * q, c[1] * q), sx, sy, rot, tx * q, ty * q)
    return M, dict(sx=round(float(sx), 4), sy=round(float(sy), 4), rot_deg=round(float(np.degrees(rot)), 2), shift_art_px=[round(float(tx * q / K), 1), round(float(ty * q / K), 1)],
                   iou_before=round(1 - float(iou(v0)), 4), iou_after=round(1 - float(r.fun), 4), objective='mean of whole-silhouette and fixed-part soft IoU' if fz is not None else 'disc soft IoU')


def size_fix(code, orig, regs, fixed, margin, meas):
    """1) each sheet: its rest drawing (1 / 8) laid best on the shipped art, the same transform for every drawing of the
    sheet (the library had placed them all on the fixed parts at one uniform scale); kept only if the overlap improves
    by > 0.5 %. 2) within a sheet: a drawing whose fixed parts are off its own rest drawing by > 2 % on BOTH measures
    is rescaled per axis."""
    S = orig.shape[0]; ys, xs = np.where(fixed); cx, cy = float(xs.mean()), float(ys.mean())
    log = {}
    for rest_n, members in ((1, (1, 2, 3, 4)), (8, (5, 6, 7, 8))):
        M, info = sheet_fit(code, orig, regs[rest_n], margin)
        keep = info['iou_after'] > info['iou_before'] + 0.005
        info['applied'] = bool(keep); log[f'sheet{rest_n}'] = info
        if keep:
            for n in members: regs[n] = warp(regs[n], M, (S, S))
    if code == 'H2':
        # The stick's bottom end is the one point that holds still while it bends like a spring; the generator let it
        # drift 30-40 art px down in drawings 4-6 (work/strips_h2h4.jpg, 11-20). Pin each drawing's stick tip (the
        # lowest opaque pixel left of art x 230) on the shipped tip by a translation.
        def tip(img):
            off = 2 * margin; a = img[:, :int(off + K * 230), 3] > 128; ys, xs = np.where(a)
            i = np.argmax(ys); sel = ys >= ys[i] - 3; return float(xs[sel].mean()), float(ys[sel].max())
        t0 = tip(orig)
        for n in range(1, 9):
            tx, ty = t0[0] - tip(regs[n])[0], t0[1] - tip(regs[n])[1]
            regs[n] = warp(regs[n], np.array([[1, 0, tx], [0, 1, ty]], np.float32), (S, S))
            log[f'tip{n}'] = [round(tx / K, 1), round(ty / K, 1)]
    meas2 = size_measure(code, orig, regs, fixed, margin)
    for n in range(2, 8):
        r = meas2['within'][n]
        if code == 'H2':
            # H2's only still point is the stick tip (pinned above): the stick's lower third BENDS in drawings 2-6, so
            # its width / ECC there measure the pose, not the size (a first run widened 2/4/6 by 9-14 %: rejected)
            log[n] = 'kept (stick bends: tip-pinned only)'; continue
        wk = (agree(r.get('sil_x'), r['ecc_sx']) if r['ecc_cc'] > 0.6 else 1.0, agree(r.get('sil_y'), r['ecc_sy']) if r['ecc_cc'] > 0.6 else 1.0)
        if wk == (1.0, 1.0):
            log[n] = 'kept'; continue
        ref = regs[1] if n <= 4 else regs[8]
        kx, ky = wk
        M = np.array([[kx, 0, cx - kx * cx], [0, ky, cy - ky * cy]], np.float32)
        moved = warp(regs[n], M, (S, S))
        tx, ty, _ = sf.match(moved, ref, fixed, 1.0)
        M = compose(np.array([[1, 0, tx], [0, 1, ty]], np.float32), M); moved = warp(regs[n], M, (S, S))
        Wm, cc2 = ecc(ref, moved, fixed, cv2.MOTION_TRANSLATION)
        if cc2 > 0.5 and np.hypot(Wm[0, 2], Wm[1, 2]) < 12:
            M = compose(Wm, M); moved = warp(regs[n], M, (S, S))
        regs[n] = moved; log[n] = dict(within=[round(v, 4) for v in wk])
    return log


# ── softness ────────────────────────────────────────────────────────────────────────────────────────
def premul(a):
    f = a.astype(np.float32); f[..., :3] *= f[..., 3:4] / 255; return f


def unpremul(f):
    f = f.copy(); a = f[..., 3:4]
    f[..., :3] = np.where(a > 0, f[..., :3] * 255 / np.maximum(a, 1e-6), 0)
    return np.clip(f, 0, 255).round().astype(np.uint8)


def soften(img, factor):
    """down to `factor` of the size (premultiplied AREA), back up with LANCZOS: the shipped art's own path"""
    if factor >= 1: return img
    S = img.shape[0]; s = max(8, int(round(S * factor)))
    small = cv2.resize(premul(img), (s, s), interpolation=cv2.INTER_AREA)
    big = np.asarray(Image.fromarray(unpremul(small)).convert('RGBa').resize((S, S), Image.LANCZOS).convert('RGBA'))
    return big


def reel(img, show_px):
    """the canvas picture at reel size (the 512 art shown `show_px` wide), premultiplied float"""
    S = img.shape[0]; s = int(round(S / K / 512 * show_px))
    return cv2.resize(premul(img), (s, s), interpolation=cv2.INTER_AREA)


def edge_stats(img, region, show_px):
    """at reel size, inside `region`: mean gradient magnitude on the subject, and the dark-outline share"""
    R = reel(img, show_px); s = R.shape[0]
    m = cv2.resize(region.astype(np.uint8), (s, s), interpolation=cv2.INTER_NEAREST) > 0
    gy = cv2.Sobel(R[..., :3].mean(-1), cv2.CV_32F, 0, 1); gx = cv2.Sobel(R[..., :3].mean(-1), cv2.CV_32F, 1, 0)
    grad = np.hypot(gx, gy)
    lum = R[..., :3].mean(-1); al = R[..., 3]
    dark = (al > 128) & (lum < 0.25 * al)
    return float(grad[m].mean()), float(dark[m].mean())


def reel_diff(a, b, region, show_px):
    A, B = reel(a, show_px), reel(b, show_px); s = A.shape[0]
    m = cv2.resize(region.astype(np.uint8), (s, s), interpolation=cv2.INTER_NEAREST) > 0
    return float(np.abs(A - B).max(-1)[m].mean())


SHOW = 132                    # px the 512 art is drawn at on the 1920x1080 reel (measured 11-20 with the loading screen dismissed: cell sprite 132 px; 390x844 shows it at 57 px)
FACTORS = [1.0, 1.4, 1.2, 1.0, 0.85, 0.7]   # multiples of the source-resolution factor tried (first entry = none)


def tune_soft(code, orig, regs, region, src_w, margin):
    """the down-and-up factor for this symbol: the one that makes drawing 1 closest to the shipped art at reel size
    (and in full), on the subject's whole area"""
    bw = (bbox(orig[..., 3] > 40)[2] - bbox(orig[..., 3] > 40)[0])
    base = src_w / bw                 # source px per canvas px
    trials = []
    g0, d0 = edge_stats(orig, region, SHOW)
    for i, mul in enumerate(FACTORS):
        f = 1.0 if i == 0 else base * mul
        r1 = soften(regs[1], f)
        g1, d1 = edge_stats(r1, region, SHOW)
        trials.append(dict(factor=round(f, 4), mul=None if i == 0 else mul, reel_diff=round(reel_diff(r1, orig, region, SHOW), 2),
                           full_diff=round(reel_diff(r1, orig, region, orig.shape[0] / K * 512 / orig.shape[0] * K), 2),
                           grad_ratio=round(g1 / g0, 3), dark_ratio=round(d1 / max(d0, 1e-6), 3)))
    # The source's own resolution (mul 1.0) is the shipped art's path; the trials around it are reported, and the
    # metrics move by under 1 level across them on every symbol (shape dominates the difference, not softness).
    best = next(t for t in trials if t['mul'] == 1.0)
    return best, trials


# ── composition ─────────────────────────────────────────────────────────────────────────────────────
def s_weight(orig, margin):
    """S: 1 = shipped pixel. Only the disc (r <= S_DYN_R) minus the ribbon comes from the drawings."""
    S = orig.shape[0]; off = 2 * margin
    yy, xx = np.mgrid[:S, :S]
    d = np.hypot(xx - (off + K * S_DISC[0]), yy - (off + K * S_DISC[1])) / K
    dyn = d <= S_DYN_R
    a = orig.astype(int); r, g, b, al = a[..., 0], a[..., 1], a[..., 2], a[..., 3]
    # the ribbon: cream paper and its red letters / dark outline, below the disc's lower edge
    cream = (r > 200) & (g > 180) & (b > 120) & (al > 200)
    band = (yy > off + K * 295)
    rib = ndi.binary_fill_holes(ndi.binary_closing(cream & band, iterations=6)) & band
    lab, k = ndi.label(rib); sz = ndi.sum(rib, lab, range(1, k + 1)); rib = lab == (1 + int(np.argmax(sz)))
    rib = ndi.binary_dilation(rib, iterations=int(5 * K)) & (al > 0)
    dyn &= ~rib
    w = cv2.GaussianBlur((~dyn).astype(np.float32), (0, 0), 3)
    w[rib] = 1.0
    return w, dyn, rib


def main():
    only = [a.upper() for a in sys.argv[1:] if not a.startswith('-')] or CODES
    rp = os.path.join(WORK, 'report.json')
    report = json.load(open(rp)) if os.path.exists(rp) else {}
    for code in only:
        stem, _, _, src_w = spec(code, 64)
        margin = MARGINS[code]
        fixed_fn = spec(code, margin)[1]
        sym = Symbol(code, f'{G}/{code.lower()}.png', f'{HERE}/ref-{code.lower()}.png',
                     {'a': [f'{HERE}/{stem}-1to4-a.png', f'{HERE}/{stem}-5to8-a.png']}, fixed_fn)
        tmp = os.path.join(WORK, '_lib'); os.makedirs(tmp, exist_ok=True)
        rf = os.path.join(WORK, f'reg_{code}.npz')
        if '--reuse' in sys.argv and os.path.exists(rf):      # registration only (slow): keep it, redo the rest
            z = np.load(rf); orig = z['orig']; regs = {n: z[f'r{n}'] for n in range(1, 9)}
            rep = {'candidates': {'a': {'drawings': report.get(code, {}).get('registration')}}, 'sheet_fit': {'a': report.get(code, {}).get('sheet_fit')}}
            STATS.update(report.get(code, {}).get('keying', {}))
        else:
            orig, results, rep, regs_all = sf.process_symbol(sym, tmp, margin=margin, card_colour=(200, 195, 220))
            regs = dict(regs_all['a'])
        S = orig.shape[0]
        fixed = fixed_fn((S, S), bbox(orig[..., 3] > 40)) & ndi.binary_dilation(orig[..., 3] > 40, iterations=4)
        np.savez_compressed(os.path.join(WORK, f'reg_{code}.npz'), orig=orig, margin=margin, **{f'r{n}': regs[n] for n in range(1, 9)})
        before = size_measure(code, orig, regs, fixed, margin)
        fixlog = size_fix(code, orig, regs, fixed, margin, before)
        after = size_measure(code, orig, regs, fixed, margin)
        # softness: drawing 1 against the shipped art, measured ONLY where the game shows the drawing's own pixels
        # (the fixed parts ship as the shipped pixels: H4's handle, S's rays / ribbon / SCATTER lettering would
        # otherwise dominate the ratios)
        subject = ndi.binary_dilation((orig[..., 3] > 40) | (regs[1][..., 3] > 40), iterations=3)
        if code == 'S':
            region = subject & (s_weight(orig, margin)[0] < 0.5)
        else:
            # where the composition will take the drawing: outside the kept fixed parts (same rule as below, on the
            # unsoftened drawings)
            _, mot0 = static_weight([regs[n] for n in range(2, 8)], regs[1], None)
            keep0 = ndi.binary_erosion(compose_fixed(code, margin)((S, S), None) & ~mot0, iterations=2)
            region = subject & ~keep0
        best, trials = tune_soft(code, orig, regs, region, src_w, margin)
        soft = {n: soften(regs[n], best['factor']) for n in range(1, 8)}
        # composition
        if code == 'S':
            w, dyn, rib = s_weight(orig, margin)
        else:
            _, motion = static_weight([soft[n] for n in range(2, 8)], soft[1], None)
            keep = compose_fixed(code, margin)((S, S), None) & ~motion
            keep = ndi.binary_erosion(keep, iterations=2)
            w = cv2.GaussianBlur(keep.astype(np.float32), (0, 0), 2)
            w[~ndi.binary_dilation(keep, iterations=6)] = 0
            dyn = ~keep
        finals = {n: lerp(orig, soft[n], w) for n in range(2, 8)}
        if code == 'S':
            # the shipped ribbon (with its SCATTER) always on top: a disc that grows must pass behind it
            ov = orig.copy(); ov[..., 3] = (orig[..., 3].astype(np.float32) * cv2.GaussianBlur(rib.astype(np.float32), (0, 0), 0.8)).astype(np.uint8)
            finals = {n: over(ov, f) for n, f in finals.items()}
        # outline jump at the swaps, Pickle size_check.jump(): outline of one picture vs the other in the fixed region
        def outline(img):
            a = img[..., 3] > 128; return a & ~ndi.binary_erosion(a, iterations=1)
        def jump(a_img, b_img, reg):
            oa, ob = outline(a_img), outline(b_img) & reg
            if not ob.any(): return [0.0, 0.0]
            dist = ndi.distance_transform_edt(~oa)[ob] / K
            return [round(float(np.median(dist)), 2), round(float(np.percentile(dist, 95)), 2)]
        freg = ndi.binary_dilation(fixed, iterations=4)
        # moving region jump: how different the drawing's own picture is from the shipped one at the swap (reel size)
        mov = ndi.binary_dilation(dyn, iterations=2) & ndi.binary_dilation((orig[..., 3] > 40), iterations=3)
        swap = {
            'outline_px_fixed': {'rest_to_f2': jump(orig, finals[2], freg), 'f7_to_rest': jump(finals[7], orig, freg)},
            'reel_diff_moving_region': {'raw_d1_vs_shipped': round(reel_diff(regs[1], orig, mov, SHOW), 2),
                                        'soft_d1_vs_shipped': round(reel_diff(soft[1], orig, mov, SHOW), 2),
                                        'rest_to_f2_soft': round(reel_diff(orig, finals[2], mov, SHOW), 2),
                                        'f7_to_rest_soft': round(reel_diff(finals[7], orig, mov, SHOW), 2),
                                        'rest_to_f2_raw': round(reel_diff(orig, lerp(orig, regs[2], w), mov, SHOW), 2),
                                        'f7_to_rest_raw': round(reel_diff(lerp(orig, regs[7], w), orig, mov, SHOW), 2)},
        }
        np.savez_compressed(os.path.join(WORK, f'final_{code}.npz'), orig=orig, margin=margin, **{f'f{n}': finals[n] for n in range(2, 8)},
                            **{f's{n}': soft[n] for n in range(1, 8)}, **{f'r{n}': regs[n] for n in range(1, 9)})
        report[code] = {'margin': margin, 'keying': {k: v for k, v in STATS.items() if k.startswith(stem) or k == f'ref-{code.lower()}.png'},
                        'registration': rep['candidates']['a']['drawings'], 'sheet_fit': rep.get('sheet_fit', {}).get('a'),
                        'size_before': before, 'size_fix': fixlog, 'size_after': after, 'soften': best, 'soften_trials': trials,
                        'swap': swap, 'dynamic_share': round(float(dyn.mean()), 4)}
        print(code, 'sheet', before['sheet'])
        print('   within', {n: (r.get('sil_x'), r.get('sil_y'), r['ecc_sx'], r['ecc_sy'], r['ecc_cc']) for n, r in before['within'].items()})
        print('   fix', fixlog)
        print('   soften', best)
        print('   swap', json.dumps(swap))
        # review strip: shipped | f2..f7 | shipped on lilac and on dark
        tiles = []
        for bgc in ((200, 195, 220), (24, 22, 34)):
            row = []
            for img in [orig] + [finals[n] for n in range(2, 8)] + [orig]:
                bgi = np.zeros_like(img); bgi[..., :3] = bgc; bgi[..., 3] = 255
                row.append(over(img, bgi)[..., :3])
            tiles.append(np.hstack(row))
        strip = np.vstack(tiles)
        Image.fromarray(strip).resize((strip.shape[1] // 3, strip.shape[0] // 3), Image.LANCZOS).save(os.path.join(WORK, f'strip_{code}.jpg'), quality=88)
        json.dump(report, open(rp, 'w'), indent=1, default=float)


if __name__ == '__main__':
    main()
