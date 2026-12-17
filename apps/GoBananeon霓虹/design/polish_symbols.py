"""Polish pass on Go Bananeon's pay symbols, from the game's OWN art (design/source/neon_premium/symbols) — nothing is
redrawn, and the ALPHA IS KEPT BIT FOR BIT, so every mesh UV, glow/sheen mask, act shadow and part outline built on
the silhouettes stays valid.

    python design/polish_symbols.py                 -> design/source/neon_polished/symbols/<n>.png (+ a contact sheet)
    python design/install_neon_premium_symbols.py design/source/neon_polished/symbols --allow-partial --apply

What read as unfinished on the board:
  * the five letters are flat vector fills (they came from SVG): one flat colour, a straight gloss band, and a
    navy extrusion that reads as plain black next to the painted highs. -> the face gets real depth (lighter at the
    top, deeper own colour at the bottom, an inner bevel lit from the top-left and shaded bottom-right, a soft
    specular spot), and the navy outline/extrusion picks up the letter's own colour as bounced club light.
  * the highs are good paintings but each was lit on its own; on the board they don't share the room. -> the club's
    two-colour rim light (cyan from the left, magenta from the right, the same pair as the stage lights) along
    their edges, and a touch of local contrast so they read crisp at 150 px.
W and S (2026-11-15) get the highs' treatment; B and the other specials are left alone.
"""
from pathlib import Path
import numpy as np
from PIL import Image, ImageFilter
from scipy.ndimage import distance_transform_edt, gaussian_filter

APP = Path(__file__).resolve().parents[1]
SRC = APP / 'design/source/neon_premium/symbols'
OUT = APP / 'design/source/neon_polished/symbols'
OUT.mkdir(parents=True, exist_ok=True)
CYAN, MAGENTA = np.array([0.35, 0.9, 1.0]), np.array([1.0, 0.35, 0.85])


def load(p): return np.asarray(Image.open(p).convert('RGBA')).astype(np.float64) / 255
def save(a, p): Image.fromarray((np.clip(a, 0, 1) * 255 + 0.5).astype('uint8'), 'RGBA').save(p)
def gblur(x, r): return gaussian_filter(x, r) if x.ndim == 2 else np.stack([gaussian_filter(x[..., c], r) for c in range(x.shape[2])], 2)


def edge_normals(alpha, r):
    """Unit outward normal of the silhouette (from the blurred alpha's gradient) and the inner distance to its edge."""
    b = gblur(alpha, r); gy, gx = np.gradient(b); m = np.hypot(gx, gy) + 1e-6
    inner = distance_transform_edt(alpha > 0.5)
    return -gx / m, -gy / m, inner


def rim(a, W, width, strength):
    """The club's two-colour rim light along the inside of the silhouette: cyan where the edge faces left, magenta
    where it faces right, faded out by the time it reaches `width` px in. Added over the colours, weighted down on
    pixels that are already bright so highlights don't clip."""
    alpha = a[..., 3]; nx, ny, inner = edge_normals(alpha, W * 0.004)
    band = np.exp(-(inner / width) ** 2) * (alpha > 0.5)
    left, right = np.clip(-nx, 0, 1), np.clip(nx, 0, 1)
    up = np.clip(-ny, 0, 1) * 0.35                                    # a little on the top edges too, split by side
    light = (left + up * (nx <= 0))[..., None] * CYAN + (right + up * (nx > 0))[..., None] * MAGENTA
    lum = a[..., :3].mean(2, keepdims=True)
    out = a.copy(); out[..., :3] = a[..., :3] + light * band[..., None] * strength * (1 - 0.7 * lum)
    return out


def clarity(a, r, amount):
    out = a.copy(); out[..., :3] = a[..., :3] + amount * (a[..., :3] - gblur(a[..., :3], r)); return out


