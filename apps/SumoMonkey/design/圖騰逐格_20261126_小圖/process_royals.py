#!/usr/bin/env python3
"""Royals' win act (A K Q J 10 twirl on their rope, review 2026-11-26): Codex sheets -> game frame files.

    /Applications/anaconda3/bin/python3 process_royals.py            # all five, picks from picks.json
    /Applications/anaconda3/bin/python3 process_royals.py --proof    # also writes proof sheets in work/

Sheets: <stem>-1to4-<pick>.png (drawings 1..4) and <stem>-5to8-<pick>.png (5..8), magenta ground, four objects each.
Drawing 1 and 8 are the REST state: the game shows the shipped l*_*.png there, so the drawings are only used for 2..7.

1. Key: magenta -> alpha. A pixel p = a*fg + (1-a)*magenta; magenta-ness m = min(R, B) - G is 255 on the ground and
   about 0 on ink / ivory / salmon, so a = 1 - m/255 and fg = (p - (1-a)*magenta) / a.
2. Split each sheet into its four objects (column bands, then the alpha box inside each band).
3. Register: each sheet's own rest drawing (1 on the first sheet, 8 on the second) gives the scale (alpha-box height
   ratio to the shipped art: the twirl never changes the height) and the colour gain (median paper tone ratio). Every
   drawing is then placed by its ROPE LOOP TOP (topmost opaque row, centred on its middle) onto the shipped loop top:
   the prompt keeps the loop fixed and everything below turns about the vertical line through it.
4. Faces: drawings 2 and 7 show the front turned about 45 degrees. The generator drew them blank; the shipped face
   (lettering, and the 10's handprint: everything make_refs.py painted out) is laid back on, squashed to the drawn
   face's width and centred on it. The drawn face is the brightest run of columns across the lettering band (the
   board's thickness strip is hatched, darker). Drawing 3 (an edge-on sliver) and the back (4, 5, 6) carry no face.
5. Export: every drawing in one rectangle per symbol (the shipped art's alpha box + 6 px, inside 0..512), 1 file px per
   art px, webp q92; checks: no alpha on the file border, no magenta-tinted visible pixel, rest alignment (alpha IoU of
   the registered rest drawing vs the shipped art).
"""
import json
import sys
from pathlib import Path

import numpy as np
from PIL import Image
from scipy import ndimage as ndi

HERE = Path(__file__).resolve().parent
APP = HERE.parents[1]
SHIPPED = APP / 'static/assets/sprites/sumoSymbols'
OUT = Path(sys.argv[sys.argv.index('--out') + 1]) if '--out' in sys.argv else SHIPPED / 'frames'
WORK = HERE / 'work'
WORK.mkdir(exist_ok=True)
ITEMS = {  # code: (stem, shipped file, ref key)
    'L1': ('a-ema-twirl', 'l1_a', 'a'),
    'L2': ('k-board-twirl', 'l2_k', 'k'),
    'L3': ('q-disc-twirl', 'l3_q', 'q'),
    'L4': ('j-tag-twirl', 'l4_j', 'j'),
    'L5': ('t-card-twirl', 'l5_10', 't'),
}
FACE_DRAWINGS = {2: 'left', 7: 'right'}   # drawing -> side of the thickness strip
PAD = 6
FILE_SCALE = 0.5
SX_MEAN = {'L1'}


def key_magenta(path):
    im = np.asarray(Image.open(path).convert('RGB')).astype(np.float32)
    r, g, b = im[..., 0], im[..., 1], im[..., 2]
    m = np.clip(np.minimum(r, b) - g, 0, 255)
    a = np.clip(1 - m / 255.0, 0, 1)
    a[a < 0.06] = 0
    mag = np.array([255, 0, 255], np.float32)
    fg = (im - (1 - a[..., None]) * mag) / np.maximum(a[..., None], 1e-3)
    fg = np.clip(fg, 0, 255)
    # keep only solid blobs (drop specks)
    solid = a > 0.5
    lab, n = ndi.label(solid)
    if n:
        sizes = ndi.sum(solid, lab, range(1, n + 1))
        keep = np.isin(lab, [i + 1 for i, s in enumerate(sizes) if s > 400])
        a = a * ndi.binary_dilation(keep, iterations=2)
    return np.dstack([fg, a * 255]).astype(np.float32)


