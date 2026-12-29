"""Tan Lines store art: 1024x1024 thumbnail and 1920x1080 cover, each as BG + transparent FG (house rules G1, G1b, G2).

Background: the main-game day beach exactly as the game composes it (static/assets/sprites/tanLinesScene/mg/base.jpg
plus the landscape layers of src/game/sceneLayout.json: clouds, the palm, the pennant poles), so the store shows the
game's own court. Figures: the in-game cast's assembled rest pictures (new-games/tan-lines/art/cast/<who>/assembled.png,
equal to the Stone-approved full-length masters, 12-16: ace c, captain b; house rule B17).

Cover: both cast (G1). The ace on the left, mirrored to face right; the rival captain on the right facing left as
painted: they face each other across the court. A soft pool of light behind each figure (cast-reads-off-background)
and a contact shadow on the sand. Top-right ~16% x 14% and bottom-left ~24% x 34% stay clear of the figures (G1).
Thumbnail: ONE character (G1b), the ace (main game) right of centre; bottom-left free for the Silverstars logo,
shipped as its own file. No text on either (the platform shows the name). Not dark (G2: check_thumbnail.py --upload).

  /Applications/anaconda3/bin/python3 design/build_store_art.py
"""
import json
import shutil
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter
from scipy import ndimage

APP = Path(__file__).resolve().parents[1]
SCENE = APP / 'static/assets/sprites/tanLinesScene/mg'
CAST = Path('/Users/stone/stake-engine/new-games/tan-lines/art/cast')
OUT = Path('/Users/stone/stake-engine/upload/TanLines')
LOGO = Path('/Users/stone/stake-engine/upload/DelftTulips/thumbnail/Silverstars-Logo.png')
FILES = {'tlSceneMgPalmTrunkL': 'palm_trunk_l', 'tlSceneMgPalmCrownL': 'palm_crown_l', 'tlSceneMgPole': 'pole',
         'tlSceneMgFlagCoral': 'flag_coral', 'tlSceneMgFlagTeal': 'flag_teal', 'tlSceneMgFlagYellow': 'flag_yellow',
         'tlSceneMgCloudL': 'cloud_l', 'tlSceneMgCloudM': 'cloud_m', 'tlSceneMgCloudS': 'cloud_s'}


def clean(im: Image.Image) -> Image.Image:
    """stray specks gone (the masters are clean; this only guards), cropped to the ink"""
    arr = np.array(im.convert('RGBA'))
    a = arr[..., 3].astype(np.int32)
    a[a < 10] = 0
    lab, n = ndimage.label(a > 0, structure=np.ones((3, 3)))
    if n > 1:
        sizes = ndimage.sum(np.ones_like(a), lab, range(1, n + 1))
        a[np.isin(lab, np.where(sizes < 60)[0] + 1)] = 0
    arr[..., 3] = a
    arr[a == 0, :3] = 0
    im = Image.fromarray(arr.astype(np.uint8))
    return im.crop(im.getchannel('A').getbbox())


def resize(im: Image.Image, h: float) -> Image.Image:
    k = h / im.height
    return im.convert('RGBa').resize((round(im.width * k), round(h)), Image.LANCZOS).convert('RGBA')


def beach(skip_x=None) -> Image.Image:
    """the game's landscape main-game backdrop on its 1920 x 1080 plate (sceneLayout.json; gulls left out)"""
    lay = json.loads((APP / 'src/game/sceneLayout.json').read_text())['mg']
    bg = Image.open(SCENE / 'base.jpg').convert('RGBA')
    for L in lay['layers']:
        if L.get('only') == 'port' or L['key'] not in FILES:
            continue
        if skip_x is not None and L['x'] < skip_x and L['key'] in ('tlSceneMgPole', 'tlSceneMgFlagCoral'):
            continue        # the thumbnail crop would cut the left pennant to a sliver at its edge
        im = Image.open(SCENE / f"{FILES[L['key']]}.png").convert('RGBA')
        s = L.get('s', 1)
        im = im.convert('RGBa').resize((round(im.width * s), round(im.height * s)), Image.LANCZOS).convert('RGBA')
        if L.get('fx'):
            im = im.transpose(Image.FLIP_LEFT_RIGHT)
        x = round(L['x'] - L.get('ax', 0) * im.width)
        y = round(L['y'] - L.get('ay', 0) * im.height)
        bg.alpha_composite(im, (x, y)) if 0 <= x and 0 <= y else paste_any(bg, im, x, y)
    return bg.convert('RGB')


