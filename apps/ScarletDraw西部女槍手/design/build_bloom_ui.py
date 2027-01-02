"""Scarlet Draw UI art (2026-12-20): batch-3 UI pieces -> the files the Fang-based UI already loads.

Writes over the app's own copies (same names, so no code path changes):
  sprites/fangUi/buy_art_<mode>_v2.webp (960x720, Buy menu) and buy_art_<mode>.png (960x640, rules page)
      bonus <- greenhouse door, scarab5 <- gloved hand with flower and vial (Hostess Spin),
      scarab10 <- hand with jewel box (Hostess Sure Win), sunboost <- three moon lanterns (Moon Boost),
      holdandspin <- gold potion (until that mode is reworked)
  sprites/fangUi/banner_<tier>_v2.webp (1280x720): win plate, tier word set in Cinzel on the ribbon
      (Win.svelte rolls the amount in the velvet centre)
  sprites/fangUi/free_spins_sign_v2.webp (1280x1000) / free_spins_panel_v2.webp (1280x966): the FG title plate
  sprites/fangLoading/poster_bg.webp (1920x1080) / poster_hero.webp: greenhouse + the two hostesses
  sprites/bloomUi/logo.webp: the game logo (loading screen)
usage: python design/build_bloom_ui.py
"""
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

APP = Path(__file__).resolve().parents[1]
CELS = Path("E:/stake/proposals/ScarletDraw西部女槍手/cels")
SPR = APP / "static/assets/sprites"
UI = SPR / "fangUi"
FONT = Path("E:/stake/wp/apps/CapoNostra/design/source/Cinzel.ttf")
PREV = Path("D:/stake-tmp/mb/b3")


def src(code, d=("batch3_fixed", "batch3")):
    for x in d:
        p = CELS / x / f"{code}.png"
        if p.exists():
            return Image.open(p).convert("RGBA")
    raise SystemExit(code)


def trim(im, thr=8):
    a = np.asarray(im)[..., 3]
    ys, xs = np.where(a > thr)
    return im.crop((xs.min(), ys.min(), xs.max() + 1, ys.max() + 1))


def fit(im, w, h):
    k = min(w / im.width, h / im.height)
    return im.resize((max(1, round(im.width * k)), max(1, round(im.height * k))), Image.LANCZOS)


def radial(w, h, cx, cy, r, color, alpha):
    y, x = np.mgrid[0:h, 0:w]
    d = np.sqrt(((x - cx) / r) ** 2 + ((y - cy) / r) ** 2)
    a = (np.clip(1 - d, 0, 1) ** 2 * alpha * 255).astype(np.uint8)
    out = np.zeros((h, w, 4), np.uint8)
    out[..., :3] = color
    out[..., 3] = a
    return Image.fromarray(out, "RGBA")


def vignette(im, strength=.55, foot=0.0):
    w, h = im.size
    y, x = np.mgrid[0:h, 0:w]
    d = np.sqrt(((x - w / 2) / (w * .62)) ** 2 + ((y - h / 2) / (h * .62)) ** 2)
    v = 1 - strength * np.clip(d - .45, 0, 1) / .55
    if foot:
        v *= 1 - foot * np.clip((y / h - .78) / .22, 0, 1)
    a = np.asarray(im.convert("RGB")).astype(np.float32) * v[..., None]
    return Image.fromarray(np.clip(a, 0, 255).astype(np.uint8))


BG = Image.open(CELS / "batch3/B3-bg-main.png").convert("RGB")


# ---------------------------------------------------------------- buy art
def scene_card(obj, size, glow):
    w, h = size
    # the greenhouse's dark middle, blurred: the illustration reads, the card stays in the game's world
    back = BG.crop((420, 80, 1250, 700)).resize((w, h), Image.LANCZOS).filter(ImageFilter.GaussianBlur(6))
    back = Image.eval(back, lambda v: int(v * .7)).convert("RGBA")
    back.alpha_composite(radial(w, h, w / 2, h * .52, h * .62, glow, .55))
    o = fit(trim(obj), w * .86, h * .86)
    shadow = Image.new("RGBA", o.size, (0, 0, 0, 0))
    shadow.putalpha(o.getchannel("A").point(lambda v: int(v * .55)))
    shadow = shadow.filter(ImageFilter.GaussianBlur(12))
    x, y = (w - o.width) // 2, (h - o.height) // 2 + round(h * .02)
    back.alpha_composite(shadow, (x + 6, y + 14))
    back.alpha_composite(o, (x, y))
    return vignette(back, .45)


BUY = {
    "bonus": ("B3-ui-buy-bonus", (255, 190, 110)),
    "scarab5": ("B3-ui-buy-hostess", (220, 90, 200)),
    "scarab10": ("B3-ui-buy-surewin", (255, 200, 90)),
    "sunboost": ("B3-ui-buy-boost", (140, 220, 255)),
    "holdandspin": ("B3-fx-potion-5", (255, 200, 90)),
}
cards = []
for mode, (code, glow) in BUY.items():
    obj = src(code)
    big = scene_card(obj, (960, 720), glow)
    big.save(UI / f"buy_art_{mode}_v2.webp", quality=90, method=6)
    scene_card(obj, (960, 640), glow).save(UI / f"buy_art_{mode}.png", optimize=True)
    cards.append(big)


