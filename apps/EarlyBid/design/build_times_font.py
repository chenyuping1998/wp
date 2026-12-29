#!/usr/bin/env python3
"""static/fonts/SwanTimes.ttf: one glyph, the multiplication sign.

Josefin Sans' own × is 380 units tall beside 670-unit figures, set on the baseline: ×251 read as an asterisk in front of a
number (12-23, first render). Every multiplier in the game is written with this sign, so it gets one that stands level
with the figures and carries their stroke. Own drawing (two crossed bars), not derived from any font.

    /Applications/anaconda3/envs/math-sdk/bin/python design/build_times_font.py
"""
from pathlib import Path

from fontTools.fontBuilder import FontBuilder
from fontTools.pens.ttGlyphPen import TTGlyphPen

OUT = Path(__file__).resolve().parents[1] / 'static/fonts/SwanTimes.ttf'
CX, CY, HALF, STROKE = 300, 322, 236, 128  # centre on the figures' centre, 472 tall

d = STROKE / 2 / 2 ** 0.5
h = HALF - d
pen = TTGlyphPen(None)
# one outline with twelve corners: overlapping bars would need the overlap flag
points = [
    (-h - d, h - d), (-h + d, h + d), (0, 2 * d), (h - d, h + d), (h + d, h - d), (2 * d, 0),
    (h + d, -h + d), (h - d, -h - d), (0, -2 * d), (-h + d, -h - d), (-h - d, -h + d), (-2 * d, 0),
]
pen.moveTo((round(CX + points[0][0]), round(CY + points[0][1])))
for x, y in points[1:]:
    pen.lineTo((round(CX + x), round(CY + y)))
pen.closePath()
empty = TTGlyphPen(None).glyph()

fb = FontBuilder(1000, isTTF=True)
fb.setupGlyphOrder(['.notdef', 'multiply'])
fb.setupCharacterMap({0xD7: 'multiply'})
fb.setupGlyf({'.notdef': empty, 'multiply': pen.glyph()})
fb.setupHorizontalMetrics({'.notdef': (500, 0), 'multiply': (2 * CX, CX - HALF)})
fb.setupHorizontalHeader(ascent=750, descent=-250)
fb.setupNameTable({'familyName': 'Swan Times', 'styleName': 'Regular'})
fb.setupOS2(sTypoAscender=750, sTypoDescender=-250, usWinAscent=750, usWinDescent=250)
fb.setupPost()
fb.save(OUT)
print(OUT, OUT.stat().st_size, 'bytes')
