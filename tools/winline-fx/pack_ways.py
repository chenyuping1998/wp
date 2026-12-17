"""Bloom and atlases for render_ways.py's sequences, in the same format as pack_fx.py (white core + bloom glow,
alpha = light; the game tints the glow per theme).

    python tools/winline-fx/pack_ways.py <raw dir> <out dir>

Writes <name>_core.webp / <name>_glow.webp, ways.json (frame size, grid, count, fps, loop) and preview.png in four
theme colours.
"""
import json, sys
from pathlib import Path
import numpy as np
from PIL import Image
from scipy.ndimage import gaussian_filter

RAW, OUT = Path(sys.argv[1]), Path(sys.argv[2]); OUT.mkdir(parents=True, exist_ok=True)
SEQ = {
    'pillar': dict(n=20, cols=10, fps=30, loop=False, wrap=False, blur=(4, 12)),
    'bloom': dict(n=18, cols=6, fps=30, loop=False, wrap=False, blur=(5, 14)),
    'pulse': dict(n=16, cols=4, fps=24, loop=True, wrap=True, blur=(3, 8)),
    'flare': dict(n=18, cols=3, fps=30, loop=False, wrap=False, blur=(4, 12)),
}
meta, previews = {}, []
for name, s in SEQ.items():
    core, glow = [], []
    for i in range(s['n']):
        a = np.asarray(Image.open(RAW / f'{name}_{i:02d}.png').convert('RGBA'), dtype=np.float32) / 255
        light = np.clip(a[..., :3].max(axis=2) * a[..., 3], 0, 1)
        mode = 'wrap' if s['wrap'] else 'constant'
        soft = gaussian_filter(light, 1.2, mode=mode)                      # the core is soft too: no hard edges
        bloom = 0.9 * gaussian_filter(light, s['blur'][0], mode=mode) + 1.4 * gaussian_filter(light, s['blur'][1], mode=mode)
        core.append(np.clip(soft, 0, 1)); glow.append(np.clip(bloom, 0, 1))
    h, w = core[0].shape; cols = s['cols']; rows = -(-s['n'] // cols)
    for kind, seq in (('core', core), ('glow', glow)):
        sheet = np.zeros((rows * h, cols * w, 4), np.uint8); sheet[..., :3] = 255
        for i, fr in enumerate(seq):
            r, c = divmod(i, cols); sheet[r * h:(r + 1) * h, c * w:(c + 1) * w, 3] = (fr * 255).astype(np.uint8)
        Image.fromarray(sheet).save(OUT / f'{name}_{kind}.webp', quality=82, method=4)
    meta[name] = dict(frames=s['n'], cols=cols, rows=rows, width=w, height=h, fps=s['fps'], loop=s['loop'])
    previews.append((name, core, glow))
(OUT / 'ways.json').write_text(json.dumps(meta, indent=1))
# preview: a mid frame of each, in four theme colours
tints = [(79, 240, 200), (255, 196, 72), (232, 60, 92), (150, 120, 255)]
cells = []
for name, core, glow in previews:
    fr = len(core) // 3
    for t in tints:
        g, c = glow[fr], core[fr]
        rgb = np.zeros(g.shape + (3,)); rgb += np.array([18, 20, 28]) / 255
        rgb = rgb * (1 - g[..., None]) + np.array(t) / 255 * g[..., None]
        rgb = rgb * (1 - c[..., None]) + c[..., None]
        im = Image.fromarray((np.clip(rgb, 0, 1) * 255).astype(np.uint8)); im.thumbnail((200, 200)); cells.append(im)
W = 200; prev = Image.new('RGB', (W * 4, W * len(previews)), (18, 20, 28))
for i, im in enumerate(cells): prev.paste(im, ((i % 4) * W + (W - im.width) // 2, (i // 4) * W + (W - im.height) // 2))
prev.save(OUT / 'preview.png')
print(json.dumps(meta))
