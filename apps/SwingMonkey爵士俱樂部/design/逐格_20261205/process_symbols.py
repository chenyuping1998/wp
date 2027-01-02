# -*- coding: utf-8 -*-
"""Swing Monkey: register and compose the seven symbols' frame acts (2026-12-05; copied from Putt Monkey's design/圖騰逐格_20261205/process.py).

    python process_symbols.py [h1 w ...]

Drawings 1 and 8 are the shipped art; 2..7 come from the generated sheets (build_order.py), placed by their fixed
parts and with the shipped pixels wherever nothing moves (symbol_frames.py). Work files go to D:/AI-work/temp/swing/symbol_work.
"""
import os, sys, json
# 2026-12-26: this art's burgundy (about 135, 20, 40) is "magenta-ish" to the default key, which cut the red out of
# every drawing (cream drums and hats for 0.6 s on each act). The costume key only treats the 3 px next to the pure
# background as a blend with it. Must be set before symbol_frames is imported.
os.environ['FRAME_ANIM_KEY'] = 'costume'
import numpy as np
from PIL import Image
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.abspath(os.path.join(HERE, '../../../../.claude/skills/frame-animation/scripts')))
from symbol_frames import (Symbol, process_symbol, rects, outside_circle, preview_video, canvas_of, load, warp, bbox,
                           ecc, compose, lerp, static_weight, gray, over)
import cv2
from scipy import ndimage as ndi

OUT = 'D:/AI-work/temp/swing/symbol_work'
G = os.path.abspath(os.path.join(HERE, '../../static/assets/sprites/sushiSymbols'))
CARD = (60, 30, 45)
MARGIN = int(os.environ.get('MARGIN', 160))          # the acts leave the square (clubs, splash, hat, the bouncing ball): room on the working canvas
GAME = 384

# P (the whole ball moves) and W (the badge squashes as he ducks) have no part that stays put in every drawing.
# They are placed by where they stand ON THE SHEET: the rest drawing of each sheet (1 on the first, 8 on the second)
# is fitted to the art, and the other three drawings of that sheet take the same scale and vertical mapping, with
# their offset inside their own cell. The generator drew all four cells on one ground line, so a jump stays a jump.
SHEET_PLACED = {'P', 'W', 'H3', 'H4', 'S'}   # H3, H4, S: the fixed-part match misplaced several drawings
# H3's sticks and S's notes fly higher than the others: they need a taller working canvas (export_symbol_frames.py
# reads the size back from the arrays, so the symbols may differ)
MARGINS = {'H3': 232, 'S': 232}
GREY_P = False        # Putt's ball needed it; the record is drawn in the right colours


def sheet_drawings(path, n=4, mode='key'):
    """[(rgba crop, (x0, y0, x1, y1) on the sheet, cell centre x)] for the n cells of a sheet"""
    a = load(path, mode); vis = a[..., 3] > 20; h, w = vis.shape
    cover = ndi.uniform_filter1d(vis.sum(0).astype(float), 5)
    cuts = [0]
    for i in range(1, n):
        c = int(w * i / n); r = int(w * 0.09)
        cuts.append(c - r + int(np.argmin(cover[c - r:c + r])))
    cuts.append(w)
    out = []
    for i in range(n):
        part = a[:, cuts[i]:cuts[i + 1]].copy(); m = part[..., 3] > 20
        lab, k = ndi.label(m)
        if k > 1:
            sizes = ndi.sum(m, lab, range(1, k + 1)); keep = [j + 1 for j, z in enumerate(sizes) if z >= 0.02 * sizes.max()]
            part[~np.isin(lab, keep)] = 0
        x0, y0, x1, y1 = bbox(part[..., 3] > 20)
        out.append((part[y0:y1, x0:x1], (cuts[i] + x0, y0, cuts[i] + x1, y1), (i + 0.5) * w / n))
    return out


def sheet_place(sym, orig, ref_on, fixed, cand):
    S = orig.shape[0]; rb = bbox(ref_on[..., 3] > 40); regs = {}
    for si, path in enumerate(sym.sheets[cand]):
        ds = sheet_drawings(path, 4, sym.key_mode)
        ri = 0 if si == 0 else 3
        rest, (rx0, ry0, rx1, ry1), rc = ds[ri]
        s0 = float(np.sqrt((rb[2] - rb[0]) / (rx1 - rx0) * (rb[3] - rb[1]) / (ry1 - ry0)))
        M = np.array([[s0, 0, (rb[0] + rb[2]) / 2 - s0 * (rx0 + rx1) / 2], [0, s0, (rb[1] + rb[3]) / 2 - s0 * (ry0 + ry1) / 2]], np.float32)
        # the rest drawing onto the art: whole-outline ECC (scale + shift), then the sheet mapping is that
        crop_M = np.array([[1, 0, rx0], [0, 1, ry0]], np.float32)
        Wm, cc = ecc(ref_on, warp(rest, compose(M, crop_M), (S, S)), ndi.binary_dilation(ref_on[..., 3] > 40, iterations=6))
        if cc > 0.6 and abs(Wm[0, 0] - 1) < 0.1 and abs(Wm[0, 1]) < 0.05:
            M = compose(Wm, M)
        rcx = (rx0 + rx1) / 2 - rc
        for j, (d, (x0, y0, x1, y1), cc_) in enumerate(ds):
            n = (1 + j) if si == 0 else (5 + j)
            dx = ((x0 + x1) / 2 - cc_) - rcx            # offset inside its own cell, relative to the rest drawing's
            Mj = M.copy(); Mj[0, 2] = M[0, 2] + M[0, 0] * (rx0 + rx1) / 2 - M[0, 0] * (x0 + x1) / 2 + M[0, 0] * dx
            Mj = compose(Mj, np.array([[1, 0, x0], [0, 1, y0]], np.float32))
            regs[n] = warp(d, Mj, (S, S))
    return regs


