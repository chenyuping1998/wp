"""SCARLET DRAW interface art: win plates, free spin signs, tally plate, loader, logo, pick cards, buy pictures, cylinder.
usage: python design/scarlet/build_ui.py"""
import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

from common import APP, PREV, bbox, fit, grad_mask, medallion, resize, save, scaled, shadow, src, trim

FONT = str(APP.parent / "CapoNostra/design/source/Cinzel.ttf")


def on(canvas, im, cx, cy):
    canvas.alpha_composite(im, (round(cx - im.width / 2), round(cy - im.height / 2)))


# ---------------------------------------------------------------- lettering: red enamel in a gold edge, as on the logo
def lettering(text, h, max_w):
    f = ImageFont.truetype(FONT, h * 2)
    f.set_variation_by_axes([900])
    l, t, r, b = f.getbbox(text)
    pad = h // 2
    w0, h0 = r - l + pad * 2, b - t + pad * 2
    m = Image.new("L", (w0, h0), 0)
    ImageDraw.Draw(m).text((pad - l, pad - t), text, font=f, fill=255)
    a = np.asarray(m)
    fat = lambda n: np.asarray(m.filter(ImageFilter.MaxFilter(n * 2 + 1)).filter(ImageFilter.GaussianBlur(1.2)))
    e1, e2 = fat(h // 14), fat(h // 8)
    dist = cv2.distanceTransform((a > 127).astype(np.uint8), cv2.DIST_L2, 5)
    hgt = np.minimum(dist, h / 9)
    gy, gx = np.gradient(cv2.GaussianBlur(hgt, (0, 0), 1.6))
    lit = np.clip(.5 - gy * .55 - gx * .25, 0, 1)
    yy = np.linspace(0, 1, h0)[:, None]
    face = np.array([150, 12, 20]) + lit[..., None] * np.array([105, 62, 48]) + (yy[..., None] < .48) * np.array([14, 6, 4])
    dg = cv2.distanceTransform((e1 > 127).astype(np.uint8), cv2.DIST_L2, 5)
    gy, gx = np.gradient(cv2.GaussianBlur(np.minimum(dg, h / 12), (0, 0), 1.4))
    lg = np.clip(.5 - gy * .6 - gx * .3, 0, 1)[..., None]
    gold = np.array([126, 70, 18]) * (1 - lg) + np.array([255, 226, 140]) * lg
    rgb = np.zeros((h0, w0, 3))
    rgb[:] = (38, 12, 8)
    k = (e1 / 255.)[..., None]
    rgb = rgb * (1 - k) + gold * k
    k = (a / 255.)[..., None]
    rgb = rgb * (1 - k) + face * k
    im = Image.fromarray(np.dstack([np.clip(rgb, 0, 255), e2]).astype(np.uint8), "RGBA")
    k = min(h / (b - t), max_w / im.width)
    return shadow(scaled(im, k), 5, 5, .7)


# ---------------------------------------------------------------- win plates, 1280 x 720
TIERS = {"big": ("G-win-plate", "BIG WIN"), "super": ("G-win-plate-super", "SUPER WIN"),
         "mega": ("G-win-plate-mega", "MEGA WIN"), "epic": ("G-win-plate-epic", "EPIC WIN"), "max": ("G-win-plate-max", "MAX WIN")}
# the gold field of each plate (fractions of its picture): centre x, centre y, half width, half height
FIELD = {"big": (.5, .5, .335, .235), "super": (.5, .5, .335, .235), "mega": (.5, .53, .285, .21),
         "epic": (.5, .57, .275, .19), "max": (.5, .52, .335, .215)}
for t, (code, word) in TIERS.items():
    p = src(code)
    fx, fy, rx, ry = FIELD[t]
    # the field goes dark like oiled leather so gold figures read on it; the raised border stays gold
    d = grad_mask(*p.size, lambda x, y: (1 - (np.abs((x - fx) / rx) ** 3.2 + np.abs((y - fy) / ry) ** 3.2)) * 3.2)
    dark = np.asarray(p).astype(np.float32)
    lum = dark[..., :3].mean(-1, keepdims=True) / 255
    leather = np.array([44, 14, 12]) + lum * np.array([44, 18, 12])
    k = (np.asarray(d) / 255. * .95)[..., None]
    dark[..., :3] = dark[..., :3] * (1 - k) + leather * k
    p = Image.fromarray(dark.astype(np.uint8))
    c = Image.new("RGBA", (1280, 720), (0, 0, 0, 0))
    s = 1268 / p.width
    p = scaled(p, s)
    y0 = round(720 * .47 - fy * p.height)
    c.alpha_composite(p, (6, max(0, y0)))
    y0 = max(0, y0)
    title = lettering(word, 92 if t in ("big", "super", "max") else 78, rx * 2 * p.width * .86)
    on(c, title, 6 + fx * p.width, y0 + (fy - ry * .45) * p.height)
    save(c, f"ui/banner_{t}.webp")
    print(t, "amount centre y", round((y0 + (fy + ry * .42) * p.height) / 720, 3))

# ---------------------------------------------------------------- hanging signs: the cow skull gives way to the star
def sign(code, x, y, d, W, H, name, dy=0):
    im = src(code)
    md = medallion(d)
    im.alpha_composite(md, (round(x - d / 2), round(y - d / 2)))
    im = trim(im, 20)
    im = scaled(im, min(W / im.width, H / im.height))
    c = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    c.alpha_composite(im, ((W - im.width) // 2, min(H - im.height, max(0, (H - im.height) // 2 + dy))))
    save(c, f"ui/{name}.webp")
    return c
k = 1774 / 420
sign("G-fg-plate", 209 * k, 46 * k, 250, 1280, 1000, "fs_sign", 24)
k = 1443 / 397
sign("G-fs-counter", 198 * k, 106 * k, 236, 1280, 966, "fs_counter")

# ---------------------------------------------------------------- collect plate, hold ring, hole, torn strip, cylinder, bullet
save(fit(trim(src("F-level-plate")), 1000, 500), "play/tally.webp")
ring = np.asarray(src("F-hold-ring")).copy()
H = ring.shape[0]
a = ring[..., 3].astype(np.int32)
a = np.where(a < 110, 0, np.clip((a - 110) * 255 // 110, 0, 255))           # the haze the generator left
yy, xx = np.mgrid[0:H, 0:H] / H
feather = ((xx < .115) | (xx > .885)) & (yy > .5) & (yy < .735)             # feathers and beads are off the list
a[feather] = 0
n, lab, st, _ = cv2.connectedComponentsWithStats((a > 0).astype(np.uint8))
for i in range(1, n):
    if st[i, 4] < 3000:
        a[lab == i] = 0
ring[..., 3] = a
save(resize(Image.fromarray(ring), 440, 440), "play/hold_ring.webp")
save(fit(trim(src("F-hole")), 160, 160), "play/hole.webp")
torn = np.asarray(src("F-poster-torn")).copy()
a = torn[..., 3].astype(np.int32)
a = np.where(a < 120, 0, np.clip((a - 120) * 2, 0, 255))
a[220:] = 0
torn[..., 3] = a
save(fit(trim(Image.fromarray(torn.astype(np.uint8))), 420, 120), "play/torn.webp")
cyl = src("F-cylinder")
cb = bbox(cyl)
save(resize(cyl.crop(cb), 420, 420), "play/cylinder.webp")
save(resize(trim(src("F-bullet")), 120, 120), "play/bullet.webp")
bs = trim(src("F-bullet-side"))
save(scaled(bs.rotate(-90, expand=True), 300 / bs.width), "ui/bullet_up.webp")
save(scaled(trim(src("G-gauge-empty")), 1100 / 2172), "ui/belt.webp")
save(fit(trim(src("F-casing")).rotate(0), 90, 130), "play/casing.webp")
save(fit(trim(src("F-lasso")), 360, 480), "play/lasso.webp")
save(fit(trim(src("F-noon-lane")), 400, 800), "play/noon_lane.webp")

# ---------------------------------------------------------------- logo and loader
save(scaled(trim(src("G-logo")), 1100 / 1630), "ui/logo.webp")
save(src("G-loading-bg-wide").convert("RGB").resize((1920, 1080), Image.LANCZOS), "ui/loading_wide.webp", 92)
save(src("G-loading-bg").convert("RGB"), "ui/loading_tall.webp", 92)
save(fit(trim(src("B-poster")), 1000, 1240), "ui/poster_hero.webp", 92)

# ---------------------------------------------------------------- pick cards and the three intro cards
fr = src("G-card-frame")
fa = np.asarray(fr.getchannel("A"))
op = (fa < 128).astype(np.uint8)
ff = np.pad(op, 1, constant_values=0)
mask = np.zeros((ff.shape[0] + 2, ff.shape[1] + 2), np.uint8)
cv2.floodFill(ff, mask, (512, 760), 2)
inner = cv2.dilate((ff[1:-1, 1:-1] == 2).astype(np.uint8), np.ones((9, 9), np.uint8))
ib = np.where(inner.any(1))[0][[0, -1]], np.where(inner.any(0))[0][[0, -1]]
print("card opening y", ib[0] / 1536, "x", ib[1] / 1024)


def card(back, name):
    c = Image.new("RGBA", fr.size, (0, 0, 0, 0))
    back = back.convert("RGBA")
    back.putalpha(Image.fromarray(inner * 255))
    c.alpha_composite(back)
    c.alpha_composite(fr)
    save(c.resize((683, 1024), Image.LANCZOS), name)


def backdrop(code, tint, x_at=.5):
    b = src(code).convert("RGB")
    w = round(b.height * 1024 / 1536)
    x = round((b.width - w) * x_at)
    b = b.crop((x, 0, x + w, b.height)).resize((1024, 1536), Image.LANCZOS).filter(ImageFilter.GaussianBlur(7))
    o = Image.new("RGB", b.size, tint)
    m = grad_mask(1024, 1536, lambda x, y: .30 + .9 * np.clip((y - .46) / .16, 0, 1))
    return Image.composite(o, b, m)
card(backdrop("C-bg-fg-scarlett", (36, 12, 10), .28), "ui/card_scarlett.webp")
card(backdrop("C-bg-fg-delilah", (14, 18, 38), .62), "ui/card_delilah.webp")
for h in ("scarlett", "delilah"):
    save(scaled(trim(src(f"B-card-{h}")), 640 / 1402), f"ui/portrait_{h}.webp", 92)
parch = src("G-intro-panel").crop((215, 330, 1030, 1050)).convert("RGB")
for i, (code, box) in enumerate((("G-card-1", (110, 40, 1140, 1070)), ("G-card-2", (60, 60, 1190, 1190)), ("G-card-3", (60, 40, 1200, 1180))), 1):
    b = Image.new("RGB", fr.size, (60, 24, 16))
    art = src(code).convert("RGB").crop(box).resize((860, 860), Image.LANCZOS)
    b.paste(art, (82, 60))
    pp = parch.resize((900, 720), Image.LANCZOS)
    e = Image.new("L", pp.size, 255)
    e.paste(grad_mask(900, 46, lambda x, y: y), (0, 0))
    b.paste(pp, (62, 800), e)
    card(b, f"ui/intro_{i}.webp")

# ---------------------------------------------------------------- buy pictures (menu 960 x 720, rules page 960 x 640)
bgs = {"main": src("C-bg-main").convert("RGB"), "sun": src("C-bg-fg-scarlett").convert("RGB"), "moon": src("C-bg-fg-delilah").convert("RGB")}
BUY = {"scarab5": ("G-buy-duel", "sun", .5), "scarab10": ("G-buy-showdown", "moon", .4), "sunboost": ("G-buy-boost", "main", .5),
       "bonus": ("G-buy-bonus", "main", .1), "outlaw": ("G-buy-outlaw", "sun", .15), "legend": ("G-buy-legend", "moon", .75)}
for n, (code, bg, at) in BUY.items():
    for w, h, suffix in ((960, 720, ""), (960, 640, "_rules")):
        b = bgs[bg]
        cw = round(b.height * w / h)
        x = round((b.width - cw) * at)
        b = b.crop((x, 0, x + cw, b.height)).resize((w, h), Image.LANCZOS).filter(ImageFilter.GaussianBlur(5))
        b = Image.composite(b, Image.new("RGB", b.size, (22, 8, 8)), grad_mask(w, h, lambda x, y: 1.02 - .62 * ((x - .5) ** 2 + (y - .5) ** 2) * 2.4)).convert("RGBA")
        o = shadow(fit(trim(src(code)), w * .93, h * .95), 12, 10, .65)
        on(b, o, w / 2, h / 2)
        save(b.convert("RGB"), f"buy/{n}{suffix}.webp", 88)
print("ui ok")
