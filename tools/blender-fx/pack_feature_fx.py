"""Pack render_feature_fx.py's output: tint (electric cyan / sand gold / crimson), glow, atlas.

    python tools/blender-fx/pack_feature_fx.py <work dir> <game> <out dir>

  fx_tease.webp   6x4 of 135x486, one reel column (1.5 x 5.4 cells), add-blended
  fx_bigwin.webp  6x4 of 320x320, behind the big-win plaque (2.2 effect radii across), add-blended
"""
import sys
from pathlib import Path
import numpy as np
from PIL import Image, ImageFilter

work, game, out = Path(sys.argv[1]), sys.argv[2], Path(sys.argv[3]); out.mkdir(parents=True, exist_ok=True)
TINT = {'volt': (0.8, 0.95, 1.0), 'mummy': (1.0, 0.8, 0.45), 'fang': (1.0, 0.25, 0.32), 'neon': (1, 1, 1), 'alchemy': (0.42, 1.0, 0.62)}[game]
SOFT = 1.0 if game == 'volt' else 1.8


def L(p): return np.asarray(Image.open(p).convert('RGB')).astype(float) / 255


def blur(x, r): return np.asarray(Image.fromarray((np.clip(x, 0, 1) * 255).astype('uint8')).filter(ImageFilter.GaussianBlur(r))).astype(float) / 255


def glow(x):
    g = x + blur(x, 2 * SOFT) * 1.2 + blur(x, 6 * SOFT) * 0.8
    if game == 'neon':     # cyan on the left, magenta on the right, white-hot cores
        h, w = g.shape[:2]; u = np.linspace(0, 1, w)[None, :, None]
        col = (1 - u) * np.array([0.35, 0.9, 1.0]) + u * np.array([1.0, 0.25, 0.82])
        return np.clip(g * col + np.clip(x - 0.6, 0, 1) * 0.6, 0, 1)
    return np.clip(g * np.array(TINT), 0, 1)


def atlas(frames, cols, path):
    h, w = frames[0].shape[:2]; rows = (len(frames) + cols - 1) // cols
    sheet = np.zeros((rows * h, cols * w, 3))
    for i, f in enumerate(frames): sheet[(i // cols) * h:(i // cols + 1) * h, (i % cols) * w:(i % cols + 1) * w] = f
    Image.fromarray((np.clip(sheet, 0, 1) * 255).astype('uint8')).save(path, quality=84, method=6)


src = work / game / 'feature'
atlas([glow(L(src / f'tease_{f:02d}.png')) for f in range(24)], 6, out / 'fx_tease.webp')
atlas([glow(L(src / f'bigwin_{f:02d}.png')) for f in range(24)], 6, out / 'fx_bigwin.webp')
print(game, 'packed')
