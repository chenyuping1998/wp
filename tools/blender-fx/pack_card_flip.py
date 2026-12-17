"""Pack render_card_flip.py's (or, with --morph, render_card_morph.py's) frames into a Wild Alchemy reskin (2026-11-23):

    python tools/blender-fx/pack_card_flip.py <app dir> <work dir> [--morph]

--morph: 30 frames at 256 px on a 6x5 atlas as cardmorph_<h>.webp (the colour change that replaced the flip).

One 6x3 atlas per person card (18 frames of 224 px, 1.4 cells across, the card centred) into
<app>/static/assets/sprites/wildAlchemyFx/cardflip_<h1..h4>.webp (lossy q90: the PNGs were ~3 MB a game). The game's CardFlip.svelte cuts the frames
in the same order (row-major) and draws them COVER (1.4) cells wide.
"""
import sys
from pathlib import Path

from PIL import Image

app, work = Path(sys.argv[1]), Path(sys.argv[2])
MORPH = '--morph' in sys.argv
FRAMES, COLS, PX = (30 if MORPH else 18), 6, (256 if MORPH else 224)  # morph v2 (2026-11-25): 30 frames at 256 px
STEM = 'cardmorph' if MORPH else 'cardflip'
out_dir = app / 'static/assets/sprites/wildAlchemyFx'
out_dir.mkdir(parents=True, exist_ok=True)
total = 0
for h in ('h1', 'h2', 'h3', 'h4'):
    rows = (FRAMES + COLS - 1) // COLS
    atlas = Image.new('RGBA', (COLS * PX, rows * PX), (0, 0, 0, 0))
    for f in range(FRAMES):
        im = Image.open(work / h / f'f_{f:02d}.png').convert('RGBA')
        if im.size != (PX, PX):
            im = im.resize((PX, PX), Image.BILINEAR)
        atlas.paste(im, ((f % COLS) * PX, (f // COLS) * PX))
    (out_dir / f'{STEM}_{h}.png').unlink(missing_ok=True)
    dst = out_dir / f'{STEM}_{h}.webp'
    atlas.save(dst, 'WEBP', quality=90, method=6)
    total += dst.stat().st_size
    print(dst.name, atlas.size, f'{dst.stat().st_size / 1024:.0f} KB')
print(f'total {total / 1024:.0f} KB')
