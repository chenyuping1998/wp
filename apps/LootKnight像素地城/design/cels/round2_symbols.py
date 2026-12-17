"""Loot Knight round 2 symbols (2026-12-12): the delivered acts and idle motions -> 70 x 70 game drawings.

  <X>-act.png (keys, 2 x 4 cells, cell 1 = cell 8 = the symbol) + inbetween/<X>-act-<i>-a.png (a, mid, b)
      -> symbolFrames/<X>_a01..a13.webp: the act's 13 inner drawings (1 and 15 are the game symbol itself)
  inbetween/<X>-idle-motion-a.png (2 x 6 cells, cell 1 = cell 12 = the symbol)
      -> symbolFrames/<X>_i01..i10.webp: the idle's 10 inner drawings

Every drawing is on a 70 x 70 canvas with the 42 x 42 symbol at (14, 14) (symbolFrameAct.ts BIG), pixelized to the
master palette at the scale that makes the drawn cell 1 the game symbol's height. Idle drawings keep the game
symbol's pixels wherever the redrawn pixel is the same colour family at the best whole-pixel shift, so only the
moving parts change (a slow idle that redraws every line boils).

    python design/cels/round2_symbols.py [H1 ...]
"""
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw
from scipy.ndimage import label

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parent))
import cels_common as cc  # noqa: E402
import build_cast_cels as bc  # noqa: E402
import round2 as r2  # noqa: E402
from symbol_finish import palette_finish  # noqa: E402
from gem_art import GEMS, frames, gem  # noqa: E402

OUT = bc.OUT / 'symbolFrames'
SYM = bc.OUT / 'symbols'
ROUND = r2.OUT
C = 70
M = (C - 42) // 2


def crop(a):
    ys, xs = np.nonzero(a[..., 3] > 0)
    return a[ys.min():ys.max() + 1, xs.min():xs.max() + 1]


def symbol(code):
    a = np.asarray(Image.open(SYM / f'{code}.png').convert('RGBA')).copy()
    a[..., 3] = np.where(a[..., 3] > 0, 255, 0)
    ys, xs = np.nonzero(a[..., 3])
    return a, (xs.min(), ys.min(), xs.max() + 1, ys.max() + 1)


def cells(path, rows, cols):
    """[(crop, box in the image)] read left to right, top row first; a cell's box is in whole-image coordinates"""
    rgba = cc.key(path)
    h = rgba.shape[0] / rows
    out = []
    for r in range(rows):
        y0 = round(h * r)
        part = rgba[y0:round(h * (r + 1))]
        for c, (img, box) in enumerate(cc.split(part, cols)):
            out.append((img, (box[0], box[1] + y0, box[2], box[3] + y0), r, c))
    return out


def place(draw, cx, bottom, *, fit_parts=False, gutter=0):
    """a drawing on the canvas: its box centre at x = cx, its bottom row at y = bottom (canvas px)"""
    out = np.zeros((C, C, 4), np.uint8)
    h, w = draw.shape[:2]
    x0, y0 = round(cx - w / 2), round(bottom - h)
    clipped = min(x0, y0) < gutter or max(x0 + w, y0 + h) > C - gutter
    if not clipped or not fit_parts:
        parts = (np.nonzero(draw[..., 3]),)
    else:
        # A popped cork or a flying coin may exceed the artwork canvas even
        # when the bottle or bag is correctly anchored. Pull in that part only.
        islands, count = label(draw[..., 3] > 0, structure=np.ones((3, 3)))
        parts = (np.nonzero(islands == index) for index in range(1, count + 1))
    clipped = False
    for ys, xs in parts:
        X, Y = xs + x0, ys + y0
        if fit_parts:
            X = X + max(0, gutter - X.min()) - max(0, X.max() - C + gutter + 1)
            Y = Y + max(0, gutter - Y.min()) - max(0, Y.max() - C + gutter + 1)
        inside = (X >= 0) & (Y >= 0) & (X < C) & (Y < C)
        clipped |= not inside.all()
        out[Y[inside], X[inside]] = draw[ys[inside], xs[inside]]
    return out, clipped


def save(arr, name):
    Image.fromarray(arr).save(OUT / f'{name}.webp', lossless=True)


