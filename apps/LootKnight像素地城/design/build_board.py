"""The board's own art on the dot grid (12-26, Stake: "low quality asset"): the frame round the reels and the cells.

The frame was a ring of flat grey blocks, the cells one flat dark box for every symbol. Now the frame is the door of a vault:
bevelled masonry with chips and moss, a gold moulding with a stud at every reel and row, iron straps, rubies clasped in gold at
the corners, a shield over crossed swords on top and the lock below. The cells are niches let into it: a brick back wall, light
standing in it, a ledge for the symbol to stand on; blue velvet and a gold line for the high symbols, crimson for the special
ones, bare stone for the gems.

    python design/build_board.py [preview.png]

  static/.../hud/board_frame_{mg,fg,sfg}.png     the dungeon's frame, scorched for DEEP DUNGEON, violet for BOSS LAIR
  static/.../hud/board_seams_{fg,sfg}.png        the light in that frame's joints, one colour (BoardFrame.svelte tints it)
  static/.../hud/board_gilt.png                  every dot of gold on it, a step brighter: the flare of a blow
  static/.../cards/card_{H,L,SP}.png             the cells (card_W, the road, is not drawn here)
"""

import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from pixel_kit import METALS, art, ball, colour, emboss, fill, flipped, grown, image, ink, lay, lit, oval, page, poly, replaced, shifted, show  # noqa: E402

ART = Path(__file__).resolve().parents[1] / 'static/assets/sprites/lootKnight'

# the opening is the board, 320 x 210; the housing round it 350 x 238 (constants.ts BOARD_FRAME_ART), and the art reaches MARGIN past that
MARGIN = 14
OW, OH = 320, 210
OX, OY = MARGIN + 15, MARGIN + 14
W, H = OW + 2 * OX, OH + 2 * OY
CX = W // 2

LOOKS = {
    # the masonry's ramp dark to bright, what the joints are drawn in, moss, the enamel, the crest's halves
    'mg': dict(stone='kdDeE', joint='K', moss=('t', 'T', 'n'), gem='ruby', field=('ruby', 'steel')),
    'fg': dict(stone='KpmaA', joint='O', moss=None, gem='ember', field=('ruby', 'ember')),
    'sfg': dict(stone='KkpPv', joint='V', moss=None, gem='violet', field=('violet', 'ruby')),
}


def rect(x0, y0, x1, y1):
    out = np.zeros((H, W), bool)
    out[max(0, y0):max(0, y1), max(0, x0):max(0, x1)] = True
    return out


def block(canvas, joints, box, ramp, face, rng):
    """one stone: bevelled, a corner or two knocked off, worn; its joint goes to `joints`"""
    x0, y0, x1, y1 = box
    where = rect(x0, y0, x1, y1)
    for cx, cy in ((x0, y0), (x1 - 1, y0), (x0, y1 - 1), (x1 - 1, y1 - 1)):
        where[cy, cx] = False
        if rng.random() < 0.3:  # chipped
            sx, sy = (1 if cx == x0 else -1), (1 if cy == y0 else -1)
            where[cy, cx + sx] = where[cy + sy, cx] = False
    METALS['_'] = ramp
    emboss(canvas, where, '_', face)
    inner = where & ~grown(~where)
    noise = rng.random((H, W))
    spots = inner & (noise < 0.055)
    spots |= shifted(spots & (rng.random((H, W)) < 0.6), 1, 0) & inner
    fill(canvas, spots, ramp[max(0, face - 1)])
    fill(canvas, inner & (noise > 0.965), ramp[min(4, face + 1)])
    if rng.random() < 0.34 and x1 - x0 > 12 and y1 - y0 > 6:  # a crack from the edge inwards
        x, y = int(rng.integers(x0 + 4, x1 - 4)), y0 + 1
        for _ in range(int(rng.integers(3, 6))):
            if where[min(H - 1, y), x]:
                canvas[y, x] = colour(ramp[max(0, face - 2)])
                if where[y, x + 1]:
                    canvas[y, x + 1] = colour(ramp[min(4, face + 1)])
            y += 1
            x += int(rng.integers(-1, 2))
    joints |= grown(where, True) & ~where