def paste_any(bg: Image.Image, im: Image.Image, x: int, y: int):
    layer = Image.new('RGBA', bg.size)
    layer.paste(im, (x, y), im)
    bg.alpha_composite(layer)


def pool(bg: Image.Image, cx: float, top: float, bottom: float, half: float, strength=0.30) -> Image.Image:
    """a soft warm-white pool of light behind a figure (screen blend, wide feather)"""
    W, H = bg.size
    m = Image.new('L', (W, H), 0)
    ImageDraw.Draw(m).ellipse((cx - half, top, cx + half, bottom), fill=255)
    m = m.filter(ImageFilter.GaussianBlur(half * 0.45))
    arr = np.asarray(bg).astype(np.float32) / 255
    light = np.array([1.0, 0.97, 0.90], np.float32)
    w = (np.asarray(m).astype(np.float32) / 255 * strength)[..., None]
    out = 1 - (1 - arr) * (1 - light * w)
    return Image.fromarray(np.clip(out * 255, 0, 255).astype(np.uint8))


def ground(bg: Image.Image, figs) -> Image.Image:
    """a soft contact shadow under each figure's feet (on the BG layer, so the figures do not float)"""
    W, H = bg.size
    m = Image.new('L', (W, H), 0)
    d = ImageDraw.Draw(m)
    for cx, fy, half in figs:
        d.ellipse((cx - half, fy - half * 0.13, cx + half, fy + half * 0.13), fill=150)
    m = m.filter(ImageFilter.GaussianBlur(max(6, figs[0][2] * 0.12)))
    shade = Image.new('RGB', (W, H), (150, 110, 62))
    return Image.composite(shade, bg, m.point(lambda v: int(v * 0.55)))


def feet(fig: Image.Image, x: int, y: int):
    """centre x, sole y and half-width of the bottom 6% of a placed figure"""
    a = np.asarray(fig.getchannel('A')) > 128
    rows = a[int(a.shape[0] * 0.94):]
    xs = np.nonzero(rows.any(0))[0]
    return x + (xs[0] + xs[-1]) / 2, y + fig.height - 4, (xs[-1] - xs[0]) / 2 + 18


def drop_cut_shadow(bg: Image.Image, box=(0, 790, 150, 890), shift=230) -> Image.Image:
    """The thumbnail crop starts right of the volleyball net painted into base.jpg, but the net pole's shadow reaches
    past the crop edge: a grey-blue streak at the bottom left with nothing to cast it (12-20). Clone the sand from
    `shift` px to the right over it (the brush strokes run horizontally, so the texture carries on), feathered."""
    arr = np.asarray(bg).astype(np.float32)
    x0, y0, x1, y1 = box
    r, b = arr[..., 0], arr[..., 2]
    m = np.zeros(arr.shape[:2], np.float32)
    sub = (r[y0:y1, x0:x1] - b[y0:y1, x0:x1] < 95) & (r[y0:y1, x0:x1] < 235)
    m[y0:y1, x0:x1] = sub
    m = ndimage.binary_dilation(m > 0, iterations=6).astype(np.float32)
    m = ndimage.gaussian_filter(m, 3.0)[..., None]
    src = np.roll(arr, -shift, axis=1)
    return Image.fromarray(np.clip(arr * (1 - m) + src * m, 0, 255).astype(np.uint8))


def boxes_clear(fg: Image.Image):
    """G1: alpha ink inside the top-right 16% x 14% and the bottom-left 24% x 34% boxes"""
    a = np.asarray(fg.getchannel('A')) > 24
    H, W = a.shape
    tr = a[:int(H * 0.14), int(W * 0.84):].sum()
    bl = a[int(H * 0.66):, :int(W * 0.24)].sum()
    return int(tr), int(bl)


