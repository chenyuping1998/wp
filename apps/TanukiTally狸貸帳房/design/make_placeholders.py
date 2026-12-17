"""Grey interim placeholders for Tunnel Teller (2026-11-27).

    /Applications/anaconda3/bin/python3 design/make_placeholders.py

Writes static/assets/tunnel/*.png, one file per asset key the game draws
(src/game/assets.ts points every key at these files). Final art replaces a
file under the same name, so swapping in the delivered art is a file copy, not
a code change. Every placeholder is neutral grey with its name printed on it;
numbers that change at runtime (ore multipliers, coin values, sack WILD xN,
amounts) are NOT baked in - the client prints them (house rule: numbers never
on art).

The list of files, sizes and what each stands for is design/INTERIM.md.
Deterministic: same script, same pixels.
"""
from __future__ import annotations

import math
import os

from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "..", "static", "assets", "tunnel")
FONT = "/System/Library/Fonts/Supplemental/Arial Bold.ttf"

INK = (40, 40, 40, 255)
LIGHT = (235, 235, 235, 255)
CLEAR = (0, 0, 0, 0)


def font(size: int) -> ImageFont.FreeTypeFont:
    return ImageFont.truetype(FONT, size)


def grey(v: int, a: int = 255) -> tuple:
    return (v, v, v, a)


def text_block(d: ImageDraw.ImageDraw, cx: float, cy: float, lines: list[str], size: int, fill=INK, max_w: float | None = None):
    """Centred multi-line label, shrunk to fit max_w."""
    while True:
        f = font(size)
        widths = [d.textbbox((0, 0), line, font=f)[2] for line in lines]
        if max_w is None or max(widths) <= max_w or size <= 10:
            break
        size -= 2
    line_h = size * 1.12
    top = cy - line_h * len(lines) / 2
    for i, line in enumerate(lines):
        w = d.textbbox((0, 0), line, font=f)[2]
        d.text((cx - w / 2, top + i * line_h), line, font=f, fill=fill)


def save(img: Image.Image, name: str):
    img.save(os.path.join(OUT, name + ".png"), optimize=True)


def plate(w: int, h: int, fill: int, border: int = 60, radius: int = 28, width: int = 8, pad: int = 8) -> tuple[Image.Image, ImageDraw.ImageDraw]:
    img = Image.new("RGBA", (w, h), CLEAR)
    d = ImageDraw.Draw(img)
    d.rounded_rectangle((pad, pad, w - pad, h - pad), radius=radius, fill=grey(fill), outline=grey(border), width=width)
    return img, d


def polygon_symbol(w: int, h: int, points: list[tuple[float, float]], fill: int, label: list[str], size: int, label_fill=INK, label_y=0.5):
    img = Image.new("RGBA", (w, h), CLEAR)
    d = ImageDraw.Draw(img)
    d.polygon([(x * w, y * h) for x, y in points], fill=grey(fill), outline=grey(45))
    # thicker outline
    pts = [(x * w, y * h) for x, y in points]
    d.line(pts + [pts[0]], fill=grey(45), width=8, joint="curve")
    text_block(d, w / 2, h * label_y, label, size, fill=label_fill, max_w=w * 0.72)
    return img


def star(n: int, outer: float, inner: float, cx=0.5, cy=0.5, rot=-math.pi / 2):
    pts = []
    for i in range(n * 2):
        r = outer if i % 2 == 0 else inner
        a = rot + i * math.pi / n
        pts.append((cx + r * math.cos(a), cy + r * math.sin(a)))
    return pts


def regular(n: int, r: float, cx=0.5, cy=0.5, rot=-math.pi / 2):
    return [(cx + r * math.cos(rot + i * 2 * math.pi / n), cy + r * math.sin(rot + i * 2 * math.pi / n)) for i in range(n)]


