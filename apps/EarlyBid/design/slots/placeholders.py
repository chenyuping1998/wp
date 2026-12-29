"""Neutral placeholder pictures: flat shapes in the game's palette, at the exact size and anchor each slot asks for.

They stand in until the painted art arrives. Every one is recognisably a stand-in (flat, labelled where a label
helps) but sits where the real one will sit, so layout, motion and hit areas can be judged now.
"""
from __future__ import annotations

import math

from PIL import Image, ImageDraw, ImageFilter, ImageFont

FONT = "/Users/stone/stake-engine/wp-earlybid/apps/EarlyBid/static/fonts/JosefinSans-700.ttf"
GREEN, PAPER, RED, GOLD, TEAL, KRAFT, INK, MINT = (31, 74, 63), (243, 231, 207), (217, 72, 43), (224, 165, 46), (47, 127, 147), (185, 138, 87), (43, 33, 28), (207, 224, 216)
SS = 2  # supersample


def font(px):
    return ImageFont.truetype(FONT, max(6, int(px)))


def canvas(w, h, fill=(0, 0, 0, 0)):
    im = Image.new("RGBA", (w * SS, h * SS), fill)
    return im, ImageDraw.Draw(im)


def done(im, w, h):
    return im.convert("RGBa").resize((w, h), Image.LANCZOS).convert("RGBA")


def s(*v):
    return [x * SS for x in v]


def text(d, xy, t, px, fill=INK, stroke=None, sw=0, anchor="mm"):
    d.text((xy[0] * SS, xy[1] * SS), t, font=font(px * SS), fill=fill, anchor=anchor, stroke_width=int(sw * SS), stroke_fill=stroke)


def shade(rgb, k):
    return tuple(max(0, min(255, int(c * k if k <= 1 else c + (255 - c) * (k - 1)))) for c in rgb)


# ── symbols ──────────────────────────────────────────────────────────────────────────────────────────────────────
LETTER = {"L1": ("A", GREEN), "L2": ("K", RED), "L3": ("Q", TEAL), "L4": ("J", (166, 112, 42))}


