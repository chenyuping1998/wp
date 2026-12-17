# -*- coding: utf-8 -*-
"""Symbol frame acts (house-rules C1b): turn the generator's sheets into game-ready drawings.

Used as a library by a small per-game driver (see new-games/bounty-blade/art/2026-11-19-symbol-frames/round2/process.py):

    from symbol_frames import Symbol, process
    process([Symbol(code='H2', game_png=..., ref_png=..., sheets={'a': [s1, s2], 'b': [...]}, per_sheet=4, fixed=rects(...))], out_dir)

What it does for each symbol and each candidate:
  1. split   every sheet into its drawings (cut at the emptiest column near each column boundary; touching drawings are fine)
  2. register each drawing onto the GAME's own art through the parts that never move (`fixed`): scale from the rest
             drawing of the same sheet, position by masked template match, then an ECC refinement on the fixed parts
  3. static   find the pixels no drawing ever changes; there the ORIGINAL art is used (the generator redraws everything
             a little differently, and a redrawn fixed part would boil), feathered into the drawings where things move
  4. overlay  put back what the game added on top of the art (letters, ribbons) when it sits in a moving area
  5. report   fixed-part difference per drawing, strips for review; the driver picks the candidate and exports

Canvas: the game's square symbol canvas (`game_size`, 384) at 2x, with `margin` px (at 1x) of room on every side.
Method and pitfalls: references/frame-animation.md 「圖騰也可以用」.
"""
import os, sys, json
from dataclasses import dataclass, field
import numpy as np, cv2
from PIL import Image
from scipy import ndimage as ndi

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from frame_anim import key  # magenta keying

K = 2
GREY = 128.0


# ── small helpers ────────────────────────────────────────────────────────────────────────────────
def load(path, mode='key'):
    """RGBA array. mode 'key': flat-magenta images are keyed; 'outer': only the magenta that reaches the image border is
    removed (whole framed cards: a magenta mohawk INSIDE a card must survive); 'opaque': nothing is removed."""
    im = Image.open(path)
    if im.mode == 'RGBA' and np.asarray(im)[..., 3].min() < 250:
        return np.asarray(im).copy()
    if mode == 'opaque':
        return np.asarray(im.convert('RGBA')).copy()
    if mode == 'outer':
        a = np.asarray(im.convert('RGBA')).copy(); r, g, b = [a[..., i].astype(int) for i in range(3)]
        mag = (r > 200) & (b > 200) & (g < 90)
        lab, k = ndi.label(mag)
        edge = np.unique(np.concatenate([lab[0], lab[-1], lab[:, 0], lab[:, -1]]))
        out = np.isin(lab, edge[edge > 0])
        out = ndi.binary_dilation(out, iterations=1) & (mag | ndi.binary_dilation(out, iterations=1))
        a[out] = 0
        return a
    return key(path)

def gray(rgba):
    a = rgba[..., 3:4].astype(np.float32) / 255
    rgb = rgba[..., :3].astype(np.float32) * a + GREY * (1 - a)
    return cv2.cvtColor(rgb.astype(np.uint8), cv2.COLOR_RGB2GRAY)

def warp(rgba, M, size):
    f = rgba.astype(np.float32); f[..., :3] *= f[..., 3:4] / 255
    out = cv2.warpAffine(f, M[:2].astype(np.float32), size, flags=cv2.INTER_AREA if abs(M[0, 0]) < 0.75 else cv2.INTER_LINEAR,
                         borderMode=cv2.BORDER_CONSTANT, borderValue=0)
    a = out[..., 3:4]
    out[..., :3] = np.where(a > 0, out[..., :3] * 255 / np.maximum(a, 1e-6), 0)
    return np.clip(out, 0, 255).astype(np.uint8)

def bbox(m):
    ys, xs = np.where(m); return int(xs.min()), int(ys.min()), int(xs.max()) + 1, int(ys.max()) + 1

def compose(B, A):
    A3 = np.vstack([A[:2], [0, 0, 1]]); B3 = np.vstack([B[:2], [0, 0, 1]])
    return (B3 @ A3)[:2].astype(np.float32)

