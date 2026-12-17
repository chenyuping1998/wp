# -*- coding: utf-8 -*-
"""飛碟獎圖逐格：收圖 → 遊戲圖集（2026-12-05）。

用 skill frame-animation 的 symbol_frames.py：切格 → 以不動部位對位到遊戲現用圖 → 不動區用原圖像素 → 出 2–7 張。
輸出 static/assets/sprites/symbolCels/<code>_cel.webp（3x2 格、每格 CEL px；圖案佔中間 2/3＝遊戲的 1.5 倍視窗）
與 D:/stake-tmp/saucer_cels/ 的連續格總覽（暫存）。

    python design/逐格_20261205/process.py [h1 h2 ...]
"""
import os, sys, json
from pathlib import Path
import numpy as np, cv2
from PIL import Image
from scipy import ndimage as ndi

HERE = Path(__file__).resolve().parent
APP = HERE.parents[1]
sys.path.insert(0, str(APP.parents[1] / '.claude' / 'skills' / 'frame-animation' / 'scripts'))
os.environ.setdefault('FRAME_ANIM_KEY', 'costume')     # the cow's pink nose and ears sit close to magenta
import symbol_frames as sf                               # noqa: E402

GAME = APP / 'static' / 'assets' / 'sprites' / 'sushiSymbols'
OUT = APP / 'static' / 'assets' / 'sprites' / 'symbolCels'
REVIEW = Path('D:/stake-tmp/saucer_cels')      # review strips are scratch, not kept in the project
GAME_SIZE, MARGIN = 256, 64          # canvas (256 + 2*64) = 384 = 1.5x the art: the same view as the old win acts
CEL = GAME_SIZE + 2 * MARGIN

# fixed parts as fractions of the art's bounding box (what never moves in any drawing)
SYMBOLS = {
    'h1': dict(fixed=sf.rects((0.42, 0.58, 0.78, 1.0))),           # the grip
    'h2': dict(fixed=sf.rects((0.0, 0.8, 1.0, 1.0))),             # the neck ring
    'h3': dict(fixed=sf.rects((0.0, 0.82, 1.0, 1.0))),            # the brim
    'h4': dict(fixed=sf.rects((0.15, 0.84, 0.85, 1.0))),          # the bottle's foot
    's': dict(fixed=sf.rects((0.15, 0.62, 0.85, 1.0))),           # the lower rim
    'p': dict(fixed=sf.rects((0.32, 0.6, 0.72, 1.0))),            # collar and bell
}


def magenta_left(a):
    r, g, b, al = [a[..., i].astype(int) for i in range(4)]
    return int(((al > 30) & (r > g + 60) & (b > g + 40)).sum())


def clean_magenta(a):
    """pink-violet fringe the keyer left (the cow's own pink is r>>b; magenta has b high too)"""
    a = a.copy(); r, g, b = [a[..., i].astype(int) for i in range(3)]
    bad = (r > g + 60) & (b > g + 60) & (b > 0.7 * r)
    a[bad, 3] = 0
    return a


