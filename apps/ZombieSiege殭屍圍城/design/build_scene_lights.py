"""The light kit of the scene behind the board (src/game/sceneLights.ts, Background.svelte), made from the scene plates.

  scene/front_<s>.png    the plate without its sky: water tower, steel, skyline, roof. Clouds and beams pass behind it.
  scene/albedo_<s>.png   what the front gives back when a light falls on it: the plate brightened and half way to grey
                         (so orange light shows on blue steel), outlines dark, edges that face out a little brighter, sky
                         black. A light is a grey shape multiplied by this, so it lights what is painted there.
  scene/lights.{json,png} grey stepped and dithered light shapes, the work lamp's swing, clouds and crows

1 art px = 1 texel, alpha 0 or 255, 192 colours at most a file (design/check_zombie_assets.py).

PYTHONUTF8=1 python design/build_scene_lights.py
"""
import json
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw
from scipy import ndimage as nd

DIR = Path(__file__).resolve().parents[1] / 'static/assets/sprites/zombieSiege/scene'
SCENES = {'mg': 70, 'fg': 45, 'sfg': 45, 'dawn': 60}
W, H = 512, 300
SKYLINE = 172  # from here down everything is front
LEFT = 135  # the tower differs from plate to plate, the steel on the right does not
BAYER = np.array([[0, 8, 2, 10], [12, 4, 14, 6], [3, 11, 1, 9], [15, 7, 13, 5]]) / 16 + 1 / 32
rng = np.random.default_rng(7)


def plate(name):
    return np.asarray(Image.open(DIR / f'{name}.png').convert('RGB')).astype(float)


def sky_of(a, tolerance):
    sky = np.zeros((H, W), bool)
    for y in range(SKYLINE):
        sky[y] = np.abs(a[y] - np.median(a[y, LEFT:375], 0)).sum(1) < tolerance
    return sky


def clean(front):
    """no specks: neither holes in the wood nor dust in the sky"""
    for value in (True, False):
        lab, n = nd.label(front == value)
        size = nd.sum(front == value, lab, range(1, n + 1))
        for i in np.flatnonzero(size < 12) + 1:
            front[lab == i] = not value
    return front


def save(a, path, mask=None):
    """at most 190 colours and alpha 0 / 255"""
    q = Image.fromarray(a.clip(0, 255).astype('uint8')).quantize(190, method=Image.Quantize.MEDIANCUT, dither=Image.Dither.NONE).convert('RGB')
    out = np.dstack([np.asarray(q), np.full(a.shape[:2], 255, 'uint8')])
    if mask is not None:
        out[~mask] = 0
    Image.fromarray(out).save(path, optimize=True)


