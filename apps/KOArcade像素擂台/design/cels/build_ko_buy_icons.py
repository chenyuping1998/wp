"""KO Arcade 12-19 上機回饋 #7: the buy icon (ui/buy_fist.png, a 32 px blob of a glove) read as too plain. Rebuilt from
the logo's own glove (hud/logo_glove.png, 66x52 art px, cut from the logo — the game's best-drawn glove) on an
84x84 art-px canvas, saved x2 nearest (168x168):
  buy_fist.png       the glove punching right, three ink-and-cream speed lines trailing it, a soft pink impact
                     arc ahead of the knuckles
  buy_fist_bolt.png  the same glove with a gold lightning bolt crossing behind it (the SUPER / ULTRA buys)"""
from pathlib import Path
from PIL import Image

ROOT = Path(__file__).resolve().parents[2]
UI = ROOT / 'static/assets/sprites/koArcade/ui'
glove = Image.open(ROOT / 'static/assets/sprites/koArcade/hud/logo_glove.png').convert('RGBA')
# only the round glove: drop the cuff bracket, and the sign colours reachable from outside the glove's rim
# (flood from the edges, so the glove's own cream highlight stays); the cuff is drawn fresh below
_g = glove.load()
SIGN = {(37, 5, 42), (108, 26, 45), (96, 15, 62), (252, 209, 172), (252, 169, 18)}
for _x in range(glove.width):
    for _y in range(glove.height):
        if (_x - 41) ** 2 + (_y - 25) ** 2 > 27 ** 2:
            _g[_x, _y] = (0, 0, 0, 0)
# the bracket and the sign behind it sit left of x 20 (the new cuff covers that end); further right the ring
# closes the glove, and only the corners outside the circle are sign
for _x in range(glove.width):
    for _y in range(glove.height):
        if _x < 20 and _g[_x, _y][:3] in SIGN | {(21, 2, 28), (116, 104, 132), (87, 73, 99), (70, 58, 84), (189, 171, 198), (53, 40, 64), (146, 131, 156)}:
            _g[_x, _y] = (0, 0, 0, 0)
INK = (21, 2, 28, 255); CREAM = (252, 209, 172, 255); PINK = (249, 101, 197, 255)
GOLD = (252, 169, 18, 255); GOLD_DK = (168, 96, 14, 255); GOLD_HI = (255, 238, 150, 255)
N = 84

def rect(px, x0, y0, x1, y1, c):
    for x in range(x0, x1 + 1):
        for y in range(y0, y1 + 1):
            px[x, y] = c

def speed_lines(px):
    for y, x0, x1 in ((30, 2, 13), (40, 0, 11), (50, 3, 12)):
        rect(px, x0, y - 1, x1 + 1, y + 1, INK)
        rect(px, x0 + 1, y, x1, y, CREAM)

def impact(px):
    # a short pink arc ahead of the knuckles, two pixels thick, ink-backed
    pts = [(78, 16), (79, 18), (80, 21), (81, 24), (81, 27), (81, 30), (81, 33), (81, 36), (81, 39), (80, 42), (79, 45), (78, 47)]
    for x, y in pts:
        rect(px, x - 1, y - 1, min(N - 1, x + 1), y + 1, INK)
    for x, y in pts:
        px[x, y] = PINK

def bolt(px):
    # a chunky zig-zag from top-right to bottom-left, behind the glove
    poly = [(30, 0), (46, 0), (34, 26), (48, 26), (8, 83), (20, 40), (6, 40)]
    from PIL import ImageDraw
    layer = Image.new('RGBA', (N, N), (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    d.polygon(poly, fill=INK)
    inner = [(32, 3), (42, 3), (30, 29), (43, 29), (14, 72), (24, 37), (11, 37)]
    d.polygon(inner, fill=GOLD_HI)
    d.line([(34, 5), (27, 20)], fill=(255, 255, 255, 255), width=1)
    d.line([(22, 40), (18, 54)], fill=GOLD_DK, width=1)
    return layer

for name, with_bolt in (('buy_fist.png', False), ('buy_fist_bolt.png', True)):
    canvas = Image.new('RGBA', (N, N), (0, 0, 0, 0))
    if with_bolt:
        canvas.alpha_composite(bolt(canvas.load()))
    px = canvas.load()
    speed_lines(px)
    # the wrist cuff: ink-outlined red band with a cream stripe, then the glove over its end
    gy = (N - glove.height) // 2 - 2
    rect(px, 15, gy + 14, 31, gy + 40, INK)
    rect(px, 16, gy + 15, 30, gy + 39, (162, 1, 27, 255))
    rect(px, 16, gy + 15, 30, gy + 17, (212, 29, 16, 255))
    rect(px, 20, gy + 15, 22, gy + 39, CREAM)
    rect(px, 16, gy + 36, 30, gy + 39, (96, 15, 62, 255))
    # the glove, nudged right of centre so the trail has room
    canvas.alpha_composite(glove, (14, gy))
    px = canvas.load()
    impact(px)
    canvas.resize((N * 2, N * 2), Image.NEAREST).save(UI / name)
    bg = Image.new('RGBA', (N * 4, N * 4), (252, 169, 18, 255)); bg.alpha_composite(canvas.resize((N * 4, N * 4), Image.NEAREST))
    bg.save(f'D:/stake-tmp/ko/new_{name}')
print('ok')
