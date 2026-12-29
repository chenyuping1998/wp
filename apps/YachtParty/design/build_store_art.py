"""Starboard Sweetheart store art: the square thumbnail and the wide cover, each as BG + FG layers.

    /Applications/anaconda3/bin/python3 design/build_store_art.py

Writes
  design/thumbnail/YachtParty-BG.png   1024x1024 opaque backdrop
  design/thumbnail/YachtParty-FG.png   1024x1024 the MG host alone on transparency (house-rules G1b: one character)
  design/cover/YachtParty-Cover-BG.png 1920x1080 opaque backdrop
  design/cover/YachtParty-Cover-FG.png 1920x1080 the captain and the host on transparency
  design/cover/_preview_overlays.png   the cover with the page's overlays drawn on (top-right rating pill,
                                       bottom-left thumbnail tile) - both areas must stay clear of the cast
  design/thumbnail/_preview_200.png    BG+FG at 200 px, the size the tile is judged at

The backdrop is the game's own harbour plate (static/assets/yacht/ypBgBase.webp: batch B bg-mg-land-a, the plate the
base game stands on, 12-06), the figures the approved full-body masters (the same art as the game's rest drawings).
The brightness gate (check_thumbnail.py) runs on the outputs.
"""

import os

from PIL import Image, ImageFilter

D = os.path.dirname(os.path.abspath(__file__))
ROOT = '/Users/stone/stake-engine'
ART = os.path.join(ROOT, 'new-games/yacht-party/art')
BG_SRC = os.path.join(D, '..', 'static/assets/yacht/ypBgBase.webp')   # 1920 x 1080
HOST = os.path.join(ART, 'cast/host/approved/full.png')          # faces the viewer's left
CAPTAIN = os.path.join(ART, 'cast/captain/approved/full.png')    # faces the viewer's right
GAME = 'YachtParty'
os.makedirs(os.path.join(D, 'thumbnail'), exist_ok=True)
os.makedirs(os.path.join(D, 'cover'), exist_ok=True)


def figure(path, height):
    im = Image.open(path).convert('RGBA')
    im = im.crop(im.getbbox())
    return im.resize((round(im.width * height / im.height), height), Image.LANCZOS)


def contact_shadow(size, fig, x, y, strength=0.28):
    """a soft oval under the feet, so the figure stands on the dock instead of floating (on its own layer: FG)"""
    w, h = size
    sh = Image.new('RGBA', (w, h), (0, 0, 0, 0))
    a = fig.split()[3]
    feet = a.crop((0, int(fig.height * 0.94), fig.width, fig.height)).getbbox()
    if not feet:
        return sh
    fx0, fx1 = x + feet[0], x + feet[2]
    cy = y + fig.height - 4
    oval = Image.new('L', (w, h), 0)
    from PIL import ImageDraw
    ImageDraw.Draw(oval).ellipse((fx0 - 30, cy - 16, fx1 + 30, cy + 16), fill=int(255 * strength))
    oval = oval.filter(ImageFilter.GaussianBlur(10))
    sh.putalpha(oval)
    return Image.composite(Image.new('RGBA', (w, h), (40, 52, 60, 255)), sh, oval)


def bg_cover():
    src = Image.open(BG_SRC).convert('RGB')
    return src.resize((1920, 1080), Image.LANCZOS)


def bg_square(x0):
    src = Image.open(BG_SRC).convert('RGB')
    s = src.height
    return src.crop((x0, 0, x0 + s, s)).resize((1024, 1024), Image.LANCZOS)


def build_thumbnail():
    """the host alone, large and cut by the bottom edge at the thigh: he fills the tile, and no feet means he never
    stands on the water (the full-length version had one shoe over the sea)"""
    bg = bg_square(689)          # the same window as on the 1672 px style frame (x 600)
    fg = Image.new('RGBA', (1024, 1024), (0, 0, 0, 0))
    host = figure(HOST, 1560)
    x, y = (1024 - host.width) // 2 - 10, 48
    fg.alpha_composite(host, (x, y))
    bg.save(os.path.join(D, 'thumbnail', f'{GAME}-BG.png'))
    fg.save(os.path.join(D, 'thumbnail', f'{GAME}-FG.png'))
    comp = bg.convert('RGBA')
    comp.alpha_composite(fg)
    comp.convert('RGB').resize((200, 200), Image.LANCZOS).save(os.path.join(D, 'thumbnail', '_preview_200.png'))
    comp.convert('RGB').save(os.path.join(D, 'thumbnail', '_preview_full.png'))


def build_cover():
    W, H = 1920, 1080
    bg = bg_cover()
    fg = Image.new('RGBA', (W, H), (0, 0, 0, 0))
    # both cut by the bottom edge at the thigh (a full-length captain stood on the open sea); the captain (left,
    # facing right) toward the host (right, facing left); heads clear of the rating pill, legs clear of the tile
    hgt = 1500
    cap, host = figure(CAPTAIN, hgt), figure(HOST, hgt)
    for fig, c, top in ((cap, 800, 175), (host, 1420, 165)):
        fg.alpha_composite(fig, (c - fig.width // 2, top))
    bg.save(os.path.join(D, 'cover', f'{GAME}-Cover-BG.png'))
    fg.save(os.path.join(D, 'cover', f'{GAME}-Cover-FG.png'))
    # the page's overlays: rating pill top-right (~16% x 14%), thumbnail tile bottom-left (~24% x 34%)
    comp = bg.convert('RGBA')
    comp.alpha_composite(fg)
    from PIL import ImageDraw
    o = ImageDraw.Draw(comp)
    o.rectangle((W - int(W * 0.16), 0, W - 1, int(H * 0.14)), outline=(255, 0, 255, 255), width=6)
    o.rectangle((0, H - int(H * 0.34), int(W * 0.24), H - 1), outline=(255, 0, 255, 255), width=6)
    comp.convert('RGB').save(os.path.join(D, 'cover', '_preview_overlays.png'))
    # clearance in numbers: FG ink inside either overlay box
    a = fg.split()[3]
    tr = a.crop((W - int(W * 0.16), 0, W, int(H * 0.14))).getbbox()
    bl = a.crop((0, H - int(H * 0.34), int(W * 0.24), H)).getbbox()
    print('cover overlays clear:', 'top-right' if not tr else f'top-right HAS INK {tr}', '|',
          'bottom-left' if not bl else f'bottom-left HAS INK {bl}')


if __name__ == '__main__':
    build_thumbnail()
    build_cover()
    print('wrote', os.path.join(D, 'thumbnail'), os.path.join(D, 'cover'))
