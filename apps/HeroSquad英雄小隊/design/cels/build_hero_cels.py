"""Hero Squad batch 1 + 2 (2026-12-11) -> game art.

Source: E:/stake/proposals/HeroSquad英雄小隊/cels/batch{1,2}/candidate-N/<code>.png, generated from
HEROSQUAD_角色逐格生圖單.md and HEROSQUAD_獎圖場景介面生圖單.md. PICK names the candidate used for each code.

Per sheet: key out the flat background (its colour is read from the corners: magenta, or green for the mage)
-> one drawing per column -> one scale per sheet, taken from a known drawing (the rest pose, the tile at rest)
-> mode downscale onto the art grid over the 32 Hero Squad palette indices (design/palette_herosquad.json),
alpha binarised; blocks that were mostly edge fringe become outline ink -> placed on one canvas per sheet.

Character idle: the generated breathing columns are separately drawn bodies and boil when looped
(frame-animation pitfall), so the loop is the rest pose itself lifted 1 / 2 px above the belt and dropped
1 px, plus the generated blink's eyes pasted on the rest pose. Every skill starts and ends on the rest pose.
Keys only for now (in-betweens follow the pairs requests); the game picks its hold tables by sheet length.

    python design/cels/build_hero_cels.py
"""
import json
from pathlib import Path

import numpy as np
from PIL import Image, ImageOps
from scipy import ndimage

APP = Path(__file__).resolve().parents[2]
SRC = Path('E:/stake/proposals/HeroSquad英雄小隊/cels')
OUT = APP / 'static/assets/sprites/heroSquad'
PALETTE_FILE = APP / 'design/palette_herosquad.json'
PALETTE = [
    '#0f1626', '#1f1214',                      # ink
    '#5c6284', '#8f9ab8', '#d4d8e6',           # knight steel
    '#024a55', '#0a7a80',                      # knight teal
    '#3d1030', '#6e1d45', '#9a3463',           # mage plum
    '#4e5878', '#78809e',                      # mage slate
    '#4a4a22', '#6f6d30', '#9c9a48',           # archer moss
    '#b8852e', '#e0b04c',                      # archer ochre
    '#3e2620', '#6b3d2e', '#9a5e3a',           # leather
    '#8a5a1c', '#c98a2c', '#f2c25a',           # brass
    '#6e3a2a', '#c7814e', '#f0c08a',           # skin
    '#d8572a', '#ffa03a',                      # fire
    '#fcf4e6', '#e0d2bc',                      # ivory
    '#3a3c4a', '#6a6c78',                      # cold grey
]
PAL = np.array([[int(h[i:i + 2], 16) for i in (1, 3, 5)] for h in PALETTE], np.int32)
# 12-11 batch 3: ramps the base palette has no near match for (the icy rune went grey, the lilac mist grey, the
# leaf rune olive). Only the symbols that need them snap to them, so nothing already cut shifts onto a new colour.
PALETTE_EXTRA = {
    'icy': ['#243c6c', '#5484b4', '#b4cce4', '#84e4fc'],
    'lilac': ['#6c549c', '#9c6ccc', '#cc84e4'],
    'leaf': ['#3c543c', '#546c54', '#9cb46c', '#b4e454'],
    # 12-11 batch 3 backdrops (build_hero_scene): the crystal cave's navy / violet water and the lair's slate and brick
    'cave': ['#0d1238', '#132e50', '#1b6379', '#302b4f', '#5a41ac', '#527ace'],
    'lair': ['#343353', '#391a37', '#7b322a'],
}
EXTRA_FOR = {'L2': ('icy',), 'S': ('icy',), 'H3': ('lilac', 'icy'), 'L3': ('leaf',)}
PAL_BASE = PAL


def recolour_map(crops):
    """base-palette colour -> the colour the same pixels take with the current extra ramps (majority vote over the
    key drawings). The batch-3 in-betweens were drawn on keys snapped to the base palette (the icy rune grey), so
    their pixels are mapped through this to match the keys as they are now cut."""
    nb = len(PAL_BASE)
    counts = np.zeros((nb, len(PAL)), np.int64)
    wgt = np.array([3, 4, 2])
    for c in crops:
        flat = c[..., :3][c[..., 3] > 0].reshape(-1, 3).astype(np.int32)
        if not len(flat):
            continue
        b = (((flat[:, None, :] - PAL_BASE[None]) ** 2) * wgt).sum(-1).argmin(1)
        e = (((flat[:, None, :] - PAL[None]) ** 2) * wgt).sum(-1).argmin(1)
        np.add.at(counts, (b, e), 1)
    return {tuple(PAL_BASE[i]): tuple(PAL[counts[i].argmax()]) for i in range(nb) if counts[i].sum() and counts[i].argmax() != i}


def apply_map(img, cmap):
    out = img.copy()
    for src_rgb, dst_rgb in cmap.items():
        hit = (out[..., 3] > 0) & (out[..., :3] == np.array(src_rgb, np.uint8)).all(-1)
        out[hit, :3] = dst_rgb
    return out


def use_extra(code):
    """snap to the base palette plus the code's extra ramps (EXTRA_FOR) until the next call"""
    global PAL
    hexes = PALETTE + [h for g in EXTRA_FOR.get(code, ()) for h in PALETTE_EXTRA[g]]
    PAL = np.array([[int(h[i:i + 2], 16) for i in (1, 3, 5)] for h in hexes], np.int32)

