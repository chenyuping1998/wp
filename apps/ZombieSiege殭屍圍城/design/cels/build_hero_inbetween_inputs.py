"""Hero Squad in-between requests, all actions at once (2026-12-11).

For every animated sheet of the two generation sheets (HEROSQUAD_角色逐格生圖單.md, HEROSQUAD_獎圖場景介面生圖單.md)
this writes the in-between requests of animation brief §3-0 (12-11 max-frames rule):
  - every pair that needs drawings between two key drawings: one IMAGE EDIT input
      [key A | empty | key B]          one in-between (halfway)
      [key A | empty | empty | key B]  two in-betweens (one third, two thirds)
    with both keys exactly as the game shows them (art-grid pixels from build_hero_cels.py, blown up by a whole
    number with NEAREST so the grid stays visible), on the sheet colour (green for the mage, magenta otherwise);
  - the side figures' idle: the generated breathing columns boil when looped, so the idle is rebuilt from the rest
    pose: one edit sheet that moves only the loose cloth (6 states) and one blink sheet (half shut, shut);
  - a prompt (.txt) per input, from that sheet's own style / character text and its column descriptions.
Inputs are only made for sheets whose keys exist (cels/batch*/candidate-N picked in build_hero_cels.PICK, or a
picked file put at cels/batch*/<code>.png); the request sheet lists every other one with its prompt ready, so the
in-betweens can be drawn in the same round as the keys: pick -> put <code>.png -> run this -> edit.

    python design/cels/build_hero_inbetween_inputs.py              # every sheet that has keys
    python design/cels/build_hero_inbetween_inputs.py K-watch-a    # some sheets

Outputs: proposals/HeroSquad英雄小隊/cels/inbetween/<name>-input.png, <name>.txt, pairs.json and the sheet
proposals/HeroSquad英雄小隊/HEROSQUAD_中間格生圖單.md. Deliveries come back as cels/inbetween/<name>-a.png.
"""
import json
import re
import sys
from pathlib import Path

import numpy as np
from PIL import Image

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import build_hero_cels as hc  # noqa: E402

PROP = Path('E:/stake/proposals/HeroSquad英雄小隊')
OUT = PROP / 'cels/inbetween'
SHEET_MD = PROP / 'HEROSQUAD_中間格生圖單.md'
GEN = [PROP / name for name in ('HEROSQUAD_角色逐格生圖單.md', 'HEROSQUAD_獎圖場景介面生圖單.md',
                                'HEROSQUAD_第三輪動作生圖單.md')]
MAX_W, MAX_H = 2400, 1000

S, D = 1, 2  # one in-between, two in-betweens


def consecutive(n, last=None):
    return [(i, i + 1, S) for i in range(1, (last or n))]


def loop(n):
    return consecutive(n) + [(n, 1, S)]


def plan(code):
    """(kind, pairs, total drawings) per §3-0; pairs are (key a, key b, count), keys 1-based; None: no in-betweens"""
    if re.fullmatch(r'[KMA]-idle-a', code):
        return 'idle', [], 12
    if re.fullmatch(r'[KMA]-pick-a', code):
        return 'pick', [], 18  # 14-drawing idle on the pick pose + the pick -> rest transition (4 drawings)
    if re.fullmatch(r'(H\d|L\d|S)-idle-a', code) or re.fullmatch(r'HERO-[KMA]-idle-a', code):
        # 12-11: separately generated idle keys came back off model (H1: a tasselled cushion, a bigger crown) and
        # would pop against the resting symbol. Every symbol idle is now ONE edit sheet of the game's own resting
        # art, 2 x 6 cells, with real motion (hop, rock, sway, flicker) drawn in all 12 cells at once
        return 'motion', [], 12
    if re.fullmatch(r'[KMA]-watch-a', code):
        return 'body', consecutive(5) + [(5, 6, D)], 12
    # 12-13 third round (HEROSQUAD_第三輪動作生圖單): the knight's redrawn small win (-b keeps sword and shield),
    # the idle flourish and the kneeling disappointment, 8 keys -> 15; the stand-up, 6 keys -> 12
    if re.fullmatch(r'K-win-small-b|[KMA]-(flourish|sigh-kneel)-a', code):
        return 'body', consecutive(8), 15
    if re.fullmatch(r'[KMA]-standup-a', code):
        return 'body', consecutive(5) + [(5, 6, D)], 12
    if re.fullmatch(r'[KMA]-(win-small|sigh|win-big-low)-a', code):
        return 'body', consecutive(8), 15
    if re.fullmatch(r'[KMA]-win-big-a', code):
        return 'body', consecutive(7) + [(7, 8, D)], 16
    if re.fullmatch(r'[KMA]-skill-a', code):
        # K5 (the release) right after K4 with nothing between: the cut is the hit
        return 'body', [(1, 2, S), (2, 3, S), (3, 4, S), (5, 6, S), (6, 7, D), (7, 8, D)], 16
    if re.fullmatch(r'[KMA]-board-(idle|walk)-a', code):
        return 'board', loop(6), 12
    if re.fullmatch(r'[KMA]-board-levelup-a', code):
        return 'board', consecutive(8), 15
    if re.fullmatch(r'[KMA]-bust-call-a', code):
        return 'bust', consecutive(5) + [(5, 6, D)], 12
    if re.fullmatch(r'[KMA]-bust-idle-a', code):
        return 'bust', loop(3), 6
    if re.fullmatch(r'(H\d|L\d|S)-act-a', code) or re.fullmatch(r'HERO-[KMAT]-win-a', code):
        return 'symbol', consecutive(7) + [(7, 1, S)], 15
    if re.fullmatch(r'HERO-[KMAT]-land-a', code) or re.fullmatch(r'HERO-T2[KMA]-flip-a', code):
        # drawings 1..11 = K1..K6, drawing 12 = the owner's resting badge (the land sheet's column 7)
        return 'symbol', consecutive(6), 12
    return None


