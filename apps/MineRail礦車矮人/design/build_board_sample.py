"""Mine Rail board sample + 32-colour palette lock (美術需求單 §1-2, 第 1 批樣張).

Pixelates every chosen asset to its art-pixel size (box filter, binary alpha), lays out a 1920x1080 desktop frame at
3 screen px per art px (board 5x64 by 5x42 art px, the dwarf 112x160 on the right, a cart on a snake rail), extracts a
32-colour palette from the assets (the background counts at a lower weight), and writes
  - D:/AI-work/temp/minerail-palette/sample.png         the board as generated
  - D:/AI-work/temp/minerail-palette/sample_locked.png  the same board snapped to the 32 colours
  - D:/AI-work/temp/minerail-palette/swatches.png       the 32 colours, dark to light per family
  - design/palette_master.json (only with --write)

    python design/build_board_sample.py [--write]
"""
import colorsys
import json
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

sys.path.insert(0, str(Path(__file__).parent))
from write_minerail_art_sheets import PICKS  # noqa: E402

ROOT = Path(__file__).resolve().parents[4]
CELS = ROOT / 'proposals/MineRail礦車矮人/cels'
SRC = Path(__file__).parent / 'source/mine-rail'
TMP = Path('D:/AI-work/temp/minerail-palette')
S = 3                      # screen px per art px
CW, CH = 64, 42            # board cell in art px
N = 32
BG_N = 32


def keyed(path):
    a = np.asarray(Image.open(path).convert('RGBA')).astype(int)
    mag = (a[..., 0] > 170) & (a[..., 1] < 110) & (a[..., 2] > 170)
    a[..., 3] = np.where(mag | (a[..., 3] < 128), 0, 255)
    im = Image.fromarray(a.astype('uint8'), 'RGBA')
    return im.crop(im.getbbox())


def pixelate(im, w, h):
    """Box-filter to art pixels, binary alpha, magenta fringe dropped."""
    sm = np.asarray(im.resize((w, h), Image.BOX)).copy()
    sm[..., 3] = np.where(sm[..., 3] > 140, 255, 0)
    pink = (sm[..., 0] > 160) & (sm[..., 2] > 140) & (sm[..., 1] < 120)
    sm[pink, 3] = 0
    return Image.fromarray(sm, 'RGBA')


def fit(im, box):
    s = box / max(im.size)
    return pixelate(im, max(1, round(im.width * s)), max(1, round(im.height * s)))


def parts(im, rows):
    """Split a sheet into its separate pieces (connected column runs per row band)."""
    a = np.asarray(im)[..., 3] > 0
    out = []
    bands = np.array_split(np.arange(a.shape[0]), rows)
    for band in bands:
        sub = a[band]
        cols = sub.any(0)
        x, run = 0, None
        for x, v in enumerate(list(cols) + [False]):
            if v and run is None:
                run = x
            if not v and run is not None:
                if x - run > 20:
                    p = im.crop((run, band[0], x, band[-1] + 1))
                    if p.getbbox():
                        out.append(p.crop(p.getbbox()))
                run = None
    return out


def up(im):
    return im.resize((im.width * S, im.height * S), Image.NEAREST)


