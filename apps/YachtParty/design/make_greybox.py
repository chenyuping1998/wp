"""Greybox (灰階過渡版) art for Starboard Sweetheart (2026-12-04, house rule D5).

    /Applications/anaconda3/bin/python3 design/make_greybox.py            # tiles + logo + favicon
    /Applications/anaconda3/bin/python3 design/make_greybox.py --grey-inherited

1. Writes static/assets/yacht/*.png: one labelled grey tile per new symbol and
   BONUS cell (keys yp*, src/game/assets.ts). Numbers that change at runtime
   (guest multipliers, booth totals) are NOT baked in - the client prints them
   (house rule: numbers never on art). The guest tiers differ by the number of
   pips on the tile and by tone, so every tier reads apart before the art.
2. Overwrites the inherited wordmark (static/assets/tunnel/ttLogo.png) and the
   favicon with a plain "STARBOARD SWEETHEART" text placeholder (logo art pending).
3. --grey-inherited: converts every inherited raster still drawn by this game
   (static/assets/tunnel, castSpine43, castDrawn) to greyscale by luminance,
   keeping alpha. Idempotent (a grey image stays the same).

Every file here is interim: design/INTERIM.md lists them. Final art replaces a
file under the same name, so the swap is a file copy, not a code change.
Deterministic: same script, same pixels.
"""
from __future__ import annotations

import math
import os
import sys

from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
STATIC = os.path.join(HERE, "..", "static")
OUT = os.path.join(STATIC, "assets", "yacht")
TITLE = os.path.join(STATIC, "fonts", "yacht", "NunitoBlack.ttf")
BODY = os.path.join(os.path.dirname(os.path.abspath(__file__)), "fonts_src", "JosefinSans-variable.ttf")
S = 256

# (key, big code, name line, fill grey, ink grey, extra)
TILES = [
    ("ypH1", "H1", "SPORTS CAR", 70, 245, "high"),
    ("ypH2", "H2", "CHAMPAGNE", 85, 245, "high"),
    ("ypH3", "H3", "ROSE", 100, 245, "high"),
    ("ypH4", "H4", "WATCH", 115, 245, "high"),
    ("ypL1", "A", "", 205, 40, "low"),
    ("ypL2", "K", "", 205, 40, "low"),
    ("ypL3", "Q", "", 215, 40, "low"),
    ("ypL4", "J", "", 215, 40, "low"),
    ("ypL5", "10", "", 225, 40, "low"),
    ("ypF0", "GUEST", "", 175, 30, "guest"),
    ("ypF1", "GUEST", "", 175, 30, "pips1"),
    ("ypF2", "GUEST", "", 150, 20, "pips2"),
    ("ypF3", "GUEST", "", 120, 250, "pips3"),
    ("ypF4", "GUEST", "", 60, 250, "pips4"),
    ("ypS1", "LETTER", "SCATTER", 235, 20, "star"),
    ("ypS2", "VIP CARD", "SCATTER", 165, 15, "star"),
    ("ypW", "HOST", "WILD", 30, 250, "wild"),
    ("ypBOOTH", "BOOTH", "", 95, 245, "booth"),
    ("ypSEAT", "SEAT", "", 0, 120, "seat"),
]


def font(path: str, size: int) -> ImageFont.FreeTypeFont:
    return ImageFont.truetype(path, size)


def fit(draw: ImageDraw.ImageDraw, text: str, path: str, size: int, width: int) -> ImageFont.FreeTypeFont:
    while size > 10:
        f = font(path, size)
        if draw.textlength(text, font=f) <= width:
            return f
        size -= 2
    return font(path, size)


def star(cx: float, cy: float, r1: float, r2: float, n: int) -> list[tuple[float, float]]:
    return [
        (cx + (r1 if i % 2 == 0 else r2) * math.sin(math.pi * i / n), cy - (r1 if i % 2 == 0 else r2) * math.cos(math.pi * i / n))
        for i in range(2 * n)
    ]