def draw_object(d, name, cx, cy, k, f=0):
    """one lot, `k` = its height in px of a 512 canvas (1 = 512). f 0 = resting, 2..7 = the act's drawings"""
    H = 512 * k
    P = lambda x, y: ((cx + x * H) * SS, (cy + y * H) * SS)
    ln = int(max(3, 7 * k) * SS)
    t = [0, 0, .35, .8, 1, .8, .5, .2][f] if f else 0
    if name in ("H1", "h1"):
        d.ellipse([*P(-.33, -.42 + .0 * t), *P(.33, .34)], fill=GOLD, outline=INK, width=ln)
        d.pieslice([*P(-.33, -.42), *P(.33, .34)], 95, 200, fill=shade(GOLD, .8), outline=INK, width=ln // 2)
        d.rounded_rectangle([*P(-.24, .3), *P(.24, .44)], 12 * SS, fill=RED, outline=INK, width=ln)
        if t:
            d.pieslice([*P(-.33, -.42 - .22 * t), *P(.33, .34 - .22 * t)], 180, 360, fill=shade(GOLD, 1.3), outline=INK, width=ln)
            d.ellipse([*P(-.12, -.24 - .1 * t), *P(.12, -.0 - .1 * t)], fill=TEAL, outline=INK, width=ln)
    elif name in ("H2", "h2"):
        d.polygon([P(-.42, -.12), P(0, -.46), P(.42, -.12)], fill=RED, outline=INK, width=ln)
        d.rounded_rectangle([*P(-.32, -.14), *P(.32, .38)], 10 * SS, fill=KRAFT, outline=INK, width=ln)
        d.ellipse([*P(-.2, -.06), *P(.2, .34)], fill=PAPER, outline=INK, width=ln)
        d.line([P(0, .14), P(0, -.0)], fill=INK, width=ln); d.line([P(0, .14), P(.1, .18)], fill=INK, width=ln)
        d.line([P(-.12, .38), P(-.12 + .05 * math.sin(t * 6), .48)], fill=INK, width=ln)
        if t: d.ellipse([*P(-.1, -.36 - .12 * t), *P(.1, -.18 - .12 * t)], fill=GOLD, outline=INK, width=ln)
    elif name in ("H3", "h3"):
        g = 1 + .25 * t
        d.polygon([P(-.04, .08), P(-.4 * g, -.46 * g), P(.42 * g, -.3 * g), P(.1, .1)], fill=TEAL, outline=INK, width=ln)
        d.rounded_rectangle([*P(-.36, .1), *P(.36, .42)], 12 * SS, fill=KRAFT, outline=INK, width=ln)
        d.line([P(.36, .26), P(.46, .2)], fill=INK, width=ln)
        if t: text(d, (cx + .3 * H, cy - (.3 + .15 * t) * H), "♪", 90 * k, RED)
    elif name in ("H4", "h4"):
        a = 18 * math.sin(t * 5)
        im2 = Image.new("RGBA", d._image.size, (0, 0, 0, 0)); d2 = ImageDraw.Draw(im2)
        d2.ellipse([*P(-.3, -.2), *P(.3, .38)], fill=PAPER, outline=INK, width=ln)
        d2.polygon([P(-.14, -.44), P(.14, -.44), P(.1, -.14), P(-.1, -.14)], fill=PAPER, outline=INK, width=ln)
        d2.ellipse([*P(-.16, -.04), *P(.16, .24)], outline=TEAL, width=ln * 2)
        d2.rounded_rectangle([*P(-.16, .36), *P(.16, .44)], 6 * SS, fill=TEAL, outline=INK, width=ln)
        d._image.alpha_composite(im2.rotate(a, center=P(0, .4), resample=Image.BICUBIC))
    elif name in ("H5", "h5"):
        d.rounded_rectangle([*P(-.36, -.45), *P(.36, .45)], 10 * SS, fill=GOLD, outline=INK, width=ln)
        d.rectangle([*P(-.27, -.36), *P(.27, .36)], fill=GREEN, outline=INK, width=ln)
        d.ellipse([*P(-.15, -.2), *P(.15, .12)], fill=PAPER, outline=INK, width=ln)
        d.polygon([P(-.12, -.18), P(-.06, -.3), P(0, -.2), P(.06, -.3), P(.12, -.16)], fill=RED, outline=INK, width=ln // 2)
        d.pieslice([*P(-.26, .08), *P(.26, .6)], 180, 360, fill=RED, outline=INK, width=ln)
        if .3 < t: d.line([P(-.07, -.06), P(.0, -.06)], fill=INK, width=ln)
        else: d.ellipse([*P(-.06, -.09), *P(0, -.03)], fill=INK)
    elif name in ("W", "wild", "P", "paddle"):
        w = name in ("W", "wild")
        a = 0 if not t else 14 * math.sin(t * 5)
        im2 = Image.new("RGBA", d._image.size, (0, 0, 0, 0)); d2 = ImageDraw.Draw(im2)
        d2.rounded_rectangle([*P(-.05, .3), *P(.05, .47)], 6 * SS, fill=KRAFT, outline=INK, width=ln)
        d2.rounded_rectangle([*P(-.37, -.45), *P(.37, .32)], 46 * k * SS, fill=GOLD if w else RED, outline=INK, width=ln)
        d2.rounded_rectangle([*P(-.31, -.39), *P(.31, .26)], 34 * k * SS, outline=PAPER, width=ln)
        if w:
            d2.rounded_rectangle([*P(-.42, -.17), *P(.42, .08)], 14 * k * SS, fill=RED, outline=INK, width=ln)
            d2.text(P(0, -.045), "WILD", font=font(118 * k * SS), fill=PAPER, anchor="mm", stroke_width=ln // 3, stroke_fill=INK)
        else:
            swan_mark(d2, *P(0, -.06), .5 * H * SS / 2, PAPER)
        d._image.alpha_composite(im2.rotate(a, center=P(0, .3), resample=Image.BICUBIC))
    elif name in ("S", "scatter"):
        n = 12
        for i in range(n):
            a = i * 2 * math.pi / n + t * .5
            d.polygon([P(0, -.05), P(.48 * math.cos(a - .13), -.05 + .44 * math.sin(a - .13)), P(.48 * math.cos(a + .13), -.05 + .44 * math.sin(a + .13))], fill=GOLD)
        d.rounded_rectangle([*P(-.24, -.36), *P(.24, .24)], 8 * SS, fill=PAPER, outline=INK, width=ln)
        d.rectangle([*P(-.24, -.36), *P(-.17, .24)], fill=TEAL, outline=INK, width=ln // 2)
        swan_mark(d, *P(.03, -.1), .3 * H * SS / 2, TEAL)
        d.rounded_rectangle([*P(-.47, .22), *P(.47, .44)], 10 * SS, fill=RED, outline=INK, width=ln)
        d.text(P(0, .33), "SCATTER", font=font(84 * k * SS), fill=PAPER, anchor="mm", stroke_width=ln // 3, stroke_fill=INK)


def swan_mark(d, x, y, r, fill):
    """a head and curved neck in a ring, facing left"""
    w = int(max(4, r * .2))
    d.ellipse([x - r, y - r, x + r, y + r], outline=fill, width=w)
    d.arc([x - r * .45, y - r * .55, x + r * .45, y + r * .2], 180, 40, fill=fill, width=int(w * 1.3))
    d.line([x + r * .3, y - .0 * r, x - r * .1, y + r * .55], fill=fill, width=int(w * 1.5))
    d.ellipse([x - r * .62, y - r * .35, x - r * .26, y - r * .02], fill=fill)
    d.polygon([(x - r * .6, y - r * .26), (x - r * .86, y - r * .06), (x - r * .52, y - r * .06)], fill=fill)


def symbol(w, h, name):
    im, d = canvas(w, h)
    if name in LETTER:
        t, rgb = LETTER[name]
        f = font(430 * SS); b = d.textbbox((0, 0), t, font=f, anchor="mm")
        k = .68 * h * SS / (b[3] - b[1]); f = font(430 * SS * k); b = d.textbbox((0, 0), t, font=f, anchor="mm")
        d.text((w * SS / 2 - (b[0] + b[2]) / 2, h * SS / 2 - (b[1] + b[3]) / 2), t, font=f, fill=rgb, anchor="mm", stroke_width=4 * SS, stroke_fill=INK)
    else:
        draw_object(d, name, w / 2, h / 2, .94)
    return done(im, w, h)


def act(w, h, name, f):
    im, d = canvas(w, h); draw_object(d, name, w / 2, h / 2, .94 * .8, f); return done(im, w, h)


def cell(w, h, rgb):
    im, d = canvas(w, h, rgb + (255,)); m = w * .03
    d.rounded_rectangle(s(m, m, w - m, h - m), 10 * SS, outline=shade(rgb, .55), width=int(w * .01 * SS)); return done(im, w, h)


# ── paddles, digits, seats, birds ────────────────────────────────────────────────────────────────────────────────
def paddle(w, h, kind):
    im, d = canvas(w, h)
    face, border = {"back": (RED, PAPER), "front": (PAPER, GOLD), "front_lit": ((255, 214, 92), RED), "front_void": ((176, 164, 146), (132, 120, 104))}[kind]
    d.rounded_rectangle(s(170, 350, 214, 472), 10 * SS, fill=KRAFT if kind != "front_void" else (132, 120, 104), outline=INK, width=6 * SS)
    d.rounded_rectangle(s(14, 12, 370, 368), 46 * SS, fill=border, outline=INK, width=8 * SS)
    d.rounded_rectangle(s(44, 42, 340, 338), 30 * SS, fill=face, outline=INK, width=3 * SS)
    if kind == "back": swan_mark(d, 192 * SS, 190 * SS, 110 * SS, PAPER)
    return done(im, w, h)


def digit(w, h, n):
    im, d = canvas(w, h); t = str(n)
    f = font(300 * SS); b = d.textbbox((0, 0), t, font=f, anchor="mm"); k = 230 * SS / (b[3] - b[1]); f = font(300 * SS * k); b = d.textbbox((0, 0), t, font=f, anchor="mm")
    d.text((w * SS / 2 - (b[0] + b[2]) / 2, h * SS / 2 - (b[1] + b[3]) / 2), t, font=f, fill=INK, anchor="mm"); return done(im, w, h)


SEAT = {"rest": ((24, 58, 49), GREEN, GOLD), "lit": ((250, 214, 120), GREEN, shade(GOLD, 1.3)), "void": ((120, 112, 100), (150, 140, 126), (138, 126, 110))}


def seatbox(w, h, kind):
    back, wall, rail = SEAT[kind]; im, d = canvas(w, h, wall + (255,))
    d.rounded_rectangle(s(40, 36, 420, 460), 70 * SS, fill=back, outline=INK, width=5 * SS)
    d.rectangle(s(6, 6, 30, 454), fill=shade(wall, 1.25)); d.rectangle(s(430, 6, 454, 454), fill=shade(wall, 1.25))
    d.rectangle(s(0, 386, 460, 460), fill=rail, outline=INK, width=5 * SS); d.line(s(10, 400, 450, 400), fill=shade(rail, 1.4), width=4 * SS)
    d.rectangle(s(0, 0, 460, 460), outline=INK, width=4 * SS); return done(im, w, h)


def seatrail(w, h, kind):
    im = seatbox(w, h, kind); top = Image.new("RGBA", (w, 386), (0, 0, 0, 0)); im.paste(top, (0, 0)); return im


def stand(w, h):
    im, d = canvas(w, h)
    d.rounded_rectangle(s(182, 120, 202, 370), 6 * SS, fill=GOLD, outline=INK, width=5 * SS); d.ellipse(s(120, 350, 264, 384), fill=GOLD, outline=INK, width=5 * SS)
    d.polygon([(110 * SS, 130 * SS), (274 * SS, 130 * SS), (250 * SS, 250 * SS), (192 * SS, 230 * SS), (134 * SS, 260 * SS)], fill=TEAL, outline=INK, width=5 * SS)
    d.rounded_rectangle(s(90, 106, 294, 136), 12 * SS, fill=GOLD, outline=INK, width=5 * SS); return done(im, w, h)


BIRD = {"swan": (PAPER, GOLD), "owl": (KRAFT, GOLD), "toucan": ((52, 48, 60), (240, 150, 40)), "magpie": ((70, 86, 104), INK), "peacock": (TEAL, GOLD)}


def bird(w, h, bird, pose):
    im, d = canvas(w, h); body, beak = BIRD[bird]; ln = 6 * SS
    swan = bird == "swan"; asleep = pose.startswith("sleep"); stir = pose.startswith("stir")
    up = {"cheer1": 14, "cheer2": 6, "gasp": 10, "droop": -34, "raise": 4}.get(pose, 0)
    lean = {"look": -16, "cheer2": 12, "droop": 10}.get(pose, 0)
    breathe = 8 if pose == "sleep2" else 0
    if bird == "peacock":
        for a in range(-60, 61, 20):
            x, y = 192 + 170 * math.sin(math.radians(a)), 330 - 230 * math.cos(math.radians(a))
            d.line(s(192, 300, x, y), fill=GREEN, width=10 * SS); d.ellipse(s(x - 24, y - 24, x + 24, y + 24), fill=GREEN, outline=INK, width=4 * SS); d.ellipse(s(x - 10, y - 10, x + 10, y + 10), fill=GOLD)
    if pose.startswith("cheer") or pose == "cheer":
        dy = 0 if pose != "cheer2" else 60
        for sx in (-1, 1): d.polygon([((192 + sx * 80) * SS, 290 * SS), ((192 + sx * 180) * SS, (130 + dy) * SS), ((192 + sx * 160) * SS, (250 + dy) * SS)], fill=shade(body, .85), outline=INK, width=ln)
    d.pieslice(s(72, 220 - breathe, 312, 560), 180, 360, fill=body, outline=INK, width=ln)
    if swan:
        top = 250 if asleep else 200 if pose == "stir1" else 150 if pose == "stir2" else 64
        if asleep:
            hx, hy = 150, 262 + breathe
        else:
            hx, hy = 176, top
            d.line(s(210, 300, 226, (300 + top) / 2, hx + 14, top + 6), fill=INK, width=58 * SS, joint="curve"); d.line(s(210, 310, 226, (300 + top) / 2, hx + 14, top + 6), fill=body, width=44 * SS, joint="curve")
    else:
        hx, hy = 192 + lean, 170 - up
    r = 44 if swan else 78
    if bird == "owl":
        for sx in (-1, 1): d.polygon([((hx + sx * 40) * SS, (hy - 50) * SS), ((hx + sx * 74) * SS, (hy - 100) * SS), ((hx + sx * 74) * SS, (hy - 20) * SS)], fill=body, outline=INK, width=ln)
    d.ellipse(s(hx - r, hy - r, hx + r, hy + r), fill=body, outline=INK, width=ln)
    bl = {"toucan": 120, "swan": 40, "magpie": 56, "owl": 0, "peacock": 40}[bird]; bh = 34 if bird == "toucan" else 16
    open_ = 16 if pose.startswith("cheer") or pose == "gasp" else 0
    if bl:
        x0 = hx - r + 8
        d.polygon([(x0 * SS, (hy - bh + 8) * SS), ((x0 - bl) * SS, (hy + 16) * SS), (x0 * SS, (hy + 8) * SS)], fill=beak, outline=INK, width=4 * SS)
        d.polygon([(x0 * SS, (hy + 8) * SS), ((x0 - bl * .8) * SS, (hy + 18 + open_) * SS), (x0 * SS, (hy + bh) * SS)], fill=shade(beak, .85), outline=INK, width=4 * SS)
    else:
        d.polygon([((hx - 14) * SS, (hy + 8) * SS), ((hx + 14) * SS, (hy + 8) * SS), (hx * SS, (hy + 36 + open_) * SS)], fill=beak, outline=INK, width=4 * SS)
    shut = pose in ("blink", "cheer2") or asleep
    for ex in ([hx - 30, hx + 30] if bird == "owl" else [hx - 12 if swan else hx - 22]):
        e = 24 if bird == "owl" else 10 if swan else 17
        if shut: d.arc(s(ex - e, hy - 14 - e / 2, ex + e, hy - 6 + e / 2), 0, 180, fill=INK, width=5 * SS)
        else:
            d.ellipse(s(ex - e, hy - 12 - e, ex + e, hy - 12 + e), fill=(255, 255, 255), outline=INK, width=4 * SS)
            p = e * .5; ox = -e * .4 if pose in ("look", "idle", "raise") else 0; oy = e * .4 if pose == "droop" else 0
            d.ellipse(s(ex - p + ox, hy - 12 - p + oy, ex + p + ox, hy - 12 + p + oy), fill=INK)
            if stir or (swan and pose == "awake"): d.chord(s(ex - e, hy - 12 - e, ex + e, hy - 12 + e), 190 if stir else 200, 350 if stir else 340, fill=body, outline=INK, width=3 * SS)
    if pose == "raise":
        d.polygon([(120 * SS, 384 * SS), (150 * SS, 262 * SS), (206 * SS, 250 * SS), (214 * SS, 384 * SS)], fill=shade(body, .85), outline=INK, width=ln)
    if asleep: text(d, (92, 190 - breathe * 2), "z", 60, PAPER, INK, 3)
    return done(im, w, h)


# ── board ────────────────────────────────────────────────────────────────────────────────────────────────────────
def frame(w, h):
    im, d = canvas(w, h); m, b = 4, 61
    d.rounded_rectangle(s(m, m, w - m, h - m), 18 * SS, fill=GREEN, outline=INK, width=6 * SS)
    d.rounded_rectangle(s(m + 8, m + 8, w - m - 8, h - m - 8), 14 * SS, outline=GOLD, width=7 * SS)
    d.rounded_rectangle(s(m + 30, m + 30, w - m - 30, h - m - 30), 8 * SS, outline=PAPER, width=3 * SS)
    for x in (m, w - m - 74):
        for y in (m, h - m - 74): d.rounded_rectangle(s(x, y, x + 74, y + 74), 12 * SS, fill=GOLD, outline=INK, width=5 * SS)
    d.rectangle(s(m + b - 8, m + b - 8, w - m - b + 8, h - m - b + 8), fill=GOLD, outline=INK, width=3 * SS)
    d.rectangle(s(m + b, m + b, w - m - b, h - m - b), fill=(0, 0, 0, 0)); return done(im, w, h)


def flat(w, h, rgb):
    return Image.new("RGBA", (w, h), rgb + (255,))


def rail(w, h):
    im, d = canvas(w, h); d.rounded_rectangle(s(0, 4, w - 1, h - 4), 8 * SS, fill=GOLD, outline=INK, width=4 * SS)
    d.line(s(8, 16, w - 8, 16), fill=shade(GOLD, 1.5), width=4 * SS); d.rectangle(s(4, 30, w - 5, 42), fill=GREEN); return done(im, w, h)


def halo(w, h):
    im = Image.new("L", (w, h), 0); ImageDraw.Draw(im).rounded_rectangle([96, 96, w - 96, h - 96], 10, fill=255); a = im.filter(ImageFilter.GaussianBlur(26)).point(lambda v: min(255, int(v * 1.5)))
    out = Image.new("RGBA", (w, h), (255, 255, 255, 0)); out.putalpha(a); return out


# ── effects ──────────────────────────────────────────────────────────────────────────────────────────────────────
def _radial(w, h, fn):
    import numpy as np
    y, x = np.mgrid[0:h, 0:w]; r = np.hypot((x - (w - 1) / 2) / (w / 2), (y - (h - 1) / 2) / (h / 2)); return Image.fromarray((np.clip(fn(r), 0, 1) * 255).astype("uint8"), "L")


def _white(a, rgb=(255, 255, 255)):
    o = Image.new("RGBA", a.size, rgb + (0,)); o.putalpha(a); return o


def glow(w, h):
    return _white(_radial(w, h, lambda r: (1 - r.clip(0, 1)) ** 2))


def star(w, h):
    im, d = canvas(w, h); c = w / 2
    pts = []
    for i in range(8):
        r = c * .96 if i % 2 == 0 else c * .26; a = i * math.pi / 4 - math.pi / 2; pts.append(((c + r * math.cos(a)) * SS, (c + r * math.sin(a)) * SS))
    d.polygon(pts, fill=(255, 255, 255, 255)); return done(im, w, h)


def streak(w, h):
    im, d = canvas(w, h); d.polygon([(0, h * SS / 2), (w * .4 * SS, h * .22 * SS), (w * SS, h * SS / 2), (w * .4 * SS, h * .78 * SS)], fill=(255, 255, 255, 255)); return done(im, w, h)


def vignette(w, h):
    return _white(_radial(w, h, lambda r: ((r - .7) / .7).clip(0, 1) ** 1.6), (24, 18, 12))


def dust(w, h):
    im, d = canvas(w, h)
    for x, y, r in [(.18, .7, .2), (.34, .55, .28), (.52, .48, .34), (.7, .58, .26), (.85, .74, .18)]: d.ellipse(s(x * w - r * h, y * h - r * h, x * w + r * h, y * h + r * h), fill=(255, 255, 255, 215))
    d.rectangle(s(0, h * .95, w, h), fill=(0, 0, 0, 0)); return done(im, w, h)


def winframe(w, h):
    im, d = canvas(w, h); d.rounded_rectangle(s(10, 10, w - 10, h - 10), 18 * SS, outline=RED, width=16 * SS); d.rounded_rectangle(s(14, 14, w - 14, h - 14), 15 * SS, outline=(255, 226, 128), width=9 * SS); return done(im, w, h)


def burst(w, h, n):
    im, d = canvas(w, h); c = w / 2
    for i in range(n):
        a = i * 2 * math.pi / n; k = .12
        d.polygon([(c * SS, c * SS)] + [((c + c * .97 * math.cos(a + e)) * SS, (c + c * .97 * math.sin(a + e)) * SS) for e in (-k, k)], fill=GOLD + (255,) if i % 2 == 0 else (255, 236, 176, 255))
    return done(im, w, h)


def impact(w, h):
    im, d = canvas(w, h); c = w / 2
    for i in range(16):
        a = i * math.pi / 8; r0, r1 = c * .6, c * (.97 if i % 2 == 0 else .86); k = .09
        d.polygon([((c + r * math.cos(a + e)) * SS, (c + r * math.sin(a + e)) * SS) for r, e in ((r0, -k * .6), (r1, -k), (r1, k), (r0, k * .6))], fill=GOLD if i % 2 == 0 else PAPER, outline=INK, width=5 * SS)
    return done(im, w, h)


def tease(w, h):
    im, d = canvas(w, h); d.rounded_rectangle(s(12, 12, w - 12, h - 12), 22 * SS, outline=RED, width=22 * SS); d.rounded_rectangle(s(18, 18, w - 18, h - 18), 18 * SS, outline=(255, 226, 128), width=11 * SS); return done(im, w, h)


# ── plates ───────────────────────────────────────────────────────────────────────────────────────────────────────
def plate(w, h, fw, fh, lit=False, cy=.5, red=False):
    im, d = canvas(w, h); r = h * .16
    if red:
        for sx in (0, 1): d.polygon([((w * sx + (1 - 2 * sx) * x) * SS, y * h * SS) for x, y in ((4, cy - .2), (w * .2, cy - .2), (w * .2, cy + .3), (4, cy + .3), (w * .06, cy + .05))], fill=RED, outline=INK, width=6 * SS)
    x0 = w * .1 if red else 4; y0 = h * (cy - fh / 2 - .14) if red else 4; y1 = h * (cy + fh / 2 + .14) if red else h - 4
    d.rounded_rectangle(s(x0, y0, w - x0, y1), r * SS, fill=GOLD if red else GREEN, outline=INK, width=7 * SS)
    d.rounded_rectangle(s(x0 + 9, y0 + 9, w - x0 - 9, y1 - 9), r * .8 * SS, outline=RED if lit else GOLD, width=9 * SS)
    d.rounded_rectangle(s(w * (.5 - fw / 2), h * (cy - fh / 2), w * (.5 + fw / 2), h * (cy + fh / 2)), h * .08 * SS, fill=(255, 226, 128) if lit else PAPER, outline=INK, width=5 * SS)
    if red:
        for a in (-34, 0, 34): d.ellipse(s(w / 2 + a * 1.6 - 22, 6 + abs(a) * .5, w / 2 + a * 1.6 + 22, h * .28 + abs(a) * .3), fill=TEAL, outline=INK, width=5 * SS)
    return done(im, w, h)


def panel(w, h):
    im, d = canvas(w, h); d.rounded_rectangle(s(4, 4, w - 4, h - 4), 26 * SS, fill=GREEN, outline=INK, width=7 * SS)
    d.rounded_rectangle(s(34, 34, w - 34, h - 34), 14 * SS, fill=PAPER, outline=INK, width=5 * SS); d.rounded_rectangle(s(52, 52, w - 52, h - 52), 8 * SS, outline=GREEN, width=4 * SS); d.rounded_rectangle(s(62, 62, w - 62, h - 62), 6 * SS, outline=GREEN, width=2 * SS)
    for x in (4, w - 64):
        for y in (4, h - 64): d.rounded_rectangle(s(x, y, x + 60, y + 60), 12 * SS, fill=GOLD, outline=INK, width=5 * SS)
    return done(im, w, h)


def blackboard(w, h):
    im, d = canvas(w, h); d.rounded_rectangle(s(4, 34, w - 4, h - 30), 18 * SS, fill=GOLD, outline=INK, width=7 * SS); d.rounded_rectangle(s(30, 64, w - 30, h - 86), 8 * SS, fill=(27, 66, 56), outline=INK, width=5 * SS)
    d.ellipse(s(w / 2 - 40, 2, w / 2 + 40, 82), fill=GREEN, outline=INK, width=5 * SS); swan_mark(d, w / 2 * SS, 42 * SS, 28 * SS, PAPER)
    d.rounded_rectangle(s(14, h - 84, w - 14, h - 58), 6 * SS, fill=KRAFT, outline=INK, width=5 * SS); d.rounded_rectangle(s(70, h - 100, 130, h - 84), 5 * SS, fill=PAPER, outline=INK, width=3 * SS); return done(im, w, h)


def strike(w, h):
    im, d = canvas(w, h); d.polygon([(x * w * SS, y * h * SS) for x, y in ((.01, .72), (.3, .5), (.98, .12), (.99, .34), (.4, .74), (.02, .96))], fill=RED); return done(im, w, h)


def salecounter(w, h):
    im, d = canvas(w, h); d.rounded_rectangle(s(4, 4, w - 4, h - 4), 24 * SS, fill=GREEN, outline=INK, width=7 * SS); d.rounded_rectangle(s(14, 14, w - 14, h - 14), 18 * SS, outline=GOLD, width=9 * SS)
    d.rounded_rectangle(s(62, 34, 718, 214), 14 * SS, fill=PAPER, outline=INK, width=5 * SS); d.rounded_rectangle(s(58, 242, 722, 296), 26 * SS, fill=(18, 40, 34), outline=INK, width=4 * SS); return done(im, w, h)


def pill(w, h, rgb, rim=False):
    im, d = canvas(w, h); d.rounded_rectangle(s(1, 1, w - 1, h - 1), h * SS / 2, fill=rgb, outline=GOLD if rim else INK, width=max(2, int(h * .09 * SS))); return done(im, w, h)


def stamp(w, h):
    im, d = canvas(w, h); d.ellipse(s(20, 40, w - 20, h - 40), outline=GOLD, width=26 * SS); text(d, (w / 2, h / 2 + 6), "SOLD!", 290, RED, PAPER, 9); im2 = im.rotate(5, resample=Image.BICUBIC); return done(im2, w, h)


def gavel(w, h):
    im = Image.new("RGBA", (w * SS, h * SS), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    d.line(s(190, 190, 460, 460), fill=INK, width=52 * SS); d.line(s(190, 190, 455, 455), fill=KRAFT, width=36 * SS)
    head = Image.new("RGBA", im.size, (0, 0, 0, 0)); h2 = ImageDraw.Draw(head)
    h2.rounded_rectangle(s(40, 100, 320, 250), 24 * SS, fill=KRAFT, outline=INK, width=8 * SS)
    for x in (70, 262): h2.rectangle(s(x, 100, x + 26, 250), fill=GOLD, outline=INK, width=5 * SS)
    im.alpha_composite(head.rotate(45, center=(180 * SS, 175 * SS), resample=Image.BICUBIC)); return done(im, w, h)


def logo(w, h):
    im, d = canvas(w, h); d.rounded_rectangle(s(4, 210, w - 4, h - 60), 70 * SS, fill=GREEN, outline=INK, width=14 * SS); d.rounded_rectangle(s(30, 236, w - 30, h - 86), 50 * SS, outline=GOLD, width=12 * SS)
    d.line(s(1330, 330, 1420, 200, 1370, 90), fill=INK, width=96 * SS, joint="curve"); d.line(s(1330, 336, 1420, 200, 1370, 90), fill=PAPER, width=74 * SS, joint="curve")
    d.ellipse(s(1270, 20, 1420, 150), fill=PAPER, outline=INK, width=11 * SS); d.polygon([(1290 * SS, 70 * SS), (1180 * SS, 120 * SS), (1292 * SS, 118 * SS)], fill=GOLD, outline=INK, width=8 * SS)
    text(d, (w / 2 - 60, 400), "SOLD TO", 280, PAPER, INK, 12); text(d, (w / 2, 720), "THE SWAN", 300, PAPER, INK, 12); return done(im, w, h)


# ── bet bar ──────────────────────────────────────────────────────────────────────────────────────────────────────
DARK = (23, 56, 47)


def bar(w, h, kind, lit=False):
    im, d = canvas(w, h)
    if kind == "console":
        d.rounded_rectangle(s(1, 1, w - 1, h - 1), 40 * SS, fill=GOLD, outline=INK, width=4 * SS); d.rounded_rectangle(s(10, 9, w - 10, h - 9), 32 * SS, fill=GREEN, outline=INK, width=2 * SS); d.rounded_rectangle(s(16, 15, w - 16, h - 15), 26 * SS, outline=PAPER, width=2 * SS)
    elif kind == "plate":
        d.rounded_rectangle(s(1, 1, w - 1, h - 1), 50 * SS, fill=shade(GOLD, 1.25) if lit else GOLD, outline=INK, width=5 * SS); d.rounded_rectangle(s(20, 20, w - 20, h - 20), 34 * SS, fill=DARK, outline=PAPER if lit else INK, width=(6 if lit else 3) * SS)
    elif kind in ("round", "roundon"):
        f = {("round", False): GREEN, ("round", True): TEAL, ("roundon", False): shade(GREEN, .6), ("roundon", True): shade(TEAL, .75)}[(kind, lit)]
        d.ellipse(s(2, 2, w - 3, h - 3), fill=GOLD, outline=INK, width=5 * SS); d.ellipse(s(14, 14, w - 15, h - 15), fill=PAPER); d.ellipse(s(19, 19, w - 20, h - 20), fill=f, outline=INK, width=2 * SS)
    elif kind == "spin":
        c = w / 2
        for i in range(36):
            a = i * math.pi / 18; r = c - 16; d.ellipse(s(c + r * math.cos(a) - 15, c + r * math.sin(a) - 15, c + r * math.cos(a) + 15, c + r * math.sin(a) + 15), fill=GOLD, outline=INK, width=4 * SS)
        d.ellipse(s(18, 18, w - 18, h - 18), fill=shade(GOLD, 1.25) if lit else GOLD, outline=INK, width=5 * SS); d.ellipse(s(60, 60, w - 60, h - 60), fill=PAPER, outline=INK, width=3 * SS); d.ellipse(s(76, 76, w - 76, h - 76), fill=(236, 98, 62) if lit else RED, outline=INK, width=5 * SS)
    elif kind == "buy":
        d.rounded_rectangle(s(1, 194, w - 1, 446), 26 * SS, fill=shade(GOLD, 1.25) if lit else GOLD, outline=INK, width=5 * SS); d.rounded_rectangle(s(20, 214, w - 20, 426), 14 * SS, fill=(255, 232, 160) if lit else PAPER, outline=INK, width=4 * SS)
    elif kind in ("tile", "tilehover", "tilesel"):
        d.rounded_rectangle(s(1, 1, w - 1, h - 1), 24 * SS, fill=GOLD, outline=INK, width=3 * SS); d.rounded_rectangle(s(8, 8, w - 8, h - 8), 18 * SS, fill={"tile": GREEN, "tilehover": TEAL, "tilesel": (236, 190, 84)}[kind], outline=INK, width=2 * SS)
    elif kind == "cta":
        d.rounded_rectangle(s(1, 1, w - 1, h - 1), 22 * SS, fill=GOLD, outline=INK, width=3 * SS); d.rounded_rectangle(s(6, 6, w - 6, h - 6), 18 * SS, fill=(236, 98, 62) if lit else RED, outline=INK, width=2 * SS)
    elif kind == "knob":
        d.ellipse(s(1, 1, w - 1, h - 1), fill=GOLD, outline=INK, width=3 * SS); d.ellipse(s(10, 10, w - 10, h - 10), fill=PAPER, outline=INK, width=2 * SS)
    return done(im, w, h)


def icon(w, h, name):
    im, d = canvas(w, h); c = w / 2; W = 26

    def line(pts, width=W, joint="curve"):
        for col, ex in ((INK, 14), (PAPER, 0)):
            p = [(x * SS, y * SS) for x, y in pts]; d.line(p, fill=col, width=int((width + ex) * SS), joint=joint)
            for x, y in (p[0], p[-1]): r = (width + ex) * SS / 2; d.ellipse([x - r, y - r, x + r, y + r], fill=col)

    def poly(pts):
        d.polygon([(x * SS, y * SS) for x, y in pts], fill=PAPER, outline=INK, width=8 * SS)

    def ring(r, a0=0, a1=360, width=24):
        d.arc(s(c - r - 7, c - r - 7, c + r + 7, c + r + 7), a0, a1, fill=INK, width=(width + 14) * SS); d.arc(s(c - r, c - r, c + r, c + r), a0 + 1, a1 - 1, fill=PAPER, width=width * SS)

    if name == "menu":
        for y in (70, 128, 186): line([(50, y), (206, y)])
    elif name == "close": line([(62, 62), (194, 194)], 30); line([(194, 62), (62, 194)], 30)
    elif name == "minus": line([(52, 128), (204, 128)], 34)
    elif name == "plus": line([(52, 128), (204, 128)], 34); line([(128, 52), (128, 204)], 34); d.line(s(60, 128, 196, 128), fill=PAPER, width=34 * SS)
    elif name in ("auto", "spin", "replay"):
        ring(80, 200, 340); ring(80, 20, 160); poly([(196, 60), (222, 128), (160, 112)]); poly([(60, 196), (34, 128), (96, 144)])
        if name == "auto": poly([(108, 92), (108, 164), (168, 128)])
        if name == "replay": poly([(112, 100), (112, 156), (158, 128)])
    elif name == "turbo": poly([(150, 26), (70, 144), (122, 144), (104, 230), (188, 104), (134, 104)])
    elif name == "turbo2":
        for x in (-46, 40): poly([(150 + x, 36), (84 + x, 144), (124 + x, 144), (108 + x, 220), (178 + x, 110), (136 + x, 110)])
    elif name == "info": ring(88); d.ellipse(s(112, 62, 144, 94), fill=PAPER, outline=INK, width=6 * SS); line([(128, 124), (128, 184)], 26)
    elif name == "paytable": poly([(28, 60), (120, 76), (120, 204), (28, 188)]); poly([(228, 60), (136, 76), (136, 204), (228, 188)])
    elif name == "settings":
        for i in range(8):
            a = i * math.pi / 4; line([(c + 60 * math.cos(a), c + 60 * math.sin(a)), (c + 88 * math.cos(a), c + 88 * math.sin(a))], 30)
        d.ellipse(s(52, 52, 204, 204), fill=PAPER, outline=INK, width=8 * SS); d.ellipse(s(98, 98, 158, 158), fill=(0, 0, 0, 0), outline=INK, width=8 * SS)
    elif name == "sound": poly([(30, 96), (76, 96), (124, 50), (124, 206), (76, 160), (30, 160)]); [d.arc(s(128 - r, 128 - r, 128 + r, 128 + r), -45, 45, fill=PAPER, width=16 * SS) for r in (54, 90)]
    elif name == "music": line([(98, 190), (98, 62), (196, 44), (196, 168)], 18); d.ellipse(s(52, 164, 110, 212), fill=PAPER, outline=INK, width=7 * SS); d.ellipse(s(150, 144, 208, 192), fill=PAPER, outline=INK, width=7 * SS)
    elif name == "play": poly([(74, 40), (74, 216), (214, 128)])
    elif name == "infinity":
        for x in (78, 178): d.ellipse(s(x - 52, 76, x + 52, 180), outline=INK, width=36 * SS)
        for x in (78, 178): d.ellipse(s(x - 45, 83, x + 45, 173), outline=PAPER, width=22 * SS)
    return done(im, w, h)


# ── cards, scenes ────────────────────────────────────────────────────────────────────────────────────────────────
def card(w, h, name, i):
    bg = [GOLD, TEAL, RED, GREEN, (214, 170, 70), MINT][i]; im, d = canvas(w, h, bg + (255,))
    d.rectangle(s(0, h * .78, w, h), fill=shade(bg, .75))
    if i in (0, 2):
        d.rounded_rectangle(s(w * .4, 24, w * .64, h - 30), 10 * SS, fill=GOLD if i == 2 else KRAFT, outline=INK, width=6 * SS); d.rectangle(s(w * .42, 42, w * .62, h - 50), fill=(27, 66, 56), outline=INK, width=4 * SS)
        for k in range(9): text(d, (w * .52, h - 72 - k * 27), str(k + 1), 24, PAPER)
        for k in range(1 if i == 0 else 2): d.line(s(w * .46, h - 66 - k * 27, w * .58, h - 78 - k * 27), fill=RED, width=9 * SS)
    elif i in (1, 3):
        draw_object(d, "H1", w * .52, h * .48, .56)
    else:
        for k in range(3 if i == 4 else 9):
            x = w * (.42 + .12 * k) if i == 4 else w * (.3 + .075 * k); y = h * (.3 if k == 1 else .55) if i == 4 else h * (.35 + .16 * (k % 2))
            d.rounded_rectangle(s(x - 4, y, x + 4, h), 2, fill=KRAFT, outline=INK, width=3 * SS); d.rounded_rectangle(s(x - 34, y - 40, x + 34, y + 28), 12 * SS, fill=[PAPER, RED, TEAL][k % 3], outline=INK, width=5 * SS)
    return done(im, w, h)


def room(w, h, scene, tall):
    wall, floor, col = {"mg": ((222, 214, 190), KRAFT, (196, 180, 146)), "fg": ((74, 120, 118), (122, 84, 54), (54, 94, 92)), "sale": ((238, 226, 200), (206, 178, 132), (216, 190, 140))}[scene]
    im, d = canvas(w, h, wall + (255,)); fy = h * (.72 if not tall else .7)
    d.rectangle(s(0, fy, w, h), fill=floor)
    for k in range(9): d.line([(w / 2 * SS, fy * SS), ((k - 1) * w / 7 * SS, h * SS)], fill=shade(floor, .85), width=5 * SS)
    d.rectangle(s(0, fy - 40, w, fy), fill=shade(col, .8), outline=INK, width=4 * SS)
    n = 7 if not tall else 4
    for k in range(n):
        x = (k + .5) * w / n; ww = w / n * .66; top = h * (.1 if not tall else .06)
        d.pieslice(s(x - ww / 2 - 10, top - 10, x + ww / 2 + 10, top + ww + 10), 180, 360, fill=INK); d.rectangle(s(x - ww / 2 - 10, top + ww / 2, x + ww / 2 + 10, fy - 70), fill=INK)
        d.pieslice(s(x - ww / 2, top, x + ww / 2, top + ww), 180, 360, fill=(0, 0, 0, 0)); d.rectangle(s(x - ww / 2, top + ww / 2 - 1, x + ww / 2, fy - 80), fill=(0, 0, 0, 0))
        d.rectangle(s(x - 4, top, x + 4, fy - 80), fill=col, outline=INK, width=2 * SS); d.rectangle(s(x - ww / 2, (top + fy) / 2, x + ww / 2, (top + fy) / 2 + 8), fill=col, outline=INK, width=2 * SS)
    for k in range(n + 1):
        x = k * w / n; d.rectangle(s(x - 14, 0, x + 14, fy - 40), fill=col, outline=INK, width=4 * SS)
    for x, y, bw, bh, c in ((.03, .8, .1, .16, RED), (.1, .84, .08, .12, TEAL), (.88, .8, .1, .16, GOLD), (.8, .86, .07, .1, GREEN)):
        d.rounded_rectangle(s(x * w, y * h, (x + bw) * w, (y + bh) * h), 8 * SS, fill=c, outline=INK, width=5 * SS); d.line(s((x + bw / 2) * w, y * h, (x + bw / 2) * w, (y + bh) * h), fill=PAPER, width=8 * SS)
    return done(im, w, h)


def sky(w, h, night):
    im, d = canvas(w, h, ((38, 78, 88) if night else MINT) + (255,)); d.rectangle(s(0, h * .45, w, h), fill=(52, 98, 104) if night else (232, 232, 208))
    if night:
        d.ellipse(s(w * .76, h * .08, w * .76 + 130, h * .08 + 130), fill=PAPER, outline=INK, width=4 * SS)
        for k in range(26): x, y = (k * 197) % w, (k * 83) % (h // 2); d.ellipse(s(x - 3, y - 3, x + 3, y + 3), fill=PAPER)
    for k in range(18): x = k * w / 17; d.ellipse(s(x - 70, h * .66 + (k % 3) * 14, x + 70, h * 1.1), fill=(30, 62, 58) if night else (120, 158, 126))
    return done(im, w, h)


def cloud(w, h, night):
    im, d = canvas(w, h); c = (120, 168, 172) if night else PAPER
    for x, y, r in ((.22, .66, .3), (.42, .46, .42), (.64, .52, .36), (.82, .7, .26)): d.ellipse(s(x * w - r * h, y * h - r * h, x * w + r * h, y * h + r * h), fill=c, outline=INK, width=4 * SS)
    d.rectangle(s(w * .16, h * .6, w * .88, h * .94), fill=c); d.line(s(w * .1, h * .95, w * .92, h * .95), fill=INK, width=4 * SS); return done(im, w, h)


def flock(w, h, up):
    im, d = canvas(w, h)
    for x, y in ((40, 90), (95, 60), (150, 34), (205, 62), (260, 92)):
        k = -18 if up else 14; d.line(s(x - 22, y + k, x, y, x + 22, y + k), fill=GREEN, width=9 * SS, joint="curve")
    return done(im, w, h)


def fan(w, h):
    im, d = canvas(w, h); c = w / 2
    for k in range(4):
        a = k * math.pi / 2; d.polygon([((c + r * math.cos(a + e)) * SS, (c + r * math.sin(a + e)) * SS) for r, e in ((30, -.6), (c * .95, -.16), (c * .95, .16), (30, .6))], fill=GOLD, outline=INK, width=6 * SS)
    d.ellipse(s(c - 34, c - 34, c + 34, c + 34), fill=KRAFT, outline=INK, width=6 * SS); return done(im, w, h)


def lamp(w, h, rgb):
    im, d = canvas(w, h); d.rectangle(s(w / 2 - 4, 0, w / 2 + 4, h * .66), fill=INK); d.pieslice(s(8, h * .6, w - 8, h * 1.2), 180, 360, fill=rgb, outline=INK, width=6 * SS); d.ellipse(s(w / 2 - 24, h * .86, w / 2 + 24, h * .96), fill=(255, 240, 190), outline=INK, width=4 * SS); return done(im, w, h)


def perch(w, h):
    im, d = canvas(w, h); d.line(s(w / 2, 0, 24, h - 40), fill=INK, width=7 * SS); d.line(s(w / 2, 0, w - 24, h - 40), fill=INK, width=7 * SS); d.rounded_rectangle(s(6, h - 52, w - 6, h - 24), 12 * SS, fill=KRAFT, outline=INK, width=5 * SS); return done(im, w, h)


def curtain(w, h):
    im, d = canvas(w, h); d.polygon([(x * w * SS, y * h * SS) for x, y in ((.3, .02), (.7, .02), (.96, .98), (.04, .98))], fill=PAPER, outline=INK, width=6 * SS)
    for k in range(4): d.line(s(w * (.38 + .08 * k), h * .04, w * (.2 + .2 * k), h * .97), fill=shade(PAPER, .8), width=5 * SS)
    d.rounded_rectangle(s(w * .22, 0, w * .78, h * .04), 6 * SS, fill=GOLD, outline=INK, width=4 * SS); return done(im, w, h)


def pendulum(w, h):
    im, d = canvas(w, h); d.rectangle(s(w / 2 - 6, 0, w / 2 + 6, h - 90), fill=GOLD, outline=INK, width=3 * SS); d.ellipse(s(6, h - 104, w - 6, h - 6), fill=GOLD, outline=INK, width=6 * SS); return done(im, w, h)


def lantern(w, h, rgb):
    im, d = canvas(w, h); d.rectangle(s(w / 2 - 3, 0, w / 2 + 3, 110), fill=INK); d.ellipse(s(8, 100, w - 8, 264), fill=rgb, outline=INK, width=6 * SS)
    for k in (.3, .5, .7): d.arc(s(w * (.5 - abs(.5 - k) - .02), 100, w * (.5 + abs(.5 - k) + .02), 264), 0, 360, fill=shade(rgb, .75), width=3 * SS)
    d.rounded_rectangle(s(w / 2 - 34, 92, w / 2 + 34, 112), 5 * SS, fill=GOLD, outline=INK, width=4 * SS); d.rectangle(s(w / 2 - 5, 262, w / 2 + 5, 296), fill=RED); return done(im, w, h)


def tablelamp(w, h):
    im, d = canvas(w, h); d.rectangle(s(w / 2 - 9, 130, w / 2 + 9, h - 26), fill=GOLD, outline=INK, width=4 * SS); d.ellipse(s(w / 2 - 60, h - 44, w / 2 + 60, h), fill=GOLD, outline=INK, width=5 * SS)
    d.polygon([(x * SS, y * SS) for x, y in ((60, 10), (w - 60, 10), (w - 8, 150), (8, 150))], fill=(255, 226, 128), outline=INK, width=6 * SS); return done(im, w, h)


def pennants(w, h):
    im, d = canvas(w, h); y = lambda x: 12 + 60 * (1 - ((x - w / 2) / (w / 2)) ** 2)
    d.line([(x * SS, y(x) * SS) for x in range(0, w + 1, 10)], fill=INK, width=5 * SS)
    for k in range(5):
        x = 30 + k * (w - 60) / 5; ww = (w - 60) / 5 - 14; d.polygon([(x * SS, y(x) * SS), ((x + ww) * SS, y(x + ww) * SS), ((x + ww / 2) * SS, (y(x + ww / 2) + 84) * SS)], fill=GOLD if k % 2 == 0 else PAPER, outline=INK, width=5 * SS)
    return done(im, w, h)


def crowd(w, h, i):
    im, d = canvas(w, h); c = [(52, 74, 66), (70, 58, 48), (44, 62, 70), (58, 52, 56), (84, 66, 48), (40, 78, 72), (72, 64, 58), (62, 72, 56)][i - 1]
    d.pieslice(s(14, 120, w - 14, h * 1.6), 180, 360, fill=c, outline=INK, width=6 * SS); d.ellipse(s(w / 2 - 58, 44, w / 2 + 58, 164), fill=shade(c, 1.15), outline=INK, width=6 * SS)
    if i in (1, 5): d.ellipse(s(w / 2 - 84, 34, w / 2 + 84, 70), fill=shade(GOLD, .8), outline=INK, width=5 * SS); d.pieslice(s(w / 2 - 46, 2, w / 2 + 46, 90), 180, 360, fill=shade(GOLD, .8), outline=INK, width=5 * SS)
    return done(im, w, h)


def winbg(w, h, i):
    bg = [(236, 190, 84), TEAL, RED, (240, 176, 60)][i]; im, d = canvas(w, h, bg + (255,)); c = shade(bg, 1.18)
    for k in range(0, 24, 2):
        a = k * math.pi / 12; d.polygon([(w / 2 * SS, h / 2 * SS)] + [((w / 2 + 1300 * math.cos(a + e)) * SS, (h / 2 + 1300 * math.sin(a + e)) * SS) for e in (0, math.pi / 12)], fill=c)
    d.ellipse(s(w * .18, h * .2, w * .82, h * .8), fill=shade(bg, 1.35))
    for k in range(3 + i):
        for sx in (0, 1):
            x = 20 + k * 74; y = h - 150 - k * 60 + (k % 2) * 40; x = x if not sx else w - x - 170; d.rounded_rectangle(s(x, y, x + 170, h), 10 * SS, fill=[RED, TEAL, GREEN, GOLD, KRAFT, PAPER][(k + sx) % 6], outline=INK, width=6 * SS)
    return done(im, w, h)


def fall(w, h, kind, i):
    im, d = canvas(w, h); c = [TEAL, GOLD, RED, PAPER, GREEN, KRAFT][(i - 1) % 6]
    if kind == "feather": d.polygon([(x * SS, y * SS) for x, y in ((80, 6), (116, 50), (106, 120), (80, 142), (54, 120), (44, 50))], fill=c, outline=INK, width=5 * SS); d.line(s(80, 20, 80, 156), fill=INK, width=4 * SS)
    elif kind == "ribbon": d.line([(x * SS, (80 + 34 * math.sin(x / 14 + i)) * SS) for x in range(10, 151, 4)], fill=INK, width=26 * SS, joint="curve"); d.line([(x * SS, (80 + 34 * math.sin(x / 14 + i)) * SS) for x in range(12, 149, 4)], fill=c, width=16 * SS, joint="curve")
    elif kind == "note": d.polygon([(x * SS, y * SS) for x, y in ((20, 60), (90, 34), (142, 62), (72, 96))], fill=PAPER, outline=INK, width=5 * SS); d.polygon([(x * SS, y * SS) for x, y in ((20, 60), (72, 96), (70, 128), (22, 92))], fill=shade(PAPER, .82), outline=INK, width=5 * SS)
    else: d.ellipse(s(18 + i * 3, 18, 142 - i * 3, 142), fill=GOLD, outline=INK, width=6 * SS); d.ellipse(s(38 + i * 3, 38, 122 - i * 3, 122), outline=shade(GOLD, .7), width=5 * SS)
    return done(im, w, h)


def door(w, h, side):
    im, d = canvas(w, h, GREEN + (255,)); gap = w if side < 0 else 0; o = -1 if side < 0 else 1
    for x0, x1 in ((40, 440), (500, 900)):
        a, b = sorted((gap + o * x0, gap + o * x1))
        for y0, y1 in ((60, 560), (640, 1140)): d.rounded_rectangle(s(a, y0, b, y1), 18 * SS, fill=shade(GREEN, .82), outline=GOLD, width=10 * SS)
    d.ellipse(s(gap - 270, 330, gap + 270, 870), fill=GOLD, outline=INK, width=10 * SS); d.ellipse(s(gap - 230, 370, gap + 230, 830), fill=PAPER, outline=INK, width=6 * SS); swan_mark(d, gap * SS, 600 * SS, 170 * SS, TEAL)
    d.line(s(gap, 0, gap, h), fill=INK, width=12 * SS); return done(im, w, h)


def cast(w, h, who):
    im, d = canvas(w, h); ln = 9 * SS
    if who == "mg":
        d.pieslice(s(150, 380, 610, 1500), 180, 360, fill=GREEN, outline=INK, width=ln); d.ellipse(s(270, 90, 520, 340), fill=PAPER, outline=INK, width=ln); d.line(s(420, 320, 400, 460), fill=PAPER, width=110 * SS)
        d.polygon([(x * SS, y * SS) for x, y in ((300, 190), (20, 300), (300, 280))], fill=GOLD, outline=INK, width=ln); d.pieslice(s(40, 200, 330, 430), 20, 175, fill=shade(GOLD, 1.3), outline=INK, width=ln)
        d.ellipse(s(300, 150, 370, 220), fill=(255, 255, 255), outline=INK, width=ln); d.ellipse(s(318, 172, 344, 198), fill=INK)
        d.rounded_rectangle(s(60, 860, 640, 1100), 16 * SS, fill=KRAFT, outline=INK, width=ln); d.line(s(250, 700, 130, 640), fill=INK, width=26 * SS); d.rounded_rectangle(s(60, 580, 190, 690), 14 * SS, fill=KRAFT, outline=INK, width=ln)
    else:
        d.pieslice(s(130, 480, 640, 1600), 180, 360, fill=PAPER, outline=INK, width=ln)
        d.line(s(420, 640, 480, 420, 380, 180), fill=INK, width=118 * SS, joint="curve"); d.line(s(420, 660, 480, 420, 380, 180), fill=PAPER, width=98 * SS, joint="curve"); d.ellipse(s(270, 80, 450, 250), fill=PAPER, outline=INK, width=ln)
        d.polygon([(x * SS, y * SS) for x, y in ((290, 150), (130, 220), (296, 212))], fill=GOLD, outline=INK, width=ln); d.ellipse(s(300, 130, 340, 170), fill=INK); d.rectangle(s(408, 430, 520, 480), fill=TEAL)
        d.rounded_rectangle(s(120, 560, 140, 900), 6 * SS, fill=KRAFT, outline=INK, width=5 * SS); d.rounded_rectangle(s(30, 380, 230, 580), 34 * SS, fill=RED, outline=INK, width=ln)
    return done(im, w, h)
