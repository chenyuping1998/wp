"""Obsidian Sun store art: 1024x1024 thumbnail and 1920x1080 cover, each as BG + transparent FG.

Backgrounds: gen-order-1112 delivery (cover-bg b: the temple plaza with the volcanoes; thumb-bg a:
the same plaza, square). Figures: the Stone-approved full-body masters (picked/cast-*-master.png),
the same paintings as the in-game cast (house rule B17: the cast is the same everywhere).

Cover: both cast (allowed on the cover, house rule G1). The serpent priestess on the left, turned to
face right (mirrored), the sun priest on the right facing left: they face each other across the plaza.
Top-right ~16%x14% and bottom-left ~24%x34% stay clear (G1); the stairs the painting has at the
bottom-left are cropped off where possible and the rest lifted toward the floor colour (acceptance
note gen-order-1112: "左右翻轉或提亮淡化").
Thumbnail: ONE character only (G1b): the sun priest, right of centre, bottom-left free for the
Silverstars logo, which ships as its own file. No text on either (the platform shows the name).
Store art must not be dark (G2, check_thumbnail.py). Writes upload/ObsidianSun/{cover,thumbnail}/.

  /Applications/anaconda3/bin/python3 design/build_store_art.py
"""
import shutil
from pathlib import Path
import numpy as np
from PIL import Image, ImageFilter
from scipy import ndimage

ART = Path('/Users/stone/stake-engine/new-games/obsidian-sun/art/gen-order-1112')
OUT = Path('/Users/stone/stake-engine/upload/ObsidianSun')
LOGO = Path('/Users/stone/stake-engine/upload/DragonTide/thumbnail/Silverstars-Logo.png')


def clean(im: Image.Image) -> Image.Image:
    """haze out, body solid, stray specks gone (the masters are clean; this only guards)"""
    arr = np.array(im.convert('RGBA'))
    a = arr[..., 3].astype(np.int32)
    a[a < 10] = 0
    lab, n = ndimage.label(a > 0, structure=np.ones((3, 3)))
    if n > 1:
        sizes = ndimage.sum(np.ones_like(a), lab, range(1, n + 1))
        a[np.isin(lab, np.where(sizes < 60)[0] + 1)] = 0
    arr[..., 3] = a
    arr[a == 0, :3] = 0
    im = Image.fromarray(arr)
    return im.crop(im.getchannel('A').getbbox())


def resize(im: Image.Image, h: float) -> Image.Image:
    k = h / im.height
    return im.convert('RGBa').resize((round(im.width * k), round(h)), Image.LANCZOS).convert('RGBA')


def lift_corner(bg: Image.Image, box, colour_box) -> Image.Image:
    """soften the bottom-left toward the plain floor beside it: a feathered blend, nothing cut"""
    arr = np.asarray(bg).astype(np.float32)
    H, W = arr.shape[:2]
    x0, y0, x1, y1 = colour_box
    floor = np.median(arr[y0:y1, x0:x1].reshape(-1, 3), axis=0)
    yy, xx = np.mgrid[0:H, 0:W]
    bx, by = box
    # 1 deep in the corner, 0 outside the clear zone, smooth between
    d = np.clip(np.maximum((xx - bx) / (W * 0.10), (by - yy) / (H * 0.12)), 0, None)
    w = np.clip(1 - d, 0, 1) ** 1.5 * 0.55
    blur = np.asarray(bg.filter(ImageFilter.GaussianBlur(10))).astype(np.float32)
    soft = blur * 0.5 + floor * 0.5
    out = arr * (1 - w[..., None]) + soft * w[..., None]
    return Image.fromarray(np.clip(out, 0, 255).astype(np.uint8))