def export(code, finals):
    OUT.mkdir(parents=True, exist_ok=True)
    tiles = [clean_magenta(np.asarray(sf.half(finals[n]))) for n in range(2, 8)]
    atlas = np.zeros((CEL * 2, CEL * 3, 4), np.uint8)
    for i, t in enumerate(tiles):
        atlas[(i // 3) * CEL:(i // 3 + 1) * CEL, (i % 3) * CEL:(i % 3 + 1) * CEL] = t
    Image.fromarray(atlas).save(OUT / f'{code}_cel.webp', 'WEBP', lossless=True, method=6)
    return [magenta_left(t) for t in tiles], (OUT / f'{code}_cel.webp').stat().st_size


def base_anchor(a, band=0.08):
    """(x, y) of the object's foot: the centre of the ink in the lowest `band` of its height, and the bottom row.
    Every symbol here stands on a part that does not move (grip, neck ring, brim, bottle foot, bust, rim, collar)."""
    m = a[..., 3] > 60
    ys, xs = np.where(m)
    y1 = ys.max(); h = y1 - ys.min() + 1
    sel = ys >= y1 - max(3, int(band * h))
    return float(xs[sel].mean()), float(y1 + 1)


def place(d, s, at, S):
    """warp drawing d by scale s so its foot lands on `at`"""
    ax, ay = base_anchor(d)
    M = np.array([[s, 0, at[0] - s * ax], [0, s, at[1] - s * ay]], np.float32)
    return sf.warp(d, M, (S, S))


def register_sheet(draws, rest_i, orig, S):
    """one scale per sheet from its rest drawing (box to the game art's box), feet on the game art's foot, then one
    ECC (scale + shift) of the rest drawing onto the game art, applied to the whole sheet"""
    gm = orig[..., 3] > 40
    gb = sf.bbox(gm)
    g_at = base_anchor(orig)
    if rest_i is None:
        # W: no rest drawing — scale by the ring width (the widest the badge gets; the antenna is narrower)
        ws = [np.ptp(np.where((d[..., 3] > 40).any(0))[0]) + 1 for d in draws]
        s0 = (gb[2] - gb[0]) / float(np.median(ws))
        probe = None
    else:
        r = draws[rest_i]
        rb = sf.bbox(r[..., 3] > 40)
        s0 = float(np.sqrt((gb[2] - gb[0]) / (rb[2] - rb[0]) * (gb[3] - gb[1]) / (rb[3] - rb[1])))
        probe = r
    fix = np.eye(3, dtype=np.float32)
    note = {'s0': s0}
    if probe is not None:
        moved = place(probe, s0, g_at, S)
        W, cc = sf.ecc(orig, moved, ndi.binary_dilation(gm, iterations=6))
        note['ecc'] = cc
        if cc > 0.6 and abs(W[0, 0] - 1) < 0.08 and abs(W[0, 1]) < 0.05:
            fix = np.vstack([W, [0, 0, 1]]).astype(np.float32)
    out = []
    for d in draws:
        moved = place(d, s0, g_at, S)
        out.append(sf.warp(moved, fix, (S, S)) if probe is not None else moved)
    return out, note


def finish(code, orig, regs, rest, report, notes):
    S = orig.shape[0]
    w, dyn = sf.static_weight([regs[n] for n in range(2, 8)], rest, orig)
    finals = {n: sf.lerp(orig, regs[n], w) for n in range(2, 8)}
    mag, size = export(code, finals)
    gm = ndi.binary_dilation(orig[..., 3] > 40, iterations=2)
    diffs = {n: float(np.abs(sf.gray(regs[n]).astype(int) - sf.gray(orig).astype(int))[gm & ~dyn].mean()) for n in range(2, 8)}
    report[code] = {'sheets': notes, 'static_diff': diffs, 'dynamic_share': float(dyn.mean()), 'magenta_left': mag, 'bytes': size}
    tiles = []
    for n in range(1, 9):
        t = orig if n in (1, 8) else finals[n]
        bg = np.zeros((S, S, 4), np.uint8); bg[..., :3] = (60, 70, 110); bg[..., 3] = 255
        tiles.append(sf.over(t, bg)[..., :3])
    strip = np.hstack(tiles)
    Image.fromarray(strip).resize((strip.shape[1] // 3, strip.shape[0] // 3), Image.LANCZOS).save(REVIEW / f'strip_{code}.jpg', quality=88)
    return finals


def game_canvas(code):
    S = CEL * sf.K; off = MARGIN * sf.K
    g = sf.load(str(GAME / f'{code}.png'), 'key')
    g2 = cv2.resize(g, (GAME_SIZE * sf.K, GAME_SIZE * sf.K), interpolation=cv2.INTER_AREA)
    orig = np.zeros((S, S, 4), np.uint8); orig[off:off + GAME_SIZE * sf.K, off:off + GAME_SIZE * sf.K] = g2
    return orig, S


def run_object(code, spec, report):
    orig, S = game_canvas(code)
    a = sf.split_columns(str(HERE / 'out' / f'sym_{code}_1to4.png'), 4)
    b = sf.split_columns(str(HERE / 'out' / f'sym_{code}_5to8.png'), 4)
    ra, na = register_sheet(a, 0, orig, S)
    rb, nb = register_sheet(b, 3, orig, S)
    regs = {n: ra[n - 1] for n in range(1, 5)} | {n: rb[n - 5] for n in range(5, 9)}
    return finish(code, orig, regs, regs[1], report, [na, nb])


def run_w(report):
    """W: a round badge, drawings 2-7 on two three-column sheets, no rest drawing; the ring and collar are the frame."""
    orig, S = game_canvas('w')
    a = sf.split_columns(str(HERE / 'out' / 'sym_w_2to4.png'), 3)
    b = sf.split_columns(str(HERE / 'out' / 'sym_w_5to7.png'), 3)
    ra, na = register_sheet(a, None, orig, S)
    rb, nb = register_sheet(b, None, orig, S)
    regs = {n: ra[n - 2] for n in range(2, 5)} | {n: rb[n - 5] for n in range(5, 8)}
    return finish('w', orig, regs, orig, report, [na, nb])


def main():
    REVIEW.mkdir(exist_ok=True)
    want = sys.argv[1:] or list(SYMBOLS) + ['w']
    report = {}
    for code in want:
        if code == 'w': run_w(report)
        else: run_object(code, SYMBOLS[code], report)
        r = report[code]
        print(f"{code}: static diff {[round(v, 1) for v in r['static_diff'].values()]}  sheets {[{k: round(v, 3) for k, v in x.items()} for x in r['sheets']]}  magenta {r['magenta_left']}  {r['bytes'] // 1024} KB")
    old = json.loads((REVIEW / 'report.json').read_text(encoding='utf-8')) if (REVIEW / 'report.json').exists() else {}
    old.update(report)
    (REVIEW / 'report.json').write_text(json.dumps(old, indent=1, default=float), encoding='utf-8')


if __name__ == '__main__':
    main()