def masonry(look, rng):
    ramp = look['stone']
    canvas, joints = page(W, H), np.zeros((H, W), bool)
    x0, x1 = OX - 14, OX + OW + 14
    y0, y1 = OY - 13, OY + OH + 13
    # the two level courses: their stones stand out by a dot here and there
    for top in (True, False):
        x = x0
        while x < x1:
            w = int(rng.integers(20, 37))
            if x1 - (x + w) < 16:
                w = x1 - x
            out = int(rng.random() < 0.35)
            a, b = (y0 - out, OY - 5) if top else (OY + OH + 5, y1 + out)
            block(canvas, joints, (x, a, x + w - 1, b), ramp, 2 + int(rng.random() < 0.45), rng)
            x += w
    for left in (True, False):
        y = OY - 4
        while y < OY + OH + 4:
            h = int(rng.integers(17, 29))
            if OY + OH + 4 - (y + h) < 12:
                h = OY + OH + 4 - y
            out = int(rng.random() < 0.35)
            a, b = (x0 - out, OX - 5) if left else (OX + OW + 5, x1 + out)
            block(canvas, joints, (a, y, b, y + h - 1), ramp, 2 + int(rng.random() < 0.45), rng)
            y += h
    band = rect(x0 - 1, y0 - 1, x1 + 1, y1 + 1) & ~rect(OX, OY, OX + OW, OY + OH)
    solid = canvas[..., 3] > 0
    seams = joints & ~solid
    fill(canvas, seams | (band & ~solid), 'K')
    # what glows in the joints of the free games' frames: only between the stones, not round the outside
    between = seams & band & rect(x0 + 1, y0 + 1, x1 - 1, y1 - 1)
    return canvas, between


def moulding(canvas):
    """three dots of gold round the opening, lit along the top of the level rails and the left of the upright ones"""
    ring = rect(OX - 5, OY - 5, OX + OW + 5, OY + OH + 5) & ~rect(OX, OY, OX + OW, OY + OH)
    fill(canvas, ring, 'K')
    for i, letter in enumerate(('W', 'g', 'G')):           # from the opening outwards, above and to the left
        d = i + 2
        fill(canvas, rect(OX - d, OY - d, OX + OW + d, OY - d + 1), letter)
        fill(canvas, rect(OX - d, OY - d, OX - d + 1, OY + OH + d), letter)
    for i, letter in enumerate(('G', 'g', 'w')):           # below and to the right
        d = i + 2
        fill(canvas, rect(OX - d + 1, OY + OH + d - 1, OX + OW + d, OY + OH + d), letter)
        fill(canvas, rect(OX + OW + d - 1, OY - d + 1, OX + OW + d, OY + OH + d), letter)
    # chased: a notch every fourth dot of the middle line
    y, x = np.mgrid[0:H, 0:W]
    middle = (((y == OY - 3) | (y == OY + OH + 2)) & (x % 4 == 0) & (x > OX - 3) & (x < OX + OW + 2)) | (((x == OX - 3) | (x == OX + OW + 2)) & (y % 4 == 0) & (y > OY - 3) & (y < OY + OH + 2))
    fill(canvas, middle, 'W')
    stud = art('.KKKKK.\nKIIGgWK\nKIGGgWK\nKGGggWK\nKGggWwK\nKgWWwwK\n.KKKKK.')
    for i in range(1, 5):
        for y0 in (OY - 7, OY + OH):
            lay(canvas, stud, OX + 64 * i - 3, y0)
        for x0 in (OX - 7, OX + OW):
            lay(canvas, stud, x0, OY + 42 * i - 3)


def strap(canvas, x, y, mirror):
    """an iron strap over the stones of an upright, two gilt nails in it"""
    n = page(13, 21)
    where = poly((21, 13), [(0, 2), (2, 0), (11, 0), (13, 2), (13, 19), (11, 21), (2, 21), (0, 19)])
    emboss(n, where, 'iron', 2)
    fill(n, poly((21, 13), [(3, 9), (10, 9), (10, 12), (3, 12)]), 'd')
    fill(n, poly((21, 13), [(3, 9), (10, 9), (10, 10), (3, 10)]), 'k')
    for at in (2, 13):
        lay(n, art('KKKKK\nKIGgK\nKGgWK\nKgWwK\nKKKKK'), 4, at)
    lay(canvas, ink(np.pad(n, ((1, 1), (1, 1), (0, 0)))), x - 1, y - 1)


