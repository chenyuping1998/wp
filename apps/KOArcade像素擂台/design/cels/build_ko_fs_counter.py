"""KO Arcade 12-19 上機回饋 #3: the free-spins counter was a plain navy box. Redrawn as an arcade-cabinet plate in the
logo's palette, 124x121 art px, saved x4 (496x484, same size as before):
  - a marquee header (rows 3-33) in plum with a chase of bulbs along its top and two rivets — the feature name
    sits on it (FreeSpinCounter: y 0.185)
  - a scanline screen (rows 40-111) inside a pink neon line — the n / N count sits on it (y 0.62)
  - ink outline with chamfered corners, a cyan neon rim, corner rivets, a gold rail between header and screen"""
from pathlib import Path
from PIL import Image

ROOT = Path(__file__).resolve().parents[2]
W, H = 124, 121
INK = (21, 2, 28, 255); DEEP = (37, 5, 42, 255); PLUM = (96, 15, 62, 255); PLUM_HI = (130, 28, 84, 255)
GOLD = (252, 169, 18, 255); GOLD_DK = (168, 96, 14, 255); CREAM = (252, 209, 172, 255)
CYAN = (53, 244, 245, 255); TEAL = (25, 122, 136, 255); PINK = (249, 101, 197, 255); PINK_DK = (240, 61, 138, 255)
SCREEN = (24, 16, 52, 255); SCREEN_HI = (32, 24, 66, 255); GRAY = (116, 104, 132, 255); GRAY_HI = (189, 171, 198, 255)

im = Image.new('RGBA', (W, H), (0, 0, 0, 0))
px = im.load()

def rect(x0, y0, x1, y1, c):
    for x in range(x0, x1 + 1):
        for y in range(y0, y1 + 1):
            px[x, y] = c

def chamfer_rect(x0, y0, x1, y1, c, cut):
    for y in range(y0, y1 + 1):
        d = max(0, cut - (y - y0), cut - (y1 - y))
        for x in range(x0 + d, x1 - d + 1):
            px[x, y] = c

# body: ink outline, cyan rim, deep fill
chamfer_rect(0, 0, W - 1, H - 1, INK, 4)
chamfer_rect(1, 1, W - 2, H - 2, CYAN, 4)
chamfer_rect(2, 2, W - 3, H - 3, TEAL, 4)
chamfer_rect(3, 3, W - 4, H - 4, DEEP, 4)
# marquee header
chamfer_rect(5, 5, W - 6, 33, INK, 3)
chamfer_rect(6, 6, W - 7, 32, PLUM, 3)
rect(8, 9, W - 9, 9, PLUM_HI)
# bulbs along the header's top: 2x2, gold / cream alternating, every 6 px
for i, x in enumerate(range(10, W - 11, 6)):
    c = GOLD if i % 2 == 0 else CREAM
    rect(x, 6, x + 1, 7, c)
# header bottom: gold rail with darker underside
rect(5, 34, W - 6, 35, GOLD)
rect(5, 36, W - 6, 36, GOLD_DK)
# screen: pink neon line, scanlines
rect(7, 39, W - 8, 112, INK)
rect(8, 40, W - 9, 111, PINK)
rect(9, 41, W - 10, 110, PINK_DK)
rect(10, 42, W - 11, 109, SCREEN)
for y in range(43, 109, 2):
    rect(11, y, W - 12, y, SCREEN_HI)
# screen glare in the top-left corner
for k in range(6):
    rect(12 + k, 44, 12 + k, 44, (60, 52, 100, 255))
rect(12, 45, 12, 48, (60, 52, 100, 255))
# rivets: corners of the body and the header ends
def rivet(x, y):
    rect(x, y, x + 1, y + 1, GRAY)
    px[x, y] = GRAY_HI
    px[x + 1, y + 1] = INK
for x, y in ((4, 114), (W - 6, 114), (8, 18), (W - 10, 18)):
    rivet(x, y)
# little side chevrons on the screen edge (arcade "→ ←")
for k in range(3):
    px[4 + k, 70 + k] = CYAN; px[4 + k, 76 - k] = CYAN
    px[W - 5 - k, 70 + k] = CYAN; px[W - 5 - k, 76 - k] = CYAN

im.resize((W * 4, H * 4), Image.NEAREST).save(ROOT / 'static/assets/sprites/koArcade/hud/fs_counter.png')
big = Image.new('RGBA', (W * 4, H * 4), (30, 30, 50, 255)); big.alpha_composite(im.resize((W * 4, H * 4), Image.NEAREST))
big.save('D:/stake-tmp/ko/fsc_new.png')
print('ok')
