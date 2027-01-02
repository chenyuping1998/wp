"""SCARLET DRAW backgrounds, scene props and the board frame.
usage: python design/scarlet/build_scene.py"""
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageOps

from common import CELS, PREV, SPR, bbox, medallion, resize, save, scaled, src, trim

# ---------------------------------------------------------------- plates
for a, b in (("C-bg-main", "bg_main"), ("C-bg-fg-scarlett", "bg_fg_scarlett"), ("C-bg-fg-delilah", "bg_fg_delilah")):
    save(src(a).convert("RGB"), f"scene/{b}.webp", 92)

# ---------------------------------------------------------------- props
def prop(code, name, h=None, w=None, thr=12):
    im = trim(src(code), thr)
    k = h / im.height if h else w / im.width
    im = scaled(im, k)
    save(im, f"scene/{name}.webp")
    return im

prop("C-obj-lantern", "lantern", h=520)
prop("C-obj-windmill", "windmill", h=440)
prop("C-obj-windmill-tail", "windmill_tail", w=360)
# the doors: design/scarlet/build_saloon.py
prop("C-obj-banner", "banner", w=640)
prop("C-obj-hitch", "hitch", w=620)
prop("C-obj-tumbleweed", "tumbleweed", h=260)
prop("C-obj-dust", "dust", w=900)
prop("C-obj-sunbeam", "sunbeam", h=620, thr=4)
sign = src("C-obj-sign")
m = medallion(190)
k = sign.width / 420
sign.alpha_composite(m, (round(208 * k) - 95, round(94 * k) - 95))
save(scaled(trim(sign), 420 / trim(sign).width), "scene/sign.webp")

