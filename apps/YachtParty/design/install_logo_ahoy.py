"""Ahoy Sweetheart logo (2026-12-10): the game was renamed from Starboard Sweetheart (Stone 12-10: the first word was
too long; Ahoy picked from four 4-letter words, each with 0 hits in Stake's 17,267-game sitemap of 12-10, house rule G7).

The new logo is Codex's redraw of the batch-B pennant with the new words (art/2026-12-10-logo-ahoy, candidate a, Stone
12-10), keyed with batch B's key_batch.py. Its pennant box matches the old one (1736x717 against 1735x716), so it is
fitted exactly as install_batch_b.py fitted logo-b: crop to the ink, fit 1180x440, centre on 1200x450.

Writes static/assets/yacht/ypLogo.png and the HTML boot splash's copy static/assets/yacht/boot/ypLogoBoot.webp (800x300,
LANCZOS, WebP quality 88 method 6: the recipe that reproduces the 12-08 file byte for byte from the old ypLogo).
favicon.png (the life ring cut from the old logo) is kept: the ring is the same drawing and carries no lettering.

  /Applications/anaconda3/bin/python3 -I design/install_logo_ahoy.py
"""
import hashlib
import json
from pathlib import Path

from PIL import Image

APP = Path(__file__).resolve().parents[1]
ROOT = APP.parents[2]
SRC = ROOT / 'new-games/yacht-party/art/2026-12-10-logo-ahoy/keyed/logo-ahoy-a.png'
OUT = APP / 'static/assets/yacht'
REC = APP / 'design/logo_ahoy_installed.json'

logo = Image.open(SRC).convert('RGBA')
logo = logo.crop(logo.getchannel('A').point(lambda v: 255 if v > 20 else 0).getbbox())
s = min(1180 / logo.width, 440 / logo.height)
logo = logo.resize((round(logo.width * s), round(logo.height * s)), Image.LANCZOS)
canvas = Image.new('RGBA', (1200, 450), (0, 0, 0, 0))
canvas.alpha_composite(logo, ((1200 - logo.width) // 2, (450 - logo.height) // 2))
p = OUT / 'ypLogo.png'
canvas.save(p, optimize=True)
boot = OUT / 'boot/ypLogoBoot.webp'
canvas.resize((800, 300), Image.LANCZOS).save(boot, 'WEBP', quality=88, method=6)

sha = lambda f: hashlib.sha256(f.read_bytes()).hexdigest()[:16]
rec = {
    'ypLogo.png': {'sha': sha(p), 'from': str(SRC.relative_to(ROOT)), 'source_sha': sha(SRC), 'size': [1200, 450]},
    'boot/ypLogoBoot.webp': {'sha': sha(boot), 'from': 'ypLogo.png 800x300 webp q88 m6', 'size': [800, 300]},
}
REC.write_text(json.dumps(rec, indent=1) + '\n')
print(json.dumps(rec, indent=1))