def corner(gem):
    """the clasp of the upper left corner: a ruby in a gold collar, an arm along each course ending in a lily"""
    n = 46
    c = 14.5
    arm = 8
    a, b = c - 4.5, c - 4.5 + arm  # the arms lie over the courses of stone
    where = oval((n, n), c, c, 11.5)
    lily = [(c, a), (30, a), (32, a - 2), (35, a - 1.5), (36, a + 1), (44, a + arm / 2), (36, b - 1), (35, b + 1.5), (32, b + 2), (30, b), (c, b)]
    where |= poly((n, n), lily) | poly((n, n), [(y, x) for x, y in lily])
    return where, c, gem


def corners(canvas, gem):
    where, c, _ = corner(gem)
    n = where.shape[0]
    # the art's corner stands MARGIN - 6 in from the canvas's
    at = 6
    for right in (0, 1):
        for low in (0, 1):
            mask = where[:, ::-1] if right else where
            mask = mask[::-1] if low else mask
            x, y = (n - c if right else c), (n - c if low else c)
            out = emboss(page(n, n), mask, 'gold')
            # a groove along the arms, a step down round the collar
            yy, xx = np.mgrid[0:n, 0:n] + 0.5
            d = np.hypot(xx - x, yy - y)
            along = (np.abs(yy - (y - 0.5 if not low else y + 0.5)) < 0.6) & (np.abs(xx - x) > 13) & (np.abs(xx - x) < 24)
            along |= (np.abs(xx - (x - 0.5 if not right else x + 0.5)) < 0.6) & (np.abs(yy - y) > 13) & (np.abs(yy - y) < 24)
            fill(out, along & mask, 'w')
            towards = (-0.6 * (xx - x) - 0.8 * (yy - y)) / np.maximum(d, 1e-6)
            lit(out, (d <= 11.5) & (d > 7.4), np.clip(0.52 + 0.42 * towards * np.cos(np.clip((11.5 - d) / 4.1, 0, 1) * np.pi), 0, 0.999), METALS['gold'])
            fill(out, d <= 7.4, 'K')
            stone_ = METALS[gem]
            ball(out, x, y, 6.5, stone_, dither=0.35)
            # cut: a flat table with its edges, the glint on the upper left one
            table = np.maximum(np.abs(xx - x) * 0.92 + np.abs(yy - y) * 0.38, np.abs(yy - y) * 0.92 + np.abs(xx - x) * 0.38) < 3.4
            fill(out, table, stone_[3])
            fill(out, table & ~shifted(table, 0, 1), stone_[4])
            fill(out, table & ~shifted(table, 0, -1), stone_[2])
            gx, gy = int(x - 4), int(y - 4)
            fill(out, (xx - 0.5 == gx) & (np.abs(yy - 0.5 - gy) < 2), 'I')
            fill(out, (yy - 0.5 == gy) & (np.abs(xx - 0.5 - gx) < 2) & (xx - 0.5 >= gx), 'I')
            lay(canvas, ink(out), W - n - at if right else at, H - n - at if low else at)


def sword(canvas, x0, y0, x1, y1):
    """hilt end x0, y0, point x1, y1"""
    y, x = np.mgrid[0:H, 0:W] + 0.5
    length = np.hypot(x1 - x0, y1 - y0)
    ux, uy = (x1 - x0) / length, (y1 - y0) / length
    u = (x - x0) * ux + (y - y0) * uy
    v = -(x - x0) * uy + (y - y0) * ux
    if ux < 0:
        v = -v  # v grows downwards for both
    out = page(W, H)
    half = np.clip((length - u) * 0.6, 0, 3.0)
    blade = (u > 13) & (u < length) & (np.abs(v) < half)
    fill(out, blade, 's')
    fill(out, blade & (v < 0), 'S')
    fill(out, blade & (v < -1.6), 'I')
    fill(out, blade & (v > 1.6), 'B')
    grip = (u > 3) & (u < 12) & (np.abs(v) < 1.7)
    fill(out, grip, 'w')
    fill(out, grip & (np.floor(u) % 3 == 0), 'm')
    guard = (np.abs(u - 12.5) < 1.9) & (np.abs(v) < 7.5)
    fill(out, guard, 'g')
    fill(out, guard & (u < 12), 'G')
    fill(out, guard & (np.abs(v) > 5.8), 'I')
    pommel = np.hypot(u - 1.6, v) < 2.9
    fill(out, pommel, 'g')
    fill(out, pommel & (v < -0.4), 'I')
    lay(canvas, ink(out), 0, 0)


