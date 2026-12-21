"""Loot Knight cast cels, batch 1 (2026-12-05) -> game atlases.

Source: E:/stake/proposals/LootKnight像素地城/cels/batch1/*.png (LOOTKNIGHT_角色逐格生圖單.md §3), generated
"pixel art" that is not on a real grid. Per sheet:
  key (knight magenta, boss green) -> one figure per column -> scale from the sheet's first column (a known
  pose: the rest pose, or the previous sheet's last pose) so every drawing of a figure has one size -> snap to
  the 32-colour master palette -> block-mode downscale onto the art grid (145 art px = the standing figure)
  -> on one canvas per sheet, the feet (or the back foot / the torso) on one point.
The idle loop is NOT the generated breathing (separately drawn bodies boil): it is the generated rest pose
lifted 1 px above the belt (in / out), plus the generated blink's eyes pasted on the rest pose.
Every action starts and ends on the idle rest drawing (the same pixels).

Run with the system python (numpy + scipy + Pillow):  python design/cels/build_cast_cels.py
Keys, play orders and holds: game/castBigTimeline.ts, carTimeline.ts, duelTimeline.ts (loseHolds).
"""
import json
import sys
from pathlib import Path

import numpy as np
from PIL import Image

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parent))
from cels_common import SRC, key, split, feet  # noqa: E402
import build_loot_knight_art as art  # noqa: E402

PAL = np.array([[int(h[i:i + 2], 16) for i in (0, 2, 4)] for h in art.PALETTE], np.int32)
OUT = art.OUTPUT
REST_H = 145          # art px of the standing figure (the old fit box)
COLUMNS = {'K-lose-b': 2, 'B-lose-b': 2, 'K-small-a': 3, 'B-small-a': 3, 'K-dash-a': 3, 'K-dash-b': 3,
           'K-run-a': 3, 'K-run-b': 3, 'B-big-low': 3}


def snap(rgb):
    """nearest master-palette index per pixel (weighted RGB)"""
    flat = rgb.reshape(-1, 3).astype(np.int32)
    w = np.array([3, 4, 2])
    d = (((flat[:, None, :] - PAL[None, :, :]) ** 2) * w).sum(-1)
    return d.argmin(1).reshape(rgb.shape[:2])