SWAY = {
    'K': 'the teal half-cape and the teal helmet plume',
    'M': 'the tip of the plum hood, the shoulder cape edge and the bottom hem of the robe',
    'A': 'the ends of the ochre scarf and the tip of the moss-green hood',
}
SWAY_STATES = [
    'unchanged (the reference frame itself)',
    'the loose parts start to lift: 1 art pixel up and slightly back',
    'the loose parts lifted furthest: 2 art pixels up and back',
    'the loose parts settling down again: halfway between column 3 and column 1',
    'the loose parts hanging closest to the body: 1 art pixel lower and tighter than column 1',
    'the loose parts swinging back out: halfway between column 5 and column 1',
]


def parse_gen():
    """code -> {style, character, columns{n: text}, cols} from the generation sheets' prompt blocks"""
    out = {}
    for f in GEN:
        s = f.read_text(encoding='utf-8')
        for m in re.finditer(r'\*\*`([^`]+)\.png`\*\*\s*```(.*?)```', s, re.S):
            block = m.group(2).strip()
            paras = [p.strip() for p in block.split('\n\n') if p.strip()]
            cols = {int(n): t.strip() for n, t in re.findall(r'Column (\d+): (.*?)(?= Column \d+:|$)', block, re.S)}
            char = next((p for p in paras if p.startswith(('Character', 'Object'))), '')
            style = re.sub(r' \(each art pixel about [^)]*\)', '', paras[0])  # the input's own blow-up is stated instead
            out[m.group(1)] = {'style': style, 'character': char, 'columns': cols}
    return out


def source(code):
    if code in hc.PICK:
        return hc.src(code)
    hits = sorted(PROP.glob(f'cels/batch*/{code}.png'))
    return hits[-1] if hits else None


def bg_of(code):
    return (0, 255, 0) if code.startswith('M-') else (255, 0, 255)


def rest_pose(p):
    """the side figure's rest pose, as the game shows it (idle sheet column 1)"""
    code = f'{p}-idle-a'
    if source(code) is None:
        return None
    idle = hc.columns(hc.key(source(code)), 6)
    return hc.pixelize(idle[0][0], hc.REST_H / idle[0][0].shape[0])


SYMBOL_CANVAS = {'H1': 78, 'L1': 56}


def pair_name(code, number):
    # Keep existing small-win deliveries separate from the redrawn move.
    stem = code if code == 'K-win-small-b' else code[:-2]
    return f'{stem}-{number}'


def body_keys(code, cols, rest):
    standup = code.endswith('-standup-a')
    ref = cols[-1 if standup else 0][0]
    scale = hc.REST_H / ref.shape[0]
    arts = [hc.pixelize(c, scale) for c, _ in cols]
    if standup:
        kneel = f'{code[0]}-sigh-kneel-a'
        crouch = hc.columns(hc.key(source(kneel)), 8)
        arts[0] = hc.pixelize(crouch[-1][0], hc.REST_H / crouch[0][0].shape[0])
    elif rest is not None:
        arts[0] = rest
    if rest is not None and not code.endswith(('watch-a', '-sigh-kneel-a')):
        arts[-1] = rest
    return arts


