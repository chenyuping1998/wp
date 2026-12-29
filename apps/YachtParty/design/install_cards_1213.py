"""Ahoy Sweetheart, 12-13 review fix (Low quality assets): install the picked cards, panels, wipes, big-win plates
and ribbon of art order new-games/yacht-party/art/2026-12-13-cards-transitions (keyed by its tools/key_batch.py)
into static/assets/yacht/ui/ as webp, trimmed to the drawing and sized for their largest use on screen.

usage: /Applications/anaconda3/bin/python3 -I design/install_cards_1213.py [name ...]   (no names = all)
"""
import json
import sys
from pathlib import Path

from PIL import Image

ART = Path('/Users/stone/stake-engine/new-games/yacht-party/art/2026-12-13-cards-transitions/keyed')
OUT = Path(__file__).resolve().parent.parent / 'static/assets/yacht/ui'

# key: (picked delivery, size (w, h) or width only, trim to the drawing?)
PICKS = {
    'ypIntroFg': ('intro-fg-b', (720, 482), True),
    'ypIntroHosts': ('intro-hosts-a', (720, 482), True),
    'ypIntroBonus': ('intro-bonus-b', (720, 482), True),
    'ypPanelFg': ('panel-fg-b', 1200, True),
    'ypPanelBonus': ('panel-bonus-b', 1200, True),
    # the transition walls: the whole canvas (opaque in its middle 80 %, the code keeps it >= 1.3 x the screen)
    # flattened onto the clouds' cream (opaque everywhere: a key hole in the middle would show the swap) at the
    # drawn size (feature-only memory; drawn at 1.36 x cover it is already ~1.7 x on a 1920 screen)
    'ypWipeInto': ('wipe-into-a', (1536, 1024), 'flat'),
    'ypWipeBack': ('wipe-back-b', (1536, 1024), 'flat'),
    # the big-win plates (same keys, now webp): 2000 wide, each its own height (one family, growing by tier)
    'ypWinTier2': ('win-big-a', 2000, True),
    'ypWinTier3': ('win-super-b', 2000, True),
    'ypWinTier4': ('win-mega-a', 2000, True),
    'ypWinTier5': ('win-epic-b', 2000, True),
    # the title ribbons: the two drawn on ribbon-a (box x, y, w, h on the keyed canvas)
    'ypRibbonCoral': ('ribbon-a@29,169,1478,223', 1000, True),
    'ypRibbonTeal': ('ribbon-a@29,635,1478,223', 1000, True),
}


def trim(im: Image.Image, pad: int = 2) -> Image.Image:
    box = im.getchannel('A').point(lambda v: 255 if v > 8 else 0).getbbox()
    x0, y0, x1, y1 = box
    return im.crop((max(0, x0 - pad), max(0, y0 - pad), min(im.width, x1 + pad), min(im.height, y1 + pad)))


def main() -> None:
    only = set(sys.argv[1:])
    log = {}
    for key, (src, size, cut) in PICKS.items():
        if only and key not in only:
            continue
        name, _, box = src.partition('@')
        im = Image.open(ART / f'{name}.png').convert('RGBA')
        if box:
            x, y, w, h = map(int, box.split(','))
            im = im.crop((x - 4, y - 4, x + w + 4, y + h + 4))
        if cut == 'flat':
            bg = Image.new('RGBA', im.size, (250, 244, 230, 255))
            bg.alpha_composite(im)
            im = bg.convert('RGB')
        elif cut:
            im = trim(im)
        if isinstance(size, int):
            size = (size, round(size * im.height / im.width))
        out = im.resize(size, Image.LANCZOS)
        OUT.mkdir(parents=True, exist_ok=True)
        out.save(OUT / f'{key}.webp', 'WEBP', quality=90, method=6)
        log[key] = {'from': src, 'size': list(size), 'trimmed_from': [im.width, im.height], 'kb': round((OUT / f'{key}.webp').stat().st_size / 1024)}
        print(key, log[key])
    rec = Path(__file__).resolve().parent / 'art_cards_1213.json'
    old = json.loads(rec.read_text()) if rec.exists() else {}
    old.update(log)
    rec.write_text(json.dumps(old, indent=1))


main()
