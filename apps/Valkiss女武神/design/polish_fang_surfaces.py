"""Bake the Fang Frenzy material pass from the original registered artwork."""
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw
from scipy.ndimage import gaussian_filter, shift

ROOT = Path(__file__).resolve().parents[1]
SPRITES = ROOT / 'static/assets/sprites'
OUTPUT = SPRITES / 'fangPolished'
ACTING = SPRITES / 'fangActingV2'
SYMBOLS = SPRITES / 'fangSymbols'


def smooth(v, low, high):
    t = np.clip((v - low) / (high - low), 0, 1)
    return t * t * (3 - 2 * t)


def luma(rgb):
    return rgb @ np.array([.2126, .7152, .0722], dtype=np.float32)


def pixels(image):
    return np.asarray(image, dtype=np.float32) / 255


def byte_image(values):
    return Image.fromarray(np.round(np.clip(values, 0, 1) * 255).astype(np.uint8))


def wash(x, y, cx, cy, rx, ry):
    return np.exp(-2 * (((x - cx) / rx) ** 2 + ((y - cy) / ry) ** 2))


def symbol(source, material):
    image = Image.open(source).convert('RGBA')
    a = pixels(image)
    rgb, alpha = a[..., :3], a[..., 3]
    y, x = np.mgrid[:image.height, :image.width].astype(np.float32)
    x /= image.width
    y /= image.height
    lum = luma(rgb)
    saturation = np.max(rgb, axis=2) - np.min(rgb, axis=2)
    opaque = smooth(gaussian_filter(alpha, 1.3), .32, .92)
    mean = gaussian_filter(lum * alpha, 1.25) / np.maximum(gaussian_filter(alpha, 1.25), .001)
    lit = wash(x, y, .24, .22, .78, .72)
    edge = wash(x, y, .85, .58, .6, 1.1)
    detail = np.clip(lum - mean, -.12, .12) * .24 * opaque
    specular = smooth(lum, .67, .99) * (1 - smooth(saturation, .12, .45))
    out = rgb + detail[..., None] - .065 * specular[..., None]
    out += (lit * smooth(lum, .06, .50) * .045)[..., None] * [.48, .79, 1]
    out -= (edge * smooth(lum, .16, .75) * .032)[..., None] * [.47, .76, 1]

    if material == 'coffin':
        velvet = smooth(rgb[..., 0] - rgb[..., 1], .15, .36) * opaque
        # A pressed damask alternates highlight and pile direction in the red panels.
        u, v = (x - .5) * 30, (y - .5) * 24
        pattern = (np.cos(u + np.sin(v * 1.4)) * np.cos(v - .6 * np.sin(u))
                   + .5 * np.cos(2 * u + .8) * np.cos(2 * v))
        pile = np.sin(198 * x + 323 * y) * np.sin(237 * y) * .012
        out += (velvet * (pattern * .027 + pile))[..., None] * [.88, .29, .53]
    elif material == 'letter':
        out -= (.046 * specular)[..., None]
        out += (opaque * lit * smooth(lum, .22, .64) * .036)[..., None] * [1, .88, .65]
        out *= .87
    elif material == 'plate':
        # Keep a thin pewter perimeter and deeper velvet in its recess.
        out = rgb * .84
        out += (opaque * lit * .019)[..., None] * [.62, .67, .82]
        rim = smooth(lum, .21, .66) * (1 - smooth(saturation, .11, .28))
        out -= (.065 * rim)[..., None]
        out += (opaque * (np.cos(121 * x + 153 * y) * np.cos(141 * y)) * .005)[..., None]
    elif material in ('glass', 'wing', 'gold'):
        # Favour reflected colour in the material over a broad white highlight.
        tint = {'glass': [.34, .58, 1], 'wing': [.35, .88, 1], 'gold': [1, .66, .27]}[material]
        sheen = lit * smooth(lum, .28, .64) * (1 - smooth(lum, .82, 1))
        out += (.063 * sheen * opaque)[..., None] * tint
        out -= (.026 * edge * smooth(lum, .20, .66) * opaque)[..., None]

    dest = byte_image(np.dstack((out, alpha)))
    assert dest.getchannel('A').tobytes() == image.getchannel('A').tobytes(), source
    return dest


