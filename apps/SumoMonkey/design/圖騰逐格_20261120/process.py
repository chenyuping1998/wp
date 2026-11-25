# -*- coding: utf-8 -*-
"""Sumo Monkey: register, size-check and compose the seven symbols' frame acts (candidate a).

    /Applications/anaconda3/bin/python3 process.py register H1      # -> work/reg_H1.npz, work/onion_H1.jpg
    /Applications/anaconda3/bin/python3 process.py compose H1       # -> work/final_H1.npz, work/strip_H1.jpg
    /Applications/anaconda3/bin/python3 process.py all H1           # both
    (one symbol per run: an 8 GB machine, another build may be running)

Copied from Hypno Monkey's process.py (wp-hypno/apps/HypnoMonkey/design/圖騰逐格_20261120, itself from Pickle Panic's),
with what differs here:

  registration  done here, not by symbol_frames.process_symbol(): the library places every drawing at ONE uniform
                scale, and three of these sheets are drawn squeezed on one axis (H2 and S about 0.83 wide, H3 about
                0.8 wide for its height). Per sheet: the REST drawing (1 on the 1-4 sheet, 8 on the 5-8 sheet) is fitted
                onto the shipped art by sx, sy, a small rotation and a shift (soft IoU of the whole silhouette and of
                the fixed parts, seeded from the per-axis box ratio). The same transform, with each drawing's own place
                on the sheet, goes to all four columns; each of the other three is then nudged by a translation on the
                fixed parts only (the generator does not centre every column the same). Then a per-drawing size check
                on the fixed parts (opaque extent + ECC affine, per axis); corrected only where both say > 2 %.
  P             a rigid plate with no fixed part: placed by the sheet (same camera), x centred on the rest drawing.
                Its inner field is fitted with an ellipse per drawing for the SackBadge table (work/badge_P.json).
  H1-H4         registered against the CUT-OUT h{n}.png (what the generator was given); export_game_frames.py pastes
                every drawing back on the paper card exactly the way design/sumo_frame_high_symbols.py made the tile.
  composition   no `shipped + (drawing - rest)` (it leaves a ghost of the old outline). Shipped pixels only in the
                declared fixed parts where no drawing moves (and the parts that must lie ON TOP: H3's staff and tassel,
                W's WILD strip, S's gate / rope / tassels); everywhere else the drawing. export_game_frames.py then
                applies on_shipped(): the shipped file's own pixels only where the frame equals the resting art.
  lettering     W: the strip with WILD is a fixed part (shipped pixels, on top). S: the shipped FS is cut to the part
                of the scroll still hanging in each drawing (nothing on the fully rolled drawing 5).
"""
import os, sys, json
import numpy as np, cv2
from PIL import Image
from scipy import ndimage as ndi
from scipy.optimize import minimize
sys.path.insert(0, '/Users/stone/stake-engine/wp/.claude/skills/game-reskin/scripts')
import frame_anim
from symbol_frames import bbox, ecc, warp, compose, static_weight, lerp, over, gray

HERE = os.path.dirname(os.path.abspath(__file__)); WORK = os.path.join(HERE, 'work'); os.makedirs(WORK, exist_ok=True)
APP = os.path.dirname(os.path.dirname(HERE))
G = os.path.join(APP, 'static/assets/sprites/sumoSymbols')
QA = os.path.join(APP, 'design/qa/1120-symbol-frames'); os.makedirs(QA, exist_ok=True)
K = 1.5                       # working-canvas px per 512-art px
TOL = 0.02
STEMS = {'H1': 'h1-trophy-pop', 'H2': 'h2-belt-unroll', 'H3': 'h3-fan-turn', 'H4': 'h4-zori-stamp',
         'W': 'w-wild-kiai', 'S': 's-torii-scroll', 'P': 'p-plate-wobble'}
MARGINS = {'H1': 192, 'H2': 192, 'H4': 192, 'W': 128, 'H3': 64, 'S': 64, 'P': 64}
CAND = os.environ.get('SUMO_CAND', 'a')


# ── keying (Pickle prep_frames.py / Hypno process.py: frame_anim.key + enclosed pockets + de-tint) ─────────────
def tint_of(rgba):
    a = rgba.astype(np.int32); return np.minimum(a[..., 0], a[..., 2]) - a[..., 1]


def pockets(rgba):
    mag = (tint_of(rgba) > 90) & (rgba[..., 3] > 0)
    lab, k = ndi.label(mag); out = rgba.copy(); n = 0
    if k:
        sizes = ndi.sum(mag, lab, range(1, k + 1))
        big = np.isin(lab, [i + 1 for i, s in enumerate(sizes) if s >= 6])
        big = ndi.binary_dilation(big, iterations=1) & (rgba[..., 3] > 0)
        n = int(big.sum()); out[big] = 0
    return out, n


def detint(rgba):
    tint = (tint_of(rgba) > 25) & (rgba[..., 3] > 0); n = int(tint.sum())
    if not n: return rgba, 0
    clean = (rgba[..., 3] > 200) & ~tint
    _, (iy, ix) = ndi.distance_transform_edt(~clean, return_indices=True)
    out = rgba.copy(); out[tint, :3] = rgba[iy[tint], ix[tint], :3]
    return out, n


def key_sheet(path):
    k = frame_anim.key(path)
    k, p = pockets(k); k, t = detint(k)
    return k, {'pocket_px': p, 'tinted_px': t, 'residue_after': int(((tint_of(k) > 25) & (k[..., 3] > 20)).sum())}


