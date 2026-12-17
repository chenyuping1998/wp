"""Make tinted beam, refraction and pressure textures from CC0 Effekseer samples."""
from pathlib import Path

from PIL import Image, ImageChops, ImageFilter, ImageOps

APP = Path(__file__).resolve().parents[1]
SAMPLE = APP.parents[1] / 'library/Effekseer/Release/Sample/01_AndrewFM01/Texture'
OUTPUT = APP / 'src/game'
PALETTE = (
    ((26, 185, 161), (218, 255, 235)),
    ((44, 136, 219), (217, 246, 255)),
    ((214, 104, 25), (255, 243, 191)),
)


def emission_map(source):
    red, green, blue, alpha = source.split()
    return ImageChops.multiply(ImageChops.lighter(red, ImageChops.lighter(green, blue)), alpha)


def make_strip():
    source = Image.open(SAMPLE / 'LaserMain02.png').convert('RGBA')
    source = source.transpose(Image.Transpose.ROTATE_90).resize((256, 48), Image.Resampling.LANCZOS)
    emission = emission_map(source)
    mask = emission.point(lambda value: round(max(0, (value - 18) / 237) ** .92 * 255))
    atlas = Image.new('RGBA', (source.width, source.height * 3))
    for index, (edge, core) in enumerate(PALETTE):
        strip = ImageOps.colorize(emission, edge, core).convert('RGBA')
        strip.putalpha(mask)
        atlas.paste(strip, (0, index * source.height))
    atlas.save(OUTPUT / 'fx-effekseer-beam.webp', 'WEBP', lossless=True, exact=True)


def make_accents():
    tile = 112
    atlas = Image.new('RGBA', (tile * len(PALETTE), tile * 2))
    for row, (filename, blur) in enumerate((('aurora01.png', 1.0), ('Shock_wave004.png', .85))):
        with Image.open(SAMPLE / filename) as original:
            source = original.convert('RGBA').resize((tile, tile), Image.Resampling.LANCZOS)
        emission = emission_map(source).filter(ImageFilter.GaussianBlur(blur))
        mask = emission.point(lambda value: round(max(0, (value - 15) / 240) ** 1.08 * 255))
        for index, (edge, core) in enumerate(PALETTE):
            accent = ImageOps.colorize(emission, edge, core).convert('RGBA')
            accent.putalpha(mask)
            atlas.paste(accent, (index * tile, row * tile))
    atlas.save(OUTPUT / 'fx-effekseer-accents.webp', 'WEBP', quality=86, method=6, exact=True)


if __name__ == '__main__':
    make_strip()
    make_accents()
