# -*- coding: utf-8 -*-
"""Hypno Monkey (copied from Pickle Panic's export_game_frames.py, 2026-11-20): frame-act drawings (work/final_<SYM>.npz) -> game textures with EXACTLY the shipped symbols' geometry.

Geometry. process.py / prep_frames.py worked on symbol_frames' canvas: game_size 384 at 2x, so the shipped 512 px art
was resized (cubic) into the central 768 px of a (384 + 2*margin)*2 canvas. One 512-art pixel is 1.5 canvas px:

    art_x = (canvas_x - 2*margin) / 1.5            (margin 64 -> offset 128; H3 is re-registered with margin 192)

Each symbol gets its own frame rectangle in ART pixels (`rect`, may reach outside 0..512 where the act leaves the
square: H1's top bun, H3's rings, P's lid, W's hat), the union of every drawing's alpha and the shipped art's, plus
PAD px, snapped to even pixels. A frame file is that rectangle at 1 file px per art px, so in the game the drawing is
drawn at the resting sprite's scale with its anchor moved (symbolFrameAct.ts `canvas`). The resample is one
premultiplied LANCZOS resize with a float box (canvas -> art is an exact affine map, no rounding of the placement).

Proof: the same export applied to `orig` (the resting art on the working canvas) is diffed against the shipped PNG.
The written frames are shipped + (export(f_n) - export(orig)) (Plumed Altar's on_shipped): the shipped file's own
pixels wherever the drawing equals the resting art, so nothing shifts or boils at the swaps into and out of the act.

Also checked per written frame: alpha on the file's border (must be 0), magenta-tinted visible pixels (none of these
subjects is magenta), and the lossy-vs-lossless shift on the areas that do not move (decides the format).

    /Applications/anaconda3/bin/python3 export_game_frames.py            # proof + write static/assets/sprites/hypnoSymbols/frames/*.webp
    /Applications/anaconda3/bin/python3 export_game_frames.py --proof    # proof only
    /Applications/anaconda3/bin/python3 export_game_frames.py --lossless # lossless webp for every symbol

Format, per symbol, measured: each frame is written as lossy WebP q92 (alpha 100) and decoded again; on the pixels
that do not move (frame == shipped art within 3 levels) both are scaled to the reel size (190 px for the 512 art,
1920 desktop) and compared. If the 99th percentile there exceeds STATIC_P99_MAX levels the symbol is written
lossless instead: 4:2:0 chroma smears the red/cream checker of the H3/H4 baskets and the H2 mustard by up to ~30
levels at full size, which would flick at the swap into and out of the act.
"""
import os, sys, json
from pathlib import Path
import numpy as np
from PIL import Image
from scipy import ndimage as ndi

HERE = Path(__file__).resolve().parent; WORK = HERE / 'work'
APP = HERE.parent.parent
SHIPPED = APP / 'static/assets/sprites/hypnoSymbols'
OUT = SHIPPED / 'frames'
PROOF = WORK / 'export'
CODES = ['H1', 'H2', 'H3', 'H4', 'H5', 'S']
GREEN = {'H3', 'S'}      # drawn on a green ground: residue is green-tinted there, magenta-tinted elsewhere
TINT = None              # set per symbol in main()
K = 1.5          # working-canvas px per art px
PAD = 6          # art px of clear room around the union, so no drawing touches the file edge
LOSSLESS = '--lossless' in sys.argv
STATIC_P99_MAX = 8.0     # levels, at reel size, on the static pixels: above it the symbol ships lossless
SHOW = float(os.environ.get('HYPNO_SHOW_PX', 120)) / 512   # reel size of the 512 art on a 1920 desktop (measured in the browser)


def premul(a):
    a = np.asarray(a.convert('RGBA') if isinstance(a, Image.Image) else a).astype(np.float64)
    a[..., :3] *= a[..., 3:4] / 255
    return a


def unpremul(P):
    P = P.copy(); P[..., 3] = P[..., 3].clip(0, 255)
    P[..., :3] = np.minimum(P[..., :3].clip(0, None), P[..., 3:4])
    a = P[..., 3:4]
    rgb = np.where(a > 0, P[..., :3] * 255 / np.maximum(a, 1e-6), 0)
    return Image.fromarray(np.dstack([rgb, a]).round().clip(0, 255).astype(np.uint8))