def ground(bg: Image.Image, figs) -> Image.Image:
    """a soft contact shadow under each figure's feet (on the BG layer, so the figures do not float)"""
    W, H = bg.size
    m = Image.new('L', (W, H), 0)
    from PIL import ImageDraw
    d = ImageDraw.Draw(m)
    for cx, fy, half in figs:
        d.ellipse((cx - half, fy - half * 0.16, cx + half, fy + half * 0.16), fill=150)
    m = m.filter(ImageFilter.GaussianBlur(max(6, figs[0][2] * 0.12)))
    shade = Image.new('RGB', (W, H), (92, 66, 44))
    return Image.composite(shade, bg, m.point(lambda v: int(v * 0.55)))


def feet(fig: Image.Image, x: int, y: int):
    """centre x, sole y and half-width of the bottom 6% of a placed figure"""
    a = np.asarray(fig.getchannel('A')) > 128
    rows = a[int(a.shape[0] * 0.94):]
    xs = np.nonzero(rows.any(0))[0]
    return x + (xs[0] + xs[-1]) / 2, y + fig.height - 4, (xs[-1] - xs[0]) / 2 + 18


def main():
    (OUT / 'cover').mkdir(parents=True, exist_ok=True); (OUT / 'thumbnail').mkdir(parents=True, exist_ok=True)
    mg = clean(Image.open(ART / 'picked/cast-mg-master.png'))
    fg = clean(Image.open(ART / 'picked/cast-fg-master.png'))

    # --- cover 1920x1080: the plaza cropped to 16:9 from the right (drops most of the left stairs)
    src = Image.open(ART / 'delivery/cover-bg-b.png').convert('RGB')
    cw = round(src.height * 16 / 9)
    cover_bg = src.crop((src.width - cw, 0, src.width, src.height)).resize((1920, 1080), Image.LANCZOS)
    cover_bg = lift_corner(cover_bg, (460, 715), (520, 820, 900, 1060))
    cover_fg = Image.new('RGBA', (1920, 1080))
    pr = resize(fg, 900).transpose(Image.FLIP_LEFT_RIGHT)       # priestess, turned to face right
    sp = resize(mg, 930)                                        # sun priest, faces left
    cover_fg.alpha_composite(pr, (520, 1060 - pr.height))
    cover_fg.alpha_composite(sp, (1580 - sp.width, 1066 - sp.height))
    cover_bg = ground(cover_bg, [feet(pr, 520, 1060 - pr.height), feet(sp, 1580 - sp.width, 1066 - sp.height)])
    cover_bg.save(OUT / 'cover/ObsidianSun-Cover-BG.png', optimize=True)
    cover_fg.save(OUT / 'cover/ObsidianSun-Cover-FG.png', optimize=True)
    prev = cover_bg.convert('RGBA'); prev.alpha_composite(cover_fg)
    prev.convert('RGB').save(OUT / 'cover/ObsidianSun-Cover-PREVIEW-only.png', optimize=True)

    # --- thumbnail 1024x1024: ONE character, the sun priest right of centre
    thumb_bg = Image.open(ART / 'delivery/thumb-bg-a.png').convert('RGB').resize((1024, 1024), Image.LANCZOS)
    fig = resize(mg, 960)
    thumb_fg = Image.new('RGBA', (1024, 1024))
    thumb_fg.alpha_composite(fig, (1024 - fig.width - 30, 1016 - fig.height))
    thumb_bg = ground(thumb_bg, [feet(fig, 1024 - fig.width - 30, 1016 - fig.height)])
    thumb_bg.save(OUT / 'thumbnail/ObsidianSun-Thumbnail-BG.png', optimize=True)
    thumb_fg.save(OUT / 'thumbnail/ObsidianSun-Thumbnail-FG.png', optimize=True)
    tp = thumb_bg.convert('RGBA'); tp.alpha_composite(thumb_fg)
    tp.convert('RGB').save(OUT / 'thumbnail/ObsidianSun-Thumbnail-PREVIEW-only.png', optimize=True)
    shutil.copyfile(LOGO, OUT / 'thumbnail/Silverstars-Logo.png')
    print('store art written to', OUT)


if __name__ == '__main__':
    main()