for n in ('h1', 'h2', 'h3', 'h4', 'w', 's'):
    a = load(SRC / f'{n}.png'); W = a.shape[0]
    b = clarity(a, W * 0.006, 0.28)
    b = clarity(b, W * 0.0012, 0.35)
    b = rim(b, W, W * 0.010, 0.75)
    b[..., 3] = a[..., 3]
    save(b, OUT / f'{n}.png'); print('polished', n)

for n in ('l1', 'l2', 'l3', 'l4', 'l5'):
    a = load(SRC / f'{n}.png'); W = a.shape[0]; rgb = a[..., :3]; alpha = a[..., 3]
    lum = rgb.mean(2); sat = rgb.max(2) - rgb.min(2)
    face = ((lum > 0.28) & (sat > 0.18) & (alpha > 0.5)).astype(float)          # the coloured face (not navy, not gloss)
    face_soft = gblur(face, W * 0.0015)
    own = np.median(rgb[(face > 0) & (lum < 0.85)], 0)                          # the letter's own colour
    deep = own * np.array([0.55, 0.55, 0.62])
    # depth down the face: brighter at the top, the own colour deepening toward the bottom
    ys = np.nonzero(face.any(1))[0]; top, bot = ys.min(), ys.max()
    v = np.clip((np.arange(W)[:, None] - top) / max(1, bot - top), 0, 1)[..., None]
    shade = 1.06 - 0.30 * v ** 1.4
    # the inner bevel: light on the top-left inside edges, shade on the bottom-right ones
    nx, ny, inner = edge_normals(face, W * 0.003)
    bevel = np.exp(-(inner / (W * 0.012)) ** 2) * face
    facing = np.clip(-0.7 * nx - 0.7 * ny, -1, 1)                                 # >0 faces the top-left light
    f = rgb * shade + deep * (v * 0.18)
    f = f + bevel[..., None] * (np.clip(facing, 0, 1)[..., None] * 0.30 * (1 - f) - np.clip(-facing, 0, 1)[..., None] * 0.35 * f)
    # a soft specular spot high on the left of the face
    yy, xx = np.mgrid[0:W, 0:W] / W
    xs = np.nonzero(face.any(0))[0]; cx, cy = (xs.min() + 0.3 * (xs.max() - xs.min())) / W, (top + 0.22 * (bot - top)) / W
    spec = np.exp(-(((xx - cx) / 0.09) ** 2 + ((yy - cy) / 0.06) ** 2)) * face
    f = f + spec[..., None] * 0.22 * (1 - f)
    out_rgb = rgb * (1 - face_soft[..., None]) + f * face_soft[..., None]
    # the navy outline / extrusion picks up the letter's own colour (bounced light), strongest near the face
    navy = ((lum < 0.28) & (alpha > 0.5)).astype(float)
    # only the extrusion UNDER the face (the face mask pushed down), so the thin outline round the letter stays crisp
    below = gblur(np.roll(face, int(W * 0.035), 0) * (1 - gblur(face, W * 0.002) > 0.98), W * 0.006)
    out_rgb = out_rgb + (navy * below)[..., None] * own * 0.20
    b = a.copy(); b[..., :3] = out_rgb
    # (no rim light here: on a letter the silhouette's edge is its navy outline, and lighting it greys the line)
    b[..., 3] = alpha
    save(b, OUT / f'{n}.png'); print('polished', n, 'own', np.round(own, 2))

# before / after contact sheet at board size
S = 180; names = ['w', 's', 'h1', 'h2', 'h3', 'h4', 'l1', 'l2', 'l3', 'l4', 'l5']
sheet = Image.new('RGBA', (S * len(names), S * 2), (20, 14, 40, 255))
for k, n in enumerate(names):
    for row, d in enumerate((SRC, OUT)):
        t = Image.open(d / f'{n}.png').convert('RGBA'); t.thumbnail((S, S), Image.LANCZOS); sheet.alpha_composite(t, (k * S, row * S))
sheet.save(OUT.parent / 'polish_before_after.png'); print('sheet', OUT.parent / 'polish_before_after.png')
