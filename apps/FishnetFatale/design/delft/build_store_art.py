"""Delft Tulips store art (11-26 retheme): 1024x1024 thumbnail and 1920x1080 cover, each as BG + transparent FG.

Backgrounds: art/2026-11-26-delft-store (Codex, no people). Figures: the approved full-body masters
(art/cast-delft/<who>/approved/full.png), the same drawings as the in-game cast (house rule B17).
Cover: both cast (G1): the painter on the left turned to face right, the broker on the right facing left.
Top-right ~16%x14% and bottom-left ~24%x34% stay clear (G1). Thumbnail: ONE character (G1b), the broker, right of
centre, bottom-left free for the Silverstars logo (its own file). No text (the platform shows the name). Not dark (G2:
check_thumbnail.py). Writes upload/DelftTulips/{cover,thumbnail}/DelftTulips-*.png (the Plumed Altar files are moved to
_plumed_altar_1126/ there). (design/build_store_art.py is the Plumed Altar version, kept for reference.)

  /Applications/anaconda3/bin/python3 design/delft/build_store_art.py
"""
import shutil
from pathlib import Path
import numpy as np
from PIL import Image, ImageFilter
from scipy import ndimage

STORE = Path('/Users/stone/stake-engine/new-games/delft-tulips/art/2026-11-26-delft-store')
CAST = Path('/Users/stone/stake-engine/new-games/delft-tulips/art/cast-delft')
PICK = {'cover-bg': 'b', 'thumb-bg': 'a'}
OUT = Path('/Users/stone/stake-engine/upload/DelftTulips')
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
    shade = Image.new('RGB', (W, H), (44, 78, 46))      # grass
    return Image.composite(shade, bg, m.point(lambda v: int(v * 0.55)))


def feet(fig: Image.Image, x: int, y: int):
    """centre x, sole y and half-width of the bottom 6% of a placed figure"""
    a = np.asarray(fig.getchannel('A')) > 128
    rows = a[int(a.shape[0] * 0.94):]
    xs = np.nonzero(rows.any(0))[0]
    return x + (xs[0] + xs[-1]) / 2, y + fig.height - 4, (xs[-1] - xs[0]) / 2 + 18


def main():
    (OUT / 'cover').mkdir(parents=True, exist_ok=True); (OUT / 'thumbnail').mkdir(parents=True, exist_ok=True)
    mg = clean(Image.open(CAST / 'mg/approved/full.png'))
    fg = clean(Image.open(CAST / 'fg/approved/full.png'))
    # the Plumed Altar files go to a backup beside them (the folder name stays: ship.sh / preflight stage it)
    for sub in ('cover', 'thumbnail'):
        bak = OUT / sub / '_plumed_altar_1126'
        for f in (OUT / sub).glob('ObsidianSun-*.png'):
            bak.mkdir(exist_ok=True); f.rename(bak / f.name)

    # --- cover 1920x1080: the tulip field cropped to 16:9 around the middle
    src = Image.open(STORE / f"delivery/cover-bg-{PICK['cover-bg']}.png").convert('RGB')
    ch = round(src.width * 9 / 16); y0 = (src.height - ch) // 2
    cover_bg = src.crop((0, y0, src.width, y0 + ch)).resize((1920, 1080), Image.LANCZOS)
    cover_fg = Image.new('RGBA', (1920, 1080))
    pa = resize(fg, 900).transpose(Image.FLIP_LEFT_RIGHT)      # the painter, turned to face right
    br = resize(mg, 930)                                         # the broker, faces left
    cover_fg.alpha_composite(pa, (560, 1060 - pa.height))
    cover_fg.alpha_composite(br, (1560 - br.width, 1066 - br.height))
    cover_bg = ground(cover_bg, [feet(pa, 560, 1060 - pa.height), feet(br, 1560 - br.width, 1066 - br.height)])
    cover_bg.save(OUT / 'cover/DelftTulips-Cover-BG.png', optimize=True)
    cover_fg.save(OUT / 'cover/DelftTulips-Cover-FG.png', optimize=True)
    prev = cover_bg.convert('RGBA'); prev.alpha_composite(cover_fg)
    prev.convert('RGB').save(OUT / 'cover/DelftTulips-Cover-PREVIEW-only.png', optimize=True)

    # --- thumbnail 1024x1024: ONE character (G1b), the broker right of centre; bottom-left free for the logo
    thumb_bg = Image.open(STORE / f"delivery/thumb-bg-{PICK['thumb-bg']}.png").convert('RGB').resize((1024, 1024), Image.LANCZOS)
    fig = resize(mg, 960)
    thumb_fg = Image.new('RGBA', (1024, 1024))
    thumb_fg.alpha_composite(fig, (1024 - fig.width - 30, 1016 - fig.height))
    thumb_bg = ground(thumb_bg, [feet(fig, 1024 - fig.width - 30, 1016 - fig.height)])
    thumb_bg.save(OUT / 'thumbnail/DelftTulips-Thumbnail-BG.png', optimize=True)
    thumb_fg.save(OUT / 'thumbnail/DelftTulips-Thumbnail-FG.png', optimize=True)
    tp = thumb_bg.convert('RGBA'); tp.alpha_composite(thumb_fg)
    tp.convert('RGB').save(OUT / 'thumbnail/DelftTulips-Thumbnail-PREVIEW-only.png', optimize=True)
    shutil.copyfile(LOGO, OUT / 'thumbnail/Silverstars-Logo.png')
    print('store art written to', OUT)


if __name__ == '__main__':
    main()
