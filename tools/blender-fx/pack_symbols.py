"""Atlases for the symbol win animations rendered by render_symbol.py.

    python tools/blender-fx/pack_symbols.py <frames dir> <out dir> <name> [<name> ...]
    python tools/blender-fx/pack_symbols.py --idle <frames dir> <out dir> <name> ...   (24-frame idle acts, <name>_idle.webp)

One 6x6 atlas of 192 px frames per symbol (<name>_win.webp), plus a contact sheet (preview.png).
"""
import sys
from pathlib import Path
from PIL import Image
IDLE = '--idle' in sys.argv
argv = [a for a in sys.argv[1:] if a != '--idle']
SRC, OUT, NAMES = Path(argv[0]), Path(argv[1]), argv[2:]
COUNT, SUFFIX = (24, 'idle') if IDLE else (36, 'win')
OUT.mkdir(parents=True, exist_ok=True)
rows = []
for name in NAMES:
    frames = [Image.open(SRC / (f'{name}_idle_{i:02d}.png' if IDLE else f'{name}_{i:02d}.png')).convert('RGBA') for i in range(COUNT)]
    w, h = frames[0].size
    sheet = Image.new('RGBA', (w * 6, h * (COUNT // 6)))
    for i, f in enumerate(frames): sheet.paste(f, ((i % 6) * w, (i // 6) * h))
    sheet.save(OUT / f'{name}_{SUFFIX}.webp', quality=88, method=6, exact=True)
    rows.append([frames[i] for i in range(0, COUNT, 2)][:12])
    print(name, (OUT / f'{name}_{SUFFIX}.webp').stat().st_size // 1024, 'KB')
w, h = rows[0][0].size
prev = Image.new('RGBA', (w * 12, h * len(rows)), (30, 40, 50, 255))
for r, row in enumerate(rows):
    for c, f in enumerate(row): prev.alpha_composite(f, (c * w, r * h))
prev.convert('RGB').save(OUT / 'preview.png')
