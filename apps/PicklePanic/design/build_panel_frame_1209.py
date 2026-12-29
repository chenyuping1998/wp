"""Painted frame for the HTML panels (buy menu + confirm, pay table, rules, settings, auto spin, bet list), 2026-12-09.
Stone 「面板＋背景都改」: every panel hangs in the game's own reel housing, as Sumo Monkey's do (11-24, passed review
12-03). Only the game's painted parts, no new generated art:
  ui/panel_frame.webp   the reel housing (pickle/frame.webp) cropped to its outer ink and halved: olive tin with purple
                       hazard stripes, torn tape, a bolt in each corner and the mustard inner rim. A CSS border-image
                       (slice 86, Modals.svelte), so the panels are the same tin as the board.
    /Applications/anaconda3/bin/python3 design/build_panel_frame_1209.py"""
from pathlib import Path
from PIL import Image

APP = Path(__file__).resolve().parents[1]
SRC = APP / 'static/assets/pickle/frame.webp'
OUT = APP / 'static/assets/pickle/ui/panel_frame.webp'
frame = Image.open(SRC).convert('RGBA')
# outer ink 19..1265 x 41..1245 (the housing leans a little); the band is 129-148 px, the inner ink ends at 167
edge = frame.crop((19, 41, 1267, 1247))
edge.resize((edge.width // 2, edge.height // 2), Image.LANCZOS).save(OUT, quality=90, method=6)
print(OUT, edge.width // 2, edge.height // 2)
