"""Prepare Loot Knight's native-grid artwork for the inherited Pixi asset keys."""

import json
import re
from pathlib import Path

from PIL import Image, ImageDraw, ImageOps


APP = Path(__file__).resolve().parents[1]
ART = APP / 'design/source/loot-knight'
APPROVED = ART / 'style-sample-01/A'
PRODUCTION = ART / 'production'
LEGACY = APP / 'static/assets/sprites/hairpinHeat'
OUTPUT = APP / 'static/assets/sprites/lootKnight'
PALETTE = (
    '151321', '1e2234',
    '2c3148', '3a425e', '535870', '747486', 'a0918a',
    '293c65', '405988', '637796', 'a3b7c9',
    '825331', 'b87b39', 'e6a64b', 'ffce73',
    '38203c', '562b60', '7e4488', 'a469a4',
    '681d36', '9c263d', 'd34242', 'ed713e',
    '304c49', '507471', '7da17f',
    'ad6552', 'd38c6c', 'f3b98b',
    'd4c4a9', 'e7d8bc', 'fff0d2',
)
INK, NIGHT, SLATE, STONE, EDGE, GRAY, SAND = range(7)
BRONZE, BRASS, GOLD, HONEY = range(11, 15)
PLUM, VIOLET, MAGIC, LILAC = range(15, 19)
RUBY_SHADOW, WINE, RED, FIRE = range(19, 23)
IVORY = 31
PX = Image.Resampling.NEAREST


def color(index):
    return '#' + PALETTE[index]


def blank(size):
    return Image.new('RGBA', size)


def source(path):
    with Image.open(path) as image:
        return image.convert('RGBA')


def quantize(image, size, *, dither=False):
    pixels = image.resize(size, Image.Resampling.BOX)
    palette = Image.new('P', (1, 1))
    colors = bytes.fromhex(''.join(PALETTE))
    palette.putpalette(colors + colors[:3] * (256 - len(PALETTE)))
    quantized = pixels.convert('RGB').quantize(
        palette=palette, dither=Image.Dither.FLOYDSTEINBERG if dither else Image.Dither.NONE,
    ).convert('RGBA')
    quantized.putalpha(pixels.getchannel('A').point(lambda alpha: 255 if alpha >= 128 else 0))
    return quantized


def ink_bounds(image):
    return image.getchannel('A').point(lambda alpha: 255 if alpha >= 128 else 0).getbbox()


