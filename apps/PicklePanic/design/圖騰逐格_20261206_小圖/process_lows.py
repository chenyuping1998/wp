# -*- coding: utf-8 -*-
"""Pickle Panic low symbols (A K Q J 10): Codex sheets (drawings 2-4 / 5-7, three per sheet, no rest drawn) ->
registered drawings on the shipped 512 px art -> game frames static/assets/pickle/frames/l<N>_f<2..7>.webp.

Why not symbol_frames' 3-per-sheet path: it maps each drawing's box onto the art's box, which is right for a whole card
whose outline never changes, but these letters SQUASH and STRETCH (the act is the outline changing), so box-to-box would
iron the act flat. Here every drawing of one sheet keeps ONE scale (the generator draws one sheet with one camera):

    scale of a sheet = median over its "rest-sized" drawings of sqrt(art area / drawing area)
                       (squash and stretch keep the area; the peak drawing, 4, is meant 15 % bigger and is left out,
                        so are drawings whose area is inflated by a squirt: ribbon / blob / splash)
    placement        = the drawing's feet on the art's baseline (bottom of the LARGEST piece: a drip or a splash under
                       the feet must not lift the letter), x by the alpha-column
                       profile's best match with the art's (letters lean, so box centres drift)
    colour           = the drawing's big flat colours pulled onto the shipped art's (k-means offsets, Hairpin's
                       match_main_colours): the generator paints a few levels off and the swap 1->2 would flick

Everything moves in these acts, so a frame is the drawing itself (no static-area compositing).
Review: review/<SYM>_strip.jpg (rest, 2..7, rest at reel size and 2x, on the board's cream card), review/acts.gif.

    /Applications/anaconda3/bin/python3 process_lows.py [L1 L2 ...] [--write]
"""
import os, sys, json
from pathlib import Path
import numpy as np
from PIL import Image
from scipy import ndimage as ndi
sys.path.insert(0, '/Users/stone/stake-engine/wp/.claude/skills/game-reskin/scripts')
import symbol_frames as sf

HERE = Path(__file__).resolve().parent
APP = HERE.parents[1]
SHIPPED = APP / 'static/assets/pickle'
OUT = SHIPPED / 'frames'
REVIEW = HERE / 'review'; REVIEW.mkdir(exist_ok=True)
ART = {'L1': 'l1_a', 'L2': 'l2_k', 'L3': 'l3_q', 'L4': 'l4_j', 'L5': 'l5_10'}
# drawings whose area is NOT rest-like (left out of the scale): the peak, and squirt-heavy ones, per symbol
NOT_REST = {'L1': {3, 4}, 'L2': {4}, 'L3': {3, 4, 6}, 'L4': {4}, 'L5': {4}}   # L3 3/6: the Q turned edge-on
# symbol -> candidate (first letter: the 2-4 sheet's candidate, second: the 5-7 sheet's), picked on review/<SYM>_strip.jpg
# (12-06). L5: each candidate repainted the purple onion ring cream on one of its sheets (a: 2-4, b: 5-7), so the two
# purple sheets are combined; each sheet is scaled and placed on its own, so mixing them is safe.
PICK = {'L1': 'aa', 'L2': 'aa', 'L3': 'aa', 'L4': 'aa', 'L5': 'ba'}
PAD = 8
WRITE = '--write' in sys.argv
ONLY = [a for a in sys.argv[1:] if not a.startswith('--')]


def detint(rgba):
    a = rgba.astype(np.int32); r, g, b, al = a[..., 0], a[..., 1], a[..., 2], a[..., 3]
    tint = (np.minimum(r, b) - g > 25) & (al > 0)
    if not tint.any():
        return rgba
    clean = (al > 200) & ~tint
    _, (iy, ix) = ndi.distance_transform_edt(~clean, return_indices=True)
    out = rgba.copy(); out[tint, :3] = rgba[iy[tint], ix[tint], :3]
    mag = (np.minimum(a[..., 0], a[..., 2]) - a[..., 1] > 90) & (al > 0)
    lab, k = ndi.label(mag)
    if k:
        sizes = ndi.sum(mag, lab, range(1, k + 1))
        big = np.isin(lab, [i + 1 for i, s in enumerate(sizes) if s >= 6])
        out[ndi.binary_dilation(big, iterations=1) & (al > 0)] = 0
    return out