def split_sheet(path, n=4):
    """symbol_frames.split_columns, keeping each crop's place on the sheet: [(crop, (x0, y0))]"""
    a, stats = key_sheet(path); vis = a[..., 3] > 20; h, w = vis.shape
    cover = ndi.uniform_filter1d(vis.sum(0).astype(float), 5)
    cuts = [0]
    for i in range(1, n):
        c = int(w * i / n); r = int(w * 0.09)
        cuts.append(c - r + int(np.argmin(cover[c - r:c + r])))
    cuts.append(w)
    out = []
    for i in range(n):
        part = a[:, cuts[i]:cuts[i + 1]].copy()
        lab, k = ndi.label(part[..., 3] > 20)
        if k > 1:
            sizes = ndi.sum(part[..., 3] > 20, lab, range(1, k + 1)); big = 1 + int(np.argmax(sizes))
            sl = ndi.find_objects(lab); bx = sl[big - 1][1]; wp = part.shape[1]
            for j in range(1, k + 1):
                s = sl[j - 1][1]
                at_cut = s.start <= 2 or s.stop >= wp - 2
                apart = s.stop < bx.start - 4 or s.start > bx.stop + 4
                if j != big and sizes[j - 1] < 0.3 * sizes[big - 1] and (at_cut or (apart and sizes[j - 1] < 0.02 * sizes[big - 1])):
                    part[lab == j] = 0
        x0, y0, x1, y1 = bbox(part[..., 3] > 20)
        # place within its own quarter of the sheet (the columns are a fixed grid of w / n)
        out.append((part[y0:y1, x0:x1], (cuts[i] + x0 - i * w / n, y0), (x0 <= 1 and i > 0) or (x1 >= part.shape[1] - 1 and i < n - 1)))
    return out, stats


# ── geometry in art px (the 512 px shipped art) ───────────────────────────────────────────────────────────────
class Geo:
    def __init__(self, margin):
        self.m = margin; self.off = 2 * margin; self.S = int(768 + 4 * margin)

    def c(self, v): return self.off + K * v

    def rects(self, *boxes):
        m = np.zeros((self.S, self.S), bool)
        for x0, y0, x1, y1 in boxes:
            m[int(self.c(y0)):int(self.c(y1)), int(self.c(x0)):int(self.c(x1))] = True
        return m

    def ring(self, cx, cy, r0, r1):
        yy, xx = np.mgrid[:self.S, :self.S]
        d = np.hypot(xx - self.c(cx), yy - self.c(cy)) / K
        return (d >= r0) & (d <= r1)

    def line(self, p0, p1, width):
        m = np.zeros((self.S, self.S), np.uint8)
        cv2.line(m, (int(self.c(p0[0])), int(self.c(p0[1]))), (int(self.c(p1[0])), int(self.c(p1[1]))), 1, int(width * K))
        return m.astype(bool)


def shipped_png(code):
    return f'{G}/{code.lower()}.png'          # H1-H4: the cut-out h{n}.png the tile is made from


def canvas_orig(code, geo):
    im = np.asarray(Image.open(shipped_png(code)).convert('RGBA')).astype(np.float32)
    im[..., :3] *= im[..., 3:4] / 255
    big = cv2.resize(im, (768, 768), interpolation=cv2.INTER_CUBIC).clip(0, 255)
    a = big[..., 3:4]; big[..., :3] = np.where(a > 0, big[..., :3] * 255 / np.maximum(a, 1e-6), 0)
    out = np.zeros((geo.S, geo.S, 4), np.uint8)
    out[geo.off:geo.off + 768, geo.off:geo.off + 768] = big.round().clip(0, 255).astype(np.uint8)
    return out


# Per symbol (art px of the shipped art; see design/qa/1120-symbol-frames/work/shipped_grid.png):
#   reg    fixed parts used to fit and place the drawings
#   keep   shipped pixels kept where no drawing moves (feathered)
#   top    shipped pixels laid ON TOP of every drawing (parts that must never change or that cover the moving part)
#   sil    [(axis, mask)] opaque extent of a fixed part, per axis, for the size check
def spec(code, g):
    if code == 'H1':
        base = g.rects((150, 345, 362, 478)); tails = g.rects((52, 300, 150, 472), (350, 300, 458, 472))
        return dict(reg=base | tails, keep=base | tails | g.rects((60, 88, 150, 232), (360, 88, 455, 232)), top=None,
                    sil=[('x', g.rects((140, 430, 372, 480))), ('y', g.rects((52, 300, 150, 476)))])
    if code == 'H2':
        back = g.rects((14, 100, 175, 335)); fringe = g.rects((175, 340, 400, 422))
        return dict(reg=back | fringe, keep=back | fringe, top=None,
                    sil=[('x', g.rects((10, 330, 400, 425))), ('y', g.rects((14, 90, 140, 345)))])
    if code == 'H3':
        # the staff from knob centre (155, 52) to end-cap centre (310, 449), measured on h3.png (work/h3_ends_zoom.png)
        staff = g.line(H3_SHIPPED_ENDS[0], H3_SHIPPED_ENDS[1], 24) | g.ring(*H3_SHIPPED_ENDS[0], 0, 22) | g.ring(*H3_SHIPPED_ENDS[1], 0, 26)
        tassel = g.rects((300, 360, 460, 482))
        # the generator did not keep the staff at one angle (drawing 4 stands ~12 deg steeper): each drawing is turned
        # about the grip onto the shipped staff (rot_search), the fan turns with it
        return dict(reg=staff | tassel, keep=staff | tassel, top=staff | tassel, tassel_zone=tassel,
                    sil=[('x', tassel), ('y', staff)])
    if code == 'H4':
        back = g.rects((30, 80, 200, 300))
        return dict(reg=back, keep=back, top=None, sil=[('x', g.rects((26, 150, 140, 260))), ('y', g.rects((60, 70, 150, 200)))])
    if code == 'W':
        ring = g.ring(242, 260, 188, 222) & ~g.rects((150, 0, 340, 150))
        strip = g.rects((58, 342, 446, 482))
        return dict(reg=ring | strip, keep=ring | strip, top='strip', strip_rect=(58, 342, 446, 482),
                    sil=[('x', g.rects((0, 220, 512, 300))), ('y', g.rects((200, 300, 290, 482)))])
    if code == 'S':
        dyn = g.rects((166, 198, 348, 466))   # the scroll and its bottom roll (the roll overhangs the paper)
        return dict(reg=~dyn, keep=~dyn, top=None, dyn=dyn,
                    sil=[('x', g.rects((20, 50, 492, 130))), ('y', g.rects((86, 40, 172, 460)))])
    if code == 'P':
        return dict(reg=None, keep=None, top=None, sil=[])
    raise KeyError(code)


def extent(img, axis, mask):
    a = (img[..., 3] > 128) & mask
    idx = np.where(a.any(0 if axis == 'x' else 1))[0]
    return float(idx.max() - idx.min() + 1) if len(idx) else 0.0


