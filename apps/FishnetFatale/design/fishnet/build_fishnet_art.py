"""Fishnet Fatale theme art -> the game's asset files (same names and sizes the game loads; the internal keys and
folder names are the template's: dragonSymbols/, dragonArt/pearl_*).

Source of truth: /Users/stone/stake-engine/new-games/fishnet-fatale/art/2026-12-13-batch1 (symbols/ composited by
tools/build_symbols.py; picks and reasons in 收圖紀錄.md). Replaces design/delft/build_delft_art.py for the files it
writes (that script stays for reference; do not run it here, it would put the Delft art back).

    /Applications/anaconda3/bin/python3 design/fishnet/build_fishnet_art.py [step ...]
    steps: symbols chips flips board logo ui plates bigwin_props (default: all)

Interim until the frame-by-frame acts are drawn (C1b, after Stone approved the stills 12-13):
frames/{h1..h4,s}_f2-f7.webp are copies of the new still tiles (the act's motion plays, the drawing does not change),
so no Delft tulip drawing can show; s_open = s.
"""
import json, sys
from pathlib import Path
import numpy as np
import cv2
from PIL import Image
from scipy import ndimage as ndi

APP = Path(__file__).resolve().parents[2]
B1 = Path('/Users/stone/stake-engine/new-games/fishnet-fatale/art/2026-12-13-batch1')
SPR = APP / 'static/assets/sprites'
SYM, ART = SPR / 'dragonSymbols', SPR / 'dragonArt'
HULLS_PATH = APP / 'design/dragon-symbols-manifest.json'

# chip placement in the 512 sprite: MedusaThrow anchors the sprite at (256, 300) and draws the value on that point;
# DIAL_R (150/512) x 1.32 is its tier rim ring, which then sits just outside the chip's edge.
CHIP_C = (256, 300)
CHIP_R = 190


def hull(im):
    a = np.array(im.getchannel('A')) > 16
    pts = cv2.convexHull(np.argwhere(a)[:, ::-1].astype(np.int32)).reshape(-1, 2)
    return [[float(x), float(y)] for x, y in pts]


def load_json(p):
    return json.loads(p.read_text()) if p.exists() else {}


def save(im, p):
    p.parent.mkdir(parents=True, exist_ok=True)
    if p.suffix == '.webp':
        im.save(p, lossless=True, quality=100, method=6)
    else:
        im.save(p, optimize=True)


def symbols():
    hulls = load_json(HULLS_PATH)
    for n in ('h1', 'h2', 'h3', 'h4', 'l1', 'l2', 'l3', 'l4', 'l5'):
        im = Image.open(B1 / 'symbols' / f'{n}.png').convert('RGBA')
        assert im.size == (512, 462), (n, im.size)
        save(im, SYM / f'{n}.png')
        hulls[n.upper()] = {'hull': hull(im), 'source': f'dragonSymbols/{n}.png'}
        if n.startswith('h'):
            for f in range(2, 8):
                save(im, SYM / 'frames' / f'{n}_f{f}.webp')
    s = Image.open(B1 / 'symbols' / 's.png').convert('RGBA')
    assert s.size == (512, 512), s.size
    box = s.getbbox()
    assert max(box[2] - box[0], box[3] - box[1]) <= 460, box   # Delft 11-26: larger left the cell in the idle lift
    save(s, SYM / 's.png')
    save(s, SYM / 's_open.png')
    for f in range(2, 8):
        save(s, SYM / 'frames' / f's_f{f}.webp')
    hulls['S'] = {'hull': hull(s), 'source': 'dragonSymbols/s.png'}
    HULLS_PATH.write_text(json.dumps(hulls, indent=1) + '\n')
    print('symbols: 9 tiles + s (SCATTER on its ribbon); frames f2-f7 and s_open = the stills until the acts are drawn')