def premul_resize(a, size):
    f = a.astype(np.float32); f[..., :3] *= f[..., 3:4] / 255
    im = [np.asarray(Image.fromarray(f[..., c]).resize(size, Image.LANCZOS)) for c in range(4)]
    P = np.stack(im, -1); al = np.clip(P[..., 3], 0, 255)
    rgb = np.where(al[..., None] > 0.5, P[..., :3] / np.maximum(al[..., None], 1e-3) * 255, 0)
    return np.concatenate([np.clip(rgb, 0, 255), al[..., None]], -1).round().astype(np.uint8)


def match_main_colours(drawing, ref, k=6, near=40):
    from sklearn.cluster import KMeans
    def centres(img):
        a = img[..., 3] > 250; px = img[..., :3][a].reshape(-1, 3).astype(np.float32)
        km = KMeans(k, n_init=4, random_state=0).fit(px[::3])
        return km.cluster_centers_
    cd, cr = centres(drawing), centres(ref)
    off = np.zeros((k, 3), np.float32)
    for i, c in enumerate(cd):
        dist = np.linalg.norm(cr - c, axis=1); j = int(np.argmin(dist))
        if dist[j] < near: off[i] = cr[j] - c
    fa = drawing[..., 3] > 0
    fp = drawing[..., :3][fa].astype(np.float32)
    dd = np.linalg.norm(fp[:, None, :] - cd[None], axis=2) + 1e-3
    wts = 1 / dd ** 4; wts /= wts.sum(1, keepdims=True)
    out = drawing.copy(); out[..., :3][fa] = np.clip(fp + wts @ off, 0, 255).round().astype(np.uint8)
    return out


def foot(a):
    """bottom row of the largest opaque piece (the letter): a drip, splash or blob below it must not lift it"""
    lab, k = ndi.label(a[..., 3] > 40)
    if k == 0: return a.shape[0]
    big = 1 + int(np.argmax(ndi.sum(a[..., 3] > 40, lab, range(1, k + 1))))
    return int(ndi.find_objects(lab)[big - 1][0].stop)


def place(d, s, art):
    """drawing d at scale s on a big art-px canvas (art at offset OFF), feet on the art baseline, x by profile match"""
    h, w = d.shape[:2]
    nw, nh = max(1, round(w * s)), max(1, round(h * s))
    ds = premul_resize(d, (nw, nh))
    ab = sf.bbox(art[..., 3] > 40)                     # x0, y0, x1, y1 in art px
    base = foot(art)                                   # the letter's own feet, not a drip or a bottle under them
    prof_a = (art[..., 3] > 40).sum(0).astype(float)
    prof_d = (ds[..., 3] > 40).sum(0).astype(float)
    best, bx = -1e18, 0
    cx = (ab[0] + ab[2]) / 2 - nw / 2
    for x in range(int(cx) - 60, int(cx) + 61):
        sc = 0.0
        for i in range(nw):
            j = x + i
            if 0 <= j < 512: sc += min(prof_d[i], prof_a[j])
        if sc > best: best, bx = sc, x
    by = base - foot(ds)
    return ds, int(bx), int(by)


def strip(frames, rect, col, cell):
    """rest + 2..7 + rest on the card colour, each drawn the way the game draws it (rect at the rest sprite's scale)"""
    x0, y0, x1, y1 = rect; k = cell / 512.0
    W, H = int((x1 - x0) * k), int((y1 - y0) * k)
    sheet = Image.new('RGB', (len(frames) * (W + 8), H), col)
    for i, f in enumerate(frames):
        sheet.paste(Image.fromarray(f).resize((W, H), Image.LANCZOS), (i * (W + 8), 0), Image.fromarray(f).resize((W, H), Image.LANCZOS))
    return sheet


