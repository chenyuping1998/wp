#!/usr/bin/env python3
"""Win-cell ring and anticipation column from the game's own painted rope (Stone 11-26 「做 做到上傳發佈」).
Both were code-drawn outlines (stroked rounded rects, corner ticks, chevrons). The Engine docs (read 2026-11-25) list
"border effects" among generic AI assets, and check_review_tags flagged both (design/qa/review_1126).

The rope is sumoV9/card_rope.png (one seamless twist; the FG cards already tile it) laid round a square or a column.
At each corner, where two lengths meet, sits a copper medallion disc (sumoUi/button_disc_on.png), the same disc the
bar and the FS ticket use. The images are drawn at 1.25x game units:
  sumoUi/rope_ring.png          the win ring, rope centred on a FRAME_SIZE square (SYMBOL_SIZE * 0.92); every image
                                is ROPE * KNOT larger than its rope rectangle so the corner discs are whole
  sumoUi/rope_col_<rows>.png    the teasing reel for 4..7 rows (SYMBOL_SIZE wide, rows * SYMBOL_SIZE tall)
  sumoUi/rope_wash.png          copper-washed menu paper, stretched over the teasing reel (alpha pulses at runtime)
The geometry constants below are mirrored in WinCellFrame.svelte (RING_ROPE, RING_KNOT) and Anticipation.svelte (ROPE, INSET).

    /Applications/anaconda3/bin/python3 design/build_rope_frames_1126.py
"""
from pathlib import Path
from PIL import Image

APP = Path(__file__).resolve().parents[1]
SP = APP / 'static/assets/sprites'
UI = SP / 'sumoUi'
S = 1.25                  # render scale (px per game unit): the board draws ~0.9-1.1 px per unit, so the twists
                          # are barely resampled (at 2x they shimmered when halved, v43 check)
SYMBOL = 140              # SYMBOL_SIZE
FRAME = SYMBOL * 0.92     # SymbolWinAnim FRAME_SIZE
ROPE = 14                 # game units: rope thickness (WinCellFrame / Anticipation ROPE)
INSET = 7                 # game units: the column's rope centre sits this far inside the reel's edges
KNOT = 1.7                # corner disc diameter, in rope thicknesses

rope_tile = Image.open(SP / 'sumoV9/card_rope.png').convert('RGBA')
disc = Image.open(UI / 'button_disc_on.png').convert('RGBA')
disc = disc.crop(disc.getbbox())


def salmon(img):
    """the royals' rope colour (#c47d60) on the painted ivory rope: multiply, so the ink twists stay ink"""
    r, g, b, a = img.split()
    f = (196 / 239, 125 / 234, 96 / 220)
    r, g, b = (ch.point(lambda v, k=k: round(v * k)) for ch, k in zip((r, g, b), f))
    return Image.merge('RGBA', (r, g, b, a))


def rope_strip(length_px, thick_px, horizontal, tile_src=None):
    src = tile_src or rope_tile
    tile_h = round(src.height * thick_px / src.width)
    tile = src.resize((thick_px, tile_h), Image.LANCZOS)
    strip = Image.new('RGBA', (thick_px, length_px), (0, 0, 0, 0))
    for y in range(0, length_px, tile_h):
        strip.alpha_composite(tile, (0, y))
    return strip.rotate(90, expand=True) if horizontal else strip


def rope_rect(w_u, h_u, rope=ROPE, knot=KNOT, tile_src=None):
    """rope centred on a w x h rectangle, a corner disc on each corner. The image is (w + K) x (h + K) game units,
    K = ROPE * KNOT, so the discs are whole; the rope's centre line runs K / 2 in from every edge."""
    t = round(rope * S)
    k = round(rope * knot * S)
    W, H = round((w_u + rope * knot) * S), round((h_u + rope * knot) * S)
    out = Image.new('RGBA', (W, H), (0, 0, 0, 0))
    c = (k - t) // 2                       # where the rope strip starts (its centre line at k / 2)
    vert = rope_strip(H - 2 * c, t, False, tile_src)
    out.alpha_composite(vert, (c, c))
    out.alpha_composite(vert, (W - c - t, c))
    hor = rope_strip(W - 2 * c, t, True, tile_src)
    out.alpha_composite(hor, (c, c))
    out.alpha_composite(hor, (c, H - c - t))
    d = disc.resize((k, k), Image.LANCZOS)
    for x, y in ((0, 0), (W - k, 0), (0, H - k), (W - k, H - k)):
        out.alpha_composite(d, (x, y))
    return out


def save(img, name):
    p = UI / name
    img.save(p, optimize=True)
    print(p.relative_to(APP), img.size, f'{p.stat().st_size / 1e3:.0f} KB')


# review 2026-11-26 (v43 "Board/symbol animations could be improved"): the ivory ring vanished on the ivory tiles.
# Stone picked option C of design/qa/review_1126b/選項_中獎框_1126.jpg: the same rope in the royals' salmon, thicker
# (RING_ROPE, discs RING_KNOT; mirrored in WinCellFrame.svelte). The teasing columns keep the ivory rope.
RING_ROPE, RING_KNOT = 22, 1.45
save(rope_rect(FRAME, FRAME, RING_ROPE, RING_KNOT, salmon(rope_tile)), 'rope_ring.png')
for rows in range(4, 8):
    save(rope_rect(SYMBOL - 2 * INSET, rows * SYMBOL - 2 * INSET), f'rope_col_{rows}.png')

paper = Image.open(UI / 'panel_paper.jpg').convert('RGB').resize((round(SYMBOL * S), round(SYMBOL * 4 * S)), Image.LANCZOS)
wash = Image.blend(paper, Image.new('RGB', paper.size, (196, 125, 96)), 0.55).convert('RGBA')
save(wash, 'rope_wash.png')
