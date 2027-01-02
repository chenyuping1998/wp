# Fang Frenzy low symbols v2 (A K Q J 10), 2026-11-28.
#
# v1 was dark navy letters on a dark lilac card: low contrast at 118 px and flat next to the
# painted high symbols. v2 keeps every SHAPE exactly (the letter alphas and the plate outline
# are what lowLetters.ts and the Blender low act were measured on) and repaints the surfaces
# with the UI v2 materials (build_fang_ui_v2.py): curtain velvet, moon-bezel silver, gem-cut
# letters lit from the moon window. Each letter has its own hue so it reads by colour first.
#   writes fangSymbols/l{n}_v2.webp, l{n}_letter_v2.webp, l{n}_plate_v2.webp (v1 PNGs kept)
#   and repoints src/game/assets.ts; with --parts DIR also writes l{n}_letter/_plate.png into
#   DIR for render_acts.py.
import os, re, sys
import numpy as np
from PIL import Image
sys.path.insert(0, os.path.dirname(__file__))
from build_fang_ui_v2 import ROOT, SP, arr, img, hexc, blur, velvet, bevel_metal, comp

SYM = os.path.join(SP, 'fangSymbols')
# top, middle, deep (gem gradient) and the velvet tint behind it
LOWS = {
    'l1': ('#ffe1e7', '#ee4a68', '#6e0c22', '#3a0c1c'),   # A  ruby
    'l2': ('#e8fcff', '#5fcbdc', '#164e60', '#0c2630'),   # K  frost
    'l3': ('#f5e6ff', '#b47ce6', '#43206e', '#22103a'),   # Q  amethyst
    'l4': ('#fff6cf', '#ffcf45', '#8a520c', '#2e1c08'),   # J  moon gold
    'l5': ('#efffd6', '#9fd65c', '#2f5e16', '#132610'),   # 10 garlic green
}

def alpha(name):
    return arr(Image.open(os.path.join(SYM, name + '.png')).convert('RGBA'))[..., 3]

def dilate(m, r):
    return np.clip((blur(m, r) - .12) * 4, 0, 1)

def erode(m, r):
    return 1 - dilate(1 - m, r)

def paint_plate(name):
    m = alpha(name + '_plate'); h, w = m.shape
    tint = LOWS[name][3]
    vel = velvet(w, h, '#07040b', tint, gain=1.5)
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    # moonlight from the upper left, a darker pocket bottom right
    g = np.clip(1 - np.hypot(xx - 40, yy - 30) / 300, 0, 1) ** 1.5
    vel[..., :3] = np.clip(vel[..., :3] * (.7 + .7 * g[..., None]) + g[..., None] * hexc('#9bcbd7') * .06, 0, 1)
    vel[..., 3] = m
    inner = erode(m, 9)
    sh = np.clip(blur(1 - inner, 7) * inner * 1.4, 0, .8)
    out = comp(vel, np.dstack([np.zeros((h, w, 3), np.float32), sh]))
    rim = np.clip(m - inner, 0, 1)
    out = comp(out, bevel_metal(rim, 3.2))
    out[..., 3] = m
    return out

def paint_letter(name):
    m = alpha(name + '_letter'); h, w = m.shape
    top, mid, deep, _ = LOWS[name]
    ys = np.nonzero(m.max(1) > .5)[0]; y0, y1 = ys.min(), ys.max()
    t = np.clip((np.arange(h, dtype=np.float32) - y0) / max(1, y1 - y0), 0, 1)[:, None, None]
    c0, c1, c2 = hexc(top), hexc(mid), hexc(deep)
    grad = np.where(t < .5, c0 + (c1 - c0) * (t * 2), c1 + (c2 - c1) * (t * 2 - 1)) * np.ones((1, w, 1))
    # bevelled faces: a gem catches the window light on its upper-left facets
    face = bevel_metal(m, 4.5, '#000000', '#808080', '#ffffff', spec=.9)[..., :3].mean(2, keepdims=True)
    fill = np.clip(grad * (.55 + .75 * face) + (face > .82) * .18, 0, 1)
    ring_dark = dilate(m, 2.2)
    ring_silver = dilate(m, 5.0)
    shadow = np.roll(np.roll(blur(ring_silver, 3), 5, 0), 2, 1) * .75
    out = np.dstack([np.zeros((h, w, 3), np.float32), shadow])
    out = comp(out, bevel_metal(ring_silver, 2.2))
    out = comp(out, np.dstack([np.broadcast_to(hexc('#12091a'), (h, w, 3)), ring_dark]))
    out = comp(out, np.dstack([fill, m]))
    return out

def main():
    parts = sys.argv[sys.argv.index('--parts') + 1] if '--parts' in sys.argv else None
    keys = {}
    for i, name in enumerate(LOWS, 1):
        plate, letter = paint_plate(name), paint_letter(name)
        whole = comp(plate, letter)
        for suffix, a in (('', whole), ('_letter', letter), ('_plate', plate)):
            img(a).save(os.path.join(SYM, f'{name}{suffix}_v2.webp'), quality=92, alpha_quality=100, method=6)
            if parts and suffix: img(a).save(os.path.join(parts, f'{name}{suffix}.png'))
        keys[f'fangL{i}Letter'] = f'{name}_letter_v2.webp'; keys[f'fangL{i}Recess'] = f'{name}_plate_v2.webp'
        keys[f'fangSymbols/{name}.png'] = f'{name}_v2.webp'
    path = os.path.join(ROOT, 'src/game/assets.ts'); src = open(path, encoding='utf8').read()
    for key, file in keys.items():
        if key.startswith('fangSymbols/'):
            if key not in src: raise SystemExit('missing ' + key)
            src = src.replace("assets/sprites/" + key + "'", "assets/sprites/fangSymbols/" + file + "'")
        else:
            rx = re.compile(r"(\b" + key + r":\s*\{[^}]*?new URL\(\s*['\"])([^'\"]+)(['\"])", re.S)
            if not rx.search(src): raise SystemExit('missing ' + key)
            src = rx.sub(lambda mm: mm.group(1) + '../../assets/sprites/fangSymbols/' + file + mm.group(3), src, count=1)
    open(path, 'w', encoding='utf8', newline='').write(src)
    print('low v2 written', list(LOWS))

if __name__ == '__main__':
    if '--preview' in sys.argv:
        out = sys.argv[sys.argv.index('--preview') + 1]
        tiles = [img(comp(paint_plate(n), paint_letter(n))) for n in LOWS]
        sheet = Image.new('RGBA', (256 * 5, 256), (0, 0, 0, 0))
        for i, t in enumerate(tiles): sheet.alpha_composite(t, (i * 256, 0))
        sheet.save(out)
    else:
        main()