def fit(image, canvas, box, *, bottom=None):
    cropped = image.crop(ink_bounds(image))
    factor = min(box[0] / cropped.width, box[1] / cropped.height)
    size = (max(1, round(cropped.width * factor)), max(1, round(cropped.height * factor)))
    scaled = quantize(cropped, size)
    result = blank(canvas)
    y = (canvas[1] - size[1]) // 2 if bottom is None else bottom - size[1]
    result.alpha_composite(scaled, ((canvas[0] - size[0]) // 2, y))
    return result


def emit(image, relative, size=None):
    target = OUTPUT / relative
    target.parent.mkdir(parents=True, exist_ok=True)
    if size:
        image = image.resize(size, PX)
    if target.suffix in ('.jpg', '.jpeg'):
        image.convert('RGB').save(target, quality=95, subsampling=0)
    elif target.suffix == '.webp':
        image.save(target, lossless=True)
    else:
        image.save(target, optimize=True)


GLYPHS = {
    'A': '01110/10001/10001/11111/10001/10001/10001',
    'B': '11110/10001/10001/11110/10001/10001/11110',
    'C': '01111/10000/10000/10000/10000/10000/01111',
    'D': '11110/10001/10001/10001/10001/10001/11110',
    'E': '11111/10000/10000/11110/10000/10000/11111',
    'G': '01110/10001/10000/10111/10001/10001/01110',
    'H': '10001/10001/10001/11111/10001/10001/10001',
    'I': '11111/00100/00100/00100/00100/00100/11111',
    'K': '10001/10010/10100/11000/10100/10010/10001',
    'L': '10000/10000/10000/10000/10000/10000/11111',
    'M': '10001/11011/10101/10101/10001/10001/10001',
    'N': '10001/11001/10101/10011/10001/10001/10001',
    'O': '01110/10001/10001/10001/10001/10001/01110',
    'P': '11110/10001/10001/11110/10000/10000/10000',
    'R': '11110/10001/10001/11110/10100/10010/10001',
    'S': '01111/10000/10000/01110/00001/00001/11110',
    'T': '11111/00100/00100/00100/00100/00100/00100',
    'U': '10001/10001/10001/10001/10001/10001/01110',
    'V': '10001/10001/10001/10001/10001/01010/00100',
    'W': '10001/10001/10001/10101/10101/11011/10001',
    'X': '10001/10001/01010/00100/01010/10001/10001',
    'Y': '10001/10001/01010/00100/00100/00100/00100',
}


def word(image, text, y, scale, *, shade=HONEY, outline=INK):
    width = (len(text) * 6 - 1) * scale
    x = (image.width - width) // 2
    draw = ImageDraw.Draw(image)
    for shadow, fill in ((1, outline), (0, shade)):
        for letter_index, character in enumerate(text):
            for row, line in enumerate(GLYPHS.get(character, '').split('/')):
                for column, filled in enumerate(line):
                    if filled == '1':
                        left = x + (letter_index * 6 + column) * scale
                        top = y + row * scale
                        draw.rectangle((left - shadow, top - shadow, left + scale - 1 + shadow, top + scale - 1 + shadow), fill=color(fill))


def gem(shape, colors):
    image = blank((42, 42))
    draw = ImageDraw.Draw(image)
    draw.polygon(shape, fill=color(colors[0]), outline=color(INK), width=2)
    draw.polygon([shape[0], shape[1], (23, 18), (8, 18)], fill=color(colors[2]))
    draw.polygon([(8, 18), (23, 18), shape[-2], (14, 27)], fill=color(colors[1]))
    draw.line((12, 11, 17, 11), fill=color(colors[3]), width=2)
    return image


def crossed_weapons():
    image = blank((42, 42))
    draw = ImageDraw.Draw(image)
    draw.line((11, 6, 32, 37), fill=color(INK), width=7)
    draw.line((11, 6, 32, 37), fill=color(BRASS), width=4)
    draw.ellipse((4, 2, 17, 16), fill=color(PLUM), outline=color(LILAC), width=2)
    draw.rectangle((7, 5, 10, 8), fill=color(IVORY))
    draw.polygon([(34, 3), (35, 11), (17, 32), (11, 27)], fill=color(10), outline=color(INK), width=2)
    draw.line((33, 6, 15, 28), fill=color(IVORY), width=2)
    draw.line((9, 25, 18, 33), fill=color(HONEY), width=4)
    draw.line((14, 31, 8, 38), fill=color(BRASS), width=4)
    return image


def symbols():
    sheet = source(PRODUCTION / 'symbol-sheet.png')
    w, h = sheet.width // 3, sheet.height // 2
    values = {
        name: fit(sheet.crop((column * w, row * h, (column + 1) * w, (row + 1) * h)), (42, 42), (38, 38))
        for name, (column, row) in zip(('H2', 'H3', 'H4', 'H5', 'S', 'KILL'), ((0, 0), (1, 0), (2, 0), (0, 1), (1, 1), (2, 1)))
    }
    values['H1'] = fit(source(APPROVED / 'h1-legendary-sword.png'), (42, 42), (38, 39))
    values['L1'] = fit(source(APPROVED / 'l1-ruby.png'), (42, 42), (38, 36))
    values['L2'] = gem([(13, 4), (28, 4), (37, 17), (29, 32), (21, 38), (8, 28), (5, 16)], (7, 8, 9, 10))
    values['L3'] = gem([(14, 5), (29, 5), (35, 13), (35, 29), (23, 37), (7, 29), (7, 13)], (23, 24, 25, 30))
    values['L4'] = gem([(10, 8), (32, 8), (38, 21), (31, 33), (21, 37), (10, 31), (4, 21)], (16, 17, 18, 31))
    values['VS'] = crossed_weapons()
    values['W'] = blank((42, 42))
    word(values['W'], 'WILD', 15, 1, shade=IVORY)
    for name, image in values.items():
        emit(image, f'symbols/{name}.png')
    # Staged holds are selected by the reel engine. Draw the moving light on the art grid.
    for name in ('H1', 'H2', 'H3', 'H4', 'H5', 'S', 'KILL', 'VS'):
        base = values[name]
        for index in range(2, 8):
            frame = base.copy()
            pixels = frame.load()
            for y in range(42):
                for x in range(42):
                    rgb = pixels[x, y]
                    if rgb[3] and sum(rgb[:3]) > 305 and 0 <= x + y // 2 - (index - 2) * 10 < 5:
                        pixels[x, y] = (*bytes.fromhex(PALETTE[HONEY if name in ('H1', 'H5', 'KILL') else IVORY]), 255)
            emit(frame, f'symbolFrames/{name}_f{index}.webp')
    return values


def plate(size, fill=SLATE, edge=EDGE, corner=3):
    w, h = size
    image = blank(size)
    draw = ImageDraw.Draw(image)
    draw.polygon([(corner, 0), (w-corner-1, 0), (w-1, corner), (w-1, h-corner-1), (w-corner-1, h-1), (corner, h-1), (0, h-corner-1), (0, corner)], fill=color(INK))
    draw.rectangle((3, 3, w-4, h-4), fill=color(fill))
    draw.line((corner+1, 2, w-corner-2, 2), fill=color(edge), width=2)
    draw.line((2, corner+1, 2, h-corner-2), fill=color(STONE), width=1)
    draw.line((4, h-4, w-5, h-4), fill=color(NIGHT), width=2)
    return image


def board():
    w, h = 350, 238
    frame = blank((w, h))
    draw = ImageDraw.Draw(frame)
    draw.rectangle((0, 0, w-1, h-1), fill=color(INK))
    draw.rectangle((3, 3, w-4, h-4), fill=color(STONE))
    draw.rectangle((6, 6, w-7, h-7), outline=color(EDGE), width=2)
    for x in range(37, w - 25, 27):
        draw.line((x, 4, x, 12), fill=color(SLATE), width=2)
        draw.line((x, h-12, x, h-4), fill=color(NIGHT), width=2)
    for y in range(32, h - 25, 22):
        draw.line((4, y, 12, y), fill=color(SLATE), width=2)
        draw.line((w-12, y, w-4, y), fill=color(NIGHT), width=2)
    corner = fit(source(APPROVED/'stone-frame-corner.png'), (39, 39), (39, 39))
    for image, destination in ((corner, (0, 0)), (ImageOps.mirror(corner), (w-39, 0)), (ImageOps.flip(corner), (0, h-39)), (corner.transpose(Image.Transpose.ROTATE_180), (w-39, h-39))):
        frame.alpha_composite(image, destination)
    draw.rectangle((15, 14, 334, 223), fill=(0, 0, 0, 0))
    emit(frame, 'hud/board_frame_1120x735.png', (1835, 1250))
    emit(Image.new('RGBA', (320, 210), color(NIGHT)), 'hud/board_panel.png')
    card = quantize(source(APPROVED/'dark-cell-card.png').crop(ink_bounds(source(APPROVED/'dark-cell-card.png'))), (64, 42))
    tile_source = source(APPROVED/'wild-floor-tile.png')
    wild = quantize(tile_source.crop(ink_bounds(tile_source)), (64, 42))
    for directory in ('cards', 'cards_dark'):
        for name in ('H1', 'H2', 'H3', 'H4', 'H5', 'L', 'SP', 'W'):
            emit(wild if name == 'W' else card, f'{directory}/card_{name}.png')
    emit(wild, 'fx/road_tile.png')


def figure_frame(frame, index, kind):
    """Shift only the moving grid rows. The boots keep their authored ground line."""
    if index == 0:
        return frame.copy()
    result = blank(frame.size)
    beat = (0, -1, -2, -2, -1, 0, 1, 1)[index % 8]
    if kind == 'lose':
        beat = (0, 2, 4, 3, 1)[min(index, 4)]
    for y in range(frame.height):
        weight = max(0, min(1, (138 - y) / 95))
        step = round(beat * weight)
        result.alpha_composite(frame.crop((0, y, frame.width, y+1)), (step, y))
    if kind in ('launch', 'drive') and index % 4 != 0:
        draw = ImageDraw.Draw(result)
        offset = (index * 2) % 9
        draw.line((16 + offset, 129, 8 + offset, 144), fill=color(10), width=2)
        draw.line((11 + offset, 138, 8 + offset, 144), fill=color(IVORY), width=1)
    return result


def atlas(relative, sprite, kind, *, figure=True):
    original = json.loads((LEGACY / relative).read_text(encoding='utf-8'))
    size = original['meta']['size']
    image = blank((size['w'], size['h']))
    for index, item in enumerate(original['frames'].values()):
        rect = item['frame']
        w, h = rect['w'], rect['h']
        artwork = figure_frame(sprite, index, kind) if figure else sprite
        bbox = ink_bounds(artwork)
        factor = min(w * 0.95 / (bbox[2]-bbox[0]), h * 0.96 / (bbox[3]-bbox[1]))
        upscale = artwork.crop(bbox).resize((round((bbox[2]-bbox[0])*factor), round((bbox[3]-bbox[1])*factor)), PX)
        layer = blank((w, h))
        layer.alpha_composite(upscale, ((w-upscale.width)//2, h-upscale.height-1))
        image.alpha_composite(layer, (rect['x'], rect['y']))
    emit(image, str(Path(relative).with_name(original['meta']['image'])))
    (OUTPUT / relative).write_text(json.dumps(original, separators=(',', ':')), encoding='utf-8')


# ── Character moves (12-05) ─────────────────────────────────────────────────────────────────────
# Stand-ins until the drawn cels of LOOTKNIGHT_動畫需求單 §3 arrive, built only with pixel-art moves:
# whole rows removed (squash) or doubled (stretch), the upper body lifted whole pixels (breath), the
# figure lifted off the ground (hop), the upper body stepped over whole pixels (lean). Never a
# fractional scale: every sheet of one figure is the 112×160 grid at ONE integer factor, every frame
# the same canvas with the feet on the same row, so nothing grows, shrinks or slides between frames.
# The play tables live in game/castBigTimeline.ts (CAST_BIG, CAST_IDLE, CAST_REACT) and carTimeline.ts.

def figure_rows(sprite):
    top, bottom = ink_bounds(sprite)[1], ink_bounds(sprite)[3]
    tall = bottom - top
    return {
        'top': top, 'bottom': bottom,
        'neck': top + round(tall * 0.33), 'belt': top + round(tall * 0.58),
        'knee': (top + round(tall * 0.70), top + round(tall * 0.90)),
    }


def lift_above(image, row, n):
    """Rows above `row` go up n pixels; the row under the gap is repeated (an inhale)."""
    if n <= 0:
        return image.copy()
    result = image.copy()
    result.paste(blank((image.width, row)), (0, 0))
    result.alpha_composite(image.crop((0, 0, image.width, row)), (0, -n))
    for y in range(row - n, row):
        result.paste(image.crop((0, row - 1, image.width, row)), (0, y))
    return result


def squash(image, rows, band):
    """rows > 0 removes that many rows spread over `band` (a crouch); rows < 0 doubles them (a stretch).
    The feet stay; everything above the band moves by whole pixels."""
    if rows == 0:
        return image.copy()
    lo, hi = band
    count = abs(rows)
    picks = {lo + round((i + 0.5) * (hi - lo) / count) for i in range(count)}
    lines = []
    for y in range(image.height):
        line = image.crop((0, y, image.width, y + 1))
        if rows > 0 and y in picks:
            continue
        lines.append(line)
        if rows < 0 and y in picks:
            lines.append(line)
    result = blank(image.size)
    y = image.height - len(lines)
    for line in lines:
        if y >= 0:
            result.paste(line, (0, y))
        y += 1
    return result


def lean(image, px, rows):
    """Upper body stepped toward x by whole pixels: 0 at the knee, `px` at the top of the head."""
    if px == 0:
        return image.copy()
    knee, top = rows['knee'][0], rows['top']
    result = blank(image.size)
    for y in range(image.height):
        step = 0 if y >= knee else round(px * (knee - y) / max(1, knee - top))
        line = image.crop((0, y, image.width, y + 1))
        result.paste(line, (step, y), line)
    return result


def pose(sprite, rows, *, crouch=0, breath=0, head=0, lean_px=0):
    image = squash(sprite, crouch, rows['knee'])
    shift = max(0, crouch)
    if breath:
        image = lift_above(image, rows['belt'] + shift, breath)
    if head:
        image = lift_above(image, rows['neck'] + shift - breath, head)
    return lean(image, lean_px, rows) if lean_px else image


# (crouch rows, lift off the ground in art px, lean px) per drawing
MOVES = {
    # 4 drawings: rest, inhale (chest up 1), inhale + head up 1, rest with the head down 1 (exhale end)
    'idle': [dict(), dict(breath=1), dict(breath=1, head=1), dict()],
    # the knight's cheer: dip, spring up, hang, land, settle, a small second hop (identity order, 16)
    'win_big_driver': [
        (0, 0, 0), (2, 0, 0), (4, 0, 0), (-2, 3, 0), (-1, 8, 0), (0, 11, 0), (0, 12, 0), (0, 11, 0),
        (-1, 7, 0), (-1, 2, 0), (4, 0, 0), (2, 0, 0), (0, 0, 0), (1, 0, 0), (-1, 4, 0), (0, 0, 0),
    ],
    # the boss's stomp: rises on his toes, slams down twice, a bounce (18; 12..16 never rise: the low version)
    'win_big_rival': [
        (0, 0, 0), (1, 0, 0), (3, 0, 0), (-3, 2, 0), (-2, 6, 0), (-2, 8, 0), (0, 0, 0), (5, 0, 0),
        (3, 0, 0), (-2, 5, 0), (0, 0, 0), (5, 0, 0), (2, 0, 0), (4, 0, 0), (6, 0, 0), (3, 0, 0),
        (1, 0, 0), (0, 0, 0),
    ],
    # a start, then slumping down (5)
    'lose': [(0, 0, 0), (-2, 2, 0), (3, 0, 0), (6, 0, 1), (8, 0, 2)],
    # the dash knight: crouch, coil, lunge forward (8; carTimeline plays [0,1,2,3,2,3,4,5,6])
    'launch': [(0, 0, 0), (2, 0, 0), (4, 0, -1), (5, 0, -1), (-1, 2, 2), (-2, 3, 3), (-1, 1, 3), (0, 0, 2)],
    # running loop, leaned in (4)
    'drive': [(1, 0, 2), (-1, 2, 3), (1, 0, 2), (-1, 3, 3)],
}


def posed_frames(sprite, rows, kind):
    frames = []
    for crouch, hop, tilt in MOVES[kind]:
        frames.append((pose(sprite, rows, crouch=crouch, lean_px=tilt), hop))
    return frames


def uniform_sheet(relative, frames, factor, canvas, *, streaks=False):
    """Every drawing at `factor` on one canvas size, bottom-centred on the same row; pixi JSON with one
    anchor for all (the feet). `hop` lifts a drawing off that row by whole art pixels."""
    w, h = canvas
    per_row = max(1, 2048 // (w + 2))
    rows_n = -(-len(frames) // per_row)
    sheet = blank((min(len(frames), per_row) * (w + 2), rows_n * (h + 2)))
    stem = Path(relative).stem
    entries = {}
    foot = h - 3
    for index, (art, hop) in enumerate(frames):
        if streaks and index % 2:
            art = art.copy()
            draw = ImageDraw.Draw(art)
            offset = (index * 3) % 7
            draw.line((14 + offset, 128, 6 + offset, 146), fill=color(10), width=1)
            draw.line((22 + offset, 136, 16 + offset, 148), fill=color(IVORY), width=1)
        big = art.resize((art.width * factor, art.height * factor), PX)
        layer = blank((w, h))
        # the 112×160 grid's foot row (152) lands on `foot`
        layer.alpha_composite(big, ((w - big.width) // 2, foot - 152 * factor - hop * factor))
        x, y = index % per_row * (w + 2), index // per_row * (h + 2)
        sheet.alpha_composite(layer, (x, y))
        entries[f'{stem}_{index:02d}'] = {
            'frame': {'x': x, 'y': y, 'w': w, 'h': h}, 'rotated': False, 'trimmed': False,
            'spriteSourceSize': {'x': 0, 'y': 0, 'w': w, 'h': h}, 'sourceSize': {'w': w, 'h': h},
            'anchor': {'x': 0.5, 'y': round(foot / h, 5)},
        }
    emit(sheet, str(Path(relative).with_suffix('.webp')))
    (OUTPUT / relative).write_text(json.dumps({
        'frames': entries, 'animations': {stem: list(entries)},
        'meta': {'image': Path(relative).with_suffix('.webp').name, 'size': {'w': sheet.width, 'h': sheet.height}, 'scale': '1',
                 'artFactor': factor},
    }, separators=(',', ':')), encoding='utf-8')


def figures():
    for name, stem, file in (('driver', 'car', APPROVED/'knight-full-body.png'), ('rival', 'rival', PRODUCTION/'boss.png')):
        sprite = fit(source(file), (112, 160), (104, 145), bottom=152)
        rows = figure_rows(sprite)
        if (APP / 'design/cels/build_cast_cels.py').exists():
            # 12-05: the drawn cels own people/, castbig/ and car/car_* (design/cels/build_cast_cels.py);
            # (the knight's reel icon too); the rival's reel icon is only for the dev ?duel=cars race
            if name == 'rival':
                emit(fit(sprite, (56, 56), (42, 54), bottom=55), f'car/{stem}_rest.png')
            continue
        emit(sprite, f'people/{name}.png')
        # idle: 4 drawings on the native grid (PixelFigure's CAST_IDLE plays them on holds)
        idle = [(pose(sprite, rows, **move), 0) for move in MOVES['idle']]
        frames = {}
        image = blank((448, 160))
        for index, (art, _) in enumerate(idle):
            frame = {'x': index * 112, 'y': 0, 'w': 112, 'h': 160}
            frames[f'{name}_idle_{index}'] = {
                'frame': frame, 'rotated': False, 'trimmed': False,
                'spriteSourceSize': {'x': 0, 'y': 0, 'w': 112, 'h': 160},
                'sourceSize': {'w': 112, 'h': 160}, 'anchor': {'x': 0.5, 'y': 0.95},
            }
            image.alpha_composite(art, (index * 112, 0))
        emit(image, f'people/{name}_idle.webp')
        (OUTPUT/f'people/{name}_idle.json').write_text(json.dumps({
            'frames': frames, 'animations': {'idle': list(frames)},
            'meta': {'image': f'{name}_idle.webp', 'size': {'w': 448, 'h': 160}, 'scale': '1'},
        }), encoding='utf-8')
        emit(fit(sprite, (56, 56), (42, 54), bottom=55), f'car/{stem}_rest.png')
        # the dash knight on the reel: ×2 on a 320×308 canvas (carTimeline restHeight 308)
        for kind in ('launch', 'drive'):
            uniform_sheet(f'car/{stem}_{kind}.json', posed_frames(sprite, rows, kind), 2, (320, 308), streaks=kind == 'drive')
        # the side figure's big reaction and the duel loser: ×3 on 336 × the Hairpin frame-0 height
        tall = 678 if name == 'driver' else 658
        uniform_sheet(f'castbig/{name}_win_big.json', posed_frames(sprite, rows, f'win_big_{name}'), 3, (336, tall))
        uniform_sheet(f'castbig/{name}_lose.json', posed_frames(sprite, rows, 'lose'), 3, (336, tall))


def stone_plate(size, fill, rim, *, light=None, dark=NIGHT, rivets=True, inset=None):
    """A chamfered pixel plate: ink outline, a one-pixel metal rim, a bevelled field and corner rivets.

    The corners step twice (2 px, then 1 px) so the silhouette reads as cut stone at any scale;
    every detail stays inside a 6-pixel corner so nine-slicing never stretches a rivet."""
    w, h = size
    light = STONE if light is None else light
    image = blank(size)
    draw = ImageDraw.Draw(image)

    def stepped(box, colour):
        x0, y0, x1, y1 = box
        draw.rectangle((x0 + 2, y0, x1 - 2, y1), fill=color(colour))
        draw.rectangle((x0, y0 + 2, x1, y1 - 2), fill=color(colour))
        draw.rectangle((x0 + 1, y0 + 1, x1 - 1, y1 - 1), fill=color(colour))

    stepped((0, 0, w - 1, h - 1), INK)
    stepped((1, 1, w - 2, h - 2), rim)
    stepped((2, 2, w - 3, h - 3), INK)
    stepped((3, 3, w - 4, h - 4), fill)
    # bevel: a lit top edge and left edge, a shaded bottom and right
    draw.line((5, 3, w - 6, 3), fill=color(light))
    draw.line((3, 5, 3, h - 6), fill=color(light))
    draw.line((5, h - 4, w - 6, h - 4), fill=color(dark))
    draw.line((w - 4, 5, w - 4, h - 6), fill=color(dark))
    if inset:
        draw.rectangle((7, 7, w - 8, h - 8), outline=color(inset))
    if rivets and w >= 18 and h >= 14:
        for x, y in ((5, 5), (w - 7, 5), (5, h - 7), (w - 7, h - 7)):
            draw.rectangle((x, y, x + 1, y + 1), fill=color(rim))
            draw.point((x, y), fill=color(HONEY if rim in (BRASS, GOLD, HONEY) else IVORY))
    return image


def roundel(diameter, fill, rim, light, dark):
    """A pixel disc: ink ring, metal rim, field with a top-left highlight crescent and a lower shade."""
    image = blank((diameter, diameter))
    pixels = image.load()
    c = (diameter - 1) / 2
    r = diameter / 2
    for y in range(diameter):
        for x in range(diameter):
            d = ((x - c) ** 2 + (y - c) ** 2) ** 0.5
            if d > r - 0.35:
                continue
            if d > r - 1.6:
                tone = INK
            elif d > r - 4.2:
                tone = rim if (x - c) + (y - c) < r * 0.55 else BRONZE if rim in (BRASS, GOLD, HONEY) else NIGHT
            elif d > r - 5.4:
                tone = INK
            else:
                u, v = (x - c) / r, (y - c) / r
                tone = fill
                # a thin lit crescent hugging the upper-left rim and a shaded one on the lower right
                if d > r - 10 and u + v < -0.45:
                    tone = light
                elif d > r - 10 and u + v > 0.45:
                    tone = dark
            pixels[x, y] = (*bytes.fromhex(PALETTE[tone]), 255)
    return image


def ui_plates():
    """Every HUD plate and the DOM menus' pixel frames, drawn on the art grid (1 pixel = 4 output px)."""
    grid = 4
    stone = {
        'bar_plate': (SLATE, BRASS, {}), 'tag_plate': (NIGHT, BRASS, {}), 'panel': (SLATE, BRASS, {'inset': NIGHT}),
        'win_title_plate': (SLATE, GOLD, {}), 'fs_counter': (SLATE, BRASS, {}), 'scroll_panel': (SLATE, BRASS, {'inset': NIGHT}),
        'meter_holder': (NIGHT, EDGE, {'light': SLATE}), 'amount_plate': (NIGHT, EDGE, {'light': SLATE}),
        'unlock_panel': (PLUM, GOLD, {'light': VIOLET, 'dark': INK}), 'fs_pit_board': (SLATE, BRASS, {'inset': NIGHT}),
        'fs_winner_wreath': (NIGHT, GOLD, {'light': SLATE}),
        'multiplier_plate_0': (23, 25, {'light': 24, 'dark': INK, 'rivets': False}),
        'multiplier_plate_1': (7, 10, {'light': 8, 'dark': INK, 'rivets': False}),
        'multiplier_plate_2': (WINE, GOLD, {'light': RED, 'dark': RUBY_SHADOW, 'rivets': False}),
        # the v3 bar's yellow buy tile: a stamped gold block (the chest glyph is drawn over it in code)
        'buy_plate': (GOLD, BRASS, {'light': HONEY, 'dark': BRASS}),
        'buy_plate_lit': (HONEY, IVORY, {'light': IVORY, 'dark': GOLD}),
    }
    for name, (fill, rim, extra) in stone.items():
        size = source(LEGACY/f'hud/{name}.png').size
        if name == 'buy_plate_lit':
            size = source(LEGACY/'hud/buy_plate.png').size
        image = stone_plate((max(20, round(size[0]/grid)), max(16, round(size[1]/grid))), fill, rim, **extra)
        emit(image, f'hud/{name}.png', size)
    # Spin is the ruby roundel; the small discs are worn sandstone with an iron rim (their icons are ink)
    for name, args in (
        ('spin_plate', (WINE, BRASS, RED, RUBY_SHADOW)), ('spin_plate_lit', (RED, HONEY, FIRE, WINE)),
        ('button_disc', (29, EDGE, 30, SAND)), ('button_disc_lit', (HONEY, IVORY, 31, GOLD)),
    ):
        size = source(LEGACY/f'hud/{name}.png').size
        image = roundel(round(min(size)/grid), *args)
        emit(image, f'hud/{name}.png', size)
    # DOM frames for CSS border-image (24 px native, corners 8): the menu panel, a card, the gold button
    for name, (fill, rim, extra) in {
        'frame_panel': (SLATE, BRASS, {}), 'frame_card': (NIGHT, EDGE, {'light': SLATE}),
        'frame_card_top': (NIGHT, GOLD, {'light': SLATE}), 'frame_card_lit': (SLATE, HONEY, {}),
        'btn_gold': (GOLD, BRASS, {'light': HONEY, 'dark': BRASS, 'rivets': False}),
        'btn_gold_lit': (HONEY, IVORY, {'light': IVORY, 'dark': GOLD, 'rivets': False}),
        'btn_stone': (STONE, EDGE, {'light': EDGE, 'dark': SLATE, 'rivets': False}),
        'btn_stone_lit': (EDGE, HONEY, {'light': GRAY, 'dark': STONE, 'rivets': False}),
    }.items():
        emit(stone_plate((24, 24), fill, rim, **extra), f'ui/{name}.png', (24 * grid, 24 * grid))


def wordmark():
    # 152 px wide: KNIGHT is 35 cells, so 4 px cells (140) — at 5 it ran 175 px and lost its K and T
    logo = blank((152, 98))
    word(logo, 'LOOT', 10, 6)
    word(logo, 'KNIGHT', 60, 4)
    emit(logo, 'hud/logo.png')


def hud(values):
    ui_plates()
    for filename, text in (('big','LEVEL UP'), ('super','BOSS CLEAR'), ('mega','LEGENDARY'), ('max','MAX')):
        image = blank((150, 64))
        word(image, text, 22, 2)
        emit(image, f'hud/title_{filename}.png')
    wordmark()
    for variant in ('lit', 'unlit'):
        key = blank((18, 24))
        draw = ImageDraw.Draw(key)
        tint = HONEY if variant == 'lit' else GRAY
        draw.ellipse((3, 1, 12, 11), outline=color(tint), width=3)
        draw.rectangle((7, 10, 9, 22), fill=color(tint))
        draw.rectangle((8, 17, 13, 19), fill=color(tint))
        draw.rectangle((8, 21, 12, 22), fill=color(tint))
        emit(key, f'hud/meter_pip_{variant}.png')
    for name, icon in (('buy_icon_fg', 'S'), ('buy_icon_sfg', 'KILL'), ('icon_car', 'H1')):
        emit(values[icon], f'hud/{name}.png')
    emit(values['W'], 'hud/wild_wordmark.png')


def flame(index):
    image = blank((48, 48))
    draw = ImageDraw.Draw(image)
    bend = index % 4 - 2
    draw.polygon([(17, 39), (15, 33), (19, 25), (22+bend, 16), (25, 26), (29+bend, 23), (32, 31), (31, 39), (27, 43), (21, 43)], fill=color(FIRE), outline=color(WINE))
    draw.polygon([(20, 38), (24, 29), (27+bend, 34), (28, 40), (24, 42)], fill=color(HONEY))
    draw.point((23, 37), fill=color(IVORY))
    return image


def effects(loot):
    for index in range(2, 8):
        emit(flame(index), f'symbolFrames/wild_pennant_{index}.webp')
    for index in range(8):
        emit(flame(index), f'fx/burnout_{index}.png')
    for index in range(12):
        smoke = blank((40, 40))
        draw = ImageDraw.Draw(smoke)
        radius = 4 + index // 2
        draw.polygon([(20-radius, 25), (25-radius, 15), (21, 12-index//2), (21+radius, 16), (24+radius, 22), (24, 28), (19, 25)], fill=color(STONE if index > 7 else GRAY))
        draw.line((25-radius, 15, 21, 12-index//2, 21+radius, 16), fill=color(EDGE), width=2)
        emit(smoke, f'fx/smoke_{index:02d}.png')
    for name, count in (('spark', 6), ('streak', 6), ('skid', 4), ('star', 4), ('confetti', 3), ('streamer', 2), ('coin', 8)):
        for index in range(count):
            image = blank((32, 16))
            draw = ImageDraw.Draw(image)
            if name == 'coin':
                width = 2 + abs(4-index)
                draw.ellipse((16-width, 2, 16+width, 13), fill=color(GOLD), outline=color(BRONZE))
                draw.line((15, 5, 15, 10), fill=color(HONEY))
            else:
                draw.polygon([(2+index, 8), (27-index, 5), (22-index, 8), (30-index, 9), (9+index, 11)], fill=color(GOLD if index < 3 else 10))
                draw.line((12, 8, 24-index, 7), fill=color(IVORY))
            emit(image, f'fx/{name}_{index}.png')
    for name, size in (('line', (64, 210)), ('banner', (64, 30)), ('grid_slot', (64, 42))):
        image = plate(size, PLUM, BRONZE)
        chest = ImageOps.contain(loot, (min(42, size[0]-6), min(42, size[1]-5)), PX)
        image.alpha_composite(chest, ((size[0]-chest.width)//2, (size[1]-chest.height)//2))
        emit(image, f'finish/{name}.png')
    atlas('flag/flag_wave.json', loot, '', figure=False)


def scenes():
    names = (('mg', APPROVED/'main-dungeon-wall.png'), ('fg', PRODUCTION/'deep-dungeon.png'), ('sfg', PRODUCTION/'boss-lair.png'))
    for scene, file in names:
        image = source(file)
        # A portrait cover crop anchors toward the torch or lava light.
        for suffix, size, centre in (('', (512, 288), (0.5, 0.5)), ('_portrait', (240, 427), (0.19 if scene != 'sfg' else 0.50, 0.52))):
            crop = ImageOps.fit(image, size, Image.Resampling.BOX, centering=centre)
            emit(quantize(crop, size, dither=True), f'scene/{scene}/base{suffix}.png')
    for title, scene in (('big','mg'), ('super','fg'), ('mega','sfg')):
        emit(source(OUTPUT/f'scene/{scene}/base.png'), f'hud/win_{title}_bg.png')


def main():
    import sys
    if '--moves' in sys.argv:
        figures()
        print('Generated Loot Knight character moves')
        return
    if '--ui' in sys.argv:
        ui_plates()
        wordmark()
        print('Generated Loot Knight UI plates and frames')
        return
    art = symbols()
    board()
    figures()
    hud(art)
    effects(art['KILL'])
    scenes()
    (APP/'design/palette_master.json').write_text(json.dumps({'artPixelsPerCell': [64, 42], 'colors': ['#'+value for value in PALETTE]}, indent=2)+'\n', encoding='utf-8')
    print(f'Generated {sum(path.is_file() for path in OUTPUT.rglob("*"))} Loot Knight textures and sheets')


if __name__ == '__main__':
    main()
