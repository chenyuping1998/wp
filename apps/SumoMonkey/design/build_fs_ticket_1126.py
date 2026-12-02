#!/usr/bin/env python3
"""The free-spin ticket from the game's own painted parts (Stone 11-26 picked option A of
design/qa/review_1126/示意_FS計數牌_1126.jpg). It replaces the code-drawn rounded rect + black title band.
The Engine docs (read 2026-11-25) list "border effects" among generic AI assets.

card_frame.png (the Buy Bonus card's wood frame with iron corners) is nine-sliced around a crop of panel_paper.jpg
(the menus' paper). There is one image per ticket shape, in game units x render scale:
  landscape 280 x 224 (SYMBOL_SIZE x 2, x 1.6)       -> sumoUi/fs_ticket_l.png      (x2)
  portrait  640 x 164 / 640 x 124 (boardLayout)       -> sumoUi/fs_ticket_p164.png / fs_ticket_p124.png (x1.5)
plus a *_lit twin with a copper wash on the paper, shown at the top rung (it was a code-drawn copper outline).

    /Applications/anaconda3/bin/python3 design/build_fs_ticket_1126.py
"""
from pathlib import Path
from PIL import Image

APP = Path(__file__).resolve().parents[1]
UI = APP / 'static/assets/sprites/sumoUi'
FRAME_SRC_MARGIN = 44     # card_frame.png corner (iron + post) in source px
# game units: the frame's border on the ticket (portrait is a short strip, so a lighter frame) and how far in
# from the edge the paper starts under it
FRAME_MARGIN = {'l': 23, 'p164': 15, 'p124': 13}
PAPER_INSET = {'l': 11, 'p164': 7, 'p124': 6}
COPPER = (226, 168, 136)


def nine(src, size, m_src, m_dst):
    W, H = src.size
    w, h = size
    out = Image.new('RGBA', size, (0, 0, 0, 0))
    xs = [(0, m_src, 0, m_dst), (m_src, W - m_src, m_dst, w - m_dst), (W - m_src, W, w - m_dst, w)]
    ys = [(0, m_src, 0, m_dst), (m_src, H - m_src, m_dst, h - m_dst), (H - m_src, H, h - m_dst, h)]
    for sx0, sx1, dx0, dx1 in xs:
        for sy0, sy1, dy0, dy1 in ys:
            out.alpha_composite(src.crop((sx0, sy0, sx1, sy1)).resize((dx1 - dx0, dy1 - dy0), Image.LANCZOS), (dx0, dy0))
    return out


def ticket(name, w_u, h_u, scale, lit):
    w, h = round(w_u * scale), round(h_u * scale)
    frame = nine(Image.open(UI / 'card_frame.png').convert('RGBA'), (w, h), FRAME_SRC_MARGIN, round(FRAME_MARGIN[name] * scale))
    inset = round(PAPER_INSET[name] * scale)
    paper_src = Image.open(UI / 'panel_paper.jpg').convert('RGB')
    pw, ph = w - 2 * inset, h - 2 * inset
    # crop (not stretch) so the paper grain keeps its size; tile if the ticket is wider than the sheet
    paper = Image.new('RGB', (pw, ph))
    for y in range(0, ph, paper_src.height):
        for x in range(0, pw, paper_src.width):
            paper.paste(paper_src, (x, y))
    if lit:
        paper = Image.blend(paper, Image.new('RGB', paper.size, COPPER), 0.38)
    out = Image.new('RGBA', (w, h), (0, 0, 0, 0))
    out.paste(paper.convert('RGBA'), (inset, inset))
    out.alpha_composite(frame)
    return out


# pips: the bar's medallion discs pre-scaled with Lanczos. The 256 px art drawn at ~33 px aliased its rings
# (v41); at 64 px the runtime only halves it.
for src, dst in (('button_disc.png', 'fs_pip.png'), ('button_disc_on.png', 'fs_pip_on.png')):
    im = Image.open(UI / src).convert('RGBA')
    im.crop(im.getbbox()).resize((64, 64), Image.LANCZOS).save(UI / dst, optimize=True)
    print(f'static/assets/sprites/sumoUi/{dst} (64, 64)')

for name, (w_u, h_u, s) in {'l': (280, 224, 2.0), 'p164': (640, 164, 1.5), 'p124': (640, 124, 1.5)}.items():
    for lit in (False, True):
        p = UI / f'fs_ticket_{name}{"_lit" if lit else ""}.png'
        ticket(name, w_u, h_u, s, lit).save(p, optimize=True)
        print(p.relative_to(APP), Image.open(p).size, f'{p.stat().st_size / 1e3:.0f} KB')