def crest(canvas, look):
    """a shield over crossed swords, a crown on it"""
    base = OY + 3
    sword(canvas, CX - 46, base - 6, CX + 45, 3)
    sword(canvas, CX + 46, base - 6, CX - 45, 3)
    out = page(W, H)
    rim = poly((H, W), [(CX - 17, 4), (CX - 9, 5.5), (CX, 3), (CX + 9, 5.5), (CX + 17, 4), (CX + 17, 18), (CX + 12, 26), (CX, base + 3), (CX - 12, 26), (CX - 17, 18)])
    emboss(out, rim, 'gold', 2)
    field = rim & ~grown(grown(~rim))
    field &= ~grown(~field)
    y, x = np.mgrid[0:H, 0:W] + 0.5
    a, b = (METALS[name] for name in look['field'])
    fill(out, grown(field) & rim, 'K')
    for part, ramp in ((field & (x < CX), a), (field & (x >= CX), b)):
        fill(out, part, ramp[2])
        fill(out, part & (y < 12) & ((x + y) % 2 < 1), ramp[3])
        fill(out, part & (y < 9), ramp[3])
        fill(out, part & (y > 20), ramp[1])
    # a chevron of gold and a key's bow over it
    chevron = field & (np.abs(y - (15.5 + np.abs(x - CX) * 0.62)) < 2.1)
    fill(out, chevron, 'g')
    fill(out, chevron & ~shifted(chevron, 0, 1), 'I')
    fill(out, chevron & ~shifted(chevron, 0, -1), 'w')
    lay(canvas, ink(out), 0, 0)
    crown = art("""
.K....K....K.
KGK..KGK..KGK
KgGKKGGgKKGgK
KgGGGGGgGGggK
KgGGRGGgRGgWK
KWgggggggggWK
.KKKKKKKKKKK.""")
    lay(canvas, crown, CX - 6, 0)


def lock(canvas):
    """the lock of the vault, on the foot rail"""
    out = page(W, H)
    y0 = OY + OH
    plate = poly((H, W), [(CX - 24, y0 + 4), (CX - 14, y0 + 4), (CX - 11, y0 - 3), (CX + 11, y0 - 3), (CX + 14, y0 + 4), (CX + 24, y0 + 4), (CX + 28, y0 + 9), (CX + 24, y0 + 14), (CX + 13, y0 + 14), (CX + 8, y0 + 21), (CX - 8, y0 + 21), (CX - 13, y0 + 14), (CX - 24, y0 + 14), (CX - 28, y0 + 9)])
    emboss(out, plate, 'gold', 2)
    inner = plate & ~grown(grown(~plate))
    fill(out, inner & ~grown(~inner), 'g')
    fill(out, inner & grown(~inner), 'W')
    y, x = np.mgrid[0:H, 0:W] + 0.5
    # the keyhole
    hole = (np.hypot(x - CX, y - (y0 + 6)) < 3.6) | ((np.abs(x - CX) < 1.2 + (y - y0 - 6) * 0.24) & (y > y0 + 6) & (y < y0 + 16))
    fill(out, grown(hole, True), 'w')
    fill(out, hole, 'K')
    for side in (-1, 1):
        lay(out, art('KKKKK\nKIGgK\nKGgWK\nKgWwK\nKKKKK'), CX + side * 19 - 2, y0 + 7)
    lay(canvas, ink(out), 0, 0)


