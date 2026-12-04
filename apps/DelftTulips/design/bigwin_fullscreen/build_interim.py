"""Interim art for the full-screen big win (Stone 11-18: 「報獎也想像帥刀浪人一樣用全畫面的」).

Until the painted per-tier scenes arrive (art order new-games/delft-tulips/art/2026-11-18-bigwin-scenes/),
the scene is built from art the game already ships:
  bg_mg.jpg / bg_fg.jpg  the MG / FG backdrop, softened (blur), pushed back (darker, warm vignette)
                         so the title, amount and figure read over it; the tier colour is laid on
                         in code (Win.svelte), so one plate per mode serves every tier.
  sunwheel.png           the FG sun-stone disc (gen-order-1112 fg-sunwheel-a), turning behind
                         title and amount.
    /Applications/anaconda3/bin/python3 design/bigwin_fullscreen/build_interim.py
"""
from pathlib import Path
from PIL import Image, ImageFilter, ImageEnhance, ImageDraw
import numpy as np

APP = Path(__file__).resolve().parents[2]
SPR = APP / 'static/assets/sprites'
OUT = SPR / 'dragonArt/bigwin'
KEYED = Path('/Users/stone/stake-engine/new-games/delft-tulips/art/gen-order-1112/keyed')
OUT.mkdir(parents=True, exist_ok=True)


def plate(src: Path, dst: Path):
    im = Image.open(src).convert('RGB').resize((1920, 1080), Image.LANCZOS)
    im = im.filter(ImageFilter.GaussianBlur(5))
    im = ImageEnhance.Brightness(im).enhance(0.62)
    im = ImageEnhance.Color(im).enhance(0.85)
    # warm vignette: corners darker, the middle keeps its light
    yy, xx = np.mgrid[0:1080, 0:1920]
    d = np.sqrt(((xx - 960) / 960) ** 2 + ((yy - 540) / 540) ** 2) / np.sqrt(2)
    v = np.clip(1.0 - 0.55 * d ** 1.6, 0, 1)[..., None]
    a = np.asarray(im).astype(np.float32) * v + np.array([18, 8, 2]) * (1 - v)
    Image.fromarray(np.clip(a, 0, 255).astype(np.uint8)).save(dst, quality=84, optimize=True, progressive=True)
    print(dst.name, dst.stat().st_size // 1024, 'KB')


# 11-18 evening: the painted per-tier scenes replaced these plates (build_scenes.py); kept for reference
# plate(SPR / 'dragonBackground/bg_base.jpg', OUT / 'bg_mg.jpg')
# plate(SPR / 'dragonBackground/bg_free.jpg', OUT / 'bg_fg.jpg')

w = Image.open(KEYED / 'fg-sunwheel-a.png').convert('RGBA')
bbox = w.getchannel('A').point(lambda v: 255 if v > 8 else 0).getbbox()
w = w.crop(bbox)
side = max(w.size)
sq = Image.new('RGBA', (side, side), (0, 0, 0, 0)); sq.paste(w, ((side - w.width) // 2, (side - w.height) // 2))
sq = sq.resize((896, 896), Image.LANCZOS)
sq.quantize(colors=256, method=Image.Quantize.FASTOCTREE, dither=Image.Dither.NONE).save(OUT / 'sunwheel.png', optimize=True)
print('sunwheel.png', (OUT / 'sunwheel.png').stat().st_size // 1024, 'KB')