INK = 0
PICK = {
    'K-idle-a': (2, 2), 'K-skill-a': (2, 2), 'K-bust-call-a': (2, 2),
    'M-idle-a': (2, 2), 'M-skill-a': (2, 2), 'M-bust-call-a': (2, 1),
    'A-idle-a': (2, 3), 'A-skill-a': (2, 1), 'A-bust-call-a': (2, 2),
    'H1-act-a': (1, 1), 'H1-idle-a': (1, 1), 'L1-act-a': (1, 1), 'HERO-K-land-a': (1, 2),
    'W-knight-land-a': (1, 2), 'W-mage-land-a': (1, 3), 'W-archer-land-a': (1, 2),
    'cards-a': (1, 2), 'frame-parts-a': (1, 3), 'BG-mg-land-far': (1, 2),
    # 12-11 batch 2 (second delivery): the rest of the heroes' keys, picked on the contact sheets
    'A-watch-a': (2, 1), 'K-watch-a': (2, 2), 'M-watch-a': (2, 1),
    'A-win-big-a': (2, 1), 'K-win-big-a': (2, 3), 'M-win-big-a': (2, 2),
    'A-win-big-low-a': (2, 1), 'K-win-big-low-a': (2, 1), 'M-win-big-low-a': (2, 2),
    'A-win-small-a': (2, 1), 'K-win-small-a': (2, 1), 'M-win-small-a': (2, 3),
    'A-sigh-a': (2, 1), 'K-sigh-a': (2, 1), 'M-sigh-a': (2, 2),
    'A-board-idle-a': (2, 2), 'K-board-idle-a': (2, 2), 'M-board-idle-a': (2, 1),
    'A-board-levelup-a': (2, 2), 'K-board-levelup-a': (2, 2), 'M-board-levelup-a': (2, 2),
    'A-board-walk-a': (2, 3), 'K-board-walk-a': (2, 1), 'M-board-walk-a': (2, 2),
    'A-bust-idle-a': (2, 2), 'K-bust-idle-a': (2, 1), 'M-bust-idle-a': (2, 1),
    # batch 3 badges: the head badges' wins and the knight flip (its crest is the team-crest reference); the
    # team crest land / win and the mage / archer flips are re-requested (smiley shields, crest colours differ)
    'HERO-K-win-a': (3, 2), 'HERO-M-win-a': (3, 1), 'HERO-A-win-a': (3, 2), 'HERO-T2K-flip-a': (3, 1),
}
HEROES = {'knight': 'K', 'mage': 'M', 'archer': 'A'}
REST_H = 145                  # art px of the standing figure (the side figure's 112x160 grid)
IDLE = ((112, 160), 152)      # canvas, foot row
BIG = ((170, 226), 225, 3)    # skill canvas (art px), foot row, atlas px per art px
BIG_X = 100                   # feet column on the skill canvas (they lunge and cast toward the left)
BUST = ((132, 140), 92)       # bust canvas, bust height of drawing 1
PICK_CANVAS = ((120, 168), 160)  # select-card figure: a little wider than the side grid (planted sword, staff, bow)
report = []


def src(code):
    """the picked key sheet: PICK (batch, candidate), else the one Codex picked and saved as cels/batch*/<code>.png"""
    if code in PICK:
        batch, cand = PICK[code]
        return SRC / f'batch{batch}/candidate-{cand}/{code}.png'
    hits = sorted(SRC.glob(f'batch*/{code}.png'))
    if not hits:
        raise FileNotFoundError(code)
    return hits[-1]


