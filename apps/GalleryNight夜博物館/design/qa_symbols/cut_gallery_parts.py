"""The few small extra pieces the Gallery Night card acts need (2026-12-25), all taken from the cards' own art:

    python design/qa_symbols/cut_gallery_parts.py

Writes into static/assets/artBriefSymbols (small on purpose: together under half a megabyte of texture memory)
  l1_dabs.png       the palette's three dabs in the red, blue and green of the brush, bust and key cards
  l2_ring.png       the ring of paint the brush leaves when it twirls
  h2_petal.png      one petal in the rose's own red, shade and outline
  wild_letters.png  top half: W I L D lifted off the plaque; bottom half: the plaque with nothing on it
                    (plaque under letters gives the painted plaque back, so they can stay on at rest)
  s_glow.png        a soft round light for the museum's open door
and design/qa_symbols/gallery_cuts.json: where each piece sits on the 512 card, and one flat texel
that build_gallery_symbols.mjs stretches over plain shapes (the lit windows, the doorway).
"""
import json
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw
from scipy import ndimage as nd

app = Path(__file__).resolve().parents[2]
art = app / 'static/assets/artBriefSymbols'
load = lambda f: np.asarray(Image.open(art / f).convert('RGBA')).astype(float)
cuts = {}


def flat_texel(img, near, tol=6.0, half=2):
    """a pixel whose 5x5 surroundings are all the colour `near`, so stretching it stays clean"""
    d = np.abs(img[..., :3] - np.array(near, float)).max(2)
    ok = (d <= tol) & (img[..., 3] > 250)
    ok = nd.binary_erosion(ok, np.ones((2 * half + 1, 2 * half + 1)))
    ys, xs = np.nonzero(ok)
    if not len(ys):
        raise SystemExit(f'no flat texel near {near}')
    score = nd.uniform_filter(d, 5)[ys, xs]
    k = int(np.argmin(score))
    return [int(xs[k]), int(ys[k])]


# ── L1: the dabs, recoloured ────────────────────────────────────────────────
g = load('l1_glyph.png')
solid = g[..., 3] > 200
fill = np.median(g[solid & (g[..., 0] > 190)][:, :3], axis=0)
ink = np.median(g[solid & (g[..., 0] < 80)][:, :3], axis=0)
boxes = {'A': (268, 171, 325, 229), 'B': (301, 234, 362, 295), 'C': (260, 295, 321, 356)}
paints = {'A': (198, 72, 52), 'B': (128, 160, 200), 'C': (98, 160, 106)}
CELL = 64
sheet = np.zeros((CELL, CELL * 3, 4))
cuts['l1_dabs'] = {'size': [CELL * 3, CELL], 'dabs': {}}
for k, (n, (x0, y0, x1, y1)) in enumerate(boxes.items()):
    c = g[y0:y1, x0:x1].copy()
    t = np.clip(((c[..., :3] - ink) @ (fill - ink)) / ((fill - ink) @ (fill - ink)), 0, 1.06)
    c[..., :3] = ink + t[..., None] * (np.array(paints[n]) - ink)
    ox, oy = k * CELL + (CELL - (x1 - x0)) // 2, (CELL - (y1 - y0)) // 2
    sheet[oy:oy + y1 - y0, ox:ox + x1 - x0] = c
    cuts['l1_dabs']['dabs'][n] = {'card': [x0, y0, x1, y1], 'uv': [ox, oy, ox + x1 - x0, oy + y1 - y0]}
Image.fromarray(np.clip(sheet, 0, 255).astype('uint8')).save(art / 'l1_dabs.png')

# ── H2: a petal ─────────────────────────────────────────────────────────────
K = 8
w, h = 46, 38
im = Image.new('RGBA', (w * K, h * K), (0, 0, 0, 0))
d = ImageDraw.Draw(im)


