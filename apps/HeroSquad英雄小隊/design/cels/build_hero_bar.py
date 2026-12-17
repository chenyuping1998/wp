"""Hero Squad batch 4 UI (2026-12-11, second delivery): the bet bar kit, the bar / menu icons and the hero pick
card frame -> game art.

Source: E:/stake/proposals/HeroSquad英雄小隊/cels/batch4/{ui-bar-a, ui-icons-a, ui-icons-light-a, ui-pick-card-a}.png
(HEROSQUAD_獎圖場景介面生圖單 §5). Every part is snapped to the Hero Squad palette at ART (art px per source px)
and written EMIT times larger with whole-pixel blocks, like build_hero_ui.py.

  bar        the long plate: the two hanging pennants are cut out (the bar's controls sit over both ends) and
             the centre clip is painted over with the rail, so the leather field nine-slices cleanly
  spin       round plate, normal (teal) and lit (orange)
  disc       small round button, normal and lit
  buy        the buy plate made square (MummyBar's buy tile is 174x172): its plain middle rows repeated
  tag        the small hanging tag (line wins, board total)
  icons      19 plaques, dark wood (bar) and light oak (menu panel, rules page), in the sheet's order
  card       the pick card frame without its three gems (a CSS border-image stretches the edges), the lit
             edge, and the gems on their own (HeroPickCards centres them on the top edge)

    python design/cels/build_hero_bar.py
"""
import json
from pathlib import Path

import numpy as np
from PIL import Image

import build_hero_cels as B

SRC = Path('E:/stake/proposals/HeroSquad英雄小隊/cels/batch4')
B.PAL = np.array([[int(h[i:i + 2], 16) for i in (1, 3, 5)] for h in B.PALETTE + [h for g in B.PALETTE_EXTRA.values() for h in g]], np.int32)
ART = 0.25
EMIT = 4
CARD_ART = 0.1       # the card frame's source draws ~10 px per pixel
ICONS = ['autoSpin', 'decrease', 'increase', 'fullscreen', 'history', 'home', 'info', 'menu', 'menuExit', 'payTable',
         'replay', 'settings', 'soundOn', 'soundOff', 'turbo', 'turbo2', 'crest', 'portal', 'dragon']
SIZES = {}


def parts(code, min_px=2000):
    """the sheet's parts in reading order (rows by their top, then left to right)"""
    bl = B.blobs(B.key(SRC / f'{code}.png'), min_px)
    rows = sorted(bl, key=lambda t: t[1][1])
    out, row, top = [], [], None
    for c, b in rows:
        if top is not None and b[1] - top > 60:
            out += sorted(row, key=lambda t: t[1][0])
            row = []
        if not row:
            top = b[1]
        row.append((c, b))
    return out + sorted(row, key=lambda t: t[1][0])


def write(a, rel, k=EMIT):
    im = Image.fromarray(a)
    im = im.resize((im.width * k, im.height * k), Image.NEAREST)
    B.emit(im, f'ui/{rel}.png')
    SIZES[rel] = [im.width, im.height]
    return im


def pad(a, side):
    out = np.zeros((side, side, 4), np.uint8)
    y, x = (side - a.shape[0]) // 2, (side - a.shape[1]) // 2
    out[y:y + a.shape[0], x:x + a.shape[1]] = a
    return out


def cut_cols(a, keep):
    """keep the listed column spans, in order"""
    return np.concatenate([a[:, x0:x1] for x0, x1 in keep], axis=1)


def fill_cols(a, x0, x1, src_x):
    a = a.copy()
    a[:, x0:x1] = a[:, src_x:src_x + 1]
    return a


