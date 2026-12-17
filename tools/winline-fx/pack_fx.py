"""Bloom and atlases for the win-line FX rendered by render_fx.py.

    python tools/winline-fx/pack_fx.py <raw dir> <out dir>

Each sequence becomes two atlases of white pixels whose alpha is the light:
  *_core.webp  the sharp, white-hot geometry (drawn untinted, on top)
  *_glow.webp  its bloom, two blur radii (drawn under it in the theme colour)
so one render serves every theme. The beam bloom wraps in x, so the strip still tiles.
Also writes fx.json (frame size, grid, count, fps) and preview.png on a dark ground in four theme colours.
"""
import json, sys
from pathlib import Path
import numpy as np
from PIL import Image
from scipy.ndimage import gaussian_filter

RAW, OUT = Path(sys.argv[1]), Path(sys.argv[2]); OUT.mkdir(parents=True, exist_ok=True)
SEQ = {'beam': dict(n=16, cols=4, fps=24, wrap=True, blur=(5, 14)), 'strike': dict(n=18, cols=6, fps=30, wrap=False, blur=(4, 12)), 'orb': dict(n=16, cols=4, fps=20, wrap=False, blur=(3, 9))}
meta, frames = {}, {}
for name, s in SEQ.items():
    core, glow = [], []
    for i in range(s['n']):
        a = np.asarray(Image.open(RAW / f'{name}_{i:02d}.png').convert('RGBA'), dtype=np.float32) / 255
        light = np.clip(a[..., :3].max(axis=2) * a[..., 3], 0, 1)        # white emission: light = brightness x coverage
        mode = ('nearest', 'wrap') if s['wrap'] else 'constant'
        bloom = 0.9 * gaussian_filter(light, s['blur'][0], mode=mode) + 1.5 * gaussian_filter(light, s['blur'][1], mode=mode)
        core.append(light); glow.append(np.clip(bloom, 0, 1))
    h, w = core[0].shape; cols = s['cols']; rows = -(-s['n'] // cols)
    for kind, seq in (('core', core), ('glow', glow)):
        sheet = np.zeros((rows * h, cols * w, 4), np.uint8); sheet[..., :3] = 255
        for i, f in enumerate(seq):
            sheet[(i // cols) * h:(i // cols + 1) * h, (i % cols) * w:(i % cols + 1) * w, 3] = np.round(f * 255)
        Image.fromarray(sheet, 'RGBA').save(OUT / f'{name}_{kind}.webp', lossless=False, quality=88, method=6, exact=True)
    meta[name] = dict(frames=s['n'], cols=cols, rows=rows, width=w, height=h, fps=s['fps'])
    frames[name] = (core, glow)
    print(name, w, h, 'peak core', round(float(max(f.max() for f in core)), 2), 'peak glow', round(float(max(f.max() for f in glow)), 2))
(OUT / 'fx.json').write_text(json.dumps(meta, indent=1))

# preview: every theme colour, three moments of each sequence, the beam tiled twice to show the seam
THEMES = {'volt': (79, 240, 200), 'mummy': (255, 196, 72), 'fang': (232, 60, 92), 'octo': (92, 255, 176)}
W, H = 1840, 420
sheet = Image.new('RGB', (W, H * len(THEMES)), (14, 20, 28))
canvas = (np.asarray(sheet, dtype=np.float32) / 255).copy()
def add(y, x, light, colour):
    h, w = light.shape
    canvas[y:y + h, x:x + w] += light[..., None] * (np.array(colour, np.float32) / 255)
def both(y, x, name, i, colour, tile=1):
    core, glow = frames[name][0][i], frames[name][1][i]
    add(y, x, np.tile(glow, (1, tile)), colour); add(y, x, np.tile(core, (1, tile)), (255, 255, 255))
for row, (theme, colour) in enumerate(THEMES.items()):
    y0 = row * H + 12
    for k, i in enumerate((0, 5, 10)): both(y0 + k * 132, 10, 'beam', i, colour, 1)
    for k, i in enumerate((1, 3, 6, 10)): both(y0, 540 + k * 262, 'strike', i, colour)
    for k, i in enumerate((0, 4, 8, 12)): both(y0 + 270, 540 + k * 140, 'orb', i, colour)
    both(y0 + 270, 1140, 'beam', 3, colour, 1)        # the seam: one tile ...
    add(y0 + 270, 1140 + 512, frames['beam'][1][3][:, :180], colour); add(y0 + 270, 1140 + 512, frames['beam'][0][3][:, :180], (255, 255, 255))   # ... and the start of the next
Image.fromarray((np.clip(canvas, 0, 1) * 255).astype(np.uint8)).save(OUT / 'preview.png')
print('packed', sorted(p.name for p in OUT.iterdir()), sum(p.stat().st_size for p in OUT.glob('*.webp')) // 1024, 'KB')