# ---------------------------------------------------------------- win banners
def text_layer(size, text, box_h, fill_top, fill_bot, max_w):
    """Cinzel caps with a vertical metal gradient, dark outline and a soft drop."""
    f = 200
    while True:
        font = ImageFont.truetype(str(FONT), f)
        l, t, r, b = font.getbbox(text)
        if (r - l) <= max_w and (b - t) <= box_h:
            break
        f -= 4
    w, h = size
    mask = Image.new("L", size, 0)
    d = ImageDraw.Draw(mask)
    tx, ty = (w - (r - l)) / 2 - l, (h - (b - t)) / 2 - t
    d.text((tx, ty), text, font=font, fill=255)
    grad = np.zeros((h, w, 3), np.float32)
    yy = np.linspace(0, 1, h)[:, None]
    ys, _ = np.where(np.asarray(mask) > 0)
    y0, y1 = ys.min() / h, ys.max() / h
    u = np.clip((yy - y0) / max(1e-3, y1 - y0), 0, 1)
    for c in range(3):
        grad[..., c] = fill_top[c] * (1 - u) + fill_bot[c] * u
    fillim = Image.fromarray(grad.astype(np.uint8)).convert("RGBA")
    fillim.putalpha(mask)
    outline = Image.new("RGBA", size, (40, 10, 30, 0))
    outline.putalpha(mask.filter(ImageFilter.MaxFilter(9)))
    drop = Image.new("RGBA", size, (0, 0, 0, 0))
    drop.putalpha(mask.filter(ImageFilter.MaxFilter(7)).filter(ImageFilter.GaussianBlur(6)).point(lambda v: int(v * .7)))
    out = Image.new("RGBA", size, (0, 0, 0, 0))
    out.alpha_composite(drop, (0, 6))
    out.alpha_composite(outline)
    out.alpha_composite(fillim)
    return out


plate = trim(src("B3-ui-win-plate"))
TIERS = {
    "big": ("BIG WIN", (255, 240, 190), (214, 150, 60)),
    "super": ("SUPER WIN", (255, 214, 236), (222, 92, 150)),
    "mega": ("MEGA WIN", (236, 210, 255), (160, 92, 230)),
    "epic": ("EPIC WIN", (226, 255, 200), (120, 200, 70)),
    "max": ("MAX WIN", (255, 255, 236), (250, 196, 90)),
}
banners = []
for tier, (word, top, bot) in TIERS.items():
    canvas = Image.new("RGBA", (1280, 720), (0, 0, 0, 0))
    p = fit(plate, 1250, 700)
    px, py = (1280 - p.width) // 2, (720 - p.height) // 2
    canvas.alpha_composite(p, (px, py))
    # the ribbon: plate rows ~0.76..0.90, its readable middle ~ 44% of the plate width
    rib_c = py + p.height * .812
    t = text_layer((1280, 160), word, 70, top, bot, p.width * .40)
    canvas.alpha_composite(t, (0, round(rib_c - 80)))
    canvas.save(UI / f"banner_{tier}_v2.webp", quality=92, method=6)
    banners.append(canvas)

# ---------------------------------------------------------------- free-spins plates
fgp = trim(src("B3-ui-fg-plate"))
for name, (W, H), centre in (("free_spins_sign_v2", (1280, 1000), .56), ("free_spins_panel_v2", (1280, 966), .50)):
    canvas = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    p = fit(fgp, W * .97, H)
    # the velvet's middle is 49% down the plate; put it where the code writes the text
    y = round(H * centre - p.height * .49)
    canvas.alpha_composite(p, ((W - p.width) // 2, y))
    canvas.save(UI / f"{name}.webp", quality=92, method=6)

# ---------------------------------------------------------------- loading poster + logo
(SPR / "bloomUi").mkdir(exist_ok=True)
logo = trim(src("B3-ui-logo"))
fit(logo, 1100, 600).save(SPR / "bloomUi/logo.webp", quality=92, method=6)
poster = vignette(BG.resize((1920, 1080), Image.LANCZOS), .6, foot=.55)
poster.save(SPR / "fangLoading/poster_bg.webp", quality=90, method=6)
ves = trim(Image.open(CELS / "batch1/M1-scarlett-main.png").convert("RGBA"))
iso = trim(Image.open(CELS / "batch1/M1-delilah-main.png").convert("RGBA"))
H = 1000
ves, iso = fit(ves, 9999, H), fit(iso, 9999, H)
overlap = round(ves.width * .18)
hero = Image.new("RGBA", (ves.width + iso.width - overlap, H), (0, 0, 0, 0))
hero.alpha_composite(iso, (ves.width - overlap, H - iso.height))
hero.alpha_composite(ves, (0, H - ves.height))
hero.save(SPR / "fangLoading/poster_hero.webp", quality=92, method=6)
print(f"hero aspect {hero.width / hero.height:.4f}")

# ---------------------------------------------------------------- preview
sheet = Image.new("RGB", (1920, 1260), (40, 30, 48))
for i, c in enumerate(cards):
    sheet.paste(c.convert("RGB").resize((360, 270)), (10 + i * 380, 10))
for i, b in enumerate(banners[:3]):
    bb = Image.new("RGBA", b.size, (40, 30, 48, 255)); bb.alpha_composite(b)
    sheet.paste(bb.convert("RGB").resize((560, 315)), (10 + i * 600, 300))
pp = poster.convert("RGBA").resize((960, 540))
hh = fit(hero, 9999, 460); pp.alpha_composite(hh, ((960 - hh.width) // 2, 540 - hh.height))
lg = fit(logo, 420, 200); pp.alpha_composite(lg, ((960 - lg.width) // 2, 20))
sheet.paste(pp.convert("RGB"), (10, 640))
fs = Image.open(UI / "free_spins_sign_v2.webp").convert("RGBA"); fb = Image.new("RGBA", fs.size, (40, 30, 48, 255)); fb.alpha_composite(fs)
sheet.paste(fb.convert("RGB").resize((640, 500)), (1000, 650))
sheet.save(PREV / "ui_preview.jpg", quality=86)
print("ui ok")
