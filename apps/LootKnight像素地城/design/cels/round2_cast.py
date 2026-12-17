"""Loot Knight round 2 cast (2026-12-12): the delivered keys + in-betweens -> game atlases.

Sources (LOOTKNIGHT_第二輪動態生圖單.md, round2.py): proposals/.../cels/round2/keys/<code>[-a|-b].png and
cels/round2/inbetween/<code>-<i>-a.png (pairs.json), the idle edits <who>-idle-sway-a / -idle-blink-a.

Per figure, one art scale for every sheet (REST_H art px = the standing figure, measured on the sheets that start on
the rest pose), the 32-colour palette (build_cast_cels.pixelize), and ONE canvas (the union of every drawing), the
anchor on the point between the feet on the ground line. A drawing above the ground in its sheet (a jump, a float)
keeps its height: offset = (its bottom - the sheet's ground) x scale. The first key of an action that starts on the
rest pose IS the game's rest drawing (the same pixels, so the idle hands over without a seam).

Atlases are stored at artFactor 1 (round 1 stored 3: ~88 MB of GPU memory for the cast alone); PixelFigure /
DuelReel draw them with nearest scaling (CAST_ART_FACTOR in castBigTimeline.ts).

    python design/cels/round2_cast.py
"""
import json
import sys
from pathlib import Path

import numpy as np
from PIL import Image

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parent))
import cels_common as cc  # noqa: E402
import build_cast_cels as bc  # noqa: E402
import round2 as r2  # noqa: E402

OUT = bc.OUT
ROUND = r2.OUT
REST_H = bc.REST_H
WHO = {'K': 'driver', 'B': 'rival'}
TORSO = {'K-dash', 'K-run'}          # moving figures: placed by the torso, not the feet
GROUNDED = 3                         # art px: closer to the ground than this counts as standing
RED = {19, 20, 21, 22, 26}           # palette indices of capes, plumes, hair (the idle sway may change only these)


def crop_alpha(a):
    ys, xs = np.nonzero(a[..., 3] > 0)
    return a[ys.min():ys.max() + 1, xs.min():xs.max() + 1]


def figures(path, n):
    rgba = cc.key(path)
    return cc.split(rgba, n)  # [(crop, (x0, y0, x1, y1))]