def build():
    syms = {c: fit(keyed(CELS / PICKS[c]), 36) for c in ['H1', 'H2', 'H3', 'H4', 'H5', 'L1', 'L2', 'L3', 'L4', 'S', 'CAR', 'VS', 'KILL']}
    rail_sheet = keyed(CELS / PICKS['RAIL'])
    rail = [pixelate(p, CW // 2, CH) for p in parts(rail_sheet, 2)[:7]]
    cards = [pixelate(p, CW - 2, CH - 2) for p in parts(keyed(CELS / PICKS['cards']), 2)]
    cart_sheet = keyed(CELS / PICKS['CART-flat'])
    cart = pixelate(cart_sheet.crop((0, 0, cart_sheet.width // 6, cart_sheet.height)).crop(), 72, 56)
    cart = cart.crop(cart.getbbox())
    dwarf_src = keyed(CELS / PICKS['D-poster'])
    dwarf = pixelate(dwarf_src, round(160 * dwarf_src.width / dwarf_src.height), 160)
    frame = parts(keyed(CELS / PICKS['frame']), 2)
    corner = fit(frame[0], 64) if frame else None
    bg = Image.open(CELS / PICKS['BG-mg']).convert('RGB').resize((640, 360), Image.BOX).convert('RGBA')
    return syms, rail, cards, cart, dwarf, corner, bg


# the gold and amber cards look like the WILD rail, so no symbol sits on them (12-13 sample)
CARD_OF = {'H1': 1, 'H2': 1, 'H3': 2, 'H4': 4, 'H5': 5, 'L1': 2, 'L2': 4, 'L3': 5, 'L4': 2, 'S': 6, 'CAR': 6, 'VS': 6, 'KILL': 6}
GRID = [['H1', 'L3', 'H4', 'L1', 'S'],
        [None, None, 'L2', 'H2', 'L4'],
        ['VS', 'H5', None, None, None],
        ['L1', 'H3', 'L4', 'KILL', 'H1'],
        ['L2', 'CAR', 'L3', 'H5', 'L1']]
PATH = [(0, 1), (1, 1), (2, 2), (3, 2), (4, 2)]   # (reel, row): start, level, down, level, level


def compose(syms, rail, cards, cart, dwarf, corner, bg):
    art = bg.copy()                                   # 640x360 art px
    bx, by = (640 - 5 * CW) // 2 - 20, (360 - 5 * CH) // 2 + 8
    d = ImageDraw.Draw(art)
    d.rectangle([bx - 2, by - 2, bx + 5 * CW + 1, by + 5 * CH + 1], fill=(20, 14, 12, 255))
    rail_at = {}
    for i, (c, r) in enumerate(PATH):
        L = 3 if i == 0 else (1 if PATH[i - 1][1] > r else 2 if PATH[i - 1][1] < r else 0)
        R = 4 if i == len(PATH) - 1 else (5 if PATH[i + 1][1] < r else 6 if PATH[i + 1][1] > r else 4)
        rail_at[(c, r)] = (L, R)
    for r in range(5):
        for c in range(5):
            x, y = bx + c * CW, by + r * CH
            if (c, r) in rail_at:
                L, R = rail_at[(c, r)]
                art.alpha_composite(rail[L], (x, y))
                art.alpha_composite(rail[R], (x + CW // 2, y))
                continue
            code = GRID[r][c]
            card = cards[CARD_OF[code] % len(cards)]
            art.alpha_composite(card, (x + 1, y + 1))
            s = syms[code]
            art.alpha_composite(s, (x + (CW - s.width) // 2, y + (CH - s.height) // 2))
    c0, r0 = PATH[1]
    art.alpha_composite(cart, (bx + c0 * CW + (CW - cart.width) // 2, by + r0 * CH + CH // 2 + 6 - cart.height))
    if corner:
        art.alpha_composite(corner, (bx - 10, by - 10))
    art.alpha_composite(dwarf, (bx + 5 * CW + 14, by + 5 * CH - dwarf.height + 6))
    return art


# colours per family (32): the warm mine keeps most, every symbol's own hue keeps at least two tones
FAMILIES = [('ink', 2), ('brown', 6), ('orange', 5), ('gold', 3), ('green', 2), ('teal', 2), ('blue', 3),
            ('purple', 2), ('red', 2), ('grey', 3), ('white', 2)]


def family(rgb):
    hsv = np.array([colorsys.rgb_to_hsv(*p) for p in rgb / 255.])
    h, s, v = hsv[:, 0] * 360, hsv[:, 1], hsv[:, 2]
    fam = np.full(len(rgb), 'grey', dtype=object)
    col = s >= .22
    fam[col & ((h < 12) | (h >= 345)) & (s > .6) & (v > .45)] = 'red'
    fam[col & ((h < 45) | (h >= 345)) & (v < .6) & (fam != 'red')] = 'brown'
    fam[col & (h >= 12) & (h < 40) & (v >= .6)] = 'orange'
    fam[col & (h >= 40) & (h < 70) & (v >= .45)] = 'gold'
    fam[col & (h >= 40) & (h < 70) & (v < .45)] = 'brown'
    fam[col & (h >= 70) & (h < 165)] = 'green'
    fam[col & (h >= 165) & (h < 200)] = 'teal'
    fam[col & (h >= 200) & (h < 265)] = 'blue'
    fam[col & (h >= 265) & (h < 345)] = 'purple'
    fam[col & (h < 12) & ~((s > .6) & (v > .45)) & (v >= .6)] = 'orange'
    fam[(~col) & (v > .75)] = 'white'
    fam[v < .14] = 'ink'
    return fam


def kmeans(px, k, it=20):
    px = px.astype(float)
    uniq = np.unique(px, axis=0)
    if len(uniq) <= k:
        return uniq
    c = px[np.linspace(0, len(px) - 1, k).astype(int)][np.argsort(px[np.linspace(0, len(px) - 1, k).astype(int)].sum(1))]
    c = np.array(sorted(px[np.random.default_rng(1).choice(len(px), k, replace=False)], key=lambda q: q.sum()))
    for _ in range(it):
        idx = ((px[:, None] - c[None]) ** 2).sum(-1).argmin(1)
        for j in range(k):
            m = px[idx == j]
            if len(m):
                c[j] = m.mean(0)
    return c


def palette_from(items, bg):
    """Per hue family k-means; assets weigh 3x the background (sampled every 2nd pixel)."""
    px = [np.asarray(im)[np.asarray(im)[..., 3] > 0][:, :3] for im in items]
    px = np.concatenate(px * 3).astype(int)
    fam = family(px)
    # the background only feeds the warm cave families, so its dull rock shadows cannot pull the symbol hues
    bgp = np.asarray(bg)[..., :3].reshape(-1, 3)[::2].astype(int)
    bgf = family(bgp)
    keep = np.isin(bgf, ['ink', 'brown', 'orange', 'gold', 'grey'])
    px, fam = np.concatenate([px, bgp[keep]]), np.concatenate([fam, bgf[keep]])
    pal = []
    for name, k in FAMILIES:
        sub = px[fam == name]
        print(f'  {name:6} {len(sub):6d} px -> {k}')
        if len(sub):
            pal += [np.clip(np.round(c), 0, 255) for c in kmeans(sub[:: max(1, len(sub) // 20000)], k)]
    return np.array(pal[:N]).astype(int)


def snap(im, pal):
    a = np.asarray(im).copy()
    rgb = a[..., :3].reshape(-1, 1, 3).astype(int)
    idx = ((rgb - pal[None]) ** 2).sum(-1).argmin(1)
    a[..., :3] = pal[idx].reshape(a.shape[0], a.shape[1], 3)
    return Image.fromarray(a, a.shape[-1] == 4 and 'RGBA' or 'RGB')


def order(pal):
    """Group by hue family, dark to light inside each family."""
    def keyf(c):
        h, s, v = colorsys.rgb_to_hsv(*(c / 255))
        fam = 99 if s < .18 else int(((h * 360 + 15) % 360) // 30)
        return (fam, v)
    return np.array(sorted(pal, key=keyf))


def main(write):
    TMP.mkdir(parents=True, exist_ok=True)
    syms, rail, cards, cart, dwarf, corner, bg = build()
    items = list(syms.values()) + rail + cards + [cart, dwarf] + ([corner] if corner else [])
    art = compose(syms, rail, cards, cart, dwarf, corner, bg)
    up(art).convert('RGB').save(TMP / 'sample.png')
    pal = order(palette_from(items, bg))
    # backgrounds keep their own muted cave palette (BG_N colours) so the board and sprites stay the brightest thing;
    # sprites, rails, cards, frame and UI lock to the 32-colour master
    bgq = bg.convert('RGB').quantize(colors=BG_N, method=Image.Quantize.MEDIANCUT, kmeans=4)
    bg_pal = np.array(bgq.getpalette()[:BG_N * 3]).reshape(BG_N, 3)
    locked = compose(*[[snap(x, pal) for x in v] if isinstance(v, list) else ({k: snap(x, pal) for k, x in v.items()} if isinstance(v, dict) else (snap(v, pal) if v is not None else None))
                       for v in (syms, rail, cards, cart, dwarf, corner)], snap(bg, bg_pal))
    up(locked).convert('RGB').save(TMP / 'sample_locked.png')
    sw = Image.new('RGB', (N * 40, 40))
    for i, c in enumerate(pal):
        sw.paste(tuple(int(v) for v in c), (i * 40, 0, (i + 1) * 40, 40))
    sw.save(TMP / 'swatches.png')
    err = np.abs(np.asarray(locked)[..., :3].astype(int) - np.asarray(art)[..., :3].astype(int)).mean()
    print('mean abs error after lock:', round(float(err), 2))
    # every symbol keeps its own dominant hue after the lock
    for code, s in syms.items():
        a = np.asarray(snap(s, pal))
        a = a[a[..., 3] > 0][:, :3] / 255
        hsv = np.array([colorsys.rgb_to_hsv(*p) for p in a])
        sat = hsv[:, 1] > .35
        hue = int(np.histogram(hsv[sat, 0] * 360, 24, (0, 360))[0].argmax() * 15) if sat.mean() >= .5 else ('dark' if hsv[:, 2].mean() < .45 else 'light')
        print(f'  {code:5} {hue}  colours used {len(np.unique((a * 255).astype(int), axis=0))}')
    hexes = ['#%02x%02x%02x' % tuple(int(v) for v in c) for c in pal]
    print(' '.join(hexes))
    if write:
        out = Path(__file__).parent / 'palette_master.json'
        out.write_text(json.dumps({'artPixelsPerCell': [CW, CH], 'source': 'build_board_sample.py 12-13',
                                   'note': 'sprites, symbols, rails, cart, dwarf, cards, frame and UI lock to colors; each background keeps its own 32-colour cave palette',
                                   'colors': hexes, 'backgroundMG': ['#%02x%02x%02x' % tuple(int(v) for v in c) for c in order(bg_pal)]}, indent=2), encoding='utf-8')
        print('wrote', out)


if __name__ == '__main__':
    main('--write' in sys.argv)