# ---------------------------------------------------------------------------
def base_symbols():
    S = 256
    # paying symbols: highs mid grey, lows light grey; the name the art will carry
    pay = {
        "ttH1": ("H1", "GOLD LAMP", 150), "ttH2": ("H2", "PICKAXE", 150), "ttH3": ("H3", "MINE CART", 150),
        "ttH4": ("H4", "GOLD SCALES", 150), "ttL1": ("L1", "GEMS", 196), "ttL2": ("L2", "GEAR", 196), "ttL3": ("L3", "ROPE", 196),
    }
    for key, (code, name, v) in pay.items():
        img, d = plate(S, S, v, border=70 if code.startswith("H") else 120, radius=26)
        text_block(d, S / 2, S * 0.40, [code], 64)
        text_block(d, S / 2, S * 0.70, [name], 30, max_w=S * 0.82)
        save(img, key)
    # unflipped ore: a rough rock
    rock = [(0.18, 0.30), (0.40, 0.12), (0.70, 0.16), (0.88, 0.40), (0.84, 0.72), (0.58, 0.90), (0.26, 0.84), (0.10, 0.58)]
    save(polygon_symbol(S, S, rock, 112, ["ORE", "(UNFLIPPED)"], 34, label_fill=LIGHT), "ttC")
    # flipped ore: gold nugget WILD
    nugget = regular(6, 0.42)
    save(polygon_symbol(S, S, nugget, 214, ["GOLD", "NUGGET", "WILD"], 36), "ttW")
    # flipped ore: prize plate (the multiplier is printed by the client)
    img, d = plate(S, S, 222, border=60, radius=60)
    d.ellipse((30, 30, S - 30, S - 30), outline=grey(90), width=6)
    text_block(d, S / 2, S * 0.24, ["ORE PRIZE"], 24)
    save(img, "ttOrePrize")
    # sack WILD: a sack; "WILD xN" is printed by the client
    sack = [(0.30, 0.20), (0.42, 0.30), (0.58, 0.30), (0.70, 0.20), (0.66, 0.36), (0.86, 0.62), (0.80, 0.88), (0.20, 0.88), (0.14, 0.62), (0.34, 0.36)]
    save(polygon_symbol(S, S, sack, 176, ["SACK"], 34, label_y=0.52), "ttPOT")
    # dynamite scatter: a starburst so it reads special at a glance
    save(polygon_symbol(S, S, star(10, 0.48, 0.33), 92, ["DYNAMITE", "SCATTER"], 30, label_fill=LIGHT), "ttS")


