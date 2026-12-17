"""Polish pass on Go Banalchemy's Wild and Scatter (2026-11-15), the companion of polish_symbols.py — from the game's
OWN art, nothing redrawn, ALPHA KEPT BIT FOR BIT (the W rig's geometry, the S shadow and the act cut-outs stay valid).

    python design/polish_ws.py      (backs the originals up once; then re-run design/w_blink.py for the W's lids)

  * W, the portrait in its tile: the face was lit as flat as the slate behind it. -> a warm key light on the face
    and goggles, the slate round him a touch darker and calmer (so he comes forward), the goggle glass glowing a
    little, and a light local contrast. Every step is pixel-local or a fixed light map, so w_blink.py, which paints
    the lids from this same picture, matches it.
  * S, the medallion: the bananas sat on the copper at the same brightness as the ring. -> a soft golden light
    behind the bananas, the amber gems lit from inside, the ring's darkest grooves deepened and a light local
    contrast. s_subject is the art itself (make_alchemy_layers.py), so it is written too.
Originals: design/source/symbols_before_polish_20261115/ (w.png, s.png).
"""
import shutil
from pathlib import Path
import numpy as np
from PIL import Image
from scipy.ndimage import gaussian_filter

APP = Path(__file__).resolve().parents[1]
SYM, MESH = APP / 'static/assets/sprites/goBanalchemySymbols', APP / 'static/assets/sprites/goBanalchemyMesh'
BACKUP = APP / 'design/source/symbols_before_polish_20261115'
BACKUP.mkdir(parents=True, exist_ok=True)
for n in ('w', 's'):
    if not (BACKUP / f'{n}.png').exists(): shutil.copy2(SYM / f'{n}.png', BACKUP / f'{n}.png')


def load(p): return np.asarray(Image.open(p).convert('RGBA')).astype(np.float64) / 255
def save(a, p): Image.fromarray((np.clip(a, 0, 1) * 255 + 0.5).astype('uint8'), 'RGBA').save(p)
def gblur(x, r): return np.stack([gaussian_filter(x[..., c], r) for c in range(x.shape[2])], 2)
def clarity(rgb, r, amt): return rgb + amt * (rgb - gblur(rgb, r))


W = 512
yy, xx = np.mgrid[0:W, 0:W] / (W - 1)

# ── W
a = load(BACKUP / 'w.png'); rgb = a[..., :3]
lum = rgb.mean(2, keepdims=True)
# the slate: dark, low-saturation pixels away from the face; calmed (blend toward its blur) and dimmed a little
sat = (rgb.max(2) - rgb.min(2))[..., None]
face_light = np.exp(-(((xx - 0.60) / 0.24) ** 2 + ((yy - 0.40) / 0.26) ** 2))[..., None]   # face + goggles
slate = np.clip((0.30 - lum) / 0.15, 0, 1) * np.clip((0.22 - sat) / 0.12, 0, 1) * (1 - face_light)
out = rgb * (1 - 0.35 * slate) + gblur(rgb, 2.5) * 0.35 * slate
out = out * (1 - 0.18 * slate)
# the warm key on the face
out = out * (1 + 0.16 * face_light * np.array([1.0, 0.92, 0.78]))
# the goggle glass glows: saturated green pixels lifted toward a brighter green
green = np.clip((rgb[..., 1:2] - np.maximum(rgb[..., :1], rgb[..., 2:3]) - 0.12) / 0.15, 0, 1)
out = out + green * 0.18 * np.array([0.45, 1.0, 0.55]) * (1 - out)
out = clarity(out, 2.0, 0.30)
b = a.copy(); b[..., :3] = out
save(b, SYM / 'w.png'); print('polished w')

# ── S
a = load(BACKUP / 's.png'); rgb = a[..., :3]; al = a[..., 3:]
lum = rgb.mean(2, keepdims=True); sat = (rgb.max(2) - rgb.min(2))[..., None]
r = np.hypot(xx - 0.5, yy - 0.5)[..., None]
# bananas = bright yellow (high R and G, lower B) inside the ring
yellow = np.clip((np.minimum(rgb[..., :1], rgb[..., 1:2]) - rgb[..., 2:3] - 0.25) / 0.2, 0, 1) * (r < 0.36)
behind = np.exp(-(r / 0.24) ** 2) * (1 - yellow)                          # light round the bananas, not on them
out = rgb + behind * 0.16 * np.array([1.0, 0.75, 0.35]) * (1 - rgb)
out = out * (1 + 0.08 * yellow)                                          # the bananas a little brighter
# amber gems: saturated orange highlights lit from inside
amber = np.clip((rgb[..., :1] - rgb[..., 2:3] - 0.45) / 0.2, 0, 1) * np.clip((lum - 0.35) / 0.2, 0, 1) * (r > 0.30)
out = out + amber * 0.22 * np.array([1.0, 0.7, 0.3]) * (1 - out)
# deepen the darkest grooves of the ring
out = out * (1 - 0.18 * np.clip((0.18 - lum) / 0.12, 0, 1))
out = clarity(out, 2.0, 0.28)
b = a.copy(); b[..., :3] = out
save(b, SYM / 's.png'); save(b, MESH / 's_subject.png'); print('polished s')

# before / after
sheet = Image.new('RGBA', (360 * 2, 360 * 2), (20, 14, 40, 255))
for k, n in enumerate(('w', 's')):
    for row, d in enumerate((BACKUP, SYM)):
        t = Image.open(d / f'{n}.png').convert('RGBA').resize((360, 360), Image.LANCZOS); sheet.alpha_composite(t, (k * 360, row * 360))
sheet.save(APP / 'design/source/polish_ws_before_after.png'); print('sheet')