def dither(v, steps):
    """0..1 in `steps` flat tones, neighbours mixed on the art's own checker"""
    h, w = v.shape
    th = np.tile(BAYER, (h // 4 + 1, w // 4 + 1))[:h, :w]
    x = v.clip(0, 1) * steps
    return (np.floor(x) + ((x - np.floor(x)) * 1.5 - 0.25 > th)).clip(0, steps) / steps


def grey(v, steps=10):
    g = (dither(v, steps) * 255).round().astype('uint8')
    return np.dstack([g, g, g, np.where(g > 0, 255, 0).astype('uint8')])


def glow(r, power=2.0, squash=1.0):
    h = max(2, round(r * squash))
    y, x = np.mgrid[-h:h, -r:r] + 0.5
    d = np.hypot(x / r, y / h)
    return grey((1 - d).clip(0) ** power)


def cone(w, h, top):
    """a lamp's light in the air, straight down"""
    y, x = np.mgrid[0:h, 0:w] + 0.5
    half = top / 2 + (w / 2 - top / 2) * y / h
    return grey(((1 - np.abs(x - w / 2) / half).clip(0) ** 0.6) * (1 - y / h) ** 1.1, 6)


def wet(w, h):
    """what a sign leaves on a rolled roof: upright streaks, broken by the seams"""
    length = nd.gaussian_filter1d(rng.random(w), 1.6)
    length = (length - length.min()) / np.ptp(length)
    y, x = np.mgrid[0:h, 0:w] + 0.5
    v = (1 - y / h / (0.35 + 0.65 * length)).clip(0) * np.sin(np.pi * x / w) ** 0.7
    v[(y.astype(int) % 9) == 7] *= 0.45
    return grey(v, 6)


INK, SHADE, SHADE_HI, BULB, BULB_LO, WIRE = '#1c0618', '#145b64', '#3db0ae', '#fdfdfd', '#feef6f', '#4a4556'


def lamp(dx):
    """the work lamp on its wire, `dx` px off the plumb; the wire's hook is the anchor (12, 0)"""
    im = Image.new('RGBA', (25, 26))
    d = ImageDraw.Draw(im)
    x = 12 + dx
    d.line((12, 0, x, 14), fill=INK, width=3)
    d.line((12, 0, x, 14), fill=WIRE)
    lean = dx / 3
    for i, half in enumerate((2, 3, 5, 6, 7)):
        c = x + round(lean * i / 4)
        d.line((c - half - 1, 14 + i, c + half + 1, 14 + i), fill=INK)
        if i:
            d.line((c - half, 14 + i, c + half, 14 + i), fill=SHADE)
            d.line((c - half + 1, 14 + i, c - half + 2, 14 + i), fill=SHADE_HI)
    c = x + round(lean)
    d.line((c - 8, 19, c + 8, 19), fill=INK)
    d.rectangle((c - 3, 20, c + 3, 22), fill=INK)
    d.rectangle((c - 2, 20, c + 2, 21), fill=BULB_LO)
    d.line((c - 1, 20, c + 1, 20), fill=BULB)
    return np.asarray(im)


def cloud(w, h, tones, light, seed):
    """a bank drawn as the plate draws its smoke: clumps one over the other, each in three flat tones with a ragged edge,
    nothing dithered. `tones` shade, body, lit; `light` where the light comes from (x, y)"""
    r = np.random.default_rng(seed)
    y, x = np.mgrid[0:h, 0:w] + 0.5
    rough = nd.zoom(r.random((h // 3 + 2, w // 3 + 2)), 3, order=0)[:h, :w] - 0.5
    lx, ly = np.array(light) / np.hypot(*light)
    clumps = []
    peaks = [(0.36, 1.0), (0.62, 0.72)]
    for row in (0, 1, 2):
        for cx in np.arange(0.07, 0.95, 0.072 + 0.012 * row):
            cx += r.uniform(-0.02, 0.02)
            tall = max(0.3 + 0.7 * top * np.exp(-((cx - at) / 0.13) ** 2) for at, top in peaks) * min(1, 4.5 * min(cx, 1 - cx))
            radius = h * (0.16 + 0.17 * tall) * r.uniform(0.85, 1.15)
            base = h * 0.8 - row * h * 0.27 * tall
            if row and tall < 0.3 + 0.12 * row:
                continue
            clumps.append((row, cx * w, min(base, h - radius - 1), radius))
    tone = np.full((h, w), -1)
    # the side the light is on lies on top, so that every clump keeps its lit edge
    for _, cx, cy, radius in sorted(clumps, key=lambda c: c[0] * (1 if light[1] > 0 else -1)):
        dx, dy = (x - cx) / (radius * 1.3), (y - cy) / radius
        inside = np.hypot(dx, dy) + rough * 0.3 < 1
        lit = dx * lx + dy * ly + rough * 0.25
        tone[inside] = np.where(lit > 0.5, 2, np.where(lit > -0.15, 1, 0))[inside]
    body = clean_small(tone >= 0)
    rgb = np.array([[int(t[i:i + 2], 16) for i in (1, 3, 5)] for t in tones])[tone.clip(0)]
    return np.dstack([rgb, body * 255]).astype('uint8') * body[..., None]


def clean_small(m):
    lab, n = nd.label(m)
    size = nd.sum(m, lab, range(1, n + 1))
    return nd.binary_fill_holes(np.isin(lab, np.flatnonzero(size > 40) + 1))


# a crow from the side, flying right: # body and far wing, o the near wing
CROW = ["""
....oo...........
....ooo...#......
....oooo..##.....
.....oooo.###....
.....ooooo###....
......ooooo##....
##....oooo####...
.####.ooo#######.
..############...
....########.....
.................
.................
.................
""", """
.................
.................
..ooo............
...ooooo....#....
....oooooo.##....
.....oooooo##....
##....ooooo###...
.####.oooo######.
..############...
....########.....
.................
.................
.................
""", """
.................
.................
.................
.................
.................
...........##....
##....oooo####...
.####oooooo#####.
..###oooooo###...
....#ooooo##.....
....oooo.........
...ooo...........
.................
""", """
.................
.................
.................
.................
.................
...........##....
##.....ooo####...
.####.ooooo#####.
..####ooooo###...
....##ooooo#.....
......ooooo......
......oooo.......
.....ooo.........
"""]


def crow(drawing):
    m = np.array([list(line) for line in drawing.split()])
    out = np.zeros((*m.shape, 4), 'uint8')
    out[m == '#'] = (0x2e, 0x16, 0x44, 255)
    out[m == 'o'] = (0x55, 0x2c, 0x6e, 255)
    return out


def main():
    base = clean(~sky_of(plate('mg'), SCENES['mg']))
    for name, tolerance in SCENES.items():
        a = plate(name)
        own = clean(~sky_of(a, tolerance))
        front = own.copy()
        front[:SKYLINE, LEFT:] = base[:SKYLINE, LEFT:]
        if name == 'sfg':  # the lorry's canvas stands above the skyline
            front[158:] = True
        save(a, DIR / f'front_{name}.png', front)
        luma = a @ [0.3, 0.59, 0.11]
        v = (a * 0.55 + luma[..., None] * 0.45) / 255
        ink = np.clip((luma - 22) / 50, 0, 1)[..., None]
        edge = (front & ~nd.binary_erosion(front, iterations=3, border_value=1))[..., None]
        out = (v ** 0.72 * 1.12 * (1 + 0.35 * edge) * (0.12 + 0.88 * ink))
        out[~front] = 0
        # the houses and the sky between them are far off: only what stands on the roof takes the light there
        near = np.zeros(W, bool)
        for x0, x1 in ((0, 118 if name != 'sfg' else 130), (376, 396), (397, 408), (419, 429), (501, 512)):
            near[x0:x1] = True
        if name == 'sfg':
            near[424:] = True
        out[SKYLINE - 6:199, ~near] *= 0.3
        save(out * 255, DIR / f'albedo_{name}.png')

    frames = {f'glow{r}': glow(r, p) for r, p in ((12, 1.6), (28, 1.8), (56, 1.9), (110, 2.0), (190, 1.9))}
    frames |= {'pool': glow(120, 1.5, 0.2), 'poolS': glow(64, 1.5, 0.22), 'cone': cone(64, 62, 12), 'wet': wet(92, 46)}
    frames |= {f'lamp{i}': lamp(dx) for i, dx in enumerate((-6, -4, -2, 0, 2, 4, 6))}
    # by day the sun is under the clouds, at night the moon is beside them
    skies = {'Mg': (('#6a2c88', '#8f3c98', '#cf5c98'), (0.5, 1)), 'Night': (('#1e1856', '#2c2774', '#4a55a6'), (1, -0.6)), 'Dawn': (('#d4709e', '#f590a4', '#ffc58e'), (0.5, 1))}
    for sky, (tones, light) in skies.items():
        for i, (w, h, seed) in enumerate(((98, 26, 3), (62, 19, 8), (132, 34, 12))):
            frames[f'cloud{sky}{i}'] = cloud(w, h, tones, light, seed)
    frames |= {f'crow{i}': crow(c) for i, c in enumerate(CROW)}

    place, x, y, row = {}, 0, 0, 0
    for name, f in sorted(frames.items(), key=lambda kv: -kv[1].shape[0]):
        h, w = f.shape[:2]
        if x + w > 1024:
            x, y, row = 0, y + row + 2, 0
        place[name] = (x, y, w, h)
        x, row = x + w + 2, max(row, h)
    sheet = np.zeros((y + row, 1024, 4), 'uint8')
    for name, (px, py, w, h) in place.items():
        sheet[py:py + h, px:px + w] = frames[name]
    Image.fromarray(sheet).save(DIR / 'lights.png', optimize=True)
    centred = lambda n: {'x': 0.5, 'y': 0.0} if n[:4] in ('cone', 'lamp') or n == 'wet' else {'x': 0.5, 'y': 0.5}
    doc = {'frames': {f'zsLight_{n}': {'frame': dict(zip('xywh', r)), 'anchor': centred(n), 'rotated': False, 'trimmed': False,
                                       'sourceSize': {'w': r[2], 'h': r[3]}, 'spriteSourceSize': {'x': 0, 'y': 0, 'w': r[2], 'h': r[3]}} for n, r in place.items()},
           'meta': {'image': 'lights.png', 'format': 'RGBA8888', 'size': {'w': 1024, 'h': sheet.shape[0]}, 'scale': '1'}}
    (DIR / 'lights.json').write_text(json.dumps(doc), encoding='utf-8')
    colours = len(np.unique(sheet[sheet[..., 3] > 0], axis=0))
    print('lights', sheet.shape, colours, 'colours', sum(p.stat().st_size for p in DIR.glob('*') if p.stem.startswith(('front_', 'albedo_', 'lights'))) // 1024, 'KB')


if __name__ == '__main__':
    main()
