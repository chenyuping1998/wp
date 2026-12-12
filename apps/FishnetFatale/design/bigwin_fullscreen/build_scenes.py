"""Per-tier big-win scenes (art order new-games/delft-tulips/art/2026-11-18-bigwin-scenes, Codex
delivery 11-18; Claude's picks below). The generator gives 1672x941 or 1717x916: centre-cropped to
16:9 and resized to 1920x1080. MAX (night) is lifted into the requested 0.35-0.65 mean lightness
behind the title (delivered 0.28); the others are left as painted.
    /Applications/anaconda3/bin/python3 design/bigwin_fullscreen/build_scenes.py
"""
from pathlib import Path
from PIL import Image
import numpy as np

APP = Path(__file__).resolve().parents[2]
SRC = Path('/Users/stone/stake-engine/new-games/delft-tulips/art/2026-11-18-bigwin-scenes/delivery')
OUT = APP / 'static/assets/sprites/dragonArt/bigwin'
PICK = {'big': 'a', 'super': 'a', 'mega': 'b', 'epic': 'a', 'max': 'a'}
LIFT = {'max': 1.42, 'epic': 1.06}   # gamma-style lift of the mid-tones (highlights kept)


def norm(p: Path) -> Image.Image:
    im = Image.open(p).convert('RGB')
    w, h = im.size
    tw = round(h * 16 / 9)
    if tw < w:
        x = (w - tw) // 2; im = im.crop((x, 0, x + tw, h))
    elif tw > w:
        th = round(w * 9 / 16); y = (h - th) // 2; im = im.crop((0, y, w, y + th))
    return im.resize((1920, 1080), Image.LANCZOS)


for tier, v in PICK.items():
    im = norm(SRC / f'scene-{tier}-{v}.png')
    if tier in LIFT:
        a = np.asarray(im).astype(np.float32) / 255
        a = 1 - (1 - a) ** LIFT[tier]          # lifts darks and mids more than highlights
        im = Image.fromarray(np.clip(a * 255 + 0.5, 0, 255).astype(np.uint8))
    L = np.asarray(im.convert('L')).astype(float) / 255
    dst = OUT / f'scene_{tier}.jpg'
    im.save(dst, quality=84, optimize=True, progressive=True)
    print(f'{tier}: {v} -> {dst.name} {dst.stat().st_size // 1024} KB, title-zone L {L[180:800, 80:1150].mean():.2f}')