def main():
    report = {}
    gif = []
    for sym, name in ART.items():
        if ONLY and sym not in ONLY: continue
        art = np.asarray(Image.open(SHIPPED / f'{name}.png').convert('RGBA')).copy()
        area_art = float((art[..., 3] > 40).sum())
        cands = {}
        combos = ['aa', 'bb'] + ([PICK[sym]] if PICK.get(sym) not in (None, 'aa', 'bb') else [])
        for c in combos:
            sheets = [HERE / 'delivery' / f'{sym}_2to4-{c[0]}.png', HERE / 'delivery' / f'{sym}_5to7-{c[1]}.png']
            if not all(p.exists() for p in sheets): continue
            placed, info = {}, {}
            for si, sh in enumerate(sheets):
                draws = [detint(d) for d in sf.split_columns(str(sh), 3, 'key')]
                nums = [2, 3, 4] if si == 0 else [5, 6, 7]
                sc = {n: float(np.sqrt(area_art / max(1.0, (d[..., 3] > 40).sum()))) for n, d in zip(nums, draws)}
                rest_like = [sc[n] for n in nums if n not in NOT_REST[sym]] or [sc[nums[0]]]
                s = float(np.median(rest_like))
                for n, d in zip(nums, draws):
                    dm = match_main_colours(d, art)
                    placed[n] = place(dm, s, art)
                    info[n] = dict(scale_sheet=round(s, 4), scale_own=round(sc[n], 4), h_rel=round(placed[n][0].shape[0] / (sf.bbox(art[..., 3] > 40)[3] - sf.bbox(art[..., 3] > 40)[1]), 3))
            # canvas: union of every drawing and the art, + PAD, even
            xs0 = [0] + [bx for _, bx, _ in placed.values()]; ys0 = [0] + [by for _, _, by in placed.values()]
            xs1 = [512] + [bx + f.shape[1] for f, bx, _ in placed.values()]; ys1 = [512] + [by + f.shape[0] for f, _, by in placed.values()]
            ab = sf.bbox(art[..., 3] > 40)
            boxes = [ab] + [(bx, by, bx + f.shape[1], by + f.shape[0]) for f, bx, by in placed.values()]
            rx0 = min(b[0] for b in boxes) - PAD; ry0 = min(b[1] for b in boxes) - PAD
            rx1 = max(b[2] for b in boxes) + PAD; ry1 = max(b[3] for b in boxes) + PAD
            rx0 -= rx0 % 2; ry0 -= ry0 % 2; rx1 += rx1 % 2; ry1 += ry1 % 2
            rect = (int(rx0), int(ry0), int(rx1), int(ry1))
            def on_rect(img, x, y):
                out = np.zeros((rect[3] - rect[1], rect[2] - rect[0], 4), np.uint8)
                X, Y = x - rect[0], y - rect[1]
                h, w = img.shape[:2]
                sx0, sy0 = max(0, -X), max(0, -Y)
                dx0, dy0 = max(0, X), max(0, Y)
                cw = min(w - sx0, out.shape[1] - dx0); ch = min(h - sy0, out.shape[0] - dy0)
                out[dy0:dy0 + ch, dx0:dx0 + cw] = img[sy0:sy0 + ch, sx0:sx0 + cw]
                return out
            rest = on_rect(art, 0, 0)
            frames = {n: on_rect(f, bx, by) for n, (f, bx, by) in placed.items()}
            cands[c] = dict(rect=rect, frames=frames, rest=rest, info=info)
        if not cands: continue
        # review strips: both candidates, reel size (1920 desktop ~ 150 px cell) and 2x
        rows = []
        for c, v in cands.items():
            seq = [v['rest']] + [v['frames'][n] for n in range(2, 8)] + [v['rest']]
            rows += [strip(seq, v['rect'], (243, 230, 196), 150), strip(seq, v['rect'], (243, 230, 196), 300), strip(seq, v['rect'], (40, 52, 44), 150)]
        Wm = max(r.width for r in rows); Hs = sum(r.height + 10 for r in rows)
        sheet = Image.new('RGB', (Wm, Hs), (20, 20, 20)); y = 0
        for r in rows: sheet.paste(r, (0, y)); y += r.height + 10
        sheet.save(REVIEW / f'{sym}_strip.jpg', quality=88)
        report[sym] = {c: dict(rect=v['rect'], info=v['info']) for c, v in cands.items()}
        print(sym, json.dumps(report[sym]))
        pick = PICK.get(sym)
        if WRITE and pick:
            v = cands[pick]; OUT.mkdir(exist_ok=True)
            for n in range(2, 8):
                Image.fromarray(v['frames'][n]).save(OUT / f'{sym.lower()}_f{n}.webp', 'WEBP', lossless=True, quality=100, method=6, exact=True)
            report[sym]['picked'] = pick; report[sym]['rect_art_px'] = list(v['rect'])
            report[sym]['working_canvas_edge_alpha'] = 0
            report[sym]['edge_alpha_max'] = {str(n): int(max(f[0, :, 3].max(), f[-1, :, 3].max(), f[:, 0, 3].max(), f[:, -1, 3].max())) for n, f in v['frames'].items()}
    prev = json.load(open(REVIEW / 'report.json')) if (REVIEW / 'report.json').exists() else {}
    prev.update(report)
    json.dump(prev, open(REVIEW / 'report.json', 'w'), indent=1)


if __name__ == '__main__':
    main()