def mossy(canvas, look, rng):
    if not look['moss']:
        return
    dark, mid, light = look['moss']
    stone = np.zeros((H, W), bool)
    for letter in look['stone'][1:]:
        stone |= (canvas == colour(letter)).all(-1)
    outside = ~rect(OX - 5, OY - 5, OX + OW + 5, OY + OH + 5)
    for x, y, r in ((OX + 88, OY - 12, 6), (OX + 236, OY - 13, 8), (OX + 292, OY - 12, 4), (OX - 13, OY + 78, 6), (OX - 13, OY + 176, 9), (OX + OW + 11, OY + 108, 7), (OX + 40, OY + OH + 8, 7), (OX + 96, OY + OH + 12, 5), (OX + 268, OY + OH + 9, 8), (OX + OW + 13, OY + 40, 4)):
        yy, xx = np.mgrid[0:H, 0:W] + 0.5
        d = np.hypot((xx - x) / 1.6, yy - y) / r + rng.random((H, W)) * 0.5
        patch = (d < 1) & stone & outside
        fill(canvas, patch, mid)
        fill(canvas, patch & ~shifted(patch, 0, 1), light)
        fill(canvas, patch & ~shifted(patch, 0, -1), dark)


def frame(name):
    look = LOOKS[name]
    rng = np.random.default_rng(12)
    canvas, seams = masonry(look, rng)
    if look['joint'] != 'K':
        fill(canvas, seams, look['joint'])
    mossy(canvas, look, rng)
    before = canvas.copy()
    moulding(canvas)
    for y in (OY + 53, OY + 137):
        strap(canvas, OX - 16, y, False)
        strap(canvas, OX + OW + 3, y, True)
    corners(canvas, look['gem'])
    crest(canvas, look)
    lock(canvas)
    # nothing on the cells but the corners', the crest's and the lock's own dots; under the head and the left rail a line of shade
    opening = rect(OX, OY, OX + OW, OY + OH)
    empty = opening & (canvas[..., 3] == 0)
    shade = empty & (shifted(canvas[..., 3] > 0, 0, 2) | shifted(canvas[..., 3] > 0, 2, 0) | shifted(canvas[..., 3] > 0, 0, 1) | shifted(canvas[..., 3] > 0, 1, 0))
    glow = page(W, H)
    fill(glow, seams & (canvas == before).all(-1), 'I')
    canvas[shade] = (0x15, 0x13, 0x21, 128)
    return canvas, glow


