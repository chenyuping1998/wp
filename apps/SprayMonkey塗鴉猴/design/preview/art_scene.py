"""Spray Monkey preview backgrounds, drawn as separate layers so each moving
object can be animated (Blender / SceneLife) on its own.

MG = graffiti alley under an elevated subway (day); FG = rooftop at night.
Keeps WildAlchemy's rule: nothing placed where the cast stands
(MG x > ~1470 below y ~270; FG x > ~1620).
usage: python art_scene.py -> out/scene/<mg|fg>_*.svg/png + out/scene_<mg|fg>.png
"""
import math, os, random, subprocess, sys
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from monkey_svg import svg, p, ell, g, INK

OUT = os.path.join(HERE, 'out', 'scene')
os.makedirs(OUT, exist_ok=True)
W, H = 1920, 1080
R = random.Random(7)


def rect(x, y, w, h, fill, stroke=INK, sw=4, rx=0, extra=''):
    s = f' stroke="{stroke}" stroke-width="{sw}"' if stroke else ''
    return f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{rx}" fill="{fill}"{s} {extra}/>'


# ── MG ─────────────────────────────────────────────────────────────────
def mg_base():
    o = [rect(0, 0, W, H, '#f1dcb4', stroke=None)]
    # far skyline (paper tone)
    x = 0
    while x < W:
        w = R.randint(80, 170); h = R.randint(60, 150)
        o.append(rect(x, 230 - h, w, h + 10, '#e2c497', stroke='#c9a676', sw=3))
        for wy in range(230 - h + 16, 220, 26):
            for wx in range(x + 14, x + w - 14, 24):
                o.append(rect(wx, wy, 10, 14, '#f1dcb4', stroke=None))
        x += w + R.randint(4, 20)
    # brick wall
    o.append(rect(0, 240, W, 670, '#c9744f', stroke=None))
    for row, y in enumerate(range(240, 910, 34)):
        o.append(p(f'M 0 {y} L {W} {y}', 'none', stroke='#a85a3c', sw=3))
        off = 0 if row % 2 else 40
        for bx in range(off, W, 80):
            o.append(p(f'M {bx} {y} L {bx} {y+34}', 'none', stroke='#a85a3c', sw=3))
    for _ in range(90):  # tonal bricks
        bx = R.randrange(0, W // 80) * 80 + R.choice([0, 40]); by = 240 + R.randrange(0, 19) * 34
        o.append(rect(bx + 2, by + 2, 76, 30, R.choice(['#b9654a', '#d68661', '#bf6a49']), stroke=None))
    # faded old mural behind the board edges (big bubble letters, low contrast)
    o.append(f'<g opacity="0.33">'
             + p('M 330 420 C 300 300, 460 280, 480 380 C 520 300, 640 330, 600 450 C 680 470, 650 600, 560 590 '
                 'C 540 680, 380 690, 380 600 C 280 620, 260 480, 330 420 Z', '#f5c04a', sw=8)
             + p('M 1310 360 C 1380 300, 1480 330, 1460 420 C 1540 440, 1520 560, 1440 560 C 1430 640, 1300 650, 1290 570 '
                 'C 1210 560, 1220 420, 1310 360 Z', '#4fb8d8', sw=8)
             + '</g>')
    # wall-base shadow + sidewalk
    o.append(rect(0, 880, W, 30, '#8f4a32', stroke=None))
    o.append(rect(0, 906, W, 174, '#c9c1b2', stroke=None))
    o.append(p(f'M 0 906 L {W} 906', 'none', sw=5))
    o.append(rect(0, 1010, W, 70, '#a9a294', stroke=None))
    o.append(p(f'M 0 1010 L {W} 1010', 'none', sw=4))
    for sx in range(0, W, 220):
        o.append(p(f'M {sx} 906 L {sx-30} 1010', 'none', stroke='#a49c8d', sw=3))
    # elevated track (static part)
    o.append(rect(0, 150, W, 34, '#5f7470'))
    o.append(rect(0, 184, W, 22, '#4b5d5a'))
    for tx in range(0, W, 120):
        o.append(p(f'M {tx} 206 L {tx+60} 236 L {tx+120} 206', 'none', stroke='#4b5d5a', sw=8))
        for rx_ in range(tx + 10, tx + 120, 30):
            o.append(ell(rx_, 167, 3, 3, '#2e3a38', stroke=None))
    for px_ in (260, 980, 1700):  # pillars (behind wall top)
        o.append(rect(px_, 206, 40, 40, '#4b5d5a'))
    return ''.join(o)


def mg_train():
    o = []
    for i, x in enumerate(range(0, 1500, 500)):
        o.append(rect(x, 40, 480, 110, '#d9dee3', rx=14))
        o.append(rect(x, 112, 480, 14, '#e23b3b', stroke=None))
        for wx in range(x + 30, x + 450, 70):
            o.append(rect(wx, 58, 50, 40, '#3a5a8a', sw=3))
        # tags on the cars
        o.append(p(f'M {x+60} 140 C {x+120} 100, {x+180} 150, {x+240} 108 C {x+300} 90, {x+360} 150, {x+420} 112',
                   'none', stroke=['#ff3d8b', '#a6e22e', '#ffd23f'][i], sw=12))
        o.append(rect(x + 470, 76, 30, 20, '#4b5d5a', stroke=None))
    return ''.join(o)


def fire_escape():
    o = []
    for k, y in enumerate((300, 520, 740)):
        o.append(rect(40, y, 300, 14, '#3b3b44'))
        for rx_ in range(46, 340, 22):
            o.append(p(f'M {rx_} {y} L {rx_} {y-60}', 'none', stroke='#3b3b44', sw=5))
        o.append(p(f'M 36 {y-60} L 344 {y-60}', 'none', stroke='#3b3b44', sw=7))
        if k < 2:
            a, b = (60, 320) if k % 2 == 0 else (320, 60)
            o.append(p(f'M {a} {y+14} L {b} {y+220}', 'none', stroke='#3b3b44', sw=12))
            for t in range(1, 9):
                xx = a + (b - a) * t / 9; yy = y + 14 + 206 * t / 9
                o.append(p(f'M {xx-14} {yy} L {xx+14} {yy}', 'none', stroke='#3b3b44', sw=5))
    o.append(rect(360, 340, 140, 170, '#8fb0c8', sw=6))  # window
    o.append(p('M 430 340 L 430 510 M 360 425 L 500 425', 'none', sw=6))
    o.append(rect(352, 510, 156, 18, '#9c8f7c'))
    return ''.join(o)


def flower_pot():  # moves: leaves sway
    return (rect(380, 470, 60, 40, '#c25a2c') + p('M 410 470 C 380 430, 370 420, 384 400', 'none', stroke='#3f8a3a', sw=8)
            + p('M 410 470 C 420 420, 440 410, 448 396', 'none', stroke='#3f8a3a', sw=8)
            + ell(384, 400, 14, 9, '#5fb04a', rot=-30) + ell(448, 396, 14, 9, '#5fb04a', rot=30))


def wire_sneakers():  # swings from the wire (pivot at the wire)
    return (p('M 1200 40 C 1400 120, 1600 110, 1920 60', 'none', stroke='#2b2b33', sw=5)
            + p('M 1500 106 L 1478 190 M 1500 106 L 1528 186', 'none', stroke='#f3efe6', sw=4)
            + p('M 1450 186 C 1450 172, 1486 170, 1492 186 L 1500 206 L 1446 210 Z', '#e23b3b')
            + p('M 1446 210 L 1500 206', 'none', stroke='#ffffff', sw=6)
            + p('M 1506 184 C 1506 170, 1542 168, 1548 184 L 1556 204 L 1502 208 Z', '#2ec4e6')
            + p('M 1502 208 L 1556 204', 'none', stroke='#ffffff', sw=6))


def pigeons():
    o = []
    for x, y, f in ((1260, 72, 1), (1320, 84, -1), (720, 136, 1)):
        o.append(g(ell(0, 0, 22, 15, '#8a8f9e') + ell(-18, -12, 10, 10, '#8a8f9e') + p('M -28 -12 L -36 -9 L -28 -7 Z', '#f2b632', sw=2)
                   + ell(-20, -14, 2, 2, INK, stroke=None) + p('M 12 -4 C 20 -2, 30 2, 34 8', 'none', stroke='#6c7180', sw=6)
                   + p('M -4 14 L -4 22 M 6 14 L 6 22', 'none', sw=3), f'translate({x} {y}) scale({f} 1)'))
    return ''.join(o)


def street_left():
    o = []
    # trash can + lid (lid rattles)
    o.append(rect(380, 820, 110, 140, '#8d9aa0', rx=6))
    for lx in range(398, 480, 22):
        o.append(p(f'M {lx} 830 L {lx} 950', 'none', stroke='#6d7a80', sw=4))
    o.append(p('M 370 822 C 380 790, 490 790, 500 822 Z', '#a7b3b8'))
    # hydrant
    o.append(rect(220, 880, 60, 80, '#d8452e', rx=10) + ell(250, 876, 34, 14, '#b5361f') + ell(250, 862, 18, 14, '#d8452e')
             + rect(204, 900, 92, 22, '#b5361f', rx=8))
    # paint cans on the ground
    for x, c in ((540, '#ffd23f'), (580, '#2ec4e6'), (1180, '#ff3d8b')):
        o.append(rect(x, 950, 30, 44, c, rx=4) + rect(x + 6, 940, 18, 12, '#cfd3d8', sw=3))
    return ''.join(o)


def lamp():  # lamp head flickers, sits above the cast band
    return (rect(1840, 120, 18, 200, '#2b2b33', stroke=None) + p('M 1849 130 C 1849 90, 1800 80, 1770 96', 'none', stroke='#2b2b33', sw=10)
            + p('M 1740 96 L 1800 96 L 1788 120 L 1752 120 Z', '#2b2b33') + ell(1770, 124, 16, 6, '#ffe58a'))


def steam():  # vent steam (Blender plume later)
    return ''.join(ell(900 + i * 6, 1000 - i * 26, 30 + i * 6, 18 + i * 4, '#ffffff', stroke=None) for i in range(5)).replace('fill="#ffffff"', 'fill="#ffffff" opacity="0.35"')


# ── FG ─────────────────────────────────────────────────────────────────
def fg_base():
    o = ['<defs><linearGradient id="sky" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#241d45"/>'
         '<stop offset="0.7" stop-color="#5a3d78"/><stop offset="1" stop-color="#b65a7a"/></linearGradient></defs>',
         rect(0, 0, W, H, 'url(#sky)', stroke=None)]
    for _ in range(80):
        o.append(ell(R.randrange(W), R.randrange(560), 1.6, 1.6, '#fff3d6', stroke=None))
    x = 0
    while x < W:  # skyline
        w = R.randint(90, 190); h = R.randint(200, 420)
        o.append(rect(x, 860 - h, w, h, '#2e2550', stroke='#1b1533', sw=4))
        for wy in range(860 - h + 20, 840, 30):
            for wx in range(x + 14, x + w - 14, 26):
                if R.random() < 0.35:
                    o.append(rect(wx, wy, 12, 16, '#ffd36b', stroke=None))
        x += w + R.randint(0, 14)
    o.append(rect(0, 860, W, 220, '#4a3f5e', stroke=None))  # roof
    o.append(rect(0, 860, W, 40, '#5e5276', sw=5))
    for tx in range(0, W, 160):
        o.append(p(f'M {tx} 900 L {tx} 1080', 'none', stroke='#3c3350', sw=4))
    return ''.join(o)


def moon():
    return ell(1500, 170, 70, 70, '#fff1c4') + ell(1478, 150, 12, 10, '#efdca2', stroke=None) + ell(1522, 196, 9, 8, '#efdca2', stroke=None)


def billboard():  # neon flicker
    return (rect(120, 300, 520, 260, '#1d1834', sw=6) + rect(150, 560, 16, 300, '#2b2b33', stroke=None) + rect(594, 560, 16, 300, '#2b2b33', stroke=None)
            + f'<text x="380" y="470" text-anchor="middle" font-family="Impact, Arial Black" font-size="130" fill="none" stroke="#ff3d8b" stroke-width="12" opacity="0.35">SPRAY</text>'
            + f'<text x="380" y="470" text-anchor="middle" font-family="Impact, Arial Black" font-size="130" fill="none" stroke="#ffd3ea" stroke-width="5">SPRAY</text>')


def water_tower():
    return (rect(1300, 560, 220, 200, '#7a5a3a', rx=10) + p('M 1290 562 L 1410 470 L 1530 562 Z', '#5e4430')
            + ''.join(p(f'M 1300 {y} L 1520 {y}', 'none', stroke='#5e4430', sw=5) for y in (610, 670, 720))
            + p('M 1320 760 L 1310 860 M 1500 760 L 1510 860 M 1320 800 L 1500 760 M 1500 800 L 1320 760', 'none', stroke='#2b2b33', sw=8))


def antenna():
    return p('M 900 860 L 900 600 M 870 660 L 930 660 M 880 630 L 920 630', 'none', stroke='#2b2b33', sw=7) + ell(900, 596, 9, 9, '#ff4040')


def boombox():
    return (rect(1080, 900, 200, 110, '#2b2b33', rx=10) + ell(1130, 960, 32, 32, '#555a66') + ell(1230, 960, 32, 32, '#555a66')
            + ell(1130, 960, 14, 14, '#ff3d8b') + ell(1230, 960, 14, 14, '#ff3d8b') + rect(1160, 912, 40, 16, '#ffd23f', sw=3)
            + p('M 1100 900 C 1100 860, 1260 860, 1260 900', 'none', stroke='#2b2b33', sw=10))


LAYERS = {
    'mg': [('base', mg_base), ('train', mg_train), ('fire_escape', fire_escape), ('flower_pot', flower_pot),
           ('wire_sneakers', wire_sneakers), ('pigeons', pigeons), ('street', street_left), ('lamp', lamp), ('steam', steam)],
    'fg': [('base', fg_base), ('moon', moon), ('billboard', billboard), ('water_tower', water_tower),
           ('antenna', antenna), ('boombox', boombox)],
}

if __name__ == '__main__':
    for sc, layers in LAYERS.items():
        for name, fn in layers:
            open(os.path.join(OUT, f'{sc}_{name}.svg'), 'w', encoding='utf-8').write(svg(W, H, fn()))
    subprocess.run(['node', os.path.join(HERE, 'render_svg.mjs'), OUT], check=True)
    for sc, layers in LAYERS.items():
        im = Image.new('RGBA', (W, H))
        for name, _ in layers:
            im.alpha_composite(Image.open(os.path.join(OUT, f'{sc}_{name}.png')).convert('RGBA'))
        im.save(os.path.join(HERE, 'out', f'scene_{sc}.png'))
