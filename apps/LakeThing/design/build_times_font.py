#!/usr/bin/env python3
"""static/fonts/LakeTimes.ttf: one glyph, the multiplication sign.

Josefin Sans' own × is 380 units tall beside 670-unit figures, set on the baseline: ×251 read as an asterisk in front of a
number. Every multiplier in the game is written with this sign, on a cabinet's label as on the dowels in its joints, so it gets one
of its own: six tenths of the figures' height, a little over their foot, two crossed bars a fifth of it thick with round ends. It is the
one of new-games/lake-thing/art/s8/cabinet.py `cross` (own drawing, not derived from any font), and that of the dowels
(src/components/LakeRow.svelte).

    python3 design/build_times_font.py
"""
from math import cos, pi, sin
from pathlib import Path

from fontTools.fontBuilder import FontBuilder
from fontTools.pens.ttGlyphPen import TTGlyphPen

OUT = Path(__file__).resolve().parents[1] / 'static/fonts/LakeTimes.ttf'
FIGURE = 670                                     # a 0 is as tall
BOX, STROKE = FIGURE * .6, FIGURE * .6 * .2      # the square it fills, and its bars
CX, CY = FIGURE * .12 + BOX / 2, FIGURE * .06 + BOX / 2
ADVANCE = 520                                    # in src/game/pageLayout.ts and wordWidth.ts too

r = STROKE / 2
out = BOX / 2 - r                                # the middle of a round end, along x and y
pen = TTGlyphPen(None)
at = lambda x, y: (round(CX + x), round(CY + y))
# one outline: four arms, each with a round end of four curves, and the four corners between them. Clockwise, as a font wants it
begun = False
for turn in (3 * pi / 4, pi / 4, -pi / 4, -3 * pi / 4):
    ex, ey = out * 2 ** .5 * cos(turn), out * 2 ** .5 * sin(turn)
    corner = turn + pi / 4                       # the inner corner before this arm
    start = at(r * 2 ** .5 * cos(corner), r * 2 ** .5 * sin(corner))
    pen.lineTo(start) if begun else pen.moveTo(start)
    begun = True
    angles = [turn + pi / 2 - pi / 4 * n for n in range(5)]
    pen.lineTo(at(ex + r * cos(angles[0]), ey + r * sin(angles[0])))
    for a, b in zip(angles, angles[1:]):
        middle, reach = (a + b) / 2, r / cos(pi / 8)
        pen.qCurveTo(at(ex + reach * cos(middle), ey + reach * sin(middle)), at(ex + r * cos(b), ey + r * sin(b)))
pen.closePath()
glyph = pen.glyph()
empty = TTGlyphPen(None).glyph()

fb = FontBuilder(1000, isTTF=True)
fb.setupGlyphOrder(['.notdef', 'multiply'])
fb.setupCharacterMap({0xD7: 'multiply'})
fb.setupGlyf({'.notdef': empty, 'multiply': glyph})
fb.setupHorizontalMetrics({'.notdef': (500, 0), 'multiply': (ADVANCE, round(CX - BOX / 2))})
fb.setupHorizontalHeader(ascent=750, descent=-250)
fb.setupNameTable({'familyName': 'Lake Times', 'styleName': 'Regular'})
fb.setupOS2(sTypoAscender=750, sTypoDescender=-250, usWinAscent=750, usWinDescent=250)
fb.setupPost()
fb.save(OUT)
print(OUT, OUT.stat().st_size, 'bytes')