def lerp(a, b, w):
    w = w[..., None]
    pa = a.astype(np.float32); pa[..., :3] *= pa[..., 3:4] / 255
    pb = b.astype(np.float32); pb[..., :3] *= pb[..., 3:4] / 255
    o = pa * w + pb * (1 - w)
    o[..., :3] = np.where(o[..., 3:4] > 0, o[..., :3] * 255 / np.maximum(o[..., 3:4], 1e-6), 0)
    return o.round().clip(0, 255).astype(np.uint8)

def over(top, bot):
    ta = top[..., 3:4].astype(np.float32) / 255; ba = bot[..., 3:4].astype(np.float32) / 255
    oa = ta + ba * (1 - ta)
    rgb = (top[..., :3] * ta + bot[..., :3] * ba * (1 - ta)) / np.maximum(oa, 1e-6)
    return np.dstack([rgb, oa * 255]).round().clip(0, 255).astype(np.uint8)

def ecc(tmpl, moved, mask, model=cv2.MOTION_AFFINE):
    W = np.eye(2, 3, dtype=np.float32)
    try:
        cc, W = cv2.findTransformECC(gray(tmpl), gray(moved), W, model,
                                     (cv2.TERM_CRITERIA_EPS | cv2.TERM_CRITERIA_COUNT, 200, 1e-6), mask.astype(np.uint8) * 255, 5)
    except cv2.error:
        return np.eye(2, 3, dtype=np.float32), -1.0
    return cv2.invertAffineTransform(W), float(cc)


# ── fixed-part masks, given as fractions of the reference's bounding box ─────────────────────────
def rects(*boxes):
    """fixed parts as (x0, y0, x1, y1) fractions of the art's bounding box"""
    def f(shape, bb):
        x0, y0, x1, y1 = bb; w, h = x1 - x0, y1 - y0
        m = np.zeros(shape, bool)
        for a, b, c, d in boxes:
            m[int(y0 + b * h):int(y0 + d * h), int(x0 + a * w):int(x0 + c * w)] = True
        return m
    return f

def outside_rect(border):
    """fixed part = the band `border` (fraction of the bbox) wide around the edge: the frame of a card"""
    def f(shape, bb):
        x0, y0, x1, y1 = bb; w, h = x1 - x0, y1 - y0
        m = np.zeros(shape, bool); m[y0:y1, x0:x1] = True
        m[int(y0 + border * h):int(y1 - border * h), int(x0 + border * w):int(x1 - border * w)] = False
        return m
    return f

def outside_circle(r):
    """fixed part = everything further than r (fraction of the bbox width) from the bbox centre (a ring of blades, a rim)"""
    def f(shape, bb):
        x0, y0, x1, y1 = bb; yy, xx = np.mgrid[:shape[0], :shape[1]]
        return np.hypot(xx - (x0 + x1) / 2, yy - (y0 + y1) / 2) > r * (x1 - x0)
    return f

def outside_diamond(r):
    """fixed part = everything outside a diamond |dx|/w + |dy|/h > r around the bbox centre"""
    def f(shape, bb):
        x0, y0, x1, y1 = bb; yy, xx = np.mgrid[:shape[0], :shape[1]]
        return np.abs(xx - (x0 + x1) / 2) / (x1 - x0) + np.abs(yy - (y0 + y1) / 2) / (y1 - y0) > r
    return f


@dataclass
class Symbol:
    code: str                      # game symbol name, used for file names
    game_png: str                  # the game's current art (square, e.g. 384)
    ref_png: str                   # the art the generator was given (may differ from the game's by a scale and by game overlays)
    sheets: dict                   # {'a': [sheet1, sheet2], 'b': [...]}
    fixed: object                  # mask function from rects()/outside_circle()/outside_diamond()
    per_sheet: int = 4             # 4: drawings 1-4 / 5-8 (rest at both ends); 3: drawings 2-4 / 5-7 (no rest drawn)
    game_fit_rows: float = 1.0     # fit the reference to the game art on its top fraction only (when the game adds a ribbon below)
    overlay_box: tuple = None      # (x0, y0, x1, y1) bbox fractions where the game added something on top that must stay (letters)
    dynamic_box: tuple = None      # limit what may come from the drawings to this box (bbox fractions, may reach outside 0..1)
    key_mode: str = 'key'          # 'key' objects on magenta; 'outer' whole framed cards on a magenta sheet (the card art itself is opaque)
    notes: dict = field(default_factory=dict)