def anchor_x(a, code):
    alpha = a[..., 3] > 0
    if code in TORSO:
        ys, xs = np.nonzero(alpha[: alpha.shape[0] // 2])
        return xs.mean()
    return cc.feet(a)[0]


class Drawing:
    def __init__(self, arr, code, off=0):
        self.a = arr            # art RGBA, cropped to ink
        self.code = code
        self.off = off          # art px above the ground (>0 = in the air)


def sheet_scale(code, figs_a, run_ref=None):
    """art px per image px for an action's sheets (the generator drew 6-column sheets smaller, and every sheet a
    little differently): the rest pose column sets it (first column, or the last for an action that ends on rest);
    the -b sheet uses its -a sheet's scale; the run loop matches the dash's run pose"""
    keys = r2.ACTIONS[code][4]
    if keys[0] == r2.REST:
        return REST_H / (figs_a[0][1][3] - figs_a[0][1][1])
    if keys[-1] == r2.REST and len(r2.cols_for(code)) == 1:
        return REST_H / (figs_a[-1][1][3] - figs_a[-1][1][1])
    if run_ref is not None:
        return run_ref / (figs_a[0][1][3] - figs_a[0][1][1])
    raise SystemExit(f'no scale for {code}')


def key_drawings(code, run_ref=None):
    """the action's keys as Drawings"""
    who, title, cue, total, keys, pairs, note = r2.ACTIONS[code]
    cols = r2.cols_for(code)
    files = [ROUND / 'keys' / n for n in r2.sheet_names(code)]
    out = []
    s = None
    for f, c in zip(files, cols):
        figs = figures(f, c)
        if s is None:
            s = sheet_scale(code, figs, run_ref)
        bottoms = [box[3] for _, box in figs]
        ground = np.median(bottoms) if code not in TORSO else max(bottoms)
        for crop, box in figs:
            arr = crop_alpha(bc.pixelize(crop, s))
            off = (ground - box[3]) * s
            out.append(Drawing(arr, code, 0 if abs(off) < GROUNDED else round(off)))
    return out[: len(keys)]


def mid_drawings(code, i, a, b, count):
    """the delivered in-between(s) between Drawings a and b"""
    src = ROUND / 'inbetween' / f'{code}-{i}-a.png'
    figs = figures(src, 2 + count)
    (ca, ba), (cb, bb) = figs[0], figs[-1]
    ra = a.a.shape[0] / (ba[3] - ba[1])
    rb = b.a.shape[0] / (bb[3] - bb[1])
    s = (ra + rb) / 2
    if abs(ra - rb) / s > 0.06:
        print(f'    ! {src.name}: neighbours disagree {ra:.4f}/{rb:.4f}')
    # the image's ground from the two neighbours' known heights above it
    ground = ((ba[3] + a.off / s) + (bb[3] + b.off / s)) / 2
    out = []
    for crop, box in figs[1:-1]:
        arr = crop_alpha(bc.pixelize(crop, s))
        off = (ground - box[3]) * s
        both_down = a.off == 0 and b.off == 0
        out.append(Drawing(arr, code, 0 if (both_down or abs(off) < GROUNDED) else round(off)))
    return out


def action(code, rest, run_ref=None):
    """the full drawing list of an action (keys with their in-betweens), K1 = the game rest drawing when it is the rest"""
    who, title, cue, total, keys, pairs, note = r2.ACTIONS[code]
    ks = key_drawings(code, run_ref)
    if keys[0] == r2.REST:
        ks[0] = Drawing(rest, code)
    if keys[-1] == r2.REST:
        ks[-1] = Drawing(rest, code)
    out = []
    mids = {}
    for i, (ka, kb, c) in enumerate(pairs, start=1):
        mids[(ka, kb)] = mid_drawings(code, i, ks[ka - 1], ks[kb - 1], c)
    for k in range(1, len(ks) + 1):
        out.append(ks[k - 1])
        for (ka, kb), ms in mids.items():
            if ka == k and kb == k + 1:
                out += ms
    # a loop's closing pair (last -> first) goes at the end
    for (ka, kb), ms in mids.items():
        if kb == 1:
            out += ms
    assert len(out) == total, (code, len(out), total)
    return out


def figure_scale(p):
    """REST_H / the rest pose's height, the median over the sheets that start on the rest pose"""
    hs = []
    for code, (who, title, cue, total, keys, pairs, note) in r2.ACTIONS.items():
        if who != p or keys[0] != r2.REST:
            continue
        f = ROUND / 'keys' / r2.sheet_names(code)[0]
        crop, box = figures(f, r2.cols_for(code)[0])[0]
        hs.append(box[3] - box[1])
    h = float(np.median(hs))
    print(f'  rest heights {sorted(hs)} -> {h}')
    return REST_H / h


def rest_drawing(who):
    return crop_alpha(np.asarray(Image.open(OUT / f'people/{who}.png').convert('RGBA')))


def idle_edits(p, who, rest):
    """12 cloth-sway drawings (6 sway + the same 6 breathing in) and 2 blinks, all on the rest pixels"""
    def cols(name, n):
        figs = figures(ROUND / 'inbetween' / f'{name}-a.png', n)
        h = np.median([box[3] - box[1] for _, box in figs])
        s = rest.shape[0] / h
        return [crop_alpha(bc.pixelize(c, s)) for c, _ in figs]

    def merge(new, ok):
        """rest pixels, plus the edit's pixels where ok(rest_idx, new_idx, y) (bottom-centre aligned)"""
        out = rest.copy()
        H, W = rest.shape[:2]
        nh, nw = new.shape[:2]
        dx = round(cc.feet(rest)[0] - cc.feet(new)[0])
        dy = H - nh
        for y in range(H):
            for x in range(W):
                sy, sx = y - dy, x - dx
                n = new[sy, sx] if 0 <= sy < nh and 0 <= sx < nw else np.zeros(4, np.uint8)
                r = rest[y, x]
                if (n[3] == 0 and r[3] == 0) or (n[3] and r[3] and (n[:3] == r[:3]).all()):
                    continue
                if ok(pal(r), pal(n), y):
                    out[y, x] = n
        return out

    top = 0
    sway = [merge(d, lambda ri, ni, y: (ri in RED or ri is None) and (ni in RED or ni is None)) for d in cols(f'{p}-idle-sway', 6)]
    sway[0] = rest.copy()
    blinks = [merge(d, lambda ri, ni, y: y < rest.shape[0] * 0.3 and ri is not None and ni is not None)
              for d in cols(f'{p}-idle-blink', 3)]
    belt = top + round(rest.shape[0] * 0.58)
    breath = [bc.lift_above(d, belt, 1) for d in sway]
    return [Drawing(d, 'idle') for d in sway + breath] + [Drawing(blinks[0], 'idle'), Drawing(blinks[1], 'idle')]


PAL_KEY = {tuple(c): i for i, c in enumerate(bc.PAL.tolist())}


def pal(px):
    return None if px[3] == 0 else PAL_KEY.get(tuple(int(v) for v in px[:3]))


def canvas_for(drawings_by_sheet):
    """one canvas for the figure: (w, h, foot), the anchor at (w/2, foot)"""
    left = right = up = 0
    for ds in drawings_by_sheet.values():
        for d in ds:
            ax = anchor_x(d.a, d.code)
            h, w = d.a.shape[:2]
            left = max(left, ax)
            right = max(right, w - ax)
            up = max(up, h + d.off)
    half = int(np.ceil(max(left, right))) + 2
    return 2 * half, int(np.ceil(up)) + 4, int(np.ceil(up)) + 2


def layers(ds, canvas, factor=1):
    w, h, foot = canvas
    out = []
    for d in ds:
        ax = anchor_x(d.a, d.code)
        x0 = round(w / 2 - ax)
        y0 = foot - d.off - d.a.shape[0]
        layer = Image.new('RGBA', (w, h))
        layer.alpha_composite(Image.fromarray(d.a), (x0, y0))
        out.append(layer.resize((w * factor, h * factor), Image.NEAREST) if factor > 1 else layer)
    return out


def tuck_knight_shield_hand(cel):
    """The overhead clang key has an exposed glove below the shield rim."""
    ink = (*map(int, bc.PAL[0]), 255)
    armor_shadow = (*map(int, bc.PAL[7]), 255)
    armor_mid = (*map(int, bc.PAL[8]), 255)
    # The shield keeps its painted rim. Cover the fingers that poke past it and
    # leave the underside of the wrist in shadow where it meets the forearm.
    left, top, _, _ = cel.getbbox()
    spans = [
        (40, 49, 50), (41, 48, 51), (42, 47, 52),
        (43, 46, 52), (44, 45, 52), (45, 44, 51),
        (46, 43, 49), (47, 43, 48), (48, 44, 47),
    ]
    for y, start, stop in spans:
        for x in range(start, stop):
            cel.putpixel((left + x, top + y), armor_shadow if y >= 45 and x >= 45 else ink)
    # Tone down the wrist plate's highlight under the rim so it reads as arm.
    for y, start, stop in [(49, 50, 53), (50, 50, 52), (51, 51, 55), (52, 51, 54), (53, 50, 52)]:
        for x in range(start, stop):
            cel.putpixel((left + x, top + y), armor_mid)


def write_atlas(relative, ims, foot, factor, source):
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
            'anchor': {'x': 0.5, 'y': round(foot * factor / h, 5)},
        }
    target = OUT / relative
    target.parent.mkdir(parents=True, exist_ok=True)
    sheet.save(target.with_suffix('.webp'), lossless=True)
    target.write_text(json.dumps({
        'frames': frames, 'animations': {stem: list(frames)},
        'meta': {'image': target.with_suffix('.webp').name, 'size': {'w': sheet.width, 'h': sheet.height},
                 'scale': '1', 'artFactor': factor, 'source': source},
    }, separators=(',', ':')), encoding='utf-8')
    kb = target.with_suffix('.webp').stat().st_size // 1024
    print(f'  {relative}: {len(ims)} drawings, {sheet.size}, {kb} KB')


SRC = 'cels/round2 (LOOTKNIGHT_第二輪動態生圖單.md)'


def figure(p):
    who = WHO[p]
    print(who)
    rest = rest_drawing(who)
    acts = {code: action(code, rest) for code, v in r2.ACTIONS.items() if v[0] == p and code != 'K-run'}
    if p == 'K':
        # the run loop's first pose (contact) against the dash's full-speed run pose (key 6)
        acts['K-run'] = action('K-run', rest, run_ref=key_drawings('K-dash')[5].a.shape[0])
    sheets = {
        'idle': idle_edits(p, who, rest),
        'watch': acts[f'{p}-watch'],
        'small': acts[f'{p}-small'],
        # the low version after the high one, without its own rest drawing
        'win_big': acts[f'{p}-big'] + acts[f'{p}-big-low'][1:],
        'lose': acts[f'{p}-lose'],
        'getup': acts[f'{p}-getup'],
        'flourish': acts[f'{p}-flourish'],
        'duel': acts[f'{p}-strike' if p == 'K' else f'{p}-cast'],
    }
    canvas = canvas_for(sheets)
    print('  canvas', canvas)
    for name, ds in sheets.items():
        rel = f'people/{who}_idle.json' if name == 'idle' else f'castbig/{who}_{name}.json'
        cels = layers(ds, canvas)
        if p == 'K' and name == 'win_big':
            tuck_knight_shield_hand(cels[10])
        write_atlas(rel, cels, canvas[2], 1, SRC)
    if p == 'K':
        # the dash keeps round 1's car canvas and factor (carTimeline restHeight / restWidth, check_car_timeline)
        car = (bc.CAR[0][0], bc.CAR[0][1], bc.CAR[1])
        launch = acts['K-dash']
        launch[0] = Drawing(rest, 'K-dash')
        write_atlas('car/car_launch.json', layers(launch, car, bc.CAR[2]), car[2], bc.CAR[2], SRC)
        write_atlas('car/car_drive.json', layers(acts['K-run'], car, bc.CAR[2]), car[2], bc.CAR[2], SRC)


if __name__ == '__main__':
    for p in sys.argv[1:] or ['K', 'B']:
        figure(p)