def on_shipped(frame, rest, shipped):
    """the drawing, with the shipped file's own pixels wherever the drawing equals the resting art.

    Plumed Altar used shipped + (frame - rest) everywhere. Here that left a GHOST: export(rest) and the shipped PNG
    differ by a few levels along every soft edge (the 512 -> 768 -> 512 round trip), and where a drawing has moved
    away from the resting outline that difference stayed behind as a faint pale outline of the resting symbol. So
    the correction (shipped - rest) is only carried where the drawing is the resting art (within 6 levels), fading
    to none over 6 levels and 1 px."""
    F, R, S = premul(frame), premul(rest), premul(shipped)
    d = np.abs(F - R).max(-1)
    w = np.clip(1 - d / 6.0, 0, 1)
    w = np.minimum(w, ndi.grey_erosion(w, size=3))
    return unpremul(F + w[..., None] * (S - R))


def art_box(alpha, off):
    ys, xs = np.where(alpha > 0)
    return [(xs.min() - off) / K, (ys.min() - off) / K, (xs.max() + 1 - off) / K, (ys.max() + 1 - off) / K]


def frame_rect(z, off, shipped):
    boxes = [art_box(z[f'f{n}'][..., 3], off) for n in range(2, 8)]
    ys, xs = np.where(np.asarray(shipped)[..., 3] > 0)
    boxes.append([xs.min(), ys.min(), xs.max() + 1, ys.max() + 1])
    x0 = min(b[0] for b in boxes) - PAD; y0 = min(b[1] for b in boxes) - PAD
    x1 = max(b[2] for b in boxes) + PAD; y1 = max(b[3] for b in boxes) + PAD
    ev = lambda v, f: int(f(v / 2) * 2)
    return [ev(x0, np.floor), ev(y0, np.floor), ev(x1, np.ceil), ev(y1, np.ceil)]


def export(arr, off, rect):
    """working-canvas RGBA -> the frame rectangle (art px), premultiplied LANCZOS with a float box"""
    X0, Y0, X1, Y1 = rect; pad = 1024
    S = arr.shape[0]
    big = Image.new('RGBa', (S + 2 * pad, S + 2 * pad), (0, 0, 0, 0))
    big.paste(Image.fromarray(arr).convert('RGBa'), (pad, pad))
    box = tuple(float(v) for v in (pad + off + K * X0, pad + off + K * Y0, pad + off + K * X1, pad + off + K * Y1))
    return big.resize((X1 - X0, Y1 - Y0), Image.LANCZOS, box=box).convert('RGBA')


def shipped_in(shipped, rect):
    X0, Y0, X1, Y1 = rect
    c = Image.new('RGBA', (X1 - X0, Y1 - Y0), (0, 0, 0, 0)); c.paste(shipped, (-X0, -Y0))
    return c


def diff(a, b, where=None):
    A, B = premul(a), premul(b)
    cover = (A[..., 3] > 0) | (B[..., 3] > 0)
    if where is not None: cover &= where
    d = np.abs(A - B).max(-1)[cover]
    def centroid(X):
        w = X[..., 3]; yy, xx = np.mgrid[:w.shape[0], :w.shape[1]]
        return (xx * w).sum() / w.sum(), (yy * w).sum() / w.sum()
    def extent(X):
        ys, xs = np.where(X[..., 3] > 128); return [int(xs.max() - xs.min() + 1), int(ys.max() - ys.min() + 1)]
    (ax, ay), (bx, by) = centroid(A), centroid(B)
    return dict(mean=round(float(d.mean()), 3), p99=round(float(np.percentile(d, 99)), 1), max=round(float(d.max()), 1),
                centroid_shift_px=[round(float(ax - bx), 3), round(float(ay - by), 3)], opaque_extent=dict(export=extent(A), shipped=extent(B)))


def tint_px(a):
    a = a.astype(int)
    return (a[..., 1] - np.maximum(a[..., 0], a[..., 2])) if TINT == 'green' else (np.minimum(a[..., 0], a[..., 2]) - a[..., 1])