def curve(points, n=40):
    """closed Catmull-Rom through the points"""
    p = np.array(points, float)
    out = []
    for i in range(len(p)):
        a, b, c, e = p[i - 1], p[i], p[(i + 1) % len(p)], p[(i + 2) % len(p)]
        for u in np.linspace(0, 1, n, endpoint=False):
            out.append(0.5 * (2 * b + (c - a) * u + (2 * a - 5 * b + 4 * c - e) * u * u + (3 * b - a - 3 * c + e) * u ** 3))
    return [tuple(q * K) for q in out]


outline, red, shade = (58, 24, 6, 255), (186, 62, 56, 255), (142, 36, 40, 255)
shape = [(4, 21), (12, 8), (25, 4), (33, 10), (42, 12), (41, 24), (30, 33), (15, 32)]
d.polygon(curve(shape), fill=outline)
c = np.array([23.0, 19.0])
inner = [tuple(c + (np.array(p) - c) * 0.80) for p in shape]
d.polygon(curve(inner), fill=red)
low = [(9, 23), (18, 25), (29, 23), (37, 18), (36, 24), (28, 29), (17, 28)]
d.polygon(curve(low), fill=shade)
im.resize((w, h), Image.LANCZOS).save(art / 'h2_petal.png')
cuts['h2_petal'] = {'size': [w, h]}

# ── WILD: the letters off the plaque, and the plaque without them ───────────
f = load('wild_frame.png')
X0, Y0, X1, Y1 = 86, 347, 428, 428
c = f[Y0:Y1, X0:X1, :3]
L = np.median(c[(c[..., 2] > 170)], axis=0)
P = np.median(c[(c[..., 2] < 25) & (c[..., 0] > 145)], axis=0)
a = np.clip(((c - P) @ (L - P)) / ((L - P) @ (L - P)), 0, 1)
under = nd.binary_dilation(a > 0.02, iterations=3)
plaque = c.copy()
plaque[under] = P
# the fill under the letters settles into its surroundings
for _ in range(400):
    blur = nd.uniform_filter(plaque, (3, 3, 0), mode='nearest')
    plaque[under] = blur[under]
a[a < 0.02] = 0
letters = np.zeros((*a.shape, 4))
letters[..., 3] = a * 255
safe = np.maximum(a, 1e-3)[..., None]
letters[..., :3] = np.where(a[..., None] > 0.06, np.clip((c - (1 - a[..., None]) * plaque) / safe, 0, 255), L)
both = np.zeros((2 * a.shape[0], a.shape[1], 4))
both[:a.shape[0]] = letters
both[a.shape[0]:, :, :3] = plaque
both[a.shape[0]:, :, 3] = 255
Image.fromarray(np.clip(both + 0.5, 0, 255).astype('uint8')).save(art / 'wild_letters.png')
lab, n = nd.label(a > 0.35, np.ones((3, 3)))
boxes = sorted(((s[1].start, s[0].start, s[1].stop, s[0].stop) for i, s in enumerate(nd.find_objects(lab), 1) if (lab[s] == i).sum() > 200))
assert len(boxes) == 4, boxes
cuts['wild_letters'] = {'size': [a.shape[1], 2 * a.shape[0]], 'card': [X0, Y0, X1, Y1], 'letters': {k: [b[0] - 3, max(0, b[1] - 3), b[2] + 3, min(a.shape[0], b[3] + 3)] for k, b in zip('WILD', boxes)}}
back = np.asarray(Image.open(art / 'wild_letters.png')).astype(float)
la = back[:a.shape[0], :, 3:] / 255
again = back[:a.shape[0], :, :3] * la + back[a.shape[0]:, :, :3] * (1 - la)
print('plaque put back together: mean error %.2f, worst %.0f of 255' % (np.abs(again - c).mean(), np.abs(again - c).max()))