def key_drawings(code, kind, n):
    """the code's key drawings on its game canvas (PIL images), plus (canvas size) — as build_hero_cels places them"""
    cols = hc.columns(hc.key(source(code)), n)
    hc.use_extra(code.split('-')[0])  # the symbol's extra ramps (icy / lilac / leaf), as build_hero_cels cuts it
    if kind == 'body':
        arts = body_keys(code, cols, rest_pose(code[0]))
        (cw, ch), foot, _ = hc.BIG
        return hc.place(arts, (cw, ch), (hc.BIG_X, foot)), (cw, ch)
    if kind == 'board':
        s = 46 / cols[0][0].shape[0]
        arts = [hc.pixelize(c, s) for c, _ in cols]
        return hc.place(arts, (64, 64), (32, 58)), (64, 64)
    if kind == 'bust':
        (uw, uh), bh = hc.BUST
        s = bh / cols[0][0].shape[0]
        arts = [hc.pixelize(c, s) for c, _ in cols]
        return hc.place(arts, (uw, uh), (uw / 2, uh), 1, ['bottom'] * n), (uw, uh)
    # symbols: one scale from the resting drawing (column 7 of a HERO land sheet, else column 1)
    hero = code.startswith('HERO-')
    ref_col = 6 if re.fullmatch(r'HERO-[KMAT]-land-a', code) else 0
    box = (52, 52) if hero else ((38, 36) if code.startswith('L') else (38, 38))
    ref = cols[ref_col][0]
    s = min(box[0] / ref.shape[1], box[1] / ref.shape[0])
    arts = [hc.pixelize(c, s) for c, _ in cols]
    canvas = 56 if hero else SYMBOL_CANVAS.get(code.split('-')[0], 70 if code.endswith('act-a') else 56)
    if hero:
        return hc.place(arts, (canvas, canvas), (canvas / 2, canvas / 2), 1, ['centre'] * n), (canvas, canvas)
    base = (42 + box[1]) / 2 + (canvas - 42) / 2
    return hc.place(arts, (canvas, canvas), (canvas / 2, base), 1, ['bottom'] * n), (canvas, canvas)


