"""Accepted 2026-11-19 review art (art_request_1119/raw) -> game sprites in static/assets/sprites/sumoV9/.

Picks (Claude acceptance 11-19, see art_request_1119/README.md "Claude 收圖紀錄"):
  plates b1-a (MG) b2-a (FG) b9-a (MG portrait) b10-a (FG portrait)
  objects b3-a tassels, b4-b lanterns, b5-a crowd, b6-b nobori, b7-a shide, b8-a sparrows (recoloured to the 3 inks)
  plaques w1-a w2-a w3-a w4-a w5-b; cards c1-a c2-a c3-a c4-a
Every object is keyed off magenta (frame_anim.key), split into its connected pieces in reading order and
trimmed. Plaques and cards keep their full canvas; the blank ivory well (where the game writes the amount)
is measured and written to src/game/sumoV9Layout.json with each sprite's size, body box and rope columns.
Re-runs safely; reads only art_request_1119/raw."""
import json, sys
from pathlib import Path
import numpy as np
from PIL import Image
from scipy import ndimage as ndi
sys.path.insert(0, '/Users/stone/stake-engine/wp/.claude/skills/game-reskin/scripts')
from frame_anim import key

HERE = Path(__file__).resolve().parent
RAW = HERE / 'art_request_1119/raw'
OUT = HERE.parent / 'static/assets/sprites/sumoV9'
OUT.mkdir(parents=True, exist_ok=True)
INK = np.array([40, 40, 40.]); IVORY = np.array([239, 234, 220.]); SALMON = np.array([196, 125, 96.])
layout = {}

def raw(i, v):
    return next(iter(sorted(RAW.glob(f'{i}-*-{v}.png'))))

def save(im, name):
    im.save(OUT / f'{name}.png', optimize=True)
    return im

# ── plates ─────────────────────────────────────────────────────────────────────────────────────
def plate(i, v, size, name):
    im = Image.open(raw(i, v)).convert('RGB')
    W, H = size
    s = max(W / im.size[0], H / im.size[1])
    im = im.resize((round(im.size[0] * s), round(im.size[1] * s)), Image.LANCZOS)
    x0 = (im.size[0] - W) // 2; y0 = (im.size[1] - H) // 2
    save(im.crop((x0, y0, x0 + W, y0 + H)), name)

plate('b1', 'a', (1920, 1080), 'bg_mg')
plate('b2', 'a', (1920, 1080), 'bg_fg')
plate('b9', 'a', (1080, 1920), 'bg_mg_portrait')
plate('b10', 'a', (1080, 1920), 'bg_fg_portrait')

# ── objects ────────────────────────────────────────────────────────────────────────────────────
def pieces(path, n, rows=1, merge=24):
    """The n largest objects on a keyed sheet in reading order (rows top to bottom, then x).
    Small loose bits within `merge` px of an object (rope ends, tassel threads) join it."""
    rgba = key(path)
    vis = rgba[..., 3] > 8
    grown = ndi.binary_dilation(vis, iterations=merge)
    lab, k = ndi.label(grown)
    sizes = ndi.sum(vis, lab, range(1, k + 1))
    keep = [i + 1 for i in np.argsort(sizes)[::-1][:n]]
    objs = []
    for L in keep:
        m = (lab == L) & vis
        ys, xs = np.where(m)
        crop = rgba[ys.min():ys.max() + 1, xs.min():xs.max() + 1].copy()
        crop[~m[ys.min():ys.max() + 1, xs.min():xs.max() + 1]] = 0
        objs.append(((ys.min() + ys.max()) / 2, (xs.min() + xs.max()) / 2, Image.fromarray(crop)))
    if rows > 1:
        objs.sort(key=lambda o: o[0])
        per = n // rows
        out = []
        for r in range(rows):
            out += sorted(objs[r * per:(r + 1) * per], key=lambda o: o[1])
        objs = out
    else:
        objs.sort(key=lambda o: o[1])
    return [o[2] for o in objs]