def split_columns(path, n, mode='key'):
    """the n drawings of a sheet: cut at the emptiest column within 9 % of each column boundary"""
    a = load(path, mode); vis = a[..., 3] > 20; h, w = vis.shape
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
        if k > 1:                                  # drop bits of the neighbour that the cut left behind at the column edges
            sizes = ndi.sum(part[..., 3] > 20, lab, range(1, k + 1)); big = 1 + int(np.argmax(sizes))
            sl = ndi.find_objects(lab)
            bx = sl[big - 1][1]
            wpart = part.shape[1]
            for j in range(1, k + 1):
                s = sl[j - 1][1]
                at_cut = s.start <= 2 or s.stop >= wpart - 2          # a piece of the neighbour (a ribbon, a blade tip) cut off by the boundary
                apart = s.stop < bx.start - 4 or s.start > bx.stop + 4
                if j != big and sizes[j - 1] < 0.3 * sizes[big - 1] and (at_cut or (apart and sizes[j - 1] < 0.02 * sizes[big - 1])):
                    part[lab == j] = 0
        x0, y0, x1, y1 = bbox(part[..., 3] > 20)
        out.append(part[y0:y1, x0:x1])
    return out


def canvas_of(sym, game_size=384, margin=64):
    """the game art and the reference, both on the 2x working canvas"""
    S = (game_size + 2 * margin) * K; off = margin * K
    game = load(sym.game_png, 'opaque' if sym.key_mode == 'outer' else 'key')
    g2 = cv2.resize(game, (game_size * K, game_size * K), interpolation=cv2.INTER_CUBIC)
    orig = np.zeros((S, S, 4), np.uint8); orig[off:off + game_size * K, off:off + game_size * K] = g2
    ref = load(sym.ref_png, 'opaque' if sym.key_mode == 'outer' else 'key')
    gm = orig[..., 3] > 40; rm = ref[..., 3] > 40
    if sym.game_fit_rows < 1:
        gb = bbox(gm); gm[int(gb[1] + (gb[3] - gb[1]) * sym.game_fit_rows):] = False
        rb = bbox(rm); rm[int(rb[1] + (rb[3] - rb[1]) * sym.game_fit_rows):] = False
    gb, rb = bbox(gm), bbox(rm)
    s = (gb[2] - gb[0]) / (rb[2] - rb[0])
    M = np.array([[s, 0, (gb[0] + gb[2]) / 2 - s * (rb[0] + rb[2]) / 2], [0, s, gb[1] - s * rb[1]]], np.float32)
    ref_on = warp(ref, M, (S, S))
    Wm, cc = ecc(orig, ref_on, gm)
    if cc > 0.5 and abs(Wm[0, 0] - 1) < 0.06:
        M = compose(Wm, M); ref_on = warp(ref, M, (S, S))
    return orig, ref_on, cc


