#!/usr/bin/env python3
"""Stage-A picks → game-size symbols + board mock-ups for Stone (2026-11-13).

Cards: 1254 → 512 (premultiplied Lanczos). W gets the WILD ribbon, S is keyed and
put on a radial star plate with the red SCATTER ribbon (house-rules C6, after
DragonTide design/scatter_badge/build_scatter_badge.py). Title face = the game's
GAME_FONT, Permanent Marker. Run with /Applications/anaconda3/bin/python3.
"""
import math, json
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw, ImageFont

H = Path(__file__).resolve().parents[1]
APP = H.parents[1]
OUT = H / '收圖_A/game'; OUT.mkdir(parents=True, exist_ok=True)
FONT = str(APP / 'static/fonts/staticShift/PermanentMarker-Regular.ttf')
N, K = 512, 4
INK = (21, 25, 31, 255)
AMBER, AMBER_DEEP = (231, 170, 83, 255), (196, 132, 52, 255)
PAPER = (243, 234, 208, 255)
RED, RED_DEEP = (196, 55, 44, 255), (140, 36, 32, 255)
YELLOW = (242, 182, 50, 255)


def down(im, size=N):
    return im.convert('RGBa').resize((size, size) if isinstance(size, int) else size, Image.LANCZOS).convert('RGBA')


def ribbon(text, band, edge, keyline, letters, y0=392, y1=462, x0=34, x1=478, tails=False, size0=52):
    im = Image.new('RGBA', (N * K, N * K), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    X0, X1, Y0, Y1 = x0 * K, x1 * K, y0 * K, y1 * K
    if tails:
        tail = 30 * K
        for sx, e in ((X0, -1), (X1, 1)):
            d.polygon([(sx, Y0 + 14 * K), (sx + e * tail, Y0 + 14 * K), (sx + e * (tail - 14 * K), (Y0 + Y1) / 2 + 14 * K),
                       (sx + e * tail, Y1 + 14 * K), (sx, Y1 + 14 * K)], fill=INK)
            d.polygon([(sx, Y0 + 19 * K), (sx + e * (tail - 9 * K), Y0 + 19 * K), (sx + e * (tail - 21 * K), (Y0 + Y1) / 2 + 14 * K),
                       (sx + e * (tail - 9 * K), Y1 + 9 * K), (sx, Y1 + 9 * K)], fill=edge)
    d.rounded_rectangle([X0 - 6 * K, Y0, X1 + 6 * K, Y1], radius=10 * K, fill=INK)
    d.rounded_rectangle([X0 - 1 * K, Y0 + 5 * K, X1 + 1 * K, Y1 - 5 * K], radius=7 * K, fill=band)
    d.rounded_rectangle([X0 + 5 * K, Y0 + 10 * K, X1 - 5 * K, Y1 - 10 * K], radius=4 * K, outline=keyline, width=2 * K)
    size = size0 * K
    font = ImageFont.truetype(FONT, size)
    while d.textlength(text, font=font) > (X1 - X0) - 40 * K or size > (Y1 - Y0) * 0.95:
        size -= K; font = ImageFont.truetype(FONT, size)
    cx, cy = (X0 + X1) / 2, (Y0 + Y1) / 2 + 2 * K
    d.text((cx, cy), text, font=font, anchor='mm', fill=letters, stroke_width=4 * K, stroke_fill=INK)
    d.text((cx, cy), text, font=font, anchor='mm', fill=letters)
    return down(im)


def star_plate():
    im = Image.new('RGBA', (N * K, N * K), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    cx, cy = 256 * K, 232 * K
    def star(ro, ri, fill, n=16, rot=0.0):
        pts = []
        for i in range(n * 2):
            r = ro if i % 2 == 0 else ri
            a = rot + math.pi * i / n - math.pi / 2
            pts.append((cx + r * K * math.cos(a), cy + r * K * math.sin(a)))
        d.polygon(pts, fill=fill)
    star(214, 176, INK)
    star(206, 172, AMBER)
    star(206 * 0.80, 172 * 0.86, PAPER, rot=math.pi / 16)
    for r, f in ((152, INK), (146, (64, 70, 104, 255)), (134, None)):
        if f: d.ellipse([cx - r * K, cy - r * K, cx + r * K, cy + r * K], fill=f)
    d.ellipse([cx - 134 * K, cy - 134 * K, cx + 134 * K, cy + 134 * K], outline=AMBER, width=3 * K)
    return down(im)


def card(src):
    return down(Image.open(src).convert('RGBA'))


def lum(im):
    a = np.asarray(im.convert('RGBA')).astype(float)
    w = a[..., 3] / 255
    L = 0.299 * a[..., 0] + 0.587 * a[..., 1] + 0.114 * a[..., 2]
    return round(float((L * w).sum() / max(w.sum(), 1)), 1)


report = {}
for c in (1, 2):
    for code, name in (('A1_H1', 'H1'), ('A2_L3', 'L3')):
        im = card(H / f'生圖/A/{code}_候選{c}.png'); im.save(OUT / f'{name}_c{c}.png'); report[f'{name}_c{c}'] = lum(im)
    w = card(H / f'生圖/A/A3_W_候選{c}.png')
    w.alpha_composite(ribbon('WILD', INK, INK, YELLOW, YELLOW, y0=388, y1=472, x0=40, x1=472, size0=74))
    w.save(OUT / f'W_c{c}.png'); report[f'W_c{c}'] = lum(w)
    deck = Image.open(OUT / f'S_raw_c{c}.png').convert('RGBA')
    deck = deck.crop(deck.getbbox())
    dw = 286; dh = round(deck.height * dw / deck.width)
    deck = deck.convert('RGBa').resize((dw, dh), Image.LANCZOS).convert('RGBA')
    s = Image.new('RGBA', (N, N), (0, 0, 0, 0))
    s.alpha_composite(star_plate())
    s.alpha_composite(deck, ((N - dw) // 2, 230 - dh // 2))
    s.alpha_composite(ribbon('SCATTER', RED, RED_DEEP, PAPER, PAPER, tails=True))
    small = down(s, int(N * 0.96)); s = Image.new('RGBA', (N, N), (0, 0, 0, 0)); s.alpha_composite(small, ((N - small.width) // 2, (N - small.height) // 2 + 4))
    s.save(OUT / f'S_c{c}.png'); report[f'S_c{c}'] = lum(s)
print(json.dumps(report))
(H / '收圖_A/game/luma.json').write_text(json.dumps(report, indent=1))