def affine_about(c, sx, sy, rot, tx, ty):
    cx, cy = c; ca, sa = np.cos(rot), np.sin(rot)
    A = np.array([[ca * sx, -sa * sy], [sa * sx, ca * sy]])
    t = np.array([cx, cy]) - A @ np.array([cx, cy]) + np.array([tx, ty])
    return np.hstack([A, t[:, None]]).astype(np.float32)


def fit_rest(orig, crop, fixed, geo):
    """crop -> canvas: box-to-box per axis, then sx, sy, rot, shift by soft IoU (whole + fixed), quarter resolution"""
    S = geo.S
    ob = bbox(orig[..., 3] > 128); h, w = crop.shape[:2]
    ch = bbox(crop[..., 3] > 128)
    sx0 = (ob[2] - ob[0]) / (ch[2] - ch[0]); sy0 = (ob[3] - ob[1]) / (ch[3] - ch[1])
    M0 = np.array([[sx0, 0, (ob[0] + ob[2]) / 2 - sx0 * (ch[0] + ch[2]) / 2], [0, sy0, (ob[1] + ob[3]) / 2 - sy0 * (ch[1] + ch[3]) / 2]], np.float32)
    q = 4
    tgt = cv2.resize(orig[..., 3].astype(np.float32) / 255, (S // q, S // q), interpolation=cv2.INTER_AREA)
    src0 = warp(crop, M0, (S, S))
    src = cv2.resize(src0[..., 3].astype(np.float32) / 255, (S // q, S // q), interpolation=cv2.INTER_AREA)
    fz = None if fixed is None else cv2.resize(ndi.binary_dilation(fixed, iterations=6).astype(np.float32), (S // q, S // q), interpolation=cv2.INTER_AREA) > 0.5
    ys, xs = np.where(tgt > 0.5); c = (float(xs.mean()), float(ys.mean()))
    def cost(v):
        sx, sy, rot, tx, ty = v
        if not (0.85 < sx < 1.18 and 0.85 < sy < 1.18 and abs(rot) < np.radians(12)): return 1.0
        m = cv2.warpAffine(src, affine_about(c, sx, sy, rot, tx, ty), (S // q, S // q), flags=cv2.INTER_LINEAR)
        whole = np.minimum(m, tgt).sum() / max(np.maximum(m, tgt).sum(), 1e-6)
        if fz is None: return 1 - whole
        part = np.minimum(m, tgt)[fz].sum() / max(np.maximum(m, tgt)[fz].sum(), 1e-6)
        return 1 - 0.5 * (whole + part)
    v0 = np.array([1, 1, 0, 0, 0], float)
    r = minimize(cost, v0, method='Nelder-Mead', options=dict(xatol=1e-4, fatol=1e-6, maxiter=1500,
                 initial_simplex=[v0] + [v0 + d for d in np.diag([0.03, 0.03, 0.03, 2, 2])]))
    sx, sy, rot, tx, ty = r.x
    A = affine_about((c[0] * q, c[1] * q), sx, sy, rot, tx * q, ty * q)
    M = compose(A, M0)
    info = dict(box_sx=round(float(sx0 / (1)), 4), box_sy=round(float(sy0), 4), sx=round(float(M[0, 0]), 4), sy=round(float(M[1, 1]), 4),
                fit_sx=round(float(sx), 4), fit_sy=round(float(sy), 4), rot_deg=round(float(np.degrees(rot)), 2),
                shift_art_px=[round(float(tx * q / K), 1), round(float(ty * q / K), 1)],
                iou_box=round(1 - float(cost(v0)), 4), iou_fit=round(1 - float(r.fun), 4))
    return M, info


def masked_shift(ref, moved, mask, search=48):
    """translation that lays `moved` best on `ref` under `mask` (masked squared difference on grey, then ECC polish)"""
    ys, xs = np.where(mask); x0, y0, x1, y1 = xs.min(), ys.min(), xs.max() + 1, ys.max() + 1
    T = gray(ref)[y0:y1, x0:x1].astype(np.float32); Tm = mask[y0:y1, x0:x1].astype(np.uint8) * 255
    G2 = gray(moved).astype(np.float32)
    X0, Y0 = max(0, x0 - search), max(0, y0 - search)
    win = G2[Y0:min(G2.shape[0], y1 + search), X0:min(G2.shape[1], x1 + search)]
    res = cv2.matchTemplate(win, T, cv2.TM_SQDIFF, mask=Tm); res[~np.isfinite(res)] = np.inf
    _, _, loc, _ = cv2.minMaxLoc(res)
    dx, dy = x0 - (X0 + loc[0]), y0 - (Y0 + loc[1])
    return float(dx), float(dy)


def ecc_scale(ref, d, m):
    Wm, cc = ecc(ref, d, m, cv2.MOTION_AFFINE)
    if cc <= 0: return 1.0, 1.0, cc
    A = np.linalg.inv(Wm[:2, :2].astype(np.float64))
    return float(np.hypot(A[0, 0], A[1, 0])), float(np.hypot(A[0, 1], A[1, 1])), float(cc)


def agree(a, b):
    if a is None or b is None or abs(a - 1) <= TOL or abs(b - 1) <= TOL or np.sign(a - 1) != np.sign(b - 1): return 1.0
    if abs(a - 1) > 0.08 or abs(b - 1) > 0.08: return 1.0      # beyond 8 % it is a pose or a mis-measure, not a size
    return float(1 / a)


# H3: the staff's two ends picked by eye on each drawing's crop (sheet px, work/h3_crops_grid.png, 50 px grid):
# (top knob centre, grip end-cap centre). The masked template match was pulled by the fan face around the staff.
H3_SHIPPED_ENDS = ((155, 52), (310, 449))
H3_ENDS = {1: ((120, 22), (298, 592)), 2: ((88, 22), (253, 592)), 3: ((38, 22), (197, 592)), 4: ((28, 22), (177, 592)),
           5: ((22, 28), (183, 583)), 6: ((30, 28), (183, 583)), 7: ((75, 28), (227, 583)), 8: ((120, 28), (270, 583))}


def similarity(src, dst):
    """2-point similarity transform (rotation, uniform scale, shift) taking src[i] to dst[i]"""
    (a, b), (c, d) = src, dst
    vs = np.subtract(b, a); vd = np.subtract(d, c)
    k = np.hypot(*vd) / np.hypot(*vs); th = np.arctan2(vd[1], vd[0]) - np.arctan2(vs[1], vs[0])
    R = k * np.array([[np.cos(th), -np.sin(th)], [np.sin(th), np.cos(th)]])
    t = np.array(c) - R @ np.array(a)
    return np.hstack([R, t[:, None]]).astype(np.float32), float(k), float(np.degrees(th))


def rot_place(ref, crop, Mn, fixed, pivot_canvas, S):
    """best rotation (about the pivot) + translation of a drawing onto `ref` under the fixed mask: coarse search of
    -16..16 deg, masked squared difference, then an ECC Euclidean polish. Returns (M, deg, cc)."""
    best = None
    for deg in np.arange(-24, 24.01, 1.0):
        R = cv2.getRotationMatrix2D(pivot_canvas, float(deg), 1.0).astype(np.float32)
        M = compose(R, Mn); img = warp(crop, M, (S, S))
        dx, dy = masked_shift(ref, img, fixed, search=140)
        M = compose(np.array([[1, 0, dx], [0, 1, dy]], np.float32), M); img = warp(crop, M, (S, S))
        d = float(((gray(img).astype(np.float32) - gray(ref).astype(np.float32)) ** 2)[fixed].mean())
        if best is None or d < best[0]: best = (d, M, deg)
    _, M, deg = best
    img = warp(crop, M, (S, S))
    W = np.eye(2, 3, dtype=np.float32)
    try:
        cc, W = cv2.findTransformECC(gray(ref), gray(img), W, cv2.MOTION_EUCLIDEAN,
                                     (cv2.TERM_CRITERIA_EPS | cv2.TERM_CRITERIA_COUNT, 200, 1e-6), fixed.astype(np.uint8) * 255, 5)
        Wi = cv2.invertAffineTransform(W)
        if cc > 0.5 and np.hypot(Wi[0, 2], Wi[1, 2]) < 10: M = compose(Wi, M)
    except cv2.error:
        cc = -1.0
    return M, float(deg), float(cc)


def register(code):
    margin = MARGINS[code]; geo = Geo(margin); S = geo.S
    orig = canvas_orig(code, geo)
    sp = spec(code, geo)
    near = ndi.binary_dilation(orig[..., 3] > 40, iterations=6)
    fixed = None if sp['reg'] is None else (sp['reg'] & near)
    rep = {'margin': margin, 'candidate': CAND, 'keying': {}, 'sheet_fit': {}, 'place': {}, 'clipped': {}}
    regs = {}; Ms = {}
    for si, half in enumerate(('1to4', '5to8')):
        path = os.path.join(HERE, f'{STEMS[code]}-{half}-{CAND}.png')
        crops, stats = split_sheet(path); rep['keying'][os.path.basename(path)] = stats
        nums = [1, 2, 3, 4] if si == 0 else [5, 6, 7, 8]
        ri = 0 if si == 0 else 3
        rest, roff, _ = crops[ri]
        M, info = fit_rest(orig, rest, fixed, geo)
        rep['sheet_fit'][f'sheet{nums[ri]}'] = info
        restimg = warp(rest, M, (S, S))
        for (crop, off, clipped), n in zip(crops, nums):
            rep['clipped'][n] = bool(clipped)
            Mn = compose(M, np.array([[1, 0, off[0] - roff[0]], [0, 1, off[1] - roff[1]]], np.float32))
            img = warp(crop, Mn, (S, S))
            if n != nums[ri] or code == 'H3':
                if code == 'H3':
                    # the sheet's own (per-axis) transform first, then the similarity that lays this drawing's staff
                    # ends on the SHIPPED staff's (the rest drawings too): the fan keeps the sheet's proportions; the
                    # shipped staff is drawn on top, and a drawn staff a few px off it showed as a second knob / grip
                    dst = [(geo.c(x), geo.c(y)) for x, y in H3_SHIPPED_ENDS]
                    srcp = [tuple((M[:, :2] @ np.array(p, float) + M[:, 2]).tolist()) for p in H3_ENDS[n]]
                    Sim, k, deg = similarity(srcp, dst)
                    Mn = compose(Sim, M)
                    img = warp(crop, Mn, (S, S))
                    rep['place'][n] = dict(staff_scale=round(k, 4), staff_turn_deg=round(deg, 2))
                elif fixed is not None and sp.get('rot_search'):
                    pm = sp['place'] & ndi.binary_dilation(orig[..., 3] > 40, iterations=6)
                    Mn, deg, cc = rot_place(restimg, crop, Mn, pm, (geo.c(sp['rot_search'][0]), geo.c(sp['rot_search'][1])), S)
                    img = warp(crop, Mn, (S, S))
                    rep['place'][n] = dict(rot_deg=deg, ecc=round(cc, 3))
                elif fixed is not None:
                    dx, dy = masked_shift(restimg, img, fixed)
                    T = np.array([[1, 0, dx], [0, 1, dy]], np.float32); Mn = compose(T, Mn); img = warp(crop, Mn, (S, S))
                    Wm, cc = ecc(restimg, img, fixed, cv2.MOTION_TRANSLATION)
                    if cc > 0.5 and np.hypot(Wm[0, 2], Wm[1, 2]) < 8:
                        Mn = compose(Wm, Mn); img = warp(crop, Mn, (S, S))
                    rep['place'][n] = dict(column_shift_art_px=[round(dx / K, 1), round(dy / K, 1)], ecc=round(float(cc), 3))
                else:   # P: same camera, the plate wobbles in place: x centred on the rest drawing, y as drawn
                    bx = bbox(img[..., 3] > 128); rb = bbox(restimg[..., 3] > 128)
                    dx = (rb[0] + rb[2]) / 2 - (bx[0] + bx[2]) / 2
                    Mn = compose(np.array([[1, 0, dx], [0, 1, 0]], np.float32), Mn); img = warp(crop, Mn, (S, S))
                    rep['place'][n] = dict(column_shift_art_px=[round(dx / K, 1), 0.0])
            regs[n] = img; Ms[n] = Mn
    # size check within a sheet, on the fixed parts, per axis (Hypno size_fix 'within')
    rep['within'] = {}
    if fixed is not None:
        cx, cy = [float(v.mean()) for v in np.where(fixed)[::-1]]
        for n in (2, 3, 4, 5, 6, 7):
            ref = regs[1] if n <= 4 else regs[8]
            sx, sy, cc = ecc_scale(ref, regs[n], ndi.binary_dilation(fixed, iterations=4))
            rec = dict(ecc_sx=round(sx, 4), ecc_sy=round(sy, 4), ecc_cc=round(cc, 3))
            for axis, m in sp['sil']:
                e0 = extent(ref, axis, m); rec[f'sil_{axis}'] = round(extent(regs[n], axis, m) / e0, 4) if e0 else None
            kx = agree(rec.get('sil_x'), sx) if cc > 0.6 and code != 'H3' else 1.0      # H3: placed by its staff ends
            ky = agree(rec.get('sil_y'), sy) if cc > 0.6 and code != 'H3' else 1.0
            if (kx, ky) != (1.0, 1.0):
                Mk = np.array([[kx, 0, cx - kx * cx], [0, ky, cy - ky * cy]], np.float32)
                img = warp(regs[n], Mk, (S, S))
                dx, dy = masked_shift(ref, img, fixed)
                regs[n] = warp(img, np.array([[1, 0, dx], [0, 1, dy]], np.float32), (S, S))
                rec['corrected'] = [round(kx, 4), round(ky, 4)]
                sx2, sy2, cc2 = ecc_scale(ref, regs[n], ndi.binary_dilation(fixed, iterations=4))
                rec['after'] = dict(ecc_sx=round(sx2, 4), ecc_sy=round(sy2, 4))
                for axis, m in sp['sil']:
                    e0 = extent(ref, axis, m); rec['after'][f'sil_{axis}'] = round(extent(regs[n], axis, m) / e0, 4) if e0 else None
            # fixed-part placement against the shipped art (art px): grey difference and centroid of the fixed alpha
            rec['fixed_diff_vs_shipped'] = round(float(np.abs(gray(regs[n]).astype(int) - gray(orig).astype(int))[fixed].mean()), 2)
            rep['within'][n] = rec
        for n in (1, 8):
            rep['within'][n] = dict(fixed_diff_vs_shipped=round(float(np.abs(gray(regs[n]).astype(int) - gray(orig).astype(int))[fixed].mean()), 2))
    edge = max(max(int(regs[n][..., 3][[0, -1], :].max()), int(regs[n][..., 3][:, [0, -1]].max())) for n in regs)
    rep['working_canvas_edge_alpha'] = edge
    np.savez_compressed(os.path.join(WORK, f'reg_{code}.npz'), orig=orig, margin=margin, **{f'r{n}': regs[n] for n in range(1, 9)})
    # onion strip: each registered drawing over the shipped art (shipped at 35 %) on grey
    tiles = []
    for n in range(1, 9):
        bg = np.zeros_like(orig); bg[..., :3] = 150; bg[..., 3] = 255
        ghost = orig.copy(); ghost[..., 3] = (ghost[..., 3] * 0.35).astype(np.uint8)
        t = over(regs[n], over(ghost, bg))[..., :3].copy()
        if fixed is not None:
            edge_m = fixed & ~ndi.binary_erosion(fixed, iterations=2); t[edge_m] = (255, 0, 0)
        tiles.append(t)
    strip = np.hstack(tiles)
    Image.fromarray(strip).resize((strip.shape[1] // 3, strip.shape[0] // 3), Image.LANCZOS).save(os.path.join(WORK, f'onion_{code}.jpg'), quality=86)
    return rep


# ── composition ─────────────────────────────────────────────────────────────────────────────────────────────
def strip_mask(orig, geo, rect):
    """W: the torn paper strip (cream) with its WILD letters, from the shipped pixels"""
    x0, y0, x1, y1 = rect
    a = orig.astype(int); r, g, b, al = a[..., 0], a[..., 1], a[..., 2], a[..., 3]
    zone = geo.rects(rect)
    cream = (r > 200) & (g > 190) & (b > 160) & (al > 200) & zone
    m = ndi.binary_fill_holes(ndi.binary_closing(cream, iterations=int(4 * K))) & zone
    lab, k = ndi.label(m); sz = ndi.sum(m, lab, range(1, k + 1)); m = lab == (1 + int(np.argmax(sz)))
    return ndi.binary_dilation(m, iterations=int(3 * K)) & (al > 0)


def fs_letters(orig, geo):
    """S: the FS lettering = where the shipped scroll differs from the blanked reference (ref-s.png), in the scroll"""
    ref = np.asarray(Image.open(os.path.join(HERE, 'ref-s.png')).convert('RGB')).astype(np.float32)
    ref = cv2.resize(ref, (768, 768), interpolation=cv2.INTER_AREA)
    full = np.zeros((geo.S, geo.S, 3), np.float32); full[geo.off:geo.off + 768, geo.off:geo.off + 768] = ref
    d = np.abs(full - orig[..., :3].astype(np.float32)).max(-1)
    zone = geo.rects((190, 230, 330, 420))
    lum = orig[..., :3].astype(np.float32).mean(-1)
    m = (d > 60) & zone & (lum < 150)
    m = ndi.binary_opening(m, iterations=1)
    lab, k = ndi.label(m); sz = ndi.sum(m, lab, range(1, k + 1)); m = np.isin(lab, [i + 1 for i, s in enumerate(sz) if s > 40])
    return ndi.binary_dilation(m, iterations=2) & zone


def paper_visible(img, geo):
    """S: the flat part of the hanging scroll in this drawing: the cream paper below the rope and ABOVE the roll's top
    edge (the first dark horizontal line running across the scroll below its top). Returns (mask, roll_top_art_y)."""
    a = img.astype(int); r, g, b, al = a[..., 0], a[..., 1], a[..., 2], a[..., 3]
    x0, x1 = int(geo.c(215)), int(geo.c(300))
    lum = (r + g + b) / 3
    dark_rows = ((lum[:, x0:x1] < 110) & (al[:, x0:x1] > 128)).mean(1)
    top = int(geo.c(222)); bot = int(geo.c(452))
    roll = bot
    for y in range(top, bot):
        if dark_rows[y] > 0.55:
            roll = y; break
    cream = (r > 185) & (g > 170) & (b > 130) & (al > 200)
    m = cream & geo.rects((176, 198, 340, 452))
    m[roll - int(3 * K):] = False
    m = ndi.binary_closing(m, iterations=3)
    return m, round((roll - geo.off) / K, 1)


S_NO_LETTERS = (4, 5)      # S drawings shown without the FS lettering
QS = np.linspace(0, 100, 21)
SHOW = 160        # px the 512 art is drawn at on a 1920x1080 desktop (H 168, W/S/P 148): COMPUTED, not measured (export_game_frames.py)


def reel_diff(a, b, region):
    def small(x):
        f = x.astype(np.float32); f[..., :3] *= f[..., 3:4] / 255
        s = int(round(x.shape[0] / K / 512 * SHOW)); return cv2.resize(f, (s, s), interpolation=cv2.INTER_AREA)
    A, B = small(a), small(b); s = A.shape[0]
    m = cv2.resize(region.astype(np.uint8), (s, s), interpolation=cv2.INTER_NEAREST) > 0
    return round(float(np.abs(A - B).max(-1)[m].mean()), 2)


def colour_lut(rest, ship, exclude=None):
    a = (rest[..., 3] > 220); b = (ship[..., 3] > 220)
    if exclude is not None: a &= ~exclude; b &= ~exclude
    a = ndi.binary_erosion(a, iterations=3); b = ndi.binary_erosion(b, iterations=3)
    lut = np.zeros((3, 256), np.float32); before = []; after = []
    for c in range(3):
        qa = np.percentile(rest[..., c][a], QS); qb = np.percentile(ship[..., c][b], QS)
        qa = np.maximum.accumulate(qa + np.arange(len(qa)) * 1e-3)
        lut[c] = np.interp(np.arange(256), qa, qb)
        before.append(round(float(np.median(rest[..., c][a]) - np.median(ship[..., c][b])), 1))
        after.append(round(float(np.median(lut[c][rest[..., c][a]]) - np.median(ship[..., c][b])), 1))
    return lut, before, after


def apply_lut(img, lut):
    out = img.copy()
    for c in range(3): out[..., c] = lut[c][img[..., c]].round().clip(0, 255).astype(np.uint8)
    return out


def compose_symbol(code):
    z = np.load(os.path.join(WORK, f'reg_{code}.npz'))
    orig = z['orig']; margin = int(z['margin']); geo = Geo(margin); S = geo.S
    regs = {n: z[f'r{n}'] for n in range(1, 9)}
    sp = spec(code, geo)
    info = {}
    finals = {}
    near = ndi.binary_dilation(orig[..., 3] > 40, iterations=6)
    # colour (pit 14): the generator's paper, silver and ink drift a few levels from the shipped art; each sheet's
    # drawings are pulled to the shipped colours by matching the rest drawing's per-channel quantiles to the shipped
    # art's (the whole subject: robust to the small misregistration a pixel-wise fit would suffer from)
    if os.environ.get('SUMO_COLOR', '1') == '1':
        info['colour'] = {}; luts = {}
        # W's strip and S's scroll carry black lettering on the shipped art and none on the drawings (the order had
        # them blanked): left out of the comparison, or the ink would be read as a colour drift (review 11-20)
        excl = {'W': lambda: geo.rects((58, 342, 446, 482)), 'S': lambda: geo.rects((176, 198, 340, 450))}.get(code, lambda: None)()
        for rest_n in (1, 8):
            lut, before, after = colour_lut(regs[rest_n], orig, excl)
            # kept only if the rest drawings, mapped, are closer to the shipped art pixel by pixel at reel size (on the
            # subject, both sheets together so drawings 2-4 and 5-7 get the same treatment); a mapping that bends the
            # hues of a part the two pictures do not share is rejected
            subj = ndi.binary_erosion((orig[..., 3] > 200) & (regs[rest_n][..., 3] > 200), iterations=3)
            if excl is not None: subj &= ~excl
            d0 = reel_diff(regs[rest_n], orig, subj); d1 = reel_diff(apply_lut(regs[rest_n], lut), orig, subj)
            luts[rest_n] = lut
            info['colour'][f'sheet{rest_n}'] = dict(median_rgb_diff_before=before, after=after, reel_diff_before=d0, reel_diff_after=d1)
        use = sum(v['reel_diff_after'] for v in info['colour'].values()) < sum(v['reel_diff_before'] for v in info['colour'].values())
        info['colour']['applied'] = bool(use)
        if use:
            for rest_n, members in ((1, (1, 2, 3, 4)), (8, (5, 6, 7, 8))):
                for n in members: regs[n] = apply_lut(regs[n], luts[rest_n])
    if code == 'P':
        finals = {n: regs[n] for n in range(2, 8)}
    elif code == 'S':
        dyn = sp['dyn']
        w = cv2.GaussianBlur((~dyn).astype(np.float32), (0, 0), 2.5); w[ndi.binary_erosion(dyn, iterations=5)] = 0
        # the drawn scroll is ~4 % wider than the shipped one and sits ~3-6 px left of it (measured on the flat paper
        # at art y 300 / 360 on the rest drawings): fit it per sheet, x only, about the scroll, before composing
        def paper_span(img):
            spans = []
            for y in (300, 330, 360):
                a = img[int(geo.c(y))].astype(int); cr = (a[:, 0] > 185) & (a[:, 1] > 170) & (a[:, 2] > 130) & (a[:, 3] > 200)
                lo, hi = int(geo.c(176)), int(geo.c(340)); xs = np.where(cr[lo:hi])[0] + lo
                spans.append((xs.min(), xs.max()))
            return np.median([v[0] for v in spans]), np.median([v[1] for v in spans])
        s0, s1 = paper_span(orig); info['scroll_fit'] = {}
        for rest_n, members in ((1, (2, 3, 4)), (8, (5, 6, 7))):
            d0, d1 = paper_span(regs[rest_n]); kx = (s1 - s0) / (d1 - d0); cs, cd = (s0 + s1) / 2, (d0 + d1) / 2
            Mx = np.array([[kx, 0, cs - kx * cd], [0, 1, 0]], np.float32)
            for n in members + (rest_n,): regs[n] = warp(regs[n], Mx, (S, S))
            info['scroll_fit'][f'sheet{rest_n}'] = dict(kx=round(float(kx), 4), shift_art_px=round(float((cs - cd) / K), 1))
        letters = fs_letters(orig, geo)
        info['letters_px'] = int(letters.sum())
        info['roll_top_art_y'] = {}; info['letters_kept_share'] = {}
        for n in range(2, 8):
            f = lerp(orig, regs[n], w)
            paper, roll = paper_visible(regs[n], geo)
            keep = letters & paper
            # Stone 11-20: drawing 4 keeps no lettering at all (its 22 % sliver of FS read as an ink blot); 5 is rolled up
            if n in S_NO_LETTERS: keep = np.zeros_like(keep)
            info['roll_top_art_y'][n] = roll; info['letters_kept_share'][n] = round(float(keep.sum() / max(1, letters.sum())), 3)
            ov = orig.copy(); ov[..., 3] = (orig[..., 3].astype(np.float32) * cv2.GaussianBlur(keep.astype(np.float32), (0, 0), 0.7)).clip(0, 255).astype(np.uint8)
            finals[n] = over(ov, f)
    else:
        _, motion = static_weight([regs[n] for n in range(2, 8)], regs[1], None)
        keep = sp['keep'] & ~motion & near
        keep = ndi.binary_erosion(keep, iterations=2)
        w = cv2.GaussianBlur(keep.astype(np.float32), (0, 0), 2); w[~ndi.binary_dilation(keep, iterations=6)] = 0
        info['keep_share_of_subject'] = round(float(keep.sum() / max(1, (orig[..., 3] > 40).sum())), 3)
        top = None
        if sp['top'] == 'strip':
            top = strip_mask(orig, geo, sp['strip_rect'])
        elif sp['top'] is not None:
            top = sp['top'] & (orig[..., 3] > 0)
            if code == 'H3':      # not the fan's orange sun caught in the band beside the staff
                o = orig.astype(int); orange = (o[..., 0] > 150) & (o[..., 0] - o[..., 2] > 60) & (o[..., 1] < 150)
                top &= ~(orange & ~sp['tassel_zone'])
                # the orange cord wrapped round the grip (and its ink edge), below the fan
                cord = orange & geo.rects((250, 318, 350, 400))
                top |= ndi.binary_dilation(cord, iterations=int(3 * K)) & geo.rects((250, 318, 350, 400)) & (orig[..., 3] > 0) & ~(geo.rects((0, 0, 512, 335)) & ~orange)
        if code == 'H3':
            # below the fan only the staff, the cord and the tassel hang, all shipped pixels (drawn on top). The
            # generator hung its own tassel elsewhere in each drawing: drop the drawings' pixels there, or the strip
            # shows two tassels (work/strip_H3.jpg, first pass)
            below = geo.rects((0, 352, 512, 512)) & ~ndi.binary_dilation(sp['reg'] & ~sp['tassel_zone'], iterations=2)
            for n in range(2, 8):
                regs[n] = regs[n].copy(); regs[n][below] = 0
        for n in range(2, 8):
            f = lerp(orig, regs[n], w)
            if top is not None:
                ov = orig.copy(); ov[..., 3] = (orig[..., 3].astype(np.float32) * cv2.GaussianBlur(top.astype(np.float32), (0, 0), 0.8)).clip(0, 255).astype(np.uint8)
                f = over(ov, f)
            finals[n] = f
        if top is not None: info['top_px'] = int(top.sum())
    # detached fragments (review 11-20: a 38 px piece of ink left of H3's grip, cut off by the erase below the fan; a
    # faint 19 px sliver at W's strip end): every alpha island under 160 canvas px that is not a speck of the shipped
    # art's own is removed, with its faint fringe
    info['fragments_removed_px'] = {}
    ol, ok_ = ndi.label(orig[..., 3] > 8)
    osz = ndi.sum(orig[..., 3] > 8, ol, range(1, ok_ + 1)) if ok_ else []
    specks = np.isin(ol, [i + 1 for i in range(ok_) if osz[i] < 160])
    for n in finals:
        a = finals[n][..., 3] > 8
        lab, k = ndi.label(a)
        drop = []
        if k > 1:
            # a speck the shipped art has as a speck too stays (S has twelve 2 px dots of its own)
            sz = ndi.sum(a, lab, range(1, k + 1)); own = ndi.sum(a & specks, lab, range(1, k + 1))
            drop = [i + 1 for i in range(k) if sz[i] < 160 and own[i] < 0.5 * sz[i]]
        gone = np.isin(lab, drop) if drop else np.zeros_like(a)
        if gone.any():
            # with the faint fringe round it (alpha <= 8, not part of any kept island)
            gone = ndi.binary_dilation(gone, iterations=2) & ~((lab > 0) & ~np.isin(lab, drop))
            f = finals[n].copy(); f[gone] = 0; finals[n] = f
        info['fragments_removed_px'][n] = int(gone.sum())
    edge = max(max(int(finals[n][..., 3][[0, -1], :].max()), int(finals[n][..., 3][:, [0, -1]].max())) for n in finals)
    info['working_canvas_edge_alpha'] = edge
    np.savez_compressed(os.path.join(WORK, f'final_{code}.npz'), orig=orig, margin=margin, **{f'f{n}': finals[n] for n in range(2, 8)}, **{f'r{n}': regs[n] for n in (1, 8)})
    tiles = []
    for bgc in ((236, 230, 214), (34, 32, 36)):
        row = []
        for img in [orig] + [finals[n] for n in range(2, 8)] + [orig]:
            bgi = np.zeros_like(img); bgi[..., :3] = bgc; bgi[..., 3] = 255
            row.append(over(img, bgi)[..., :3])
        tiles.append(np.hstack(row))
    strip = np.vstack(tiles)
    Image.fromarray(strip).resize((strip.shape[1] // 3, strip.shape[0] // 3), Image.LANCZOS).save(os.path.join(WORK, f'strip_{code}.jpg'), quality=88)
    if code == 'P':
        info['badge'] = badge_table(orig, finals, geo)
        json.dump(info['badge'], open(os.path.join(WORK, 'badge_P.json'), 'w'), indent=1)
    return info


# ── P: the plate's inner field per drawing, for the SackBadge ────────────────────────────────────────────────
def inner_field(img, geo):
    """the cream inner field as an ellipse in art px: (cx, cy, half-width, half-height, angle deg)"""
    a = img.astype(int); r, g, b, al = a[..., 0], a[..., 1], a[..., 2], a[..., 3]
    cream = (r > 200) & (g > 188) & (b > 150) & (al > 200)
    zone = ndi.binary_erosion(al > 128, iterations=int(40 * K))
    m = ndi.binary_opening(cream & zone, iterations=2)
    lab, k = ndi.label(m); sz = ndi.sum(m, lab, range(1, k + 1)); m = lab == (1 + int(np.argmax(sz)))
    m = ndi.binary_fill_holes(m)
    cnts, _ = cv2.findContours(m.astype(np.uint8), cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE)
    c = max(cnts, key=cv2.contourArea)
    (ex, ey), (ew, eh), ang = cv2.fitEllipse(c)
    ys, xs = np.where(m)
    so = (al > 128).astype(np.uint8)
    oc = max(cv2.findContours(so, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE)[0], key=cv2.contourArea)
    (ox, oy), (ow, oh), oang = cv2.fitEllipse(oc)
    outer = dict(cx=(ox - geo.off) / K, cy=(oy - geo.off) / K, ew=ow / K, eh=oh / K, angle=float(oang))
    return dict(outer={k: round(v, 2) for k, v in outer.items()}, cx=round((ex - geo.off) / K, 2), cy=round((ey - geo.off) / K, 2), ew=round(ew / K, 2), eh=round(eh / K, 2), angle=round(float(ang), 1),
                box=[round((xs.min() - geo.off) / K, 1), round((ys.min() - geo.off) / K, 1), round((xs.max() + 1 - geo.off) / K, 1), round((ys.max() + 1 - geo.off) / K, 1)])


def badge_table(orig, finals, geo):
    """SackBadge (Symbol.svelte): 0.61 x 0.31 cell, centre 0.14 cell below the cell centre; the P sprite is 0.88 cell
    (SPECIAL_SYMBOL_SIZE) for its 512 art px, so 1 art px = 0.88 / 512 cell.

    The plate tilts like a coin: its inner field becomes an ellipse whose short axis is squashed (to 0.6) and turned
    (up to ~17 deg in drawing 4). The badge goes with it: same offset from the field centre along the short axis, that
    offset and the badge's own height squashed by the short-axis ratio, its width by the long-axis ratio, the whole
    turned by the tilt. Per drawing: dx, dy (cell), rot (rad), sx (along the badge's width), sy (along its height).
    Check: the badge rectangle's corners against the plate's outer ellipse (1.0 = on the rim). At rest the corners
    already reach 1.196 (the badge's round ends overhang the rim), so a drawing passes at <= rest + 0.03."""
    cell = 0.88 / 512
    by = 256 + 0.14 / cell
    bw, bh = 0.61 / cell, 0.31 / cell
    rest = inner_field(orig, geo)
    r_minor, r_major = min(rest['ew'], rest['eh']), max(rest['ew'], rest['eh'])
    d = by - rest['cy']
    def corners(cx, cy, rot, sx, sy, o):
        ca, sa = np.cos(rot), np.sin(rot); oa = np.radians(o['angle']); oc, os_ = np.cos(oa), np.sin(oa); worst = 0.0
        for u0 in (-bw / 2 * sx, bw / 2 * sx):
            for v0 in (-bh / 2 * sy, bh / 2 * sy):
                px = cx + u0 * ca - v0 * sa - o['cx']; py = cy + u0 * sa + v0 * ca - o['cy']
                u = (px * oc + py * os_) / (o['ew'] / 2); v = (-px * os_ + py * oc) / (o['eh'] / 2)
                worst = max(worst, float(np.hypot(u, v)))
        return round(worst, 3)
    out = {'rest': rest, 'rest_corner_in_plate': corners(256, by, 0.0, 1.0, 1.0, rest['outer']), 'drawings': {}}
    for n, f in finals.items():
        e = inner_field(f, geo)
        rot = np.radians(e['outer']['angle'] - 90)          # fitEllipse: the first (short, vertical at rest) axis' angle
        sy = min(e['ew'], e['eh']) / r_minor; sx = max(e['ew'], e['eh']) / r_major
        ox, oy = -np.sin(rot) * d * sy, np.cos(rot) * d * sy
        cx, cy = e['cx'] + ox, e['cy'] + oy
        out['drawings'][n] = dict(field=e, dx=round((cx - 256) * cell, 4), dy=round((cy - by) * cell, 4), rot=round(float(rot), 4),
                                  sx=round(float(sx), 4), sy=round(float(sy), 4), corner_in_plate=corners(cx, cy, rot, sx, sy, e['outer']))
    return out
def main():
    stage = sys.argv[1]; code = sys.argv[2].upper()
    rp = os.path.join(WORK, 'report.json')
    report = json.load(open(rp)) if os.path.exists(rp) else {}
    rec = report.get(code, {})
    if stage in ('register', 'all'):
        rec['register'] = register(code)
        print(code, json.dumps(rec['register']['sheet_fit']), 'edge', rec['register']['working_canvas_edge_alpha'])
        for n, v in rec['register']['within'].items(): print('  ', n, v)
    if stage in ('compose', 'all'):
        rec['compose'] = compose_symbol(code)
        print(code, 'compose', json.dumps({k: v for k, v in rec['compose'].items() if k != 'badge'}))
        if 'badge' in rec['compose']:
            for n, v in rec['compose']['badge']['drawings'].items(): print('  badge', n, {k: v[k] for k in ('dx', 'dy', 'sx', 'sy', 'corner_in_plate')})
    report[code] = rec
    json.dump(report, open(rp, 'w'), indent=1, default=float)


if __name__ == '__main__':
    main()
