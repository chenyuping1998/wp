"""Key the picked Codex burst / glint (delivery/burst-a.png, glint-a.png) and write the game sprites:
static/assets/sprites/staticShiftUi1206/win_burst.png (512) and win_glint.png (256), trimmed square, centred.
    /Applications/anaconda3/bin/python3 design/中獎光芒_20261206/install.py
"""
import sys
from pathlib import Path
import numpy as np
from PIL import Image
sys.path.insert(0, '/Users/stone/stake-engine/wp/.claude/skills/game-reskin/scripts')
from frame_anim import key
HERE = Path(__file__).resolve().parent
OUT = HERE.parents[1] / 'static/assets/sprites/staticShiftUi1206'
for src, name, size in (('burst-a', 'win_burst', 512), ('glint-a', 'win_glint', 256)):
    a = key(str(HERE / 'delivery' / f'{src}.png'))
    al = a[..., 3]; ys, xs = np.nonzero(al > 20)
    cy, cx = (ys.min() + ys.max()) / 2, (xs.min() + xs.max()) / 2
    r = max(ys.max() - ys.min(), xs.max() - xs.min()) / 2 + 6
    im = Image.fromarray(a).crop((int(cx - r), int(cy - r), int(cx + r), int(cy + r)))
    im = im.convert('RGBa').resize((size, size), Image.LANCZOS).convert('RGBA')
    px = np.asarray(im).astype(int); mag = (px[..., 0] > px[..., 1] + 40) & (px[..., 2] > px[..., 1] + 15) & (px[..., 3] > 0)
    im.save(OUT / f'{name}.png', optimize=True)
    print(name, im.size, 'magenta-ish px', int(mag.sum()))
