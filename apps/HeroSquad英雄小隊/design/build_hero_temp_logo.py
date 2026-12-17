"""Hero Squad: a stand-in logo until the wordmark sheet (wordmarks-a.png) is delivered (12-11).

The Loot Knight pixel face and inks (build_loot_knight_art.word), "HERO" over "SQUAD" on the old logo's 152 x 98 canvas,
so LoadingScreen / CornerLogo keep their proportions; written at 4x nearest so pixi draws it crisp.
Replace with the delivered wordmark and delete this file then.
"""
from pathlib import Path

from PIL import Image

import build_loot_knight_art as lk

OUT = Path(__file__).resolve().parents[1] / 'static/assets/sprites/heroSquad/hud/logo_temp.png'
# the Loot Knight face has no Q
lk.GLYPHS.setdefault('Q', '01110/10001/10001/10001/10101/10010/01101')
logo = lk.blank((152, 98))
lk.word(logo, 'HERO', 6, 6)
lk.word(logo, 'SQUAD', 60, 5)
logo.resize((152 * 4, 98 * 4), Image.NEAREST).save(OUT, optimize=True)
print(OUT)
