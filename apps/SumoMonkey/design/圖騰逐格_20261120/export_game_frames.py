# -*- coding: utf-8 -*-
"""Sumo Monkey: frame-act drawings (work/final_<SYM>.npz from process.py) -> game textures with EXACTLY the shipped
symbols' geometry. Copied from Hypno Monkey's export_game_frames.py (itself from Pickle Panic's), with the paper card.

    /Applications/anaconda3/bin/python3 export_game_frames.py H1      # one symbol per run; writes the webp files
    /Applications/anaconda3/bin/python3 export_game_frames.py H1 --proof
    /Applications/anaconda3/bin/python3 export_game_frames.py --totals

Geometry. process.py works on a canvas where one 512-art pixel is K = 1.5 canvas px, art (0, 0) at canvas (off, off),
off = 2 * margin.
  W, S, P   the game draws w.png / s.png / p.png. A frame file covers the art-px rectangle `rect` (it may reach outside
            0..512 where the act leaves the square), 1 file px per art px.
  H1-H4     the game draws h{n}_tile.png: design/sumo_frame_high_symbols.py puts the cut-out h{n}.png (cropped to its
            alpha box b, resized with PIL to (round(bw*s), round(bh*s)), s = 0.94*477/max(bw, bh)) at P0 = (256 - w'//2,
            256 - h'//2) on the low_label card with a salmon rule. Every drawing is pasted back with THAT map (the rest
            drawing's scale and anchor, per axis w'/bw and h'/bh as PIL rounded them), on the same card, so the card,
            its rule and the object's size never change between drawings. A frame file covers the TILE-px rectangle
            `rect` (the card is 18..495; H1's lid, H2's cloth, H4's toe leave it upward).
  Either way the game draws the file at the resting sprite's scale with its anchor moved (symbolFrameAct.ts `rect`).

Composition at export: on_shipped() (Pickle, 11-20): the shipped file's own pixels wherever the frame equals the resting
art (within 6 levels, 1 px eroded), the frame elsewhere. No `shipped + (frame - rest)`: that left a ghost of the old
outline. Proof: the export of the resting art (orig) is diffed against the shipped PNG (report export_of_rest_vs_shipped).

Checks per written frame: alpha on the file border (must be 0), magenta-tinted visible pixels (none of these subjects is
magenta), the lossy-vs-lossless shift on the static pixels at reel size (decides the format: q92 unless p99 > 8 levels).
Also: crispness of drawing 1 vs the shipped art at reel size (gradient and dark-outline ratio), and the level jump at the
swaps rest -> 2 and 7 -> rest on the moving region at reel size.
Reel size, COMPUTED (not measured in a browser): 1920x1080 desktop, game box 1422x800 -> 1.35 px per unit; board
BOARD_SHRINK 0.89; cell 140 -> 168 px; H tiles fill the cell (168 px for 512), W/S/P SPECIAL_SYMBOL_SIZE 0.88 (148 px).
"""
import os, sys, json
from pathlib import Path
import numpy as np, cv2
from PIL import Image, ImageDraw
from scipy import ndimage as ndi

HERE = Path(__file__).resolve().parent; WORK = HERE / 'work'
APP = HERE.parent.parent
SHIPPED = APP / 'static/assets/sprites/sumoSymbols'
OUT = SHIPPED / 'frames'
PROOF = WORK / 'export'
QA = APP / 'design/qa/1120-symbol-frames'
CODES = ['H1', 'H2', 'H3', 'H4', 'W', 'S', 'P']
TILES = {'H1', 'H2', 'H3', 'H4'}
K = 1.5
PAD = 6
STATIC_P99_MAX = 8.0
SHOW_PX = {'H1': 168, 'H2': 168, 'H3': 168, 'H4': 168, 'W': 148, 'S': 148, 'P': 148}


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
    F, R, S = premul(frame), premul(rest), premul(shipped)
    d = np.abs(F - R).max(-1)
    w = np.clip(1 - d / 6.0, 0, 1)
    w = np.minimum(w, ndi.grey_erosion(w, size=3))
    return unpremul(F + w[..., None] * (S - R))


