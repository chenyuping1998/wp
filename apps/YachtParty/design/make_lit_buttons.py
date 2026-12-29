"""Lit (hover) versions of the painted round buttons, made from the painted art itself.

12-08 (package QA): the menu key lit up by stacking a second, larger rope ring over its own one, and the - / + keys
only grew 4 %. These keys are painted with their own cream plate and rope, so a lit state is the same drawing with
the cream face warmed to the hover plate's colour (ypUiButtonHover): only the face inside the navy inner line is
recoloured, the rope, the line and the ink glyph keep their painted pixels (the glyph's navy barely moves under the
factor). The auto / turbo keys showing ON get a paler mustard face for hover the same way.

Run: /Applications/anaconda3/bin/python3 design/make_lit_buttons.py
"""

from pathlib import Path

import numpy as np
from PIL import Image

ART = Path(__file__).resolve().parent.parent / 'static' / 'assets' / 'yacht'


def mean_face(name: str, r1: float = 0.55) -> np.ndarray:
    a = np.asarray(Image.open(ART / f'{name}.png').convert('RGBA')).astype(float)
    h, w = a.shape[:2]
    yy, xx = np.mgrid[:h, :w]
    r = np.hypot(xx - w / 2 + 0.5, yy - h / 2 + 0.5) / (w / 2)
    m = (r < r1) & (a[..., 3] > 250)
    return a[m][:, :3].mean(0)


def recolour(src: str, out: str, face_r: float, fn) -> None:
    im = Image.open(ART / f'{src}.png').convert('RGBA')
    a = np.asarray(im).astype(float)
    h, w = a.shape[:2]
    yy, xx = np.mgrid[:h, :w]
    r = np.hypot(xx - w / 2 + 0.5, yy - h / 2 + 0.5) / (w / 2)
    # full inside the face, fading out over the navy inner line (which is dark and barely changes anyway)
    k = np.clip((face_r + 0.012 - r) / 0.024, 0, 1)[..., None]
    rgb = a[..., :3]
    a[..., :3] = rgb * (1 - k) + fn(rgb) * k
    Image.fromarray(np.clip(a, 0, 255).round().astype(np.uint8), 'RGBA').save(ART / f'{out}.webp', lossless=True, method=6)
    print('wrote', out)


cream = mean_face('ypUiButton')
lit = mean_face('ypUiButtonHover')
factor = lit / cream  # warm the cream face to the hover plate's colour, keeping the paper grain

for name in ('ypIconMenu', 'ypIconMenuExit', 'ypIconIncrease', 'ypIconDecrease'):
    # these icons' face runs to r = 0.785 of the half-width (navy inner line at 0.80)
    recolour(name, f'{name}Lit', 0.785, lambda c: c * factor)

# ON + hover: the mustard face lifted 40 % toward white (button face runs to r = 0.82, line at 0.84)
recolour('ypUiButtonOn', 'ypUiButtonOnHover', 0.81, lambda c: 255 - (255 - c) * 0.6)


# 12-08 (package QA): the menu's music row had no muted look. The painted cross of ypIconSoundOff is lifted off its
# cream face (alpha from how far each pixel is from the cream toward the navy ink) so the music note can carry the same
# painted cross when its volume is 0.
def lift_cross() -> None:
    a = np.asarray(Image.open(ART / 'ypIconSoundOff.png').convert('RGBA')).astype(float)
    h, w = a.shape[:2]
    yy, xx = np.mgrid[:h, :w]
    r = np.hypot(xx - w / 2 + 0.5, yy - h / 2 + 0.5) / (w / 2)
    lum = a[..., :3].mean(-1)
    face, ink = 245.0, 45.0
    alpha = np.clip((face - lum) / (face - ink), 0, 1) * (r < 0.74) * (xx >= 126)
    ys, xs = np.nonzero(alpha > 0.05)
    x0, x1, y0, y1 = xs.min() - 2, xs.max() + 3, ys.min() - 2, ys.max() + 3
    side = max(x1 - x0, y1 - y0)
    out = np.zeros((side, side, 4))
    cx, cy = (x0 + x1) // 2, (y0 + y1) // 2
    sx, sy = cx - side // 2, cy - side // 2
    out[..., :3] = (29, 47, 79)
    out[..., 3] = alpha[sy : sy + side, sx : sx + side] * 255
    Image.fromarray(out.round().astype(np.uint8)).save(ART / 'ypGlyphMuteX.webp', lossless=True, method=6)
    print('wrote ypGlyphMuteX', side, 'px')


lift_cross()


# 12-08 (package QA): the host's card turned over in the plane in flight, so the emblem spent half the flight upside
# down and read as a dark blob. It now flips about its upright axis and shows its back while turned away: the same
# painted card with the emblem taken off (inpainted from the surrounding sand face).
def card_back() -> None:
    import cv2

    im = np.asarray(Image.open(ART / 'ypFlyHostCard.png').convert('RGBA'))
    h, w = im.shape[:2]
    rgb = im[..., :3].astype(int)
    yy, xx = np.mgrid[:h, :w]
    inner = (xx >= 16) & (xx <= 240) & (yy >= 62) & (yy <= 194)
    sand = np.array([248, 218, 165])
    off = np.abs(rgb - sand).sum(-1) > 40
    mask = (inner & off).astype(np.uint8) * 255
    mask = cv2.dilate(mask, np.ones((5, 5), np.uint8))
    bgr = cv2.cvtColor(im[..., :3], cv2.COLOR_RGB2BGR)
    filled = cv2.inpaint(bgr, mask, 9, cv2.INPAINT_TELEA)
    out = im.copy()
    out[..., :3] = cv2.cvtColor(filled, cv2.COLOR_BGR2RGB)
    Image.fromarray(out).save(ART / 'ypFlyHostCardBack.webp', lossless=True, method=6)
    print('wrote ypFlyHostCardBack')


card_back()