def accent_win(code, frame, index):
    """Punch up the existing authored pose on the native grid."""
    if code == 'H1' and 6 <= index <= 10:
        # The airborne blade and the pedestal already have a transparent gap.
        lift = (2, 4, 6, 4, 2)[index - 6]
        alpha = np.asarray(frame.getchannel('A'))
        rows = [y for y in range(30, 49) if not alpha[y].any() and alpha[:y].any() and alpha[y:].any()]
        if rows:
            split = rows[-1]
            sword = frame.crop((0, 0, C, split))
            frame.paste((0, 0, 0, 0), (0, 0, C, split))
            frame.paste(sword, (0, -min(lift, max(0, sword.getbbox()[1] - 2))))
    draw = ImageDraw.Draw(frame)
    gold, ivory, slate = '#ffce73', '#fff0d2', '#637796'
    if code == 'H1' and index in (10, 11, 12):
        spread = 5 * (index - 9)
        for direction in (-1, 1):
            x = 35 + direction * spread
            draw.rectangle((x, 48 - (index == 11) * 5, x + 1, 49 - (index == 11) * 5), fill=slate)
            draw.point((x + direction * 3, 46 + index - 10), fill=gold)
    elif code == 'H3' and 7 <= index <= 10:
        y = (22, 16, 18, 22)[index - 7]
        draw.line([(35, y - 6), (40, y), (35, y + 5), (30, y), (35, y - 6)],
                  fill='#a469a4', width=2)
        draw.line((34, y, 37, y), fill=ivory)
        draw.point((25, y + 4), fill=gold)
        draw.point((45, y + 2), fill=gold)
    elif code == 'H5' and 6 <= index <= 11:
        spread = (10, 16, 20, 22, 23, 24)[index - 6]
        y = (26, 18, 15, 17, 24, 34)[index - 6]
        for x, dy in ((35 - spread, 0), (35 + spread, 3), (33, -5)):
            draw.rectangle((x, y + dy, x + 2, y + dy + 3), fill='#b87b39')
            draw.line((x, y + dy, x + 2, y + dy), fill=gold)
            draw.point((x + 1, y + dy + 1), fill=ivory)
    return frame


# ── acts ─────────────────────────────────────────────────────────────────────────────────────────────────────────
def act(code):
    sym, sb = symbol(code)
    keys = cells(ROUND / 'keys' / f'{code}-act.png', 2, 4)
    k1 = keys[0]
    s = (sb[3] - sb[1]) / (k1[1][3] - k1[1][1])
    W = cc.key(ROUND / 'keys' / f'{code}-act.png').shape[1]
    cw = W / 4
    # each row's baseline: the bottom of its resting cell (cell 1 on top, cell 8 below)
    base = {0: keys[0][1][3], 1: keys[7][1][3]}
    rest_cx, rest_bottom = M + (sb[0] + sb[2]) / 2, M + sb[3]
    placed = []  # (canvas cx, canvas bottom, art)
    for img, box, r, c in keys:
        art = crop(bc.pixelize(img, s))
        dx = ((box[0] + box[2]) / 2 - (c + 0.5) * cw) - ((k1[1][0] + k1[1][2]) / 2 - 0.5 * cw)
        dy = base[r] - box[3]
        placed.append((rest_cx + dx * s, rest_bottom - dy * s, art))
    drawings = [placed[0]]
    for i in range(1, 8):
        figs = cc.split(cc.key(ROUND / 'inbetween' / f'{code}-act-{i}-a.png'), 3)
        (_, ba), (mi, bm), (_, bb) = figs
        a, b = placed[i - 1], placed[i]
        ra = a[2].shape[0] / (ba[3] - ba[1])
        rb = b[2].shape[0] / (bb[3] - bb[1])
        sm = (ra + rb) / 2
        if abs(ra - rb) / sm > 0.08:
            print(f'    ! {code}-act-{i}: neighbours disagree {ra:.3f}/{rb:.3f}')
        art = crop(bc.pixelize(mi, sm))
        # x: halfway between the neighbours (the strip puts the three in their own columns)
        cx_m = (a[0] + b[0]) / 2
        # the mid's bottom against its neighbours' bottoms in the image, mapped to the canvas
        bottom = (a[1] + b[1]) / 2 - (((ba[3] + bb[3]) / 2) - bm[3]) * sm
        drawings += [(cx_m, bottom, art), b]
    assert len(drawings) == 15, len(drawings)
    clips = 0
    for n, (cx, bottom, art) in enumerate(drawings[1:-1], start=1):
        arr, clipped = place(art, cx, bottom, fit_parts=code in ('H1', 'H3', 'H4', 'H5'),
                             gutter=2 if code in ('H1', 'H3', 'H5') else 0)
        clips += clipped
        finished = palette_finish(code, Image.fromarray(arr))
        save(np.asarray(accent_win(code, finished, n)), f'{code}_a{n:02d}')
    return clips


