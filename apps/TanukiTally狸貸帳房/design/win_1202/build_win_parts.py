"""Painted parts for the symbol win (Tunnel Teller 2026-12-02, review "symbol win animations could be improved").

Game:   static/assets/tunnel/ttWinFrame.webp  the cards' own wooden frame, wood recoloured gold, picture field
        transparent: laid over a winning framed card (replaces the code-drawn outline). Lossless.
Offline (design/win_1202/out/, not shipped):
  ttLowCard.png    a low card with its near-black picture field empty (the three lows share the frame);
                   the base the drawn low win frames are composited on
                   (new-games/tunnel-teller/art/2026-12-02-low-win-frames/tools/process.py)
  The cut-out parts below were a program version of the lows' win move, filmed beside the drawn one;
  Stone picked the drawn frames (12-02), so they are kept here for the record only:
  ttSubL1a/b.png   the ore rock split along its vermilion vein (a = upper part, b = lower part incl. the vein)
  ttSubL2.png      the gear      ttSubL3.png  the rope coil
Sub-part positions are the centre of each crop relative to the card centre, in 512-px card units.
python3 build_win_parts.py
"""
from pathlib import Path
import json
import numpy as np
from PIL import Image
from scipy import ndimage as ndi

APP = Path(__file__).resolve().parents[2]
A = APP / 'static/assets/tunnel'
OUT = Path(__file__).resolve().parent / 'out'; OUT.mkdir(exist_ok=True)
FIELD = np.array([24, 20, 19])
WIN = (60, 64, 448, 450)  # picture field window inside the frame (x0, y0, x1, y1), measured on ttH1's cream field

def load(n):
    return np.array(Image.open(A / f'{n}.png').convert('RGBA')).astype(np.float64)

def save(arr, name):
    Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8)).save(OUT / name, optimize=True)

parts = {}

# ── gilded frame ─────────────────────────────────────────────────────────────
h1 = load('ttH1')
frame = h1.copy()
x0, y0, x1, y1 = WIN
frame[y0 - 4:y1 + 4, x0 - 4:x1 + 4, 3] = 0  # field + its 4-px inner lip off: the card's own lip stays visible
r, g, b = frame[..., 0], frame[..., 1], frame[..., 2]
lum = 0.3 * r + 0.59 * g + 0.11 * b
wood = (r > 120) & (r - g > 60)           # vermilion grain -> warm gold, carved ink kept
goldp = (r > 180) & (g > 120) & (b < 110)  # gold corner plates -> a touch brighter
t = np.clip((lum - 40) / 110, 0, 1)[..., None]
gilt = np.array([246, 192, 64]) * t + np.array([150, 96, 20]) * (1 - t)
frame[..., :3] = np.where(wood[..., None], gilt, frame[..., :3])
frame[..., :3] = np.where(goldp[..., None], np.minimum(255, frame[..., :3] * 1.08 + 8), frame[..., :3])
save(frame, 'ttWinFrame.png')
import subprocess
subprocess.run(['cwebp', '-quiet', '-lossless', '-exact', '-m', '6', str(OUT / 'ttWinFrame.png'), '-o', str(A / 'ttWinFrame.webp')], check=True)
assert np.array_equal(np.array(Image.open(OUT / 'ttWinFrame.png').convert('RGBA')), np.array(Image.open(A / 'ttWinFrame.webp').convert('RGBA')))

# ── low cards: empty card + subjects ────────────────────────────────────────
inner = np.zeros((512, 512), bool); inner[y0 + 2:y1 - 2, x0 + 2:x1 - 2] = True
def subject_mask(im):
    d = np.abs(im[..., :3] - FIELD).max(2)
    m = (d > 12) & inner
    m = ndi.binary_opening(m, iterations=1)
    lab, n = ndi.label(m)
    sizes = ndi.sum(m, lab, range(1, n + 1))
    keep = np.isin(lab, [i + 1 for i, s in enumerate(sizes) if s > 400])
    keep = ndi.binary_fill_holes(ndi.binary_closing(keep, iterations=3))
    return ndi.binary_dilation(keep, iterations=2) & inner

card = load('ttL1').copy()
card[y0:y1, x0:x1, :3] = FIELD
card[y0:y1, x0:x1, 3] = 255
save(card, 'ttLowCard.png')