def bonus_cells():
    S = 200
    up = {
        "ttUpCOINS": (["COPPER", "ORE PILE"], 170, "pile"),
        "ttUpGOLDS": (["SILVER", "ORE PILE"], 205, "pile"),
        "ttUpBULLION": (["GOLD", "BULLION"], 230, "bar"),
        "ttUpPOT": (["SACK"], 176, "sack"),
        "ttUpKEY": (["DYNAMITE", "(KEY)"], 92, "star"),
        "ttUpTELLER": (["TELLER", "(COLLECTOR)"], 128, "teller"),
    }
    for key, (label, v, shape) in up.items():
        if shape == "star":
            img = polygon_symbol(S, S, star(10, 0.47, 0.32), v, label, 26, label_fill=LIGHT)
        elif shape == "sack":
            sack = [(0.30, 0.20), (0.42, 0.30), (0.58, 0.30), (0.70, 0.20), (0.66, 0.36), (0.86, 0.62), (0.80, 0.88), (0.20, 0.88), (0.14, 0.62), (0.34, 0.36)]
            img = polygon_symbol(S, S, sack, v, label, 26)
        elif shape == "teller":
            img, d = plate(S, S, v, border=40, radius=90)
            d.ellipse((S * 0.36, S * 0.14, S * 0.64, S * 0.42), fill=grey(200), outline=grey(40), width=4)
            text_block(d, S / 2, S * 0.66, label, 22, fill=LIGHT, max_w=S * 0.8)
        elif shape == "bar":
            img = polygon_symbol(S, S, [(0.12, 0.66), (0.26, 0.34), (0.74, 0.34), (0.88, 0.66)], v, label, 24, label_y=0.5)
        else:
            img = polygon_symbol(S, S, [(0.10, 0.80), (0.30, 0.36), (0.50, 0.22), (0.70, 0.36), (0.90, 0.80)], v, label, 24, label_y=0.6)
        save(img, key)
    low = {
        "ttLoBRONZE": (["COPPER", "COIN"], 150, 1),
        "ttLoSILVER": (["SILVER", "COIN"], 205, 2),
        "ttLoGOLD": (["GOLD", "COIN"], 232, 3),
    }
    for key, (label, v, rings) in low.items():
        img = Image.new("RGBA", (S, S), CLEAR)
        d = ImageDraw.Draw(img)
        d.ellipse((14, 14, S - 14, S - 14), fill=grey(v), outline=grey(45), width=8)
        for r in range(rings):
            k = 30 + r * 10
            d.ellipse((k, k, S - k, S - k), outline=grey(90), width=3)
        text_block(d, S / 2, S * 0.30, label, 20, max_w=S * 0.7)
        save(img, key)
    img, d = plate(S, S, 70, border=50, radius=18, width=4)
    text_block(d, S / 2, S / 2, ["EMPTY"], 22, fill=grey(120))
    save(img, "ttLoEMPTY")
    rock = [(0.10, 0.30), (0.34, 0.10), (0.66, 0.12), (0.90, 0.32), (0.92, 0.70), (0.66, 0.92), (0.30, 0.90), (0.08, 0.68)]
    img = polygon_symbol(S, S, rock, 96, ["LOCKED", "(ROCK)"], 24, label_fill=LIGHT)
    save(img, "ttLoLOCKED")
    sack = [(0.30, 0.20), (0.42, 0.30), (0.58, 0.30), (0.70, 0.20), (0.66, 0.36), (0.86, 0.62), (0.80, 0.88), (0.20, 0.88), (0.14, 0.62), (0.34, 0.36)]
    save(polygon_symbol(S, S, sack, 176, ["SACK"], 24, label_y=0.38), "ttLoPOT")
    img, d = plate(S, S, 128, border=40, radius=90)
    d.ellipse((S * 0.38, S * 0.10, S * 0.62, S * 0.34), fill=grey(200), outline=grey(40), width=4)
    text_block(d, S / 2, S * 0.46, ["TELLER"], 22, fill=LIGHT)
    save(img, "ttLoTELLER")
    # vaults: one per column under the grid
    W, H = 200, 160
    img, d = plate(W, H, 84, border=30, radius=14)
    d.ellipse((W / 2 - 34, H * 0.18, W / 2 + 34, H * 0.18 + 68), outline=grey(170), width=6)
    text_block(d, W / 2, H * 0.80, ["VAULT", "(LOCKED)"], 18, fill=LIGHT)
    save(img, "ttVaultClosed")
    img, d = plate(W, H, 186, border=40, radius=14)
    text_block(d, W / 2, H * 0.20, ["VAULT OPEN"], 18)
    save(img, "ttVaultOpen")