# ── L2: the ring the brush paints, one loaded stroke running dry ─────────────
# polar: the hair of the brush leaves tracks that follow the ring; they open up as the paint runs out
n, SS = 256, 3
R0, R1, START = 112, 186, -46.1  # on the 512 card: inner / outer edge, where the stroke starts (degrees, y down)
N = n * SS
yy, xx = np.mgrid[0:N, 0:N]
px, py = (xx + 0.5) / N * 400 - 200, (yy + 0.5) / N * 400 - 200
rr, aa = np.hypot(px, py), np.degrees(np.arctan2(py, px))
v = ((aa - START) % 360) / 360
rng = np.random.default_rng(7)


def noise(u, freq, seed):
    """smooth 1-D value noise, periodic over 0..1"""
    g = np.random.default_rng(seed).uniform(-1, 1, freq)
    x = (u % 1) * freq
    i = np.floor(x).astype(int)
    f = x - i
    f = f * f * (3 - 2 * f)
    return g[i % freq] * (1 - f) + g[(i + 1) % freq] * f


full = np.sqrt(np.clip(v / 0.035, 0, 1)) * (1 - 0.5 * v ** 1.8)
mid = (R0 + R1) / 2 + 5 * noise(v, 5, 1)
half = (R1 - R0) / 2 * full
t = (rr - mid) / np.maximum(half, 1e-3)  # -1 inner edge … 1 outer edge
edge = 0.05 * noise(v, 46, 2) + 0.05 * noise(v + 0.5, 90, 3) * np.sign(t)
body = np.abs(t) < 0.95 + edge
# tracks of the hairs: long in the angle, narrow across it; the dry end shows more of them
track = 0.62 * noise((t + 1.3) / 2.6 + 0.012 * noise(v, 9, 4), 38, 5) + 0.38 * noise(v * 1.0 + 0.4 * noise((t + 1.3) / 2.6, 38, 6), 17, 7)
dry = np.clip((v - 0.42) / 0.58, 0, 1)
body &= track > -1.02 + 1.0 * dry ** 1.3
tail = v > 0.93 + 0.055 * noise((t + 1.3) / 2.6, 24, 8)
body &= ~tail
tone = 1 - 0.13 * np.clip(0.5 + 1.1 * noise((t + 1.3) / 2.6, 26, 9), 0, 1)
paint = np.array([198, 74, 55], float)
hi = np.zeros((N, N, 4))
hi[..., :3] = paint * tone[..., None]
hi[..., 3] = 255 * body
rgb = (hi[..., :3] * hi[..., 3:]).reshape(n, SS, n, SS, 3).sum((1, 3))
al = hi[..., 3].reshape(n, SS, n, SS).sum((1, 3))
out = np.zeros((n, n, 4))
out[..., :3] = np.where(al[..., None] > 0, rgb / np.maximum(al, 1)[..., None], paint)
out[..., 3] = al / SS ** 2
Image.fromarray(out.astype('uint8')).save(art / 'l2_ring.png')
cuts['l2_ring'] = {'size': [n, n], 'span': 400, 'r': [R0 - 14, R1 + 10], 'start': START}

# ── S: a soft light ─────────────────────────────────────────────────────────
n = 64
yy, xx = np.mgrid[0:n, 0:n]
r = np.hypot(xx - (n - 1) / 2, yy - (n - 1) / 2) / (n / 2)
glow = np.zeros((n, n, 4))
glow[..., :3] = 255
glow[..., 3] = 255 * np.clip(1 - r, 0, 1) ** 2 * (3 - 2 * np.clip(1 - r, 0, 1))
Image.fromarray(glow.astype('uint8')).save(art / 's_glow.png')
cuts['s_glow'] = {'size': [n, n]}

# ── flat texels ─────────────────────────────────────────────────────────────
s = load('s_subject.png')
wall = np.median(s[(s[..., 3] > 250) & (s[..., 2] > 190) & (s[..., 0] > 240)][:, :3], axis=0)
sky = load('s_plate.png')
cuts['texels'] = {'s_subject': flat_texel(s, wall)}
(app / 'design/qa_symbols/gallery_cuts.json').write_text(json.dumps(cuts, indent=1))
print(json.dumps(cuts))