def crop_part(im, mask, name):
    ys, xs = np.nonzero(mask)
    yA, yB, xA, xB = ys.min() - 2, ys.max() + 3, xs.min() - 2, xs.max() + 3
    out = im[yA:yB, xA:xB].copy()
    a = ndi.gaussian_filter(mask[yA:yB, xA:xB].astype(float), 0.6)
    out[..., 3] = np.minimum(out[..., 3], a * 255)
    save(out, name)
    parts[name[:-4]] = {'x0': float(xA - 256), 'y0': float(yA - 256), 'w': int(xB - xA), 'h': int(yB - yA)}
    return ys, xs

im = load('ttL2'); m2 = subject_mask(im); ys, xs = crop_part(im, m2, 'ttSubL2.png')
parts['ttSubL2'].update(px=float(xs.mean() - 256), py=float(ys.mean() - 256))   # the gear turns about its hub
im = load('ttL3'); m3 = subject_mask(im); ys, xs = crop_part(im, m3, 'ttSubL3.png')
parts['ttSubL3'].update(px=float(xs.mean() - 256), py=float(ys.max() - 256))    # the coil springs from its foot

# the rock: split along the vein (vermilion stripe), the upper part lifts in the game
im = load('ttL1'); m = subject_mask(im)
vein = (im[..., 0] > 140) & (im[..., 1] < 100) & (im[..., 0] - im[..., 1] > 70) & m
ys, xs = np.nonzero(vein)
c = np.array([xs.mean(), ys.mean()]); u, s, vt = np.linalg.svd(np.stack([xs - c[0], ys - c[1]], 1), full_matrices=False)
dirv = vt[0]; nrm = np.array([-dirv[1], dirv[0]])
if nrm[1] > 0: nrm = -nrm  # normal points up
Y, X = np.mgrid[0:512, 0:512]
side = (X - c[0]) * nrm[0] + (Y - c[1]) * nrm[1]
# the vein's own band goes with the lower part; the upper part starts just above it
vein_band = ndi.binary_dilation(vein, iterations=3)
upper = m & (side > 0) & ~vein_band
lower = m & ~upper
# the cut edge of the upper part gets the carving ink the rest of the outline has (3 px)
cut = upper & ~ndi.binary_erosion(upper, iterations=3) & ndi.binary_dilation(lower, iterations=4)
im_up = im.copy(); im_up[cut, :3] = [28, 22, 20]
crop_part(im_up, upper, 'ttSubL1a.png')
crop_part(im, lower, 'ttSubL1b.png')
for k in ('ttSubL1a', 'ttSubL1b'):
    parts[k].update(px=float(c[0] - 256), py=float(c[1] - 256))
parts['vein'] = {'nx': float(nrm[0]), 'ny': float(nrm[1])}   # unit normal of the vein, pointing up

(OUT / 'winParts.json').write_text(json.dumps(parts, indent=1))
print(json.dumps(parts))

# ── the two-dynamite tease: a whole reel framed in the gilded timber (2026-12-02) ────────────
# The gilded card frame's top and bottom (with their corner plates) and its side band tiled between them,
# alternate tiles mirrored top-to-bottom so the grain does not repeat visibly. 512 x 1536 = one reel of 3 cells.
gf = np.array(Image.open(OUT / 'ttWinFrame.png').convert('RGBA')).astype(np.float64)
TOP, BOT = 150, 362            # rows kept as the top / bottom pieces (corner plates end ~120 / start ~392)
band = gf[TOP:BOT]             # side band (212 rows: both side posts, transparent middle)
col = np.zeros((1536, 512, 4))
col[:TOP] = gf[:TOP]
col[1536 - (512 - BOT):] = gf[BOT:]
y, k = TOP, 0
while y < 1536 - (512 - BOT):
    piece = band if k % 2 == 0 else band[::-1]
    n = min(len(piece), 1536 - (512 - BOT) - y)
    col[y:y + n] = piece[:n]
    y += n; k += 1
save(col, 'ttTeaseFrame.png')
subprocess.run(['cwebp', '-quiet', '-lossless', '-exact', '-m', '6', str(OUT / 'ttTeaseFrame.png'), '-o', str(A / 'ttTeaseFrame.webp')], check=True)
print('tease frame', (A / 'ttTeaseFrame.webp').stat().st_size)
