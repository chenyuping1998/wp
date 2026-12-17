# -*- coding: utf-8 -*-
"""Tanuki Tally: the base-game plates from design/art-source-20261205/base-background.png (1672 x 941).

    python build_background.py

ttBgBase (1920 x 1080): the plate scaled to fit. ttBgBasePortrait (1080 x 1920): scaled to 1920 high and cut from
its left edge (PORTRAIT_X0 = 0), so the lantern street and the moon stay on screen beside the board; the empty wall
in the middle sits behind the board. game/backgroundScene.ts places the lantern glows with the same mapping.
"""
import os
from PIL import Image
HERE = os.path.dirname(os.path.abspath(__file__))
APP = os.path.abspath(os.path.join(HERE, '../..'))
src = Image.open(os.path.join(APP, 'design/art-source-20261205/base-background.png')).convert('RGB')
out = os.path.join(APP, 'static/assets/tunnel')
src.resize((1920, 1080), Image.LANCZOS).save(os.path.join(out, 'ttBgBase.png'), optimize=True)
k = 1920 / src.height
tall = src.resize((round(src.width * k), 1920), Image.LANCZOS)
tall.crop((0, 0, 1080, 1920)).save(os.path.join(out, 'ttBgBasePortrait.png'), optimize=True)
print('ok', tall.size)