CLUSTERS = {                        # the two saturated paints of this art; cream and ink already match
    'red': lambda r, g, b: (r > 70) & (r - g > 55) & (r - b > 40) & (g < 70),
    'gold': lambda r, g, b: (r > 150) & (g > 95) & (r - b > 90) & (g - b > 45) & (r - g > 15),
}


def colour_map(drawn_rest, orig):
    """The generator never hits the shipped paint: its reds came 20 to 45 brighter, and the second sheet's another 13
    brighter than the first's, so a symbol changed colour at drawing 2, at 5 and at 8 (2026-12-26). Its own rest drawing
    is the same picture as the art: the median of each paint in the two gives a gain, which colours take by how
    saturated they are (cream and black stay)."""
    gains = []
    for name, sel in CLUSTERS.items():
        med = []
        for im in (drawn_rest, orig):
            c = im[..., :3].astype(int); m = (im[..., 3] > 230) & sel(c[..., 0], c[..., 1], c[..., 2])
            med.append(np.median(c[m], 0) if m.sum() > 4000 else None)
        if med[0] is not None and med[1] is not None:
            gains.append((name, med[0], med[1]))
    def apply(im):
        out = im.copy(); c = im[..., :3].astype(np.float32); r, g, b = c[..., 0], c[..., 1], c[..., 2]
        for name, src, dst in gains:
            chroma = (r - np.maximum(g, b)) / (src[0] - max(src[1], src[2])) if name == 'red' else (g - b) / (src[1] - src[2])
            near = np.clip(chroma, 0, 1) * (np.clip((90 - g) / 40, 0, 1) if name == 'red' else np.clip((g - 60) / 40, 0, 1))
            c = c + near[..., None] * (c * ((dst + 2) / (src + 2)) - c)
        out[..., :3] = c.round().clip(0, 255).astype(np.uint8); return out
    apply.gains = [(n, a.astype(int).tolist(), b.astype(int).tolist()) for n, a, b in gains]
    return apply


def match_colours(regs, orig):
    first, second = colour_map(regs[1], orig), colour_map(regs[8], orig)
    print('  colours', first.gains, second.gains, flush=True)
    return {n: (first if n <= 4 else second)(r) for n, r in regs.items()}


def kept(code, cand, make):
    """the placed drawings, kept between runs (REUSE=1): placing is the slow part, colours and composing are not"""
    path = os.path.join(OUT, f'regs_{code}_{cand}.npz')
    if os.environ.get('REUSE') and os.path.exists(path):
        z = np.load(path); return {n: z[f'r{n}'] for n in range(1, 9)}
    regs = make(); np.savez_compressed(path, **{f'r{n}': r for n, r in regs.items()}); return regs


