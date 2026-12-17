"""Spray Monkey preview symbols (256 px cards, WildAlchemy's card layout).

H1-H4 crew portraits, W = the same portrait sprayed gold with a WILD tag,
L1-L4 spray glyphs on concrete, S = subway badge.
usage: python art_symbols.py  -> out/symbols/*.svg (+ W post-process after render)
"""
import os, subprocess, sys
import numpy as np
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from monkey_svg import head, svg, p, ell, g, INK

OUT = os.path.join(HERE, 'out', 'symbols')
os.makedirs(OUT, exist_ok=True)
CREAM = '#f3e6c8'


def card(bg, inner):
    return (f'<rect x="4" y="4" width="248" height="248" rx="6" fill="{CREAM}" stroke="#8a6a3a" stroke-width="4"/>'
            f'<rect x="16" y="16" width="224" height="224" fill="{bg}" stroke="{INK}" stroke-width="4"/>'
            f'<clipPath id="c"><rect x="18" y="18" width="220" height="220"/></clipPath>'
            f'<g clip-path="url(#c)">{inner}</g>')


def shoulders(color, shade, extra=''):
    return (p('M 30 262 C 34 214, 70 190, 128 186 C 186 190, 226 214, 232 262 Z', color)
            + p('M 186 196 C 214 210, 228 232, 232 262 L 200 262 C 204 236, 198 214, 186 196 Z', shade, stroke=None)
            + extra)


def cap(color='#2f6fd1', brim='#1f4f9e'):
    return (p('M 52 76 C 52 26, 120 6, 180 18 C 222 28, 236 64, 226 92 Z', color)
            + p('M 60 74 C 30 70, 4 80, 2 92 C 30 96, 60 92, 84 84 Z', brim)
            + p('M 140 10 L 146 20', 'none', sw=4) + ell(140, 12, 6, 4, brim, sw=3)
            + p('M 120 40 C 140 30, 170 34, 182 46', 'none', stroke='#ffffff', sw=6))


def bandana(color='#ff3d8b'):
    return (p('M 54 70 C 100 50, 190 52, 230 82 L 226 100 C 186 76, 104 72, 50 92 Z', color)
            + ''.join(ell(x, 78 + (x - 60) * 0.08, 3, 3, '#ffffff', stroke=None) for x in range(70, 220, 22))
            + p('M 222 90 L 248 76 L 244 104 Z', color, sw=4) + p('M 222 92 L 250 110 L 236 118 Z', color, sw=4))


def headphones():
    return (p('M 70 70 C 80 10, 200 0, 222 70', 'none', stroke='#2b2b33', sw=12)
            + ell(208, 112, 20, 28, '#e23b3b') + ell(208, 112, 9, 15, '#2b2b33', stroke=None))


def portrait(bg, coat, coat_shade, hat, extra='', fur='#7a4a2a', fur_shade='#5c3520', old=False, smudge=None, ex2=''):
    h = head('idle', fur=fur, fur_shade=fur_shade, hat=None, old=old, smudge=smudge)
    return card(bg, shoulders(coat, coat_shade, extra)
                + g(h + hat, 'translate(40 20) scale(0.78)') + ex2)


CHAIN = ''.join(ell(70 + i * 12, 214 + abs(i - 6) * -2 + 12, 6, 5, '#f2c230', sw=2.5) for i in range(13))
BOOK = (p('M 60 262 L 70 196 L 150 206 L 146 262 Z', '#2b2b33') + p('M 70 196 L 150 206', 'none', stroke='#ff3d8b', sw=5)
        + p('M 84 218 C 100 210, 116 226, 132 216', 'none', stroke='#a6e22e', sw=5))
OVERALL = (p('M 82 262 L 86 210 L 176 210 L 180 262 Z', '#3a5fa8') + ell(98, 222, 6, 6, '#f2c230', sw=3)
           + ell(164, 222, 6, 6, '#f2c230', sw=3))

