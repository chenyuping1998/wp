"""The win-ways brush stroke's texture (2026-11-23, Stake: "The line win animations are too simple").

    python design/build_win_brush.py        (system Python: numpy, Pillow)

A ways win has no line, so WinInk.svelte writes ONE calligraphy stroke through the paying symbol's cells, reel by
reel, in gold ink with a thin ink keyline (the teahouse's own two materials: the ink-line print and the gold leaf on
its signboards). This draws the stroke's material, left (where the brush touches down, loaded) to right (where it runs
dry): ~40 bristles, each its own weight and wobble, breaking into dry-brush gaps (飛白) over the last third. The mesh
gives the width profile (touch-down, pressure at each cell, the flick off); this gives the grain along it.

Out: static/assets/sprites/jadeWin/brush.png, 1024 x 64, white grain (RGB is the shading the tint multiplies, A the
bristle mask). Deterministic (fixed seed).
"""
from pathlib import Path
import numpy as np
from PIL import Image, ImageFilter

W, H = 1024, 64
rng = np.random.default_rng(23)
x = np.arange(W) / (W - 1)


def noise1d(n_knots, amp=1.0):
    """smooth 1-D noise along the stroke (white noise blurred to ~W/n_knots, normalised)"""
    sigma = W / n_knots / 2.2
    k = np.arange(-int(sigma * 3) - 1, int(sigma * 3) + 2)
    g = np.exp(-0.5 * (k / max(sigma, 0.5)) ** 2); g /= g.sum()
    raw = rng.normal(0, 1, W + 2 * len(k))
    sm = np.convolve(raw, g, mode='same')[len(k):len(k) + W]
    return sm / (sm.std() + 1e-6) * amp


alpha = np.zeros((H, W), np.float32)
shade = np.zeros((H, W), np.float32)
yy = np.arange(H)[:, None].astype(np.float32)
centre = H / 2 + noise1d(9, 1.2)                   # the whole stroke wanders a little
half = 19 + noise1d(13, 1.4)                        # the band's half-height
for b in range(42):
    off = rng.uniform(-1, 1) ** 1 * 0.92           # where across the band this bristle runs
    yb = centre + off * half + noise1d(17, 0.7)
    thick = rng.uniform(0.9, 2.6) * (1.25 - 0.5 * abs(off))
    weight = rng.uniform(0.55, 1.0) * (1.1 - 0.35 * abs(off))
    # ink runs out toward the tail: each bristle breaks where its own noise falls under a rising threshold,
    # the outer bristles first
    dry = np.clip((x - (0.5 - 0.18 * abs(off))) / 0.5, 0, 1) ** 1.3
    grain = noise1d(70, 1.0) + 0.6 * noise1d(220, 1.0)
    u = np.clip((grain + 1.5 - 3.4 * dry) / 1.4, 0, 1)
    keep = u * u * (3 - 2 * u)
    d = np.abs(yy - yb[None, :])
    # a bristle running dry thins to a point before it breaks, so every gap is a tapered streak
    t = (thick * (0.25 + 0.75 * keep))[None, :]
    line = np.clip(t - d + 0.7, 0, 1) * (weight * np.minimum(1, keep * 1.6))[None, :]
    lit = rng.uniform(0.78, 1.0) if rng.random() < 0.3 else rng.uniform(0.55, 0.8)
    shade = shade * (1 - line) + lit * line
    alpha = 1 - (1 - alpha) * (1 - line)

# the band is solid at the loaded end and opens into bristles only toward the tail
body = np.clip(1 - np.abs(yy - centre[None, :]) / (half[None, :] * 0.86), 0, 1) ** 0.35
body *= np.clip(1 - (x[None, :] - 0.08) / 0.62, 0, 1) ** 0.8
shade = np.where(alpha < 0.05, 0.7, shade)
shade = shade * (1 - body * 0.4) + (0.7 + 0.1 * body) * body * 0.4
alpha = 1 - (1 - alpha) * (1 - body * 0.9)
# a soft wet sheen along the upper third, the light catching the gold
sheen = np.exp(-((yy - (centre - half * 0.35)[None, :]) / 4.5) ** 2) * (0.35 + 0.25 * noise1d(11, 1.0))[None, :]
shade = np.clip(shade + np.clip(sheen, 0, 0.45), 0, 1)
# a crisp, slightly ragged edge (no blur halo)
alpha = np.clip(alpha, 0, 1)
a_img = Image.fromarray((alpha * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(0.45))
s_img = Image.fromarray((np.clip(0.55 + 0.45 * shade, 0, 1) * 255).astype(np.uint8))
rgba = Image.merge('RGBA', (s_img, s_img, s_img, a_img))
out = Path(__file__).resolve().parents[1] / 'static/assets/sprites/jadeWin/brush.png'
out.parent.mkdir(parents=True, exist_ok=True)
rgba.save(out, optimize=True)
print(out, rgba.size)