def tile(key: str, code: str, name: str, fill: int, ink: int, extra: str) -> None:
    im = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    g = lambda v, a=255: (v, v, v, a)  # noqa: E731
    pad = 10
    if extra == "star":
        # house rule C6: a scatter reads special - a radial star, not a square card
        d.polygon(star(S / 2, S / 2, S / 2 - 4, S / 2 - 40, 12), fill=g(fill), outline=g(30), width=6)
        d.rectangle((24, S * 0.62, S - 24, S * 0.80), fill=g(30))
        f = fit(d, name, TITLE, 40, S - 60)
        d.text((S / 2, S * 0.71), name, font=f, fill=g(245), anchor="mm")
        f = fit(d, code, TITLE, 58, S - 80)
        d.text((S / 2, S * 0.42), code, font=f, fill=g(ink), anchor="mm")
    elif extra == "seat":
        d.rounded_rectangle((pad, pad, S - pad, S - pad), radius=26, outline=g(150, 200), width=6)
        f = font(BODY, 30)
        d.text((S / 2, S / 2), code, font=f, fill=g(150, 220), anchor="mm")
    else:
        d.rounded_rectangle((pad, pad, S - pad, S - pad), radius=26, fill=g(fill), outline=g(25), width=8)
        if extra == "low":
            f = fit(d, code, TITLE, 150, S - 70)
            d.text((S / 2, S / 2), code, font=f, fill=g(ink), anchor="mm")
        elif extra == "high":
            f = fit(d, code, TITLE, 120, S - 70)
            d.text((S / 2, S * 0.42), code, font=f, fill=g(ink), anchor="mm")
            f = fit(d, name, BODY, 34, S - 50)
            d.text((S / 2, S * 0.78), name, font=f, fill=g(ink), anchor="mm")
        elif extra.startswith("pips"):
            # the guest: tier pips along the top, her name, and a clear field at the bottom for the
            # client's multiplier tag (house rule C4: readable at every tier)
            n = int(extra[-1])
            for i in range(n):
                x = S / 2 + (i - (n - 1) / 2) * 34
                d.polygon(star(x, 46, 15, 6, 5), fill=g(ink))
            f = fit(d, code, TITLE, 64, S - 60)
            d.text((S / 2, S * 0.40), code, font=f, fill=g(ink), anchor="mm")
            f = font(BODY, 26)
            d.text((S / 2, S * 0.56), f"TIER {n}", font=f, fill=g(ink), anchor="mm")
            d.rounded_rectangle((34, S * 0.66, S - 34, S - 26), radius=14, fill=g(245), outline=g(25), width=4)
        elif extra == "guest":
            # the base game's guest: no value (EVENTS.md), so no tag field
            f = fit(d, code, TITLE, 78, S - 60)
            d.text((S / 2, S / 2), code, font=f, fill=g(ink), anchor="mm")
        elif extra == "wild":
            f = fit(d, code, TITLE, 96, S - 70)
            d.text((S / 2, S * 0.40), code, font=f, fill=g(ink), anchor="mm")
            d.rectangle((pad + 4, S * 0.64, S - pad - 4, S * 0.84), fill=g(245))
            f = fit(d, name, TITLE, 52, S - 80)
            d.text((S / 2, S * 0.74), name, font=f, fill=g(20), anchor="mm")
        elif extra == "booth":
            f = fit(d, code, TITLE, 70, S - 60)
            d.text((S / 2, S * 0.30), code, font=f, fill=g(ink), anchor="mm")
            d.rounded_rectangle((30, S * 0.50, S - 30, S - 30), radius=14, fill=g(245), outline=g(25), width=4)
    im.save(os.path.join(OUT, f"{key}.png"))


def logo() -> None:
    w, h = 1200, 450
    im = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.rounded_rectangle((8, 60, w - 8, h - 60), radius=40, fill=(235, 235, 235, 255), outline=(30, 30, 30, 255), width=10)
    # the game's name on two lines (the wordmark is drawn small, top right)
    f = fit(d, "SWEETHEART", TITLE, 112, w - 140)  # the longer word sets the size for both
    d.text((w / 2, h / 2 - 62), "STARBOARD", font=f, fill=(30, 30, 30, 255), anchor="mm")
    d.text((w / 2, h / 2 + 50), "SWEETHEART", font=f, fill=(30, 30, 30, 255), anchor="mm")
    f = font(BODY, 28)
    d.text((w / 2, h - 84), "GREYBOX", font=f, fill=(110, 110, 110, 255), anchor="mm")
    im.save(os.path.join(STATIC, "assets", "tunnel", "ttLogo.png"))
    with open(os.path.join(STATIC, "favicon.svg"), "w", encoding="utf-8") as handle:
        handle.write(
            '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 64 64">'
            '<rect x="2" y="2" width="60" height="60" rx="12" fill="#e6e6e6" stroke="#1a1a1a" stroke-width="4"/>'
            '<text x="32" y="43" font-family="sans-serif" font-weight="800" font-size="28" text-anchor="middle" fill="#1a1a1a">SS</text>'
            "</svg>\n"
        )


def grey_inherited() -> None:
    roots = [os.path.join(STATIC, "assets", d) for d in ("tunnel", "castSpine43", "castDrawn")]
    done = 0
    for root in roots:
        for folder, _dirs, files in os.walk(root):
            for name in sorted(files):
                ext = os.path.splitext(name)[1].lower()
                if ext not in (".png", ".webp", ".jpg", ".jpeg"):
                    continue
                path = os.path.join(folder, name)
                with Image.open(path) as im:
                    im.load()
                    alpha = im.getchannel("A") if im.mode in ("RGBA", "LA") or "transparency" in im.info else None
                    lum = im.convert("RGB").convert("L")
                    out = Image.merge("RGBA", (lum, lum, lum, alpha)) if alpha is not None else lum.convert("RGB")
                if ext == ".webp":
                    out.save(path, "WEBP", quality=90, method=4)
                elif ext == ".png":
                    out.save(path, "PNG")
                else:
                    out.save(path, "JPEG", quality=90)
                done += 1
    print(f"greyed {done} inherited rasters")


if __name__ == "__main__":
    os.makedirs(OUT, exist_ok=True)
    for spec in TILES:
        tile(*spec)
    logo()
    print(f"wrote {len(TILES)} tiles to {os.path.relpath(OUT)} + logo + favicon")
    if "--grey-inherited" in sys.argv:
        grey_inherited()