def match(drawing, ref_on, fixed, scale, shrink=1):
    """best place of the fixed parts in the drawing at this scale: (tx, ty, rms grey difference). Squared difference under
    the mask (plain correlation is pulled toward whatever is brightest). `shrink` runs it on a smaller copy."""
    ys, xs = np.where(fixed); x0, y0, x1, y1 = xs.min(), ys.min(), xs.max() + 1, ys.max() + 1
    T = gray(ref_on)[y0:y1, x0:x1]; Tm = (fixed[y0:y1, x0:x1]).astype(np.uint8) * 255
    sx, sy = (scale, scale) if np.isscalar(scale) else scale
    d = cv2.resize(drawing, (max(8, int(round(drawing.shape[1] * sx / shrink))), max(8, int(round(drawing.shape[0] * sy / shrink)))), interpolation=cv2.INTER_AREA)
    if shrink > 1:
        T = cv2.resize(T, (T.shape[1] // shrink, T.shape[0] // shrink), interpolation=cv2.INTER_AREA)
        Tm = cv2.resize(Tm, (T.shape[1], T.shape[0]), interpolation=cv2.INTER_NEAREST)
    pad = max(T.shape) // 2 + 16
    dp = np.zeros((d.shape[0] + 2 * pad, d.shape[1] + 2 * pad, 4), np.uint8); dp[pad:pad + d.shape[0], pad:pad + d.shape[1]] = d
    res = cv2.matchTemplate(gray(dp).astype(np.float32), T.astype(np.float32), cv2.TM_SQDIFF, mask=Tm)
    res[~np.isfinite(res)] = np.inf
    lo, _, loc, _ = cv2.minMaxLoc(res)
    return x0 - (loc[0] - pad) * shrink, y0 - (loc[1] - pad) * shrink, float(np.sqrt(max(lo, 0) / max(1, int((Tm > 0).sum()))))


def sheet_scale(drawing, ref_on, fixed, lo, hi):
    """the scale at which the fixed parts fit this drawing best. The drawing's outer box is not a measure: the generator
    draws proportions a few percent off, and touching neighbours clip each other."""
    best = (1e9, lo)
    for sc in np.arange(lo, hi + 1e-6, 0.012):
        _, _, rms = match(drawing, ref_on, fixed, sc, shrink=3)
        best = min(best, (rms, float(sc)))
    for sc in np.arange(best[1] - 0.012, best[1] + 0.0121, 0.004):
        _, _, rms = match(drawing, ref_on, fixed, sc, shrink=2)
        best = min(best, (rms, float(sc)))
    return best[1]


def register(drawing, ref_on, fixed, scale):
    """drawing (RGBA crop) -> canvas, by a masked template match of the fixed parts, then a translation-only ECC on them"""
    S = ref_on.shape[0]
    tx, ty, score = match(drawing, ref_on, fixed, scale)
    sx, sy = (scale, scale) if np.isscalar(scale) else scale
    M0 = np.array([[sx, 0, tx], [0, sy, ty]], np.float32)
    moved = warp(drawing, M0, (S, S))
    Wm, cc = ecc(ref_on, moved, fixed, cv2.MOTION_TRANSLATION)
    M1, note = M0, ''
    if cc > 0.3 and np.hypot(Wm[0, 2], Wm[1, 2]) < 12:
        M1 = compose(Wm, M0)
    else:
        note = 'ECC rejected'
    out = warp(drawing, M1, (S, S))
    diff = float(np.abs(gray(out).astype(int) - gray(ref_on).astype(int))[fixed].mean())
    return out, dict(scale=float(M1[0, 0]), scale_y=float(M1[1, 1]), match=float(score), ecc=cc, fixed_diff=diff, note=note)


def static_weight(frames, rest, orig=None):
    """1 where no drawing ever differs from the rest drawing (use the original there), feathered to 0 where things move"""
    base = cv2.GaussianBlur(over(rest, np.full_like(rest, 128))[..., :3].astype(np.float32), (0, 0), 3)
    dyn = np.zeros(rest.shape[:2], bool)
    for f in frames:
        b = cv2.GaussianBlur(over(f, np.full_like(f, 128))[..., :3].astype(np.float32), (0, 0), 3)
        dyn |= np.abs(b - base).max(-1) > 26
    dyn = ndi.binary_opening(dyn, iterations=3)            # thin slivers are registration jitter along ink lines
    if orig is not None:
        # where the generator's own rest drawing has a different outline from the game art (it never traces exactly),
        # the original would stick out from under the drawings as a stray sliver: let the drawings own those places
        edge = (orig[..., 3] > 128) ^ (rest[..., 3] > 128)
        dyn |= ndi.binary_dilation(ndi.binary_opening(edge, iterations=2), iterations=4)
    dyn = ndi.binary_dilation(dyn, iterations=9)
    lab, k = ndi.label(dyn)
    if k:
        sizes = ndi.sum(dyn, lab, range(1, k + 1)); dyn = np.isin(lab, [i + 1 for i, s in enumerate(sizes) if s > 500])
    return cv2.GaussianBlur((~dyn).astype(np.float32), (0, 0), 3), dyn


def process_symbol(sym, out_dir, game_size=384, margin=64, card_colour=(60, 70, 110)):
    os.makedirs(out_dir, exist_ok=True)
    orig, ref_on, cc0 = canvas_of(sym, game_size, margin)
    S = orig.shape[0]
    bb = bbox(ref_on[..., 3] > 40)
    fixed = sym.fixed((S, S), bb) & ndi.binary_dilation(ref_on[..., 3] > 40, iterations=4)
    rep = {'code': sym.code, 'ref_to_game_ecc': cc0, 'candidates': {}}
    results = {}
    for cand, sheets in sym.sheets.items():
        draws = []
        for sh in sheets:
            draws.append(split_columns(sh, sym.per_sheet, sym.key_mode))
        # one scale per sheet, found from its fixed parts (first drawing; for a 4-per-sheet second sheet the last one is the rest)
        rb = bbox(ref_on[..., 3] > 40); seq = []
        for si, sh in enumerate(draws):
            probe = sh[-1] if (sym.per_sheet == 4 and si == 1) else sh[0]
            sw, shh = (rb[2] - rb[0]) / probe.shape[1], (rb[3] - rb[1]) / probe.shape[0]
            if sym.per_sheet == 4:
                # The probe is the rest drawing: the same picture as the game art, so fit the WHOLE of it (box first, then
                # ECC). A thin fixed part (a tray, a strip of cloth) barely constrains the scale. If the box is much
                # narrower than the art's, neighbours clipped its sides: trust the height.
                clipped = (probe.shape[1] / probe.shape[0]) < 0.95 * (rb[2] - rb[0]) / (rb[3] - rb[1])
                s0 = shh if clipped else float(np.sqrt(sw * shh))
                M0 = np.array([[s0, 0, (rb[0] + rb[2]) / 2 - s0 * probe.shape[1] / 2], [0, s0, (rb[1] + rb[3]) / 2 - s0 * probe.shape[0] / 2]], np.float32)
                Wm, cc = ecc(ref_on, warp(probe, M0, (S, S)), ndi.binary_dilation(ref_on[..., 3] > 40, iterations=6))
                u = float(np.sqrt(abs(Wm[0, 0] * Wm[1, 1] - Wm[0, 1] * Wm[1, 0]))) if cc > 0.6 else 1.0
                sc = s0 * (u if 0.9 < u < 1.1 else 1.0)
                rep.setdefault('sheet_fit', {}).setdefault(cand, []).append({'s0': s0, 'ecc': cc, 'u': u, 'clipped': bool(clipped)})
            else:
                sc = 1.0     # 3-per-sheet drawings are placed by their own box (below)
            seq += [(d, sc) for d in sh]
        numbers = list(range(1, 9)) if sym.per_sheet == 4 else list(range(2, 8))
        regs, infos = {}, {}
        for n, (d, sc) in zip(numbers, seq):
            if sym.per_sheet == 3:
                # No rest drawing on these sheets, but the outline never changes (a whole card, a rigid case): the drawing's
                # own box IS the registration. Cards map box to box exactly; objects keep one scale and are then nudged
                # onto the fixed parts.
                h, w = d.shape[:2]; bw, bh = rb[2] - rb[0], rb[3] - rb[1]
                if sym.key_mode == 'outer':
                    M = np.array([[bw / w, 0, rb[0]], [0, bh / h, rb[1]]], np.float32)
                    out = warp(d, M, (S, S)); cc = 1.0
                else:
                    u = float(np.sqrt((bw / w) * (bh / h)))
                    M = np.array([[u, 0, (rb[0] + rb[2]) / 2 - u * w / 2], [0, u, (rb[1] + rb[3]) / 2 - u * h / 2]], np.float32)
                    Wm, cc = ecc(ref_on, warp(d, M, (S, S)), fixed, cv2.MOTION_TRANSLATION)
                    if cc > 0.3 and np.hypot(Wm[0, 2], Wm[1, 2]) < 14: M = compose(Wm, M)
                    out = warp(d, M, (S, S))
                regs[n] = out
                infos[n] = dict(scale=float(M[0, 0]), scale_y=float(M[1, 1]), match=0.0, ecc=float(cc), note='',
                                fixed_diff=float(np.abs(gray(out).astype(int) - gray(ref_on).astype(int))[fixed].mean()))
            else:
                regs[n], infos[n] = register(d, ref_on, fixed, sc)
        rest = regs.get(1, ref_on)
        w, dyn = static_weight([regs[n] for n in range(2, 8)], rest, orig if sym.per_sheet == 4 else None)
        if sym.dynamic_box:          # a small moving part on a big still object: everything outside the box stays the original
            x0, y0, x1, y1 = bb; a, b, c, d2 = sym.dynamic_box
            allow = np.zeros((S, S), bool)
            allow[max(0, int(y0 + b * (y1 - y0))):max(0, int(y0 + d2 * (y1 - y0))), max(0, int(x0 + a * (x1 - x0))):max(0, int(x0 + c * (x1 - x0)))] = True
            dyn &= allow
            w = cv2.GaussianBlur((~dyn).astype(np.float32), (0, 0), 3)
        finals = {}
        for n in range(2, 8):
            f = lerp(orig, regs[n], w)
            if sym.overlay_box:      # what the game drew on top (letters) stays on top
                x0, y0, x1, y1 = bb; a, b, c, d2 = sym.overlay_box
                zone = np.zeros((S, S), bool); zone[int(y0 + b * (y1 - y0)):int(y0 + d2 * (y1 - y0)), int(x0 + a * (x1 - x0)):int(x0 + c * (x1 - x0))] = True
                add = zone & (np.abs(orig[..., :3].astype(int) - ref_on[..., :3].astype(int)).sum(-1) > 110) & (orig[..., 3] > 128)
                add = ndi.binary_fill_holes(ndi.binary_closing(add, iterations=3)) & zone
                add = ndi.binary_dilation(add, iterations=2) & (orig[..., 3] > 128)
                ov = orig.copy(); ov[..., 3] = (cv2.GaussianBlur(add.astype(np.float32), (0, 0), 0.8) * 255).astype(np.uint8)
                f = over(ov, f)
            finals[n] = f
        fd = float(np.mean([infos[n]['fixed_diff'] for n in infos]))
        edge = max(int(f[..., 3][[0, -1], :].max()) for f in finals.values()), max(int(f[..., 3][:, [0, -1]].max()) for f in finals.values())
        rep['candidates'][cand] = {'mean_fixed_diff': fd, 'dynamic_share': float(dyn.mean()), 'touches_canvas_edge': bool(max(edge) > 8),
                                   'drawings': {str(n): infos[n] for n in infos}}
        results[cand] = finals
        rep.setdefault('_regs', {})[cand] = regs      # registered drawings, for a driver that composes a symbol its own way
        tiles = []
        for n in range(1, 9):
            t = orig if n in (1, 8) else finals[n]
            bg = np.zeros((S, S, 4), np.uint8); bg[..., :3] = card_colour; bg[..., 3] = 255
            tiles.append(over(t, bg)[..., :3])
        strip = np.hstack(tiles)
        Image.fromarray(strip).resize((strip.shape[1] // 3, strip.shape[0] // 3), Image.LANCZOS).save(os.path.join(out_dir, f'strip_{sym.code}_{cand}.jpg'), quality=88)
    regs_all = rep.pop('_regs', {})
    return orig, results, rep, regs_all


def half(a):
    """premultiplied 2x downscale of an RGBA array -> PIL image"""
    f = a.astype(np.float32); f[..., :3] *= f[..., 3:4] / 255
    h, w = f.shape[:2]; f = f.reshape(h // 2, 2, w // 2, 2, 4).mean((1, 3))
    f[..., :3] = np.where(f[..., 3:4] > 0, f[..., :3] * 255 / np.maximum(f[..., 3:4], 1e-6), 0)
    return Image.fromarray(f.round().clip(0, 255).astype(np.uint8))


def lift_part(img, part, band=None):
    """take `part` (bool mask) out of an RGBA picture; where it lay over the rest of the picture, paint the nearest paint
    underneath (only for places the part covers again at rest: anything that shows needs real art)"""
    out = img.copy()
    al = img[..., 3]
    part = part | (ndi.binary_dilation(part, iterations=3) & ~part & (al < 250))
    rest = (al > 128) & ~part
    inside = part & ndi.binary_closing(rest, iterations=14)
    if band is not None: inside &= band
    r, g, b = [img[..., i].astype(int) for i in range(3)]
    paint = rest & (r + g + b > 330) & ~ndi.binary_dilation(part, iterations=3)
    _, (iy, ix) = ndi.distance_transform_edt(~paint, return_indices=True)
    out[part] = 0
    out[inside, :3] = img[iy[inside], ix[inside], :3]; out[inside, 3] = 255
    layer = img.copy(); layer[~part] = 0
    return out, layer


def preview_video(items, path, holds=(5, 4, 5, 12, 6, 6), bg=(34, 38, 60), show=150, zoom=2.4, loops=3):
    """A looping review video of several symbols' acts. items = [(label, orig, finals {2..7}, tile colour)].
    Top row: about the size the game shows (show px for the symbol canvas); bottom row: zoom x that."""
    n = len(items); S = items[0][1].shape[0]
    small, big = show, int(show * zoom)
    gap = 18; W = gap + n * (big + gap); H = 40 + small + 30 + big + 24
    W += W % 2; H += H % 2
    def tile(img, col, size):
        b = np.zeros((S, S, 4), np.uint8); b[..., :3] = col; b[..., 3] = 255
        return cv2.resize(over(img, b)[..., :3], (size, size), interpolation=cv2.INTER_AREA)
    seqs = []
    for label, orig, finals, col in items:
        fr = [orig] + [finals[k] for k in range(2, 8)] + [orig]
        seqs.append(([tile(f, col, small) for f in fr], [tile(f, col, big) for f in fr]))
    order = [0] * 40
    for i, h in enumerate(holds): order += [i + 1] * h
    order += [7] * 55
    base = np.zeros((H, W, 3), np.uint8) + np.array(bg, np.uint8)
    pil = Image.fromarray(base); d = __import__('PIL.ImageDraw', fromlist=['Draw']).Draw(pil)
    from PIL import ImageFont
    font = None
    for fp in ('/System/Library/Fonts/PingFang.ttc', 'C:/Windows/Fonts/msjh.ttc', 'C:/Windows/Fonts/arial.ttf'):
        try: font = ImageFont.truetype(fp, 22); break
        except OSError: pass
    font = font or ImageFont.load_default()
    for i, (label, *_ ) in enumerate(items):
        d.text((gap + i * (big + gap), 8), label, font=font, fill=(235, 232, 220))
    base = np.asarray(pil).copy()
    vw = cv2.VideoWriter(path, cv2.VideoWriter_fourcc(*'avc1'), 60, (W, H))
    for _ in range(loops):
        for k in order:
            f = base.copy()
            for i, (sm, bgt) in enumerate(seqs):
                x = gap + i * (big + gap)
                f[40:40 + small, x + (big - small) // 2:x + (big - small) // 2 + small] = sm[k]
                f[40 + small + 30:40 + small + 30 + big, x:x + big] = bgt[k]
            vw.write(cv2.cvtColor(f, cv2.COLOR_RGB2BGR))
    vw.release()
    return path
