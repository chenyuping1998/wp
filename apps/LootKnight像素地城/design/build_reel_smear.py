"""What a spinning reel looks like, drawn on the dot grid (12-26, Stake: "low quality asset").

A moving reel used to go through a smooth blur filter: soft ghosts between crisp dots, the one thing on the board that was
not pixel art, and a full-size texture per reel on phones. Now every symbol has two drawings of itself in motion, pulled out
along the way it falls, in the game's own colours, frayed into strokes at both ends; the cells behind run together into one
dark shaft; what is left of a cell's cloth is drawn with its symbol. Under a teased reel a fire is lit, higher once the free
games are won and the reel spins for more (src/game/teaseFire.ts).

    python design/build_reel_smear.py [preview.png]

  static/.../fx/reel/reel_run.webp + .json   run1_<code> (setting off, coming in), run2_<code> (full speed), 64 x 98 dots;
                                             shaft, fire1_{0,1,2}, fire2_{0,1,2}, 64 x 210 (ReelMotion.svelte, SymbolArt.svelte)
"""

import json
import sys
from pathlib import Path

import numpy as np
from PIL import Image

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from pixel_kit import INK_OF, colour, image, lay, page, replaced  # noqa: E402

ART = HERE.parent / 'static/assets/sprites/lootKnight'
CODES = ('H1', 'H2', 'H3', 'H4', 'H5', 'L1', 'L2', 'L3', 'L4', 'S', 'KILL', 'VS', 'W', 'CAR')
CELL_W, CELL_H, PAST = 64, 42, 28
W, H = CELL_W, CELL_H + 2 * PAST
#: how far a symbol falls while the shutter is open, dots
REACH = {1: 7, 2: 23}
PALETTE = json.loads((HERE / 'palette_master.json').read_text(encoding='utf-8'))
TONES = np.array([[int(c.lstrip('#')[i:i + 2], 16) for i in (0, 2, 4)] for c in (*PALETTE['colors'], *PALETTE['gems'])], float)


def lab(rgb):
    v = np.asarray(rgb, float) / 255
    v = np.where(v > 0.04045, ((v + 0.055) / 1.055) ** 2.4, v / 12.92)
    lms = np.cbrt(v @ np.array([[0.4122, 0.2119, 0.0883], [0.5363, 0.6807, 0.2817], [0.0514, 0.1074, 0.6300]]))
    return lms @ np.array([[0.2105, 1.9780, 0.0259], [0.7936, -2.4286, 0.7828], [-0.0041, 0.4506, -0.8087]])


TONES_LAB = lab(TONES)


def nearest(rgb):
    d = ((lab(rgb)[..., None, :] - TONES_LAB) ** 2).sum(-1)
    return TONES[d.argmin(-1)]