def split4(rgba):
    """the four objects, split at the three widest empty-column gaps (objects need not sit in equal quarters)"""
    a = rgba[..., 3] > 127
    used = a.any(0)
    xs = np.nonzero(used)[0]
    gaps = []
    run = None
    for x in range(xs.min(), xs.max() + 1):
        if not used[x]:
            run = x if run is None else run
        elif run is not None:
            gaps.append((x - run, run, x)); run = None
    cuts = sorted(sorted(gaps, reverse=True)[:3], key=lambda g: g[1])
    if len(cuts) < 3:
        raise SystemExit('fewer than four objects')
    bounds = [xs.min()] + [(g[1] + g[2]) // 2 for g in cuts] + [xs.max() + 1]
    out = []
    for i in range(4):
        x0, x1 = bounds[i], bounds[i + 1]
        ys, xx = np.nonzero(a[:, x0:x1])
        out.append((rgba, (x0, x1), (xx.min() + x0, ys.min(), xx.max() + x0 + 1, ys.max() + 1)))
    return out


def loop_top(alpha, box):
    """(x, y) of the rope loop's top: the middle of the topmost 8 opaque rows inside the object box"""
    x0, y0, x1, y1 = box
    a = alpha[y0:y1, x0:x1] > 127
    rows = np.nonzero(a.any(1))[0]
    top = rows[0]
    band = a[top:top + 8]
    xs = np.nonzero(band.any(0))[0]
    return x0 + (xs.min() + xs.max() + 1) / 2, y0 + top


def shipped(name):
    return np.asarray(Image.open(SHIPPED / f'{name}.png').convert('RGBA')).astype(np.float32)


def box_of(alpha, thr=127):
    ys, xs = np.nonzero(alpha > thr)
    return xs.min(), ys.min(), xs.max() + 1, ys.max() + 1


def place(rgba_sheet, box, scale, anchor_src, anchor_dst, gain, size=512, margin=0):
    sx, sy = scale if isinstance(scale, tuple) else (scale, scale)
    """resample the object in `box` by `scale` so anchor_src lands on anchor_dst, in a (size+2m)^2 canvas"""
    x0, y0, x1, y1 = box
    obj = rgba_sheet[max(0, y0 - 4):y1 + 4, max(0, x0 - 4):x1 + 4]
    ox, oy = max(0, x0 - 4), max(0, y0 - 4)
    h, w = obj.shape[:2]
    nw, nh = max(1, round(w * sx)), max(1, round(h * sy))
    pm = obj.copy()
    pm[..., :3] *= pm[..., 3:4] / 255.0     # premultiply before resampling
    chans = [np.asarray(Image.fromarray(pm[..., c].astype(np.float32), 'F').resize((nw, nh), Image.LANCZOS)) for c in range(4)]
    res = np.dstack(chans)
    cw = size + 2 * margin
    out = np.zeros((cw, cw, 4), np.float32)
    dx = anchor_dst[0] + margin - (anchor_src[0] - ox) * sx
    dy = anchor_dst[1] + margin - (anchor_src[1] - oy) * sy
    ix, iy = int(round(dx)), int(round(dy))
    # sub-pixel remainder by a shift of the resampled object
    res = ndi.shift(res, (dy - iy, dx - ix, 0), order=1, mode='constant')
    xa, ya = max(0, ix), max(0, iy)
    xb, yb = min(cw, ix + res.shape[1]), min(cw, iy + res.shape[0])
    out[ya:yb, xa:xb] = res[ya - iy:yb - iy, xa - ix:xb - ix]
    a = np.clip(out[..., 3], 0, 255)
    rgb = out[..., :3] / np.maximum(a[..., None] / 255.0, 1e-3)
    rgb = np.clip(rgb * gain[None, None, :], 0, 255)
    return np.dstack([rgb, a])


def place_split(rgba_sheet, box, sx, split_src, sy_top, sy_low, anchor_src_x, anchor_dst, gain, size=512):
    """like place(), but the rows above split_src (the rope / bow) and below it (the plaque) get their own vertical
    scale, so the loop top lands on the shipped loop top AND the plaque on the shipped plaque. Placed by the turning
    axis (anchor_src_x -> anchor_dst[0]) and the object's bottom edge (box[3] -> anchor_dst[1])."""
    x0, y0, x1, y1 = box
    ox, oy = max(0, x0 - 4), y0
    obj = rgba_sheet[oy:y1, ox:x1 + 4].copy()
    obj[..., :3] *= obj[..., 3:4] / 255.0
    cut = int(round(split_src - oy))
    parts = []
    for seg, sy in ((obj[:cut], sy_top), (obj[cut:], sy_low)):
        if seg.shape[0] == 0:
            continue
        nw, nh = max(1, round(seg.shape[1] * sx)), max(1, round(seg.shape[0] * sy))
        parts.append(np.dstack([np.asarray(Image.fromarray(seg[..., c].astype(np.float32), 'F').resize((nw, nh), Image.LANCZOS)) for c in range(4)]))
    w = min(p.shape[1] for p in parts)
    res = np.concatenate([p[:, :w] for p in parts], 0)
    out = np.zeros((size, size, 4), np.float32)
    dx = anchor_dst[0] - (anchor_src_x - ox) * sx
    dy = anchor_dst[1] - res.shape[0]
    ix, iy = int(round(dx)), int(round(dy))
    res = ndi.shift(res, (dy - iy, dx - ix, 0), order=1, mode='constant')
    xa, ya = max(0, ix), max(0, iy)
    xb, yb = min(size, ix + res.shape[1]), min(size, iy + res.shape[0])
    out[ya:yb, xa:xb] = res[ya - iy:yb - iy, xa - ix:xb - ix]
    a = np.clip(out[..., 3], 0, 255)
    rgb = out[..., :3] / np.maximum(a[..., None] / 255.0, 1e-3)
    return np.dstack([np.clip(rgb * gain[None, None, :], 0, 255), a])


def card_box(rgba):
    """the plaque's paper / board face: the biggest ivory blob, holes filled (the rope and bow are salmon)"""
    r, g, b, a = [rgba[..., i] for i in range(4)]
    ivory = (a > 200) & (r > 170) & (g > 160) & (b > 130) & ((r - b) < 60)
    ivory = ndi.binary_closing(ivory, iterations=3)
    lab, n = ndi.label(ivory)
    m = ndi.binary_fill_holes(lab == (1 + int(np.argmax(ndi.sum(ivory, lab, range(1, n + 1))))))
    ys, xs = np.nonzero(m)
    return xs.min(), ys.min(), xs.max() + 1, ys.max() + 1


def paper_median(rgba):
    a = rgba[..., 3] > 250
    rgb = rgba[..., :3][a]
    lum = rgb @ np.array([0.3, 0.59, 0.11])
    bright = rgb[lum > np.percentile(lum, 60)]
    return np.median(bright, 0)


def face_layer(name, key):
    """the shipped face content: the shipped pixels make_refs painted out (lettering, the 10's handprint), with alpha"""
    ship = shipped(name)
    ref = np.asarray(Image.open(HERE / f'ref-{key}.png').convert('RGBA')).astype(np.float32)
    diff = np.abs(ship[..., :3] - ref[..., :3]).max(-1)
    m = ndi.binary_dilation(diff > 10, iterations=2) & (ship[..., 3] > 0)
    soft = ndi.gaussian_filter(m.astype(np.float32), 1.0)
    layer = ship.copy()
    layer[..., 3] = ship[..., 3] * np.clip(soft * 1.4, 0, 1)
    ys, xs = np.nonzero(m)
    return layer, (xs.min(), ys.min(), xs.max() + 1, ys.max() + 1)


def body_columns(rgba, y0, y1):
    """per column over the band y0..y1: share opaque, mean luminance of the opaque pixels"""
    band = rgba[y0:y1]
    a = band[..., 3] > 200
    lum = band[..., :3] @ np.array([0.3, 0.59, 0.11])
    cover = a.mean(0)
    mean = np.where(a.sum(0) > 0, (lum * a).sum(0) / np.maximum(a.sum(0), 1), 0)
    return cover, mean


def lay_face(draw, face, fbox, rest_face_w, side):
    x0, y0, x1, y1 = fbox
    cover, mean = body_columns(draw, y0, y1)
    cols = np.nonzero(cover > 0.85)[0]
    if len(cols) == 0:
        return draw, None
    bx0, bx1 = cols.min(), cols.max() + 1
    # the face = the board minus its thickness strip: from the strip's side, step inward over the hatched (darker)
    # columns; the ink outline on the far side stays part of the face, as on the shipped art
    med = np.median(mean[bx0:bx1])
    dark = mean < med - 14
    if side == 'left':
        fx0 = bx0
        while fx0 < bx1 - 1 and (dark[fx0] or fx0 - bx0 < 3):
            fx0 += 1
        fx1 = bx1
    else:
        fx1 = bx1
        while fx1 > bx0 + 1 and (dark[fx1 - 1] or bx1 - fx1 < 3):
            fx1 -= 1
        fx0 = bx0
    face_w = fx1 - fx0
    sx = min(1.0, face_w / rest_face_w)
    if sx < 0.35:
        return draw, {'face_cols': [int(fx0), int(fx1)], 'squash': round(sx, 3), 'skipped': True}
    # the shipped body width at the lettering band -> the lettering squashed by the same ratio about the face centre
    lx0, ly0, lx1, ly1 = fbox
    crop = face[ly0:ly1, lx0:lx1]
    nw = max(1, round(crop.shape[1] * sx))
    pm = crop.copy()
    pm[..., :3] *= pm[..., 3:4] / 255.0
    sq = np.dstack([np.asarray(Image.fromarray(pm[..., c].astype(np.float32), 'F').resize((nw, crop.shape[0]), Image.LANCZOS)) for c in range(4)])
    # where the lettering sat relative to the rest face centre, kept proportionally
    rest_cx = REST_FACE[CUR][0]
    rel = ((lx0 + lx1) / 2 - rest_cx) * sx
    cx = (fx0 + fx1) / 2 + rel
    px = int(round(cx - nw / 2))
    out = draw.copy()
    a_l = np.clip(sq[..., 3], 0, 255) / 255.0
    rgb_l = sq[..., :3] / np.maximum(a_l[..., None], 1e-3)
    xa, xb = max(0, px), min(out.shape[1], px + nw)
    seg = slice(xa - px, xb - px)
    region = out[ly0:ly1, xa:xb]
    al = a_l[:, seg][..., None] * (region[..., 3:4] / 255.0)   # only on the drawn board
    region[..., :3] = region[..., :3] * (1 - al) + rgb_l[:, seg] * al
    out[ly0:ly1, xa:xb] = region
    return out, {'face_cols': [int(fx0), int(fx1)], 'squash': round(sx, 3), 'body_cols': [int(bx0), int(bx1)]}


REST_FACE = {}
CUR = None


def main():
    global CUR
    proof = '--proof' in sys.argv
    picks = json.load(open(HERE / (sys.argv[sys.argv.index('--picks') + 1] if '--picks' in sys.argv else 'picks.json')))
    report = {}
    for code, (stem, name, key) in ITEMS.items():
        CUR = code
        ship = shipped(name)
        sb = box_of(ship[..., 3])
        ship_loop = loop_top(ship[..., 3], sb)
        face, fbox = face_layer(name, key)
        # the shipped face's columns across the lettering band
        cover, mean = body_columns(ship, fbox[1], fbox[3])
        cols = np.nonzero(cover > 0.85)[0]
        REST_FACE[code] = ((cols.min() + cols.max() + 1) / 2, cols.max() + 1 - cols.min())
        drawings = {}
        info = {}
        s2 = picks[stem].get('sheet2') or f'{stem}-5to8-{picks[stem]["5to8"]}.png'
        for sheet, first, rest_idx in ((f'{stem}-1to4-{picks[stem]["1to4"]}.png', 1, 0), (s2, 5, 3)):
            rgba = key_magenta(HERE / 'delivery' / sheet)
            parts = split4(rgba)
            _, _, rbox = parts[rest_idx]
            # per axis, from the plaque's FACE (card_box), not the whole object: the generator drew the plaques taller
            # and narrower and the bows / rope loops at their own size, so a whole-box fit left the 10's card 43 px short
            # (11-26, seen at the 7 -> rest swap in game). Every drawing of the sheet gets the same two factors, and is
            # placed by the rope loop's x (the turning axis) and the plaque's BOTTOM edge (the turn never changes it).
            sub = rgba[rbox[1]:rbox[3], rbox[0]:rbox[2]]
            rc = card_box(sub); sc_ = card_box(ship)
            rest_loop = loop_top(rgba[..., 3], rbox)
            sx = (sc_[2] - sc_[0]) / (rc[2] - rc[0])
            if code in SX_MEAN:
                # the ema: the generator drew its roof eaves wider than the body than the shipped art does; the face fit
                # pushed the back drawing's roof past the sprite square. Meet halfway with the whole-box width.
                sx = float(np.sqrt(sx * (sb[2] - sb[0]) / (rbox[2] - rbox[0])))
            # rows: loop top .. plaque top (rope / bow) and plaque top .. bottom, each onto the shipped rows
            rest_card_top = rbox[1] + rc[1]
            sy_top = (sc_[1] - ship_loop[1]) / max(1, rest_card_top - rest_loop[1])
            sy_low = (sb[3] - sc_[1]) / max(1, rbox[3] - rest_card_top)
            scale = (sx, sy_low, sy_top)
            card_from_bottom = rbox[3] - rest_card_top   # the plaque top's height above the bottom: the same in every drawing
            ship_anchor = (ship_loop[0], sb[3])
            gain = np.ones(3)
            rest_placed = place_split(rgba, rbox, sx, rest_card_top, sy_top, sy_low, rest_loop[0], ship_anchor, gain)
            gain = np.clip(paper_median(ship) / np.maximum(paper_median(rest_placed), 1), 0.85, 1.15)
            rest_placed = place_split(rgba, rbox, sx, rest_card_top, sy_top, sy_low, rest_loop[0], ship_anchor, gain)
            pc = card_box(rest_placed)
            info[f'card_rest_vs_ship_{first}'] = [int(pc[i] - sc_[i]) for i in range(4)]
            ia, ib = rest_placed[..., 3] > 127, ship[..., 3] > 127
            info[f'rest_iou_{sheet[-5]}{first}'] = round(float((ia & ib).sum() / (ia | ib).sum()), 3)
            info[f'scale_{first}'] = [round(float(v), 4) for v in scale]
            info[f'gain_{first}'] = [round(float(g), 3) for g in gain]
            for i, (_, _, box) in enumerate(parts):
                n = first + i
                if n in (1, 8):
                    continue
                lp = loop_top(rgba[..., 3], box)
                drawings[n] = place_split(rgba, box, sx, box[3] - card_from_bottom, sy_top, sy_low, lp[0], ship_anchor, gain)
        faces = {}
        for n, side in FACE_DRAWINGS.items():
            drawings[n], faces[n] = lay_face(drawings[n], face, fbox, REST_FACE[code][1], side)
        info['faces'] = faces
        # one rectangle for all six: the union of the shipped box and every drawing's box, + PAD, inside 0..512
        boxes = [sb] + [box_of(d[..., 3], 8) for d in drawings.values()]
        x0 = max(0, min(b[0] for b in boxes) - PAD); y0 = max(0, min(b[1] for b in boxes) - PAD)
        x1 = min(512, max(b[2] for b in boxes) + PAD); y1 = min(512, max(b[3] for b in boxes) + PAD)
        # even sizes, so the half-size file is exact (no rounding disagreement with the gate)
        if (x1 - x0) % 2: x1, x0 = (x1 + 1, x0) if x1 < 512 else (x1, x0 - 1)
        if (y1 - y0) % 2: y1, y0 = (y1 + 1, y0) if y1 < 512 else (y1, y0 - 1)
        rect = [int(x0), int(y0), int(x1), int(y1)]
        cut = any(b[0] - PAD < 0 or b[1] - PAD < 0 or b[2] + PAD > 512 or b[3] + PAD > 512 for b in boxes[1:])
        edge, mag, files = {}, {}, []
        OUT.mkdir(exist_ok=True)
        for n in range(2, 8):
            d = drawings[n][y0:y1, x0:x1]
            a = d[..., 3]
            edge[n] = int(max(a[0].max(), a[-1].max(), a[:, 0].max(), a[:, -1].max()))
            rgb = d[..., :3]
            vis = a > 40
            mm = (np.minimum(rgb[..., 0], rgb[..., 2]) - rgb[..., 1] > 60) & vis
            mag[n] = int(mm.sum())
            # half the art resolution: a royal is drawn at about 170 px for its 512 art on a 1920 desktop, and these
            # thirty files would otherwise add ~40 MB of GPU memory (FILE_SCALE; the game sizes them by FRAME_RECTS)
            fw, fh = round(d.shape[1] * FILE_SCALE), round(d.shape[0] * FILE_SCALE)
            pm = d.copy(); pm[..., :3] *= pm[..., 3:4] / 255.0
            pm = np.dstack([np.asarray(Image.fromarray(pm[..., c].astype(np.float32), 'F').resize((fw, fh), Image.LANCZOS)) for c in range(4)])
            al = np.clip(pm[..., 3], 0, 255)
            pm[..., :3] = pm[..., :3] / np.maximum(al[..., None] / 255.0, 1e-3)
            pm[..., 3] = al
            pm[0, :, 3] = pm[-1, :, 3] = 0; pm[:, 0, 3] = pm[:, -1, 3] = 0
            img = Image.fromarray(np.clip(pm, 0, 255).astype(np.uint8))
            p = OUT / f'{name.split("_")[0]}_f{n}.webp'
            img.save(p, 'WEBP', quality=92, method=6)
            files.append(p.name)
        report[code] = {'rect_sprite_px': rect, 'size': [rect[2] - rect[0], rect[3] - rect[1]], 'file_scale': FILE_SCALE,
                        'file_size': [round((rect[2] - rect[0]) * FILE_SCALE), round((rect[3] - rect[1]) * FILE_SCALE)], 'drawing_cut_by_canvas': cut,
                        'edge_alpha_max': edge, 'magenta_px': mag, 'files': files, **info}
        print(code, rect, info, 'edge', edge, 'magenta', mag)
        if proof:
            tiles = [ship] + [drawings[n] for n in range(2, 8)] + [ship]
            row = np.concatenate([np.dstack([t[..., :3] * t[..., 3:] / 255 + np.array([90, 90, 90]) * (1 - t[..., 3:] / 255), np.full(t.shape[:2], 255)]) for t in tiles], 1)
            Image.fromarray(np.clip(row, 0, 255).astype(np.uint8)[..., :3]).save(WORK / f'proof_{code}.jpg', quality=88)
    json.dump(report, open(WORK / 'export_report.json', 'w'), indent=1)


if __name__ == '__main__':
    main()
