"""Polish pass on Go Banalchemy's symbols (review: "The symbols could be more polished"), from the game's OWN layers
(static/assets/sprites/goBanalchemyMesh: <n>_plate / _subject / _shadow) — nothing is redrawn.

    python design/polish_symbols.py            (backs the originals up once, then writes the polished set)

What read as unfinished on the board, at its real size:
  * the five letters were bright cream porcelain with flat black letters: the loudest thing on the board, louder
    than the highs, and a flat style next to the painted ones. -> the porcelain is aged to a warm parchment, darker
    at the edges, and each letter gets its own metal (A gold, K emerald, Q violet, J sapphire, 10 copper) mapped
    through its own carved shading, with a light top edge.
  * the highs' objects sat small in a busy, noisy slate and blended into it. -> the slate's grain is calmed, a
    soft light in the object's own colour sits behind it, the object is a little bigger, crisper, and has a thin
    warm rim light and a soft contact shadow.
Writes goBanalchemySymbols/<n>.png (the composite) and goBanalchemyMesh/<n>_plate / _subject (the cut layers the
win moves use), so the static symbol and its win stay the same picture. W and S are left alone.
Originals: design/source/symbols_before_polish_20261115/.
"""
import shutil
from pathlib import Path
import numpy as np
from PIL import Image, ImageFilter

APP = Path(__file__).resolve().parents[1]
SYM, MESH = APP / 'static/assets/sprites/goBanalchemySymbols', APP / 'static/assets/sprites/goBanalchemyMesh'
BACKUP = APP / 'design/source/symbols_before_polish_20261115'
HIGHS = {'h1': (80, 255, 120), 'h2': (190, 120, 255), 'h3': (90, 200, 255), 'h4': (255, 170, 70)}
LETTERS = {'l1': ((255, 214, 110), (120, 72, 14)), 'l2': ((130, 245, 175), (14, 92, 58)), 'l3': ((214, 160, 255), (70, 30, 130)),
           'l4': ((130, 200, 255), (16, 60, 130)), 'l5': ((255, 160, 115), (120, 42, 22))}

if not BACKUP.exists():
    BACKUP.mkdir(parents=True)
    for n in list(HIGHS) + list(LETTERS):
        shutil.copy2(SYM / f'{n}.png', BACKUP / f'{n}.png')
        for k in ('plate', 'subject', 'shadow'): shutil.copy2(MESH / f'{n}_{k}.png', BACKUP / f'{n}_{k}.png')


def load(p): return np.asarray(Image.open(p).convert('RGBA')).astype(float) / 255
def img(a): return Image.fromarray((np.clip(a, 0, 1) * 255).astype('uint8'), 'RGBA')
def blur(a, r): return np.asarray(img(a).filter(ImageFilter.GaussianBlur(r))).astype(float) / 255
def over(dst, src):
    a = src[..., 3:]; out = dst.copy()
    out[..., :3] = src[..., :3] * a + dst[..., :3] * (1 - a); out[..., 3:] = a + dst[..., 3:] * (1 - a); return out
def shadow_of(sub, dx, dy, r, strength):
    a = blur(np.repeat(sub[..., 3:], 4, 2), r)[..., 0]; a = np.roll(np.roll(a, dy, 0), dx, 1)
    s = np.zeros_like(sub); s[..., 3] = a * strength; return s