def main():
    (OUT / 'cover').mkdir(parents=True, exist_ok=True); (OUT / 'thumbnail').mkdir(parents=True, exist_ok=True)
    ace = clean(Image.open(CAST / 'ace/assembled.png'))
    cap = clean(Image.open(CAST / 'captain/assembled.png'))
    plate = beach()

    # --- cover 1920x1080
    cover_bg = plate.copy()
    a_fig = resize(ace, 930).transpose(Image.FLIP_LEFT_RIGHT)      # faces right
    c_fig = resize(cap, 950)                                        # faces left, as painted
    a_xy = (500, 1040 - a_fig.height)
    c_xy = (1500 - c_fig.width, 1046 - c_fig.height)
    cover_bg = pool(cover_bg, a_xy[0] + a_fig.width / 2, 80, 1060, 340)
    cover_bg = pool(cover_bg, c_xy[0] + c_fig.width / 2, 60, 1060, 360)
    cover_bg = ground(cover_bg, [feet(a_fig, *a_xy), feet(c_fig, *c_xy)])
    cover_fg = Image.new('RGBA', (1920, 1080))
    cover_fg.alpha_composite(a_fig, a_xy)
    cover_fg.alpha_composite(c_fig, c_xy)
    print('cover figure ink in the G1 boxes (top-right, bottom-left):', boxes_clear(cover_fg))
    cover_bg.save(OUT / 'cover/TanLines-Cover-BG.png', optimize=True)
    cover_fg.save(OUT / 'cover/TanLines-Cover-FG.png', optimize=True)
    prev = cover_bg.convert('RGBA'); prev.alpha_composite(cover_fg)
    prev.convert('RGB').save(OUT / 'cover/TanLines-Cover-PREVIEW-only.png', optimize=True)

    # --- Studio "Wide 16:9" tile, 1920x1080 (12-20): the ace alone in the middle, as painted. The Wide tile shows
    # one figure (Delft Tulips / Starboard precedent) but the cover BG carries both figures' contact shadows, so
    # with only the ace on it the captain's shadow lay on the sand with nobody over it: this BG has one shadow,
    # under her. Not staged in upload/ (stakecli does not carry store art): Studio -> Media -> Create tile -> Wide,
    # FG scaled to fill the canvas exactly so the feet sit on the shadow (the editor shrinks a new FG on load).
    wide_bg = plate.copy()
    # Studio's "Foreground focus" box on this canvas is the centred square y 107..972: head to toes inside it.
    w_fig = resize(ace, 860)
    w_xy = (round(960 - w_fig.width / 2), 970 - w_fig.height)
    wide_bg = pool(wide_bg, 960, 80, 1060, 360)
    wide_bg = ground(wide_bg, [feet(w_fig, *w_xy)])
    wide_fg = Image.new('RGBA', (1920, 1080))
    wide_fg.alpha_composite(w_fig, w_xy)
    WIDE = APP / 'design/store_wide'
    WIDE.mkdir(exist_ok=True)
    wide_bg.save(WIDE / 'TanLines-Wide-BG.png', optimize=True)
    wide_fg.save(WIDE / 'TanLines-Wide-FG.png', optimize=True)
    wp = wide_bg.convert('RGBA'); wp.alpha_composite(wide_fg)
    wp.convert('RGB').save(WIDE / 'TanLines-Wide-PREVIEW-only.jpg', quality=90)

    # --- thumbnail 1024x1024: the ace alone, right of centre, the palm and the left pennant behind
    k = 1024 / 1080
    big = beach(skip_x=300).resize((round(1920 * k), 1024), Image.LANCZOS)
    x0 = 215
    thumb_bg = drop_cut_shadow(big.crop((x0, 0, x0 + 1024, 1024)))
    fig = resize(ace, 940)
    f_xy = (1024 - fig.width - 70, 1000 - fig.height)
    thumb_bg = pool(thumb_bg, f_xy[0] + fig.width / 2, 30, 1010, 360)
    thumb_bg = ground(thumb_bg, [feet(fig, *f_xy)])
    thumb_fg = Image.new('RGBA', (1024, 1024))
    thumb_fg.alpha_composite(fig, f_xy)
    thumb_bg.save(OUT / 'thumbnail/TanLines-Thumbnail-BG.png', optimize=True)
    thumb_fg.save(OUT / 'thumbnail/TanLines-Thumbnail-FG.png', optimize=True)
    tp = thumb_bg.convert('RGBA'); tp.alpha_composite(thumb_fg)
    tp.convert('RGB').save(OUT / 'thumbnail/TanLines-Thumbnail-PREVIEW-only.png', optimize=True)
    shutil.copyfile(LOGO, OUT / 'thumbnail/Silverstars-Logo.png')
    print('store art written to', OUT)


if __name__ == '__main__':
    main()
