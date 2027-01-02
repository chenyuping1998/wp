"""Shared helpers of the SCARLET DRAW art scripts (2027-01-01). Source pictures: proposals/ScarletDraw西部女槍手/cels/SD-*.png."""
from pathlib import Path

import cv2
import numpy as np
from PIL import Image, ImageFilter

APP = Path(__file__).resolve().parents[2]
CELS = Path("E:/stake/proposals/ScarletDraw西部女槍手/cels")
SPR = APP / "static/assets/sprites/scarlet"
SPR.mkdir(parents=True, exist_ok=True)
PREV = Path("D:/AI-work/temp/sd-play/v")


def src(code):
    return Image.open(CELS / f"SD-{code}.png").convert("RGBA")


def bbox(im, thr=12):
    a = np.asarray(im)[..., 3] > thr
    ys, xs = np.where(a)
    return int(xs.min()), int(ys.min()), int(xs.max()) + 1, int(ys.max()) + 1


def trim(im, thr=12):
    return im.crop(bbox(im, thr))


def resize(im, w, h):
    """filter in premultiplied space: no dark fringe on cut-outs"""
    return im.convert("RGBa").resize((max(1, round(w)), max(1, round(h))), Image.LANCZOS).convert("RGBA")


def scaled(im, k):
    return resize(im, im.width * k, im.height * k)


def fit(im, w, h):
    return scaled(im, min(w / im.width, h / im.height))


def save(im, rel, q=90):
    p = SPR / rel
    p.parent.mkdir(parents=True, exist_ok=True)
    im.save(p, "WEBP", quality=q, method=4)
    return p


def medallion(d):
    """the round star of the corner plate: covers the cow skull that came with three plates (house rule: no skulls)"""
    c = src("D-corner")
    cx, cy, r = 167, 155, 101
    k = 4
    m = Image.new("L", (2 * r * k, 2 * r * k), 0)
    from PIL import ImageDraw
    ImageDraw.Draw(m).ellipse((2, 2, 2 * r * k - 3, 2 * r * k - 3), fill=255)
    im = c.crop((cx - r, cy - r, cx + r, cy + r))
    im.putalpha(m.resize(im.size, Image.LANCZOS))
    return resize(im, d, d)


def grad_mask(w, h, fn):
    y, x = np.mgrid[0:h, 0:w].astype(np.float32)
    return Image.fromarray((np.clip(fn(x / w, y / h), 0, 1) * 255).astype(np.uint8), "L")


def shadow(im, blur=8, dy=6, alpha=.5, color=(18, 6, 4)):
    a = im.getchannel("A").filter(ImageFilter.GaussianBlur(blur)).point(lambda v: int(v * alpha))
    sh = Image.new("RGBA", im.size, color + (0,))
    sh.putalpha(a)
    out = Image.new("RGBA", im.size, (0, 0, 0, 0))
    out.alpha_composite(sh, (0, dy)) if dy >= 0 else None
    out.alpha_composite(im)
    return out
