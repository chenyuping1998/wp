"""Mine Rail (2026-12-14): the chosen generated sheets -> game art, on the slots Loot Knight's round 2 left.

Sources: proposals/MineRail礦車矮人/cels/<batch>/ (picks in design/write_minerail_art_sheets.py PICKS) and
cels/inbetween/<code>_K<a>_K<b>-<a|b>.png (pairs from write_minerail_art_sheets.pair_plan; the -b ones in
write_minerail_inbetween_sheet.IB_PICK). Every drawing is snapped to the locked 32 colours (design/palette_master.json)
by block mode on the art grid (round 1's pixelize), backgrounds to their own 32 colours.

    python design/cels/minerail_cels.py [symbols] [cards] [cast] [car] [scenes] [brand] [rails]

  symbols  symbols/<code>.png (42 x 42), car/car_rest.png (the CAR reel icon), symbolFrames/sym_frames (act a01..a13
           = the 13 drawings between key 1 and its return, idle i01..i10 = cells 2..11 of the 12-cell idle edit)
  cards    cards/card_<H1..H5|L|SP>.png + cards_dark/, card_W = the rail WILD base tile, symbols/W.png empty
  cast     people/driver_idle, castbig/driver_<watch|small|win_big|lose|getup|flourish> (the dwarf); one canvas,
           the feet on one point, the idle's key 1 = the rest drawing every action starts from (people/driver.png)
  car      car/car_launch (cart start, 16) and car/car_drive (level loop, 12), factor 2; src/game/carSheet.json
  scenes   scene/<mg|fg|sfg>/base.png (512 x 288) and base_portrait.png (240 x 427)
"""
import json
import shutil
import subprocess
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageEnhance, ImageFilter

HERE = Path(__file__).resolve().parent
DESIGN = HERE.parent
APP = DESIGN.parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(DESIGN))
import cels_common as cc  # noqa: E402
import write_minerail_art_sheets as W  # noqa: E402
from write_minerail_inbetween_sheet import IB_PICK  # noqa: E402

CELS = Path('E:/stake/proposals/MineRail礦車矮人/cels')
OUT = APP / 'static/assets/sprites/lootKnight'
PAL = np.array([[int(h[i:i + 2], 16) for i in (1, 3, 5)] for h in json.load(open(DESIGN / 'palette_master.json'))['colors']], np.int32)
SYM_CODES = ['H1', 'H2', 'H3', 'H4', 'H5', 'L1', 'L2', 'L3', 'L4', 'S', 'KILL', 'VS', 'CAR']


# ── pixels ───────────────────────────────────────────────────────────────────────────────────────────────────────
def snap(rgb, pal=PAL):
    d = ((rgb[..., None, :].astype(np.int32) - pal[None, None]) ** 2).sum(-1)
    return d.argmin(-1)


