# Fang Frenzy Buy Bonus card art v2 (2026-11-29).
#
# v1 (build_fang_ui_v2.mjs) put the 256 px game symbols, scaled up past 2x, on a purple haze: soft, and the same
# picture as the reels. v2 builds a little scene per card from the game's high-resolution art only:
#   the hall (castle_loading_far_v2.webp, the moonlit window bay), the Count (fangLoading/poster_hero.webp),
#   the moon pendant (fangIntro/moon_body_v1.png), and the v2 wheel / button / plate textures (fangUi/*_v2.webp).
# 960 x 720 (the card scene is 4:3, object-fit cover). Writes fangUi/buy_art_<mode>_v2.webp; BuyEmblem points at them.
import os, sys
import numpy as np
from PIL import Image, ImageFilter, ImageEnhance
sys.path.insert(0, os.path.dirname(__file__))
from build_fang_ui_v2 import SP, arr, img, hexc, moon_face, wing

UI = os.path.join(SP, 'fangUi')
W, H = 960, 720

def load(rel): return Image.open(os.path.join(SP, rel)).convert('RGBA')

HALL = load('fangIntro/castle_loading_far_v2.webp')
COUNT = load('fangLoading/poster_hero.webp')

def hall(tint, crop=(0, 70, 760, 640), dark=.62, blur=2.2):
    """The window bay of the hall, out of focus, dimmed, washed with the card's colour from below."""
    bg = HALL.crop(crop).resize((W, H), Image.LANCZOS).filter(ImageFilter.GaussianBlur(blur))
    a = arr(bg)
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    glow = np.clip(1 - np.hypot((xx - W * .55) / (W * .55), (yy - H * .62) / (H * .55)), 0, 1) ** 1.6
    a[..., :3] = a[..., :3] * dark + glow[..., None] * hexc(tint) * .42
    vig = np.clip(np.hypot((xx - W / 2) / (W * .62), (yy - H / 2) / (H * .62)), 0, 1) ** 2
    a[..., :3] *= (1 - .55 * vig[..., None])
    a[..., 3] = 1
    return img(a)

def halo(can, cx, cy, r, color, strength=.55):
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    g = np.clip(1 - np.hypot(xx - cx, yy - cy) / r, 0, 1) ** 2 * strength
    layer = np.dstack([np.broadcast_to(hexc(color), (H, W, 3)), g])
    base = arr(can); out = base.copy()
    out[..., :3] = np.clip(base[..., :3] + layer[..., :3] * layer[..., 3:4], 0, 1)
    return img(out)

def shadow_of(im, r=10, alpha=.6, dy=10):
    a = arr(im); s = np.zeros_like(a); s[..., 3] = a[..., 3] * alpha
    sh = img(s).filter(ImageFilter.GaussianBlur(r))
    return sh, dy

def put(can, im, x, y, shadow=True):
    if shadow:
        sh, dy = shadow_of(im)
        can.alpha_composite(sh, (int(x), int(y + dy)))
    can.alpha_composite(im, (int(x), int(y)))

def coin(size, squash=1.0, bright=1.0):
    m = moon_face(size)
    if squash != 1.0: m = m.resize((m.width, max(1, int(m.height * squash))), Image.LANCZOS)
    if bright != 1.0: m = ImageEnhance.Brightness(m).enhance(bright)
    return m

def ui(name, scale):
    im = Image.open(os.path.join(UI, name)).convert('RGBA')
    return im.resize((int(im.width * scale), int(im.height * scale)), Image.LANCZOS)

def silver_coin(size, label, squash=1.0):
    """The Hold & Spin coin: the v2 silver-bezel plate with a value in the game's gold lettering."""
    from build_fang_ui_v2 import title
    plate = ui('bat_crest_v2.webp', size / 640)
    t = title(label, size * .62, size * .34, '#fff6d4', '#ffd34e', '#b06a1c', '#ffe9a8')
    plate.alpha_composite(t, (int((plate.width - t.width) / 2), int((plate.height - t.height) / 2)))
    if squash != 1.0: plate = plate.resize((plate.width, max(1, int(plate.height * squash))), Image.LANCZOS)
    return plate

