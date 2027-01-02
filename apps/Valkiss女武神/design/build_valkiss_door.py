"""VALKISS: one leaf of the great door that shuts over the board on the way into the free spins (2026-12-27).
Built from the delivered frame pieces: marble cell, gold and marble edges, half of the winged crest across the seam.
The seam is the picture's right edge; the other leaf is this one mirrored (BloomFeatureEntry.svelte)."""
import numpy as np
from PIL import Image, ImageDraw, ImageFilter
from vk_art import load, rs, save, solid, trim

W, H = 960, 1080
bg = np.asarray(rs(load("D-cell"), 1254, 1254).crop((147, 87, 1107, 1167)).convert("RGB")).astype(np.float32)
yy, xx = np.mgrid[0:H, 0:W]
bg = bg * 1.5 + np.float32([26, 18, 14]) + np.float32([120, 58, 20]) * (np.exp(-((W - xx) / 420.) ** 2 - ((yy - H * .5) / 420.) ** 2) * .34)[..., None]
im = Image.fromarray(bg.clip(0, 255).astype(np.uint8)).convert("RGBA")
ev = trim(solid(load("D-edge-v")))


def bar(length, w): return rs(ev, w, length)


def frame(x0, y0, x1, y1, w):
    """a moulding with mitred corners, lit from the top and shaded underneath"""
    sh = Image.new("L", (W, H), 0); d = ImageDraw.Draw(sh); d.rectangle((x0, y0, x1, y1), outline=255, width=w + 8)
    im.paste((6, 3, 2, 255), (4, 8), sh.filter(ImageFilter.GaussianBlur(9)).point(lambda v: int(v * .8)))
    vert, hor = bar(y1 - y0, w), bar(x1 - x0, w).rotate(90, expand=True)
    for piece, x, y, poly in ((vert, x0, y0, [(0, 0), (w, w), (w, y1 - y0 - w), (0, y1 - y0)]), (vert, x1 - w, y0, [(w, 0), (0, w), (0, y1 - y0 - w), (w, y1 - y0)]),
                              (hor, x0, y0, [(0, 0), (x1 - x0, 0), (x1 - x0 - w, w), (w, w)]), (hor, x0, y1 - w, [(0, w), (x1 - x0, w), (x1 - x0 - w, 0), (w, 0)])):
        m = Image.new("L", piece.size, 0); ImageDraw.Draw(m).polygon(poly, fill=255)
        layer = Image.new("RGBA", piece.size, (0, 0, 0, 0)); layer.paste(piece, (0, 0), m); im.alpha_composite(layer, (x, y))


frame(0, 0, W, H, 54)
frame(112, 112, W - 112, 372, 24); frame(112, H - 372, W - 112, H - 112, 24)
cr = trim(solid(load("D-crest"))); cw = 1480; cr = rs(cr, cw, cw * cr.height / cr.width); half = cr.crop((0, 0, cw // 2, cr.height)); y = H // 2 - round(cr.height * .56)
sh = Image.new("RGBA", (W, H), (0, 0, 0, 0)); sh.paste((8, 3, 2, 255), (W - cw // 2, y + 16), half.getchannel("A").point(lambda v: int(v * .75))); im.alpha_composite(sh.filter(ImageFilter.GaussianBlur(14)))
im.alpha_composite(half, (W - cw // 2, y))
save(im.convert("RGB"), "valkissFx/door", 88)
q = Image.new("RGB", (W * 2, H)); q.paste(im.convert("RGB"), (0, 0)); q.paste(im.convert("RGB").transpose(Image.FLIP_LEFT_RIGHT), (W, 0)); q.save("D:/AI-work/temp/valkiss/build/door.jpg")