def scenes():
    for key, label, size in (
        ("ttBgBase", ["MINE BACKGROUND", "(placeholder - mine tunnel, object layers to come)"], (1920, 1080)),
        ("ttBgBasePortrait", ["MINE BACKGROUND", "(placeholder, portrait)"], (1080, 1920)),
        ("ttBgBonus", ["BANK VAULT BACKGROUND", "(placeholder - underground vault, object layers to come)"], (1920, 1080)),
        ("ttBgBonusPortrait", ["BANK VAULT BACKGROUND", "(placeholder, portrait)"], (1080, 1920)),
    ):
        w, h = size
        img = Image.new("RGBA", size, grey(150))
        d = ImageDraw.Draw(img)
        bonus = "Bonus" in key
        for y in range(h):  # a gentle vertical gradient, lighter at the centre
            t = abs(y / h - 0.45)
            v = int((176 if bonus else 162) - t * 70)
            d.line((0, y, w, y), fill=grey(v))
        step = 120
        for x in range(-h, w, step):  # faint diagonal hatching so motion reads
            d.line((x, 0, x + h, h), fill=grey(150 if bonus else 140), width=2)
        # the label sits low in a corner, out from behind the boards
        text_block(d, w * 0.5, h * 0.012 + 14, [label[0] + "  " + label[1]], 14, fill=grey(118), max_w=w * 0.6)
        save(img, key)
    # the transition cover (the art is a dynamite blast into the vault / the vault door closing)
    for key, label in (("ttTransitionIn", ["TRANSITION", "DYNAMITE BLAST INTO THE VAULT", "(placeholder)"]),
                       ("ttTransitionOut", ["TRANSITION", "VAULT DOOR CLOSES", "(placeholder)"])):
        img = Image.new("RGBA", (1920, 1080), grey(58))
        d = ImageDraw.Draw(img)
        for r in range(0, 1400, 70):
            d.ellipse((960 - r, 540 - r, 960 + r, 540 + r), outline=grey(70), width=6)
        text_block(d, 960, 540, label, 64, fill=grey(200))
        save(img, key)


def board_and_panels():
    # base board wells: 5 x 3 cells of 160 (the client draws symbols on top)
    cell = 160
    w, h = cell * 5, cell * 3
    img = Image.new("RGBA", (w, h), CLEAR)
    d = ImageDraw.Draw(img)
    for r in range(5):
        for c in range(3):
            d.rounded_rectangle((r * cell + 4, c * cell + 4, (r + 1) * cell - 4, (c + 1) * cell - 4), radius=14, fill=grey(92))
    save(img, "ttBoardWells")
    # base board housing: FRAME_SCALE 1.1 around the 800 x 480 wells, hollow
    fw, fh = int(w * 1.1), int(h * 1.1)
    img = Image.new("RGBA", (fw, fh), CLEAR)
    d = ImageDraw.Draw(img)
    d.rounded_rectangle((0, 0, fw - 1, fh - 1), radius=34, fill=grey(78))
    ix, iy = (fw - w) / 2, (fh - h) / 2
    d.rounded_rectangle((ix - 6, iy - 6, ix + w + 6, iy + h + 6), radius=18, fill=CLEAR)
    d.rounded_rectangle((3, 3, fw - 4, fh - 4), radius=32, outline=grey(40), width=6)
    text_block(d, fw - 130, fh - iy / 2, ["BOARD FRAME (placeholder)"], 12, fill=grey(150))
    save(img, "ttBoardFrame")
    # BONUS board back: 640 x 720 design units at 1.5x
    k = 1.5
    W, H = int(640 * k), int(720 * k)
    img = Image.new("RGBA", (W, H), CLEAR)
    d = ImageDraw.Draw(img)
    d.rounded_rectangle((0, 0, W - 1, H - 1), radius=int(28 * k), fill=grey(84, 235), outline=grey(40), width=6)
    text_block(d, W / 2, 14 * k, ["BONUS BOARD (placeholder)"], int(13 * k), fill=grey(160))
    save(img, "ttBonusBack")
    # entry / settlement panel and its button
    img, d = plate(1000, 640, 205, border=40, radius=40, width=10)
    d.rounded_rectangle((40, 40, 960, 600), radius=26, outline=grey(120), width=4)
    text_block(d, 500, 70, ["PANEL (placeholder)"], 22, fill=grey(120))
    save(img, "ttPanel")
    img, d = plate(360, 120, 92, border=30, radius=56, width=8)
    save(img, "ttPanelButton")
    img, d = plate(360, 120, 120, border=30, radius=56, width=8)
    save(img, "ttPanelButtonHover")
    # big-win plates: the tier word is art (the reference builds it from letter images)
    for i, word in enumerate(["BIG WIN", "SUPER WIN", "MEGA WIN", "EPIC WIN"]):
        img, d = plate(1000, 360, 200 - i * 22, border=35, radius=50, width=12)
        text_block(d, 500, 110, [word], 96, fill=grey(30 if i < 2 else 245))
        text_block(d, 500, 330, [f"WIN TIER {i + 2} (placeholder)"], 18, fill=grey(90 if i < 2 else 200))
        save(img, f"ttWinTier{i + 2}")
    # logo
    img = Image.new("RGBA", (640, 240), CLEAR)
    d = ImageDraw.Draw(img)
    d.rounded_rectangle((6, 6, 634, 234), radius=30, fill=grey(60, 220), outline=grey(200), width=6)
    text_block(d, 320, 104, ["TUNNEL TELLER"], 66, fill=grey(235))
    text_block(d, 320, 190, ["LOGO (placeholder)"], 22, fill=grey(170))
    save(img, "ttLogo")