# the flames only (the sheet drew the burner under each): warm, bright pixels above the collar
fl = np.asarray(src("F-cel-lantern-flame")).copy()
C = fl.shape[0] // 4
sheet = Image.new("RGBA", (4 * 144, 4 * 195))
for i in range(16):
    c = fl[(i // 4) * C:(i // 4 + 1) * C, (i % 4) * C:(i % 4 + 1) * C].copy()
    # collar row: first row (from the top of the burner) where the silhouette is wide and brown
    a = c[..., 3] > 40
    bright = a & (c[..., 0] > 200) & (c[..., 1] > 70)
    ys = np.where(a.any(1))[0]
    bottom = None
    for y in range(ys.min() + 40, C):
        row = a[y]
        if row.sum() > 20 and (bright[y] & row).sum() < row.sum() * .45:
            bottom = y
            break
    c[bottom:, :, 3] = 0
    fade = np.clip((bottom - np.arange(C)) / 10, 0, 1)
    c[..., 3] = (c[..., 3] * fade[:, None]).astype(np.uint8)
    ys, xs = np.where(c[..., 3] > 30)
    base = xs[ys > ys.max() - 8].mean()
    im = Image.fromarray(c).crop((round(base) - 96, bottom - 250, round(base) + 96, bottom + 10))
    sheet.paste(resize(im, 144, 195), ((i % 4) * 144, (i // 4) * 195))
save(sheet, "scene/flame.webp")

# ---------------------------------------------------------------- frame (1280 canvas, board 140..1140, 200 a cell)
N, B0, CELL = 1280, 140, 200
INNER = B0 + 6
bg = Image.new("RGBA", (N, N), (0, 0, 0, 0))
cell = resize(src("D-cell"), CELL, CELL)
ar = np.asarray(cell).astype(np.float32)
y, x = np.mgrid[0:CELL, 0:CELL] / (CELL - 1) * 2 - 1
d = np.maximum(np.abs(x), np.abs(y))
ar[..., :3] *= (1.28 - .62 * np.clip(d, 0, 1) ** 5)[..., None]          # each cell a shallow tray
ar[..., 3] = 240
cell = Image.fromarray(np.clip(ar, 0, 255).astype(np.uint8))
for i in range(5):
    for j in range(5):
        bg.alpha_composite(cell, (B0 + i * CELL, B0 + j * CELL))
div = trim(src("D-divider"))
div = resize(div, 13, 1000)
for i in range(1, 5):
    bg.alpha_composite(div, (B0 + i * CELL - div.width // 2, B0))
save(bg, "frame/frame_bg.webp", 92)

edge = Image.new("RGBA", (N, N), (0, 0, 0, 0))
T = 86
eh = src("D-edge-h").crop((0, 239, 2172, 485))
eh = resize(eh, eh.width * T / eh.height, T)
ev = src("D-edge-v").crop((258, 0, 466, 2172))
ev = resize(ev, T, ev.height * T / ev.width)
O = INNER - T                                                         # outer edge of the bars
strip = Image.new("RGBA", (N, T))
x0 = N // 2 - eh.width // 2
for x in range(x0 - eh.width, N, eh.width):
    strip.paste(eh, (x, 0))
top = strip.crop((O, 0, N - O, T))
vs = Image.new("RGBA", (T, N))
y0 = N // 2 - ev.height // 2
for y in range(y0 - ev.height, N, ev.height):
    vs.paste(ev, (0, y))
side = vs.crop((0, O, T, N - O))
edge.alpha_composite(side, (O, O))
edge.alpha_composite(ImageOps.mirror(side), (N - O - T, O))
edge.alpha_composite(top, (O, O))
edge.alpha_composite(top, (O, N - O - T))
# inner shadow the frame throws on the board
sh = Image.new("L", (N, N), 0)
ImageDraw.Draw(sh).rectangle((O, O, N - O, N - O), outline=255, width=T + 4)
sh = sh.filter(ImageFilter.GaussianBlur(12)).point(lambda v: int(v * .55))
base = Image.new("RGBA", (N, N), (14, 4, 4, 0))
base.putalpha(sh)
base.alpha_composite(edge)
edge = base
# the gold corner plate alone: gold pixels of the corner picture, holes closed
c = np.asarray(src("D-corner").crop((0, 0, 480, 500))).copy()
poly = [(20, 18), (452, 22), (446, 60), (420, 120), (420, 190), (380, 232), (300, 240), (252, 262), (226, 310), (226, 400),
        (190, 440), (100, 448), (20, 490)]
m = Image.new("L", (480, 500), 0)
ImageDraw.Draw(m).polygon(poly, fill=255)
import cv2
hsv = cv2.cvtColor(c[..., :3], cv2.COLOR_RGB2HSV)
gold = (hsv[..., 0] > 11) & (hsv[..., 0] < 34) & (hsv[..., 2] > 95) & (c[..., 3] > 40)
gold = cv2.morphologyEx(gold.astype(np.uint8), cv2.MORPH_OPEN, np.ones((5, 5), np.uint8))
n, lab, st, _ = cv2.connectedComponentsWithStats(gold)
g = (lab == 1 + np.argmax(st[1:, 4])).astype(np.uint8)
g = cv2.morphologyEx(g, cv2.MORPH_CLOSE, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (31, 31)))
g = np.where(c[..., 3] > 40, g, 0).astype(np.uint8)
inv = (1 - g).astype(np.uint8)                                        # fill enclosed holes
ff = np.pad(inv, 1, constant_values=1)
cv2.floodFill(ff, None, (0, 0), 2)
g[(ff[1:-1, 1:-1] == 1)] = 1
g = cv2.morphologyEx(g, cv2.MORPH_OPEN, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (17, 17)))
al = cv2.GaussianBlur((g * 255).astype(np.uint8), (3, 3), 0)
c[..., 3] = np.minimum(c[..., 3], al)
cap = Image.fromarray(c)
cap = trim(cap)
cap = scaled(cap, 200 / cap.width)
tl = Image.new("RGBA", (N, N), (0, 0, 0, 0))
off = O - 14
csh = Image.new("RGBA", (N, N), (14, 4, 4, 0))
pad = Image.new("L", (N, N), 0)
pad.paste(cap.getchannel("A"), (off + 4, off + 8))
csh.putalpha(pad.filter(ImageFilter.GaussianBlur(7)).point(lambda v: int(v * .6)))
tl.alpha_composite(csh)
tl.alpha_composite(cap, (off, off))
for im in (tl, ImageOps.mirror(tl), ImageOps.flip(tl), ImageOps.flip(ImageOps.mirror(tl))):
    edge.alpha_composite(im)
# the flipped corners carry an upside-down star: an upright one goes over it
up = medallion(round(202 * 200 / (452 - 20)))
bx = by = None
md0 = (off + round((167 - 20) * 200 / 432), off + round((155 - 18) * 200 / 432))
for px, py in ((md0[0], N - md0[1]), (N - md0[0], N - md0[1])):
    edge.alpha_composite(up, (px - up.width // 2, py - up.height // 2))
# crest, its opening filled by the star medallion
cr = src("D-crest")
md = medallion(600)
k = 2048 / 420
full = Image.new("RGBA", cr.size, (0, 0, 0, 0))
full.alpha_composite(md, (round(209 * k) - 300, round(65 * k) - 300 if round(65 * k) >= 300 else 0))
full.alpha_composite(cr)
full = trim(full)
full = scaled(full, 452 / full.width)
edge.alpha_composite(full, ((N - full.width) // 2, 0))
save(edge, "frame/frame_edge.webp", 92)
prev = Image.new("RGBA", (N, N), (150, 70, 50, 255))
prev.alpha_composite(bg)
prev.alpha_composite(edge)
prev.convert("RGB").save(PREV / "frame_preview.jpg", quality=88)
print("scene ok")
