"""STAND-IN bounty posters (2027-01-01) so the collect feature can be played before the real art arrives.
Replaced by SD-E-B-1 / B-2 / B-3 from proposals/ScarletDraw西部女槍手/SCARLET_美術生圖需求單.md. No text on the art;
the value is printed by PosterValue.svelte in the empty lower band.
Run: python design/build_standin_posters.py"""
import math
import random
from pathlib import Path
from PIL import Image, ImageChops, ImageDraw, ImageFilter

OUT = Path(__file__).resolve().parents[1] / 'static/assets/sprites/scarletStandin'
S, K = 240, 4
N = S * K


def poster(name, border, size, pin, seal):
    rng = random.Random(name)
    w, h = round(N * size * .82), round(N * size)
    x0, y0 = (N - w) // 2, (N - h) // 2
    edge = lambda: rng.randint(-7, 7)
    top = [(x0 + w * i / 12, y0 + edge()) for i in range(13)]
    right = [(x0 + w + edge(), y0 + h * i / 14) for i in range(1, 14)]
    bottom = [(x0 + w * i / 12, y0 + h + edge()) for i in range(12, -1, -1)]
    left = [(x0 + edge(), y0 + h * i / 14) for i in range(13, 0, -1)]
    shape = Image.new('L', (N, N), 0)
    ImageDraw.Draw(shape).polygon(top + right + bottom + left, fill=255)
    paper = Image.new('RGB', (N, N))
    px = ImageDraw.Draw(paper)
    for y in range(N):
        t = y / N
        px.line([(0, y), (N, y)], fill=(int(242 - 42 * t), int(222 - 50 * t), int(178 - 56 * t)))
    stain = Image.effect_noise((N // 24, N // 24), 60).resize((N, N), Image.BICUBIC).convert('RGB')
    paper = Image.blend(paper, ImageChops.multiply(paper, stain.point(lambda v: min(255, v + 120))), .45)
    d = ImageDraw.Draw(paper)
    m = N * .045
    d.rectangle([x0 + m, y0 + m, x0 + w - m, y0 + h - m], outline=border, width=round(N * (.012 if name == 'b1' else .024)))
    # blank portrait with a hat silhouette, upper two thirds
    cx, cy = N / 2, y0 + h * .37
    d.ellipse([cx - w * .27, cy - h * .2, cx + w * .27, cy + h * .22], fill=(206, 176, 128), outline=border, width=round(N * .008))
    ink = (92, 58, 36)
    d.ellipse([cx - w * .25, cy - h * .035, cx + w * .25, cy + h * .045], fill=ink)
    d.rounded_rectangle([cx - w * .12, cy - h * .15, cx + w * .12, cy + h * .01], radius=N * .03, fill=ink)
    d.pieslice([cx - w * .2, cy + h * .05, cx + w * .2, cy + h * .35], 180, 360, fill=ink)
    img = Image.new('RGBA', (N, N))
    shadow = Image.new('L', (N, N), 0)
    shadow.paste(shape, (round(N * .012), round(N * .018)))
    img.paste((26, 12, 8, 255), mask=shadow.filter(ImageFilter.GaussianBlur(N * .012)).point(lambda v: v * .6))
    img.paste(paper, mask=shape)
    d = ImageDraw.Draw(img)
    r = N * .03
    d.ellipse([N / 2 - r, y0 + N * .012, N / 2 + r, y0 + N * .012 + 2 * r], fill=pin, outline=(40, 24, 18), width=5)
    if seal:
        sx, sy, sr = x0 + w * .86, y0 + h * .6, N * .068
        for a in (-.25, .3):
            d.polygon([(sx - 20, sy), (sx + 24, sy), (sx + 40 + a * 130, sy + N * .15), (sx + a * 130, sy + N * .135)], fill=(150, 24, 32))
        d.polygon([(sx + math.cos(i * math.pi / 10) * sr * (1 if i % 2 else .9), sy + math.sin(i * math.pi / 10) * sr * (1 if i % 2 else .9))
                   for i in range(20)], fill=(200, 36, 44), outline=(112, 14, 22))
    img.resize((S, S), Image.LANCZOS).save(OUT / f'{name}.webp', quality=90, method=4)


OUT.mkdir(parents=True, exist_ok=True)
poster('b1', (126, 88, 52), .88, (96, 92, 92), False)
poster('b2', (168, 176, 188), .92, (206, 212, 222), False)
poster('b3', (214, 158, 46), .95, (236, 190, 84), True)