def key(path):
    """RGBA with the flat background (read from the corners) cleared; specks under 60 px dropped."""
    a = np.asarray(Image.open(path).convert('RGB')).astype(np.int32)
    h, w = a.shape[:2]
    # returned edit sheets can carry white (or black) letterbox bars: clear any near-white / near-black region
    # that touches the border, then read the background from the remaining border pixels
    bar = np.zeros((h, w), bool)
    for test in (a.min(-1) > 230, a.max(-1) < 25):
        lab, _ = ndimage.label(test)
        edge = np.unique(np.concatenate([lab[0], lab[-1], lab[:, 0], lab[:, -1]]))
        bar |= np.isin(lab, edge[edge > 0])
    border = np.zeros((h, w), bool)
    border[:6], border[-6:], border[:, :6], border[:, -6:] = True, True, True, True
    pool = a[border & ~bar]
    q = (pool // 32)
    codes, counts = np.unique(q[:, 0] * 64 + q[:, 1] * 8 + q[:, 2], return_counts=True)
    top = codes[counts.argmax()]
    bg = np.median(pool[(q[:, 0] * 64 + q[:, 1] * 8 + q[:, 2]) == top], 0)
    dist = np.sqrt(((a - bg) ** 2).sum(-1))
    if bg[1] > 200 and bg[0] < 60:       # green: anything clearly greener than red and blue
        clear = (dist < 120) | ((a[..., 1] - np.maximum(a[..., 0], a[..., 2])) > 120)
    else:                                 # magenta
        clear = (dist < 120) | ((np.minimum(a[..., 0], a[..., 2]) - a[..., 1]) > 150)
    alpha = ~(clear | bar)
    lab, n = ndimage.label(alpha)
    if n:
        sizes = ndimage.sum(alpha, lab, range(1, n + 1))
        alpha = np.isin(lab, np.nonzero(sizes >= 60)[0] + 1)
    return np.dstack([a.astype(np.uint8), np.where(alpha, 255, 0).astype(np.uint8)])


def seam(alpha, lo, hi):
    """top-to-bottom path through the band [lo, hi) crossing as few opaque pixels as possible (moves 1 px a row)"""
    band = alpha[:, lo:hi].astype(np.float64)
    cost = band.copy()
    centre = np.abs(np.arange(hi - lo) - (hi - lo) / 2) / (hi - lo) * 0.01
    cost[0] += centre
    for y in range(1, len(cost)):
        prev = cost[y - 1]
        left = np.r_[np.inf, prev[:-1]]
        right = np.r_[prev[1:], np.inf]
        cost[y] += np.minimum(prev, np.minimum(left, right)) + centre
    x = int(cost[-1].argmin())
    path = [0] * len(cost)
    for y in range(len(cost) - 1, -1, -1):
        path[y] = x + lo
        if y:
            c = [(cost[y - 1][j], j) for j in (x - 1, x, x + 1) if 0 <= j < hi - lo]
            x = min(c)[1]
    return np.array(path)


def columns(rgba, n):
    """one drawing per column: the figures are cut apart along seams that weave between them (a sword tip
    reaching into the next column stays with its figure as long as there is a gap to go round)"""
    alpha = rgba[..., 3] > 0
    h, w = alpha.shape
    step = w / n
    cuts = [np.zeros(h, int)] + [seam(alpha, int(step * k - step * 0.45), int(step * k + step * 0.45)) for k in range(1, n)] + [np.full(h, w)]
    xs = np.arange(w)[None, :]
    out = []
    for k in range(n):
        m = alpha & (xs >= cuts[k][:, None]) & (xs < cuts[k + 1][:, None])
        lab, cnt = ndimage.label(m)
        if cnt:
            sizes = ndimage.sum(m, lab, range(1, cnt + 1))
            m = np.isin(lab, np.nonzero(sizes >= 60)[0] + 1)
        crossed = int(sum(alpha[y, cuts[k + 1][y]] for y in range(h) if cuts[k + 1][y] < w))
        if crossed:
            report.append(f'  seam {k + 1}/{n} crosses {crossed} opaque px')
        out.append(crop_mask(rgba, m))
    return out


def blobs(rgba, min_px=4000):
    """separate parts (cards, frame parts): big components with their boxes, reading order"""
    alpha = rgba[..., 3] > 0
    lab, n = ndimage.label(ndimage.binary_closing(alpha, iterations=3))
    out = []
    for i, sl in enumerate(ndimage.find_objects(lab), start=1):
        m = np.zeros(alpha.shape, bool)
        m[sl] = (lab[sl] == i) & alpha[sl]
        if m.sum() >= min_px:
            out.append(crop_mask(rgba, m))
    return out


def crop_mask(rgba, m):
    ys, xs = np.nonzero(m)
    box = (xs.min(), ys.min(), xs.max() + 1, ys.max() + 1)
    img = rgba.copy()
    img[..., 3] = np.where(m, 255, 0)
    return img[box[1]:box[3], box[0]:box[2]], box


def snap(rgb):
    flat = rgb.reshape(-1, 3).astype(np.int32)
    wgt = np.array([3, 4, 2])
    d = (((flat[:, None, :] - PAL[None, :, :]) ** 2) * wgt).sum(-1)
    return d.argmin(1).reshape(rgb.shape[:2])


def pixelize(crop, sx, sy=None):
    """image px -> art grid (sx, sy art px per image px), mode over palette indices; edge-fringe blocks -> ink"""
    sy = sx if sy is None else sy
    h, w = crop.shape[:2]
    th, tw = max(1, round(h * sy)), max(1, round(w * sx))
    idx = np.where(crop[..., 3] > 0, snap(crop[..., :3]), len(PAL))
    by = np.minimum((np.arange(h) * th) // h, th - 1)
    bx = np.minimum((np.arange(w) * tw) // w, tw - 1)
    counts = np.zeros((th, tw, len(PAL) + 1), np.int32)
    np.add.at(counts, (by[:, None], bx[None, :], idx), 1)
    total = counts.sum(-1)
    share = counts[..., -1] / np.maximum(1, total)
    best = counts[..., :-1].argmax(-1)
    best = np.where(share > 0.3, INK, best)
    out = np.zeros((th, tw, 4), np.uint8)
    out[..., :3] = PAL[best]
    out[..., 3] = np.where(share >= 0.5, 0, 255)
    return out


def feet(a):
    alpha = a[..., 3] > 0
    rows = np.nonzero(alpha.sum(1) >= 3)[0]
    bottom = rows.max()
    band = alpha[max(0, bottom - 6): bottom + 1].any(0)
    xs = np.nonzero(band)[0]
    return (xs.min() + xs.max() + 1) / 2, bottom + 1


def place(frames, canvas, anchor, factor=1, modes=None):
    """each art frame on a canvas with its anchor point (feet / bottom / centre) on `anchor`"""
    cw, ch = canvas
    out = []
    for i, a in enumerate(frames):
        mode = (modes or ['feet'] * len(frames))[i]
        h, w = a.shape[:2]
        if mode == 'feet':
            ax, ay = feet(a)
        elif mode == 'bottom':
            ax, ay = w / 2, h
        else:
            ax, ay = w / 2, h / 2
        x0, y0 = round(anchor[0] - ax), round(anchor[1] - ay)
        if x0 < 0 or y0 < 0 or x0 + w > cw or y0 + h > ch:
            report.append(f'clipped: drawing {i} {a.shape[:2]} at {(x0, y0)} on {canvas}')
        layer = Image.new('RGBA', canvas)
        layer.alpha_composite(Image.fromarray(a), (max(0, x0), max(0, y0)), (max(0, -x0), max(0, -y0)))
        out.append(layer.resize((cw * factor, ch * factor), Image.NEAREST) if factor > 1 else layer)
    return out


def emit(image, relative, size=None):
    target = OUT / relative
    target.parent.mkdir(parents=True, exist_ok=True)
    if size:
        image = image.resize(size, Image.NEAREST)
    if target.suffix == '.webp':
        image.save(target, lossless=True)
    else:
        image.save(target, optimize=True)


def sheet(relative, layers, anchor_y, factor=1, source='', anchor_x=0.5):
    w, h = layers[0].size
    per_row = max(1, 2048 // (w + 2))
    rows = -(-len(layers) // per_row)
    out = Image.new('RGBA', (min(len(layers), per_row) * (w + 2), rows * (h + 2)))
    stem = Path(relative).stem
    frames = {}
    for i, layer in enumerate(layers):
        x, y = i % per_row * (w + 2), i // per_row * (h + 2)
        out.alpha_composite(layer, (x, y))
        frames[f'{stem}_{i:02d}'] = {
            'frame': {'x': x, 'y': y, 'w': w, 'h': h}, 'rotated': False, 'trimmed': False,
            'spriteSourceSize': {'x': 0, 'y': 0, 'w': w, 'h': h}, 'sourceSize': {'w': w, 'h': h},
            'anchor': {'x': round(anchor_x, 5), 'y': round(anchor_y, 5)},
        }
    target = OUT / relative
    target.parent.mkdir(parents=True, exist_ok=True)
    out.save(target.with_suffix('.webp'), lossless=True)
    target.write_text(json.dumps({
        'frames': frames, 'animations': {stem: list(frames)},
        'meta': {'image': target.with_suffix('.webp').name, 'size': {'w': out.width, 'h': out.height},
                 'scale': '1', 'artFactor': factor, 'source': source},
    }, separators=(',', ':')), encoding='utf-8')
    report.append(f'{relative}: {len(layers)} drawings {out.size}')
    return out


def lift_above(a, row, n):
    """rows above `row` moved up n px (n < 0: down), the row under the seam repeated"""
    out = a.copy()
    if n > 0:
        out[:row - n] = a[n:row]
        out[row - n:row] = a[row - 1]
    else:
        n = -n
        out[n:row] = a[:row - n]
        out[:n] = 0
    return out


def paste_eyes(rest, blink):
    """the blink drawing's face pixels that differ strongly from the rest pose, at the best small offset"""
    top = np.nonzero((rest[..., 3] > 0).any(1))[0][0]
    head = slice(top, top + round(rest.shape[0] * 0.3))
    rfx, rfy = feet(rest)
    bfx, bfy = feet(blink)
    best = None
    for dy in range(-3, 4):
        for dx in range(-3, 4):
            ox, oy = round(rfx - bfx) + dx, rfy - bfy + dy
            shifted = np.zeros_like(rest)
            ys0, xs0 = max(0, oy), max(0, ox)
            ys1, xs1 = min(rest.shape[0], blink.shape[0] + oy), min(rest.shape[1], blink.shape[1] + ox)
            shifted[ys0:ys1, xs0:xs1] = blink[ys0 - oy:ys1 - oy, xs0 - ox:xs1 - ox]
            both = (shifted[head, :, 3] > 0) & (rest[head, :, 3] > 0)
            diff = both & (np.abs(shifted[head, :, :3].astype(int) - rest[head, :, :3].astype(int)).sum(-1) > 150)
            if best is None or diff.sum() < best[0]:
                best = (int(diff.sum()), shifted, diff)
    n, shifted, diff = best
    out = rest.copy()
    if n <= 40:
        region = out[head]
        region[diff] = shifted[head][diff]
    report.append(f'  blink: {n} px changed' + ('' if n <= 40 else ' (too many: alignment off, blink = rest)'))
    return out


INB = SRC / 'inbetween'
# loose cloth per hero (the idle sway sheet may only change these colours, plus outline ink touching them)
CLOTH = {
    'K': ['#024a55', '#0a7a80'],
    'M': ['#3d1030', '#6e1d45', '#9a3463', '#4e5878', '#78809e'],
    'A': ['#b8852e', '#e0b04c', '#4a4a22', '#6f6d30', '#9c9a48'],
}


def main_body(c, near=6):
    """a cut column without the stray bits of its neighbours (a staff tip, a bow end the seam had to take):
    the largest blob plus every blob within `near` px of it, cropped tight"""
    m = c[..., 3] > 0
    lab, n = ndimage.label(m)
    if n <= 1:
        return c
    sizes = ndimage.sum(m, lab, range(1, n + 1))
    main = lab == (sizes.argmax() + 1)
    reach = ndimage.binary_dilation(main, iterations=near)
    keep = main.copy()
    for i in range(1, n + 1):
        blob = lab == i
        if (blob & reach).any():
            keep |= blob
    out = c.copy()
    out[~keep] = 0
    ys, xs = np.nonzero(keep)
    return out[ys.min():ys.max() + 1, xs.min():xs.max() + 1]


def mids(name, a, b, count, clean=True):
    """the delivered in-between sheet cels/inbetween/<name>-a.png -> its middle drawings on the art grid.
    The generator redraws the whole sheet, so the scale is the mean of (game key height / redrawn key height)
    over the two neighbours (frame-animation pitfall 3)."""
    path = INB / f'{name}-a.png'
    if not path.exists():
        return None
    cols = columns(key(path), count + 2)
    if clean:  # figures only: a symbol's crown lifts clear of its cushion and is part of the drawing
        cols = [(main_body(c), x) for c, x in cols]
    ra, rb = a.shape[0] / cols[0][0].shape[0], b.shape[0] / cols[-1][0].shape[0]
    wa, wb = a.shape[1] / cols[0][0].shape[1], b.shape[1] / cols[-1][0].shape[1]
    good = [r for r, w in ((ra, wa), (rb, wb)) if abs(r - w) / r < 0.06]
    s = sum(good) / len(good) if good else (ra + rb) / 2
    flag = '' if abs(ra - rb) / s < 0.04 else f'   <-- neighbours disagree, used {len(good)} that keep their shape'
    report.append(f'    {name}: scale {s:.4f} ({ra:.4f}/{rb:.4f}){flag}')
    out = []
    for j, (c, _) in enumerate(cols[1:-1], start=1):
        # the generator sometimes draws the middle figure bigger or smaller than its own neighbours: an in-between
        # more than 6 % off the neighbours' interpolated height is brought back to it
        t = j / (count + 1)
        want = a.shape[0] * (1 - t) + b.shape[0] * t
        got = c.shape[0] * s
        k = want / got if clean and abs(got / want - 1) > 0.06 else 1.0  # a symbol's height is its lift, not its size
        if k != 1.0:
            report.append(f'      middle {j}: {got:.0f} px tall, neighbours say {want:.0f}: rescaled')
        out.append(pixelize(c, s * k))
    return out


def align(src, dst, search=5):
    """src moved onto dst's canvas: feet on feet, then the offset within +-search px that matches best"""
    sfx, sfy = feet(src)
    dfx, dfy = feet(dst)
    best = None
    for dy in range(-search, search + 1):
        for dx in range(-search, search + 1):
            ox, oy = round(dfx - sfx) + dx, dfy - sfy + dy
            out = np.zeros_like(dst)
            ys0, xs0 = max(0, oy), max(0, ox)
            ys1, xs1 = min(dst.shape[0], src.shape[0] + oy), min(dst.shape[1], src.shape[1] + ox)
            if ys1 <= ys0 or xs1 <= xs0:
                continue
            out[ys0:ys1, xs0:xs1] = src[ys0 - oy:ys1 - oy, xs0 - ox:xs1 - ox]
            bad = ((out[..., 3] > 0) != (dst[..., 3] > 0)) | (
                (out[..., 3] > 0) & (np.abs(out[..., :3].astype(int) - dst[..., :3].astype(int)).sum(-1) > 120))
            n = int(bad.sum())
            if best is None or n < best[0]:
                best = (n, out)
    return best[1]


def changed(x, y):
    return ((x[..., 3] > 0) != (y[..., 3] > 0)) | (
        (x[..., 3] > 0) & (np.abs(x[..., :3].astype(int) - y[..., :3].astype(int)).sum(-1) > 90))


def keep_blobs(mask, min_px):
    lab, n = ndimage.label(mask)
    if not n:
        return mask
    sizes = ndimage.sum(mask, lab, range(1, n + 1))
    return np.isin(lab, np.nonzero(sizes >= min_px)[0] + 1)


def sway_states(p, rest, stem=None):
    """rest pose + only the loose cloth of each column of <stem>-sway-a.png (6 states; state 0 = rest);
    stem defaults to <p>-idle (the side figure), <p>-pick for the select-card pose"""
    path = INB / f'{stem or p + "-idle"}-sway-a.png'
    if not path.exists():
        return None
    cols = columns(key(path), 6)
    s = rest.shape[0] / cols[0][0].shape[0]
    arts = [align(pixelize(c, s), rest) for c, _ in cols]
    cloth = np.array([[int(h[i:i + 2], 16) for i in (1, 3, 5)] for h in CLOTH[p]])

    def is_cloth(a):
        rgb = a[..., :3].astype(int)
        hit = np.zeros(a.shape[:2], bool)
        for c in cloth:
            hit |= (np.abs(rgb - c).sum(-1) < 8) & (a[..., 3] > 0)
        return hit

    rest_cloth = ndimage.binary_dilation(is_cloth(rest), iterations=2)
    out = [rest]
    for j in range(1, 6):
        zone = rest_cloth | ndimage.binary_dilation(is_cloth(arts[j]), iterations=1)
        diff = keep_blobs(changed(arts[j], arts[0]) & zone, 4)
        # only changes that move the outline: a sway swings the silhouette; redraw noise inside the body
        # (the knight's teal shield face, the mage's robe folds) does not, and would boil in the loop
        edge = (arts[j][..., 3] > 0) != (arts[0][..., 3] > 0)
        lab, n = ndimage.label(diff)
        if n:
            hit = np.unique(lab[edge & diff])
            diff = np.isin(lab, hit[hit > 0])
        state = rest.copy()
        state[diff] = arts[j][diff]
        out.append(state)
        report.append(f'    sway {j}: {int(diff.sum())} px of cloth moved')
    return out


def blink_states(p, rest, stem=None):
    """rest pose with the eyes of columns 2, 3 of <stem>-blink-a.png (half shut, shut); stem as sway_states"""
    path = INB / f'{stem or p + "-idle"}-blink-a.png'
    if not path.exists():
        return None
    cols = columns(key(path), 3)
    s = rest.shape[0] / cols[0][0].shape[0]
    arts = [align(pixelize(c, s), rest) for c, _ in cols]
    top = np.nonzero((rest[..., 3] > 0).any(1))[0][0]
    head = np.zeros(rest.shape[:2], bool)
    head[top: top + round(rest.shape[0] * 0.3)] = True
    out = []
    for j in (1, 2):
        diff = changed(arts[j], arts[0]) & head & (rest[..., 3] > 0) & (arts[j][..., 3] > 0)
        diff = keep_blobs(diff, 2)
        state = rest.copy()
        if diff.sum() <= 60:
            state[diff] = arts[j][diff]
        report.append(f'    blink {j}: {int(diff.sum())} px' + ('' if diff.sum() <= 60 else ' (too many, skipped)'))
        out.append(state)
    return out


def pick_source(p):
    hits = sorted(SRC.glob(f'batch*/{p}-pick-a.png'))
    return hits[-1] if hits else None


def pick_pose(p):
    """Fit the full-body select pose to the same art height as the standing key."""
    crop = columns(key(pick_source(p)), 1)[0][0]
    return pixelize(crop, REST_H / crop.shape[0])


def breathing(rest, sway, blinks):
    """the 14-drawing idle: the rest pose with everything above the belt raised 1 px on the inhale, then the blink.
    12-12 (錄影回饋「呼吸會破圖」): the cloth sway pasted out of the generated sway drawings left doubled shields,
    plumes and robe hems wherever that drawing sat a pixel off, and a 2 px lift stretched the shield and kinked the
    bow. `sway` is no longer used; the same drawings as design/cels/fix_idle_breath.py."""
    rows = np.nonzero((rest[..., 3] > 0).any(1))[0]
    belt = rows[0] + round((rows[-1] - rows[0] + 1) * 0.58)
    lift = [0, 0, 1, 1, 1, 1, 1, 0, 0, 0, 0, 0]
    return [lift_above(rest, belt, lf) if lf else rest for lf in lift] + blinks


def pick_card(name, p, rest):
    """people/<name>_pick.png + _pick_idle (14 drawings once sway + blink are in) + _pick_ready (the pick pose
    into the rest pose, where the skill starts: pick, 2 in-betweens, rest) on PICK_CANVAS, feet on one point"""
    if pick_source(p) is None:
        return
    pose = pick_pose(p)
    report.append(f'  {name} pick: {pose.shape[1]}x{pose.shape[0]} art px')
    (cw, ch), foot = PICK_CANVAS
    if pose.shape[1] > cw - 2 or pose.shape[0] > foot:
        report.append(f'    <-- the pick pose does not fit {cw}x{ch}: regenerate narrower (prompt: 0.75 x height)')
    sway = sway_states(p, pose, f'{p}-pick')
    blinks = blink_states(p, pose, f'{p}-pick')
    drawings = breathing(pose, sway, blinks) if sway and blinks else [pose]
    sheet(f'people/{name}_pick_idle.json', place(drawings, (cw, ch), (cw / 2, foot)), foot / ch, 1, f'{p}-pick-a')
    emit(place([pose], (cw, ch), (cw / 2, foot))[0], f'people/{name}_pick.png')
    # the loading poster's copy (LoadingScreen.svelte): cropped to the ink, 4x nearest, so pixi draws it crisp
    a = pose[..., 3] > 0
    ys, xs = np.nonzero(a)
    tight = pose[ys.min():ys.max() + 1, xs.min():xs.max() + 1]
    Image.fromarray(np.ascontiguousarray(tight)).resize((tight.shape[1] * 4, tight.shape[0] * 4), Image.NEAREST).save(
        OUT / f'people/{name}_poster.png', optimize=True)
    got = mids(f'{p}-pick-ready', pose, rest, 2)
    if got:
        sheet(f'people/{name}_pick_ready.json', place([pose, *got, rest], (cw, ch), (cw / 2, foot)), foot / ch, 1, f'{p}-pick-a')


def assemble(code, kind):
    """a delivered key sheet + all its in-betweens (build_hero_inbetween_inputs.plan) -> the full drawing list,
    tight art arrays; None until every in-between of the sheet is in. kind: body / board / bust, laid out as the
    in-between inputs were (key_drawings)."""
    import build_hero_inbetween_inputs as bi
    _, pairs, total = bi.plan(code)
    n = max(max(a, b) for a, b, _ in pairs)
    cols = columns(key(src(code)), n)
    if kind == 'body':
        K = bi.body_keys(code, cols, REST[code[0]])
    else:
        height = 46 if kind == 'board' else BUST[1]
        s = height / cols[0][0].shape[0]
        K = [pixelize(c, s) for c, _ in cols]
    got = {}
    for i, (a, b, c) in enumerate(pairs, start=1):
        m = mids(bi.pair_name(code, i), K[a - 1], K[b - 1], c)
        if not m:
            report.append(f'  {code}: in-between {i} missing, not assembled')
            return None
        got[a] = m
    out = []
    for i in range(1, n + 1):
        out.append(K[i - 1])
        out += got.get(i, [])
    if len(out) != total:
        report.append(f'  {code}: {len(out)} drawings, plan says {total}')
    return out


REST = {}
# the side figure's actions (castbig canvas, like the skill) and the board / bust ones (animation brief §3-1, §3-2)
BODY_ACTS = ['watch', 'win-small', 'win-big', 'win-big-low', 'sigh']
BOARD_ACTS = ['board-idle', 'board-walk', 'board-levelup']


def hero_extras(name, p):
    for act in BODY_ACTS:
        d = assemble(f'{p}-{act}-a', 'body')
        if d:
            (bw, bh), bfoot, f = BIG
            sheet(f'castbig/{name}_{act.replace("-", "_")}.json', place(d, (bw, bh), (BIG_X, bfoot), f), bfoot / bh, f,
                  f'{p}-{act}-a', BIG_X / bw)
    for act in BOARD_ACTS:
        d = assemble(f'{p}-{act}-a', 'board')
        if d:
            sheet(f'board/{name}_{act[6:]}.json', place(d, (64, 64), (32, 58)), 58 / 64, 1, f'{p}-{act}-a')
    d = assemble(f'{p}-bust-idle-a', 'bust')
    if d:
        (uw, uh), _ = BUST
        sheet(f'bust/{name}_idle.json', place(d, (uw, uh), (uw / 2, uh), 1, ['bottom'] * len(d)), 1.0, 1, f'{p}-bust-idle-a')


def hero(name, p):
    report.append(name)
    idle = columns(key(src(f'{p}-idle-a')), 6)
    s = REST_H / idle[0][0].shape[0]
    rest = pixelize(idle[0][0], s)
    rh = rest.shape[0]
    top = np.nonzero((rest[..., 3] > 0).any(1))[0][0]
    belt = top + round(rh * 0.58)
    sway = sway_states(p, rest)
    blinks = blink_states(p, rest)
    if sway and blinks:
        drawings = breathing(rest, sway, blinks)
    else:
        blink = paste_eyes(rest, pixelize(idle[5][0], s))
        drawings = [rest, lift_above(rest, belt, 1), lift_above(rest, belt, 2), rest, lift_above(rest, belt, -1), blink]
    (cw, ch), foot = IDLE
    sheet(f'people/{name}_idle.json', place(drawings, (cw, ch), (cw / 2, foot)), foot / ch, 1, f'{p}-idle-a')
    emit(place([rest], (cw, ch), (cw / 2, foot))[0], f'people/{name}.png')
    pick_card(name, p, rest)
    REST[p] = rest
    hero_extras(name, p)

    # skill: keys 2..7 generated, 1 and 8 the rest pose; with the in-betweens 16 drawings (K5, the release, on 8)
    sk = columns(key(src(f'{p}-skill-a')), 8)
    ss = REST_H / sk[0][0].shape[0]
    K = [rest] + [pixelize(c, ss) for c, _ in sk[1:7]] + [rest]
    pairs = [(1, 2, 1), (2, 3, 1), (3, 4, 1), (5, 6, 1), (6, 7, 2), (7, 8, 2)]
    got = [mids(f'{p}-skill-{i}', K[a - 1], K[b - 1], c) for i, (a, b, c) in enumerate(pairs, start=1)]
    if all(got):
        m = got
        keys = [K[0], *m[0], K[1], *m[1], K[2], *m[2], K[3], K[4], *m[3], K[5], *m[4], K[6], *m[5], K[7]]
    else:
        keys = K
    (bw, bh), bfoot, f = BIG
    sheet(f'castbig/{name}_skill.json', place(keys, (bw, bh), (BIG_X, bfoot), f), bfoot / bh, f, f'{p}-skill-a', BIG_X / bw)

    # bust call: six keys, scale from drawing 1, bottoms on one line; with the in-betweens 12 drawings
    bu = columns(key(src(f'{p}-bust-call-a')), 6)
    (uw, uh), bust_h = BUST
    bs = bust_h / bu[0][0].shape[0]
    B = [pixelize(c, bs) for c, _ in bu]
    pairs = [(1, 2, 1), (2, 3, 1), (3, 4, 1), (4, 5, 1), (5, 6, 2)]
    got = [mids(f'{p}-bust-call-{i}', B[a - 1], B[b - 1], c) for i, (a, b, c) in enumerate(pairs, start=1)]
    busts = [B[0], *got[0], B[1], *got[1], B[2], *got[2], B[3], *got[3], B[4], *got[4], B[5]] if all(got) else B
    sheet(f'bust/{name}_call.json', place(busts, (uw, uh), (uw / 2, uh), 1, ['bottom'] * len(busts)), 1.0, 1, f'{p}-bust-call-a')


def symbol(code, n, art_box, canvas, rest_col, name, frames_from, kind='act'):
    """flat art (42 or 56 square) from column rest_col; frames on `canvas` at the same scale, bottoms aligned
    (centres for the HERO badge, which turns about its vertical axis). With the in-betweens:
      act   drawings 2..14 of 15 (in-betweens between every key and from K7 back to the flat art), f2..f14
      land  drawings 1..11 of 12 (K1..K6 with the in-betweens; 12 = the flat badge), f1..f11"""
    cols = columns(key(src(code)), n)
    ref = cols[rest_col][0]
    s = min(art_box[0] / ref.shape[1], art_box[1] / ref.shape[0])
    arts = [pixelize(c, s) for c, _ in cols]
    flat_size = 56 if name.startswith('HERO') else 42
    mode = 'centre' if name.startswith('HERO') else 'bottom'
    rest = arts[rest_col]
    if mode == 'bottom':
        base_y = (flat_size + art_box[1]) / 2
        flat = place([rest], (flat_size, flat_size), (flat_size / 2, base_y), 1, ['bottom'])[0]
        off = (canvas - flat_size) / 2
        anchor = (canvas / 2, base_y + off)
    else:
        flat = place([rest], (flat_size, flat_size), (flat_size / 2, flat_size / 2), 1, ['centre'])[0]
        anchor = (canvas / 2, canvas / 2)
    if not (name.endswith('_win') or '_T2' in name):  # a win act / a flip has no flat of its own
        emit(flat, f'symbols/{name}.png')
    stem = code[:-2]
    cmap = recolour_map([c for c, _ in cols]) if len(PAL) > len(PAL_BASE) else {}
    if cmap:
        report.append(f'  {name}: in-betweens recoloured {len(cmap)} base colours to the extra ramps')
    if kind == 'act':
        pairs = [(i, i + 1) for i in range(1, 7)] + [(7, 1)]
        got = [mids(f'{stem}-{i}', arts[a - 1], arts[b - 1], 1, False) for i, (a, b) in enumerate(pairs, start=1)]
        if all(got):
            drawings = []
            mids_ = [apply_map(g[0], cmap) for g in got]
            for i in range(6):
                drawings += [mids_[i], arts[i + 1]]
            drawings.append(mids_[6])
        else:
            drawings = [arts[j] for j in frames_from]
        first = 2
    else:
        got = [mids(f'{stem}-{i}', arts[i - 1], arts[i], 1, False) for i in range(1, 6)]
        if all(got):
            drawings = []
            for i in range(5):
                drawings += [arts[i], got[i][0]]
            drawings.append(arts[5])
        else:
            drawings = [arts[j] for j in frames_from]
        first = 1
    layers = place(drawings, (canvas, canvas), anchor, 1, [mode] * len(drawings))
    for k, layer in enumerate(layers, start=first):
        emit(layer, f'symbolFrames/{name}_f{k}.webp')
    report.append(f'{name}: flat {flat_size}px, {len(layers)} drawings on {canvas}px')
    return arts


def symbol_idle(code, n, art_box, canvas, name, rest):
    """the 12-drawing idle loop: K1..K6 of <code> with an in-between after each (the last one back to K1).
    Drawing 1 is the flat art itself, so the loop leaves and rejoins the settled symbol without a swap.
    Emits symbolFrames/<name>i_f1..f12.webp; nothing is written until every in-between is in."""
    cols = columns(key(src(code)), n)
    s = min(art_box[0] / cols[0][0].shape[1], art_box[1] / cols[0][0].shape[0])
    arts = [rest] + [pixelize(c, s) for c, _ in cols[1:]]
    stem = code[:-2]
    got = [mids(f'{stem}-{i}', arts[i - 1], arts[i % n], 1, False) for i in range(1, n + 1)]
    if not all(got):
        report.append(f'{name} idle: in-betweens missing, not emitted')
        return
    drawings = []
    for i in range(n):
        drawings += [arts[i], got[i][0]]
    base_y = (42 + art_box[1]) / 2 + (canvas - 42) / 2
    layers = place(drawings, (canvas, canvas), (canvas / 2, base_y), 1, ['bottom'] * len(drawings))
    for k, layer in enumerate(layers, start=1):
        emit(layer, f'symbolFrames/{name}i_f{k}.webp')
    report.append(f'{name} idle: {len(layers)} drawings on {canvas}px')


def symbol_motion(stem, flat_file, out_name):
    """cels/inbetween/<stem>-idle-motion-a.png (2 x 6 cells: the resting art on a room with a margin, redrawn as
    the 12 idle drawings) -> symbolFrames/<out_name>i_f1..f12.webp on that room (canvas = flat + 2 x margin).
    The cells are found by the input's own grid scaled to the delivery; one scale for the sheet (cell 1, the
    unchanged rest, against the flat art) and one offset (cell 1 matched onto the room), so the motion between
    cells is kept as drawn. Pixels a cell left as they were take the game's own rest pixels (no boil)."""
    path = INB / f'{stem}-idle-motion-a.png'
    if not path.exists():
        return
    info = json.loads((INB / 'pairs.json').read_text(encoding='utf-8'))[f'{stem}-idle-motion']
    f, (cw, ch), m = info['blowup'], info['canvas'], info['margin']
    in_w, in_h = info['input_size']
    flat = np.asarray(Image.open(OUT / f'symbols/{flat_file}').convert('RGBA'))
    room = np.zeros((ch, cw, 4), np.uint8)
    room[m:m + flat.shape[0], m:m + flat.shape[1]] = flat
    sheet = key(path)
    sx, sy = sheet.shape[1] / in_w, sheet.shape[0] / in_h
    pw, ph = (cw + 10) * f, (ch + 10) * f
    cells = []
    for r in range(2):
        for c in range(6):
            x0, y0 = round(c * pw * sx), round(r * ph * sy)
            cells.append(sheet[y0:round(y0 + ph * sy), x0:round(x0 + pw * sx)])
    a0 = cells[0][..., 3] > 0
    ys, xs = np.nonzero(a0)
    fy, fx = np.nonzero(flat[..., 3] > 0)
    k = ((fy.max() - fy.min() + 1) / (ys.max() - ys.min() + 1) + (fx.max() - fx.min() + 1) / (xs.max() - xs.min() + 1)) / 2
    arts = [pixelize(c, k) for c in cells]
    # one offset for the sheet: the one that fits all 12 cells best (cell 1 alone can be redrawn a pixel off)
    def place_at(art, oy, ox):
        out = np.zeros_like(room)
        ys0, xs0 = max(0, oy), max(0, ox)
        ys1, xs1 = min(ch, art.shape[0] + oy), min(cw, art.shape[1] + ox)
        if ys1 > ys0 and xs1 > xs0:
            out[ys0:ys1, xs0:xs1] = art[ys0 - oy:ys1 - oy, xs0 - ox:xs1 - ox]
        return out

    best = min((sum(int(changed(place_at(a, oy, ox), room).sum()) for a in arts), oy, ox)
               for oy in range(-8, 9) for ox in range(-8, 9))
    n0, oy, ox = best
    report.append(f'    {stem} idle: scale {k:.4f}, offset {ox:+d},{oy:+d}, {n0} px off the rest over all 12 cells')
    # the drawings the request describes as settled (back down / level / at rest) may not sit off the rest
    # position: the generator places each cell a pixel or two apart, which would jolt just before the loop
    settled = set(range(7, 13)) if stem.startswith('HERO-') else {10, 11, 12}

    def put(art, oy, ox):
        out = np.zeros_like(room)
        ys0, xs0 = max(0, oy), max(0, ox)
        ys1, xs1 = min(ch, art.shape[0] + oy), min(cw, art.shape[1] + ox)
        if ys1 > ys0 and xs1 > xs0:
            out[ys0:ys1, xs0:xs1] = art[ys0 - oy:ys1 - oy, xs0 - ox:xs1 - ox]
        return out

    for i, art in enumerate(arts, start=1):
        out = put(art, oy, ox)
        if i in settled:
            # bottom edge on the rest art's bottom edge (a settled drawing stands where the rest one stands), then
            # the best horizontal match; a pixel-count match alone once lifted the archer badge a pixel
            rest_b = int(np.nonzero((room[..., 3] > 0).any(1))[0].max())
            cur = np.nonzero((out[..., 3] > 0).any(1))[0]
            dy = rest_b - int(cur.max()) if len(cur) else 0
            dy = dy if abs(dy) <= 2 else 0
            _, dx = min((int(changed(put(art, oy + dy, ox + dx), room).sum()), dx) for dx in range(-2, 3))
            if (dy, dx) != (0, 0):
                out = put(art, oy + dy, ox + dx)
                report.append(f'      drawing {i}: settled, moved {dx:+d},{dy:+d} onto the rest position')
        if i == 1:
            out = room.copy()
        else:
            same = ~changed(out, room)
            out[same] = room[same]
            moved = int((~same).sum())
            report.append(f'      drawing {i}: {moved} px move')
        emit(Image.fromarray(out), f'symbolFrames/{out_name}i_f{i}.webp')


def tiles():
    for name, code in (('knight', 'W-knight-land-a'), ('mage', 'W-mage-land-a'), ('archer', 'W-archer-land-a')):
        cols = columns(key(src(code)), 8)
        ref = cols[7][0]
        sx, sy = 64 / ref.shape[1], 42 / ref.shape[0]
        arts = [pixelize(c, sx, sy) for c, _ in cols]
        # 72x56 canvas: the 64x42 tile at rest in the middle, room for the squash; bottoms on one line
        layers = place(arts, (72, 56), (36, 49), 1, ['bottom'] * 8)
        sheet(f'tiles/{name}_land.json', layers, 0.5, 1, code)
        emit(place([arts[7]], (64, 42), (32, 42), 1, ['bottom'])[0], f'tiles/{name}.png')


def cards():
    parts = blobs(key(src('cards-a')))
    parts.sort(key=lambda c: c[1][1] + c[1][3])
    parts = sorted(parts[:5], key=lambda c: c[1][0]) + sorted(parts[5:], key=lambda c: c[1][0])
    names = ['H1', 'H2', 'H3', 'H4', 'H5', 'L', 'SP', 'hero_knight', 'hero_mage', 'hero_archer']
    for (crop, _), nm in zip(parts, names):
        a = pixelize(crop, 64 / crop.shape[1])
        # nine-slice to 42 rows: the top and bottom 12 rows kept, the plain middle resampled
        keep = 12
        mid = a[keep:-keep]
        rows = np.linspace(0, len(mid) - 1, 42 - 2 * keep).round().astype(int)
        out = np.concatenate([a[:keep], mid[rows], a[-keep:]])
        emit(Image.fromarray(out), f'cards/card_{nm}.png')
    report.append(f'cards: {len(parts)} parts')


def frame():
    """board frame 350x238 art px (hole 15,14 - 334,223), emitted at 1835x1250 like Loot Knight's"""
    parts = blobs(key(src('frame-parts-a')), 8000)
    parts.sort(key=lambda c: (c[1][1] + c[1][3]) / 2)
    top3 = sorted(parts[:3], key=lambda c: c[1][0])
    bottom3 = sorted(parts[3:6], key=lambda c: c[1][0])
    tl, sign, tr = top3
    bl, edge, br = bottom3
    thick = 15
    s = thick / edge[0].shape[0]
    seg = pixelize(edge[0], s)
    w, h = 350, 238
    img = Image.new('RGBA', (w, h))
    segh = Image.fromarray(seg)
    for x in range(0, w, seg.shape[1] - 2):
        img.alpha_composite(segh, (x, 0))
        img.alpha_composite(segh, (x, h - seg.shape[0]))
    segv = segh.transpose(Image.Transpose.ROTATE_90)
    for y in range(0, h, segv.height - 2):
        img.alpha_composite(segv, (0, y))
        img.alpha_composite(segv, (w - segv.width, y))
    for (crop, _), pos in ((tl, 'tl'), (tr, 'tr'), (bl, 'bl'), (br, 'br')):
        c = Image.fromarray(pixelize(crop, s * 1.15))
        x = 0 if pos[1] == 'l' else w - c.width
        y = 0 if pos[0] == 't' else h - c.height
        img.alpha_composite(c, (x, y))
    a = np.asarray(img).copy()
    a[14:224, 15:335] = 0
    emit(Image.fromarray(a), 'hud/board_frame_1120x735.png', (1835, 1250))
    emit(Image.fromarray(pixelize(sign[0], s * 1.15)), 'hud/guild_sign.png')
    report.append(f'frame: edge {seg.shape[1]}x{seg.shape[0]}, corners at {s * 1.15:.3f}')


def relocate_camp_signpost(landscape):
    edit_path = SRC / 'bg/base-signpost-a.png'
    if not edit_path.exists():
        return landscape
    edit = Image.open(edit_path).convert('RGB').resize(landscape.size, Image.Resampling.NEAREST)
    colours = sorted(colour for _, colour in landscape.convert('RGB').getcolors())
    palette = Image.new('P', (1, 1))
    palette.putpalette([channel for colour in colours + [colours[0]] * (256 - len(colours)) for channel in colour])
    edit = edit.quantize(palette=palette, dither=Image.Dither.NONE).convert(landscape.mode)
    out = landscape.copy()
    # The left tent entrance and the old post among the right-side rocks.
    for patch in ((60, 154, 112, 232), (409, 147, 450, 220)):
        out.paste(edit.crop(patch), patch[:2])
    return out


def scene():
    image = Image.open(src('BG-mg-land-far')).convert('RGB')
    pal = Image.new('P', (1, 1))
    pal.putpalette([v for c in PAL for v in c] + list(PAL[0]) * (256 - len(PAL)))
    for suffix, size, centre in (('', (512, 288), (0.5, 0.5)), ('_portrait', (240, 427), (0.12, 0.5))):
        crop = ImageOps.fit(image, size, Image.Resampling.BOX, centering=centre)
        q = crop.quantize(palette=pal, dither=Image.Dither.NONE).convert('RGBA')
        if not suffix:
            q = relocate_camp_signpost(q)
        emit(q, f'scene/mg/base{suffix}.png')
    report.append('scene: mg base 512x288 + portrait 240x427')


def main():
    for name, p in HEROES.items():
        hero(name, p)
    h1 = symbol('H1-act-a', 7, (38, 38), 78, 0, 'H1', [1, 2, 3, 4, 5, 6])
    # 12-11: the H1-idle keys were drawn off model (tasselled cushion, bigger crown): joining the flat art would pop.
    # Re-enable once the idle keys are redrawn from the act sheet's rest drawing.
    # symbol_idle('H1-idle-a', 6, (38, 38), 78, 'H1', h1[0])
    # symbol idles (12-11): one motion edit per symbol on its resting art (build_hero_inbetween_inputs 'motion')
    # (cut after every flat below is written)
    symbol('L1-act-a', 7, (38, 36), 56, 0, 'L1', [1, 2, 3, 4, 5, 6])
    # batch 3 (12-11): the other premiums, the scatter, the other three runes; acts on the 70 px canvas the
    # in-between inputs were made on (build_hero_inbetween_inputs.key_drawings)
    for code in ('H2', 'H3', 'H4', 'H5', 'S'):
        use_extra(code)
        symbol(f'{code}-act-a', 7, (38, 38), 70, 0, code, [1, 2, 3, 4, 5, 6])
    for code in ('L2', 'L3', 'L4'):
        use_extra(code)
        symbol(f'{code}-act-a', 7, (38, 36), 70, 0, code, [1, 2, 3, 4, 5, 6])
    use_extra(None)
    # the mage's and the archer's HERO badge (the player's pick decides which one the board shows)
    symbol('HERO-M-land-a', 7, (52, 52), 56, 6, 'HERO_M', [0, 1, 2, 3, 4, 5], 'land')
    symbol('HERO-A-land-a', 7, (52, 52), 56, 6, 'HERO_A', [0, 1, 2, 3, 4, 5], 'land')
    symbol('HERO-K-land-a', 7, (52, 52), 56, 6, 'HERO', [0, 1, 2, 3, 4, 5], 'land')
    # badge wins / the team crest (12-11 second delivery): the head badges' win acts (15 drawings, f2..f14 on 64),
    # the crest landing (12) and win (15), the crest -> owner flips (12 = 11 drawings + the owner's resting badge)
    for tag, name in (('K', 'HERO'), ('M', 'HERO_M'), ('A', 'HERO_A'), ('T', 'HERO_T')):
        symbol(f'HERO-{tag}-win-a', 7, (52, 52), 64, 0, f'{name}_win', [0, 1, 2, 3, 4, 5, 6])
    symbol('HERO-T-land-a', 7, (52, 52), 56, 6, 'HERO_T', [0, 1, 2, 3, 4, 5], 'land')
    for tag in 'KMA':
        symbol(f'HERO-T2{tag}-flip-a', 6, (52, 52), 56, 0, f'HERO_T2{tag}', [0, 1, 2, 3, 4, 5], 'land')
    # symbol idles: each cut when its <stem>-idle-motion-a.png is in, on its own flat art and palette
    for stem in ('H1', 'H2', 'H3', 'H4', 'H5', 'S', 'L1', 'L2', 'L3', 'L4', 'HERO-K', 'HERO-M', 'HERO-A'):
        flat_file = {'HERO-K': 'HERO.png', 'HERO-M': 'HERO_M.png', 'HERO-A': 'HERO_A.png'}.get(stem, f'{stem}.png')
        use_extra(stem)
        symbol_motion(stem, flat_file, flat_file[:-4])
    use_extra(None)
    tiles()
    cards()
    frame()
    scene()
    PALETTE_FILE.write_text(json.dumps({'artPixelsPerCell': [64, 42], 'colors': PALETTE + [h for g in PALETTE_EXTRA.values() for h in g]}, indent=2) + '\n', encoding='utf-8')
    print('\n'.join(report))


if __name__ == '__main__':
    main()
