#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Take the gold rope ring off every card symbol (Stone 12-23, house rule C7: flat cards, one thin ink line).

Until 12-23 every H / L / guest card was drawn inside its own rope ring: fifteen rings on the board inside the
housing's rope (new-games/yacht-party/qa/audit-1223/decide/1_board.jpg, the picture Stone chose from). The ring is
part of each drawing (the rest PNG and the six act frames), the same footprint in all of them, and no act draws
across it (checked 12-23: a frame differs from its rest drawing in the ring band only on the outer alpha fringe).

What this does to static/assets/yacht/yp{H1-4,L1-5,F0-4}.png and static/assets/symbolFrames/yp{H*,F*}f*.webp:
  1. keeps what is inside the card's own navy ink line (the mask is measured once, on ypL1: the region the sand
     border encloses, taken in 2 px so the edge stands on the ink line, not on the sand);
  2. enlarges the card about its centre by ZOOM to 140 units of the 160 unit cell (the size in the picture Stone
     chose; the win frame, ypCellFrame at 1.06 of the symbol, then lies on the card's edge and off its drawing). The
     wells' own outlines went the same day (design/flatten_wells.py), or they would stand round every card;
  3. writes the file back under the same name, size (512) and format.
Scatters, the WILD, the seat and the booth have no ring and are not touched.

Idempotent: a file that has no ring (no opaque rope at its left edge) is skipped. So it is safe, and REQUIRED, to
rerun after anything that reinstalls ringed cards: design/install_symbols_a.py, design/tier_tiles.py.
ZOOM is also src/game/constants.ts CARD_ART_ZOOM (SymbolIdle's sparkle paths were measured on the ringed cards).

    /Applications/anaconda3/bin/python3 design/strip_rope_rings.py            # apply
    /Applications/anaconda3/bin/python3 design/strip_rope_rings.py --check    # exit 1 if any card still has a ring
    /Applications/anaconda3/bin/python3 design/strip_rope_rings.py --ring     # remake ypCardRing.png (the win frame)
"""
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageFilter
from scipy import ndimage

APP = Path(__file__).resolve().parent.parent
YACHT = APP / 'static/assets/yacht'
FRAMES = APP / 'static/assets/symbolFrames'
S = 512
INNER = 436  # the card inside its ink line: x 38..474 of 512
CARD = 477  # what it becomes: 477 / 512 x 150.4 units = 140 units of the 160 unit cell
ZOOM = CARD / INNER
RESTS = [f'yp{n}' for n in ('H1', 'H2', 'H3', 'H4', 'L1', 'L2', 'L3', 'L4', 'L5', 'F0', 'F1', 'F2', 'F3', 'F4')]


def has_ring(im: Image.Image) -> bool:
    """opaque rope at the middle of the left edge (x 4..16): yellow, not transparent"""
    a = np.asarray(im.convert('RGBA')).astype(int)
    strip = a[S // 2 - 6:S // 2 + 6, 4:16]
    return bool((strip[..., 3] > 200).mean() > 0.9 and (strip[..., 0] > 180).mean() > 0.5)


def card_mask(ref: Image.Image) -> Image.Image:
    """the card inside the sand border, from a ringed low card (navy card, sand border, rope)"""
    a = np.asarray(ref.convert('RGBA')).astype(int)
    sand = (a[..., 0] > 215) & (a[..., 1] > 215) & (a[..., 2] > 170) & (a[..., 3] > 200)
    lab, _ = ndimage.label(~sand)
    inside = lab == lab[S // 2, S // 2 + 120]  # a point on the navy card, off the letter
    inside = ndimage.binary_fill_holes(inside)
    inside = ndimage.binary_erosion(inside, iterations=2)
    ys, xs = np.where(inside)
    box = (xs.min(), ys.min(), xs.max(), ys.max())
    assert abs((box[2] - box[0] + 1) - INNER) <= 6 and abs((box[3] - box[1] + 1) - INNER) <= 6, f'card box {box}: the ring is not where it was measured'
    m = Image.fromarray((inside * 255).astype('uint8')).filter(ImageFilter.GaussianBlur(0.8))
    # a soft edge that never reaches outside the eroded shape's own antialiasing
    return m.point(lambda v: 0 if v < 96 else min(255, int((v - 96) * 255 / 96)))


def strip(im: Image.Image, mask: Image.Image) -> Image.Image:
    im = im.convert('RGBA')
    r, g, b, a = im.split()
    a = Image.fromarray((np.asarray(a).astype(int) * np.asarray(mask).astype(int) // 255).astype('uint8'))
    cut = Image.merge('RGBA', (r, g, b, a))
    big = round(S * ZOOM)
    cut = cut.resize((big, big), Image.LANCZOS)
    o = (big - S) // 2
    return cut.crop((o, o, o + S, o + S))


RING_SRC = APP / 'design/_ring_src_1223/ypL1.png'  # a ringed card as delivered, kept so the ring can be remade
RING_OUT = YACHT / 'ypCardRing.png'


def write_ring() -> None:
    """the rope ring alone (what strip() removes), 256 px: Symbol.svelte lays it round a WINNING card, so a win
    looks as it did while every card wore the ring (Stone 12-23: the lit rope frame on a win stays)"""
    src = Image.open(RING_SRC).convert('RGBA')
    assert has_ring(src), 'the ring source has no ring'
    r, g, b, a = src.split()
    keep = 255 - np.asarray(card_mask(src)).astype(int)
    a = Image.fromarray((np.asarray(a).astype(int) * keep // 255).astype('uint8'))
    Image.merge('RGBA', (r, g, b, a)).resize((256, 256), Image.LANCZOS).save(RING_OUT, optimize=True)
    print('wrote', RING_OUT.relative_to(APP))


def targets():
    for n in RESTS:
        yield YACHT / f'{n}.png'
    for p in sorted(FRAMES.glob('yp[HF]*f*.webp')):
        yield p


def main() -> int:
    check = '--check' in sys.argv
    if '--ring' in sys.argv:
        write_ring()
        return 0
    ringed = [p for p in targets() if has_ring(Image.open(p))]
    if check:
        for p in ringed:
            print('still ringed:', p.relative_to(APP))
        print(f'strip_rope_rings --check: {len(ringed)} ringed of {len(list(targets()))}')
        return 1 if ringed else 0
    if not ringed:
        print('strip_rope_rings: nothing to do (no card has a ring)')
        return 0
    ref = next((p for p in ringed if p.suffix == '.png' and p.stem.startswith('ypL')), None)
    if ref is None:
        # only guests / premiums came back ringed (tier_tiles.py): their sand border is the same loop
        ref = next(p for p in ringed if p.suffix == '.png')
    mask = card_mask(Image.open(ref))
    for p in ringed:
        out = strip(Image.open(p), mask)
        if p.suffix == '.png':
            out.save(p, optimize=True)
        else:
            out.save(p, 'WEBP', quality=95, method=4, exact=True)
        print('stripped', p.relative_to(APP))
    left = [p for p in targets() if has_ring(Image.open(p))]
    print(f'strip_rope_rings: {len(ringed)} stripped, {len(left)} still ringed')
    return 1 if left else 0


if __name__ == '__main__':
    sys.exit(main())