# ── the cells ──────────────────────────────────────────────────────────────────────────────────────────────────────
def cell(back, pool, trim=None):
    """`back`: the wall's darkest, its colour, its light edge; `pool`: two steps of light standing on it; `trim`: a line of gold"""
    w, h = 64, 42
    out = page(w, h)
    y, x = np.mgrid[0:h, 0:w]
    fill(out, np.ones((h, w), bool), 'K')
    # the reveal: the thickness of the wall it is let into, dark above and left, catching light on its sill and right cheek
    box = (x >= 1) & (x < w - 1) & (y >= 1) & (y < h - 1)
    fill(out, box, 'd')
    fill(out, box & ((y == 1) | (x == 1)), 'D')
    niche = (x >= 3) & (x < w - 3) & (y >= 3) & (y < h - 3)
    near = np.minimum(x - 3, w - 4 - x) + np.minimum(y - 3, 60)
    niche &= near >= 3  # its upper corners are rounded
    fill(out, grown(niche) & box, 'K')
    fill(out, shifted(niche, 1, 1) & box & ~niche, 'e')
    dark, wall, edge = back
    fill(out, niche, wall)
    # bricks: a course every seven dots, the joints of the next one half a brick on
    course, joint = (y - 4) % 7 == 6, ((x + ((y - 4) // 7 % 2) * 8) % 16 == 3)
    fill(out, niche & (course | joint), dark)
    fill(out, niche & shifted(course, 0, 1) & ~joint & ((x * 7 + y * 3) % 5 < 2), edge)
    # the light: two flat steps with a dithered seam
    cx, cy = 31.5, 19.5
    d = ((x - cx) / 23.0) ** 2 + ((y - cy) / 15.5) ** 2
    checker = (x + y) % 2 == 0
    outer, core = niche & ((d < 0.85) | ((d < 1.1) & checker)), niche & ((d < 0.42) | ((d < 0.6) & checker))
    joints = course | joint
    fill(out, outer, pool[0])
    fill(out, outer & joints & ~core, wall)
    fill(out, core, pool[1])
    # the shade under the arch and down the left cheek
    fill(out, niche & (~shifted(niche, 0, 1) | ~shifted(niche, 1, 0)), 'K')
    fill(out, niche & (~shifted(niche, 0, 2)) & shifted(niche, 0, 1), dark)
    # the ledge it stands on: worn stone, lit along its front
    ledge = niche & (y >= h - 9)
    fill(out, ledge, 'D')
    fill(out, ledge & (y == h - 9), 'd')
    fill(out, ledge & (np.abs(x - cx) < 20) & (y >= h - 8), 'e')
    fill(out, ledge & (np.abs(x - cx) < 23) & (np.abs(x - cx) >= 20) & (y >= h - 8) & checker, 'e')
    fill(out, ledge & (y == h - 4), 'E')
    fill(out, ledge & (x % 19 == 8) & (y > h - 9), 'd')
    if trim:
        line = niche & ~shifted(niche, 0, 1) | niche & ~shifted(niche, 1, 0) | niche & ~shifted(niche, -1, 0)
        fill(out, shifted(line, 0, 0) & (y < h - 9), trim[0])
        fill(out, line & (y < h - 9) & ((x + y) % 9 == 0), trim[1])
        for cx_ in (5, w - 6):
            lay(out, art(f'.{trim[1]}.\n{trim[1]}I{trim[1]}\n.{trim[0]}.'), cx_ - 1, 5)
    return out


CELLS = {
    'L': lambda: cell('Kkd', 'dD'),
    'H': lambda: cell(('k', 'k', 'd'), ('b', 'B'), ('w', 'W')),
    'SP': lambda: cell(('K', 'p', 'P'), ('m', 'M'), ('W', 'g')),
}


def write():
    for name in LOOKS:
        art_, glow = frame(name)
        replaced(ART / f'hud/board_frame_{name}.png', lambda to: image(art_).save(to, optimize=True))
        if LOOKS[name]['joint'] != 'K':
            replaced(ART / f'hud/board_seams_{name}.png', lambda to: image(glow).save(to, optimize=True))
    gilt, flare = frame('mg')[0], page(W, H)
    for letter, brighter in zip('wWgGI', 'WgGII'):
        fill(flare, (gilt == colour(letter)).all(-1), brighter)
    replaced(ART / 'hud/board_gilt.png', lambda to: image(flare).save(to, optimize=True))
    for kind, draw in CELLS.items():
        replaced(ART / f'cards/card_{kind}.png', lambda to: image(draw()).save(to, optimize=True))
    print('board: frames and cells written')


if __name__ == '__main__':
    if len(sys.argv) > 1:
        from PIL import Image
        looks = sys.argv[2].split(',') if len(sys.argv) > 2 else ['mg']
        zoom = 3
        sheet = Image.new('RGB', (W * zoom, H * zoom * len(looks)), (0x29, 0x3C, 0x65))
        code = ['H3', 'L3', 'L2', 'H2', 'H4', 'L4', 'H4', 'H5', 'L4', 'L1', 'L3', 'L2', 'L1', 'L3', 'H1', 'H1', 'L1', 'H4', 'S', 'L2', 'L2', 'H2', 'KILL', 'H3', 'VS']
        for i, name in enumerate(looks):
            art_, glow = frame(name)
            board = Image.new('RGBA', (W, H))
            cells = {k: image(d()) for k, d in CELLS.items()}
            for k, c in enumerate(code):
                x, y = OX + (k % 5) * 64, OY + (k // 5) * 42
                board.paste(cells['L' if c[0] == 'L' else 'H' if c[0] == 'H' else 'SP'], (x, y))
                path = ART / f'symbols/{c}.png'
                if path.exists():
                    s = Image.open(path).convert('RGBA')
                    board.alpha_composite(s, (x + 32 - s.width // 2, y + 21 - s.height // 2))
            board.alpha_composite(Image.fromarray(art_))
            big = board.resize((W * zoom, H * zoom), Image.NEAREST)
            sheet.paste(big, (0, i * H * zoom), big)
        sheet.save(sys.argv[1])
    else:
        write()
