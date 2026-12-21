"""Pack short Pixelfx excerpts for the space between a winning card and its art.

Render the four source IDs with tools/render.mjs --sheet --no-actor, then pass
the render directory to this script.
"""
import json
import sys
from pathlib import Path

from PIL import Image, ImageChops, ImageDraw, ImageFilter, ImageOps

APP = Path(__file__).resolve().parents[1]
OUT = APP / 'static/assets/sprites/lootKnight/fx/win-underlay'
SOURCE = Path(sys.argv[1])
# Source, selected frames, and the ground-relative rectangle to keep.
CUTS = {
    'stone': ('impacts/heavy-landing', (3, 5, 7, 9, 11, 13, 15), (-84, -30, 84, 15)),
    'gem': ('impacts/hit-spark', (1, 2, 3, 4, 5, 6, 8), (-4, -29, 49, 3)),
    'rune': ('arcane/rune-circle', (2, 6, 10, 14, 18, 22, 26), (-57, -15, 57, 22)),
    'coin': ('spawn/coin-drop', (18, 20, 22, 24, 26, 29, 32), (-66, -42, 66, 6)),
}
SIZE = (64, 24)


def drawing(image, effect, index):
    if effect == 'gem':
        # Use two mirrored fans of shards. Runtime tint chooses the gem colour.
        image.thumbnail((25, 19), Image.Resampling.NEAREST)
        gray = ImageOps.grayscale(image).point(lambda v: max(110, v))
        alpha = image.getchannel('A').point(lambda v: v if v >= 96 else 0)
        white = Image.merge('RGBA', (gray, gray, gray, alpha))
        result = Image.new('RGBA', SIZE)
        result.paste(white, (32 + index, 5))
        result.paste(ImageOps.mirror(white), (32 - index - white.width, 5))
        # Give the landing chips a tinted edge around their original bright cores.
        spread = result.getchannel('A').filter(ImageFilter.MaxFilter(3))
        edge = Image.new('RGBA', SIZE, (158, 158, 158, 0))
        edge.putalpha(spread.point(lambda a: round(a * (0.9 if index < 5 else 0.62))))
        return Image.alpha_composite(edge, result)
    if effect == 'coin':
        # Keep the coins clear of the source effect's grey poof.
        image.putalpha(ImageChops.multiply(
            image.getchannel('A'),
            Image.frombytes('L', image.size, bytes(
                255 if r >= b + 24 and r >= 130 else 0 for r, _, b in image.convert('RGB').getdata()
            )),
        ))
    return image.resize(SIZE, Image.Resampling.NEAREST)


def gem_rise(index):
    """A low sweep opens from the centre as the gem lifts off the card."""
    frame = Image.new('RGBA', SIZE)
    draw = ImageDraw.Draw(frame)
    reach = (12, 19, 26, 28, 29)[index]
    shade = (145, 230, 255, 178, 115)[index]
    color = (shade, shade, shade, 255)
    for side in (-1, 1):
        inner = (2, 4, 7, 10, 16)[index]
        draw.line((32 + side * inner, 15, 32 + side * (reach - 4), 15,
                   32 + side * reach, 12), fill=color, width=2 if index < 4 else 1)
        draw.rectangle((32 + side * (reach - 6) - 1, 11,
                        32 + side * (reach - 6) + 1, 12), fill=color)
    return frame


def put_frame(sheet, frames, name, row, column, frame):
    assert frame.getbbox(), (name, column)
    x, y = column * SIZE[0], row * SIZE[1]
    sheet.paste(frame, (x, y))
    frames[f'lkPaid{name}{column}'] = {
        'frame': {'x': x, 'y': y, 'w': SIZE[0], 'h': SIZE[1]},
        'rotated': False, 'trimmed': False,
    }



def main():
    sheet = Image.new('RGBA', (SIZE[0] * 7, SIZE[1] * (len(CUTS) + 1)))
    frames = {}
    for row, (name, (source, indices, ground_box)) in enumerate(CUTS.items()):
        stem = SOURCE / source / source.split('/')[-1]
        manifest = json.loads(stem.with_suffix('.json').read_text(encoding='utf-8'))
        art = Image.open(stem.with_suffix('.png')).convert('RGBA')
        px, py = manifest['meta']['pixelfx']['pivot']
        for column, index in enumerate(indices):
            f = manifest['frames'][index]['frame']
            cell = art.crop((f['x'], f['y'], f['x'] + f['w'], f['y'] + f['h']))
            x0, y0, x1, y1 = ground_box
            frame = drawing(cell.crop((px + x0, py + y0, px + x1, py + y1)), name, column)
            put_frame(sheet, frames, name, row, column, frame)
    for column in range(5):
        put_frame(sheet, frames, 'gemRise', len(CUTS), column, gem_rise(column))
    OUT.mkdir(parents=True, exist_ok=True)
    sheet.save(OUT / 'paid.webp', lossless=True, exact=True)
    info = {'image': 'paid.webp', 'size': {'w': sheet.width, 'h': sheet.height},
            'scale': '1', 'source': 'Pixelfx (MIT), cropped and timed for Loot Knight'}
    (OUT / 'paid.json').write_text(json.dumps({'frames': frames, 'meta': info}, separators=(',', ':')), encoding='utf-8')


if __name__ == '__main__':
    main()
