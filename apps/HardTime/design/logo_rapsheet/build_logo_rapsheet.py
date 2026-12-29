"""The game's title art, RAP SHEET (2026-12-23; HARD TIME before that: Orbis already has a game of that name on Stake, house-rules G7).
Same letters, sizes, line and painted metal as the old one (generate_hard_time_art.py + texture_flat_ui.py), same 1200x520 canvas and ink box
(the line's ends: 20%..80%, letters down to 74.4%), so every place that measures the logo (src/game/logoArt.ts) is unchanged.
    /Applications/anaconda3/bin/python3 design/logo_rapsheet/build_logo_rapsheet.py [--write]
Without --write only the preview beside this file is made."""
import sys
from pathlib import Path
from PIL import Image, ImageDraw
HERE = Path(__file__).resolve().parent; sys.path.insert(0, str(HERE.parent))
import generate_hard_time_art as art, texture_flat_ui as tex
FLAT = tex.BACKUP / 'hardTimeBrand/logo.png'; LIVE = tex.SPRITES / 'hardTimeBrand/logo.png'
logo = art.title_logo(); logo.save(HERE / 'logo_rap_sheet_flat.png', optimize=True)
logo.save(FLAT, optimize=True)                               # texture_flat_ui always paints from the flat drawing kept here
out = tex.texture(LIVE, tex.load_sources()); out.save(HERE / 'logo_rap_sheet.png', optimize=True)
if '--write' in sys.argv: out.save(LIVE, optimize=True)
old = Image.open(HERE / 'logo_hard_time.png').convert('RGBA'); W = Image.new('RGB', (1840, 1010), (0, 0, 0)); d = ImageDraw.Draw(W)
for i, bg in enumerate(((22, 20, 17), (226, 218, 200))):
    d.rectangle((0, i * 505, 1840, i * 505 + 500), fill=bg)
    for j, im in enumerate((old, out)): c = im.crop((200, 0, 1000, 420)); W.paste(c, (20 + j * 760, i * 505 + 40), c)
    for k, w in enumerate((180, 260)): s = out.resize((w, round(w * 520 / 1200)), Image.LANCZOS); W.paste(s, (1560, i * 505 + 60 + k * 130), s)
W.save(HERE / 'preview.png'); print('ink', out.getbbox(), 'old', old.getbbox(), 'written' if '--write' in sys.argv else 'preview only')