def card_holdandspin():
    can = hall('#cfe3e8')
    can = halo(can, W * .5, H * .58, 380, '#cfe3e8', .45)
    # coins lying in perspective at the back, three standing in front
    for x, y, s, lab in [(170, 470, 260, '2×'), (520, 480, 280, '5×'), (350, 420, 240, '3×')]:
        put(can, silver_coin(s, lab, .42), x, y)
    for x, y, s, lab in [(120, 230, 270, '10×'), (590, 220, 280, '25×'), (330, 140, 340, '50×')]:
        put(can, silver_coin(s, lab), x, y)
    return can

def card_bonus():
    can = hall('#7fe0d8', crop=(880, 70, 1640, 640))
    can = halo(can, W * .5, H * .5, 420, '#7fe0d8', .4)
    arch = ui('bat_arch_v2.webp', .5)
    put(can, arch, (W - arch.width) / 2, H - arch.height + 70, shadow=False)
    k = 690 / COUNT.height
    c = COUNT.resize((int(COUNT.width * k), 690), Image.LANCZOS)
    put(can, c, (W - c.width) / 2 + 30, 60)
    return can

def card_bat(lit):
    can = hall('#d34d70' if lit else '#ac7bd3', crop=(460, 60, 1220, 630))
    can = halo(can, W * .5, H * .52, 420, '#d34d70' if lit else '#ac7bd3', .55 if lit else .4)
    arch = ui('bat_arch_v2.webp', .58)
    put(can, arch, (W - arch.width) / 2, H - arch.height + 30, shadow=False)
    btn = ui('bat_button_lit_v2.webp' if lit else 'bat_button_v2.webp', 1.15)
    put(can, btn, (W - btn.width) / 2, H * .5 - btn.height / 2 - 10)
    if lit:
        # a pair of wings rising behind for the sure win: the stronger card
        lw, rw = wing(330), wing(330, flip=True)
        can2 = Image.new('RGBA', (W, H)); can2.alpha_composite(lw, (int(W / 2 - 120 - lw.width), 120)); can2.alpha_composite(rw, (int(W / 2 + 120), 120))
        base = can.copy(); base.alpha_composite(can2); base.alpha_composite(btn, (int((W - btn.width) / 2), int(H * .5 - btn.height / 2 - 10)))
        can = base
    return can

def card_sunboost():
    can = hall('#ffd34e', crop=(0, 40, 760, 610))
    can = halo(can, W * .5, H * .55, 440, '#ffd34e', .5)
    disc = ui('moon_disc_4_v2.webp', .62)
    ring = ui('moon_ring_v2.webp', .62 * 1.175 * 1024 / 1200)
    needle = ui('moon_needle_v2.webp', .62 * .91 * 500 / 760)
    hub = ui('moon_hub_v2.webp', .62 * .33 * 500 / 300)
    cx, cy = W / 2, H * .62
    put(can, disc, cx - disc.width / 2, cy - disc.height / 2)
    can.alpha_composite(ring, (int(cx - ring.width / 2), int(cy - ring.height / 2)))
    can.alpha_composite(needle, (int(cx - needle.width / 2), int(cy - needle.height * 620 / 760)))
    can.alpha_composite(hub, (int(cx - hub.width / 2), int(cy - hub.height / 2)))
    return can

CARDS = {'holdandspin': card_holdandspin, 'bonus': card_bonus, 'scarab5': lambda: card_bat(False), 'scarab10': lambda: card_bat(True), 'sunboost': card_sunboost}

if __name__ == '__main__':
    prev = sys.argv[1] if len(sys.argv) > 1 else None
    tiles = []
    for name, fn in CARDS.items():
        im = fn().convert('RGB')
        im.save(os.path.join(UI, f'buy_art_{name}_v2.webp'), quality=88, method=6)
        tiles.append(im)
    if prev:
        sheet = Image.new('RGB', (W * 3 // 2, H * 2 // 2 * 1), (20, 14, 30))
        sheet = Image.new('RGB', (480 * 3, 360 * 2), (20, 14, 30))
        for i, t in enumerate(tiles): sheet.paste(t.resize((480, 360)), ((i % 3) * 480, (i // 3) * 360))
        sheet.save(prev, quality=88)
    print('buy art v2 written')
