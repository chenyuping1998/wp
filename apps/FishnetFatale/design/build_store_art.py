"""Fishnet Fatale store art: 1024x1024 thumbnail and 1920x1080 cover, each as BG + transparent FG (house rules G1, G1b, G2).

Background: the main-game showroom base (batch1 D2 `bg-mg-base-r-a`, the same painting as the game's bg_base.jpg),
MIRRORED so the coral lounge chairs and the navy wall sit on the right and the bottom-left (logo corner, G1) is the
plain stage floor; plus two of the game's own prop layers (a chandelier, the neon star sign), placed clear of the
top-right corner. Figures: the Stone-approved full-length masters (art/cast/<who>/approved/full.png), the same
paintings as the in-game cast (house rule B17).

Cover: both cast (G1). The lounge singer on the left, mirrored to face right; the headliner on the right facing left
(as painted): they face each other across the stage. A soft pool of stage light behind each figure so the silver
costume and the gold gown read off the turquoise curtain (cast-reads-off-background), and a contact shadow.
Thumbnail: ONE character (G1b), the headliner right of centre; bottom-left free for the Silverstars logo, shipped
as its own file. No text on either (the platform shows the name). Not dark (G2: check_thumbnail.py --upload).

  /Applications/anaconda3/bin/python3 design/build_store_art.py
"""
import shutil
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter
from scipy import ndimage

ART = Path('/Users/stone/stake-engine/new-games/fishnet-fatale/art')
APP = Path(__file__).resolve().parents[1]
PROPS = APP / 'design/_png_sources/assets/sprites/dragonArt/bg'  # slim_assets.py moved the PNGs here
OUT = Path('/Users/stone/stake-engine/upload/FishnetFatale')
LOGO = Path('/Users/stone/stake-engine/upload/DelftTulips/thumbnail/Silverstars-Logo.png')


def clean(im: Image.Image) -> Image.Image:
    """haze out, stray specks gone (the masters are clean; this only guards), cropped to the ink"""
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


def prop(name: str, h: float, flip=False) -> Image.Image:
    im = resize(Image.open(PROPS / f'{name}.png').convert('RGBA'), h)
    return im.transpose(Image.FLIP_LEFT_RIGHT) if flip else im


def pool(bg: Image.Image, cx: float, top: float, bottom: float, half: float, strength=0.32) -> Image.Image:
    """a soft cream pool of stage light on the curtain behind a figure (screen blend, wide feather)"""
    W, H = bg.size
    m = Image.new('L', (W, H), 0)
    ImageDraw.Draw(m).ellipse((cx - half, top, cx + half, bottom), fill=255)
    m = m.filter(ImageFilter.GaussianBlur(half * 0.45))
    arr = np.asarray(bg).astype(np.float32) / 255
    light = np.array([1.0, 0.96, 0.86], np.float32)
    w = (np.asarray(m).astype(np.float32) / 255 * strength)[..., None]
    out = 1 - (1 - arr) * (1 - light * w)
    return Image.fromarray(np.clip(out * 255, 0, 255).astype(np.uint8))


def ground(bg: Image.Image, figs) -> Image.Image:
    """a soft contact shadow under each figure's feet (on the BG layer, so the figures do not float)"""
    W, H = bg.size
    m = Image.new('L', (W, H), 0)
    d = ImageDraw.Draw(m)
    for cx, fy, half in figs:
        d.ellipse((cx - half, fy - half * 0.14, cx + half, fy + half * 0.14), fill=150)
    m = m.filter(ImageFilter.GaussianBlur(max(6, figs[0][2] * 0.12)))
    shade = Image.new('RGB', (W, H), (24, 62, 74))
    return Image.composite(shade, bg, m.point(lambda v: int(v * 0.5)))


def feet(fig: Image.Image, x: int, y: int):
    """centre x, sole y and half-width of the bottom 6% of a placed figure"""
    a = np.asarray(fig.getchannel('A')) > 128
    rows = a[int(a.shape[0] * 0.94):]
    xs = np.nonzero(rows.any(0))[0]
    return x + (xs[0] + xs[-1]) / 2, y + fig.height - 4, (xs[-1] - xs[0]) / 2 + 18