def chip(n):
    """the delivered chip (512, round, centred) moved to CHIP_C at radius CHIP_R"""
    im = Image.open(B1 / 'symbols' / f'{n}.png').convert('RGBA')
    x0, y0, x1, y1 = im.getbbox()
    cx, cy, r = (x0 + x1) / 2, (y0 + y1) / 2, max(x1 - x0, y1 - y0) / 2
    k = CHIP_R / r
    big = im.resize((round(im.width * k), round(im.height * k)), Image.LANCZOS)
    out = Image.new('RGBA', (512, 512))
    out.alpha_composite(big, (round(CHIP_C[0] - cx * k), round(CHIP_C[1] - cy * k)))
    return out


def chips():
    hulls = load_json(HULLS_PATH)
    for n in ('pearl_blank', 'pearl_t1', 'pearl_t2', 'pearl_t3', 'pearl_t4', 'pearl_t5'):
        out = chip(n)
        save(out, ART / f'{n}.png')
        if n == 'pearl_blank':
            hulls['M'] = {'hull': hull(out), 'source': 'dragonArt/pearl_blank.png'}
    HULLS_PATH.write_text(json.dumps(hulls, indent=1) + '\n')
    print(f'chips: blank + 5 tiers, centre {CHIP_C} r {CHIP_R}')


def squash(im, sx):
    """the chip turned edge-on by sx (1 = face on), about its own centre"""
    w = max(2, round(512 * sx))
    out = Image.new('RGBA', (512, 512))
    out.alpha_composite(im.resize((w, 512), Image.LANCZOS), (round(CHIP_C[0] - w * CHIP_C[0] / 512), 0))
    return out


def flips():
    """a landing chip flips to show its tier (the template's bloom: blank -> f2 -> f3 -> tier).
    f2 = the blank chip turned nearly edge-on, f3 = the tier face coming round. Painted chips, only turned."""
    blank = chip('pearl_blank')
    for t in range(1, 6):
        face = chip(f'pearl_t{t}')
        save(squash(blank, 0.22), ART / 'bloom' / f't{t}_f2.png')
        save(squash(face, 0.62), ART / 'bloom' / f't{t}_f3.png')
    print('flips: 5 tiers x f2 (blank edge-on) / f3 (tier face turning in)')


STEPS = {'symbols': symbols, 'chips': chips, 'flips': flips}


# ------------------------------------------------------------------ batch C: board, logo, UI plates, big-win props
# picks and reasons: batch1/收圖紀錄.md. keyed/ = magenta keyed by style-frames/tools/key_and_split.py.
K1 = B1 / 'keyed'
GEO_PATH = APP / 'src/game/artGeometry.json'
PICK_C = {'frame-mg': 'a', 'frame-fg': 'a', 'well-mg-r': 'a', 'well-fg': 'a', 'logo-r': 'a', 'loader-ring': 'a',
          'plates': 'a', 'total-plates': 'a', 'win-cell-frame': 'a', 'win-big': 'a', 'win-super': 'a', 'win-mega': 'a',
          'win-epic': 'a', 'win-max': 'a', 'sunwheel': 'a', 'transition-medallion': 'a', 'modal-frame': 'a'}
NAVY = (27, 37, 70)
FRAME_SHRINK = 0.72
CHROME = (201, 209, 216)


def keyed(item):
    im = Image.open(K1 / f'{item}-{PICK_C[item]}.png').convert('RGBA')
    return im.crop(im.getbbox())


def parts(item, min_px=4000, dilate=3):
    """the separate drawings on one sheet, left to right then top to bottom (rows by their top)"""
    im = keyed(item)
    a = np.asarray(im)[..., 3] > (24 if dilate else 128)
    lab, n = ndi.label(ndi.binary_dilation(a, iterations=dilate) if dilate else a)
    boxes = []
    for i, sl in enumerate(ndi.find_objects(lab), 1):
        if (lab[sl] == i).sum() < min_px:
            continue
        boxes.append((sl[0].start, sl[1].start, sl[0].stop, sl[1].stop))
    boxes.sort(key=lambda b: (round(b[0] / 120), b[1]))
    return [im.crop((b[1], b[0], b[3], b[2])) for b in boxes]


