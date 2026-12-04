"""Obsidian Sun final art: cut, register and clean the gen-order-1112 delivery
(new-games/delft-tulips/art/gen-order-1112, picks in picks.json) into the shipped sprites.

Ported from Dragon Tide's design/art1109/build_final_art.py; the runtime file names stay the
same (dragonArt/, dragonSymbols/, dragonBackground/) so no loader path changes. Sources are the
magenta-keyed pieces in gen-order-1112/keyed (amethyst: art/tools/key_magenta_purple.py) plus the
approved style frames (style-frame-1112/picked: H1 mask, L1 tablet, sun stone).

Writes
  static/assets/sprites/dragonSymbols/    h1-h4 (512 x 462, on the shared carved frame), l1-l5, s, s_open
  static/assets/sprites/dragonArt/        gems, frames, logo, loader, bar, plates, panels, banners,
                                          portal rings, buy card, burst sheet, bg/ props
  static/assets/sprites/dragonBackground/ bg_base.jpg, bg_free.jpg
  src/game/artGeometry.json               text wells, windows, holes, slices, prop sizes
  design/dragon-symbols-manifest.json     painted hulls for check_symbol_idle.mjs

  /Applications/anaconda3/bin/python3 design/art1112/build_final_art.py [step ...]
"""
from pathlib import Path
import json, math, sys
import numpy as np
import cv2
from PIL import Image, ImageDraw, ImageFont, ImageEnhance
from scipy import ndimage

APP = Path(__file__).resolve().parents[2]
ORDER = Path('/Users/stone/stake-engine/new-games/delft-tulips/art/gen-order-1112')
STYLE = Path('/Users/stone/stake-engine/new-games/delft-tulips/art/style-frame-1112/picked')
PICKS = json.loads((ORDER / 'picks.json').read_text())
OUT = APP / 'static/assets/sprites/dragonArt'
SYM = APP / 'static/assets/sprites/dragonSymbols'
BGD = APP / 'static/assets/sprites/dragonBackground'
GEO_PATH = APP / 'src/game/artGeometry.json'
MANIFEST = APP / 'design/dragon-symbols-manifest.json'
FONT = str(APP / 'static/fonts/Ultra.ttf')
for folder in (OUT, OUT / 'bg', SYM, BGD):
    folder.mkdir(parents=True, exist_ok=True)
GEO: dict = json.loads(GEO_PATH.read_text())          # keeps card2/card3 until batch 2 lands
SYMBOL_HULLS: dict = json.loads(MANIFEST.read_text()) if MANIFEST.exists() else {}

# palette (ART_BRIEF §0)
OBSIDIAN, CREAM, COCHINEAL, GOLD = (30, 28, 34), (244, 234, 210), (163, 36, 43), (176, 138, 62)


# ---------------------------------------------------------------------------- basics

def keyed(item: str) -> Image.Image:
    return Image.open(ORDER / 'keyed' / f'{item}-{PICKS[item]}.png').convert('RGBA')


def raw(item: str) -> Image.Image:
    return Image.open(ORDER / 'delivery' / f'{item}-{PICKS[item]}.png').convert('RGB')


def clean(im: Image.Image, lo=10, hi=244, min_comp=300, solid=True) -> Image.Image:
    arr = np.array(im)
    a = arr[..., 3].astype(np.int32)
    a[a < lo] = 0
    if solid:
        a[a >= hi] = 255
    if min_comp:
        lab, n = ndimage.label(a > 0, structure=np.ones((3, 3)))
        if n > 1:
            sizes = ndimage.sum(np.ones_like(a), lab, range(1, n + 1))
            a[np.isin(lab, np.where(sizes < min_comp)[0] + 1)] = 0
    arr[..., 3] = a
    arr[a == 0, :3] = 0
    return Image.fromarray(arr)


def resize(im: Image.Image, size) -> Image.Image:
    size = (max(1, round(size[0])), max(1, round(size[1])))
    return im.convert('RGBa').resize(size, Image.LANCZOS).convert('RGBA')


def scaled(im: Image.Image, s: float) -> Image.Image:
    return resize(im, (im.width * s, im.height * s))


def crop_pad(im: Image.Image, pad=2):
    l, t, r, b = im.getbbox()
    box = (max(0, l - pad), max(0, t - pad), min(im.width, r + pad), min(im.height, b + pad))
    return im.crop(box), box


def place(canvas_size, im: Image.Image, x: float, y: float) -> Image.Image:
    canvas = Image.new('RGBA', canvas_size, (0, 0, 0, 0))
    canvas.paste(im, (round(x), round(y)))      # empty canvas: a plain paste keeps the alpha exact
    return canvas


def fit(im: Image.Image, size, align='center', margin=1.0):
    s = min(size[0] / im.width, size[1] / im.height) * margin
    r = scaled(im, s)
    x = (size[0] - r.width) / 2
    y = {'center': (size[1] - r.height) / 2, 'bottom': size[1] - r.height, 'top': 0}[align]
    return place(size, r, x, y), s, (round(x), round(y))


def save(im: Image.Image, path: Path):
    im.save(path, optimize=True)
    return im


def lit(im: Image.Image, k=1.16) -> Image.Image:
    """hover plate: the same painting, warmer and brighter (house rule D4: its own file)"""
    rgb = ImageEnhance.Brightness(im.convert('RGB')).enhance(k)
    r, g, b = rgb.split()
    r = r.point(lambda v: min(255, int(v * 1.04)))
    out = Image.merge('RGB', (r, g, b)).convert('RGBA')
    out.putalpha(im.getchannel('A'))
    return out


