from pathlib import Path
import sys

from PIL import Image, ImageFilter, ImageOps


ART = Path(__file__).resolve().parents[1] / 'static/assets/game-art'
SYMBOLS = ('crystal', 'coil', 'shell', 'capsule', 'coral', 'energy', 'beacon', 'wild')
SUFFIX = '-v2' if '--v2' in sys.argv else ''


for symbol in SYMBOLS:
    source = ART / f'symbol-{symbol}{SUFFIX}.webp'
    with Image.open(source) as image:
        sprite = ImageOps.contain(image.convert('RGBA'), (224, 224), Image.Resampling.LANCZOS)
    sprite = sprite.convert('RGBa').filter(ImageFilter.GaussianBlur(7)).convert('RGBA')
    sprite.save(ART / f'reel-trail-{symbol}{SUFFIX}.webp', quality=82, method=6)