PORTRAITS = {
    'h1': portrait('#2f4f8a', '#f08a2c', '#c86a1a', cap(), extra=CHAIN),
    'h2': portrait('#3d7a52', '#ff7aa8', '#d9567f', bandana(), fur='#9a6232', fur_shade='#7a4a24', smudge='#2ec4e6',
                   extra=p('M 70 214 C 90 236, 170 236, 190 214', 'none', stroke='#2b2b33', sw=10)),
    'h3': portrait('#9a7a2a', '#3a4c69', '#2a3850', g(__import__('monkey_svg').beanie(), 'translate(0 -12)'), extra=BOOK, old=True),
    'h4': portrait('#8a2f2a', '#e9e3d6', '#c9c1b0', headphones(), extra=OVERALL, fur='#5c3a24', fur_shade='#40261a'),
}


def spray_glyph(d, color, fill='none'):
    blur = f'<filter id="o" x="-30%" y="-30%" width="160%" height="160%"><feGaussianBlur stdDeviation="6"/></filter>'
    return (blur + f'<path d="{d}" fill="{fill if fill == "none" else color}" stroke="{color}" stroke-width="26" stroke-linejoin="round" stroke-linecap="round" opacity="0.35" filter="url(#o)"/>'
            + f'<path d="{d}" fill="{fill if fill == "none" else color}" stroke="{color}" stroke-width="15" stroke-linejoin="round" stroke-linecap="round"/>')


def drips(color, xs):
    return ''.join(f'<rect x="{x-4}" y="{y}" width="8" height="{l}" rx="4" fill="{color}"/>' + ell(x, y + l, 5.5, 6, color, stroke=None)
                   for x, y, l in xs)


def concrete(inner):
    tex = ''.join(ell(30 + (i * 53) % 200, 30 + (i * 37) % 200, 2, 1.5, '#4a4644', stroke=None) for i in range(40))
    return (f'<rect x="4" y="4" width="248" height="248" rx="6" fill="#6b5a40" stroke="#4b3a22" stroke-width="4"/>'
            f'<rect x="16" y="16" width="224" height="224" fill="#3b3836" stroke="#2a2422" stroke-width="4"/>{tex}{inner}')


GLYPHS = {
    'l1': concrete(spray_glyph('M 62 170 L 54 92 L 96 124 L 128 74 L 160 124 L 202 92 L 194 170 Z', '#f2b632')
                   + drips('#f2b632', [(86, 176, 22), (170, 176, 34)])),
    'l2': concrete(spray_glyph('M 144 52 L 84 136 L 128 136 L 106 206 L 176 112 L 132 112 Z', '#e8503a', fill='solid')
                   + drips('#e8503a', [(112, 204, 18)])),
    'l3': concrete(spray_glyph('M 128 52 L 148 104 L 204 106 L 160 140 L 176 196 L 128 164 L 80 196 L 96 140 L 52 106 L 108 104 Z', '#3fb0e8')
                   + drips('#3fb0e8', [(82, 200, 20), (176, 200, 28)])),
    'l4': concrete(spray_glyph('M 128 64 m -62 0 a 62 62 0 1 0 124 0 a 62 62 0 1 0 -124 0', '#7cc84a', 'none').replace('M 128 64 m', 'M 128 128 m')
                   + spray_glyph('M 100 116 L 100 120 M 156 116 L 156 120 M 96 146 C 112 166, 144 166, 160 146', '#7cc84a')
                   + drips('#7cc84a', [(92, 178, 26), (164, 176, 18)])),
}

TRAIN = (p('M 74 92 C 74 70, 182 70, 182 92 L 186 196 L 70 196 Z', '#d8dde3')
         + p('M 86 98 L 170 98 L 168 140 L 88 140 Z', '#2b3f66', sw=4)
         + p('M 92 104 L 120 104 L 118 134 L 94 134 Z', '#5b86c8', stroke=None)
         + ell(96, 166, 10, 10, '#ffd23f') + ell(160, 166, 10, 10, '#ffd23f')
         + p('M 110 160 L 146 160 L 146 176 L 110 176 Z', '#e23b3b', sw=4)
         + p('M 72 150 C 100 144, 156 144, 184 150', 'none', stroke='#ff3d8b', sw=6)
         + p('M 64 196 L 192 196 L 200 212 L 56 212 Z', '#4b4b55'))
