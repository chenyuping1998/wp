"""Contact sheet of rendered symbol acts: python tools/blender-fx/sheet_acts.py <frames dir> <out.png> <name> ..."""
import sys
from PIL import Image
D, OUT, NAMES = sys.argv[1], sys.argv[2], sys.argv[3:]
STEP = 2
rows = [[Image.open(f'{D}/{n}_{i:02d}.png').convert('RGBA') for i in range(1, 36, STEP)] for n in NAMES]
s = Image.new('RGBA', (192 * 18, 192 * len(rows)), (30, 40, 50, 255))
for r, row in enumerate(rows):
    for c, im in enumerate(row): s.alpha_composite(im, (c * 192, r * 192))
s.convert('RGB').save(OUT); print(s.size)
