"""Scatter reads as THE special symbol (house-rules C6; review 2026-11-23, Stone picked option B in
design/qa/review_1123/選項_外觀_1123.jpg): a star plate behind the torii and a red SCATTER ribbon in front.

Two separate layers on the symbol's own 512 canvas (s.png), drawn by SymbolSprite / SymbolWinAnim behind and in
front of the torii, so the torii's hand-drawn frame act (the scroll rolling up and down) plays untouched between
them. Plus a baked composite for the paytable. Colours from the game palette: ink, paper, salmon, an ochre ray;
ink and ochre rays around an ivory disc, no red disc with red rays (the rising-sun look, Bounty Blade 11-18).
    /Applications/anaconda3/bin/python3 design/build_scatter_badge_1123.py"""
import math
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont
APP = Path(__file__).resolve().parents[1]
SYM = APP / 'static/assets/sprites/sumoSymbols'
BUNGEE = APP / 'static/fonts/sumo/Bungee-Regular.ttf'
INK, PAPER, OCHRE, IVORY = (40, 40, 40, 255), (239, 234, 220, 255), (214, 168, 116, 255), (247, 240, 222, 255)
RED, RED_DEEP = (184, 62, 44, 255), (140, 70, 52, 255)
N, K = 512, 4
def plate():
    im = Image.new('RGBA', (N * K, N * K), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    c = (N * K / 2, 236 * K)
    def star(ro, ri, fill, n=16, rot=0.0):
        pts = []
        for i in range(n * 2):
            r = (ro if i % 2 == 0 else ri) * K; a = rot + math.pi * i / n - math.pi / 2
            pts.append((c[0] + r * math.cos(a), c[1] + r * math.sin(a)))
        d.polygon(pts, fill=fill)
    star(252, 198, INK); star(238, 188, OCHRE); star(216, 174, PAPER, rot=math.pi / 16)
    r = 170 * K; d.ellipse([c[0] - r, c[1] - r, c[0] + r, c[1] + r], fill=IVORY, outline=INK, width=5 * K)
    return im.resize((N, N), Image.LANCZOS)
def ribbon():
    im = Image.new('RGBA', (N * K, N * K), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    y, h, L, R = 404 * K, 76 * K, 62 * K, 450 * K
    for side in (-1, 1):
        x_in = L + 12 * K if side < 0 else R - 12 * K; x_out = L - 34 * K if side < 0 else R + 34 * K
        notch = L - 14 * K if side < 0 else R + 14 * K
        d.polygon([(x_out, y + 12 * K), (x_in, y + 12 * K), (x_in, y + h + 12 * K), (x_out, y + h + 12 * K), (notch, y + h / 2 + 12 * K)], fill=RED_DEEP, outline=INK)
    d.rounded_rectangle([L, y, R, y + h], radius=8 * K, fill=RED, outline=INK, width=5 * K)
    d.line([(L + 10 * K, y + 9 * K), (R - 10 * K, y + 9 * K)], fill=(214, 110, 86, 255), width=3 * K)
    f = ImageFont.truetype(str(BUNGEE), 48 * K)
    d.text(((L + R) / 2, y + h / 2 + 2 * K), 'SCATTER', font=f, anchor='mm', fill=PAPER, stroke_width=3 * K, stroke_fill=INK)
    return im.resize((N, N), Image.LANCZOS)
p, rb = plate(), ribbon()
p.save(SYM / 's_plate.png', optimize=True); rb.save(SYM / 's_ribbon.png', optimize=True)
icon = p.copy(); icon.alpha_composite(Image.open(SYM / 's.png').convert('RGBA')); icon.alpha_composite(rb)
icon.save(SYM / 's_icon.png', optimize=True)
prev = Image.new('RGB', (2 * 140 + 512 + 40, 512), (226, 222, 212))
for k, s in enumerate((132, 132)):
    t = icon.resize((s, s), Image.LANCZOS) if k == 0 else Image.open(SYM / 's.png').convert('RGBA').resize((s, s), Image.LANCZOS)
    prev.paste(t, (10 + k * 140, 190), t)
prev.paste(icon, (300, 0), icon)
prev.save(APP / 'design/qa/review_1123/scatter_badge_preview.jpg', quality=88)
print('ok')