def magenta(im):
    """background-tinted visible pixels (green-tinted for the green-ground symbols, magenta-tinted for the others)"""
    a = np.asarray(im)
    return int(((tint_px(a) > 25) & (a[..., 3] > 20)).sum())


def detint(im, protect):
    """visible magenta-cast pixels outside `protect` (the shipped art's own static pixels) take the nearest clean
    colour. What is left after prep_frames.py's keying are near-black ink edges with a purple cast from the
    premultiplied composition (no pink: none brighter than 120)"""
    a = np.asarray(im).copy(); al = a[..., 3].astype(int); tp = tint_px(a)
    tint = (tp > 25) & (al > 20) & ~protect
    if not tint.any():
        return im, 0
    clean = (al > 200) & ~tint & ~(tp > 25)
    _, (iy, ix) = ndi.distance_transform_edt(~clean, return_indices=True)
    a[tint, :3] = a[iy[tint], ix[tint], :3]
    return Image.fromarray(a, 'RGBA'), int(tint.sum())


def static_shift(back, exact, static):
    """decoded vs exact frame on the static pixels, at reel size: (mean, p99, max) levels"""
    sz = (max(1, round(exact.width * SHOW)), max(1, round(exact.height * SHOW)))
    A, B = premul(exact.resize(sz, Image.BOX)), premul(back.resize(sz, Image.BOX))
    m = np.asarray(Image.fromarray(static.astype(np.uint8) * 255).resize(sz, Image.BOX)) > 250
    d = np.abs(A - B).max(-1)[m]
    return [round(float(d.mean()), 2), round(float(np.percentile(d, 99)), 1), round(float(d.max()), 1)] if d.size else [0, 0, 0]


def on(im, col):
    bg = Image.new('RGBA', im.size, col + (255,)); return Image.alpha_composite(bg, im).convert('RGB')