def strokes(h, w, length, seed):
    """0..1 a dot: columns cut into strokes `length` dots long, neighbours out of step"""
    rng = np.random.default_rng(seed)
    order = np.array([0, 8, 4, 12, 2, 10, 6, 14, 1, 9, 5, 13, 3, 11, 7, 15]) / 16
    out = np.zeros((h, w))
    for x in range(w):
        at, turn = int(rng.integers(0, length)), int(rng.integers(0, 16))
        for y in range(h):
            out[y, x] = order[((y + at) // length + turn + x * 7) % 16]
    return out + 1 / 32


def pulled(drawing, reach, seed):
    """`drawing` as an open shutter sees it fall `reach` dots"""
    h, w = drawing.shape[:2]
    a = (drawing[..., 3:] > 0).astype(float)
    flat = np.concatenate([drawing[..., :3] * a, a], -1)
    summed = np.concatenate([np.zeros((1, w, 4)), flat.cumsum(0)])
    lo, hi = np.arange(h) - reach // 2, np.arange(h) + reach - reach // 2
    mean = (summed[hi.clip(0, h)] - summed[lo.clip(0, h)]) / reach
    cover = mean[..., 3]
    noise = strokes(h, w, 3 if reach < 12 else 5, seed)
    out = page(w, h)
    # the ends fray into strokes; the body is solid
    shown = cover > 0.12 + noise * 0.62
    rgb = mean[..., :3] / cover.clip(1e-6)[..., None]
    # the strokes carry a step lighter and darker too, so that the body streaks instead of turning to mud
    rgb = (rgb - 110) * 1.14 + 110 + (noise[..., None] - 0.5) * 30
    out[shown, :3] = nearest(rgb[shown].clip(0, 255))
    out[shown, 3] = 255
    return out


def symbol(code):
    """its resting drawing, outline and all, in the middle of the long canvas"""
    canvas = page(W, H)
    if code in ('W', 'CAR'):
        path = ART / ('symbols/W.png' if code == 'W' else 'car/car_rest.png')
        drawing = np.asarray(Image.open(path).convert('RGBA')).copy()
    else:
        sheet = Image.open(ART / 'symbolFrames/sym_frames.webp').convert('RGBA')
        f = json.loads((ART / 'symbolFrames/sym_frames.json').read_text(encoding='utf-8'))['frames'][f'hh{code}a00']['frame']
        drawing = np.asarray(sheet.crop((f['x'], f['y'], f['x'] + f['w'], f['y'] + f['h']))).copy()
    drawing[drawing[..., 3] < 128] = 0
    drawing[drawing[..., 3] > 0, 3] = 255
    return lay(canvas, drawing, (W - drawing.shape[1]) // 2, (H - drawing.shape[0]) // 2)


def cloth(kind, reach):
    """what is left of a cell at speed: the light and the colour of its wall, in strokes that thin out to all sides"""
    out = page(W, H)
    card = np.asarray(Image.open(ART / f'cards/card_{kind}.png').convert('RGBA').resize((CELL_W, CELL_H), Image.NEAREST)).copy()
    if kind == 'W':  # the paved road is no wall: it falls with its lettering
        return pulled(lay(out, card, 0, PAST), reach, 77)
    own = card[5:CELL_H - 5, :, :3].astype(float).mean(0)
    noise = strokes(H, W, 5, 5 + len(kind))
    y = np.abs(np.arange(H) + 0.5 - H / 2) / (CELL_H / 2 + reach / 2)
    x = np.abs(np.arange(W) + 0.5 - W / 2) / (W / 2 - 2)
    shown = ((1 - y[:, None] ** 2) * (1.05 - x[None, :] ** 2)).clip(0) * 1.15 > noise
    streak = 0.94 + 0.2 * np.random.default_rng(11).random(W)
    rgb = np.repeat((own * streak[:, None])[None], H, 0) + (noise[..., None] - 0.5) * 10
    out[shown, :3] = nearest(rgb[shown].clip(0, 255))
    out[shown, 3] = 255
    return out


def shaft(fire=0, phase=0):
    """the wall behind a reel at full speed; fire 1 or 2: how high it burns behind the symbols, in three drawings"""
    h = 5 * CELL_H
    wall = np.asarray(Image.open(ART / 'cards/card_L.png').convert('RGB'), float)
    own = wall[5:CELL_H - 5].mean(0) * 0.86
    noise = strokes(h, CELL_W, 9, 21 + phase)
    streak = 0.86 + 0.3 * np.random.default_rng(3).random(CELL_W)
    out = page(CELL_W, h)
    out[..., :3] = nearest((own[None] * streak[None, :, None] + (noise[..., None] - 0.5) * 9).clip(0, 255))
    out[..., 3] = 255
    if fire:
        up = 1 - (np.arange(h) + 0.5) / h  # 0 at the foot, 1 at the top
        x = (np.arange(CELL_W) + 0.5) / CELL_W
        turn = phase * 2 * np.pi / 3
        tongue = (0.36 if fire == 1 else 0.62) + 0.13 * np.sin(x * 9.4 + turn) + 0.08 * np.sin(x * 23 + turn * 2)
        heat = (1 - up[:, None] / (tongue[None] * 1.45)).clip(0) ** 0.8 * (0.86 if fire == 1 else 1)
        edge = np.minimum(x, 1 - x)[None] * CELL_W
        heat = heat + 0.34 * (edge < 7) * (1 - up[:, None] * 0.72)
        for at, letter in ((0.10, 'p'), (0.26, 'm'), (0.46, 'M'), (0.68, 'R'), (0.86, 'O'), (1.04, 'g')):
            out[heat > at + (noise - 0.5) * 0.3] = colour(letter)
    # it stands in its reel: the posts either side stay in the dark
    out[:, 0] = out[:, -1] = colour('K')
    return out


#: the cell a symbol stands in (constants.ts SYMBOL_CARD); a gem's bare stone is the shaft's own
KIND = {**{f'H{i}': 'H' for i in range(1, 6)}, **{f'L{i}': None for i in range(1, 5)}, 'S': 'SP', 'KILL': 'SP', 'VS': 'SP', 'W': 'W', 'CAR': None}


def drawings():
    made = {}
    for i, code in enumerate(CODES):
        rest = symbol(code)
        for level, reach in REACH.items():
            falling = pulled(rest, reach, 40 + i)
            made[f'run{level}_{code}'] = lay(cloth(KIND[code], reach), falling, 0, 0) if KIND[code] else falling
    made['shaft'] = shaft()
    made.update({f'fire{fire}_{phase}': shaft(fire, phase) for fire in (1, 2) for phase in range(3)})
    return made


def reel(made, codes, level, offset, wall='shaft'):
    """a column of the board, for the preview"""
    out = made[wall].copy()
    for i, code in enumerate(codes):
        lay(out, made[f'run{level}_{code}'], 0, i * CELL_H + offset - PAST)
    return out


def write():
    made = drawings()
    gap, across = 2, 8
    runs = [n for n in made if n.startswith('run')]
    rows = -(-len(runs) // across)
    places = {name: ((i % across) * (W + gap), (i // across) * (H + gap)) for i, name in enumerate(runs)}
    # the shafts stand right of them
    places.update({name: ((across + i) * (W + gap), 0) for i, name in enumerate(n for n in made if n not in places)})
    sheet = page((across + len(made) - len(runs)) * (W + gap), max(rows * (H + gap), 5 * CELL_H + gap))
    frames = {}
    for name, (x, y) in places.items():
        lay(sheet, made[name], x, y)
        h, w = made[name].shape[:2]
        frames[name] = {'frame': {'x': x, 'y': y, 'w': w, 'h': h}, 'rotated': False, 'trimmed': False,
                        'spriteSourceSize': {'x': 0, 'y': 0, 'w': w, 'h': h}, 'sourceSize': {'w': w, 'h': h}}
    out = ART / 'fx/reel'
    out.mkdir(parents=True, exist_ok=True)
    replaced(out / 'reel_run.webp', lambda to: image(sheet).save(to, 'WEBP', lossless=True, quality=100, method=6, exact=True))
    data = {'frames': frames, 'meta': {'image': 'reel_run.webp', 'format': 'RGBA8888', 'size': {'w': sheet.shape[1], 'h': sheet.shape[0]}, 'scale': '1'}}
    replaced(out / 'reel_run.json', lambda to: Path(to).write_text(json.dumps(data, separators=(',', ':')), encoding='utf-8'))
    print('reel: %d drawings, %d x %d, %.1f KB' % (len(frames), sheet.shape[1], sheet.shape[0], (out / 'reel_run.webp').stat().st_size / 1024))


if __name__ == '__main__':
    if len(sys.argv) > 1:
        made = drawings()
        strips = [
            ['L3', 'H4', 'L1', 'H1', 'L2', 'S', 'H3'], ['H5', 'L4', 'H2', 'L3', 'KILL', 'L1', 'L2'], ['L2', 'VS', 'L4', 'H3', 'W', 'CAR', 'H5'],
        ]
        shots = [reel(made, s, level, off, wall) for level, off, wall in ((1, -9, 'shaft'), (2, -21, 'shaft'), (2, -30, 'fire1_0')) for s in strips[:2]] + [reel(made, strips[2], 2, -12, 'fire1_1'), reel(made, strips[0], 2, -12, 'fire2_1')]
        sheet = np.concatenate([np.pad(s, ((0, 0), (2, 2), (0, 0))) for s in shots], 1)
        image(sheet).resize((sheet.shape[1] * 4, sheet.shape[0] * 4), Image.NEAREST).convert('RGB').save(sys.argv[1])
    else:
        write()