def flat_regions(im: Image.Image, minsize=4000, std_max=9, alpha_min=240):
    """large evenly painted areas (the plain wells left for text): [(n, box, colour)]"""
    arr = np.array(im.convert('RGBA')).astype(float)
    lum = arr[..., :3].mean(axis=2)
    mean = ndimage.uniform_filter(lum, 9)
    std = np.sqrt(np.maximum(ndimage.uniform_filter(lum * lum, 9) - mean * mean, 0))
    flat = (std < std_max) & (arr[..., 3] > alpha_min)
    flat = ndimage.binary_opening(flat, iterations=2)
    lab, n = ndimage.label(flat)
    out = []
    for k, sl in enumerate(ndimage.find_objects(lab), 1):
        region = lab[sl] == k
        count = int(region.sum())
        if count < minsize:
            continue
        ys, xs = np.where(region)
        box = (sl[1].start + xs.min(), sl[0].start + ys.min(), sl[1].start + xs.max() + 1, sl[0].start + ys.max() + 1)
        colour = arr[sl][region][:, :3].mean(axis=0).astype(int).tolist()
        out.append((count, box, colour))
    out.sort(key=lambda r: -r[0])
    return out


def well_box(im: Image.Image, frac=0.7):
    """the plain plaque in the middle of a panel: the biggest flat region, or failing that the
    central box that stays inside the painted area"""
    regions = flat_regions(im, minsize=int(im.width * im.height * 0.01))
    if regions:
        return regions[0][1]
    w, h = im.size
    return (int(w * (1 - frac) / 2), int(h * 0.35), int(w * (1 + frac) / 2), int(h * 0.65))


def rect(box, w, h):
    l, t, r, b = box
    return {'x': round((l + r) / 2 / w, 4), 'y': round((t + b) / 2 / h, 4), 'w': round((r - l) / w, 4), 'h': round((b - t) / h, 4)}


def hole_edges(im: Image.Image, thr=128):
    a = np.array(im.getchannel('A'))
    h, w = a.shape
    cy, cx = h // 2, w // 2

    def walk(arr, start, step):
        i = start
        while 0 <= i < len(arr) and arr[i] < thr:
            i += step
        return i
    return walk(a[cy], cx, -1) + 1, walk(a[:, cx], cy, -1) + 1, walk(a[cy], cx, 1), walk(a[:, cx], cy, 1)


def hull(im: Image.Image, offset=(0, 0), scale=1.0):
    a = np.array(im.getchannel('A')) > 16
    pts = cv2.convexHull(np.argwhere(a)[:, ::-1].astype(np.int32)).reshape(-1, 2)
    return [[round(float(x) * scale + offset[0], 1), round(float(y) * scale + offset[1], 1)] for x, y in pts]


def sphere(im: Image.Image):
    """centre and radius of a gem's sphere: circle fitted to the left/right edges of the upper
    half of the opaque shape (the gold mount and its rays sit in the lower half)"""
    a = np.array(im.getchannel('A')) >= 128
    ys = np.where(a.any(axis=1))[0]
    top, bottom = ys.min(), ys.max()
    pts = []
    for y in range(top + 4, top + int((bottom - top) * 0.45)):
        xs = np.where(a[y])[0]
        if len(xs):
            pts += [(xs.min(), y), (xs.max(), y)]
    p = np.array(pts, float)
    A = np.c_[2 * p[:, 0], 2 * p[:, 1], np.ones(len(p))]
    bvec = (p ** 2).sum(1)
    cx, cy, c = np.linalg.lstsq(A, bvec, rcond=None)[0]
    return cx, cy, math.sqrt(c + cx * cx + cy * cy)


# ---------------------------------------------------------------------------- symbols

def symbols():
    # highs: the object painted inside the shared carved frame, 512 x 462 (the cell art of the base)
    frame, _ = crop_pad(clean(keyed('frame-high'), min_comp=400), pad=0)
    l, t, r, b = hole_edges(frame)
    objects = {'h1': Image.open(STYLE / 'h1.png').convert('RGBA'), 'h2': keyed('h2-serpent'),
               'h3': keyed('h3-jaguar'), 'h4': keyed('h4-mirror')}
    side = 452
    fs = side / max(frame.size)
    fr = scaled(frame, fs)
    hole = ((r - l) * fs, (b - t) * fs)
    for name, obj in objects.items():
        obj, _ = crop_pad(clean(obj, min_comp=400), pad=0)
        k = min(hole[0] * 0.86 / obj.width, hole[1] * 0.86 / obj.height)
        o = scaled(obj, k)
        tile = Image.new('RGBA', (512, 462), (0, 0, 0, 0))
        fx, fy = (512 - fr.width) / 2, (462 - fr.height) / 2
        # a dark plate in the frame's hole so the object reads off the board (the frame is open)
        plate = Image.new('RGBA', (512, 462), (0, 0, 0, 0))
        ImageDraw.Draw(plate).rounded_rectangle([fx + l * fs - 2, fy + t * fs - 2, fx + r * fs + 2, fy + b * fs + 2], radius=18, fill=(52, 46, 44, 255))
        tile.alpha_composite(plate)
        tile.alpha_composite(fr, (round(fx), round(fy)))
        tile.alpha_composite(o, (round(256 - o.width / 2), round(fy + (t + b) / 2 * fs - o.height / 2)))
        save(tile, SYM / f'{name}.png')
        SYMBOL_HULLS[name.upper()] = {'hull': hull(tile, offset=(0, (512 - 462) / 2)), 'source': f'dragonSymbols/{name}.png'}
    # lows: the five day-sign tablets, no frame, one size class (house rule: lows quieter)
    lows = {'l1': Image.open(STYLE / 'l1.png').convert('RGBA'), 'l2': keyed('l2-rain'), 'l3': keyed('l3-reed'),
            'l4': keyed('l4-house'), 'l5': keyed('l5-wind')}
    sizes = {'l1': 420, 'l2': 420, 'l3': 440, 'l4': 420, 'l5': 450}
    for name, im in lows.items():
        im, _ = crop_pad(clean(im, min_comp=400))
        s = sizes[name] / max(im.size)
        canvas = place((512, 512), scaled(im, s), 256 - im.width * s / 2, 256 - im.height * s / 2)
        save(canvas, SYM / f'{name}.png')
        SYMBOL_HULLS[name.upper()] = {'hull': hull(canvas), 'source': f'dragonSymbols/{name}.png'}
    scatter()