# ── idle ─────────────────────────────────────────────────────────────────────────────────────────────────────────
PAL = bc.PAL.astype(int)


def family(px):
    """the master-palette index of a pixel's colour, None if transparent"""
    if px[3] == 0:
        return None
    return int(np.argmin(((PAL - px[:3].astype(int)) ** 2).sum(1)))


def keep_still(draw, sym_canvas):
    """the game symbol's pixels where the drawing matches it (at the best whole shift), the drawing's elsewhere"""
    best, shift = -1, (0, 0)
    a_d = draw[..., 3] > 0
    for dy in range(-3, 4):
        for dx in range(-3, 4):
            s = np.roll(np.roll(sym_canvas, dy, 0), dx, 1)
            same = (a_d & (s[..., 3] > 0) & (np.abs(s[..., :3].astype(int) - draw[..., :3].astype(int)).sum(2) < 90)).sum()
            if same > best:
                best, shift = same, (dy, dx)
    s = np.roll(np.roll(sym_canvas, shift[0], 0), shift[1], 1)
    out = draw.copy()
    close = a_d & (s[..., 3] > 0) & (np.abs(s[..., :3].astype(int) - draw[..., :3].astype(int)).sum(2) < 90)
    out[close] = s[close]
    # a one-pixel speck the redraw dropped or added at the outline: take the symbol's
    edge = (a_d != (s[..., 3] > 0))
    lonely = edge & ~np.pad(edge, 1)[2:, 1:-1] & ~np.pad(edge, 1)[:-2, 1:-1] & ~np.pad(edge, 1)[1:-1, 2:] & ~np.pad(edge, 1)[1:-1, :-2]
    out[lonely] = s[lonely]
    return out


def idle(code):
    sym, sb = symbol(code)
    sym_canvas = np.zeros((C, C, 4), np.uint8)
    sym_canvas[M:M + 42, M:M + 42] = sym
    path = ROUND / 'inbetween' / f'{code}-idle-motion-a.png'
    cs = cells(path, 2, 6)
    W = cc.key(path).shape[1]
    H = cc.key(path).shape[0]
    k = W / 1792
    c1 = cs[0][1]
    s = (sb[3] - sb[1]) / (c1[3] - c1[1])
    rest_cx, rest_bottom = M + (sb[0] + sb[2]) / 2, M + sb[3]
    clips = 0
    for n, (img, box, r, c) in enumerate(cs[1:-1], start=1):
        art = crop(bc.pixelize(img, s))
        # the cell's own grid offset from cell 1 (round2.grid lays the same picture in every cell)
        gx, gy = 1792 / 6 * c * k, 1024 / 2 * r * k
        dx = (box[0] + box[2]) / 2 - gx - (c1[0] + c1[2]) / 2
        dy = box[3] - gy - c1[3]
        arr, clipped = place(art, rest_cx + dx * s, rest_bottom + dy * s)
        clips += clipped
        finished = np.asarray(palette_finish(code, Image.fromarray(arr)))
        save(keep_still(finished, sym_canvas), f'{code}_i{n:02d}')
    return clips


if __name__ == '__main__':
    OUT.mkdir(parents=True, exist_ok=True)
    for code in sys.argv[1:] or list(r2.SYMBOLS):
        if code in GEMS:
            gem(code).save(SYM / f'{code}.png')
            for key, sprite in frames(code):
                if key != 'a00':
                    save(np.asarray(sprite), f'{code}_{key}')
        else:
            print(code, 'act clipped', act(code), '| idle clipped', idle(code))
