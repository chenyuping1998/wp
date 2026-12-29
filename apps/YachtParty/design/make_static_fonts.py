# -*- coding: utf-8 -*-
"""Starboard Sweetheart: the title face as static weights (12-06).

    /Applications/anaconda3/bin/python3 design/make_static_fonts.py

Why: Josefin Sans ships as one variable file (wght 100-700, default instance 100 Thin). WebKit (Safari, every iPhone)
drew it wrongly from an @font-face weight range: declared 100 900 it drew every requested 800 at the Thin default, so
titles, labels and canvas text came out hairline on the phone probe; declared 100 700, Chrome then took the 800 titles
from the next family (Nunito), because the × face beside it had another range. Static files with one shared set of
ranges sidestep both: every engine picks the same file for the same weight.

Writes static/fonts/yacht/JosefinSans-{400,500,600,700}.ttf (whole font) and NunitoTimes-{400,500,600,700}.ttf (only
U+00D7: Josefin Sans draws × as a dot at x-height, so the family takes Nunito's sign, app.html). Sources (variable,
OFL, not shipped) are in design/fonts_src/.
"""
import os
from fontTools.ttLib import TTFont
from fontTools.varLib import instancer
from fontTools import subset

HERE = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.join(HERE, 'fonts_src')
OUT = os.path.join(HERE, '..', 'static', 'fonts', 'yacht')
WEIGHTS = (400, 500, 600, 700)

for w in WEIGHTS:
    f = instancer.instantiateVariableFont(TTFont(os.path.join(SRC, 'JosefinSans-variable.ttf')), {'wght': w})
    f.save(os.path.join(OUT, f'JosefinSans-{w}.ttf'))
    # the sign at the weight it was drawn at before (the bold bin serves the 800 titles and labels)
    n = instancer.instantiateVariableFont(TTFont(os.path.join(SRC, 'Nunito-variable.ttf')), {'wght': 800 if w == 700 else w})
    opts = subset.Options(); opts.layout_features = []; opts.name_IDs = ['*']; opts.notdef_outline = True
    s = subset.Subsetter(opts); s.populate(unicodes=[0x00D7]); s.subset(n)
    n.save(os.path.join(OUT, f'NunitoTimes-{w}.ttf'))
    print(w, os.path.getsize(os.path.join(OUT, f'JosefinSans-{w}.ttf')), os.path.getsize(os.path.join(OUT, f'NunitoTimes-{w}.ttf')))
