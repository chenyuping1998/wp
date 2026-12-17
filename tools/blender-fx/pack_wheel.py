"""Pack render_wheel.py's output for the game.

    python tools/blender-fx/pack_wheel.py <work dir> <wheel art dir> <out dir>

  wheel_relight.webp   4x3 of 384: the light under the needle, kept to a pool round the lamp (the raw relight
                       reaches the whole disc), luminance
  wheel_arcs.webp      6x4 of 300: one quadrant of coil arcs with glow
  wheel_strike.webp    8x2 of 200: the discharge onto the winning wedge, with glow
  wheel_flip{1,2,3}.webp  6x3 of 360, RGBA: the disc turning over to the next level (2.4 R across)
  wheel_needle_blur.webp  3 frames of 400, RGBA: the needle smeared by its own turning (12, 28 and 55 degrees of
                       trail, behind a clockwise needle), centred on its pivot, 1.485 R across
"""
import math, sys
from pathlib import Path
import numpy as np
from PIL import Image, ImageFilter

work, art, out = Path(sys.argv[1]), Path(sys.argv[2]), Path(sys.argv[3]); out.mkdir(parents=True, exist_ok=True)
GAME = sys.argv[4] if len(sys.argv) > 4 else 'volt'
# the effect colour baked in (electric cyan, sand gold, blood crimson), the needle's file, the arch art, and which
# painted parts of the arch glow (the neon tubes; the mummy's turquoise inlay; the count's red channel line)
TINT = {'volt': (0.8, 0.95, 1.0), 'mummy': (1.0, 0.8, 0.45), 'fang': (1.0, 0.25, 0.32)}[GAME]
NEEDLE = {'volt': 'needle.webp', 'mummy': 'needle.webp', 'fang': 'moon_needle.png'}[GAME]
ARCH = {'volt': 'arch_base.webp', 'mummy': 'arch_base.webp', 'fang': 'bat_arch.png'}[GAME]
SOFT = 1.0 if GAME == 'volt' else 1.8          # streams get a wider, softer glow than lightning


def L(p): return np.asarray(Image.open(p).convert('RGB')).astype(float) / 255


def blur(x, r): return np.asarray(Image.fromarray((np.clip(x, 0, 1) * 255).astype('uint8')).filter(ImageFilter.GaussianBlur(r))).astype(float) / 255


def glow(x): return np.clip((x + blur(x, 2 * SOFT) * 1.2 + blur(x, 6 * SOFT) * 0.8) * np.array(TINT), 0, 1)