def pixelize(crop, s):
    """crop RGBA (image px) -> art-grid RGBA at s art px per image px (block mode over palette indices)"""
    h, w = crop.shape[:2]
    th, tw = max(1, round(h * s)), max(1, round(w * s))
    idx = snap(crop[..., :3])
    idx = np.where(crop[..., 3] > 0, idx, len(PAL))
    by = np.minimum((np.arange(h) * th) // h, th - 1)
    bx = np.minimum((np.arange(w) * tw) // w, tw - 1)
    counts = np.zeros((th, tw, len(PAL) + 1), np.int32)
    np.add.at(counts, (by[:, None], bx[None, :], idx), 1)
    total = counts.sum(-1)
    clear = counts[..., -1] * 2 >= total
    best = counts[..., :-1].argmax(-1)
    out = np.zeros((th, tw, 4), np.uint8)
    out[..., :3] = PAL[best]
    out[..., 3] = np.where(clear, 0, 255)
    return out


def art_feet(a):
    return feet(a)


def anchor_point(a, mode):
    """(x, y) in the art crop that lands on the canvas anchor"""
    fx, fy = art_feet(a)
    if mode == 'feet':
        return fx, fy
    alpha = a[..., 3] > 0
    if mode == 'torso':
        top = alpha[: alpha.shape[0] // 2]
        ys, xs = np.nonzero(top)
        return xs.mean(), fy
    if mode == 'back':  # the boot furthest right (he faces left)
        band = alpha[max(0, fy - 6): fy]
        xs = np.nonzero(band.any(0))[0]
        return xs.max() - 5, fy
    raise ValueError(mode)


def sheet_figs(stem):
    figs = split(key(SRC / f'{stem}.png'), COLUMNS.get(stem, 4))
    return [(img, box[3] - box[1]) for img, box in figs]


def scaled(stem, ref_h_art, ref_col=0):
    """all columns of a sheet at the scale that makes column `ref_col` ref_h_art art px tall"""
    figs = sheet_figs(stem)
    s = ref_h_art / figs[ref_col][1]
    return [pixelize(img, s) for img, _ in figs], s


def lift_above(a, row, n=1):
    out = a.copy()
    out[: row - n] = a[n:row]
    out[row - n: row] = a[row - 1]
    return out


def place(frames, canvas, foot, factor, modes, rest_back=None):
    """each art frame on the canvas (art px) with its anchor at (canvas_w/2, foot); returns factor-scaled RGBA list"""
    cw, ch = canvas
    placed = []
    for a, mode in zip(frames, modes):
        ax, ay = anchor_point(a, mode)
        tx = cw / 2 + (rest_back if mode == 'back' and rest_back is not None else 0)
        x0, y0 = round(tx - ax), foot - ay
        layer = Image.new('RGBA', (cw, ch))
        img = Image.fromarray(a)
        layer.alpha_composite(img, (max(0, x0), max(0, y0)), (max(0, -x0), max(0, -y0)))
        lost = (x0 < 0 or y0 < 0 or x0 + a.shape[1] > cw or y0 + a.shape[0] > ch)
        if lost:
            print('  ! clipped', mode, a.shape, (x0, y0), canvas)
        placed.append(layer.resize((cw * factor, ch * factor), Image.NEAREST))
    return placed


def write_sheet(relative, layers, foot, factor, *, anchor_y=None):
    w, h = layers[0].size
    per_row = max(1, 2048 // (w + 2))
    rows = -(-len(layers) // per_row)
    sheet = Image.new('RGBA', (min(len(layers), per_row) * (w + 2), rows * (h + 2)))
    stem = Path(relative).stem
    frames = {}
    for i, layer in enumerate(layers):
        x, y = i % per_row * (w + 2), i // per_row * (h + 2)
        sheet.alpha_composite(layer, (x, y))
        frames[f'{stem}_{i:02d}'] = {
            'frame': {'x': x, 'y': y, 'w': w, 'h': h}, 'rotated': False, 'trimmed': False,
            'spriteSourceSize': {'x': 0, 'y': 0, 'w': w, 'h': h}, 'sourceSize': {'w': w, 'h': h},
            'anchor': {'x': 0.5, 'y': anchor_y if anchor_y is not None else round(foot * factor / h, 5)},
        }
    target = OUT / relative
    sheet.save(target.with_suffix('.webp'), lossless=True)
    target.write_text(json.dumps({
        'frames': frames, 'animations': {stem: list(frames)},
        'meta': {'image': target.with_suffix('.webp').name, 'size': {'w': sheet.width, 'h': sheet.height},
                 'scale': '1', 'artFactor': factor, 'source': 'cels/batch1 (LOOTKNIGHT_角色逐格生圖單.md)'},
    }, separators=(',', ':')), encoding='utf-8')
    print(f'  {relative}: {len(layers)} drawings, {sheet.size}, {target.with_suffix(".webp").stat().st_size // 1024} KB')
    return sheet


INB = SRC.parent / 'inbetween1'
BIG = ((140, 226), 225, 3)
CAR = ((280, 154), 152, 2)

# In-between pairs per action (ids of the key drawings; LOOTKNIGHT_角色逐格生圖單.md §4). The middle drawing
# goes between a and b in the play list; a pair whose b is 'R' (back to rest) is appended at the end.
PAIRS = {
    'big': [('R', 'a1'), ('a1', 'a2'), ('a2', 'a3'), ('b2', 'b3'), ('b3', 'R')],
    'low': [('R', 'l0'), ('l0', 'l1')],
    'lose': [('R', 'la1'), ('la1', 'la2'), ('la2', 'la3'), ('la3', 'lb1')],
    'small': [('R', 's1'), ('s1', 's2'), ('s2', 'R')],
    'launch': [('R', 'd1'), ('d2', 'e1')],
}


def keys(who, p):
    """every key drawing of the figure as art arrays, by action: {action: [(id, array, anchor mode)]}, plus extras"""
    idle, _ = scaled(f'{p}-idle-a', REST_H)
    rest = idle[0]
    out = {'_idle': idle}
    a, _ = scaled(f'{p}-big-a', REST_H)
    b, _ = scaled(f'{p}-big-b', a[3].shape[0])
    out['big'] = [('R', rest, 'feet'), ('a1', a[1], 'feet'), ('a2', a[2], 'feet'), ('a3', a[3], 'feet'),
                  ('b1', b[1], 'feet'), ('b2', b[2], 'feet'), ('b3', b[3], 'feet')]
    if p == 'B':
        low, _ = scaled('B-big-low', a[1].shape[0])
        out['low'] = [('R', rest, 'feet'), ('l0', low[0], 'feet'), ('l1', low[1], 'feet'), ('l2', low[2], 'feet')]
    la, _ = scaled(f'{p}-lose-a', REST_H)
    lb, _ = scaled(f'{p}-lose-b', la[3].shape[0])
    out['lose'] = [('R', rest, 'feet'), ('la1', la[1], 'feet'), ('la2', la[2], 'feet'), ('la3', la[3], 'feet'),
                   ('lb1', lb[1], 'feet')]
    sm, _ = scaled(f'{p}-small-a', REST_H)
    out['small'] = [('R', rest, 'feet'), ('s1', sm[1], 'feet'), ('s2', sm[2], 'feet')]
    if p == 'K':
        da, _ = scaled('K-dash-a', REST_H)
        db, sb = scaled('K-dash-b', da[2].shape[0])
        out['_run'] = [pixelize(img, sb) for img, _ in sheet_figs('K-run-a') + sheet_figs('K-run-b')]
        out['launch'] = [('R', rest, 'feet'), ('d1', da[1], 'feet'), ('d2', da[2], 'feet'),
                         ('e1', db[1], 'back'), ('e2', db[2], 'back')]
        out['_rest_back'] = anchor_point(rest, 'back')[0] - art_feet(rest)[0]
    return out


def canvas_of(action):
    return CAR if action == 'launch' else BIG


def pair_name(p, action, i):
    return f'{p}-{action}-{i + 1}'


def mid_drawing(p, action, i, a_arr, b_arr):
    """the delivered in-between (cels/inbetween1/<name>-a.png) as an art array, or None.
    The generator redraws the whole sheet: scale = mean of (game art height / redrawn height) of the two neighbours."""
    src = INB / f'{pair_name(p, action, i)}-a.png'
    if not src.exists():
        return None
    figs = split(key(src), 3)
    (_, ba), (mid, _), (_, bb) = figs
    ra = a_arr.shape[0] / (ba[3] - ba[1])
    rb = b_arr.shape[0] / (bb[3] - bb[1])
    s = (ra + rb) / 2
    flag = '' if abs(ra - rb) / s < 0.04 else '   <-- neighbours disagree: check the sheet'
    print(f'    {src.name}: scale {s:.4f} ({ra:.4f}/{rb:.4f}){flag}')
    return pixelize(mid, s)


def with_inbetweens(p, action, drawings):
    """the play list with the delivered in-betweens; all-or-nothing per action so the hold tables stay valid"""
    pairs = PAIRS.get(action, [])
    by_id = {d[0]: d for d in drawings}
    mids = []
    for i, (ia, ib) in enumerate(pairs):
        mids.append(mid_drawing(p, action, i, by_id[ia][1], by_id[ib][1]))
    if not pairs or any(m is None for m in mids):
        if any(m is not None for m in mids):
            print(f'    {p}-{action}: {sum(m is not None for m in mids)}/{len(pairs)} in-betweens, keys only until all arrive')
        return drawings
    out = list(drawings)
    tail = []
    for (ia, ib), m in zip(pairs, mids):
        mode = by_id[ib][2] if ib != 'R' else by_id[ia][2]
        entry = (f'm_{ia}_{ib}', m, mode)
        if ib == 'R':
            tail.append(entry)
        else:
            out.insert(out.index(by_id[ib]), entry)
    return out + tail


def figure(who, p):
    """who = 'driver' (knight, prefix K) / 'rival' (boss, prefix B)"""
    print(who)
    K = keys(who, p)
    idle = K['_idle']
    rest = idle[0]
    rh = rest.shape[0]
    # idle: rest, in (+1 above the belt), out (-1: the belt row repeated below), blink (eyes from the blink drawing)
    top = np.nonzero((rest[..., 3] > 0).any(1))[0][0]
    belt = top + round(rh * 0.58)
    neck = top + round(rh * 0.33)
    inhale = lift_above(rest, belt, 1)
    exhale = rest.copy()
    exhale[1:belt] = rest[0:belt - 1]
    blink_src = idle[3]
    blink = rest.copy()
    hh = min(neck, blink_src.shape[0])
    # paste the blink drawing's head pixels that differ, aligned on the bottom-centre feet of both
    bfx, bfy = art_feet(blink_src)
    rfx, rfy = art_feet(rest)
    dx, dy = round(rfx - bfx), rfy - bfy
    for y in range(top, hh):
        for x in range(rest.shape[1]):
            sy, sx = y - dy, x - dx
            if 0 <= sy < blink_src.shape[0] and 0 <= sx < blink_src.shape[1]:
                src = blink_src[sy, sx]
                if src[3] and rest[y, x, 3] and abs(int(src[:3].sum()) - int(rest[y, x, :3].sum())) > 150:
                    blink[y, x] = src
    idle_layers = place([rest, inhale, exhale, blink], (112, 160), 152, 1, ['feet'] * 4)
    write_sheet(f'people/{who}_idle.json', idle_layers, 152, 1, anchor_y=0.95)
    Image.fromarray(rest).save(OUT / f'people/{who}.png')

    def sheet(relative, drawings, canvas):
        arrs, modes = [d[1] for d in drawings], [d[2] for d in drawings]
        write_sheet(relative, place(arrs, *canvas[:2], canvas[2], modes, K.get('_rest_back')), canvas[1], canvas[2])
        print('    order:', ' '.join(d[0] for d in drawings))

    # big reaction (the boss appends the low version: its drawings after the high ones, without a second rest)
    big = with_inbetweens(p, 'big', K['big'])
    if p == 'B':
        big += with_inbetweens(p, 'low', K['low'])[1:]
    sheet(f'castbig/{who}_win_big.json', big, BIG)
    sheet(f'castbig/{who}_lose.json', with_inbetweens(p, 'lose', K['lose']), BIG)
    sheet(f'castbig/{who}_small.json', with_inbetweens(p, 'small', K['small']), BIG)
    # watch (12-05 "轉輪啟動時騎士的動作太短、像抽動"): the reels' spin cue goes into a ready pose that holds while
    # the reels run and goes back on the stop. Knight: the dash coil (shield forward, sword up beside the head);
    # boss: the low wind-up (staff pulled in, sneaky grin). Drawings: rest, m, ready, ready breathing in (+1 px).
    src = with_inbetweens(p, 'launch', K['launch']) if p == 'K' else with_inbetweens(p, 'low', K['low'])
    ready_id = 'd1' if p == 'K' else 'l0'
    ids = [d[0] for d in src]
    upto = src[: ids.index(ready_id) + 1]
    ready = upto[-1][1]
    rtop = np.nonzero((ready[..., 3] > 0).any(1))[0][0]
    breath = (ready_id + '+', lift_above(ready, rtop + round((ready.shape[0] - rtop) * 0.55), 1), 'feet')
    sheet(f'castbig/{who}_watch.json', [(i, a, 'feet') for i, a, _ in upto] + [breath], BIG)

    if p == 'K':
        # the reel icon (DASH symbol, pay table, rules) from the same rest drawing, so the launch starts on it
        art.emit(art.fit(Image.fromarray(rest), (56, 56), (42, 54), bottom=55), 'car/car_rest.png')
        launch = with_inbetweens(p, 'launch', K['launch'])
        if len(launch) == len(K['launch']):
            # keys only: 7 drawings for carTimeline [0,1,2,3,2,3,4,5,6]: rest, coil, coiled, coiled +1 px (the
            # tremble), push-off, full lunge, the first run contact (into the drive loop)
            d2 = K['launch'][2][1]
            tremble = ('t', lift_above(d2, round(d2.shape[0] * 0.6), 1), 'feet')
            launch = launch[:3] + [tremble] + launch[3:] + [('r0', K['_run'][0], 'torso')]
        # with the in-betweens: rest, m, coil, coiled, m, push-off, full lunge (the same 7-drawing sequence:
        # the tremble is coil <-> coiled)
        sheet('car/car_launch.json', launch, CAR)
        # the launch has 7 drawings either way: carTimeline picks its holds from this flag
        inb = launch[1][0].startswith('m_')
        (art.APP / 'src/game/celsManifest.ts').write_text(
            '// generated by design/cels/build_cast_cels.py: which cel sheets carry the in-betweens' + chr(10)
            + f'export const CELS_INBETWEEN = {{ launch: {str(inb).lower()} }} as const;' + chr(10), encoding='utf-8')
        write_sheet('car/car_drive.json', place(K['_run'], *CAR[:2], CAR[2], ['torso'] * 6), CAR[1], CAR[2])


if __name__ == '__main__':
    figure('driver', 'K')
    figure('rival', 'B')