def fit(im, h=None, w=None):
    s = (h / im.size[1]) if h else (w / im.size[0])
    return im.resize((max(1, round(im.size[0] * s)), max(1, round(im.size[1] * s))), Image.LANCZOS)

def neck(im):
    """Tassel: cut away the rope and knot above it (the plate keeps its own knot). The cut is the
    narrowest row between 25% and 55% of the height (the cord between knot and head)."""
    a = np.array(im)[..., 3] > 40
    H = a.shape[0]
    widths = [(a[y].sum(), y) for y in range(int(H * .25), int(H * .55))]
    y = min(widths)[1]
    return im.crop((0, y, im.size[0], H))

for i, t in enumerate(pieces(raw('b3', 'a'), 2)):
    save(fit(neck(t), h=320), f'tassel_{"mg" if i == 0 else "fg"}')
for i, t in enumerate(pieces(raw('b4', 'b'), 7, merge=4)):
    save(fit(t, h=170), f'lantern_{i + 1}')
for i, t in enumerate(pieces(raw('b5', 'a'), 12, rows=3)):
    save(fit(t, h=190), f'crowd_{i + 1:02d}')
for i, t in enumerate(pieces(raw('b6', 'b'), 2)):
    save(fit(t, h=900), f'nobori_{"salmon" if i == 0 else "ivory"}')
sh = pieces(raw('b7', 'a'), 7, merge=12)
rope = max(sh, key=lambda im: im.size[0]); streamers = [im for im in sh if im is not rope]
save(fit(rope, w=900), 'shide_rope')
for i, t in enumerate(streamers):
    save(fit(t, h=150), f'shide_{i + 1}')

def three_inks(im):
    """Sparrows came brown: map every pixel onto the game's ink -> salmon -> ivory ramp by lightness,
    keeping alpha, so the birds sit in the same three inks as the plate."""
    a = np.array(im).astype(float)
    lum = (a[..., :3] @ [.299, .587, .114]) / 255
    sat = a[..., :3].max(-1) - a[..., :3].min(-1)
    t = np.clip((lum - .18) / .7, 0, 1)[..., None]
    mid = np.clip(1 - np.abs(t - .5) * 2.4, 0, 1) * np.clip(sat[..., None] / 90, 0, 1)
    base = INK * (1 - t) + IVORY * t
    rgb = base * (1 - mid * .55) + SALMON * mid * .55
    a[..., :3] = rgb
    return Image.fromarray(a.round().astype('uint8'))

for i, t in enumerate(pieces(raw('b8', 'a'), 6, rows=2)):
    save(three_inks(fit(t, h=130)), f'sparrow_{i + 1}')

# ── plaques and cards ──────────────────────────────────────────────────────────────────────────
def well(rgba):
    """The blank ivory amount well: the largest light, flat, near-rectangular region."""
    a = rgba.astype(float)
    light = (a[..., :3].min(-1) > 205) & (a[..., 3] > 250) & ((a[..., :3].max(-1) - a[..., :3].min(-1)) < 45)
    flat = ndi.uniform_filter(light.astype(float), 9) > .97
    lab, n = ndi.label(flat)
    best = None
    for L in range(1, n + 1):
        ys, xs = np.where(lab == L)
        area = len(ys); box = (xs.max() - xs.min() + 1) * (ys.max() - ys.min() + 1)
        if area > 2000 and area / box > .85 and (best is None or area > best[0]):
            best = (area, (int(xs.min()), int(ys.min()), int(xs.max()), int(ys.max())))
    return best[1]

def extend_ropes(rgba, add):
    """Cards hang from two ropes that run off the top edge: repeat the top 90 rows of each rope column
    upward so the ropes can run off the top of the SCREEN instead of ending in the air."""
    H, W = rgba.shape[:2]
    out = np.zeros((H + add, W, 4), np.uint8)
    out[add:] = rgba
    top = rgba[:90]
    # only the rope columns: the ones already opaque on the canvas's top rows (the ropes run off the
    # edge; the gable, trophy and splashes stop short of it), widened a little for the rope's outline
    cols = ndi.binary_dilation(rgba[:4, :, 3].max(0) > 40, iterations=6)
    tile = np.zeros_like(top); tile[:, cols] = top[:, cols]
    for y in range(add, 0, -90):
        y0 = max(0, y - 90)
        out[y0:y] = tile[90 - (y - y0):]
    return out

