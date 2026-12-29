#!/usr/bin/env python3
"""12-09 overhaul: the game's own FX textures in static/assets/sprites/hypnoFx/ (replaces the medusaFx folder).

  fx_glow / fx_streak / fx_vignette   soft light shapes, computed here (white, tinted and added by the game)
  fx_star                             the painted four-point star of batch1 fx-sheet-a as a white hard-edged shape
  fx_crack_1..3                       the painted dial cracks of fx-sheet-a, ink on transparent
  confetti_1..4                       the painted confetti of fx-sheet-a (red strip, gold curl, teal ribbon, cream flag)
  ray_burst                           batch1 ray-burst-a: the red-and-cream burst behind the big-win plaque

    /Applications/anaconda3/bin/python3 design/art-1209/install/build_fx.py [--preview out.jpg]
"""
import sys
from pathlib import Path
import numpy as np
from PIL import Image

APP = Path(__file__).resolve().parents[3]
DELIVERY = APP / 'design/art-1209/batch1/delivery'
OUT = APP / 'static/assets/sprites/hypnoFx'
INK = np.array([30, 22, 20], float)


def key_magenta(im):
    """magenta (#ff00ff) -> alpha, with the magenta spill taken out of the edge pixels"""
    a = np.asarray(im.convert('RGB')).astype(float)
    r, g, b = a[..., 0], a[..., 1], a[..., 2]
    spill = np.clip((np.minimum(r, b) - g) / 255.0, 0, 1)  # 1 on pure magenta, 0 on any grey / red / gold / teal
    alpha = np.clip(1 - spill * 1.25, 0, 1)
    alpha = np.where(alpha < 0.08, 0, alpha)
    alpha = np.where(alpha > 0.8, 1, alpha)  # circus red has a little blue in it: it is not spill
    rgb = a.copy()
    edge = (alpha > 0) & (alpha < 1)
    # an edge pixel is ink over magenta: paint it ink
    rgb[edge] = INK
    return np.dstack([rgb, alpha * 255]).astype(np.uint8)


def cell(sheet, row, col, n=4):
    h, w = sheet.shape[:2]
    y0, y1, x0, x1 = row * h // n, (row + 1) * h // n, col * w // n, (col + 1) * w // n
    part = sheet[y0:y1, x0:x1]
    ys, xs = np.nonzero(part[..., 3] > 20)
    return part[ys.min():ys.max() + 1, xs.min():xs.max() + 1]


def square(rgba, size, fill=0.94):
    im = Image.fromarray(rgba)
    k = size * fill / max(im.size)
    im = im.resize((max(1, round(im.width * k)), max(1, round(im.height * k))), Image.LANCZOS)
    out = Image.new('RGBA', (size, size), (0, 0, 0, 0))
    out.alpha_composite(im, ((size - im.width) // 2, (size - im.height) // 2))
    return out


def soft(size, fn):
    y, x = np.mgrid[0:size, 0:size]
    u, v = (x + 0.5) / size * 2 - 1, (y + 0.5) / size * 2 - 1
    alpha = np.clip(fn(u, v), 0, 1)
    out = np.zeros((size, size, 4), np.uint8)
    out[..., :3] = 255
    out[..., 3] = (alpha * 255).round()
    return Image.fromarray(out)


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    made = {}
    made['fx_glow'] = soft(128, lambda u, v: np.clip(1 - np.hypot(u, v), 0, 1) ** 2.2)
    made['fx_streak'] = soft(128, lambda u, v: np.clip(1 - np.abs(u), 0, 1) ** 1.5 * np.exp(-(v / 0.09) ** 2))
    made['fx_vignette'] = soft(256, lambda u, v: np.clip(1 - np.hypot(u, v), 0, 1) ** 1.2)
    sheet = key_magenta(Image.open(DELIVERY / 'fx-sheet-a.png'))
    star = cell(sheet, 1, 0).copy()
    star[..., :3] = 255  # white shape: the game tints it
    made['fx_star'] = square(star, 128)
    for i in range(3):
        crack = cell(sheet, 2, i).copy()
        crack[..., :3] = INK.astype(np.uint8)
        made[f'fx_crack_{i + 1}'] = square(crack, 256, 0.98)
    for i in range(4):
        made[f'confetti_{i + 1}'] = square(cell(sheet, 0, i), 96)
    burst = key_magenta(Image.open(DELIVERY / 'ray-burst-a.png'))
    made['ray_burst'] = square(cell(burst, 0, 0, 1), 768, 1.0)
    for name, im in made.items():
        im.save(OUT / f'{name}.png', optimize=True)
        print(name, im.size)
    if '--preview' in sys.argv:
        for bg, tag in (((40, 28, 46), 'dark'), ((245, 236, 214), 'light')):
            sheet_out = Image.new('RGB', (1700, 420), bg)
            x = 10
            for name, im in made.items():
                t = im.copy()
                t.thumbnail((400, 400) if name == 'ray_burst' else (128, 128))
                if name in ('fx_glow', 'fx_streak', 'fx_vignette', 'fx_star') and tag == 'light':
                    arr = np.asarray(t).copy(); arr[..., :3] = (200, 40, 40); t = Image.fromarray(arr)
                sheet_out.paste(t, (x, 10), t)
                x += t.width + 10
            out = Path(sys.argv[sys.argv.index('--preview') + 1])
            sheet_out.save(out.with_name(out.stem + f'_{tag}.jpg'), quality=88)


if __name__ == '__main__':
    main()
