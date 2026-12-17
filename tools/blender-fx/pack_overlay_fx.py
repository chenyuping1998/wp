"""Pack render_overlay_fx.py's frames (glow, 6x6 atlas of 192 px, add-blended over the symbol, 1.25 cells across).

    python tools/blender-fx/pack_overlay_fx.py <frames dir> <out dir> <names...> [--circuit <symbol png> <name>]

--circuit: the Go Bananeon bananas' power-up, made from the painting itself: the cyan circuit traces on the bunch
light up in a wave from the stem out to the tips, twice (on the hit and on the hop). No geometry is invented, so
this one is done here rather than in Blender.
"""
import sys, math
from pathlib import Path
import numpy as np
from PIL import Image, ImageFilter

args = sys.argv[1:]
circuit = None
if '--circuit' in args:
    i = args.index('--circuit'); circuit = (args[i + 1], args[i + 2]); args = args[:i]
src, out, names = Path(args[0]), Path(args[1]), args[2:]
out.mkdir(parents=True, exist_ok=True)


def blur(x, r): return np.asarray(Image.fromarray((np.clip(x, 0, 1) * 255).astype('uint8')).filter(ImageFilter.GaussianBlur(r))).astype(float) / 255


def glow(x): return np.clip(x + blur(x, 3) * 1.3 + blur(x, 8) * 0.8, 0, 1)


def atlas(frames, path):
    sheet = np.zeros((6 * 192, 6 * 192, 3))
    for i, f in enumerate(frames[:36]): sheet[(i // 6) * 192:(i // 6 + 1) * 192, (i % 6) * 192:(i % 6 + 1) * 192] = f
    Image.fromarray((np.clip(sheet, 0, 1) * 255).astype('uint8')).save(path, quality=84, method=6)


for n in names:
    atlas([glow(np.asarray(Image.open(src / f'{n}_{f:02d}.png').convert('RGB')).astype(float) / 255) for f in range(36)], out / f'overlay_{n}.webp')
    print('packed', n)

if circuit:
    art = Image.open(circuit[0]).convert('RGBA').resize((154, 154), Image.LANCZOS)
    a = np.asarray(art).astype(float); R, G, B, A = a[..., 0], a[..., 1], a[..., 2], a[..., 3]
    trace = ((B > 170) & (G > 150) & (R < 140) & (A > 128)).astype(float)
    trace = blur(np.repeat(trace[..., None], 3, 2), 0.6)[..., 0]
    yy, xx = np.mgrid[0:154, 0:154]
    ys, xs = np.nonzero(trace > 0.3)
    ox, oy = (xs.max(), ys.min()) if len(xs) else (120, 20)            # the stem end of the bunch (upper right)
    d = np.hypot(xx - ox, yy - oy); d = d / d.max()
    frames = []
    for f in range(36):
        t = f / 24 * 1000; v = np.zeros((154, 154))
        for start in (260, 860):
            u = (t - start) / 420
            if -0.2 < u < 1.4: v = np.maximum(v, np.exp(-((d - u) / 0.12) ** 2) * (1 if u < 1 else max(0, 1.4 - u) / 0.4))
        lit = trace * v
        col = np.stack([lit * 0.45, lit * 0.95, lit * 1.0], 2)
        canvas = np.zeros((192, 192, 3)); canvas[19:173, 19:173] = col
        frames.append(glow(canvas * 1.4))
    atlas(frames, out / f'overlay_{circuit[1]}.webp'); print('circuit', circuit[1], int(trace.sum()), 'trace px')