def base(w: int, h: int) -> Image.Image:
    src = Image.open(ART / '2026-12-13-batch1/delivery/bg-mg-base-r-a.png').convert('RGB').transpose(Image.FLIP_LEFT_RIGHT)
    k = max(w / src.width, h / src.height)
    return src.resize((round(src.width * k), round(src.height * k)), Image.LANCZOS)


def main():
    (OUT / 'cover').mkdir(parents=True, exist_ok=True); (OUT / 'thumbnail').mkdir(parents=True, exist_ok=True)
    hl = clean(Image.open(ART / 'cast/headliner/approved/full.png'))
    sg = clean(Image.open(ART / 'cast/singer/approved/full.png'))

    # --- cover 1920x1080
    cover_bg = base(1920, 1080).crop((0, 0, 1920, 1080)).convert('RGBA')
    cover_bg.alpha_composite(prop('mg_chandelier', 240), (868, -24))
    cover_bg.alpha_composite(prop('mg_star_sign', 190, flip=True), (1700, 300))
    cover_bg = cover_bg.convert('RGB')
    singer = resize(sg, 860).transpose(Image.FLIP_LEFT_RIGHT)      # faces right
    head = resize(hl, 930)                                          # faces left, as painted
    s_xy = (500, 972 - singer.height)
    h_xy = (1560 - head.width, 976 - head.height)
    cover_bg = pool(cover_bg, s_xy[0] + singer.width / 2, 120, 1000, 360)
    cover_bg = pool(cover_bg, h_xy[0] + head.width / 2, 60, 1000, 380)
    cover_bg = ground(cover_bg, [feet(singer, *s_xy), feet(head, *h_xy)])
    cover_fg = Image.new('RGBA', (1920, 1080))
    cover_fg.alpha_composite(singer, s_xy)
    cover_fg.alpha_composite(head, h_xy)
    cover_bg.save(OUT / 'cover/FishnetFatale-Cover-BG.png', optimize=True)
    cover_fg.save(OUT / 'cover/FishnetFatale-Cover-FG.png', optimize=True)
    prev = cover_bg.convert('RGBA'); prev.alpha_composite(cover_fg)
    prev.convert('RGB').save(OUT / 'cover/FishnetFatale-Cover-PREVIEW-only.png', optimize=True)

    # --- thumbnail 1024x1024: the headliner alone, right of centre
    big = base(1024, 1024)
    x0 = (big.width - 1024) // 2 + 40
    thumb_bg = big.crop((x0, 0, x0 + 1024, 1024)).convert('RGBA')
    thumb_bg.alpha_composite(prop('mg_chandelier', 250), (120, -16))
    thumb_bg = thumb_bg.convert('RGB')
    fig = resize(hl, 900)
    f_xy = (1024 - fig.width - 60, 946 - fig.height)
    thumb_bg = pool(thumb_bg, f_xy[0] + fig.width / 2, 40, 980, 380)
    thumb_bg = ground(thumb_bg, [feet(fig, *f_xy)])
    thumb_fg = Image.new('RGBA', (1024, 1024))
    thumb_fg.alpha_composite(fig, f_xy)
    thumb_bg.save(OUT / 'thumbnail/FishnetFatale-Thumbnail-BG.png', optimize=True)
    thumb_fg.save(OUT / 'thumbnail/FishnetFatale-Thumbnail-FG.png', optimize=True)
    tp = thumb_bg.convert('RGBA'); tp.alpha_composite(thumb_fg)
    tp.convert('RGB').save(OUT / 'thumbnail/FishnetFatale-Thumbnail-PREVIEW-only.png', optimize=True)
    shutil.copyfile(LOGO, OUT / 'thumbnail/Silverstars-Logo.png')
    print('store art written to', OUT)


if __name__ == '__main__':
    main()
