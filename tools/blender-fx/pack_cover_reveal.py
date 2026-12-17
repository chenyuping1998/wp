"""Pack render_cover_reveal.py's frames into a Wild Alchemy reskin (2026-11-27):

    python tools/blender-fx/pack_cover_reveal.py <app dir> <work dir> <style>

curtain -> drape_open.webp          16 frames, 256 px  (Gallery Night)
shield  -> shield_fling_1..3.webp   16 frames, 384 px  (Fjord Saga)
splash  -> paint_splash.webp        14 frames, 320 px  (Spray Monkey)
splat   -> paint_splat.webp         16 frames, 256 px  (Spray Monkey's cover, white: tinted in game)
puff    -> land_puff.webp           14 frames, 288 px  (Gallery Night / Fjord Saga landing, white: tinted in game)

Row-major on a 4-column atlas, lossy WebP q90, into <app>/static/assets/sprites/wildAlchemyFx. The game's
FxSheet.svelte cuts the frames in the same order. Delete the work dir afterwards (render frames are not kept).
"""
import sys
from pathlib import Path

from PIL import Image

app, work, style = Path(sys.argv[1]), Path(sys.argv[2]), sys.argv[3]
COLS = 4
jobs = {
    'curtain': [('curtain', 'drape_open', 16, 256)],
    'shield': [(f'shield{n}', f'shield_fling_{n}', 16, 384) for n in (1, 2, 3)],
    'splash': [('splash', 'paint_splash', 14, 320)],
    'splat': [('splat', 'paint_splat', 16, 256)],
    'puff': [('puff', 'land_puff', 14, 288)],
    'toonsmoke': [('toonsmoke', 'toon_smoke', 16, 256)],
}[style]
out_dir = app / 'static/assets/sprites/wildAlchemyFx'
for src, stem, frames, px in jobs:
    rows = (frames + COLS - 1) // COLS
    atlas = Image.new('RGBA', (COLS * px, rows * px), (0, 0, 0, 0))
    for f in range(frames):
        im = Image.open(work / src / f'f_{f:02d}.png').convert('RGBA')
        if im.size != (px, px):
            im = im.resize((px, px), Image.LANCZOS)
        atlas.paste(im, ((f % COLS) * px, (f // COLS) * px))
    dst = out_dir / f'{stem}.webp'
    atlas.save(dst, 'WEBP', quality=90, method=6)
    print(dst.name, atlas.size, f'{dst.stat().st_size / 1024:.0f} KB')