def scaled(sub, k):
    """The layer scaled about the tile's centre, on the same canvas."""
    W = sub.shape[0]; S = round(W * k); im = img(sub).resize((S, S), Image.LANCZOS)
    if S >= W:
        o = (S - W) // 2; c = im.crop((o, o, o + W, o + W))
    else:
        c = Image.new('RGBA', (W, W)); c.alpha_composite(im, ((W - S) // 2, (W - S) // 2))
    return np.asarray(c).astype(float) / 255
def sharpen(sub, amt=0.5):
    rgb = sub[..., :3]; b = blur(sub, 1.2)[..., :3]; out = sub.copy(); out[..., :3] = np.clip(rgb + amt * (rgb - b), 0, 1); return out


yy, xx = np.mgrid[0:512, 0:512] / 511.0
radial = np.hypot(xx - 0.5, yy - 0.5)

for n, glow_col in HIGHS.items():
    plate, sub = load(BACKUP / f'{n}_plate.png'), load(BACKUP / f'{n}_subject.png')
    # calm the slate: mix in a blurred copy inside the copper border (the border keeps its detail)
    inner = (radial < 0.43)[..., None] * 1.0; inner = blur(np.repeat(inner, 4, 2), 10)[..., :1]
    calm = plate.copy(); calm[..., :3] = plate[..., :3] * (1 - 0.45 * inner) + blur(plate, 3)[..., :3] * 0.45 * inner
    # a soft light behind the object, in its own colour
    halo = np.exp(-(radial / 0.26) ** 2)[..., None] * 0.28
    calm[..., :3] = np.clip(calm[..., :3] + halo * np.array(glow_col) / 255, 0, 1)
    # a little bigger, except the lantern: it already fills the tile top to bottom, and its base would run into the
    # pinned rim the mesh win is rigged on (check_mesh_wins H1)
    s2 = sharpen(scaled(sub, 1.0 if n == 'h1' else 1.07), 0.45)
    # a thin warm rim light on the upper-left edges
    a = s2[..., 3]; edge = np.clip(a - np.roll(np.roll(blur(np.repeat(s2[..., 3:], 4, 2), 2)[..., 0], 3, 0), 3, 1), 0, 1)
    s2[..., :3] = np.clip(s2[..., :3] + edge[..., None] * np.array([1.0, 0.85, 0.6]) * 0.45, 0, 1)
    out = over(over(calm, shadow_of(s2, 6, 9, 7, 0.5)), s2)
    img(calm).save(MESH / f'{n}_plate.png'); img(s2).save(MESH / f'{n}_subject.png'); img(out).save(SYM / f'{n}.png')
    print('polished', n)

for n, (light, deep) in LETTERS.items():
    plate, sub = load(BACKUP / f'{n}_plate.png'), load(BACKUP / f'{n}_subject.png')
    # aged parchment: the pale porcelain (low saturation) is warmed and dimmed, darker toward its edges; the copper
    # border (saturated) is kept
    rgb = plate[..., :3]; sat = rgb.max(2) - rgb.min(2); pale = np.clip((0.22 - sat) / 0.12, 0, 1)[..., None]
    aged = rgb * np.array([0.9, 0.78, 0.6]) * (0.76 - 0.22 * np.clip(radial / 0.5, 0, 1) ** 2)[..., None]
    p2 = plate.copy(); p2[..., :3] = rgb * (1 - pale) + aged * pale
    # the letter: its dark face takes the metal through its own carving, lighter toward the top; the cream bevel
    # becomes brass
    s = sub.copy(); lum = s[..., :3].mean(2); face = np.clip((0.45 - lum) / 0.25, 0, 1)[..., None]
    ys = np.nonzero(s[..., 3] > 0.5)[0]; top, bot = (ys.min(), ys.max()) if len(ys) else (0, 511)
    v = np.clip((np.arange(512)[:, None] - top) / max(1, bot - top), 0, 1)[..., None]
    metal = (np.array(light) / 255 * (1 - v) + np.array(deep) / 255 * v) * (0.55 + 1.1 * lum[..., None] + 0.25 * (1 - v))
    bevel = s[..., :3] * np.array([1.0, 0.86, 0.6])
    s[..., :3] = np.clip(metal * face + bevel * (1 - face), 0, 1)
    out = over(over(p2, shadow_of(s, 5, 8, 6, 0.55)), s)
    img(p2).save(MESH / f'{n}_plate.png'); img(s).save(MESH / f'{n}_subject.png'); img(out).save(SYM / f'{n}.png')
    print('polished', n)