def pixelize(crop, s, pal=PAL):
    """RGBA crop (image px) -> art-grid RGBA at s art px per image px: block mode over palette indices"""
    h, w = crop.shape[:2]
    th, tw = max(1, round(h * s)), max(1, round(w * s))
    idx = np.where(crop[..., 3] > 0, snap(crop[..., :3], pal), len(pal))
    by = np.minimum((np.arange(h) * th) // h, th - 1)
    bx = np.minimum((np.arange(w) * tw) // w, tw - 1)
    counts = np.zeros((th, tw, len(pal) + 1), np.int32)
    np.add.at(counts, (by[:, None], bx[None, :], idx), 1)
    clear = counts[..., -1] * 2 >= counts.sum(-1)
    out = np.zeros((th, tw, 4), np.uint8)
    out[..., :3] = pal[counts[..., :-1].argmax(-1)]
    out[..., 3] = np.where(clear, 0, 255)
    return out


def tight(a):
    ys, xs = np.nonzero(a[..., 3] > 0)
    return a[ys.min():ys.max() + 1, xs.min():xs.max() + 1]


def src(code):
    return CELS / W.PICKS[code]


def cells(path, rows, cols):
    """[(crop, box in the image, row)] left to right, top row first"""
    rgba = cc.key(path)
    h = rgba.shape[0] / rows
    out = []
    for r in range(rows):
        y0 = round(h * r)
        for img, box in cc.split(rgba[y0:round(h * (r + 1))], cols):
            out.append((img, (box[0], box[1] + y0, box[2], box[3] + y0), r))
    return out


def sheet_cells(path, n):
    """a key sheet: one row of n, or (the dwarf's -d sheets) 2 rows of n / 2"""
    im = Image.open(path)
    rows = 2 if im.height / im.width > 0.45 and n >= 8 else 1
    return cells(path, rows, n // rows)


def mid_file(code, a, b):
    name = f'{code}_K{a}_K{b}'
    return CELS / 'inbetween' / f'{name}-{IB_PICK.get(name, "a")}.png'


def save(arr, path):
    path.parent.mkdir(parents=True, exist_ok=True)
    Image.fromarray(arr).save(path)


# ── drawn sequences (keys + in-betweens) ─────────────────────────────────────────────────────────────────────────
class D:
    """one drawing: art RGBA cropped to ink, its anchor x in the crop, art px above the ground"""
    def __init__(self, a, off=0, ax=None):
        self.a, self.off = a, off
        self.ax = cc.feet(a)[0] if ax is None else ax


def sequence(code, plan, sheet, s, rest=None, grounded=3, anchor='feet'):
    """keys of `sheet` at s art px per image px + the delivered in-betweens, in play order (the loop's closing
    pair at the end); key 1 (and the last key of a plain move) = `rest` when given"""
    def ax_of(a):
        if anchor == 'centre':
            return a.shape[1] / 2
        return cc.feet(a)[0]

    ks_raw = sheet_cells(sheet, count_keys(code))
    rows = {}
    for _, box, r in ks_raw:
        rows.setdefault(r, []).append(box[3])
    ground = {r: float(np.median(v)) for r, v in rows.items()}
    keys = []
    for crop, box, r in ks_raw:
        a = tight(pixelize(crop, s))
        off = (ground[r] - box[3]) * s
        keys.append(D(a, 0 if abs(off) < grounded else round(off), ax_of(a)))
    if rest is not None:
        keys[0] = D(rest, 0, ax_of(rest))
        if plan in ('plain15', 'big16'):
            keys[-1] = D(rest, 0, ax_of(rest))
    pairs = W.pair_plan(plan, len(keys))
    mids = {}
    for a, b, n in pairs:
        if not n:
            continue
        f = mid_file(code, a, b)
        figs = cc.split(cc.key(f), 2 + n)
        (_, ba), (_, bb) = figs[0], figs[-1]
        A, B = keys[a - 1], keys[b - 1]
        ra = A.a.shape[0] / (ba[3] - ba[1])
        rb = B.a.shape[0] / (bb[3] - bb[1])
        sm = (ra + rb) / 2
        if abs(ra - rb) / sm > 0.08:
            print(f'    ! {f.name}: neighbours disagree {ra:.3f}/{rb:.3f}')
        gr = ((ba[3] + A.off / sm) + (bb[3] + B.off / sm)) / 2
        out = []
        for crop, box in figs[1:-1]:
            m = tight(pixelize(crop, sm))
            off = (gr - box[3]) * sm
            out.append(D(m, 0 if (A.off == 0 and B.off == 0) or abs(off) < grounded else round(off), ax_of(m)))
        mids[(a, b)] = out
    seq = []
    for k in range(1, len(keys) + 1):
        seq.append(keys[k - 1])
        seq += mids.get((k, k + 1), [])
    seq += mids.get((len(keys), 1), [])
    return seq


def count_keys(code):
    if code == 'SMELTER':
        return len(W.SMELTER_KEYS)
    if code.startswith('D-'):
        return dict((f'D-{k.replace("_", "-")}', len(v[3])) for k, v in W.MOVES)[code]
    if code.startswith('CART-'):
        return dict((f'CART-{c}', len(k)) for c, _, k, *_ in W.CART_MOVES)[code]
    return 7


def canvas_for(groups):
    left = right = up = 0
    for ds in groups:
        for d in ds:
            h, w = d.a.shape[:2]
            left, right, up = max(left, d.ax), max(right, w - d.ax), max(up, h + d.off)
    half = int(np.ceil(max(left, right))) + 2
    return 2 * half, int(np.ceil(up)) + 4, int(np.ceil(up)) + 2


def layers(ds, canvas, factor=1):
    w, h, foot = canvas
    out = []
    for d in ds:
        layer = Image.new('RGBA', (w, h))
        layer.alpha_composite(Image.fromarray(d.a), (round(w / 2 - d.ax), foot - d.off - d.a.shape[0]))
        out.append(layer.resize((w * factor, h * factor), Image.NEAREST) if factor > 1 else layer)
    return out


def write_atlas(relative, ims, foot, factor, pivot_x=None):
    w, h = ims[0].size
    per_row = max(1, 2048 // (w + 2))
    rows = -(-len(ims) // per_row)
    sheet = Image.new('RGBA', (min(len(ims), per_row) * (w + 2), rows * (h + 2)))
    stem = Path(relative).stem
    frames = {}
    for i, im in enumerate(ims):
        x, y = i % per_row * (w + 2), i // per_row * (h + 2)
        sheet.alpha_composite(im, (x, y))
        frames[f'{stem}_{i:02d}'] = {
            'frame': {'x': x, 'y': y, 'w': w, 'h': h}, 'rotated': False, 'trimmed': False,
            'spriteSourceSize': {'x': 0, 'y': 0, 'w': w, 'h': h}, 'sourceSize': {'w': w, 'h': h},
            'anchor': {'x': 0.5 if pivot_x is None else round(pivot_x / w, 5), 'y': round(foot * factor / h, 5)},
        }
    target = OUT / relative
    target.parent.mkdir(parents=True, exist_ok=True)
    sheet.save(target.with_suffix('.webp'), lossless=True)
    target.write_text(json.dumps({
        'frames': frames, 'animations': {stem: list(frames)},
        'meta': {'image': target.with_suffix('.webp').name, 'size': {'w': sheet.width, 'h': sheet.height},
                 'scale': '1', 'artFactor': factor, 'source': 'design/cels/minerail_cels.py (Mine Rail 12-14)'},
    }, separators=(',', ':')), encoding='utf-8')
    print(f'  {relative}: {len(ims)} drawings, {sheet.size}, {target.with_suffix(".webp").stat().st_size // 1024} KB')


# ── symbols ──────────────────────────────────────────────────────────────────────────────────────────────────────
C, M = 70, 14          # frame canvas and the 42 x 42 symbol's offset in it (symbolFrameAct.ts BIG)
FIT = 40               # art px: the still's longer side inside its 42 x 42 square


def still(code):
    """(42 x 42 art RGBA, image px per art px of the still)"""
    rgba = tight(cc.key(src(code)))
    s = FIT / max(rgba.shape[:2])
    a = tight(pixelize(rgba, s))
    out = np.zeros((42, 42, 4), np.uint8)
    h, w = a.shape[:2]
    y0, x0 = (42 - h) // 2 + (42 - h) % 2, (42 - w) // 2
    out[y0:y0 + h, x0:x0 + w] = a
    return out


def place(draw, cx, bottom):
    out = np.zeros((C, C, 4), np.uint8)
    h, w = draw.shape[:2]
    x0, y0 = round(cx - w / 2), round(bottom - h)
    ys, xs = np.nonzero(draw[..., 3])
    Y, X = ys + y0, xs + x0
    ok = (Y >= 0) & (Y < C) & (X >= 0) & (X < C)
    out[Y[ok], X[ok]] = draw[ys[ok], xs[ok]]
    return out, not ok.all()


def despeckle(arr, smallest=5):
    """drop loose specks (an idle has no particles; the redraw leaves a stray pixel now and then)"""
    from scipy import ndimage
    lab, n = ndimage.label(arr[..., 3] > 0)
    if n > 1:
        sizes = ndimage.sum(arr[..., 3] > 0, lab, range(1, n + 1))
        arr = arr.copy()
        arr[np.isin(lab, np.nonzero(sizes < smallest)[0] + 1)] = 0
    return arr


def keep_still(draw, sym_canvas):
    """the still's pixels where the redraw matches them at the best whole shift: only the moving parts change"""
    a_d = draw[..., 3] > 0
    best, shift = -1, (0, 0)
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
    return out


def symbol_frames(code, sym):
    """[act a01..a13], [idle i01..i10] on 70 x 70 canvases"""
    ys, xs = np.nonzero(sym[..., 3])
    rest_cx, rest_bottom = M + (xs.min() + xs.max() + 1) / 2, M + ys.max() + 1
    sym_canvas = np.zeros((C, C, 4), np.uint8)
    sym_canvas[M:M + 42, M:M + 42] = sym
    sh = ys.max() + 1 - ys.min()
    # act: 7 keys in one row, the pairs' in-betweens; key 1's height = the still's
    act_sheet = CELS / W.PICKS[f'{code}-act']
    k1 = sheet_cells(act_sheet, 7)[0][1]
    s = sh / (k1[3] - k1[1])
    seq = sequence(f'{code}-act', 'act15', act_sheet, s, grounded=0, anchor='centre')
    # centre x / bottom of every drawing relative to key 1, measured in the sheet: rebuild from the cells
    ks = sheet_cells(act_sheet, 7)
    cw = cc.key(act_sheet).shape[1] / 7
    ref_dx = (k1[0] + k1[2]) / 2 - 0.5 * cw
    base = ks[0][1][3]
    kpos = []
    for i, (_, box, _) in enumerate(ks):
        dx = ((box[0] + box[2]) / 2 - (i + 0.5) * cw) - ref_dx
        kpos.append((rest_cx + dx * s, rest_bottom - (base - box[3]) * s))
    # play order K1 m K2 m ... K7 m: a key at its measured x, an in-between halfway between its neighbours;
    # heights from each drawing's own ground offset (key 1 sits on the still's bottom)
    acts, clips = [], 0
    for i in range(1, 14):
        d = seq[i]
        if i % 2 == 0:
            cx = kpos[i // 2][0]
        else:
            cx = (kpos[i // 2][0] + kpos[(i // 2 + 1) % 7][0]) / 2
        arr, clipped = place(d.a, cx, rest_bottom + seq[0].off - d.off)
        clips += clipped
        acts.append(arr)
    # idle: 2 x 6 cells of the same picture, cell 1 = the still
    path = CELS / W.PICKS[f'{code}-idle-motion']
    cs = cells(path, 2, 6)
    rgba = cc.key(path)
    gw, gh = rgba.shape[1] / 6, rgba.shape[0] / 2
    c1 = cs[0][1]
    s = sh / (c1[3] - c1[1])
    idles = []
    for n, (crop, box, r) in enumerate(cs[1:11], start=1):
        col = n % 6
        a = tight(pixelize(crop, s))
        dx = (box[0] + box[2]) / 2 - gw * col - (c1[0] + c1[2]) / 2
        dy = box[3] - gh * r - c1[3]
        arr, clipped = place(a, rest_cx + dx * s, rest_bottom + dy * s)
        clips += clipped
        idles.append(despeckle(keep_still(arr, sym_canvas)))
    return acts, idles, clips


def symbols():
    fdir = OUT / 'symbolFrames'
    names, imgs = [], []
    for code in SYM_CODES:
        sym = still(code)
        if code == 'CAR':
            icon = np.zeros((56, 56, 4), np.uint8)
            icon[7:49, 7:49] = sym
            save(icon, OUT / 'car/car_rest.png')
        else:
            save(sym, OUT / f'symbols/{code}.png')
        acts, idles, clips = symbol_frames(code, sym)
        canvas = np.zeros((C, C, 4), np.uint8)
        canvas[M:M + 42, M:M + 42] = sym
        names.append(f'hh{code}a00'); imgs.append(canvas)
        for kind, arrs in (('a', acts), ('i', idles)):
            for i, arr in enumerate(arrs, start=1):
                names.append(f'hh{code}{kind}{i:02d}'); imgs.append(arr)
        print(f'  {code}: act {len(acts)}, idle {len(idles)}, clipped {clips}')
    GAP, COLS = 2, 16
    rows = -(-len(imgs) // COLS)
    sheet = Image.new('RGBA', (COLS * (C + GAP), rows * (C + GAP)))
    frames = {}
    for k, (name, arr) in enumerate(zip(names, imgs)):
        x, y = (k % COLS) * (C + GAP), (k // COLS) * (C + GAP)
        sheet.paste(Image.fromarray(arr), (x, y))
        frames[name] = {'frame': {'x': x, 'y': y, 'w': C, 'h': C}, 'rotated': False, 'trimmed': False,
                        'spriteSourceSize': {'x': 0, 'y': 0, 'w': C, 'h': C}, 'sourceSize': {'w': C, 'h': C}}
    fdir.mkdir(parents=True, exist_ok=True)
    sheet.save(fdir / 'sym_frames.webp', lossless=True, exact=True, quality=100, method=6)
    json.dump({'frames': frames, 'meta': {'image': 'sym_frames.webp', 'format': 'RGBA8888', 'size': {'w': sheet.width, 'h': sheet.height}, 'scale': '1'}},
              open(fdir / 'sym_frames.json', 'w'), separators=(',', ':'))
    print(f'  sym_frames: {len(imgs)} frames, {sheet.size}')


# ── cards and the WILD rail tile ─────────────────────────────────────────────────────────────────────────────────
# Mine-shaft cards: subdued wells with stepped bevels. Amber stays with WILD.
CARD_TONES = {
    'H1': ('242b5d', '305aac'),
    'H2': ('3a0c0b', '94321f'),
    'H3': ('4a4448', '807d7f'),
    'H4': ('311a16', '89401f'),
    'H5': ('34081c', '693950'),
    'L': ('311a16', '643a34'),
    'SP': ('211413', '643a34'),
}


def parts(rgba, rows):
    """separate pieces of a sheet, row band by row band, left to right"""
    a = rgba[..., 3] > 0
    out = []
    for band in np.array_split(np.arange(a.shape[0]), rows):
        cols = a[band].any(0)
        run = None
        for x, v in enumerate(list(cols) + [False]):
            if v and run is None:
                run = x
            if not v and run is not None:
                if x - run > 20:
                    p = rgba[band[0]:band[-1] + 1, run:x]
                    ys = np.nonzero(p[..., 3].any(1))[0]
                    out.append(p[ys.min():ys.max() + 1])
                run = None
    return out


def to_size(rgba, w, h):
    """resample a piece onto exactly w x h art px (block mode)"""
    sy, sx = h / rgba.shape[0], w / rgba.shape[1]
    a = pixelize(rgba, min(sx, sy))
    out = np.asarray(Image.fromarray(pixelize(rgba, 1)).resize((w, h), Image.BOX)) if a.shape[:2] != (h, w) else a
    if out.shape[:2] != (h, w) or a.shape[:2] != (h, w):
        # stretch to the cell exactly, then snap to the palette again
        big = np.asarray(Image.fromarray(rgba).resize((w * 4, h * 4), Image.BOX))
        out = pixelize(big, 0.25)
    out = out.copy()
    out[..., 3] = 255
    return out


def cards():
    from PIL import ImageDraw

    for name, (fill, rim) in CARD_TONES.items():
        image = Image.new('RGBA', (64, 42))
        draw = ImageDraw.Draw(image)
        draw.polygon([(3, 0), (60, 0), (63, 3), (63, 38), (60, 41),
                      (3, 41), (0, 38), (0, 3)], fill='#1b0809')
        draw.polygon([(4, 2), (59, 2), (61, 4), (61, 36), (59, 38),
                      (4, 38), (2, 36), (2, 4)], fill=f'#{rim}')
        draw.rectangle((4, 5, 59, 36), fill=f'#{fill}')
        draw.rectangle((4, 37, 59, 39), fill='#211413')
        for x in (5, 58):
            for y in (5, 36):
                draw.point((x, y), fill='#825e59')
        card = np.asarray(image)
        save(card, OUT / f'cards/card_{name}.png')
        dark = card.copy()
        dark[..., :3] = PAL[snap((card[..., :3] * 0.62).astype(np.uint8))]
        save(dark, OUT / f'cards_dark/card_{name}.png')
    rail = parts(cc.key(src('RAIL')), 2)
    base = to_size(rail[-1], 64 * 3, 42)
    tile = base[:, 64:128]                   # the middle third: one cell, the rail across its middle
    save(tile, OUT / 'cards/card_W.png')
    save(tile, OUT / 'cards_dark/card_W.png')
    save(np.zeros((42, 42, 4), np.uint8), OUT / 'symbols/W.png')


def brand():
    wordmarks = cc.key(src('wordmarks'))
    occupied = (wordmarks[..., 3] > 0).any(axis=1)
    first = np.flatnonzero(occupied)[0]
    blank = np.flatnonzero(~occupied[first:])[0] + first
    logo = tight(wordmarks[first:blank])
    save(tight(pixelize(logo, 344 / logo.shape[1])), OUT / 'hud/mine_rail_logo.png')


def interface():
    """Cut the approved panel and letter sheets for the runtime's UI slots."""
    out = OUT / 'minerail_ui'
    out.mkdir(parents=True, exist_ok=True)
    panel_sheet = cc.key(src('ui-panels'))

    # These are the rectangles in the approved sheet, measured on its
    # 850 px review copy. Keep the alpha outlines of the separate props.
    def art(box, width):
        scale = panel_sheet.shape[1] / 850
        x0, y0, x1, y1 = (round(v * scale) for v in box)
        crop = tight(panel_sheet[y0:y1, x0:x1])
        return Image.fromarray(tight(pixelize(crop, width / crop.shape[1])))

    props = {
        'rules_sign': ((270, 15, 540, 268), 140),
        'tunnel': ((540, 12, 849, 268), 140),
        'elevator': ((8, 278, 255, 542), 146),
        'ore_cart': ((262, 290, 514, 541), 146),
        'win_plate': ((524, 286, 840, 533), 170),
    }
    for name, (box, width) in props.items():
        art(box, width).save(out / f'{name}.png')

    corner_boxes = [
        ((26, 46, 93, 116), 0, 0), ((182, 46, 252, 116), 18, 0),
        ((24, 193, 96, 263), 0, 18), ((182, 193, 253, 263), 18, 18),
    ]
    def frame(fill, brightness=1.):
        panel = Image.new('RGBA', (26, 26))
        d = ImageDraw.Draw(panel)
        d.rectangle((1, 1, 24, 24), fill='#311a16')
        d.rectangle((5, 5, 20, 20), fill=fill)
        for box, x, y, size in [
            ((98, 48, 177, 92), 7, 0, (12, 5)), ((98, 221, 177, 263), 7, 21, (12, 5)),
            ((24, 117, 65, 191), 0, 7, (5, 12)), ((213, 118, 252, 191), 21, 7, (5, 12)),
        ]:
            panel.alpha_composite(art(box, 14).resize(size, Image.NEAREST), (x, y))
        for box, x, y in corner_boxes:
            panel.alpha_composite(art(box, 8).resize((8, 8), Image.NEAREST), (x, y))
        return ImageEnhance.Brightness(panel).enhance(brightness)

    # 8 art pixels per corner, displayed as a 32 px border-image slice.
    for name, fill, light in [
        ('frame_panel', '#271c1b', 1), ('frame_card', '#30221c', 0.90),
        ('frame_card_top', '#36271e', 1.21), ('frame_card_lit', '#403021', 1.13),
        ('btn_gold', '#f7d476', 1), ('btn_gold_lit', '#ffdf91', 1.11),
        ('btn_stone', '#322423', 0.89), ('btn_stone_lit', '#533823', 1.07),
    ]:
        frame(fill, light).resize((104, 104), Image.NEAREST).save(out / f'{name}.png')

    def skin(name, native, canvas, face, highlight, shape='plaque'):
        w, h = canvas
        im = Image.new('RGBA', canvas)
        d = ImageDraw.Draw(im)
        outline = '#211413'
        if shape == 'disc':
            d.ellipse((0, 0, w - 1, h - 1), fill=outline)
            d.ellipse((2, 2, w - 3, h - 3), fill=highlight)
            d.ellipse((5, 5, w - 6, h - 6), fill='#643a34')
            d.ellipse((7, 7, w - 8, h - 8), fill=face)
            for x, y in ((w // 2, 3), (w // 2, h - 4), (3, h // 2), (w - 4, h // 2)):
                d.rectangle((x - 1, y - 1, x + 1, y + 1), fill='#efb881')
        else:
            d.rounded_rectangle((0, 0, w - 1, h - 1), radius=6, fill=outline)
            d.rounded_rectangle((2, 2, w - 3, h - 3), radius=5, fill=highlight)
            d.rounded_rectangle((4, 4, w - 5, h - 5), radius=4, fill='#643a34')
            d.rounded_rectangle((6, 6, w - 7, h - 7), radius=3, fill=face)
            for x in (6, w - 7):
                for y in (6, h - 7):
                    d.rectangle((x - 1, y - 1, x + 1, y + 1), fill='#efb881')
        im.resize(native, Image.NEAREST).save(out / f'{name}.png')

    skin('console', (1540, 263), (154, 27), '#29221f', '#825e59')
    skin('spin', (453, 458), (57, 58), '#742a20', '#ca8158', 'disc')
    skin('spin_lit', (453, 458), (57, 58), '#94321f', '#f89a10', 'disc')
    skin('small', (303, 313), (39, 40), '#efb881', '#825e59', 'disc')
    skin('small_lit', (303, 313), (39, 40), '#f7d476', '#ca8158', 'disc')
    skin('buy', (792, 792), (52, 52), '#f7d476', '#825e59')
    skin('buy_lit', (792, 792), (52, 52), '#ffdb87', '#f89a10')
    skin('line_tag', (690, 301), (80, 35), '#f7d476', '#9e8011')
    skin('counter', (595, 183), (119, 37), '#f7d476', '#825e59')

    # Wordmarks are separate transparent textures so each can keep its
    # own aspect ratio at the board, in a menu card, or over a win.
    letters = cc.key(src('wordmarks'))
    rows = (letters[..., 3] > 0).any(1)
    runs = np.flatnonzero(np.diff(np.r_[False, rows, False]))
    labels = ['logo', 'wild', 'rail_rush', 'dynamite_duel', 'smelter', 'lava_depths',
              'gem_cavern', 'free_spins', 'big_win', 'super_win', 'mega_win', 'max_win']
    spans = [(a, b) for a, b in zip(runs[::2], runs[1::2]) if b - a > 24]
    assert len(spans) == len(labels), spans
    for name, (a, b) in zip(labels, spans):
        line = tight(letters[a:b])
        save(tight(pixelize(line, min(1, 380 / line.shape[1]))), out / f'word_{name}.png')
    wild = Image.open(out / 'word_wild.png').convert('RGBA')
    w, h = wild.size
    wild = wild.crop((round(w * .275), round(h * .045), round(w * .765), round(h * .97)))
    wild.save(out / 'word_wild_cell.png')
    Image.open(OUT / 'car/car_rest.png').resize((32, 32), Image.NEAREST).save(out / 'favicon.png')


def housing():
    top_left, sign, top_right, bottom_left, plank, bottom_right = parts(cc.key(src('frame')), 2)
    frame = Image.new('RGBA', (367, 250))

    def sized(source, size):
        pixels = pixelize(source, max(size[0] / source.shape[1], size[1] / source.shape[0]))
        return Image.fromarray(pixels).resize(size, Image.NEAREST)

    beam = sized(plank, (84, 15))
    post = beam.transpose(Image.Transpose.ROTATE_90)
    for x in range(10, 357, beam.width):
        for y in (1, 234):
            frame.alpha_composite(beam.crop((0, 0, min(357 - x, beam.width), beam.height)), (x, y))
    for y in range(9, 241, post.height):
        for x in (1, 351):
            frame.alpha_composite(post.crop((0, 0, post.width, min(241 - y, post.height))), (x, y))
    for source, x, y in [(top_left, 0, 0), (top_right, 318, 0),
                         (bottom_left, 0, 199), (bottom_right, 318, 199)]:
        frame.alpha_composite(sized(source, (49, 51)), (x, y))
    # The brackets sit outside the play window. Keep both hanging lamps at
    # the sides so the middle of the top rail leaves all five symbols clear.
    lamp_y = round(sign.shape[0] * .52)
    lamp_w = round(sign.shape[1] * .20)
    frame.alpha_composite(sized(sign[lamp_y:, :lamp_w], (13, 25)), (1, 13))
    frame.alpha_composite(sized(sign[lamp_y:, -lamp_w:], (13, 25)), (353, 13))
    frame.paste((0, 0, 0, 0), (15, 15, 351, 235))
    frame.resize((1835, 1250), Image.NEAREST).save(OUT / 'hud/board_frame_1120x735.png')


# ── the dwarf ────────────────────────────────────────────────────────────────────────────────────────────────────
REST_H = 145


def sheet_scale(code, k=0):
    """art px per image px: the sheet's key k is the rest pose (REST_H tall)"""
    f = CELS / W.PICKS[code]
    box = sheet_cells(f, count_keys(code))[k][1]
    return REST_H / (box[3] - box[1])


def cast():
    idle_sheet = CELS / W.PICKS['D-idle']
    s = sheet_scale('D-idle')
    rest = tight(pixelize(sheet_cells(idle_sheet, 6)[0][0], s))
    save(rest, OUT / 'people/driver.png')
    seq = lambda code, plan, r=True: sequence(code, plan, CELS / W.PICKS[code], sheet_scale(code), rest if r else None)
    acts = {
        'idle': seq('D-idle', 'loop12'),
        'watch': seq('D-watch', 'watch'),
        'small': seq('D-win-small', 'plain15'),
        'win_big': seq('D-win-big', 'big16') + seq('D-win-big-low', 'plain15')[1:],
        'lose': seq('D-sigh', 'plain15'),
    }
    acts['getup'] = [D(rest)]           # no stand-up: the sigh ends standing (PixelFigure plays lose alone)
    acts['flourish'] = [D(rest)]        # no idle show yet (PixelFigure skips a sheet under 15 drawings)
    for k, v in acts.items():
        print(f'  {k}: {len(v)}')
    canvas = canvas_for(acts.values())
    print('  canvas', canvas)
    for name, ds in acts.items():
        rel = 'people/driver_idle.json' if name == 'idle' else f'castbig/driver_{name}.json'
        write_atlas(rel, layers(ds, canvas), canvas[2], 1)


def whistle():
    idle = src('D-idle')
    rest = tight(pixelize(sheet_cells(idle, 6)[0][0], sheet_scale('D-idle')))
    launch = sequence('D-launch', 'cut16', src('D-launch'), sheet_scale('D-launch'), rest)
    launch[-1] = D(rest)
    canvas = canvas_for([launch])
    write_atlas('castbig/driver_launch.json', layers(launch, canvas), canvas[2], 1)


def duel():
    def scale_for(code, key, height):
        crop, _, _ = sheet_cells(src(code), count_keys(code))[key]
        return height / crop.shape[0]

    light = sequence('D-duel-light', 'plain15', src('D-duel-light'),
                     scale_for('D-duel-light', 0, 100))
    wait = sequence('D-duel-wait', 'loop8', src('D-duel-wait'),
                    scale_for('D-duel-wait', 0, light[-1].a.shape[0]))
    soot = sequence('D-duel-soot', 'plain15', src('D-duel-soot'),
                    scale_for('D-duel-soot', 0, wait[0].a.shape[0]))
    # Match the ear-cover at the two cuts. The last soot cel is the authored
    # thumbs-up, with its original head, beard and hand intact.
    light[-1] = wait[0]
    soot[0] = wait[0]
    canvas = canvas_for([light, wait, soot])
    for name, frames, count in [('light', light, 15), ('wait', wait, 8), ('soot', soot, 15)]:
        assert len(frames) == count, (name, len(frames))
        rel = 'castbig/driver_duel.json' if name == 'light' else f'duel/dwarf_{name}.json'
        write_atlas(rel, layers(frames, canvas), canvas[2], 1)

    sticks = sheet_cells(src('DYNAMITE'), 6)
    scale = 53 / sticks[0][0].shape[0]
    stick_frames = []
    for crop, _, _ in sticks:
        art = tight(pixelize(crop, scale))
        stick_frames.append(D(art, ax=art.shape[1] / 2))
    stick_canvas = canvas_for([stick_frames])
    write_atlas('duel/dynamite.json', layers(stick_frames, stick_canvas), stick_canvas[2], 1)

    # A close crop of the approved mine's rock wall, in the same game palette.
    scene = Image.open(src('BG-mg')).convert('RGBA')
    w, h = scene.size
    wall = scene.crop((round(w * .42), round(h * .12), round(w * .55), round(h * .80)))
    wall = ImageEnhance.Brightness(wall).enhance(.53)
    save(to_size(np.asarray(wall), 64, 210), OUT / 'duel/wall.png')


def vein():
    """Isolate the gold already painted into the approved KILL still."""
    from scipy import ndimage

    rock = still('KILL')
    r, g, b = np.moveaxis(rock[..., :3].astype(int), -1, 0)
    gold = (rock[..., 3] > 0) & (r > 225) & (g > 130) & (g > b + 38)
    connected, _ = ndimage.label(gold, structure=np.ones((3, 3)))
    counts = np.bincount(connected.ravel())
    counts[0] = 0
    assert counts.max() > 8
    crack = connected == counts.argmax()
    rim = (np.asarray(Image.fromarray(np.uint8(crack) * 255).filter(ImageFilter.MaxFilter(3))) > 0) & (rock[..., 3] > 0)
    lit = np.zeros_like(rock)
    lit[rim] = [*PAL[15], 255]
    lit[crack] = [*PAL[31], 255]
    save(lit, OUT / 'smelter/vein_light.png')


def smelter():
    art = cc.key(src('HOPPER'))
    # The upper four drawings share the same tray rim. The bottom row is
    # the continuous ten-slot body, drawn with all the dividers in place.
    split_y = round(art.shape[0] * .68)
    holder = tight(art[split_y:])
    save(tight(pixelize(holder, 160 / holder.shape[1])), OUT / 'smelter/hopper.png')
    top = art[:split_y]
    drawings = []
    # Keep the ore above the front rim so the full tray holds a continuous
    # silhouette, including while a new chunk is falling onto it.
    for index in range(1, 4):
        cell_w = top.shape[1] / 4
        left = round(cell_w * (index + .15))
        right = round(cell_w * (index + .79))
        crop = top[:round(art.shape[0] * (.355 if index < 2 else .456)), left:right].copy()
        if index == 1:
            # Skip the drawn speed marks above the loose ore.
            crop[:round(art.shape[0] * .163), :, 3] = 0
        else:
            # The lit gold/cyan nugget overlaps the brown tray in the source.
            # Pick out its two colours, then restore the one-point ink edge.
            r, g, b = np.moveaxis(crop[..., :3].astype(float), -1, 0)
            gold = (r > 155) & (r > 1.42 * b) & (g > .5 * r)
            cyan = (g > r * 1.36) & (b > r * 1.4)
            crop[~(gold | cyan), 3] = 0
            crop[:round(art.shape[0] * .31), :, 3] = 0
        ore = pixelize(crop, 16 / cell_w)
        if index >= 2:
            ore = np.pad(tight(ore), ((1, 1), (1, 1), (0, 0)))
            mask = ore[..., 3] > 0
            edge = (np.asarray(Image.fromarray(ore[..., 3]).filter(ImageFilter.MaxFilter(3))) > 0) & ~mask
            ore[edge] = [*PAL[0], 255]
        drawings.append(ore)
    canvas = (16, 22)
    for i, ore in enumerate(drawings, 1):
        layer = Image.new('RGBA', canvas)
        y = 10 if i == 1 else 17
        chunk = Image.fromarray(tight(ore))
        layer.alpha_composite(chunk, ((canvas[0] - chunk.width) // 2, y - chunk.height))
        save(np.asarray(layer), OUT / f'smelter/hopper_ore_{i}.png')

    keys = sheet_cells(src('SMELTER'), count_keys('SMELTER'))
    frames = sequence('SMELTER', 'cut16', src('SMELTER'),
                      96 / keys[0][0].shape[0], anchor='centre')
    assert len(frames) == 16
    bounds = canvas_for([frames])
    write_atlas('smelter/furnace.json', layers(frames, bounds), bounds[2], 1)
    vein()


def duel_fx():
    """Pack the MIT dirt plume from wp/library/pixelfx.

    node tools/render.mjs explosions/dirt-explosion --sheet --no-actor --out D:/AI-work/temp/minerail-qa/duel-fx
    """
    folder = Path('D:/AI-work/temp/minerail-qa/duel-fx/explosions/dirt-explosion')
    stem = folder / 'dirt-explosion'
    data = json.loads(stem.with_suffix('.json').read_text(encoding='utf-8'))
    sheet = Image.open(stem.with_suffix('.png')).convert('RGBA')
    pivot_x, pivot_y = data['meta']['pixelfx']['pivot']
    # The first 1.6 seconds provide the impact and readable dust plume. The
    # shot fades under the dwarf's reaction before the library crater lingers.
    frames = []
    for entry in data['frames'][:48:2]:
        r = entry['frame']
        crop = sheet.crop((r['x'], r['y'], r['x'] + r['w'], r['y'] + r['h']))
        out = Image.new('RGBA', (142, 108))
        art = crop.resize((round(crop.width / 2), round(crop.height / 2)), Image.NEAREST)
        out.alpha_composite(art, (71 - round(pivot_x / 2), 98 - round(pivot_y / 2)))
        frames.append(out)
    write_atlas('duel/dust_blast.json', frames, 98, 1)


def mine_fx():
    """Render the selected MIT pixelfx effects and repack them for Pixi."""
    library = APP.parents[1] / 'library/pixelfx'
    temp = Path('D:/AI-work/temp/minerail-qa/mine-fx')
    amber = ['#3a0c0b', '#5d241d', '#89401f', '#dd6515', '#f89a10', '#f9bd1d', '#f7d476', '#f4f2df']
    gravel = ['#211413', '#311a16', '#643a34', '#825e59', '#ca8158', '#efb881', '#f4f2df']
    effects = {
        'ore_dust': ('impacts/heavy-landing', gravel, {'stone': '#643a34'}),
        'ore_spark': ('impacts/hit-spark', amber, {'height': 12, 'aim': -0.22}),
        'ore_reward': ('pickups/collect-burst', amber, {}),
        'ore_dissolve': ('transitions/pixel-dissolve', amber, {'color': '#151321'}),
    }
    for name, (effect, palette, options) in effects.items():
        subprocess.run(['node', 'tools/render.mjs', effect, '--sheet', '--no-actor', '--fps', '24',
                        '--opts', json.dumps({'palette': palette, **options}), '--out', str(temp)],
                       cwd=library, check=True)
        stem = temp / effect / effect.split('/')[-1]
        doc = json.loads(stem.with_suffix('.json').read_text(encoding='utf-8'))
        sheet = Image.open(stem.with_suffix('.png')).convert('RGBA')
        pivot_x, pivot_y = doc['meta']['pixelfx']['pivot']
        frames = []
        for entry in doc['frames']:
            r = entry['frame']
            frames.append(sheet.crop((r['x'], r['y'], r['x'] + r['w'], r['y'] + r['h'])))
        if name != 'ore_dissolve':
            while not frames[-1].getchannel('A').getbbox():
                frames.pop()
        write_atlas(f'fx/{name}.json', frames, pivot_y, 1, pivot_x=pivot_x)
    shutil.copyfile(library / 'LICENSE', OUT / 'fx/pixelfx-LICENSE.txt')


# ── the cart ─────────────────────────────────────────────────────────────────────────────────────────────────────
CART_H = 56            # art px: the level cart's height (美術需求單 §3: 72 x 56)
CAR_FACTOR = 2


def car():
    f_start, f_flat = CELS / W.PICKS['CART-start'], CELS / W.PICKS['CART-flat']
    s_flat = CART_H / (lambda b: b[3] - b[1])(sheet_cells(f_flat, 6)[0][1])
    s_start = CART_H / (lambda b: b[3] - b[1])(sheet_cells(f_start, 8)[-1][1])   # key 8: cruising, level
    start = sequence('CART-start', 'cut16', f_start, s_start, grounded=2, anchor='centre')
    drive = sequence('CART-flat', 'loop12', f_flat, s_flat, grounded=2, anchor='centre')
    canvas = canvas_for([start, drive])
    print('  canvas', canvas, 'start', len(start), 'drive', len(drive))
    write_atlas('car/car_launch.json', layers(start, canvas, CAR_FACTOR), canvas[2], CAR_FACTOR)
    write_atlas('car/car_drive.json', layers(drive, canvas, CAR_FACTOR), canvas[2], CAR_FACTOR)
    meta = {'restHeight': canvas[1] * CAR_FACTOR, 'restWidth': canvas[0] * CAR_FACTOR,
            'restHeightInCells': round(canvas[1] / 42, 4), 'artFactor': CAR_FACTOR}
    (APP / 'src/game/carSheet.json').write_text(json.dumps(meta, indent=1) + '\n', encoding='utf-8')
    print('  carSheet.json', meta)


def journey():
    """Reuse the existing running cart, exit rider and ore-cart plaque."""
    def atlas_frames(stem):
        path = OUT / f'car/{stem}.json'
        data = json.loads(path.read_text(encoding='utf-8'))
        sheet = Image.open(path.with_name(data['meta']['image'])).convert('RGBA')
        for entry in data['frames'].values():
            box = entry['frame']
            x, y, w, h = (box[k] for k in ('x', 'y', 'w', 'h'))
            yield sheet.crop((x, y, x + w, y + h)).resize((w // 2, h // 2), Image.NEAREST)

    moving = [im.crop((0, 0, 64, 55)) for im in atlas_frames('car_drive')]
    write_atlas('car/journey_drive.json', moving, 55, 1)
    empty = Image.new('RGBA', moving[0].size)
    # Keep the ore at the back. The rider lands behind the cart's upper plank.
    empty.alpha_composite(moving[0].crop((2, 18, 26, 33)), (2, 18))
    empty.alpha_composite(moving[0].crop((0, 33, 64, 55)), (0, 33))
    empty.alpha_composite(moving[0].crop((0, 33, 64, 35)), (0, 31))
    empty.save(OUT / 'car/journey_empty.png')

    card = Image.open(OUT / 'minerail_ui/ore_cart.png').convert('RGBA')
    wheel = card.crop((31, 103, 53, 125))
    wheel_mask = Image.new('L', wheel.size)
    ImageDraw.Draw(wheel_mask).ellipse((0, 0, 21, 21), fill=255)
    wheel.putalpha(wheel_mask)
    wheel.save(OUT / 'car/journey_wheel.png')
    return_cart = Image.new('RGBA', (146, 171))
    body = card.crop((0, 0, 146, 129))
    mask = body.getchannel('A')
    ImageDraw.Draw(mask).rectangle((0, 123, 146, 129), fill=0)
    for cx in (42, 104):
        wheel_edge = Image.new('L', body.size)
        ImageDraw.Draw(wheel_edge).ellipse((cx - 13, 101, cx + 13, 127), fill=255)
        mask.paste(card.getchannel('A').crop((0, 0, 146, 129)), (0, 0), wheel_edge)
    ImageDraw.Draw(mask).rectangle((0, 113, 23, 129), fill=0)
    ImageDraw.Draw(mask).rectangle((123, 113, 145, 129), fill=0)
    body.putalpha(mask)
    return_cart.alpha_composite(body, (0, 32))
    # The thumbs-up cel's upper body is seated in the heap. The plaque's
    # original foreground ore lip hides the join at the waist.
    rider = list(atlas_frames('rail_exit'))[4].crop((21, 1, 51, 28)).transpose(Image.FLIP_LEFT_RIGHT)
    rider = rider.resize((60, 54), Image.NEAREST)
    return_cart.alpha_composite(rider, (38, 0))
    return_cart.alpha_composite(card.crop((31, 25, 99, 49)), (31, 57))
    return_cart.save(OUT / 'car/journey_return.png')
    Image.open(OUT / 'cards/card_W.png').crop((0, 18, 64, 31)).save(OUT / 'car/journey_rail.png')

def paving():
    # The approved keys show level track. Fit each half to the same endpoints
    # as the permanent pieces, without turning the full cell or exposing gaps.
    rows, cols = np.indices((42, 32))
    frames = []
    for crop, _, _ in sheet_cells(src('RAIL-pave'), 8):
        level = to_size(crop, 64, 42)
        for start, end in ((0, 0), (19, 0), (-19, 0), (0, 0), (0, -19), (0, 19)):
            half = len(frames) % 6 // 3
            rail_y = 22 + start + (end - start) * cols / 31
            source_y = np.where(rows < rail_y, rows * 22 / rail_y,
                                22 + (rows - rail_y) * 19 / (41 - rail_y).clip(1))
            frames.append(Image.fromarray(level[np.clip(np.rint(source_y).astype(int), 0, 41), cols + 32 * half]))
    write_atlas('car/rail_pave.json', frames, 21, 1)


def rail_win_palette():
    halves = [to_size(tile, 32, 42) for tile in parts(cc.key(src('RAIL')), 2)[:7]]
    # The caves' existing copper, gold and steel ramps. Remap from the
    # original tile once per bank so colour changes never compound.
    copper = [0x89401f, 0xb14c1d, 0xdd6515, 0xf89a10, 0xf9bd1d, 0xf7d476, 0xf4f2df]
    steel = [0x4a4448, 0x807d7f, 0xada0a3, 0xbfc3c4]
    gold = lambda color: [(color >> 16) & 255, (color >> 8) & 255, color & 255]
    dark = dict(zip(copper + steel, [0x5d241d, 0x89401f, 0xb14c1d, 0xdd6515,
        0xf89a10, 0xf9bd1d, 0xf7d476, 0x311a16, 0x4a4448, 0x807d7f, 0xada0a3]))
    light = [dict(zip(steel, shades)) | {
        color: copper[min(len(copper) - 1, i + step)] for i, color in enumerate(copper) if i >= 2
    } for step, shades in enumerate((
        [0x89401f, 0xdd6515, 0xf9bd1d, 0xf7d476],
        [0xb14c1d, 0xf89a10, 0xf7d476, 0xf4f2df],
        [0xdd6515, 0xf9bd1d, 0xf4f2df, 0xf4f2df],
    ), start=1)]
    frames = []
    for ramp in [dark, *light]:
        for half in halves:
            frame = half.copy()
            for source, target in ramp.items():
                mask = (half[..., :3] == gold(source)).all(axis=2) & (half[..., 3] != 0)
                frame[mask, :3] = gold(target)
            frames.append(Image.fromarray(frame))
    write_atlas('car/rail_win_palette.json', frames, 21, 1)


def rails():
    # The top row is the approved seven half-tiles. The wide tile below is
    # already used by cards() for WILD outside the cart presentation.
    tiles = parts(cc.key(src('RAIL')), 2)
    assert len(tiles) == 8, f'Expected seven rail halves and a base, found {len(tiles)}'
    halves = [Image.fromarray(to_size(tile, 32, 42)) for tile in tiles[:7]]
    write_atlas('car/rail_halves.json', halves, 21, 1)
    paving()
    rail_win_palette()

    for i, badge in enumerate(parts(cc.key(src('plate')), 1)):
        save(tight(pixelize(badge, (28 + 4 * i) / badge.shape[1])), OUT / f'car/ore_plate_{i}.png')

    # Keep the full drawn short rail with the cart. Match the painted rail
    # midpoint across poses instead of aligning the lowest sleeper corner.
    level = sheet_cells(src('CART-flat'), 6)[0][0]
    scale = CART_H / level.shape[0]
    moves = {
        'up': sequence('CART-up', 'loop12', src('CART-up'), scale, anchor='centre'),
        'down': sequence('CART-down', 'loop12', src('CART-down'), scale, anchor='centre'),
    }
    for code, count in [('flat2up', 3), ('flat2down', 3), ('exit', 8)]:
        moves[code] = [
            D(tight(pixelize(crop, scale)))
            for crop, _, _ in sheet_cells(src(f'CART-{code}'), count_keys(f'CART-{code}'))[:count]
        ]
    for code, drawings in moves.items():
        for d in drawings:
            d.ax = d.a.shape[1] / 2
            middle = round(d.ax)
            rail_bottom = np.nonzero((d.a[:, middle-2:middle+3, 3] > 0).sum(axis=1) >= 3)[0][-1]
            d.off = int(rail_bottom) - 2 - d.a.shape[0]
        width, _, foot = canvas_for([drawings])
        below = max(-d.off for d in drawings)
        canvas = (width, foot + below + 2, foot)
        write_atlas(f'car/rail_{code}.json', layers(drawings, canvas, CAR_FACTOR), foot, CAR_FACTOR)


# ── scenes ───────────────────────────────────────────────────────────────────────────────────────────────────────
SCENES = {'mg': ('BG-mg', 'BG-mg-port'), 'fg': ('BG-fg-land', 'BG-fg-port'), 'sfg': ('BG-sfg-land', 'BG-sfg-port')}


def plate(path, w, h):
    im = Image.open(path).convert('RGB')
    r = max(w / im.width, h / im.height)
    im = im.resize((round(im.width * r * 4), round(im.height * r * 4)), Image.LANCZOS)
    x0, y0 = (im.width - w * 4) // 2, (im.height - h * 4) // 2
    im = im.crop((x0, y0, x0 + w * 4, y0 + h * 4)).resize((w, h), Image.BOX)
    q = im.quantize(colors=32, method=Image.Quantize.MEDIANCUT, kmeans=4, dither=Image.Dither.NONE)
    return q.convert('RGB')


def scenes():
    for sc, (land, port) in SCENES.items():
        plate(src(land), 512, 288).save(OUT / f'scene/{sc}/base.png')
        plate(src(port), 240, 427).save(OUT / f'scene/{sc}/base_portrait.png')
        print(f'  {sc}: base 512x288, portrait 240x427')


# ── backdrop life: the drawn object loops (BG-<scene>-obj-*), baked onto their own canvases ─────────────────────────
# Each item = one object's states played at 12 drawings a second; a move along a path (ore down the chute, the far
# cart, the drop, the bat) is baked into the drawings, and the quiet part of the cycle repeats one empty drawing.
# Placed on the plates' own features, in the side bands (the board covers the middle). Plate px.
LIFE_FPS = 12
_OBJ_CELLS = {}


def obj_cut(path, n):
    """n states in one row: the n widest runs of inked columns (a gap of 6+ px splits), left to right"""
    rgba = cc.key(path)
    a = rgba[..., 3] > 0
    cols = a.sum(0) > 0
    runs, start, blank = [], None, 0
    for x, v in enumerate(list(cols) + [False] * 7):
        if v:
            start = x if start is None else start
            blank = 0
        elif start is not None:
            blank += 1
            if blank >= 6:
                runs.append((start, x - blank + 1))
                start, blank = None, 0
    runs = sorted(sorted(runs, key=lambda r: r[1] - r[0], reverse=True)[:n])
    assert len(runs) == n, (path, len(runs))
    out = []
    for x0, x1 in runs:
        part = rgba[:, x0:x1]
        ys = np.nonzero(part[..., 3].any(1))[0]
        out.append(part[ys.min():ys.max() + 1])
    return out


def obj_states(name, n, height=None, width=None, crop_bottom=0.0, keep_top=None):
    """the object's n states, art RGBA at one scale (the tallest state `height` / the widest `width` art px)"""
    if name not in _OBJ_CELLS:
        _OBJ_CELLS[name] = obj_cut(CELS / W.PICKS[name], n)
    cs = _OBJ_CELLS[name]
    if keep_top:
        cs = [c[:round(c.shape[0] * keep_top)] for c in cs]
    if crop_bottom:
        cs = [c[:round(c.shape[0] * (1 - crop_bottom))] for c in cs]
    cs = [tight(c) for c in cs]
    if height:
        s = height / max(c.shape[0] for c in cs)
    else:
        s = width / max(c.shape[1] for c in cs)
    return [tight(pixelize(c, s)) for c in cs], s


def bake(steps, pad=1):
    """steps: [(drawing or None, cx, bottom)] plate px -> (frames as images, x, y of the canvas, play order)"""
    boxes = [(cx - d.shape[1] / 2, bottom - d.shape[0], cx + d.shape[1] / 2, bottom) for d, cx, bottom in steps if d is not None]
    x0, y0 = int(np.floor(min(b[0] for b in boxes))) - pad, int(np.floor(min(b[1] for b in boxes))) - pad
    x1, y1 = int(np.ceil(max(b[2] for b in boxes))) + pad, int(np.ceil(max(b[3] for b in boxes))) + pad
    ims, order, seen = [], [], {}
    for d, cx, bottom in steps:
        key = None if d is None else (id(d), round(cx), round(bottom))
        if key not in seen:
            im = Image.new('RGBA', (x1 - x0, y1 - y0))
            if d is not None:
                im.alpha_composite(Image.fromarray(d), (round(cx - d.shape[1] / 2) - x0, round(bottom - d.shape[0]) - y0))
            seen[key] = len(ims)
            ims.append(im)
        order.append(seen[key])
    return ims, x0, y0, order


def path(a, b, n, ease=None):
    out = []
    for i in range(n):
        t = i / max(1, n - 1)
        t = t * t if ease == 'in' else t
        out.append((a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t))
    return out


def ore_chute(top, end, drop_to, h, gap):
    ores, _ = obj_states('BG-mg-obj-chute_ore', 6, height=h)
    steps = [(ores[i % 6], x, y) for i, (x, y) in enumerate(path(top, end, 14))]
    steps += [(ores[(14 + i) % 6], x, y) for i, (x, y) in enumerate(path(end, drop_to, 5, 'in'))]
    return steps + [(None, *drop_to)] * gap


def far_cart(a, b, h0, h1, n, gap):
    path_pts = path(a, b, n)
    steps = []
    for i, (x, y) in enumerate(path_pts):
        h = round(h0 + (h1 - h0) * i / (n - 1))
        carts, _ = obj_states('BG-mg-obj-far_cart', 4, height=h, crop_bottom=0.2)
        steps.append((carts[i % 4], x, y))
    return steps + [(None, *b)] * gap


def drip(x, top, floor, gap):
    ds, s = obj_states('BG-mg-obj-drip', 6, width=5)
    st = [(ds[0], x, top + ds[0].shape[0])] * 6 + [(ds[1], x, top + ds[1].shape[0])] * 6 + [(ds[2], x, top + ds[2].shape[0])] * 8
    st += [(ds[3], px, py) for px, py in path((x, top + ds[3].shape[0]), (x, floor), 9, 'in')]
    st += [(ds[4], x, floor)] * 3 + [(ds[5], x, floor)] * 3
    return st + [(None, x, floor)] * gap


def held(states, cx, bottom, holds):
    return [(states[i] if i is not None else None, cx, bottom) for i, n in holds for _ in range(n)]


def life_items(sc, orient):
    if sc == 'mg' and orient == 'land':
        return [ore_chute((428, 80), (469, 147), (470, 196), 7, 14),
                far_cart((394, 194), (378, 236), 5, 11, 26, 40),
                drip(405, 70, 242, 20), drip(57, 40, 236, 34)]
    if sc == 'mg' and orient == 'port':
        return [ore_chute((158, 304), (200, 366), (204, 398), 5, 18), drip(30, 150, 280, 28)]
    if sc == 'fg' and orient == 'land':
        bub_big, _ = obj_states('BG-fg-obj-lava_bubble', 4, width=18)
        bub_small, _ = obj_states('BG-fg-obj-lava_bubble', 4, width=12)
        steam, _ = obj_states('BG-fg-obj-steam', 6, height=20, keep_top=0.55)
        gauge, _ = obj_states('BG-fg-obj-gauge', 4, width=22)
        g_bottom = 65 + gauge[0].shape[0]
        return [held(bub_big, 72, 244, [(0, 5), (1, 5), (2, 7), (3, 4), (None, 26)]),
                held(bub_small, 136, 246, [(None, 17), (0, 4), (1, 4), (2, 6), (3, 3), (None, 12)]),
                held(steam, 434, 84, [(5, 3), (4, 3), (3, 3), (2, 3), (1, 4), (0, 6), (1, 3), (2, 3), (3, 3), (4, 3), (5, 3), (None, 30)]),
                held(gauge, 478, g_bottom, [(0, 20), (1, 3), (2, 2), (1, 3), (0, 10), (3, 2), (0, 14)])]
    if sc == 'fg' and orient == 'port':
        bub, _ = obj_states('BG-fg-obj-lava_bubble', 4, width=10)
        return [held(bub, 162, 78, [(0, 5), (1, 5), (2, 6), (3, 4), (None, 30)])]
    if sc == 'sfg' and orient == 'land':
        cry, _ = obj_states('BG-sfg-obj-crystal', 4, width=30)
        cry2, _ = obj_states('BG-sfg-obj-crystal', 4, width=26)
        bat, _ = obj_states('BG-sfg-obj-bat', 4, width=14)
        fly = [(bat[i % 4], x, y + (2 if i % 4 == 2 else 0)) for i, (x, y) in enumerate(path((6, 88), (124, 46), 36))]
        return [held(cry, 496, 152, [(0, 24), (1, 4), (2, 4), (3, 4), (0, 12)]),
                held(cry2, 166, 189, [(0, 12), (1, 4), (2, 4), (3, 4), (0, 26)]),
                fly + [(None, 124, 46)] * 90]
    if sc == 'sfg' and orient == 'port':
        bat, _ = obj_states('BG-sfg-obj-bat', 4, width=12)
        fly = [(bat[i % 4], x, y + (2 if i % 4 == 2 else 0)) for i, (x, y) in enumerate(path((4, 150), (200, 110), 44))]
        return [fly + [(None, 200, 110)] * 90]
    return []


def life():
    data = json.load(open(APP / 'src/game/sceneLife.json', encoding='utf-8'))
    for sc in ('mg', 'fg', 'sfg'):
        for orient in ('land', 'port'):
            ims, items = [], []
            for k, steps in enumerate(life_items(sc, orient)):
                frames, x, y, order = bake(steps)
                base = len(ims)
                ims += frames
                items.append({'type': 'loop', 'frames': [base + i for i in order], 'x': x, 'y': y, 'fps': LIFE_FPS, 'phase': k * 7})
            rel = f'{sc}/life_{orient}'
            pack_life(rel, sc, orient, ims)
            data[f'{sc}_{orient}'] = {'sheet': rel, 'items': items}
            print(f'  {rel}: {len(items)} items, {len(ims)} drawings')
    (APP / 'src/game/sceneLife.json').write_text(json.dumps(data, separators=(',', ':')), encoding='utf-8')


def pack_life(rel, sc, orient, ims):
    x = y = row_h = 0
    pos = []
    for im in ims:
        if x + im.width > 1024:
            x, y, row_h = 0, y + row_h + 1, 0
        pos.append((x, y))
        x += im.width + 1
        row_h = max(row_h, im.height)
    sheet = Image.new('RGBA', (1024 if y else max(1, x), y + row_h))
    frames = {}
    for i, (im, (px, py)) in enumerate(zip(ims, pos)):
        sheet.alpha_composite(im, (px, py))
        frames[f'mr_{sc}_{orient}_{i:03d}'] = {'frame': {'x': px, 'y': py, 'w': im.width, 'h': im.height}, 'rotated': False,
                                               'trimmed': False, 'spriteSourceSize': {'x': 0, 'y': 0, 'w': im.width, 'h': im.height},
                                               'sourceSize': {'w': im.width, 'h': im.height}}
    target = OUT / f'scene/{rel}'
    sheet.save(target.with_suffix('.webp'), lossless=True)
    target.with_suffix('.json').write_text(json.dumps({'frames': frames, 'meta': {'image': target.with_suffix('.webp').name,
                                           'size': {'w': sheet.width, 'h': sheet.height}, 'scale': '1'}}, separators=(',', ':')), encoding='utf-8')


if __name__ == '__main__':
    jobs = sys.argv[1:] or ['symbols', 'cards', 'cast', 'whistle', 'car', 'scenes', 'life', 'brand', 'rails', 'housing', 'duel', 'smelter', 'interface', 'journey']
    for j in jobs:
        print(j)
        globals()[j]()