def atlas(frames, cols, path, mode='RGB'):
    h, w = frames[0].shape[:2]; rows = (len(frames) + cols - 1) // cols; ch = frames[0].shape[2]
    sheet = np.zeros((rows * h, cols * w, ch))
    for i, f in enumerate(frames): sheet[(i // cols) * h:(i // cols + 1) * h, (i % cols) * w:(i % cols + 1) * w] = f
    Image.fromarray((np.clip(sheet, 0, 1) * 255).astype('uint8'), mode).save(path, quality=84, method=6)


SEG = math.tau / 12
fr = []
yy, xx = np.mgrid[0:384, 0:384]
for f in range(12):
    a = f / 12 * SEG; cx, cy = 192 + math.sin(a) * 0.55 * 192, 192 - math.cos(a) * 0.55 * 192
    pool = np.exp(-(((xx - cx) ** 2 + (yy - cy) ** 2) / (2 * (0.3 * 192) ** 2)))[..., None]
    fr.append(L(work / f'wheel/relight_{f:02d}.png') * pool)
peak = max(x.max() for x in fr); atlas([x / peak for x in fr], 4, out / 'wheel_relight.webp')
atlas([glow(L(work / f'wheel/arcs_{f:02d}.png')) for f in range(24)], 6, out / 'wheel_arcs.webp')
atlas([glow(L(work / f'wheel/strike_{f:02d}.png')) for f in range(16)], 8, out / 'wheel_strike.webp')
for lv in (1, 2, 3):
    frames = [np.asarray(Image.open(work / f'wheel/flip{lv}_{f:02d}.png').convert('RGBA').resize((360, 360), Image.LANCZOS)).astype(float) / 255 for f in range(18)]
    atlas(frames, 6, out / f'wheel_flip{lv}.webp', 'RGBA')

# needle smear: the needle (280x760, pivot at 140,620) on a square centred on the pivot, rotated back through its trail
needle = Image.open(art / NEEDLE).convert('RGBA'); S = 2 * 620
canvas = Image.new('RGBA', (S, S)); canvas.alpha_composite(needle, (620 - 140, 0))
blurs = []
for span in (12, 28, 55):
    acc = np.zeros((S, S, 4)); wsum = 0
    for i in range(48):
        u = i / 47; wgt = (1 - u) ** 1.6
        im = np.asarray(canvas.rotate(span * u, resample=Image.BICUBIC)).astype(float) / 255   # +angle = counter-clockwise = behind
        acc[..., :3] += im[..., :3] * im[..., 3:] * wgt; acc[..., 3] += im[..., 3] * wgt; wsum += wgt
    a = acc[..., 3:] / wsum; rgb = acc[..., :3] / np.maximum(acc[..., 3:], 1e-6)
    sm = np.concatenate([rgb, np.clip(a * 1.6, 0, 1)], 2)
    blurs.append(np.asarray(Image.fromarray((sm * 255).astype('uint8'), 'RGBA').resize((400, 400), Image.LANCZOS)).astype(float) / 255)
atlas(blurs, 3, out / 'wheel_needle_blur.webp', 'RGBA')
print('packed', sorted(p.name for p in out.glob('wheel_*')))


# ── the free-spins arch (render_wheel.py arch_*)
#   arch_relight.webp  6x4 of 400x215: the lamp's light, kept to a pool round it (RGB, keeps the copper warm)
#   arch_arcs.webp     6x4 of 304x175: one 45 degree sector of channel arcs, with glow
#   arch_tile.webp     8x2 of 240x160: lightning round the result tile
#   arch_plate.webp    8x2 of 256x256: the discharge ring round the plate (2.6 x the plate glass radius across)
#   arch_tubes.webp    the arch's neon tubes as a soft glow (400x215), for the power-up flicker
if (work / 'arch').exists():
    fr = []; yy, xx = np.mgrid[0:215, 0:400]
    for f in range(24):
        a = math.pi * (1 - f / 23); cx, cy = 200 + math.cos(a) * 6.55 * 25, 215 - math.sin(a) * 6.55 * 25
        pool = np.exp(-(((xx - cx) ** 2 + (yy - cy) ** 2) / (2 * 38.0 ** 2)))[..., None]
        fr.append(L(work / f'arch/relight_{f:02d}.png') * pool)
    peak = max(x.max() for x in fr); atlas([x / peak for x in fr], 6, out / 'arch_relight.webp')
    atlas([glow(L(work / f'arch/arcs_{f:02d}.png')) for f in range(24)], 6, out / 'arch_arcs.webp')
    atlas([glow(L(work / f'arch/tile_{f:02d}.png')) for f in range(16)], 8, out / 'arch_tile.webp')
    atlas([glow(L(work / f'arch/plate_{f:02d}.png')) for f in range(16)], 8, out / 'arch_plate.webp')
    a = np.asarray(Image.open(art / ARCH).convert('RGBA').resize((400, 215), Image.LANCZOS)).astype(float)
    if GAME == 'fang': tube = ((a[..., 0] > 140) & (a[..., 1] < 90) & (a[..., 3] > 128)).astype(float)
    else: tube = ((a[..., 1] > 150) & (a[..., 2] > 140) & (a[..., 0] < 130) & (a[..., 3] > 128)).astype(float)
    t = blur(np.repeat(tube[..., None], 3, 2), 1.2) + blur(np.repeat(tube[..., None], 3, 2), 5) * 1.5
    tube_tint = {'volt': (0.55, 1, 0.9), 'mummy': (0.45, 1, 0.85), 'fang': (1, 0.3, 0.38)}[GAME]
    Image.fromarray((np.clip(t / max(1e-6, t.max()) * np.array(tube_tint), 0, 1) * 255).astype('uint8')).save(out / 'arch_tubes.webp', quality=86, method=6)
    print('arch packed')
