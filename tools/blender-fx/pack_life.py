"""Atlases for the Blender-rendered life and light passes.

    python tools/blender-fx/pack_life.py <life dir> <light dir> <out dir>

  scarab / fish / jelly / moth   colour sprites, straight alpha, edges cleaned (no dark fringe from the film)
  sheen / dust                   white pixels whose alpha is the rendered luminance, so the game tints them
Writes life.json (frame size, grid, count, fps) and preview.png.
"""
import json, sys
from pathlib import Path
import numpy as np
from PIL import Image

LIFE, LIGHT, OUT = Path(sys.argv[1]), Path(sys.argv[2]), Path(sys.argv[3]); OUT.mkdir(parents=True, exist_ok=True)
COLOUR = {'scarab': dict(n=24, cols=6, fps=24), 'fish': dict(n=24, cols=6, fps=24), 'jelly': dict(n=32, cols=8, fps=20), 'moth': dict(n=12, cols=4, fps=30)}
LUMA = {'sheen': dict(n=24, cols=6, fps=40, gain=1.25), 'dust': dict(n=20, cols=5, fps=30, gain=1.35)}
meta, strips = {}, []
for name, s in COLOUR.items():
    frames = [Image.open(LIFE / f'{name}_{i:02d}.png').convert('RGBA') for i in range(s['n'])]
    w, h = frames[0].size; rows = -(-s['n'] // s['cols'])
    sheet = Image.new('RGBA', (w * s['cols'], h * rows))
    for i, f in enumerate(frames): sheet.paste(f, ((i % s['cols']) * w, (i // s['cols']) * h))
    sheet.save(OUT / f'{name}.webp', quality=90, method=6, exact=True)
    meta[name] = dict(frames=s['n'], cols=s['cols'], rows=rows, width=w, height=h, fps=s['fps'])
    strips.append((name, [frames[i] for i in range(0, s['n'], max(1, s['n'] // 8))][:8]))
for name, s in LUMA.items():
    frames = []
    for i in range(s['n']):
        a = np.asarray(Image.open(LIGHT / f'{name}_{i:02d}.png').convert('RGB'), dtype=np.float32) / 255
        light = np.clip(a.max(axis=2) * s['gain'], 0, 1)
        if name == 'dust':   # the render is lit lumps; dust is soft: blur it and keep it thin
            from scipy.ndimage import gaussian_filter
            light = np.clip(gaussian_filter(light, 5) * 0.8, 0, 1)
        rgba = np.zeros((*light.shape, 4), np.uint8); rgba[..., :3] = 255; rgba[..., 3] = np.round(light * 255)
        frames.append(Image.fromarray(rgba, 'RGBA'))
    w, h = frames[0].size; rows = -(-s['n'] // s['cols'])
    sheet = Image.new('RGBA', (w * s['cols'], h * rows))
    for i, f in enumerate(frames): sheet.paste(f, ((i % s['cols']) * w, (i // s['cols']) * h))
    sheet.save(OUT / f'{name}.webp', quality=88, method=6, exact=True)
    meta[name] = dict(frames=s['n'], cols=s['cols'], rows=rows, width=w, height=h, fps=s['fps'])
    strips.append((name, [frames[i] for i in range(0, s['n'], max(1, s['n'] // 8))][:8]))
(OUT / 'life.json').write_text(json.dumps(meta, indent=1))
W = max(sum(f.width for f in fs) for _, fs in strips); H = sum(fs[0].height for _, fs in strips)
sheet = Image.new('RGBA', (W, H), (24, 44, 58, 255)); y = 0
for _, fs in strips:
    x = 0
    for f in fs: sheet.alpha_composite(f, (x, y)); x += f.width
    y += fs[0].height
sheet.convert('RGB').save(OUT / 'preview.png')
print('packed', {p.name: p.stat().st_size // 1024 for p in OUT.glob('*.webp')})
