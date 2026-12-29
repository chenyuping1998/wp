"""Lit (hover) versions of the painted round bar keys, made from the painted art itself.

12-08 (ported from Starboard Sweetheart's 12-08 package QA): the menu key lit up by laying the hover button plate
(ttUiButtonHover, its own brass ring) behind its own ring, so two rings showed; the - / + keys only grew 54 -> 58.
These keys are painted with their own cream face and brass ring, so a lit state is the same drawing with the cream
face warmed to the hover plate's colour: only the face inside the ink inner line is recoloured, the ring, the line and
the ink glyph keep their painted pixels (the glyph's near-black barely moves under the factor). The auto / turbo keys
showing ON get a paler face for hover the same way.

Radii measured on the art (radial luminance, 12-08): the icons' cream face runs to r = 0.70 of the half-width with the
ink inner line at 0.72-0.73; the plain button plates' face runs to 0.73 with the line at 0.76-0.77.

Run: /Applications/anaconda3/bin/python3 design/make_lit_buttons.py
"""

from pathlib import Path

import numpy as np
from PIL import Image

ART = Path(__file__).resolve().parent.parent / 'static' / 'assets' / 'tunnel'


def radius(a: np.ndarray) -> np.ndarray:
    h, w = a.shape[:2]
    yy, xx = np.mgrid[:h, :w]
    return np.hypot(xx - w / 2 + 0.5, yy - h / 2 + 0.5) / (w / 2)


def mean_face(name: str, r1: float = 0.55) -> np.ndarray:
    a = np.asarray(Image.open(ART / f'{name}.png').convert('RGBA')).astype(float)
    m = (radius(a) < r1) & (a[..., 3] > 250)
    return a[m][:, :3].mean(0)


def recolour(src: str, out: str, face_r: float, fn) -> None:
    a = np.asarray(Image.open(ART / f'{src}.png').convert('RGBA')).astype(float)
    # full inside the face, fading out over the ink inner line (which is dark and barely changes anyway)
    k = np.clip((face_r + 0.012 - radius(a)) / 0.024, 0, 1)[..., None]
    rgb = a[..., :3]
    a[..., :3] = rgb * (1 - k) + fn(rgb) * k
    Image.fromarray(np.clip(a, 0, 255).round().astype(np.uint8)).save(ART / f'{out}.webp', lossless=True, method=6)
    print('wrote', out)


cream = mean_face('ttUiButton')
lit = mean_face('ttUiButtonHover')
factor = lit / cream  # warm the cream face to the hover plate's colour, keeping the paper grain
print('cream', cream.round(1), 'hover', lit.round(1), 'factor', factor.round(3))

for name in ('ttIconMenu', 'ttIconMenuExit', 'ttIconIncrease', 'ttIconDecrease'):
    recolour(name, f'{name}Lit', 0.70, lambda c: c * factor)

# ON + hover: the ON face lifted 40 % toward white
recolour('ttUiButtonOn', 'ttUiButtonOnHover', 0.725, lambda c: 255 - (255 - c) * 0.6)


# The menu's music row had no muted look. The painted cross of ttIconSoundOff is lifted off its cream face so the music
# note can carry the same painted cross at volume 0: the cross is the largest dark connected part right of the speaker
# cone (12-08: a plain "right of x" cut also caught the ring's hatching and half the cross); its anti-aliased edge keeps
# an alpha from how far each pixel is from the cream toward the ink.
def lift_cross() -> None:
    from scipy import ndimage

    a = np.asarray(Image.open(ART / 'ttIconSoundOff.png').convert('RGBA')).astype(float)
    h, w = a.shape[:2]
    r = radius(a)
    lum = a[..., :3].mean(-1)
    lab, n = ndimage.label((lum < 110) & (r < 0.69))
    parts = [(int((lab == i).sum()), i) for i in range(1, n + 1) if np.nonzero(lab == i)[1].mean() > w * 0.55]
    core = lab == max(parts)[1]
    near = ndimage.binary_dilation(core, iterations=6)
    face = float(np.median(lum[(r > 0.6) & (r < 0.68)]))
    ink_rgb = a[..., :3][core].mean(0)
    alpha = np.clip((face - lum) / (face - ink_rgb.mean()), 0, 1) * near
    ys, xs = np.nonzero(alpha > 0.05)
    x0, x1, y0, y1 = xs.min() - 2, xs.max() + 3, ys.min() - 2, ys.max() + 3
    side = max(x1 - x0, y1 - y0)
    out = np.zeros((side, side, 4))
    cx, cy = (x0 + x1) // 2, (y0 + y1) // 2
    sx, sy = cx - side // 2, cy - side // 2
    out[..., :3] = ink_rgb
    out[..., 3] = alpha[sy : sy + side, sx : sx + side] * 255
    Image.fromarray(out.round().astype(np.uint8)).save(ART / 'ttGlyphMuteX.webp', lossless=True, method=6)
    print('wrote ttGlyphMuteX', side, 'px of', w, '- face', round(face), 'ink', ink_rgb.round())


lift_cross()