def main():
    proof_only = '--proof' in sys.argv
    PROOF.mkdir(parents=True, exist_ok=True)
    report = {}
    global TINT
    for code in [a for a in sys.argv[1:] if not a.startswith('-')] or CODES:
        TINT = 'green' if code in GREEN else 'magenta'
        z = np.load(WORK / f'final_{code}.npz')
        margin = int(z['margin']) if 'margin' in z.files else 64
        off = 2 * margin
        shipped = Image.open(SHIPPED / f'{code.lower()}.png').convert('RGBA')
        rect = frame_rect(z, off, shipped)
        sh = shipped_in(shipped, rect)
        rest = export(z['orig'], off, rect)
        r = {'margin': margin, 'ground': TINT, 'rect_art_px': rect, 'size': [rect[2] - rect[0], rect[3] - rect[1]],
             'export_of_rest_vs_shipped': diff(rest, sh),
             # the working canvas itself: does any drawing reach its edge (then it was cut before this script)?
             'working_canvas_edge_alpha': int(max(max(z[f'f{n}'][..., 3][[0, -1], :].max(), z[f'f{n}'][..., 3][:, [0, -1]].max()) for n in range(2, 8)))}
        if r['working_canvas_edge_alpha'] > 0:
            # the drawing was already cut by the registration canvas: re-register with a larger margin
            # (prep_frames.py register <SYM> --margin 192), never ship it
            sys.exit(f'{code}: a drawing touches the working canvas edge (alpha {r["working_canvas_edge_alpha"]}): it was cut before export')
        exp = {n: export(z[f'f{n}'], off, rect) for n in range(2, 8)}
        frames = {n: on_shipped(exp[n], rest, sh) for n in range(2, 8)}
        # rest-art residue: pixels visible in the written frame (alpha > 2) where the drawing itself is empty
        r['rest_residue_px'] = {n: int(((np.asarray(frames[n])[..., 3] > 2) & (np.asarray(exp[n])[..., 3] == 0)).sum()) for n in exp}
        moving = np.zeros(sh.size[::-1], bool)
        for im in frames.values():
            moving |= np.abs(premul(im) - premul(sh)).max(-1) > 3
        static = ~ndi.binary_dilation(moving, iterations=3) & (premul(sh)[..., 3] > 0)
        r['magenta_px_before_detint'] = {n: magenta(im) for n, im in frames.items()}
        shipped_static = np.zeros(sh.size[::-1], bool)
        detinted = {}
        for n in list(frames):
            same = np.abs(premul(frames[n]) - premul(sh)).max(-1) <= 3
            frames[n], detinted[n] = detint(frames[n], same)
        r['detinted_px'] = detinted
        r['edge_alpha_max'] = {n: int(max(np.asarray(im)[..., 3][[0, -1], :].max(), np.asarray(im)[..., 3][:, [0, -1]].max())) for n, im in frames.items()}
        r['magenta_px'] = {n: magenta(im) for n, im in frames.items()}
        r['static_share_of_rest'] = round(float(static.sum() / max(1, (premul(sh)[..., 3] > 0).sum())), 3)
        print(code, 'residue', r['rest_residue_px'], 'rect', rect, 'rest vs shipped', json.dumps(r['export_of_rest_vs_shipped']), 'edge', r['edge_alpha_max'], 'magenta', r['magenta_px'])
        # proof sheet: shipped | export of rest | |diff| x4
        dimg = Image.fromarray((np.abs(premul(rest) - premul(sh)).max(-1) * 4).clip(0, 255).astype(np.uint8)).convert('RGB')
        sheet = Image.new('RGB', (sh.width * 3, sh.height)); sheet.paste(on(sh, (40, 40, 52)), (0, 0)); sheet.paste(on(rest, (40, 40, 52)), (sh.width, 0)); sheet.paste(dimg, (sh.width * 2, 0))
        sheet.save(PROOF / f'{code}_proof.png')
        if not proof_only:
            OUT.mkdir(exist_ok=True)
            files = []
            lossy_shift = {}
            lossless = LOSSLESS
            if not lossless:
                for n, im in frames.items():
                    path = OUT / f'{code.lower()}_f{n}.webp'
                    im.save(path, 'WEBP', quality=92, alpha_quality=100, method=6)
                    lossy_shift[n] = static_shift(Image.open(path).convert('RGBA'), im, static)
                lossless = max(v[1] for v in lossy_shift.values()) > STATIC_P99_MAX
            r['lossy_static_shift_at_reel_size'] = lossy_shift
            r['format'] = 'lossless' if lossless else 'lossy q92'
            for n, im in frames.items():
                path = OUT / f'{code.lower()}_f{n}.webp'
                if lossless:
                    im.save(path, 'WEBP', lossless=True, quality=100, method=6, exact=True)
                back = Image.open(path).convert('RGBA')
                files.append(dict(file=path.name, bytes=path.stat().st_size, all=diff(back, im)['mean'],
                                  static_shift_at_reel_size=static_shift(back, im, static), back_magenta=magenta(back)))
            r['webp'] = files
            # review strips: shipped | f2..f7 | shipped, on the game's lilac tile and on a dark ground; 1:1 and at reel size
            seq = [sh] + [Image.open(OUT / f'{code.lower()}_f{n}.webp').convert('RGBA') for n in range(2, 8)] + [sh]
            for name, col in (('light', (226, 222, 236)), ('dark', (24, 22, 34))):
                strip = Image.new('RGB', (sh.width * 8, sh.height))
                for i, im in enumerate(seq): strip.paste(on(im, col), (i * sh.width, 0))
                strip.save(PROOF / f'{code}_strip_{name}.jpg', quality=90)
        report[code] = r
    if not proof_only:
        old = json.load(open(PROOF / 'export_report.json')) if (PROOF / 'export_report.json').exists() else {}
        old.update(report)
        files = [w for c in CODES if c in old for w in old[c].get('webp', [])]
        old['_totals'] = dict(files=len(files), download_bytes=sum(w['bytes'] for w in files),
                              gpu_bytes=sum(old[c]['size'][0] * old[c]['size'][1] * 4 * 6 for c in CODES if c in old),
                              format={c: old[c].get('format') for c in CODES if c in old})
        print(json.dumps(old['_totals']))
        json.dump(old, open(PROOF / 'export_report.json', 'w'), indent=1)
    else:
        json.dump(report, open(PROOF / 'proof_report.json', 'w'), indent=1)


if __name__ == '__main__':
    main()
