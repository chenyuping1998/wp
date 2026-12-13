"""Fishnet Fatale theme art -> the game's asset files (same names and sizes the game loads; the internal keys and
folder names are the template's: dragonSymbols/, dragonArt/pearl_*).

Source of truth: /Users/stone/stake-engine/new-games/fishnet-fatale/art/2026-12-13-batch1 (symbols/ composited by
tools/build_symbols.py; picks and reasons in 收圖紀錄.md). Replaces design/delft/build_delft_art.py for the files it
writes (that script stays for reference; do not run it here, it would put the Delft art back).

    /Applications/anaconda3/bin/python3 design/fishnet/build_fishnet_art.py [step ...]
    steps: symbols chips flips (default: all)

Interim until the frame-by-frame acts are drawn (C1b, after Stone approved the stills 12-13):
frames/{h1..h4,s}_f2-f7.webp are copies of the new still tiles (the act's motion plays, the drawing does not change),
so no Delft tulip drawing can show; s_open = s.
"""
import json, sys
from pathlib import Path
import numpy as np
import cv2
from PIL import Image

APP = Path(__file__).resolve().parents[2]
B1 = Path('/Users/stone/stake-engine/new-games/fishnet-fatale/art/2026-12-13-batch1')
SPR = APP / 'static/assets/sprites'
SYM, ART = SPR / 'dragonSymbols', SPR / 'dragonArt'
HULLS_PATH = APP / 'design/dragon-symbols-manifest.json'

# chip placement in the 512 sprite: MedusaThrow anchors the sprite at (256, 300) and draws the value on that point;
# DIAL_R (150/512) x 1.32 is its tier rim ring, which then sits just outside the chip's edge.
CHIP_C = (256, 300)
CHIP_R = 190


def hull(im):
    a = np.array(im.getchannel('A')) > 16
    pts = cv2.convexHull(np.argwhere(a)[:, ::-1].astype(np.int32)).reshape(-1, 2)
    return [[float(x), float(y)] for x, y in pts]


def load_json(p):
    return json.loads(p.read_text()) if p.exists() else {}


def save(im, p):
    p.parent.mkdir(parents=True, exist_ok=True)
    if p.suffix == '.webp':
        im.save(p, lossless=True, quality=100, method=6)
    else:
        im.save(p, optimize=True)


def symbols():
    hulls = load_json(HULLS_PATH)
    for n in ('h1', 'h2', 'h3', 'h4', 'l1', 'l2', 'l3', 'l4', 'l5'):
        im = Image.open(B1 / 'symbols' / f'{n}.png').convert('RGBA')
        assert im.size == (512, 462), (n, im.size)
        save(im, SYM / f'{n}.png')
        hulls[n.upper()] = {'hull': hull(im), 'source': f'dragonSymbols/{n}.png'}
        if n.startswith('h'):
            for f in range(2, 8):
                save(im, SYM / 'frames' / f'{n}_f{f}.webp')
    s = Image.open(B1 / 'symbols' / 's.png').convert('RGBA')
    assert s.size == (512, 512), s.size
    box = s.getbbox()
    assert max(box[2] - box[0], box[3] - box[1]) <= 460, box   # Delft 11-26: larger left the cell in the idle lift
    save(s, SYM / 's.png')
    save(s, SYM / 's_open.png')
    for f in range(2, 8):
        save(s, SYM / 'frames' / f's_f{f}.webp')
    hulls['S'] = {'hull': hull(s), 'source': 'dragonSymbols/s.png'}
    HULLS_PATH.write_text(json.dumps(hulls, indent=1) + '\n')
    print('symbols: 9 tiles + s (SCATTER on its ribbon); frames f2-f7 and s_open = the stills until the acts are drawn')


def chip(n):
    """the delivered chip (512, round, centred) moved to CHIP_C at radius CHIP_R"""
    im = Image.open(B1 / 'symbols' / f'{n}.png').convert('RGBA')
    x0, y0, x1, y1 = im.getbbox()
    cx, cy, r = (x0 + x1) / 2, (y0 + y1) / 2, max(x1 - x0, y1 - y0) / 2
    k = CHIP_R / r
    big = im.resize((round(im.width * k), round(im.height * k)), Image.LANCZOS)
    out = Image.new('RGBA', (512, 512))
    out.alpha_composite(big, (round(CHIP_C[0] - cx * k), round(CHIP_C[1] - cy * k)))
    return out


def chips():
    hulls = load_json(HULLS_PATH)
    for n in ('pearl_blank', 'pearl_t1', 'pearl_t2', 'pearl_t3', 'pearl_t4', 'pearl_t5'):
        out = chip(n)
        save(out, ART / f'{n}.png')
        if n == 'pearl_blank':
            hulls['M'] = {'hull': hull(out), 'source': 'dragonArt/pearl_blank.png'}
    HULLS_PATH.write_text(json.dumps(hulls, indent=1) + '\n')
    print(f'chips: blank + 5 tiers, centre {CHIP_C} r {CHIP_R}')


def squash(im, sx):
    """the chip turned edge-on by sx (1 = face on), about its own centre"""
    w = max(2, round(512 * sx))
    out = Image.new('RGBA', (512, 512))
    out.alpha_composite(im.resize((w, 512), Image.LANCZOS), (round(CHIP_C[0] - w * CHIP_C[0] / 512), 0))
    return out


def flips():
    """a landing chip flips to show its tier (the template's bloom: blank -> f2 -> f3 -> tier).
    f2 = the blank chip turned nearly edge-on, f3 = the tier face coming round. Painted chips, only turned."""
    blank = chip('pearl_blank')
    for t in range(1, 6):
        face = chip(f'pearl_t{t}')
        save(squash(blank, 0.22), ART / 'bloom' / f't{t}_f2.png')
        save(squash(face, 0.62), ART / 'bloom' / f't{t}_f3.png')
    print('flips: 5 tiers x f2 (blank edge-on) / f3 (tier face turning in)')


STEPS = {'symbols': symbols, 'chips': chips, 'flips': flips}

if __name__ == '__main__':
    for name in sys.argv[1:] or list(STEPS):
        STEPS[name]()