def compose_sheet_placed(sym, cand_list=('a', 'b')):
    orig, ref_on, _ = canvas_of(sym, GAME, MARGINS.get(sym.code, MARGIN))
    S = orig.shape[0]; bb = bbox(ref_on[..., 3] > 40)
    fixed = sym.fixed((S, S), bb) & ndi.binary_dilation(ref_on[..., 3] > 40, iterations=4)
    res, info = {}, {}
    for cand in cand_list:
        regs = kept(sym.code, cand, lambda: sheet_place(sym, orig, ref_on, fixed, cand))
        if sym.code == 'P' and GREY_P:
            # the generator drew a cream ball with a red/blue print offset on its outline; the game ball is neutral
            # white with grey dimples: neutral grey, levels matched to the art's (5th and 95th percentile)
            om = orig[..., 3] > 200; ol = gray(orig)[om].astype(float); lo_t, hi_t = np.percentile(ol, 5), np.percentile(ol, 95)
            for n in range(2, 8):
                r = regs[n]; m = r[..., 3] > 200; L = gray(r).astype(float)
                lo, hi = np.percentile(L[m], 5), np.percentile(L[m], 95)
                v = np.clip((L - lo) / max(1, hi - lo) * (hi_t - lo_t) + lo_t, 0, 255).astype(np.uint8)
                regs[n] = np.dstack([v, v, v, r[..., 3]])
        regs = match_colours(regs, orig)
        # The drawings as they are: these bodies move or stretch as a whole, so "a pixel that never changes" is only the
        # inside of a flat colour, and the art's own paint there showed as a patch (2026-12-26).
        res[cand] = {n: regs[n] for n in range(2, 8)}
        info[cand] = float(np.abs(gray(regs[1]).astype(int) - gray(ref_on).astype(int))[ref_on[..., 3] > 40].mean())
        tiles = []
        for n in range(1, 9):
            t = orig if n in (1, 8) else res[cand][n]
            bg = np.zeros((S, S, 4), np.uint8); bg[..., :3] = CARD; bg[..., 3] = 255
            tiles.append(over(t, bg)[..., :3])
        strip = np.hstack(tiles)
        Image.fromarray(strip).resize((strip.shape[1] // 3, strip.shape[0] // 3), Image.LANCZOS).save(os.path.join(OUT, f'strip_{sym.code}_{cand}.jpg'), quality=88)
    return orig, res, info


def sheets(stem):
    return {c: [os.path.join(HERE, f'sym-{stem}-1to4-{c}.png'), os.path.join(HERE, f'sym-{stem}-5to8-{c}.png')] for c in 'ab'}


def sym(code, stem, fixed, game=None, **kw):
    return Symbol(code.upper(), f'{G}/{game or code}.png', f'{HERE}/ref-{code}.png', sheets(stem), fixed, **kw)


SYMS = [sym('h1', 'h1-sax-blast', rects((0.2, 0.82, 0.75, 1))),            # the bottom bow
        sym('h2', 'h2-bass-twang', rects((0.25, 0.86, 0.75, 1))),          # spike and bottom of the body
        sym('h3', 'h3-snare-rap', rects((0.05, 0.86, 0.95, 1))),           # bottom rim
        sym('h4', 'h4-banjo-strum', rects((0, 0.8, 0.62, 1))),             # lower edge of the drum body
        sym('w', 'w-monkey-hat-tip', outside_circle(0.44)),                # badge ring (sheet placed)
        sym('s', 's-mic-croon', rects((0.15, 0.86, 0.85, 1))),             # the stand's base
        sym('p', 'p-record-hop', rects((0.2, 0.86, 0.8, 1)))]              # bottom edge (sheet placed)
PICK = {'H1': 'a', 'H2': 'b', 'H3': 'a', 'H4': 'a', 'W': 'b', 'S': 'b', 'P': 'b'}

os.makedirs(OUT, exist_ok=True)
items, report = [], {}
only = [a.upper() for a in sys.argv[1:]]
for s in SYMS:
    if only and s.code not in only:
        continue
    if s.code in SHEET_PLACED:
        orig, results, info = compose_sheet_placed(s, PICK.get(s.code, 'ab'))
        best = PICK.get(s.code) or min(info, key=info.get)
        report[s.code] = {'rest_diff': info, 'picked': best}
        print(s.code, 'picked', best, info, flush=True)
        items.append((s.code, orig, results[best], CARD))
        np.savez_compressed(os.path.join(OUT, f'final_{s.code}.npz'), orig=orig, **{f'f{n}': f for n, f in results[best].items()})
        continue
    if s.code in PICK: s.sheets = {PICK[s.code]: s.sheets[PICK[s.code]]}
    best = PICK[s.code]
    if os.environ.get('REUSE') and os.path.exists(os.path.join(OUT, f'regs_{s.code}_{best}.npz')):
        orig = canvas_of(s, GAME, MARGIN)[0]; results, regs, rep = {best: None}, {best: kept(s.code, best, None)}, {'candidates': {}}
    else:
        orig, results, rep, regs = process_symbol(s, OUT, game_size=GAME, margin=MARGIN, card_colour=CARD)
        kept(s.code, best, lambda: regs[best])
    for cand in results:                             # the same composition, in the art's own colours
        r = match_colours(regs[cand], orig)
        w, _ = static_weight([r[n] for n in range(2, 8)], r[1], orig)
        results[cand] = {n: lerp(orig, r[n], w) for n in range(2, 8)}
    c = rep['candidates']
    best = PICK.get(s.code) or min(c, key=lambda k: c[k]['mean_fixed_diff'] + (40 if c[k]['touches_canvas_edge'] else 0)
                                     + 20 * sum(1 for d in c[k]['drawings'].values() if d['note']))
    rep['picked'] = best
    report[s.code] = rep
    print(s.code, 'picked', best, {k: (round(v['mean_fixed_diff'], 1), round(v['dynamic_share'] * 100), v['touches_canvas_edge'],
                                       [d['note'] for d in v['drawings'].values() if d['note']]) for k, v in c.items()}, flush=True)
    items.append((s.code, orig, results[best], CARD))
    np.savez_compressed(os.path.join(OUT, f'final_{s.code}.npz'), orig=orig, **{f'f{n}': f for n, f in results[best].items()})
json.dump(report, open(os.path.join(OUT, f'report{"_" + "_".join(only) if only else ""}.json'), 'w'), indent=1, default=float)
if not only:
    print(preview_video(items, os.path.join(OUT, 'swing_symbol_acts.mp4')))