STARBURST = 'M ' + ' L '.join(
    f'{128 + (112 if i % 2 == 0 else 92) * __import__("math").cos(i * 3.14159 / 16):.1f} {128 + (112 if i % 2 == 0 else 92) * __import__("math").sin(i * 3.14159 / 16):.1f}'
    for i in range(32)) + ' Z'
SCATTER = (p(STARBURST, '#e2a52a', sw=4)
           + ell(128, 124, 82, 82, '#1f2a4a', sw=6)
           + '<clipPath id="b"><circle cx="128" cy="124" r="79"/></clipPath>'
           + f'<g clip-path="url(#b)">{p("M 40 170 L 40 120 L 66 120 L 66 96 L 92 96 L 92 140 L 170 140 L 170 108 L 200 108 L 200 170 Z", "#2c3a62", stroke=None)}{TRAIN}</g>'
           + ell(96, 70, 3, 3, '#ffffff', stroke=None) + ell(170, 64, 2.5, 2.5, '#ffffff', stroke=None)
           + p('M 30 196 L 226 196 L 236 230 L 20 230 Z', '#c8342c', sw=5)
           + f'<text x="128" y="223" text-anchor="middle" font-family="Impact, Arial Black" font-size="30" fill="#fff3d6" stroke="{INK}" stroke-width="1.5" letter-spacing="2">SCATTER</text>')

WILD_TAG = (p('M 22 186 L 234 180 L 238 236 L 18 240 Z', '#2b1d18', sw=0, stroke=None)
            + f'<text x="128" y="230" text-anchor="middle" font-family="Impact, Arial Black" font-size="54" fill="#ffffff" stroke="#2b1d18" stroke-width="10" paint-order="stroke" letter-spacing="3" transform="rotate(-3 128 214)">WILD</text>'
            + f'<text x="128" y="230" text-anchor="middle" font-family="Impact, Arial Black" font-size="54" fill="#ff3d8b" letter-spacing="3" transform="rotate(-3 128 214) translate(3 -3)" opacity="0.0">WILD</text>'
            + drips('#ffffff', [(70, 228, 14), (150, 230, 20), (196, 226, 10)]))


def gold_map(png, out):
    im = Image.open(png).convert('RGBA')
    a = np.array(im).astype(float)
    lum = (0.3 * a[..., 0] + 0.59 * a[..., 1] + 0.11 * a[..., 2]) / 255
    lo, hi = np.array([150, 92, 20.0]), np.array([255, 238, 150.0])
    rgb = lo + (hi - lo) * np.clip(lum * 1.3, 0, 1)[..., None]
    rgb = np.where((lum < 0.2)[..., None], np.array([60, 34, 14.0]), rgb)
    a[..., :3] = rgb
    Image.fromarray(a.astype(np.uint8)).save(out)


if __name__ == '__main__':
    for k, body in {**PORTRAITS, **GLYPHS, 's': SCATTER}.items():
        open(os.path.join(OUT, k + '.svg'), 'w', encoding='utf-8').write(svg(256, 256, body))
    for k in PORTRAITS:
        open(os.path.join(OUT, 'wtag_' + k + '.svg'), 'w', encoding='utf-8').write(svg(256, 256, WILD_TAG))
    subprocess.run(['node', os.path.join(HERE, 'render_svg.mjs'), OUT], check=True)
    for k in PORTRAITS:
        gold_map(os.path.join(OUT, k + '.png'), os.path.join(OUT, 'w_' + k + '.png'))
        w = Image.open(os.path.join(OUT, 'w_' + k + '.png'))
        w.alpha_composite(Image.open(os.path.join(OUT, 'wtag_' + k + '.png')))
        w.save(os.path.join(OUT, 'w_' + k + '.png'))
    order = ['h1', 'h2', 'h3', 'h4', 'l1', 'l2', 'l3', 'l4', 's', 'w_h1', 'w_h2', 'w_h3', 'w_h4']
    sheet = Image.new('RGBA', (256 * 7, 256 * 2), (40, 40, 40, 255))
    for i, k in enumerate(order):
        sheet.alpha_composite(Image.open(os.path.join(OUT, k + '.png')), ((i % 7) * 256, (i // 7) * 256))
    sheet.save(os.path.join(HERE, 'out', 'symbols_sheet.png'))