def fit(im, size, margin=0.0):
    im = im.crop(im.getbbox())
    W, H = size
    k = min(W * (1 - 2 * margin) / im.width, H * (1 - 2 * margin) / im.height)
    im = im.resize((max(1, round(im.width * k)), max(1, round(im.height * k))), Image.LANCZOS)
    out = Image.new('RGBA', size); out.alpha_composite(im, ((W - im.width) // 2, (H - im.height) // 2))
    return out


def three_slice(im, size, cap=0.22):
    """stretch the middle of a horizontal plaque, keep both ends as drawn"""
    im = im.crop(im.getbbox())
    W, H = size
    im = im.resize((max(1, round(im.width * H / im.height)), H), Image.LANCZOS)
    c = int(im.width * cap)
    out = Image.new('RGBA', size)
    out.alpha_composite(im.crop((0, 0, c, H)), (0, 0)); out.alpha_composite(im.crop((im.width - c, 0, im.width, H)), (W - c, 0))
    out.alpha_composite(im.crop((c, 0, im.width - c, H)).resize((W - 2 * c, H), Image.LANCZOS), (c, 0))
    return out


def nine_slice(im, size, m):
    """draw a framed panel at `size`, its corners (m px of the source) kept as drawn, edges and middle stretched"""
    im = im.crop(im.getbbox()); w, h = im.size; W, H = size
    out = Image.new('RGBA', size)
    xs, Xs = [0, m, w - m, w], [0, m, W - m, W]
    ys, Ys = [0, m, h - m, h], [0, m, H - m, H]
    for i in range(3):
        for j in range(3):
            piece = im.crop((xs[j], ys[i], xs[j + 1], ys[i + 1])).resize((Xs[j + 1] - Xs[j], Ys[i + 1] - Ys[i]), Image.LANCZOS)
            out.alpha_composite(piece, (Xs[j], Ys[i]))
    return out


def field(im, tol=46):
    """the plate's empty enamel middle the game writes on: the region round the centre in the centre's colour
    (navy, turquoise, coral or champagne; the template measured a white well). (cx, cy, w, h) in the image's px."""
    a = np.asarray(im).astype(np.float32)
    H, W = a.shape[:2]
    c = np.median(a[H // 2 - 6:H // 2 + 7, W // 2 - 6:W // 2 + 7, :3].reshape(-1, 3), 0)
    m = (a[..., 3] > 200) & (np.abs(a[..., :3] - c).max(-1) < tol)
    m = ndi.binary_opening(m, iterations=2)
    lab, n = ndi.label(m)
    reg = lab == lab[H // 2, W // 2]
    ys, xs = np.where(reg)
    x0, x1 = np.percentile(xs, [0.5, 99.5]); y0, y1 = np.percentile(ys, [0.5, 99.5])
    return (x0 + x1) / 2, (y0 + y1) / 2, x1 - x0 + 1, y1 - y0 + 1


def frame_geometry(im):
    a = np.array(im)[..., 3]
    H, W = a.shape
    lab, n = ndi.label(a < 128)
    hole = lab == lab[H // 2, W // 2]
    ys, xs = np.where(hole)
    l, t, r, b = int(xs.min()), int(ys.min()), int(xs.max()) + 1, int(ys.max()) + 1
    return {'width': W, 'height': H, 'hole': {'left': l, 'top': t, 'right': r, 'bottom': b},
            'slice': {'left': l + 8, 'right': W - r + 8, 'top': t + 8, 'bottom': H - b + 8}}


def wells(g, cols=6, rows=5):
    """the 30 painted wells: the regions the bright hairline outlines enclose. Returns per column (left, right) and
    per row (top, bottom) of the wells, averaged over the column / row."""
    H, W = g.shape
    line = ndi.binary_dilation(g > np.percentile(g, 96), iterations=1)
    lab, n = ndi.label(~line)
    cell = W / cols * H / rows
    boxes = []
    for i, sl in enumerate(ndi.find_objects(lab), 1):
        area = (lab[sl] == i).sum()
        h, w = sl[0].stop - sl[0].start, sl[1].stop - sl[1].start
        if 0.35 * cell < area < 1.2 * cell and 0.6 < w / h < 1.6:
            boxes.append((sl[1].start, sl[1].stop, sl[0].start, sl[0].stop))
    assert len(boxes) == cols * rows, len(boxes)
    b = np.array(boxes, dtype=np.float32)
    cx, cy = (b[:, 0] + b[:, 1]) / 2, (b[:, 2] + b[:, 3]) / 2
    ci = np.clip((cx / (W / cols)).astype(int), 0, cols - 1); ri = np.clip((cy / (H / rows)).astype(int), 0, rows - 1)
    assert all((ci == c).sum() == rows for c in range(cols)) and all((ri == r).sum() == cols for r in range(rows)), (ci, ri)
    colLR = [(b[ci == c, 0].mean(), b[ci == c, 1].mean()) for c in range(cols)]
    rowTB = [(b[ri == r, 2].mean(), b[ri == r, 3].mean()) for r in range(rows)]
    return colLR, rowTB


def gaps(spans):
    """cell edges from the wells' spans: the middle of each gap; the outer edges half a gap outside the last wells"""
    inner = [(spans[i - 1][1] + spans[i][0]) / 2 for i in range(1, len(spans))]
    half = np.mean([spans[i][0] - spans[i - 1][1] for i in range(1, len(spans))]) / 2
    return np.array([spans[0][0] - half] + inner + [spans[-1][1] + half], dtype=np.float32)


def regrid(src, size=(1200, 1000)):
    """the game stretches the well picture over the whole 6 x 5 board: the painted wells must sit exactly on the
    cells. The delivered gaps wander by up to 10% of a cell; warp each axis piecewise-linearly so every gap's
    middle lands on its cell edge (the painting is moved, not redrawn). Returns the warped picture, the delivered
    edges and the largest distance (px, at `size`) of a well's centre from its cell's centre afterwards."""
    im = Image.open(src).convert('RGB')
    a = np.asarray(im)
    g = np.asarray(im.convert('L')).astype(np.float32)
    H, W = g.shape
    colLR, rowTB = wells(g)
    gx, gy = gaps(colLR), gaps(rowTB)
    ix, iy = np.linspace(0, W, 7), np.linspace(0, H, 6)
    mx = np.interp(np.arange(W, dtype=np.float32) + 0.5, ix, gx).astype(np.float32) - 0.5
    my = np.interp(np.arange(H, dtype=np.float32) + 0.5, iy, gy).astype(np.float32) - 0.5
    out = cv2.remap(a, np.tile(mx, (H, 1)), np.tile(my[:, None], (1, W)), cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT)
    # checked at the delivered size (the hairlines break up when shrunk), reported in `size` px
    c2, r2 = wells(np.asarray(Image.fromarray(out).convert('L')).astype(np.float32))
    ex = max(abs((l + r) / 2 - (i + 0.5) * W / 6) for i, (l, r) in enumerate(c2)) * size[0] / W
    ey = max(abs((t + b) / 2 - (i + 0.5) * H / 5) for i, (t, b) in enumerate(r2)) * size[1] / H
    res = Image.fromarray(out).resize(size, Image.LANCZOS)
    return res, (list(gx), list(gy)), (float(ex), float(ey))


def board():
    geo = load_json(GEO_PATH)
    for k in ('mg', 'fg'):
        im = keyed(f'frame-{k}')
        # boardFrameScene draws the frame art at 0.5 (FRAME_SCALE, also DragonCastView's frame edge): at the
        # delivered size the sequin band stood ~75 px at 1920 and its discs dwarfed the tiles' own sequins, so the
        # art is shrunk here (band ~84 art px -> ~42 units on screen) and the code stays as it is
        im = im.resize((round(im.width * FRAME_SHRINK), round(im.height * FRAME_SHRINK)), Image.LANCZOS)
        save(im, ART / f'frame_{k}.png')
        geo['frame'][k] = frame_geometry(im)
    GEO_PATH.write_text(json.dumps(geo, indent=1) + '\n')
    for k, item in (('mg', 'well-mg-r'), ('fg', 'well-fg')):
        res, before, err = regrid(B1 / 'delivery' / f'{item}-{PICK_C[item]}.png')
        res.save(ART / f'well_{k}.jpg', quality=90)
        print(f'  well {k}: gaps x {[round(v) for v in before[0]]} y {[round(v) for v in before[1]]} -> even, residual {err[0]:.1f}/{err[1]:.1f} px')
    print('board: frames', {k: geo['frame'][k]['hole'] for k in ('mg', 'fg')}, 'wells 1200x1000')


def logo():
    """the sign (FISHNET / FATALE, as painted) in the template's 1200 x 450 logo canvas (boardFrameScene draws it at
    that aspect on the frame's top edge)"""
    save(fit(keyed('logo-r'), (1200, 450), 0.01), ART / 'logo.png')
    print('logo: logo-r sign in 1200x450')


def ui():
    save(fit(keyed('loader-ring'), (256, 256), 0.02), ART / 'loader.png')
    # plates sheet: (1) the wide notched ticket = the big-win amount plate (ticker.png, Win.svelte / bigWinLayout
    # PLATE 652 x 146; its corner studs kept as drawn), (2) the free-spins counter (plates()), (3) a strip (spare)
    p = parts('plates')
    assert len(p) == 3, [q.size for q in p]
    wide = p[0]
    assert wide.width > 2.5 * max(q.width for q in p[1:]) or wide.width == max(q.width for q in p), [q.size for q in p]
    save(three_slice(wide, (652, 146), 0.16), ART / 'ticker.png')
    save(fit(keyed('win-cell-frame'), (256, 256), 0.0).resize((256, 256), Image.LANCZOS), ART / 'win_frame.png')
    print('ui: loader, ticker (the wide amount ticket), win frame', [q.size for q in p])


def plates():
    geo = load_json(GEO_PATH)
    # TOTAL plaques (MedusaThrow): the field scaled to 150 px tall; the chip of the plate's tier sits in a `window`
    # on the plate's left edge (the show's plates have no socket and are nearly square, 1.4 : 1, so a chip inside
    # would leave the figure under one field-height of room); TOTAL / xN are centred on the field right of the chip. `light`: the field is light (champagne) -> the words are navy, else cream.
    tot = []
    tp = sorted(parts('total-plates', dilate=0), key=lambda q: q.width)   # one row, each grander (wider) than the last
    assert len(tp) == 4, [q.size for q in tp]
    for i, im in enumerate(tp, 1):
        cx, cy, w, h = field(im)
        k = 150 / h
        im = im.resize((round(im.width * k), round(im.height * k)), Image.LANCZOS)
        cx, cy, w, h = field(im)
        # the chip hangs on the plate's left edge like a clasp, half outside: body radius 0.40 of the field height
        # (MedusaThrow draws the chip so its body radius is 1.09 x window.r)
        body = 0.40 * h
        row = np.asarray(im)[round(cy), :, 3] > 128
        edge = int(np.argmax(row))
        win = {'x': round(edge + 0.1 * body, 1), 'y': round(cy, 1), 'r': round(body / 1.09, 1)}
        left = max(cx - w / 2, win['x'] + body + 8)
        right = cx + w / 2
        light = bool(np.asarray(im)[round(cy), round(cx), :3].astype(int).mean() > 170)
        save(im, ART / f'total_{i}.png')
        tot.append({'width': im.width, 'height': im.height,
                    'well': {'x': round((left + right) / 2, 1), 'y': round(cy, 1), 'w': round(right - left, 1), 'h': 150.0},
                    'window': win, 'light': light})
    geo['total'] = tot
    # free-spins counter: 512 x 320 (FreeSpinCounter.svelte), title over count inside the field
    counter = parts('plates')[1]
    out = fit(counter, (512, 320), 0.0)
    cx, cy, w, h = field(out)
    y0 = cy - h / 2
    geo['fsCounter'] = {'title': {'x': round(cx / 512, 4), 'y': round((y0 + 0.30 * h) / 320, 4), 'w': round(0.86 * w / 512, 4), 'h': round(0.24 * h / 320, 4)},
                        'count': {'x': round(cx / 512, 4), 'y': round((y0 + 0.68 * h) / 320, 4), 'w': round(0.86 * w / 512, 4), 'h': round(0.36 * h / 320, 4)}}
    save(out, ART / 'fs_counter.png')
    # free-game in / out panels, 1280 x 692 (FreeSpinAnimation): the show's window frame (modal-frame a) drawn at
    # that size with its corners as painted; the navy field as fractions
    frame = keyed('modal-frame')
    m = int(min(frame.size) * 0.2)
    for key, fn in (('fsIntro', 'fs_intro.png'), ('fsOutro', 'fs_outro.png')):
        out = nine_slice(frame, (1280, 692), m)
        cx, cy, w, h = field(out)
        geo[key] = {'x': round(cx / 1280, 4), 'y': round(cy / 692, 4), 'w': round(w / 1280, 4), 'h': round(h / 692, 4)}
        save(out, ART / fn)
    # big-win title plaques: 1500 wide, text centred in the field
    bn = {}
    for k2, item in (('big', 'win-big'), ('superwin', 'win-super'), ('mega', 'win-mega'), ('epic', 'win-epic'), ('max', 'win-max')):
        im = keyed(item)
        im = im.resize((1500, round(im.height * 1500 / im.width)), Image.LANCZOS)
        cx, cy, w, h = field(im)
        bn[k2] = {'width': 1500, 'height': im.height, 'textY': round((cy - im.height / 2) / im.height, 4),
                  'textHeight': round(h / im.height, 4), 'textWidth': round(w / 1500, 4)}
        save(im, ART / f'banner_{k2}.png')
    geo['banners'] = bn
    GEO_PATH.write_text(json.dumps(geo, indent=1) + '\n')
    print('plates: total', [(t['width'], t['height'], t['light']) for t in tot], 'fsCounter', geo['fsCounter']['count'],
          'fsIntro', geo['fsIntro'], 'banners', {k: (v['height'], v['textY'], v['textWidth']) for k, v in bn.items()})


def bigwin_props():
    """the big-win coin is a show chip (the blank chip, as painted); the turning wheel behind the title is the
    chrome sunburst wheel; the transition portals are the two Googie medallions (turquoise into the free game,
    coral back out) with a round hole cut in the plain middle of the sequin disc and a chrome lip round it"""
    (ART / 'bigwin').mkdir(exist_ok=True)
    save(fit(Image.open(ART / 'pearl_blank.png').convert('RGBA'), (512, 512), 0.01), ART / 'bigwin' / 'coin.png')
    save(fit(keyed('sunwheel'), (896, 896), 0.0), ART / 'bigwin' / 'sunwheel.png')
    geo = load_json(GEO_PATH)
    med = parts('transition-medallion')
    assert len(med) == 2, [q.size for q in med]
    geo['portal'] = {}
    for key, name, im in (('in', 'portal_in', med[0]), ('out', 'portal_out', med[1])):
        k = 1010 / max(im.size)
        im = im.resize((round(im.width * k), round(im.height * k)), Image.LANCZOS)
        can = Image.new('RGBA', (1014, 1024))
        can.alpha_composite(im, (round(507 - im.width / 2), round(512 - im.height / 2)))
        arr = np.asarray(can).astype(np.float32)
        # the sequin disc's radius: walk out from the centre until the colour leaves the disc's own
        c = arr[507 - 4:507 + 5, 503:512, :3].reshape(-1, 3).mean(0)
        far = np.abs(arr[..., :3] - c).max(-1) > 70
        yy, xx = np.mgrid[0:1024, 0:1014]
        d = np.hypot(xx - 507, yy - 512)
        disc = int(np.median([np.argmax(far[512, 507:] [10:]) + 10, np.argmax(far[512, 507::-1][10:]) + 10,
                              np.argmax(far[512:, 507][10:]) + 10, np.argmax(far[512::-1, 507][10:]) + 10]))
        hole = round(disc * 0.74)
        arr[..., 3] *= np.clip((d - hole) / 2, 0, 1)
        lip = (d >= hole) & (d < hole + 12)
        t = np.clip((d - hole) / 12, 0, 1)
        shade = 0.72 + 0.28 * np.cos((np.arctan2(yy - 512, xx - 507) + 2.3))   # brighter towards the upper left key
        for ch in range(3):
            arr[lip, ch] = (CHROME[ch] * shade[lip] * (0.85 + 0.15 * t[lip]))
        arr[lip, 3] = 255
        edge = (d >= hole + 12) & (d < hole + 15)
        arr[edge, :3] = NAVY; arr[edge, 3] = 255
        Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8)).save(ART / f'{name}.png', optimize=True)
        geo['portal'][key] = {'width': 1014, 'height': 1024, 'hole': {'x': 507.0, 'y': 512.0, 'rx': float(hole), 'ry': float(hole)}}
        print(f'  portal {key}: disc r {disc}, hole r {hole}')
    GEO_PATH.write_text(json.dumps(geo, indent=1) + '\n')
    print('bigwin props: coin (blank chip), sunwheel, portals')


STEPS.update({'board': board, 'logo': logo, 'ui': ui, 'plates': plates, 'bigwin_props': bigwin_props})

# --- batch D / D2 / E (12-13): buy-menu cards, loading-screen cards, big-win scenes ---------------------------------
# D came back with an invented showgirl in the bases, the scenes and two buy cards (收圖紀錄 D); those are redone in D2
# (-r items). A missing delivery is skipped, so the step can run as pictures land.
CARD_PICK = {'buy-matinee': 'b', 'buy-lateshow-r': 'a', 'buy-headliner': 'a', 'buy-gala-r': 'b',
             'intro-1-r': 'b', 'intro-2-r': 'b', 'intro-3': 'a'}
CARD_FILE = {'buy-matinee': 'buy_matinee.jpg', 'buy-lateshow-r': 'buy_lateshow.jpg', 'buy-headliner': 'buy_headliner.jpg',
             'buy-gala-r': 'buy_gala.jpg'}
SCENE_PICK = {'big': 'a', 'super': 'a', 'mega': 'a', 'epic': 'a', 'max': 'a'}


def delivered(item, pick):
    p = B1 / 'delivery' / f'{item}-{pick}.png'
    if not p.exists():
        print('  (not delivered yet)', p.name)
        return None
    return Image.open(p).convert('RGB')


def cards():
    """buy-menu cards (full-bleed portrait pictures; ModalBuyBonus shows a band of each as its ticket scene) and the
    three loading-screen feature cards (960x720, FeatureIntro; the game writes nothing on them, geometry.card2 = [] and
    card3.total = null, house-rules E1)"""
    for item, fn in CARD_FILE.items():
        im = delivered(item, CARD_PICK[item])
        if im is not None:
            im.resize((640, 960), Image.LANCZOS).save(ART / fn, quality=90)
    for i, item in enumerate(('intro-1-r', 'intro-2-r', 'intro-3'), 1):   # E2 redos: intro-1 drew a showgirl, intro-2 cherries and a 7
        im = delivered(item, CARD_PICK[item])
        if im is None:
            continue
        # 1536x1024 (3:2) -> 960x720 (4:3): crop the sides evenly (the prompt kept everything inside the middle)
        w = round(im.height * 4 / 3); x0 = (im.width - w) // 2
        im.crop((x0, 0, x0 + w, im.height)).resize((960, 720), Image.LANCZOS).save(ART / f'intro_{i}.jpg', quality=90)
    geo = load_json(GEO_PATH)
    geo['card2'] = []
    geo['card3'] = {**geo.get('card3', {}), 'total': None}
    GEO_PATH.write_text(json.dumps(geo, indent=1) + '\n')
    print('cards: buy_*.jpg, intro_1-3.jpg (whatever has been delivered)')


def scenes():
    """full-screen big-win scenes, one per tier, 1920x1080 (D2 -r items; a 3:2 delivery is cropped to 16:9 around
    the middle)"""
    (ART / 'bigwin').mkdir(exist_ok=True)
    for k, v in SCENE_PICK.items():
        im = delivered(f'scene-{k}-r', v)
        if im is None:
            continue
        h = round(im.width * 9 / 16); y0 = (im.height - h) // 2
        im.crop((0, y0, im.width, y0 + h)).resize((1920, 1080), Image.LANCZOS).save(ART / 'bigwin' / f'scene_{k}.jpg', quality=90)
    print('scenes: bigwin/scene_*.jpg (whatever has been delivered)')


STEPS.update({'cards': cards, 'scenes': scenes})


# --- backgrounds (D2 bases, D object sheets; house-rules C2: the props move as separate layers) ----------------------
BG_PICK = {'mg': ('bg-mg-base-r', 'a'), 'fg': ('bg-fg-base-r', 'b')}   # fg a: letter-like marks in the window signs
# the object sheets' parts, named by where they sit on the sheet (centre x, y of the 1774x887 keyed sheet)
OBJ_MG = {'mg_chandelier': (280, 250), 'mg_star_sign': (700, 230), 'mg_arrow': (1130, 160), 'mg_stars': (1110, 360),
          'mg_beam': (1545, 445), 'mg_footlight': (1095, 665), 'mg_audience': (450, 675)}
OBJ_FG = {'fg_chandelier': (325, 215), 'fg_cocktail': (887, 218), 'fg_star_sign': (1450, 200), 'fg_moon': (270, 663),
          'fg_martini': (776, 658), 'fg_pianist': (1380, 630)}
# not placed: the pianist brings his own piano (the lounge plate already has one), the audience and the footlight
# would sit under the bet bar, the martini has no table left of the cast strip
BG_UNUSED = {'mg_footlight', 'mg_audience', 'fg_martini', 'fg_pianist'}


def object_parts(sheet, names):
    im = Image.open(K1 / sheet).convert('RGBA'); a = np.asarray(im)
    lab, n = ndi.label(ndi.binary_dilation(a[..., 3] > 40, iterations=6))
    out = {}
    for name, (x, y) in names.items():
        k = lab[y, x]
        if k == 0:   # the named point fell between strokes: take the nearest labelled pixel
            d = ndi.distance_transform_edt(lab == 0, return_indices=True)[1]
            k = lab[d[0][y, x], d[1][y, x]]
        ys, xs = np.nonzero(lab == k)
        box = (xs.min(), ys.min(), xs.max() + 1, ys.max() + 1)
        part = np.array(im.crop(box)); part[..., 3] = np.where(lab[box[1]:box[3], box[0]:box[2]] == k, part[..., 3], 0)
        out[name] = Image.fromarray(part)
    return out


def backgrounds():
    """the two plates (1920x1080 jpg, BACKGROUND_SIZE) and the props, one png each in dragonArt/bg/"""
    for key, (item, pick) in BG_PICK.items():
        im = delivered(item, pick)
        if im is None:
            continue
        im.resize((1920, 1080), Image.LANCZOS).save(SPR / 'dragonBackground' / ('bg_base.jpg' if key == 'mg' else 'bg_free.jpg'), quality=90)
    bg = ART / 'bg'
    bg.mkdir(exist_ok=True)
    for old in bg.glob('*.png'):   # Delft's canal/studio props
        old.unlink()
    for sheet, names in (('bg-mg-objects-b.png', OBJ_MG), ('bg-fg-objects-b.png', OBJ_FG)):
        for name, part in object_parts(sheet, names).items():
            if name in BG_UNUSED:
                continue
            if name == 'mg_stars':
                # the row of five neon stars -> one star (the code places five and lights them in a chase)
                # the stars touch at their tips: cut at the thinnest column near each fifth
                cnt = (np.asarray(part)[..., 3] > 40).sum(0)
                w = part.width
                cuts = [0] + [int(round(w * k / 5)) - 25 + int(np.argmin(cnt[int(round(w * k / 5)) - 25:int(round(w * k / 5)) + 25]))
                              for k in (1, 2, 3, 4)] + [w]
                x0, x1 = cuts[2], cuts[3]
                part = part.crop((x0, 0, x1, part.height)); name = 'mg_star'
                part = part.crop(part.getbbox())
            save(part, bg / f'{name}.png')
            print(f'  {name}: {part.size}')
    print('backgrounds: bg_base / bg_free, props in dragonArt/bg/')


STEPS['backgrounds'] = backgrounds


if __name__ == '__main__':
    for name in sys.argv[1:] or list(STEPS):
        STEPS[name]()