# The cast is no longer a placeholder (2026-11-28): the two Spine 4.3 rigs are packed by
# design/build_game_cast.py into static/assets/castSpine43/.


def fx():
    S = 128
    img = Image.new("RGBA", (S, S), CLEAR)
    d = ImageDraw.Draw(img)
    for r in range(60, 0, -4):
        a = int(255 * (1 - r / 60) ** 1.4)
        d.ellipse((S / 2 - r, S / 2 - r, S / 2 + r, S / 2 + r), fill=grey(250, a))
    save(img, "ttSpark")
    S = 256
    img = Image.new("RGBA", (S, S), CLEAR)
    d = ImageDraw.Draw(img)
    d.ellipse((10, 10, S - 10, S - 10), outline=grey(245, 230), width=14)
    for i in range(12):
        a = i * math.pi / 6
        d.line((S / 2 + 70 * math.cos(a), S / 2 + 70 * math.sin(a), S / 2 + 118 * math.cos(a), S / 2 + 118 * math.sin(a)), fill=grey(245, 230), width=8)
    save(img, "ttBurst")


def bar():
    # spin disc: rest / hover / press / disabled
    S = 512
    for key, v, ring in (("ttUiSpin", 150, 70), ("ttUiSpinHover", 172, 70), ("ttUiSpinPress", 128, 60), ("ttUiSpinDisabled", 110, 90)):
        img = Image.new("RGBA", (S, S), CLEAR)
        d = ImageDraw.Draw(img)
        d.ellipse((12, 12, S - 12, S - 12), fill=grey(ring), outline=grey(35), width=12)
        d.ellipse((56, 56, S - 56, S - 56), fill=grey(v), outline=grey(55), width=6)
        save(img, key)
    S = 256
    for key, v in (("ttUiButton", 160), ("ttUiButtonHover", 185), ("ttUiButtonPress", 130), ("ttUiButtonOn", 215)):
        img = Image.new("RGBA", (S, S), CLEAR)
        d = ImageDraw.Draw(img)
        d.ellipse((10, 10, S - 10, S - 10), fill=grey(v), outline=grey(45), width=12)
        save(img, key)
    # icons, light glyphs drawn on transparent
    G = (238, 238, 238, 255)
    O = (40, 40, 40, 255)

    def icon(name, draw_fn):
        img = Image.new("RGBA", (S, S), CLEAR)
        d = ImageDraw.Draw(img)
        draw_fn(d)
        save(img, name)

    def circ_arrows(d, double=True):
        for k in range(2 if double else 1):
            start = 20 + k * 180
            d.arc((48, 48, 208, 208), start=start, end=start + 140, fill=O, width=34)
            d.arc((48, 48, 208, 208), start=start, end=start + 140, fill=G, width=22)
            a = math.radians(start + 140)
            cx, cy = 128 + 80 * math.cos(a), 128 + 80 * math.sin(a)
            t = a + math.pi / 2
            pts = [(cx + 34 * math.cos(t), cy + 34 * math.sin(t)), (cx - 30 * math.cos(a), cy - 30 * math.sin(a)), (cx + 30 * math.cos(a), cy + 30 * math.sin(a))]
            d.polygon(pts, fill=G, outline=O)

    icon("ttIconSpin", lambda d: circ_arrows(d, True))
    icon("ttIconReplay", lambda d: circ_arrows(d, False))
    icon("ttIconTurbo", lambda d: d.polygon([(150, 24), (70, 140), (124, 140), (100, 232), (190, 104), (134, 104)], fill=G, outline=O, width=6))

    def auto(d):
        circ_arrows(d, True)
        text_block(d, 128, 128, ["A"], 70, fill=G)
    icon("ttIconAutoSpin", auto)

    def menu(d):
        for y in (70, 128, 186):
            d.rounded_rectangle((44, y - 16, 212, y + 16), radius=14, fill=G, outline=O, width=5)
    icon("ttIconMenu", menu)

    def menu_exit(d):
        for a in (45, -45):
            r = math.radians(a)
            dx, dy = 90 * math.cos(r), 90 * math.sin(r)
            d.line((128 - dx, 128 - dy, 128 + dx, 128 + dy), fill=O, width=40)
            d.line((128 - dx, 128 - dy, 128 + dx, 128 + dy), fill=G, width=28)
    icon("ttIconMenuExit", menu_exit)

    def info(d):
        d.ellipse((28, 28, 228, 228), outline=O, width=30)
        d.ellipse((28, 28, 228, 228), outline=G, width=18)
        text_block(d, 128, 132, ["i"], 120, fill=G)
    icon("ttIconInfo", info)

    def table(d):
        d.rounded_rectangle((40, 50, 216, 206), radius=10, outline=O, width=26)
        d.rounded_rectangle((40, 50, 216, 206), radius=10, outline=G, width=14)
        for y in (102, 154):
            d.line((48, y, 208, y), fill=G, width=10)
        d.line((128, 58, 128, 198), fill=G, width=10)
    icon("ttIconPayTable", table)

    def gear(d):
        for i in range(8):
            a = i * math.pi / 4
            d.line((128 + 60 * math.cos(a), 128 + 60 * math.sin(a), 128 + 104 * math.cos(a), 128 + 104 * math.sin(a)), fill=G, width=34)
        d.ellipse((50, 50, 206, 206), fill=G, outline=O, width=6)
        d.ellipse((98, 98, 158, 158), fill=O)
    icon("ttIconSettings", gear)

    def speaker(d, on):
        d.polygon([(40, 100), (90, 100), (150, 50), (150, 206), (90, 156), (40, 156)], fill=G, outline=O, width=6)
        if on:
            for r in (40, 70):
                d.arc((150 - r, 128 - r, 150 + r, 128 + r), start=-50, end=50, fill=G, width=14)
        else:
            d.line((170, 90, 230, 166), fill=G, width=18)
            d.line((230, 90, 170, 166), fill=G, width=18)
    icon("ttIconSoundOn", lambda d: speaker(d, True))
    icon("ttIconSoundOff", lambda d: speaker(d, False))
    icon("ttIconIncrease", lambda d: (d.rectangle((108, 40, 148, 216), fill=G, outline=O, width=5), d.rectangle((40, 108, 216, 148), fill=G, outline=O, width=5)))
    icon("ttIconDecrease", lambda d: d.rectangle((40, 108, 216, 148), fill=G, outline=O, width=5))


def main():
    os.makedirs(OUT, exist_ok=True)
    base_symbols()
    bonus_cells()
    scenes()
    board_and_panels()
    fx()
    bar()
    names = sorted(f for f in os.listdir(OUT) if f.endswith(".png"))
    total = sum(os.path.getsize(os.path.join(OUT, f)) for f in names)
    print(f"wrote {len(names)} placeholders to {os.path.relpath(OUT)} ({total / 1e6:.2f} MB)")


if __name__ == "__main__":
    main()