def ribbon(width: int) -> Image.Image:
    """red SCATTER ribbon (house rule C6): cochineal band, ink edge, cream letters set from the
    title font, folded tails; drawn at 4x and reduced"""
    K = 4
    w, h, tail = width * K, 74 * K, 30 * K
    im = Image.new('RGBA', (w + 2 * tail, h + 16 * K), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    deep = (110, 22, 28, 255)
    for sx, edge in ((tail, -1), (tail + w, 1)):
        pts = [(sx, 14 * K), (sx + edge * tail, 14 * K), (sx + edge * (tail - 14 * K), h / 2 + 14 * K), (sx + edge * tail, h + 14 * K), (sx, h + 14 * K)]
        d.polygon(pts, fill=OBSIDIAN + (255,))
        inner = [(sx, 19 * K), (sx + edge * (tail - 9 * K), 19 * K), (sx + edge * (tail - 21 * K), h / 2 + 14 * K), (sx + edge * (tail - 9 * K), h + 9 * K), (sx, h + 9 * K)]
        d.polygon(inner, fill=deep)
    d.rounded_rectangle([tail - 6 * K, 0, tail + w + 6 * K, h], radius=10 * K, fill=OBSIDIAN + (255,))
    d.rounded_rectangle([tail - 1 * K, 5 * K, tail + w + 1 * K, h - 5 * K], radius=8 * K, fill=COCHINEAL + (255,))
    d.line([(tail + 4 * K, 14 * K), (tail + w - 4 * K, 14 * K)], fill=(196, 74, 66, 255), width=3 * K)
    font = ImageFont.truetype(FONT, 46 * K)
    tw = d.textlength('SCATTER', font=font)
    d.text((tail + w / 2 - tw / 2, h / 2 - 2 * K), 'SCATTER', font=font, fill=CREAM + (255,), anchor='lm',
           stroke_width=3 * K, stroke_fill=OBSIDIAN + (255,))
    return im.resize((im.width // K, im.height // K), Image.LANCZOS)


def scatter():
    shut = clean(Image.open(STYLE / 's.png').convert('RGBA'), min_comp=400)
    opened = clean(keyed('s-open'), min_comp=400)
    l1, t1, r1, b1 = shut.getbbox(); l2, t2, r2, b2 = opened.getbbox()
    box = (min(l1, l2), min(t1, t2), max(r1, r2), max(b1, b2))
    s = 376 / max(box[2] - box[0], box[3] - box[1])
    band = ribbon(262)
    for im, out in ((shut, 's.png'), (opened, 's_open.png')):
        c = scaled(im.crop(box), s)
        canvas = place((512, 512), c, 256 - c.width / 2, 244 - c.height / 2)
        canvas.alpha_composite(band, (256 - band.width // 2, 512 - band.height - 48))
        save(canvas, SYM / out)
        if out == 's.png':
            SYMBOL_HULLS['S'] = {'hull': hull(canvas), 'source': 'dragonSymbols/s.png'}


# ---------------------------------------------------------------------------- gems

def gems():
    for item, out in (('gem-blank', 'pearl_blank'), ('gem-t1-jade', 'pearl_t1'), ('gem-t2-turquoise', 'pearl_t2'),
                      ('gem-t3-amethyst', 'pearl_t3'), ('gem-t5-blackopal', 'pearl_t5')):
        im = clean(keyed(item), min_comp=400)
        cx, cy, r = sphere(im)
        s = 150 / r
        save(place((512, 512), scaled(im, s), 256 - cx * s, 300 - cy * s), OUT / f'{out}.png')
    t4 = clean(Image.open(STYLE / 'gem-t4.png').convert('RGBA'), min_comp=400)
    cx, cy, r = sphere(t4)
    s = 150 / r
    save(place((512, 512), scaled(t4, s), 256 - cx * s, 300 - cy * s), OUT / 'pearl_t4.png')
    GEO['pearlT5Heart'] = 0.62           # the light number sits on the dark middle of the black opal
    SYMBOL_HULLS['M'] = {'hull': hull(Image.open(OUT / 'pearl_blank.png')), 'source': 'dragonArt/pearl_blank.png'}


# ---------------------------------------------------------------------------- frame, logo, loader

def frames():
    GEO['frame'] = {}
    for item, key in (('frame-mg', 'mg'), ('frame-fg', 'fg')):
        im, _ = crop_pad(clean(keyed(item), min_comp=400), pad=2)
        im = scaled(im, 1284 / im.width)
        l, t, r, b = hole_edges(im)
        save(im, OUT / f'frame_{key}.png')
        w, h = im.size
        # nine-slice: corner glyphs stay whole, the fret bars stretch to the 6:5 board
        GEO['frame'][key] = {'width': w, 'height': h, 'hole': {'left': l, 'top': t, 'right': r, 'bottom': b},
                             'slice': {'left': l + 8, 'right': w - r + 8, 'top': t + 8, 'bottom': h - b + 8}}


# 11-18 renamed (house-rules G7: 'Obsidian' = a Stake publisher, 'Sun' = same-theme Stake titles)
WORDMARK = 'PLUMED ALTAR'


def logo():
    em, _ = crop_pad(clean(keyed('logo-emblem'), min_comp=600), pad=2)
    # the plain stone plaque across the middle: where the wordmark is set (never generated)
    plaque = flat_regions(em, minsize=int(em.width * em.height * 0.02))[0][1]
    s = min(1180 / em.width, 330 / em.height)
    e = scaled(em, s)
    canvas = place((1200, 450), e, (1200 - e.width) / 2, 4)
    pl, pt, pr, pb = [v * s for v in plaque]
    ox = (1200 - e.width) / 2
    K = 4
    text = Image.new('RGBA', (1200 * K, 450 * K), (0, 0, 0, 0))
    d = ImageDraw.Draw(text)
    size = int((pb - pt) * 0.78 * K)
    font = ImageFont.truetype(FONT, size)
    while d.textlength(WORDMARK, font=font) > (pr - pl) * 0.92 * K:
        size -= 4
        font = ImageFont.truetype(FONT, size)
    cx, cy = (ox + (pl + pr) / 2) * K, (4 + (pt + pb) / 2) * K
    d.text((cx + 3 * K, cy + 4 * K), WORDMARK, font=font, anchor='mm', fill=(30, 28, 34, 150))
    d.text((cx, cy), WORDMARK, font=font, anchor='mm', fill=OBSIDIAN + (255,), stroke_width=int(size * 0.05), stroke_fill=(214, 170, 82, 255))
    canvas.alpha_composite(text.resize((1200, 450), Image.LANCZOS))
    save(canvas, OUT / 'logo.png')
    ring, _ = crop_pad(clean(keyed('loader-ring'), min_comp=200))
    canvas, _, _ = fit(ring, (256, 256))
    save(canvas, OUT / 'loader.png')


# ---------------------------------------------------------------------------- bet bar, plates

def bar():
    im = clean(keyed('bar-strip'), min_comp=400)
    l, t, r, b = im.getbbox()
    regions = flat_regions(im, minsize=20000, std_max=14)
    panel = next((reg for reg in regions if sum(reg[2]) < 240), None)  # the dark obsidian well
    if panel is None:
        panel = (0, (l + (r - l) // 8, t + (b - t) // 4, r - (r - l) // 8, b - (b - t) // 4), [0, 0, 0])
    pl, pt, pr, pb = panel[1]
    centre = (pt + pb) / 2
    top = t - 2
    bottom = round(centre + (centre - top))
    strip = im.crop((l - 2, top, r + 2, max(bottom, b + 2)))
    strip = scaled(strip, 2048 / strip.width)
    k = 2048 / (r - l + 4)
    save(strip, OUT / 'bar_strip.png')
    GEO['bar'] = {'width': strip.width, 'height': strip.height, 'slice': round((pl - (l - 2)) * k + 60),
                  'panel': rect(((pl - (l - 2)) * k, (pt - top) * k, (pr - (l - 2)) * k, (pb - top) * k), strip.width, strip.height)}
    tick, _ = crop_pad(clean(keyed('ticker'), min_comp=400))
    canvas = resize(tick, (652, 146))          # three-slice in spirit: the plain middle takes the stretch
    save(canvas, OUT / 'ticker.png')


def buttons():
    im, _ = crop_pad(clean(keyed('button'), min_comp=400), pad=0)
    r = scaled(im, 410 / max(im.size))
    plate = place((512, 512), r, 256 - r.width / 2, 256 - r.height / 2)
    save(plate, OUT / 'button.png')
    save(lit(plate), OUT / 'button_lit.png')


def buy_bonus():
    im = clean(keyed('buybonus'), min_comp=400)
    box = im.getbbox()
    canvas, s, _ = fit(im.crop((box[0] - 2, box[1] - 2, box[2] + 2, box[3] + 2)), (640, 640))
    save(canvas, OUT / 'buybonus.png')
    save(lit(canvas), OUT / 'buybonus_lit.png')
    well = well_box(canvas)
    a = np.array(canvas.getchannel('A')) > 128
    pts = cv2.convexHull(np.argwhere(a)[:, ::-1].astype(np.int32))
    poly = cv2.approxPolyDP(pts, 6, True).reshape(-1, 2)
    GEO['buyBonus'] = {'well': rect(well, 640, 640), 'hit': [[round(x / 640, 3), round(y / 640, 3)] for x, y in poly.tolist()]}


def total_plates():
    """TOTAL badge: round window (an enclosed transparent hole) + text well. Tiers 2-4 come in
    batch 2; until then every tier uses the tier-1 plate (the code still steps the glow)."""
    GEO['total'] = []
    src = {i: ORDER / 'keyed' / f'total-{i}-{PICKS.get(f"total-{i}", "a")}.png' for i in range(1, 5)}
    for i in range(1, 5):
        path = src[i] if src[i].exists() else src[1]
        im, _ = crop_pad(clean(Image.open(path).convert('RGBA'), min_comp=400), pad=4)
        a = np.array(im.getchannel('A'))
        holes, n = ndimage.label(a < 40)
        border = set(np.unique(np.r_[holes[0], holes[-1], holes[:, 0], holes[:, -1]]))
        inner = [k for k in range(1, n + 1) if k not in border]
        win = max(inner, key=lambda k: (holes == k).sum())
        ys, xs = np.where(holes == win)
        window = (xs.min(), ys.min(), xs.max() + 1, ys.max() + 1)
        well = max(flat_regions(im, minsize=8000), key=lambda reg: reg[1][2] - reg[1][0])[1]
        s = 150 / (well[3] - well[1])
        out = scaled(im, s)
        save(out, OUT / f'total_{i}.png')
        k = lambda v: round(v * s, 1)
        GEO['total'].append({'width': out.width, 'height': out.height,
                             'well': {'x': k((well[0] + well[2]) / 2), 'y': k((well[1] + well[3]) / 2), 'w': k(well[2] - well[0]), 'h': k(well[3] - well[1])},
                             'window': {'x': k((window[0] + window[2]) / 2), 'y': k((window[1] + window[3]) / 2), 'r': k(min(window[2] - window[0], window[3] - window[1]) / 2)}})


def fs_counter():
    im, _ = crop_pad(clean(keyed('fs-counter'), min_comp=400), pad=2)
    canvas, _, _ = fit(im, (512, 320))
    l, t, r, b = well_box(canvas)
    mid = (t + b) / 2
    GEO['fsCounter'] = {'title': rect((l, t, r, mid), 512, 320), 'count': rect((l, mid, r, b), 512, 320)}
    save(canvas, OUT / 'fs_counter.png')


def fs_panels():
    for item, key, out in (('fs-intro', 'fsIntro', 'fs_intro'), ('fs-outro', 'fsOutro', 'fs_outro')):
        im, _ = crop_pad(clean(keyed(item), min_comp=400), pad=2)
        canvas, _, _ = fit(im, (1280, 692))
        save(canvas, OUT / f'{out}.png')
        GEO[key] = rect(well_box(canvas), 1280, 692)


def banners():
    GEO['banners'] = {}
    for alias, item in (('big', 'banner-big'), ('superwin', 'banner-super'), ('mega', 'banner-mega'),
                        ('epic', 'banner-epic'), ('max', 'banner-max')):
        im, _ = crop_pad(clean(keyed(item), min_comp=500), pad=2)
        out = scaled(im, 1500 / im.width)
        save(out, OUT / f'banner_{alias}.png')
        well = well_box(out)
        GEO['banners'][alias] = {'width': out.width, 'height': out.height,
                                 'textY': round(((well[1] + well[3]) / 2 - out.height / 2) / out.height, 4),
                                 'textHeight': round((well[3] - well[1]) / out.height, 4),
                                 'textWidth': round((well[2] - well[0]) / out.width, 4)}


def portals():
    """the transition ring: the sun stone with its plain centre medallion cut out (the gate the
    code spins open); the gold tone for the way out is a warmer copy"""
    stone = clean(Image.open(STYLE / 's.png').convert('RGBA'), min_comp=400)
    stone, _ = crop_pad(stone, pad=2)
    w, h = stone.size
    a = np.array(stone.getchannel('A')).astype(float)
    # the medallion: the dark disc in the middle (measured: darkest connected blob at the centre)
    arr = np.array(stone).astype(float)
    lum = arr[..., :3].mean(2)
    cy, cx = h / 2, w / 2
    yy, xx = np.mgrid[0:h, 0:w]
    rr = np.hypot(xx - cx, yy - cy)
    radius = 0.0
    for r in range(10, int(min(w, h) / 2)):
        ring = (rr >= r) & (rr < r + 2)
        if lum[ring].mean() > 95:
            radius = r
            break
    radius = max(radius - 4, min(w, h) * 0.18)
    a[rr < radius] = 0
    soft = np.clip((rr - radius) / 3, 0, 1)
    a = a * np.where(rr < radius + 3, soft, 1)
    ring_im = stone.copy(); ring_im.putalpha(Image.fromarray(a.astype(np.uint8)))
    GEO['portal'] = {}
    for key, im in (('in', ring_im), ('out', lit(ring_im, 1.22))):
        s = 1024 / max(im.size)
        out = scaled(im, s)
        save(out, OUT / f'portal_{key}.png')
        GEO['portal'][key] = {'width': out.width, 'height': out.height,
                              'hole': {'x': round(out.width / 2, 1), 'y': round(out.height / 2, 1), 'rx': round(radius * s, 1), 'ry': round(radius * s, 1)}}


def buy_cards():
    for item, out in (('buy-super', 'buy_super'), ('buy-fg', 'buy_fg')):
        canvas, _, _ = fit(raw(item).convert('RGBA'), (480, 600), align='bottom')
        save(canvas, OUT / f'{out}.png')


def cards():
    """loading cards (no text on the art; titles and numbers are set by FeatureIntro.svelte).
    Positions measured on the delivered 1448 x 1086 paintings."""
    for i in (1, 2, 3):
        raw(f'card-{i}').resize((960, 720), Image.LANCZOS).save(OUT / f'intro_{i}.jpg', quality=90)
    W, H = 1448, 1086
    # card 2: the two gems falling from the priest's staff (red jasper, turquoise)
    GEO['card2'] = [{'x': round(x / W, 4), 'y': round(y / H, 4), 'r': round(60 / W, 4), 'value': v}
                    for (x, y), v in (((273, 573), 500), ((343, 689), 25))]
    # card 3: the gems flying into the round TOTAL badge
    GEO['card3'] = {'small': [], 'total': {'x': round(1200 / W, 4), 'y': round(694 / H, 4), 'r': round(210 / W, 4)}}


# ---------------------------------------------------------------------------- tumble burst (from the shard sheet)

BURST_FRAMES, BURST_SIZE, BURST_SPAN = 12, 320, 2.2   # 12 frames of 320 px, each frame 2.2 cells wide


def obsidian_glass(p: Image.Image) -> Image.Image:
    """a painted stone chip turned into black volcanic glass: dark body, the paint strokes kept as a cool sheen"""
    arr = np.array(p).astype(float)
    lum = arr[..., :3].mean(2) / 255
    dark, sheen = np.array([22, 20, 30]), np.array([150, 160, 190])
    k = np.clip((lum - 0.55) / 0.45, 0, 1) ** 1.6
    arr[..., :3] = dark + (sheen - dark) * k[..., None]
    return Image.fromarray(arr.clip(0, 255).astype(np.uint8))


def burst():
    """Stone 11-17: 「這款消除效果好像沒有龍潮那麼厲害」. The first sheet had the chips the size of a third
    of the cell drifting 0.3-0.6 cell from a clump, beige on the pale board: a pile fading in place,
    where Dragon Tide's splash shoots up past the cell. Now: a flash and a shock ring at the cell centre,
    the chips (sand, turquoise, three turned to black obsidian glass, gold flakes) start packed in the
    centre, pop to size and fly out 0.75-1.05 cell with spin and gravity, a sand puff swells behind
    them, each chip carries a soft shadow so it reads on the pale board. 12 frames, each 2.2 cells wide
    (GoldBurst draws it centred on the cell). One fixed seed, so rebuilds are identical."""
    from PIL import ImageFilter
    sheet = clean(keyed('burst-shards'), lo=8, min_comp=40, solid=False)
    a = np.array(sheet.getchannel('A')) > 24
    lab, n = ndimage.label(a)
    pieces = []
    for sl in ndimage.find_objects(lab):
        pieces.append(sheet.crop((sl[1].start - 2, sl[0].start - 2, sl[1].stop + 2, sl[0].stop + 2)))
    pieces.sort(key=lambda p: -p.width * p.height)
    rocks, flakes = pieces[:12], pieces[12:]
    cell = BURST_SIZE / BURST_SPAN
    c = BURST_SIZE / 2
    rng = np.random.default_rng(1117)
    chips = []
    order = rng.permutation(len(rocks) + len(flakes))      # colours mixed round the circle
    for i, p in enumerate(rocks + flakes):
        rock = i < len(rocks)
        if rock and i in (1, 6, 9):
            p = obsidian_glass(p)
        size = cell * (rng.uniform(0.22, 0.30) if rock else rng.uniform(0.18, 0.24))
        k = size / max(p.size)
        ang = (order[i] * 2.39996 + rng.uniform(-0.25, 0.25)) % (2 * math.pi)   # golden angle: spread all round
        dist = cell * rng.uniform(0.45, 1.05) * (1 if rock else 1.15)          # near and far, not a wreath
        start = (rng.uniform(-0.12, 0.12) * cell, rng.uniform(-0.12, 0.12) * cell)
        chips.append((p, k, ang, dist, start, rng.uniform(140, 420) * rng.choice([-1, 1]), rock))
    puffs = [((rng.uniform(-0.25, 0.25) * cell, rng.uniform(-0.15, 0.2) * cell), rng.uniform(0.28, 0.4) * cell) for _ in range(5)]
    out = Image.new('RGBA', (BURST_SIZE * BURST_FRAMES, BURST_SIZE), (0, 0, 0, 0))
    yy, xx = np.mgrid[0:BURST_SIZE, 0:BURST_SIZE].astype(np.float32)
    rr = np.hypot(xx - c, yy - c)
    for f in range(BURST_FRAMES):
        t = (f + 0.6) / BURST_FRAMES
        frame = Image.new('RGBA', (BURST_SIZE, BURST_SIZE), (0, 0, 0, 0))
        # sand puff behind everything: swells, rises a little and thins out
        dust = Image.new('RGBA', (BURST_SIZE, BURST_SIZE), (0, 0, 0, 0))
        d = ImageDraw.Draw(dust)
        for (px, py), r in puffs:
            grow = r * (0.6 + 0.9 * (1 - (1 - t) ** 2))
            alpha = int(150 * max(0.0, 1 - t) ** 1.3)
            cx, cy = c + px * (1 + t), c + py - 0.25 * cell * t
            d.ellipse([cx - grow, cy - grow, cx + grow, cy + grow], fill=(214, 190, 150, alpha))
        frame.alpha_composite(dust.filter(ImageFilter.GaussianBlur(cell * 0.12)))
        # flash: warm white core into gold, gone by a third of the way
        if t < 0.4:
            fk = t / 0.4
            radius = cell * (0.35 + 0.55 * fk)
            glow = np.clip(1 - rr / radius, 0, 1) ** 1.5 * (1 - fk) ** 1.2
            rgb = np.array([255, 246, 216]) * (glow[..., None] > 0.5) + np.array([242, 199, 92]) * (glow[..., None] <= 0.5)
            layer = np.dstack([rgb, glow * 255]).astype(np.uint8)
            frame.alpha_composite(Image.fromarray(layer))
        # shock ring
        if t < 0.55:
            rk = t / 0.55
            ring_r = cell * (0.3 + 0.75 * (1 - (1 - rk) ** 2))
            width = 7 * (1 - rk) + 1
            ring = np.clip(1 - np.abs(rr - ring_r) / width, 0, 1) * (1 - rk) * 0.9
            frame.alpha_composite(Image.fromarray(np.dstack([np.full_like(ring, 255), np.full_like(ring, 222), np.full_like(ring, 140), ring * 255]).astype(np.uint8)))
        # chips
        fade = 1 - max(0.0, (t - 0.6) / 0.4)
        pop = min(1.0, 0.55 + t / 0.12 * 0.45)
        shadows = Image.new('RGBA', (BURST_SIZE, BURST_SIZE), (0, 0, 0, 0))
        bodies = Image.new('RGBA', (BURST_SIZE, BURST_SIZE), (0, 0, 0, 0))
        for p, k, ang, dist, (sx, sy), spin, rock in chips:
            travel = 1 - (1 - t) ** 2.2
            x = c + sx + math.cos(ang) * dist * travel
            y = c + sy + math.sin(ang) * dist * travel - 0.25 * cell * travel + 0.55 * cell * t * t
            q = scaled(p, k * pop * (1 - 0.15 * t)).rotate(spin * t, expand=True, resample=Image.BICUBIC)
            q.putalpha(q.getchannel('A').point(lambda v: int(v * fade)))
            px, py = round(x - q.width / 2), round(y - q.height / 2)
            sh = Image.new('RGBA', q.size, (20, 12, 8, 0))
            sh.putalpha(q.getchannel('A').point(lambda v: int(v * 0.45)))
            shadows.alpha_composite(sh, (px + 2, py + 4))
            bodies.alpha_composite(q, (px, py))
        frame.alpha_composite(shadows.filter(ImageFilter.GaussianBlur(2.2)))
        frame.alpha_composite(bodies)
        out.alpha_composite(frame, (f * BURST_SIZE, 0))
    save(out, OUT / 'burst_sheet.png')
    GEO['burst'] = {'frames': BURST_FRAMES, 'size': BURST_SIZE, 'span': BURST_SPAN}


# ---------------------------------------------------------------------------- backdrops and their moving objects

def warm_white(im: Image.Image) -> Image.Image:
    """clouds keyed off magenta keep a pink cast: map them onto a warm cream ramp by luminance"""
    arr = np.array(im).astype(float)
    lum = arr[..., :3].mean(2) / 255
    lo, hi = np.array([168, 160, 170]), np.array([255, 246, 228])
    rgb = lo + (hi - lo) * np.clip((lum - 0.45) / 0.55, 0, 1)[..., None]
    arr[..., :3] = rgb
    return Image.fromarray(arr.astype(np.uint8))


def flame(item: str, rim_y: int) -> Image.Image:
    """the flame alone: the painted bowl under it is cut at the rim and the last 40 px fade out,
    so it stands in the backdrop's own empty brazier"""
    im = clean(keyed(item), min_comp=200).crop((0, 0, 1024, rim_y))
    a = np.array(im.getchannel('A')).astype(float)
    fade = np.clip((rim_y - np.arange(rim_y)) / 40, 0, 1)[:, None]
    im.putalpha(Image.fromarray((a * fade).astype(np.uint8)))
    im, _ = crop_pad(im, pad=2)
    return im



def heal_floor_seam(im: Image.Image, seam=1405, top=588, reach=260) -> Image.Image:
    """the delivered plaza has a brighter floor plane pasted from x 1405 down (a straight vertical
    edge behind the cast): lift the floor on the left of it towards the plane's brightness over
    `reach` px, row by row, so the light area behind the cast stays (house rule B7) and the edge goes"""
    a = np.array(im).astype(float)
    left = a[:, seam - 60:seam - 4].mean(1)                     # per-row colour just left of the edge
    right = a[:, seam + 4:seam + 60].mean(1)
    gain = right / np.maximum(left, 1)
    gain = ndimage.uniform_filter1d(gain, 41, axis=0)
    x = np.arange(a.shape[1])
    ramp = np.clip((x - (seam - reach)) / reach, 0, 1)
    ramp = ramp * ramp * (3 - 2 * ramp)
    ramp[x >= seam] = 0
    rows = np.clip((np.arange(a.shape[0]) - top) / 30, 0, 1)
    g = 1 + (gain[:, None, :] - 1) * ramp[None, :, None] * rows[:, None, None]
    out = np.clip(a * g, 0, 255).astype(np.uint8)
    mask = np.zeros(out.shape[:2], np.uint8)
    mask[top:, seam - 3:seam + 3] = 255                        # the hairline left on the cut itself
    return Image.fromarray(cv2.inpaint(out, mask, 5, cv2.INPAINT_TELEA))

def to169(im: Image.Image, keep='right') -> Image.Image:
    w = round(im.height * 16 / 9)
    x0 = {'right': im.width - w, 'left': 0, 'center': (im.width - w) // 2}[keep]
    return im.crop((x0, 0, x0 + w, im.height)).resize((1920, 1080), Image.LANCZOS)


def backdrops():
    base = heal_floor_seam(to169(raw('bg-mg-base'), 'right'))
    base.save(BGD / 'bg_base.jpg', quality=90)
    hall = to169(raw('bg-fg-base'), 'center').convert('RGBA')
    wheel, _ = crop_pad(clean(keyed('fg-sunwheel'), min_comp=400))
    wheel = scaled(wheel, 412 / max(wheel.size))
    hall.alpha_composite(wheel, (round(940 - wheel.width / 2), round(393 - wheel.height / 2)))   # static, in the wall recess
    hall.convert('RGB').save(BGD / 'bg_free.jpg', quality=90)
    GEO['props'] = {}

    def prop(img, name, key):
        save(img, OUT / f'bg/{name}.png')
        GEO['props'][key] = [img.width, img.height]
    for i in (1, 2):
        # the keyer leaves a faint haze over the whole strip: drop it (alpha < 48), then fade both
        # ends over 22% of the width so the band never shows a cut edge where the code crops it
        im, _ = crop_pad(warm_white(clean(keyed(f'mg-cloud-{i}'), lo=48, min_comp=400, solid=False)), pad=2)
        a = np.array(im.getchannel('A')).astype(float)
        x = np.arange(im.width) / im.width
        ramp = np.clip(np.minimum(x, 1 - x) / 0.22, 0, 1)
        im.putalpha(Image.fromarray((a * (ramp * ramp * (3 - 2 * ramp))[None, :]).astype(np.uint8)))
        prop(scaled(im, 1920 / im.width), f'mg_cloud_{i}', f'mgCloud{i}')
    for i in (1, 2):
        im, _ = crop_pad(clean(keyed(f'mg-banner-{i}'), min_comp=300), pad=2)
        prop(scaled(im, 360 / im.height), f'mg_banner_{i}', f'mgBanner{i}')
    prop(scaled(flame('mg-flame', 945), 150 / 945), 'mg_flame', 'mgFlame')
    for pose in ('up', 'down'):
        im, _ = crop_pad(clean(keyed(f'mg-bird-{pose}'), min_comp=300), pad=2)
        prop(scaled(im, 150 / im.width), f'mg_bird_{pose}', f'mgBird{pose.title()}')
    for i in (1, 2, 3):
        im, _ = crop_pad(clean(keyed(f'fg-garland-{i}'), min_comp=300), pad=2)
        prop(scaled(im, 300 / im.height), f'fg_garland_{i}', f'fgGarland{i}')
    prop(scaled(flame('fg-torch-flame', 980), 120 / 980), 'fg_torch_flame', 'fgTorchFlame')
    im, _ = crop_pad(clean(keyed('fg-lightpatch'), lo=4, min_comp=200, solid=False), pad=2)
    prop(scaled(im, 420 / im.width), 'fg_lightpatch', 'fgLightPatch')


def compress():
    saved = 0
    for path in sorted(list(OUT.rglob('*.png')) + list(SYM.glob('*.png'))):
        if path.stat().st_size < 120_000 or path.name.startswith('h') or path.name.startswith('pearl'):
            continue
        src = Image.open(path).convert('RGBA')
        q = src.quantize(colors=256, method=Image.Quantize.FASTOCTREE, dither=Image.Dither.FLOYDSTEINBERG)
        back = np.array(q.convert('RGBA')).astype(int); orig = np.array(src).astype(int)
        solid, edge = orig[..., 3] > 200, (orig[..., 3] > 0) & (orig[..., 3] <= 200)
        colour = np.abs(back[..., :3] - orig[..., :3])[solid].mean() if solid.any() else 0
        soft = np.abs(back[..., 3] - orig[..., 3])[edge].mean() if edge.any() else 0
        if colour >= 4 or soft >= 8:
            print(f'  kept full colour: {path.name} (error {colour:.1f} / {soft:.1f})')
            continue
        before = path.stat().st_size
        q.save(path, optimize=True)
        saved += before - path.stat().st_size
    print(f'  palette PNGs: {saved / 1e6:.1f} MB saved')


def main():
    only = set(sys.argv[1:])
    steps = [symbols, gems, frames, logo, bar, buttons, buy_bonus, total_plates, fs_counter,
             fs_panels, banners, portals, buy_cards, cards, burst, backdrops, compress]
    for step in steps:
        if only and step.__name__ not in only:
            continue
        print('-', step.__name__)
        step()
    GEO_PATH.write_text(json.dumps(GEO, indent=1) + '\n')
    MANIFEST.write_text(json.dumps(SYMBOL_HULLS, indent=1) + '\n')
    print('final art written')


if __name__ == '__main__':
    main()