def compose(cells, canvas, bg):
    """cells: list of PIL images or None (empty slot) -> input sheet, and the whole-number blow-up used"""
    cw, ch = canvas
    padc = 10
    n = len(cells)
    f = max(2, min(MAX_W // (n * (cw + padc)), MAX_H // (ch + padc)))
    w, h = n * (cw + padc) * f, (ch + padc) * f
    sheet = Image.new('RGBA', (w, h), (*bg, 255))
    for i, c in enumerate(cells):
        if c is None:
            continue
        big = c.resize((cw * f, ch * f), Image.NEAREST)
        sheet.alpha_composite(big, (i * (cw + padc) * f + padc * f // 2, padc * f // 2))
    return sheet.convert('RGB'), f


BG_NAME = {(0, 255, 0): 'flat pure green #00ff00', (255, 0, 255): 'flat pure magenta #ff00ff'}


def pair_prompt(info, bg, f, a, b, count, total_cols, subject):
    da = info['columns'].get(a, f'key drawing {a}')
    db = info['columns'].get(b, f'key drawing {b}')
    if b == 1 and a > 1:
        db += ' (the loop starts again here)'
    mids = ('ONE in-between frame exactly halfway' if count == S
            else 'TWO in-between frames: column 2 one third of the way, column 3 two thirds of the way')
    return f"""IMAGE EDIT of the attached input sheet.

{info['style']}

The sheet has {total_cols} columns on a {BG_NAME[bg]} background. The LEFT column and the RIGHT column are finished animation frames of the same {subject}: keep both exactly as they are, pixel for pixel. Each art pixel is exactly {f}x{f} image pixels: keep that grid and the same palette.
In the empty middle column{'s' if count == D else ''} draw {mids} from LEFT to RIGHT.
LEFT = {da}
RIGHT = {db}
Every part travels only part of the way (head, hands, weapon or tool, cloth, hair, gems, light): never past RIGHT, never behind LEFT, spacing even. Same face, outfit, colours, size and pixel grid; the feet or the bottom stay on the same ground line as LEFT and RIGHT. No new details, no motion lines, speed lines, trails, effects, text, numbers, borders, divider lines or shadows. The background stays one flat colour everywhere.

{info['character']}
"""


def sway_prompt(info, p, bg, f):
    states = ' '.join(f'Column {i + 1}: {t}.' for i, t in enumerate(SWAY_STATES))
    return f"""IMAGE EDIT of the attached input sheet.

{info['style']}

All 6 columns show the same finished standing frame on a {BG_NAME[bg]} background. Each art pixel is exactly {f}x{f} image pixels: keep that grid and the palette. Keep every column identical to the input pixel for pixel EXCEPT {SWAY[p]}: only those move, a gentle breathing sway, like neighbouring frames of a looping idle animation. Face, eyes, body, arms, weapon, legs and feet do not change at all.
{states}
No motion lines, effects, text, borders or shadows. The background stays one flat colour everywhere.

{info['character']}
"""


def blink_prompt(info, bg, f):
    return f"""IMAGE EDIT of the attached input sheet.

{info['style']}

All 3 columns show the same finished standing frame on a {BG_NAME[bg]} background. Each art pixel is exactly {f}x{f} image pixels: keep that grid and the palette. Keep every column identical to the input pixel for pixel; only the eyes change.
Column 1: unchanged, eyes open. Column 2: eyelids half closed (upper lid drawn down over half of each eye). Column 3: eyes closed, each eye one short dark line.
Nothing else changes: no head turn, no mouth change, no body movement. No text, borders or shadows. The background stays one flat colour everywhere.

{info['character']}
"""


# 12 cells per symbol idle: cell 1 = the resting art unchanged; anticipation -> move -> overshoot -> settle,
# moves of 1-3 art pixels so they read at the game's 42 px; the loop then rests (code holds cell 1 for 3-5 s)
_RUNE = lambda rune: [
    'unchanged, the resting icon',
    'the stone sinks 1 art pixel and squashes 1 pixel wider (getting ready)',
    'the stone back to normal shape, 1 pixel up',
    'the stone 2 pixels up, the lowest stroke of the %s lit one shade lighter' % rune,
    'the stone 3 pixels up and tilted slightly left, half of the %s lit' % rune,
    'the stone 3 pixels up and level, the whole %s lit' % rune,
    'the stone 2 pixels up and tilted slightly right, the %s brightest' % rune,
    'the stone 1 pixel up, the %s starting to dim' % rune,
    'the stone back down, squashed 1 pixel wider (landing), %s half lit' % rune,
    'the stone 1 pixel up again (small rebound), %s nearly dark' % rune,
    'the stone back down, normal shape, %s dark' % rune,
    'the resting icon again, the top edge of the stone one shade lighter',
]
_BADGE = lambda loose: [
    'unchanged, the resting icon',
    'the badge dips 1 art pixel, %s drawn 1 pixel lower' % loose,
    'the badge 1 pixel up, %s lifting 1 pixel' % loose,
    'the badge 2 pixels up and rocked slightly left, %s swung 2 pixels right' % loose,
    'the badge 2 pixels up and level, eyelids half closed',
    'the badge 2 pixels up and rocked slightly right, eyes closed, %s swung 2 pixels left' % loose,
    'the badge 1 pixel up, eyelids half closed',
    'the badge back down, eyes open, %s settling' % loose,
    'the badge rocked slightly left, a small smile',
    'the badge level, the smile at its widest, the rim one shade lighter',
    'the badge level, the smile relaxing, %s at rest' % loose,
    'the resting icon again',
]
IDLE_MOTION = {
    'H1': [
        'unchanged, the resting icon',
        'the crown sinks 1 art pixel into the cushion, the cushion squashes 1 pixel flatter and wider',
        'the crown hops 1 pixel up off the cushion, the cushion back to its shape',
        'the crown 2 pixels up and tilted slightly left, the LEFT gem one shade lighter',
        'the crown 3 pixels up and level (top of the hop), the MIDDLE gem one shade lighter',
        'the crown 2 pixels up and tilted slightly right, the RIGHT gem one shade lighter',
        'the crown 1 pixel up, falling, all gems normal',
        'the crown lands on the cushion, the cushion squashed 1 pixel flatter and wider',
        'the cushion rebounds, the crown bounced 1 pixel up',
        'the crown back on the cushion, the gold band one shade lighter',
        'resting, one tiny ivory highlight pixel on the top point of the crown',
        'the resting icon again',
    ],
    'H2': [
        'unchanged, the resting icon',
        'the egg leans 1 art pixel to the left in its nest',
        'the egg leans 2 pixels to the left, the nest straw on the left pressed down',
        'the egg swinging back, upright',
        'the egg leans 2 pixels to the right, the nest straw on the right pressed down',
        'the egg leans 1 pixel to the right',
        'the egg upright and squashed 1 pixel shorter (getting ready)',
        'the egg hops 2 pixels up out of the nest, stretched 1 pixel taller',
        'the egg lands in the nest, squashed 1 pixel shorter',
        'the egg upright, a thin line of warm yellow light along one scale seam on top',
        'the light fading to one pixel',
        'the resting icon again',
    ],
    'H3': [
        'unchanged, the resting icon',
        'the mist inside the ball turned a little clockwise, a white highlight on the glass at the upper left',
        'the mist turned further, the highlight moved slightly right along the glass',
        'the mist turned further and drawn one shade lighter in the middle, the highlight at the top',
        'the mist swirling into a small spiral, the highlight at the upper right',
        'the spiral tightest and lightest in the middle, the ball 1 art pixel up on the stand, the stand legs unchanged',
        'the spiral loosening, the ball back down',
        'the mist turned further, the highlight at the right',
        'the mist turned further, the highlight fading',
        'the mist almost back to its resting shape',
        'the mist at rest, a tiny lighter pixel at its centre',
        'the resting icon again',
    ],
    'H4': [
        'unchanged, the resting icon',
        'the rolled map rocks 1 art pixel to the left, the ribbon ends swing right',
        'the map rocks 2 pixels to the left, the ribbon ends swung furthest right',
        'the map rolling back level, the ribbon ends swinging back',
        'the map rocks 2 pixels to the right, the ribbon ends swung left',
        'the map rocks 1 pixel to the right',
        'the map level, the free paper edge curls up 1 pixel',
        'the paper edge curled up 2 pixels, a glimpse of the dotted path on its inside',
        'the paper edge curled up 1 pixel',
        'the paper edge flat, the ribbon ends settling',
        'resting, the red ribbon one shade lighter',
        'the resting icon again',
    ],
    'H5': [
        'unchanged, the resting icon',
        'the lantern swings slightly left on its handle (the base 1 art pixel left), the flame leans right',
        'the lantern swung furthest left (base 2 pixels left), the flame leans right and is taller',
        'the lantern swinging back to centre, the flame upright and tallest',
        'the lantern swung slightly right (base 1 pixel right), the flame leans left',
        'the lantern swung furthest right (base 2 pixels right), the flame leans left and is shorter',
        'the lantern swinging back to centre, the flame upright',
        'the lantern swung 1 pixel left, the flame flickers smaller',
        'the lantern centred, the flame flickers taller, the glass one shade lighter around it',
        'the lantern centred, the flame normal',
        'the lantern at rest, the flame tip 1 pixel taller',
        'the resting icon again',
    ],
    'S': [
        'unchanged, the resting icon',
        'the swirl inside the arch turned a little clockwise',
        'the swirl turned further, the orb 1 art pixel bigger',
        'the swirl turned further, the orb 2 pixels bigger and one shade lighter, the lowest rune on the left lit',
        'the swirl turned further, the runes up the left side lit',
        'the swirl turned further, the orb at its biggest, the runes over the top lit',
        'the swirl turned further, the runes down the right side lit, the orb starting to shrink',
        'the swirl turned further, the orb 1 pixel bigger than at rest, the runes dimming',
        'the swirl turned further, the orb back to its size, the runes dark',
        'the swirl almost back to its resting shape',
        'resting, the arch stones unchanged, the orb centre one tiny lighter pixel',
        'the resting icon again',
    ],
    'L1': _RUNE('flame rune'),
    'L2': _RUNE('snowflake rune'),
    'L3': _RUNE('leaf rune'),
    'L4': _RUNE('lightning rune'),
    'HERO-K': _BADGE('the teal helmet plume'),
    'HERO-M': _BADGE('the tip of the plum hood and the white hair'),
    'HERO-A': _BADGE('the tip of the moss hood and the ends of the ochre scarf'),
}
# the resting art each idle is drawn on (as build_hero_cels writes it), and its margin for the motion
FLAT_FILE = {'HERO-K': 'HERO.png', 'HERO-M': 'HERO_M.png', 'HERO-A': 'HERO_A.png'}
MOTION_MARGIN = 6


def flat_of(stem):
    return hc.OUT / 'symbols' / FLAT_FILE.get(stem, f'{stem}.png')


def compose_grid(cell, canvas, bg, rows=2, cols=6):
    """the same cell in a rows x cols grid (12 drawings at a usable blow-up) -> sheet, blow-up"""
    cw, ch = canvas
    padc = 10
    f = max(2, min(MAX_W // (cols * (cw + padc)), MAX_H // (rows * (ch + padc))))
    sheet = Image.new('RGBA', (cols * (cw + padc) * f, rows * (ch + padc) * f), (*bg, 255))
    big = cell.resize((cw * f, ch * f), Image.NEAREST)
    for r in range(rows):
        for c in range(cols):
            sheet.alpha_composite(big, (c * (cw + padc) * f + padc * f // 2, r * (ch + padc) * f + padc * f // 2))
    return sheet.convert('RGB'), f


def motion_prompt(info, stem, bg, f):
    states = ' '.join(f'Cell {i + 1}: {t}.' for i, t in enumerate(IDLE_MOTION[stem]))
    return f"""IMAGE EDIT of the attached input sheet.

{info['style']}

The sheet is a grid of 2 rows x 6 cells on a {BG_NAME[bg]} background, read left to right, top row first (cells 1-6 on top, 7-12 below). Every cell shows the same finished game icon, the resting frame of a short looping idle animation, with empty room around it for the motion. Each art pixel is exactly {f}x{f} image pixels: keep that grid and the palette.
Redraw each cell as one frame of the idle, like neighbouring frames of a hand-drawn pixel animation: the object MOVES as described (hops, rocks, sways, squashes, flickers), by whole art pixels. The object itself stays the same design in every cell: same parts, same size, same outline, same colours (only where a cell says lighter). Parts that the cell does not mention stay exactly as in the input, pixel for pixel.
{states}
No new parts (no tassels, no extra gems, no sparkles, stars, glow halos, rays, motion lines or trails), no text, numbers, borders, divider lines or shadows. Nothing leaves its cell. The background stays one flat colour everywhere.

{info['character']}
"""


def subject_of(code):
    if code.startswith(('K-', 'M-', 'A-')):
        return 'character'
    return 'object'


def main(only):
    gen = parse_gen()
    OUT.mkdir(parents=True, exist_ok=True)
    manifest_path = OUT / 'pairs.json'
    manifest = json.loads(manifest_path.read_text(encoding='utf-8')) if manifest_path.exists() else {}
    rows = []
    for code, info in gen.items():
        p = plan(code)
        if p is None:
            continue
        kind, pairs, total = p
        n = len(info['columns']) or 1  # a single-figure sheet (the pick card) is one key
        src = source(code)
        ready = src is not None and (not code.endswith('-standup-a') or source(f'{code[0]}-sigh-kneel-a') is not None)
        bg = bg_of(code)
        entries = []
        if kind == 'idle':
            entries = [(f'{code[0]}-idle-sway', 'sway', 6), (f'{code[0]}-idle-blink', 'blink', 3)]
        elif kind == 'pick':
            entries = [(f'{code[0]}-pick-sway', 'sway', 6), (f'{code[0]}-pick-blink', 'blink', 3),
                       (f'{code[0]}-pick-ready', 'ready', 4)]
        elif kind == 'motion':
            entries = [(f'{code[:-7]}-idle-motion', 'motion', 12)]
            ready = flat_of(code[:-7]).exists()
        else:
            for i, (a, b, c) in enumerate(pairs, start=1):
                entries.append((pair_name(code, i), (a, b, c), c))
        made = 0
        if ready and (not only or code in only):
            if kind == 'motion':
                stem = code[:-7]
                flat = Image.open(flat_of(stem)).convert('RGBA')
                m = MOTION_MARGIN
                room = Image.new('RGBA', (flat.width + 2 * m, flat.height + 2 * m), (0, 0, 0, 0))
                room.alpha_composite(flat, (m, m))
                name = entries[0][0]
                sheet, f = compose_grid(room, room.size, bg)
                sheet.save(OUT / f'{name}-input.png')
                (OUT / f'{name}.txt').write_text(motion_prompt(info, stem, bg, f), encoding='utf-8')
                manifest[name] = {'code': code, 'kind': 'motion', 'blowup': f, 'canvas': list(room.size), 'margin': m,
                                  'rows': 2, 'columns': 6, 'input_size': list(sheet.size)}
                for old in OUT.glob(f'{code[:-2]}-[0-9]*'):
                    if old.name.endswith(('-input.png', '.txt')):
                        old.unlink()  # only the old pair requests; deliveries (-a.png) are never deleted
                manifest = {k: v for k, v in manifest.items()
                            if not (k.startswith(f'{code[:-2]}-') or k.startswith(f'{stem}-idle-glint')) or k == name}
                made += 1
            elif kind == 'pick':
                p_ = code[0]
                pose = hc.pick_pose(p_)
                rest = rest_pose(p_)
                (cw, ch), foot = hc.PICK_CANVAS
                layer = hc.place([pose], (cw, ch), (cw / 2, foot))[0]
                stand = hc.place([rest], (cw, ch), (cw / 2, foot))[0]
                for name, what, cols in entries:
                    if what == 'ready':
                        sheet, f = compose([layer, None, None, stand], (cw, ch), bg)
                        cinfo = dict(info, columns={1: 'the select-card pose (as drawn)',
                                                    2: 'the plain standing rest pose, weapon held low at the side, ready to act'})
                        text = pair_prompt(cinfo, bg, f, 1, 2, D, 4, 'character')
                        manifest[name] = {'code': code, 'kind': 'pick-ready', 'a': 1, 'b': 2, 'count': D, 'blowup': f, 'canvas': [cw, ch]}
                    else:
                        sheet, f = compose([layer] * cols, (cw, ch), bg)
                        text = sway_prompt(info, p_, bg, f) if what == 'sway' else blink_prompt(info, bg, f)
                        manifest[name] = {'code': code, 'kind': what, 'blowup': f, 'canvas': [cw, ch], 'columns': cols}
                    sheet.save(OUT / f'{name}-input.png')
                    (OUT / f'{name}.txt').write_text(text, encoding='utf-8')
                    made += 1
            elif kind == 'idle':
                rest = rest_pose(code[0])
                (cw, ch), foot = hc.IDLE
                layer = hc.place([rest], (cw, ch), (cw / 2, foot))[0]
                for name, what, cols in entries:
                    sheet, f = compose([layer] * cols, (cw, ch), bg)
                    sheet.save(OUT / f'{name}-input.png')
                    text = sway_prompt(info, code[0], bg, f) if what == 'sway' else blink_prompt(info, bg, f)
                    (OUT / f'{name}.txt').write_text(text, encoding='utf-8')
                    manifest[name] = {'code': code, 'kind': what, 'blowup': f, 'canvas': [cw, ch], 'columns': cols}
                    made += 1
            else:
                drawings, canvas = key_drawings(code, kind, n)
                for name, (a, b, c), _ in entries:
                    cells = [drawings[a - 1]] + [None] * c + [drawings[b - 1]]
                    sheet, f = compose(cells, canvas, bg)
                    sheet.save(OUT / f'{name}-input.png')
                    (OUT / f'{name}.txt').write_text(pair_prompt(info, bg, f, a, b, c, len(cells), subject_of(code)), encoding='utf-8')
                    manifest[name] = {'code': code, 'kind': kind, 'a': a, 'b': b, 'count': c, 'blowup': f, 'canvas': list(canvas)}
                    made += 1
        done = ready and all((OUT / f'{e[0]}-input.png').exists() for e in entries)
        rows.append((code, kind, total, n, entries, done))
        if made:
            print(f'{code}: {made} inputs')
    manifest_path.write_text(json.dumps(manifest, indent=1, ensure_ascii=False), encoding='utf-8')
    write_sheet(rows)


def describe(entry):
    name, what, c = entry
    if what == 'sway':
        return f'`{name}`：休息姿勢 6 欄，只動披風／帽羽等布料'
    if what == 'blink':
        return f'`{name}`：休息姿勢 3 欄，半閉眼、閉眼'
    if what == 'ready':
        return f'`{name}`：選角立繪 → 一般站姿，中間 2 張（點選後接招式，不會跳格）'
    if what == 'motion':
        return f'`{name}`：遊戲靜止圖 2 排×6 格，**有動作**的待機 12 張一次畫完（跳、晃、擺、閃，1–3 點），不用另生關鍵格、不用補中間格'
    a, b, cnt = what
    return f'`{name}`：K{a}→K{b}，{"1 張" if cnt == S else "2 張（1/3、2/3）"}'


def write_sheet(rows):
    ready = [r for r in rows if r[5]]
    later = [r for r in rows if not r[5]]
    n_ready = sum(len(r[4]) for r in ready)
    n_later = sum(len(r[4]) for r in later)
    lines = [
        '# 英雄小隊 中間格生圖單（全部動作一次開）',
        '',
        '> 產生方式：`wp/apps/HeroSquad英雄小隊/design/cels/build_hero_inbetween_inputs.py`（改腳本重跑，不要手改這份）。',
        '> 依據：[動畫需求單 §3-0](HEROSQUAD_動畫需求單.md) 的關鍵格位置與 12-11 最多張數規則。',
        '',
        f'- 這次可以直接做：**{len(ready)} 張生圖單、{n_ready} 張編輯輸入圖**（第 1、2 批已交的關鍵格）。',
        f'- 還沒有關鍵格的：**{len(later)} 張生圖單、{n_later} 張**，提示詞已備好，跟關鍵格**同一輪**做完（做法見 §2）。',
        '- 不補中間格的：WILD 地磚、等級星、橫幅展開（機制件 8 張直接用）、背景物件、選角卡、介面。',
        '',
        '## 1. 怎麼做（每一張都一樣）',
        '',
        '1. 輸入圖在 `E:\\stake\\proposals\\HeroSquad英雄小隊\\cels\\inbetween\\<名稱>-input.png`，提示詞是同名 `.txt`。',
        '2. 用**圖片編輯**（不是重新生圖）：把 input 圖當要編輯的圖，貼上 `.txt` 全文。',
        '3. 左右兩欄是遊戲裡的關鍵格，**一個點都不能動**；只畫中間空欄（1 張＝一半的位置；2 張＝1/3、2/3）。',
        '4. 存成 `cels\\inbetween\\<名稱>-a.png`（同尺寸、同底色）。一張不滿意可以多交 `-b`、`-c`，Claude 挑。',
        '5. 自己先看一遍：中間格的手、武器、頭是不是在兩邊中間（不能超前）、臉和衣服一樣、腳底沒有浮起、沒有多出線條或字。',
        '6. 待機的 `*-idle-sway`、`*-idle-blink` 是另一種：每欄都是同一張休息姿勢，只改提示詞說的部位（布料或眼睛），其他點保持一樣。',
        '7. **獎圖待機 `*-idle-motion`**（H1–H5、L1–L4、S、三個 HERO 徽章）：不另生待機關鍵格（12-11 H1 另生的待機畫偏，接回靜止圖會跳）。輸入圖是遊戲裡的靜止獎圖 2 排×6 格、四周留了動作空間；照提示詞每格畫一張待機動作（跳起、搖晃、擺動、火光閃，每次 1–3 點），12 張一次畫完。物件本身的設計、大小、外框不能變，沒提到的部位一點都不動。存成 `<名稱>-a.png`。',
        '9. **選角立繪 `K/M/A-pick-a`**：立繪本身是一張生圖（角色逐格生圖單 §4-13、§5-13、§6-13）。存進 `cels\\batch<N>\\` 後跑腳本，會出三張編輯輸入：`*-pick-sway`（布料擺動 6 欄，跟待機 sway 同做法）、`*-pick-blink`（眨眼 3 欄）、`*-pick-ready`（左＝立繪、右＝一般站姿，中間補 2 張）。卡上英雄就會呼吸眨眼，點選時從立繪順順接到招式。',
        '8. 獎圖待機要等那張獎圖的**招牌小戲關鍵格交了**、Claude 切出靜止圖後才有輸入圖；所以同一輪的順序是：小戲關鍵格 → 跑腳本 → 小戲中間格＋待機 12 格一起畫。生圖單裡各獎圖的 `-idle-a` 段落不用生。',
        '',
        '## 2. 還沒有關鍵格的動作：同一輪做完',
        '',
        '1. 照原本的生圖單生關鍵格，挑一張最好的（同比例、沒有畫地面線、沒有超出欄位），存成 `cels\\batch<N>\\<代號>.png`（不要放在 candidate 資料夾）。',
        '2. 跑 `python E:\\stake\\wp\\apps\\HeroSquad英雄小隊\\design\\cels\\build_hero_inbetween_inputs.py <代號> <代號> ...`，它會切出遊戲用的關鍵格、做好 input 圖和提示詞。',
        '3. 照 §1 做中間格。整批（關鍵格＋中間格）一起交給 Claude。',
        '',
        '## 3. 這次可以直接做的',
        '',
        '| 生圖單 | 總張數 | 關鍵 | 編輯輸入圖 |',
        '|---|---|---|---|',
    ]
    for code, kind, total, n, entries, _ in ready:
        lines.append(f'| `{code}` | {total} | {n} | ' + '<br>'.join(describe(e) for e in entries) + ' |')
    lines += ['', '## 4. 關鍵格交了再做的（提示詞已寫好，跑腳本就會產生 input）', '',
              '| 生圖單 | 總張數 | 關鍵 | 編輯輸入圖 |', '|---|---|---|---|']
    for code, kind, total, n, entries, _ in later:
        lines.append(f'| `{code}` | {total} | {n} | ' + '<br>'.join(describe(e) for e in entries) + ' |')
    lines += ['', '## 5. 收圖後（Claude）', '',
              '- 依 `pairs.json` 切回中間欄（比例用左右兩欄量），鎖 32 色、不動部位用關鍵格的點覆蓋，插進圖集；停格表依張數自動換。',
              '- 待機：休息姿勢＋`sway` 的布料點＋1／2 點呼吸組成 12 張；`blink` 的眼睛點貼回休息姿勢。',
              '- 中間格超前、變臉、腳浮起的不用，時間分給前一張（frame-animation 坑 26）。', '']
    SHEET_MD.write_text('\n'.join(lines), encoding='utf-8')
    print(f'{SHEET_MD.name}: ready {len(ready)} sheets / {n_ready} inputs, later {len(later)} sheets / {n_later} inputs')


if __name__ == '__main__':
    main(set(sys.argv[1:]))