# ── the card (design/sumo_frame_high_symbols.py, the same steps) ───────────────────────────────────────────────
SALMON = (198, 118, 92, 255); INSET, RULE = 34, 7; ART_FILL = 0.94


def card_and_map(code):
    tile = Image.open(SHIPPED / 'low_label.png').convert('RGBA')
    x0, y0, x1, y1 = tile.getchannel('A').getbbox()
    out = tile.copy()
    ImageDraw.Draw(out).rounded_rectangle((x0 + INSET, y0 + INSET, x1 - INSET, y1 - INSET), radius=18, outline=SALMON, width=RULE)
    inner = round((x1 - x0) * ART_FILL)
    art = Image.open(SHIPPED / f'{code.lower()}.png').convert('RGBA')
    b = art.getchannel('A').getbbox()
    bw, bh = b[2] - b[0], b[3] - b[1]
    s = inner / max(bw, bh)
    w2, h2 = round(bw * s), round(bh * s)
    cx, cy = (x0 + x1) // 2, (y0 + y1) // 2
    P0 = (cx - w2 // 2, cy - h2 // 2)
    # tile = P0 + (art - b0) * (w2/bw, h2/bh)
    m = dict(b0=(b[0], b[1]), sx=w2 / bw, sy=h2 / bh, P0=P0, size=(w2, h2), s=s)
    # proof that this is the shipped tile's recipe (README: 0 difference)
    ref = out.copy(); ref.alpha_composite(art.crop(b).resize((w2, h2), Image.LANCZOS), P0)
    ship = Image.open(SHIPPED / f'{code.lower()}_tile.png').convert('RGBA')
    m['recipe_vs_shipped_tile_max'] = int(np.abs(np.asarray(ref).astype(int) - np.asarray(ship).astype(int)).max())
    return out, m


def to_tile(m, ax, ay):
    return m['P0'][0] + (ax - m['b0'][0]) * m['sx'], m['P0'][1] + (ay - m['b0'][1]) * m['sy']


def to_art(m, tx, ty):
    return m['b0'][0] + (tx - m['P0'][0]) / m['sx'], m['b0'][1] + (ty - m['P0'][1]) / m['sy']


def export(arr, off, rect, m=None):
    """working-canvas RGBA -> the frame rectangle (sprite px), premultiplied LANCZOS with a float box"""
    X0, Y0, X1, Y1 = rect; pad = 1024
    S = arr.shape[0]
    if m is None:
        ax0, ay0, ax1, ay1 = X0, Y0, X1, Y1
    else:
        ax0, ay0 = to_art(m, X0, Y0); ax1, ay1 = to_art(m, X1, Y1)
    big = Image.new('RGBa', (S + 2 * pad, S + 2 * pad), (0, 0, 0, 0))
    big.paste(Image.fromarray(arr).convert('RGBa'), (pad, pad))
    box = tuple(float(v) for v in (pad + off + K * ax0, pad + off + K * ay0, pad + off + K * ax1, pad + off + K * ay1))
    return big.resize((X1 - X0, Y1 - Y0), Image.LANCZOS, box=box).convert('RGBA')


def placed(im, rect, size=512):
    """a 512 px sprite image placed in the frame rectangle"""
    X0, Y0, X1, Y1 = rect
    c = Image.new('RGBA', (X1 - X0, Y1 - Y0), (0, 0, 0, 0)); c.paste(im, (-X0, -Y0))
    return c


def art_box(alpha, off):
    ys, xs = np.where(alpha > 0)
    return [(xs.min() - off) / K, (ys.min() - off) / K, (xs.max() + 1 - off) / K, (ys.max() + 1 - off) / K]


def frame_rect(z, off, shipped_sprite, m):
    boxes = []
    for n in range(2, 8):
        b = art_box(z[f'f{n}'][..., 3], off)
        if m is not None:
            x0, y0 = to_tile(m, b[0], b[1]); x1, y1 = to_tile(m, b[2], b[3]); b = [x0, y0, x1, y1]
        boxes.append(b)
    ys, xs = np.where(np.asarray(shipped_sprite)[..., 3] > 0)
    boxes.append([xs.min(), ys.min(), xs.max() + 1, ys.max() + 1])
    x0 = min(b[0] for b in boxes) - PAD; y0 = min(b[1] for b in boxes) - PAD
    x1 = max(b[2] for b in boxes) + PAD; y1 = max(b[3] for b in boxes) + PAD
    ev = lambda v, f: int(f(v / 2) * 2)
    return [ev(x0, np.floor), ev(y0, np.floor), ev(x1, np.ceil), ev(y1, np.ceil)]


def diff(a, b, where=None):
    A, B = premul(a), premul(b)
    cover = (A[..., 3] > 0) | (B[..., 3] > 0)
    if where is not None: cover &= where
    d = np.abs(A - B).max(-1)[cover]
    return dict(mean=round(float(d.mean()), 3), p99=round(float(np.percentile(d, 99)), 1), max=round(float(d.max()), 1))


def tint_px(a):
    a = a.astype(int); return np.minimum(a[..., 0], a[..., 2]) - a[..., 1]


def magenta(im):
    a = np.asarray(im); return int(((tint_px(a) > 25) & (a[..., 3] > 20)).sum())


def detint(im, protect):
    a = np.asarray(im).copy(); al = a[..., 3].astype(int); tp = tint_px(a)
    tint = (tp > 25) & (al > 20) & ~protect
    if not tint.any(): return im, 0
    clean = (al > 200) & ~(tp > 25)
    _, (iy, ix) = ndi.distance_transform_edt(~clean, return_indices=True)
    a[tint, :3] = a[iy[tint], ix[tint], :3]
    return Image.fromarray(a, 'RGBA'), int(tint.sum())


def at_reel(im, code):
    k = SHOW_PX[code] / 512
    return im.resize((max(1, round(im.width * k)), max(1, round(im.height * k))), Image.BOX)


def static_shift(back, exact, static, code):
    k = SHOW_PX[code] / 512
    sz = (max(1, round(exact.width * k)), max(1, round(exact.height * k)))
    A, B = premul(exact.resize(sz, Image.BOX)), premul(back.resize(sz, Image.BOX))
    mm = np.asarray(Image.fromarray(static.astype(np.uint8) * 255).resize(sz, Image.BOX)) > 250
    d = np.abs(A - B).max(-1)[mm]
    return [round(float(d.mean()), 2), round(float(np.percentile(d, 99)), 1), round(float(d.max()), 1)] if d.size else [0, 0, 0]


def reel_level(a, b, region, code):
    """mean |a - b| (max over channels, premultiplied) at reel size, inside `region` (bool, frame px)"""
    A, B = premul(at_reel(a, code)), premul(at_reel(b, code))
    mm = np.asarray(Image.fromarray(region.astype(np.uint8) * 255).resize((A.shape[1], A.shape[0]), Image.BOX)) > 127
    return round(float(np.abs(A - B).max(-1)[mm].mean()), 2) if mm.any() else 0.0


def edge_stats(im, region, code):
    R = premul(at_reel(im, code)); s = (R.shape[1], R.shape[0])
    mm = np.asarray(Image.fromarray(region.astype(np.uint8) * 255).resize(s, Image.BOX)) > 127
    lum = R[..., :3].mean(-1); al = R[..., 3]
    gx = cv2.Sobel(lum.astype(np.float32), cv2.CV_32F, 1, 0); gy = cv2.Sobel(lum.astype(np.float32), cv2.CV_32F, 0, 1)
    grad = np.hypot(gx, gy); dark = (al > 128) & (lum < 0.25 * al)
    return float(grad[mm].mean()), float(dark[mm].mean())


def on(im, col):
    bg = Image.new('RGBA', im.size, col + (255,)); return Image.alpha_composite(bg, im).convert('RGB')


def build(code, z, rect, off, m, card):
    """export one canvas picture into the frame rectangle, on the card for H1-H4"""
    def one(arr):
        obj = export(arr, off, rect, m)
        if m is None: return obj
        base = placed(card, rect); base.alpha_composite(obj); return base
    return one


def main():
    args = [a for a in sys.argv[1:] if not a.startswith('-')]
    PROOF.mkdir(parents=True, exist_ok=True)
    rp = PROOF / 'export_report.json'
    old = json.load(open(rp)) if rp.exists() else {}
    if '--totals' in sys.argv:
        files = [w for c in CODES if c in old for w in old[c].get('webp', [])]
        old['_totals'] = dict(files=len(files), download_bytes=sum(w['bytes'] for w in files),
                              gpu_bytes=sum(old[c]['size'][0] * old[c]['size'][1] * 4 * 6 for c in CODES if c in old),
                              format={c: old[c].get('format') for c in CODES if c in old})
        print(json.dumps(old['_totals'])); json.dump(old, open(rp, 'w'), indent=1); return
    proof_only = '--proof' in sys.argv
    for code in args:
        z = np.load(WORK / f'final_{code}.npz'); margin = int(z['margin']); off = 2 * margin
        card, m = (card_and_map(code) if code in TILES else (None, None))
        shipped = Image.open(SHIPPED / (f'{code.lower()}_tile.png' if code in TILES else f'{code.lower()}.png')).convert('RGBA')
        rect = frame_rect(z, off, shipped, m)
        one = build(code, z, rect, off, m, card)
        sh = placed(shipped, rect)
        rest = one(z['orig'])
        r = {'margin': margin, 'rect_sprite_px': rect, 'size': [rect[2] - rect[0], rect[3] - rect[1]],
             'export_of_rest_vs_shipped': diff(rest, sh),
             'working_canvas_edge_alpha': int(max(max(z[f'f{n}'][..., 3][[0, -1], :].max(), z[f'f{n}'][..., 3][:, [0, -1]].max()) for n in range(2, 8)))}
        if m is not None:
            r['tile_map'] = {k: (list(v) if isinstance(v, tuple) else v) for k, v in m.items()}
        if r['working_canvas_edge_alpha'] > 0:
            sys.exit(f'{code}: a drawing touches the working canvas edge: re-register with a larger margin')
        exp = {n: one(z[f'f{n}']) for n in range(2, 8)}
        frames = {n: on_shipped(exp[n], rest, sh) for n in range(2, 8)}
        r['rest_residue_px'] = {n: int(((np.asarray(frames[n])[..., 3] > 2) & (np.asarray(exp[n])[..., 3] == 0)).sum()) for n in exp}
        moving = np.zeros(sh.size[::-1], bool)
        for im in frames.values():
            moving |= np.abs(premul(im) - premul(sh)).max(-1) > 3
        static = ~ndi.binary_dilation(moving, iterations=3) & (premul(sh)[..., 3] > 0)
        r['magenta_px_before_detint'] = {n: magenta(im) for n, im in frames.items()}
        detinted = {}
        for n in list(frames):
            same = np.abs(premul(frames[n]) - premul(sh)).max(-1) <= 3
            frames[n], detinted[n] = detint(frames[n], same)
        r['detinted_px'] = detinted
        r['edge_alpha_max'] = {n: int(max(np.asarray(im)[..., 3][[0, -1], :].max(), np.asarray(im)[..., 3][:, [0, -1]].max())) for n, im in frames.items()}
        r['magenta_px'] = {n: magenta(im) for n, im in frames.items()}
        r['static_share_of_rest'] = round(float(static.sum() / max(1, (premul(sh)[..., 3] > 0).sum())), 3)
        # crispness and swaps, at reel size, on the region that moves
        mov = ndi.binary_dilation(moving, iterations=2)
        d1 = one(z['r1'])
        g0, k0 = edge_stats(sh, mov, code); g1, k1 = edge_stats(d1, mov, code)
        r['crisp_d1_vs_shipped'] = dict(show_px=SHOW_PX[code], grad_ratio=round(g1 / max(g0, 1e-6), 3), dark_ratio=round(k1 / max(k0, 1e-6), 3),
                                        level_d1_vs_shipped=reel_level(d1, sh, mov, code))
        r['swap_level'] = dict(rest_to_2=reel_level(sh, frames[2], mov, code), f7_to_rest=reel_level(frames[7], sh, mov, code),
                               steps=[reel_level(frames[n], frames[n + 1], mov, code) for n in range(2, 7)])
        print(code, 'rect', rect, 'rest vs shipped', r['export_of_rest_vs_shipped'], 'edge', r['edge_alpha_max'], 'magenta', r['magenta_px'],
              'crisp', r['crisp_d1_vs_shipped'], 'swap', r['swap_level'], 'tile', r.get('tile_map', {}).get('recipe_vs_shipped_tile_max'))
        dimg = Image.fromarray((np.abs(premul(rest) - premul(sh)).max(-1) * 4).clip(0, 255).astype(np.uint8)).convert('RGB')
        sheet = Image.new('RGB', (sh.width * 3, sh.height)); sheet.paste(on(sh, (40, 40, 52)), (0, 0)); sheet.paste(on(rest, (40, 40, 52)), (sh.width, 0)); sheet.paste(dimg, (sh.width * 2, 0))
        sheet.save(PROOF / f'{code}_proof.png')
        if not proof_only:
            OUT.mkdir(exist_ok=True)
            files = []; lossy_shift = {}
            for n, im in frames.items():
                path = OUT / f'{code.lower()}_f{n}.webp'
                im.save(path, 'WEBP', quality=92, alpha_quality=100, method=6)
                lossy_shift[n] = static_shift(Image.open(path).convert('RGBA'), im, static, code)
            lossless = max(v[1] for v in lossy_shift.values()) > STATIC_P99_MAX
            r['lossy_static_shift_at_reel_size'] = lossy_shift
            r['format'] = 'lossless' if lossless else 'lossy q92'
            r['per_file_format'] = {}
            for n, im in frames.items():
                path = OUT / f'{code.lower()}_f{n}.webp'
                if lossless: im.save(path, 'WEBP', lossless=True, quality=100, method=6, exact=True)
                else:
                    # 4:2:0 chroma can bleed a purple cast into a dark half-transparent edge pixel (w_f7, 11-20: one
                    # pixel, alpha 48): that file goes up to q96, then lossless, until the decoded file has none
                    fmt = 'q92'
                    for q in (96, None):
                        if magenta(Image.open(path).convert('RGBA')) == 0: break
                        if q: im.save(path, 'WEBP', quality=q, alpha_quality=100, method=6); fmt = f'q{q}'
                        else: im.save(path, 'WEBP', lossless=True, quality=100, method=6, exact=True); fmt = 'lossless'
                    r['per_file_format'][n] = fmt
                back = Image.open(path).convert('RGBA')
                files.append(dict(file=path.name, bytes=path.stat().st_size, all=diff(back, im)['mean'],
                                  static_shift_at_reel_size=static_shift(back, im, static, code), back_magenta=magenta(back),
                                  back_edge_alpha=int(max(np.asarray(back)[..., 3][[0, -1], :].max(), np.asarray(back)[..., 3][:, [0, -1]].max()))))
            r['webp'] = files
            r['gpu_bytes'] = r['size'][0] * r['size'][1] * 4 * 6
            # review strips: drawings 1..8 (1 and 8 = the shipped sprite) at 2.5x reel size, light and dark ground
            seq = [sh] + [Image.open(OUT / f'{code.lower()}_f{n}.webp').convert('RGBA') for n in range(2, 8)] + [sh]
            k = 2.5 * SHOW_PX[code] / 512
            tw, th = round(sh.width * k), round(sh.height * k)
            strip = Image.new('RGB', (tw * 8 + 18 * 9, th * 2 + 18 * 3), (120, 120, 120))
            for row, col in enumerate(((236, 230, 214), (30, 28, 34))):
                for i, im in enumerate(seq):
                    strip.paste(on(im.resize((tw, th), Image.LANCZOS), col), (18 + i * (tw + 18), 18 + row * (th + 18)))
            strip.save(QA / f'{code}_drawings_1to8_2.5x.png')
        old[code] = r
    json.dump(old, open(rp, 'w'), indent=1)


if __name__ == '__main__':
    main()
