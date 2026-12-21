"""Midnight Bloom loading poster background, daytime (2026-12-20, user chose the day greenhouse).

day_main (the main game's greenhouse, 1672x941) cover-fit to 1920x1080, with the poster's light baked in:
  * a pale ivory haze over the foot (the gauge and tips sit there, plum text on a light floor),
  * a little ivory at the head behind the logo,
  * a soft mauve vignette at the four edges so the middle reads brightest.
Writes static/assets/sprites/fangLoading/poster_bg.webp (the key loadingPosterBg; LoadingPoster.svelte draws it
at 1920x1080). Run design/build_lite_textures.py afterwards for the phone copy.

    python design/build_bloom_loading.py
"""
from pathlib import Path
import numpy as np
from PIL import Image

APP = Path(__file__).resolve().parents[1]
SRC = APP / 'static/assets/sprites/bloomBackground/day_main.webp'
OUT = APP / 'static/assets/sprites/fangLoading/poster_bg.webp'
W, H = 1920, 1080

im = Image.open(SRC).convert('RGB')
s = max(W / im.width, H / im.height)
im = im.resize((round(im.width * s), round(im.height * s)), Image.LANCZOS)
l, t = (im.width - W) // 2, (im.height - H) // 2
a = np.asarray(im.crop((l, t, l + W, t + H)), dtype=np.float32) / 255

y = np.linspace(0, 1, H)[:, None, None]
x = np.linspace(0, 1, W)[None, :, None]
ivory = np.array([0.985, 0.962, 0.945], np.float32)
mauve = np.array([0.55, 0.42, 0.58], np.float32)

def smooth(v):
    v = np.clip(v, 0, 1)
    return v * v * (3 - 2 * v)

foot = smooth((y - 0.62) / 0.38) * 0.62          # ivory floor for the gauge
head = smooth((0.20 - y) / 0.20) * 0.22          # a little light behind the logo
haze = np.maximum(foot, head)
a = a * (1 - haze) + ivory * haze
r = np.sqrt(((x - 0.5) / 0.62) ** 2 + ((y - 0.48) / 0.70) ** 2)
vig = smooth((r - 0.55) / 0.55) * 0.30
a = a * (1 - vig) + mauve * vig * a * 1.25 + mauve * vig * 0.0
Image.fromarray((np.clip(a, 0, 1) * 255 + 0.5).astype(np.uint8)).save(OUT, quality=90, method=6)
print('wrote', OUT.relative_to(APP), f'{OUT.stat().st_size // 1024} KB')