def arch_relief(w, h, centres, floor, relief_height):
    """Low-relief stonework registered to the existing wall plane."""
    mask = Image.new('L', (w, h))
    draw = ImageDraw.Draw(mask)
    for cx, width in centres:
        top, spring = floor - relief_height, floor - relief_height * .59
        # Draw the two quadratic shoulders of the pointed arch.
        left = [(cx - width + width * t * t, spring + (top - spring) * t)
                for t in np.linspace(0, 1, 33)]
        right = [(2 * cx - px, py) for px, py in left[::-1]]
        outline = [(cx - width, floor), *left, *right, (cx + width, floor)]
        draw.line(outline, fill=101, width=max(3, w // 142), joint='curve')
        draw.line(outline, fill=211, width=max(2, w // 385), joint='curve')
        cy = top + (spring - top) * .82
        r = width * .14
        for dx, dy in [(0, -r), (-r, 0), (r, 0), (0, r)]:
            draw.ellipse((cx + dx - r, cy + dy - r, cx + dx + r, cy + dy + r),
                         outline=144, width=max(1, w // 640))
        draw.line([(cx, cy + r * 2), (cx, floor)], fill=95, width=max(1, w // 610))
    return gaussian_filter(pixels(mask), .72)


def masonry(w, h):
    source = Image.open(SPRITES / 'fangIntro/castle_loading_far_v2.webp').convert('RGB')
    # Reuse the existing painted wall's stone relief, minus the base hall's lighting.
    u, v = source.size
    stone = source.crop((int(u * .23), int(v * .16), int(u * .76), int(v * .84)))
    field = luma(pixels(stone.resize((w, h), Image.Resampling.BICUBIC)))
    return np.clip(field - gaussian_filter(field, 22), -.08, .08)


def hall(source, mode):
    image = Image.open(source).convert('RGB')
    a = pixels(image)
    h, w = a.shape[:2]
    y, x = np.mgrid[:h, :w].astype(np.float32)
    x /= w
    y /= h
    lum = luma(a)
    contrast = (np.clip(lum - gaussian_filter(lum, 1.9), -.094, .094) * .36
                + np.clip(lum - gaussian_filter(lum, 9), -.075, .075) * .21)
    contrast *= smooth(lum, .025, .14) * (1 - smooth(lum, .53, .90))
    out = a + contrast[..., None]
    rng = np.random.default_rng(462)
    grain = gaussian_filter(rng.standard_normal(lum.shape, dtype=np.float32), .7)
    out += (grain * smooth(lum, .043, .19) * (1 - smooth(lum, .22, .50)) * .022)[..., None]
    if mode == 'base':
        centres, span, bottom = [(.43, .061), (.57, .061)], .58, .842
        cool = wash(x, y, .22, .34, .32, .58) + wash(x, y, .79, .43, .30, .57)
        candle = wash(x, y, .10, .65, .18, .18) + wash(x, y, .90, .65, .18, .18)
    elif mode == 'feature':
        centres, span, bottom = [(.39, .078), (.58, .078)], .70, .861
        cool = wash(x, y, .72, .29, .46, .63)
        candle = wash(x, y, .12, .53, .24, .25) + wash(x, y, .88, .53, .24, .25)
    else:
        centres, span, bottom = [(.40, .070), (.56, .070)], .61, .847
        cool = wash(x, y, .81, .54, .34, .62)
        candle = wash(x, y, .17, .33, .22, .26) + wash(x, y, .87, .33, .22, .26)

    stone = smooth(lum, .022, .095) * (1 - smooth(lum, .3, .62))
    out += (cool * stone * .034)[..., None] * [.37, .69, 1]
    out += (candle * stone * .056)[..., None] * [1, .53, .24]
    if mode == 'feature':
        wall = smooth(x, .27, .32) * (1 - smooth(x, .69, .75))
        wall *= smooth(y, .21, .33) * (1 - smooth(y, .81, .87))
        out += (masonry(w, h) * wall * stone * .69)[..., None] * [.73, .78, 1]
    relief = arch_relief(w, h, [(int(cx * w), int(rx * w)) for cx, rx in centres],
                         int(bottom * h), int(span * h))
    relief *= smooth(y, bottom - span - .02, bottom - span + .04) * (1 - smooth(y, bottom - .11, bottom))
    bevel = shift(relief, (1.4, 1.2), order=1) - shift(relief, (-1, -.8), order=1)
    falloff = wash(x, y, .56, .35, .82, .92)
    out += (bevel * stone * (.035 + .040 * falloff) - relief * stone * .017)[..., None] * [.72, .67, 1]
    # Windows and candles paint elongated pools on the floor, broken by tile seams.
    floor = smooth(y, bottom + .012, bottom + .085)
    pool = wash(x, y, .18, .94, .29, .12) + wash(x, y, .82, .94, .28, .12)
    out += (floor * pool * stone * smooth(lum, .048, .15) * .028)[..., None] * [.46, .63, 1]
    return byte_image(out)


def bake():
    OUTPUT.mkdir(exist_ok=True)
    for name, source in {
        'hall-base': 'fangIntro/castle_loading_far_v2.webp',
        'hall-feature': 'fangBackground/bg_feature_far_v1.png',
        'hall-hold': 'fangBackground/bg_holdandspin_far_v2.png',
    }.items():
        hall(SPRITES / source, name.split('-')[1]).save(OUTPUT / f'{name}.webp', quality=94, method=6)

    for name in ('h1', 'coffin_lid', 'coffin_body', 's'):
        symbol(SYMBOLS / f'{name}.png', 'gold' if name == 's' else 'coffin').save(OUTPUT / f'{name}.png')
    intro = SPRITES / 'fangIntro'
    for name, size in [('wing_left_v1', (128, 128)), ('moon_body_v1', (162, 190))]:
        symbol(intro / f'{name}.png', 'gold').resize(size, Image.Resampling.LANCZOS).save(OUTPUT / f'{name}.png')
    for prefix, material in [('goblet', 'glass'), ('bat', 'wing'), ('garlic', 'ivory'), ('wild', 'cloth')]:
        for source in sorted(ACTING.glob(f'{prefix}_*.png')):
            symbol(source, material).save(OUTPUT / source.name)
    parts = {
        'h2': ['goblet_body', 'goblet_liquid', 'goblet_umbrella', 'goblet_straw'],
        'h3': ['garlic_clove_l', 'garlic_clove_r', 'garlic_body', 'garlic_sprout'],
        'h4': ['bat_wing_l', 'bat_wing_r', 'bat_body'],
        'w': ['wild_body', 'wild_head'],
    }
    for name, layers in parts.items():
        image = Image.new('RGBA', (256, 256))
        for layer in layers:
            with Image.open(OUTPUT / f'{layer}.png') as part:
                image.alpha_composite(part)
        image.save(OUTPUT / f'{name}.png')
    for n in range(1, 6):
        name = f'l{n}'
        plate = symbol(SYMBOLS / f'{name}_plate_v2.webp', 'plate')
        letter = symbol(SYMBOLS / f'{name}_letter_v2.webp', 'letter')
        plate.save(OUTPUT / f'{name}_plate.png')
        letter.save(OUTPUT / f'{name}_letter.png')
        Image.alpha_composite(plate, letter).save(OUTPUT / f'{name}.png')


if __name__ == '__main__':
    bake()
