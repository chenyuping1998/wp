"""Hero Squad batch 4 (2026-12-11): word marks and UI panels -> game art.

Source: E:/stake/proposals/HeroSquad英雄小隊/cels/batch4/{wordmarks-a,ui-panels-a}.png (HEROSQUAD_獎圖場景介面生圖單
§5-6; the top-level file is the pick). Same pipeline as build_hero_cels (key out the magenta, one mode
downscale onto the art grid over the Hero Squad palette, hard alpha): the sheets are drawn on a ~4 px grid, so
one art px = 4 image px (ART). Everything is written nearest-upscaled (EMIT) because the HTML views (logo,
panels) scale it with the browser, and pixi scales it nearest too.

    python design/cels/build_hero_ui.py
"""
import json
from pathlib import Path

import numpy as np
from PIL import Image

import build_hero_cels as B

SRC = Path('E:/stake/proposals/HeroSquad英雄小隊/cels/batch4')
ART = 0.25
EMIT = 4
# word marks top to bottom, and the rows between them (minimum-ink rows found on the sheet; four rows touch: a
# few ink pixels of a flame / arrow tip / arch are cut there)
WORDS = ['hero_squad', 'wild', 'hero_strike', 'dash_strike', 'fireball', 'arrow_rain', 'deep_dungeon', 'boss_lair',
         'free_spins', 'big_win', 'super_win', 'mega_win', 'max_win']
CUTS = [249, 362, 454, 546, 637, 742, 862, 989, 1109, 1186, 1296, 1395]

# the extra ramps (leaf green, icy teal, lilac) are allowed: ribbons and gems are in them
B.PAL = np.array([[int(h[i:i + 2], 16) for i in (1, 3, 5)] for h in B.PALETTE + [h for g in B.PALETTE_EXTRA.values() for h in g]], np.int32)
info = {}


def trim(a):
    ys, xs = np.nonzero(a[..., 3])
    return a[ys.min(): ys.max() + 1, xs.min(): xs.max() + 1]


def up(a, k=EMIT):
    return Image.fromarray(a).resize((a.shape[1] * k, a.shape[0] * k), Image.NEAREST)


def on_canvas(a, size):
    """centre art `a` on a canvas (art px)"""
    img = Image.new('RGBA', size)
    img.alpha_composite(Image.fromarray(a), ((size[0] - a.shape[1]) // 2, (size[1] - a.shape[0]) // 2))
    return np.asarray(img)


def wordmarks():
    rgba = B.key(SRC / 'wordmarks-a.png')
    edges = [0] + CUTS + [rgba.shape[0]]
    for name, y0, y1 in zip(WORDS, edges[:-1], edges[1:]):
        band = rgba[y0:y1].copy()
        # drop specks (under 400 image px) that a neighbour's cut left in the band
        parts = B.blobs(band, 400)
        m = np.zeros(band.shape[:2], bool)
        for crop, box in parts:
            m[box[1]:box[3], box[0]:box[2]] |= crop[..., 3] > 0
        band[..., 3] = np.where(m, band[..., 3], 0)
        a = trim(B.pixelize(trim(band), ART))
        info[f'word/{name}'] = [int(a.shape[1]), int(a.shape[0])]
        if name in ('big_win', 'super_win', 'mega_win', 'max_win'):
            # the big-win title: Win.svelte draws it on a 1600:686 box (Loot Knight's 150x64 title canvas)
            a = on_canvas(a, (150, 64))
        B.emit(up(a), f'hud/words/{name}.png')
        if name == 'hero_squad':
            # the game logo: the corner / loading / intro boxes are laid out for a 1368:885 logo (cornerLogo.ts)
            B.emit(up(on_canvas(a, (a.shape[1], round(a.shape[1] * 885 / 1368)))), 'hud/logo.png')


PANEL_BODY = (0x1E, 0x22, 0x34, 255)  # palette.ts INK: the bar's own dark, so text sits on a calm field
PANEL_SEAM = (0x15, 0x13, 0x21, 255)  # palette.ts INK_DEEP: one art px where the wood rim meets the body


def calm_panel_centre(img, cell):
    """12-13 (使用者：很多頁面的邊框木頭底色會影響視覺): the centre tile is stretched under every panel's text
    (border-image `fill`), and as wood its planks and seams ran behind the rules, the paytable and the menus.
    Keep the wooden rim, make the body one flat dark from the bar palette, with a dark seam inside the rim."""
    out = img.copy()
    out[cell:2 * cell, cell:2 * cell] = PANEL_BODY
    out[cell - 1, cell:2 * cell] = PANEL_SEAM
    out[2 * cell, cell:2 * cell] = PANEL_SEAM
    out[cell:2 * cell, cell - 1] = PANEL_SEAM
    out[cell:2 * cell, 2 * cell] = PANEL_SEAM
    return out


def panels():
    parts = B.blobs(B.key(SRC / 'ui-panels-a.png'), 3000)
    big = sorted([p for p in parts if p[0].shape[0] > 300], key=lambda p: (p[1][1] // 300, p[1][0]))
    nine = sorted([p for p in parts if p[0].shape[0] <= 300], key=lambda p: (p[1][1] // 100, p[1][0]))
    assert len(big) == 5 and len(nine) == 9, (len(big), len(nine))
    scroll, board, quest, chest, plate = (p[0] for p in big)

    # nine-slice wooden panel: 48x48 art (16 px corners) at 2x = 96x96, slice 32 (the CSS border-image the
    # intro card, the buy menu and the bet menu already use for ui/frame_panel.png)
    cell = 16
    tiles = [B.pixelize(c, cell / c.shape[1], cell / c.shape[0]) for c, _ in nine]
    img = np.zeros((48, 48, 4), np.uint8)
    for i, t in enumerate(tiles):
        r, c = divmod(i, 3)
        img[r * cell:(r + 1) * cell, c * cell:(c + 1) * cell] = t[:cell, :cell]
    img = calm_panel_centre(img, cell)
    B.emit(up(img, 2), 'ui/frame_panel.png')

    for name, crop in (('scroll', scroll), ('notice_board', board), ('quest_scroll', quest), ('chest_heroes', chest), ('win_plate', plate)):
        a = trim(B.pixelize(crop, ART))
        info[f'panel/{name}'] = [int(a.shape[1]), int(a.shape[0])]
        B.emit(up(a), f'hud/{name}.png')

    # the free-games total card: the rules scroll with the chest and the three heroes standing in front of its
    # lower edge (the writing stays on the paper above them)
    s = trim(B.pixelize(scroll, ART))
    c = trim(B.pixelize(chest, ART * 0.62))
    w = s.shape[1]
    h = s.shape[0] + int(c.shape[0] * 0.62)
    card = Image.new('RGBA', (w, h))
    card.alpha_composite(Image.fromarray(s), (0, 0))
    card.alpha_composite(Image.fromarray(c), ((w - c.shape[1]) // 2, h - c.shape[0]))
    info['panel/total_card'] = [w, h, int(s.shape[0])]
    B.emit(card.resize((w * EMIT, h * EMIT), Image.NEAREST), 'hud/total_card.png')


if __name__ == '__main__':
    wordmarks()
    panels()
    (Path(__file__).parent / 'ui_sizes.json').write_text(json.dumps(info, indent=1) + '\n', encoding='utf-8')
    print(json.dumps(info))
    if B.report:
        print('\n'.join(B.report))