def grow_rows(a, height):
    h = a.shape[0]
    if height <= h:
        return a
    # the plainest middle row (fewest colours inside its rim), so no speck turns into a stripe
    rows = range(h // 3, 2 * h // 3)
    y = min(rows, key=lambda r: len({tuple(px) for px in a[r, 4:-4]}))
    return np.concatenate([a[:y], np.repeat(a[y:y + 1], height - h, axis=0), a[y:]], axis=0)


def bar():
    p = parts('ui-bar-a')
    bar_, amount, tag, spin, spin_lit, disc, buy, disc_lit, buy_lit = [c for c, _ in p]
    a = B.pixelize(bar_, ART)                                  # 424 x 62 art px
    w = a.shape[1]
    # the pennants hang over the wood at 37–82 and 342–388; the centre clip sits on the rail at 200–224
    a = fill_cols(a, 199, 224, 190)
    a = cut_cols(a, [(0, 35), (85, 339), (389, w)])
    write(a, 'bar_plate')
    SIZES['bar_plate_slice'] = [44 * EMIT, 20 * EMIT]          # end caps (wood + the leather's brass edge), top / bottom rim
    # the round plates on square canvases, normal and lit the same size (MummyBar draws both at one width)
    for names, cs in ((('spin_plate', 'spin_plate_lit'), (spin, spin_lit)), (('button_disc', 'button_disc_lit'), (disc, disc_lit))):
        arts = [B.pixelize(c, ART) for c in cs]
        side = max(max(a.shape[:2]) for a in arts)
        for name, a in zip(names, arts):
            write(pad(a, side), name)
    for name, c in (('buy_plate', buy), ('buy_plate_lit', buy_lit)):
        b = B.pixelize(c, ART)
        write(grow_rows(b, b.shape[1]), name)
    write(B.pixelize(tag, ART), 'tag_plate')
    write(B.pixelize(amount, ART), 'amount_plate')


def icons():
    for code, suffix in (('ui-icons-a', ''), ('ui-icons-light-a', '_light')):
        p = parts(code)
        assert len(p) == len(ICONS), (code, len(p))
        side = max(max(B.pixelize(c, ART).shape[:2]) for c, _ in p)
        for name, (c, _) in zip(ICONS, p):
            a = B.pixelize(c, ART)
            canvas = np.zeros((side, side, 4), np.uint8)
            y, x = (side - a.shape[0]) // 2, (side - a.shape[1]) // 2
            canvas[y:y + a.shape[0], x:x + a.shape[1]] = a
            write(canvas, f'icons/{name}{suffix}')


def card():
    (frame, _), (lit, _) = parts('ui-pick-card-a')
    for name, c in (('frame_card', frame), ('frame_card_lit', lit)):
        a = B.pixelize(c, CARD_ART)
        h, w = a.shape[:2]
        # the gems sit in the top edge's middle: lift them off (rows 0–gem_h) and run the plain rail under them
        g0, g1 = 22, 58               # the gem cluster's columns (80 x 79 art px frame)
        gem = a[:, g0:g1].copy()
        rail = a[:, 19:20]
        a[:, g0:g1] = np.repeat(rail, g1 - g0, axis=1)
        if name == 'frame_card':
            rows = np.nonzero(gem[..., 3].any(axis=1))[0]
            gh = int(rows.max()) + 1
            g = gem[:gh].copy()
            # keep only what is not the frame's rail
            g[(gem[:gh] == np.repeat(rail[:gh], gem.shape[1], axis=1)).all(axis=2)] = 0
            write(g[:12], 'card_gems')
        write(a, name)
    SIZES['card_slice'] = 12 * EMIT


# ── 12-11 replacements for the last Loot Knight pieces on screen ────────────────────────────────────────────────
def lighten(a, k=1.22, add=14):
    """every colour to the palette colour nearest a brighter copy (the lit / top-tier states)"""
    out = a.copy()
    m = a[..., 3] > 0
    rgb = np.clip(a[..., :3].astype(np.float32) * k + add, 0, 255).astype(np.uint8)
    out[..., :3] = np.where(m[..., None], B.PAL[B.snap(rgb)].astype(np.uint8), 0)
    return out


def shrink(a, w, h, edge):
    """a smaller copy of a framed plate: keep `edge` px on every side, drop the middle"""
    H, W = a.shape[:2]
    a = cut_cols(a, [(0, edge), (W - (w - edge), W)]) if W > w else a
    rows = np.concatenate([a[:edge], a[H - (h - edge):]], axis=0) if H > h else a
    return rows


def grow_cols(a, width):
    w = a.shape[1]
    if width <= w:
        return a
    cols = range(w // 3, 2 * w // 3)
    x = min(cols, key=lambda c: len({tuple(px) for px in a[4:-4, c]}))
    return np.concatenate([a[:, :x], np.repeat(a[:, x:x + 1], width - w, axis=1), a[:, x:]], axis=1)


# the bar's own rail, read off its leather field (top rail lit, bottom rail in shade): outline, ivory highlight,
# brass, dark brass, a wine-dark band, then the stitching
TOP_RAIL = ['#0d1238', '#0f1626', '#e0d2bc', '#e0b04c', '#e0b04c', '#b8852e', '#b8852e', '#8a5a1c', '#1f1214',
            '#3d1030', '#3d1030', '#3d1030', '#3d1030']
BOTTOM_RAIL = ['#0d1238', '#0f1626', '#3e2620', '#3e2620', '#9a5e3a', '#e0b04c', '#e0b04c', '#f2c25a', '#1f1214',
               '#3d1030', '#3d1030', '#3d1030', '#3d1030']
STITCH = '#c98a2c'
LEATHER = '#6e1d45'


def rgb(h):
    return [int(h[i:i + 2], 16) for i in (1, 3, 5)]


def framed(w, h, fill=LEATHER, stitch=True, rail=1):
    """a plate framed in the bar's brass rail on all four sides (left like the top, right like the bottom),
    the field filled flat, a dashed stitch inside the rail; `rail` < 1 keeps only that share of the rail"""
    top = TOP_RAIL[:max(4, round(len(TOP_RAIL) * rail))]
    bot = BOTTOM_RAIL[:len(top)]
    a = np.zeros((h, w, 4), np.uint8)
    a[..., :3] = rgb(fill)
    a[..., 3] = 255
    ys, xs = np.mgrid[0:h, 0:w]
    d = np.stack([ys, xs, h - 1 - ys, w - 1 - xs])
    m = d.min(0)
    side = d.argmin(0)
    for i in range(len(top)):
        lit = (m == i) & ((side == 0) | (side == 1))
        dark = (m == i) & ((side == 2) | (side == 3))
        a[lit, :3] = rgb(top[i])
        a[dark, :3] = rgb(bot[i])
    if stitch:
        k = len(top)
        ring = (m == k) & (((xs + ys) // 3) % 2 == 0)
        a[ring, :3] = rgb(STITCH)
    for cy, cx in ((0, 0), (0, w - 1), (h - 1, 0), (h - 1, w - 1)):
        a[abs(ys - cy) + abs(xs - cx) < 2, 3] = 0
    return a


def extras():
    p = parts('ui-bar-a')
    buy, buy_lit = p[6][0], p[8][0]
    # the dark panel (amounts, the loading plate, message cards): wine leather in the bar's brass rail
    write(framed(264, 121), 'panel', 5)                               # 1320 x 605
    SIZES['panel_slice'] = 24 * 5
    # buy menu cards / bet menu buttons: 48 x 48 art at 2x, the rail inside the CSS border-image's 16 art px
    card = framed(48, 48, rail=0.7)
    write(card, 'card_dark', 2)
    write(lighten(card, 1.12, 6), 'card_dark_top', 2)
    write(lighten(card), 'card_dark_lit', 2)
    for name, c in (('btn_stone', buy), ('btn_gold', buy_lit)):
        b = B.pixelize(c, ART)
        mid = b[b.shape[0] // 3:2 * b.shape[0] // 3, b.shape[1] // 3:2 * b.shape[1] // 3].reshape(-1, 4)
        vals, counts = np.unique(mid[:, :3], axis=0, return_counts=True)
        fill = '#%02x%02x%02x' % tuple(vals[counts.argmax()])
        btn = framed(48, 48, fill=fill, stitch=False, rail=0.7)
        write(btn, name, 2)
        write(lighten(btn), f'{name}_lit', 2)
    # the intro card's picture of the Buy button: the buy plate with the portal stone on it
    plate = Image.open(B.OUT / 'ui/buy_plate.png').convert('RGBA')
    icon = Image.open(B.OUT / 'ui/icons/portal.png').convert('RGBA')
    plate.alpha_composite(icon, ((plate.width - icon.width) // 2, (plate.height - icon.height) // 2))
    B.emit(plate, 'ui/buy_tile_intro.png')
    # the board's backing: flat ink navy
    B.emit(Image.new('RGBA', (320, 210), tuple(rgb('#0f1626')) + (255,)), 'ui/board_panel.png')

if __name__ == '__main__':
    bar()
    icons()
    card()
    extras()
    (Path(__file__).parent / 'bar_sizes.json').write_text(json.dumps(SIZES, indent=1) + '\n', encoding='utf-8')
    print(json.dumps({k: v for k, v in SIZES.items() if not k.startswith('icons/') or k.endswith('menu')}))
    print('\n'.join(B.report) or 'ok')