def board(i, v, name, size, ropes=False):
    rgba = key(raw(i, v))
    im = Image.fromarray(rgba).resize(size, Image.LANCZOS)
    rgba = np.array(im)
    wx0, wy0, wx1, wy1 = well(rgba)
    add = 0
    rope_x = []
    if ropes:
        # the two hanging ropes run off the canvas top: record where, and cut one 90 px tile of rope
        # that the game stacks upward so the ropes run off the top of the SCREEN (a taller texture
        # would cost GPU memory for transparent pixels)
        top = rgba[:4, :, 3].max(0) > 40
        lab, n = ndi.label(top)
        for L in range(1, n + 1):
            xs = np.where(lab == L)[0]
            rope_x.append([int(xs.min()), int(xs.max())])
        if rope_x and not (OUT / 'card_rope.png').exists() or name == 'fg_intro':
            x0, x1 = rope_x[0]
            tile = rgba[:90, max(0, x0 - 6):x1 + 7]
            save(Image.fromarray(tile), 'card_rope')
    H, W = rgba.shape[:2]
    ys, xs = np.where(rgba[add:, :, 3] > 40)
    # the board itself starts where a row is mostly opaque (the ropes above it are thin)
    rows = np.where((rgba[:, :, 3] > 40).mean(1) > .5)[0]
    body = (int(xs.min()), int(rows[0]), int(xs.max()), int(ys.max()) + add)
    save(Image.fromarray(rgba), name)
    layout[name] = {'size': [W, H], 'well': [wx0, wy0 + add, wx1, wy1 + add], 'body': list(body), 'ropes': rope_x}
    print(name, layout[name])

for i, v, n in (('w1', 'a', 'win_big'), ('w2', 'a', 'win_super'), ('w3', 'a', 'win_mega'), ('w4', 'a', 'win_epic'), ('w5', 'b', 'win_max')):
    board(i, v, n, (1600, 900))
for i, n in (('c1', 'fg_intro'), ('c2', 'fg_total'), ('c3', 'dosukoi')):
    board(i, 'a', n, (1600, 1023), ropes=True)
tag = key(raw('c4', 'a'))
ys, xs = np.where(tag[..., 3] > 40)
tag = tag[ys.min():ys.max() + 1, xs.min():xs.max() + 1]
tim = fit(Image.fromarray(tag), w=900)
t = np.array(tim)
# the tag's wood grain is too busy for well(): the writing area is the plank itself (the columns
# where the plank is at least 60% of the tag's height, i.e. right of the cord), inset by its border
colh = (t[..., 3] > 40).sum(0)
cols = np.where(colh > .6 * t.shape[0])[0]
rows = np.where((t[:, cols[0]:cols[-1], 3] > 40).mean(1) > .9)[0]
bw = int(.07 * t.shape[0])
wx0, wx1 = int(cols[0]) + bw * 2, int(cols[-1]) - bw
wy0, wy1 = int(rows[0]) + bw, int(rows[-1]) - bw
save(tim, 'win_tag')
layout['win_tag'] = {'size': list(tim.size), 'well': [wx0, wy0, wx1, wy1], 'body': [0, 0, tim.size[0] - 1, tim.size[1] - 1]}
print('win_tag', layout['win_tag'])
def asset_key(n):
    return 'v9' + ''.join(w[:1].upper() + w[1:] for w in n.split('_'))
layout['sizes'] = {asset_key(q.stem): list(Image.open(q).size) for q in sorted(OUT.glob('*.png'))}

json.dump(layout, open(HERE.parent / 'src/game/sumoV9Layout.json', 'w'), indent=1)
print('wrote', sorted(p.name for p in OUT.iterdir()))
