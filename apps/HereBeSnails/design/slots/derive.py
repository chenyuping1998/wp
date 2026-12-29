"""Two pictures that are made from ones that were painted already. Both can be run again at any time.

  python3 design/slots/derive.py [shell | gold]     (default: both)

shell   reward/shell.webp: the big shell of the MAX WIN page (win/bg_max.webp), cut out along its own contour. It hangs in the
        ring of a snail that has fallen, and lies on the page that turns back to the main game.
gold    scenes/paint.webp: what is in the pot beside the scribe of GILT TRIP is gold for the pages, not blue ink. The blue
        alone changes its colour, light and dark stay as they were painted; a pot that is gold already is left alone.
"""
import sys
from pathlib import Path

import numpy as np
from PIL import Image
from scipy import ndimage

ART = Path(__file__).resolve().parents[2] / "static/assets/sprites/marg"
SHELL_HIGH = 440


def shell():
    painted = Image.open(ART / "win/bg_max.webp").convert("RGB")
    rgb = np.asarray(painted).astype(float)
    high, wide = rgb.shape[:2]
    dark = rgb.max(axis=2) < 118
    # everything that is not contour and hangs together with the middle of the shell, then all it encloses
    ys, xs = np.ogrid[:high, :wide]
    inside = np.zeros_like(dark)
    parts, _ = ndimage.label(~dark)
    r, g, b = rgb[..., 0], rgb[..., 1], rgb[..., 2]
    # the parchment of it, and the shade in its mouth
    cream = (r > 135) & (r - b < 85) & (r >= g) & (r - g < 50)
    green = (g > r + 25) & (g > b)
    for part in np.unique(parts[(cream | green) & ~dark & (abs(xs - 0.5 * wide) < 0.28 * wide)]):
        own = parts == part
        if part and own.sum() > 1500 and (cream | green)[own].mean() > 0.85:
            inside |= own
    # the contours between them, and the one round them all: as wide as it was painted, and nothing beyond it
    body = ndimage.binary_fill_holes(ndimage.binary_closing(np.pad(inside, 40), iterations=16))[40:-40, 40:-40]
    body = ndimage.binary_opening(body, iterations=12)
    rim = ndimage.binary_dilation(body, iterations=17) & (dark | body)
    whole = ndimage.binary_opening(ndimage.binary_fill_holes(rim | body), iterations=9)
    parts, n = ndimage.label(whole)
    whole = parts == 1 + np.argmax(ndimage.sum(whole, parts, range(1, n + 1)))
    alpha = np.clip(ndimage.gaussian_filter(whole.astype(float), 1.2) * 2 - 1, 0, 1)
    rows, columns = np.where(whole)
    box = (columns.min() - 4, max(0, rows.min() - 4), columns.max() + 5, rows.max() + 5)
    cut = Image.merge("RGBA", [*painted.split(), Image.fromarray((alpha * 255).astype("uint8"))]).crop(box)
    size = (round(cut.width * SHELL_HIGH / cut.height), SHELL_HIGH)
    cut = cut.convert("RGBa").resize(size, Image.LANCZOS).convert("RGBA")
    cut.save(ART / "reward/shell.webp", "WEBP", quality=88, method=6)
    print("reward/shell.webp", cut.size)


def gold():
    file = ART / "scenes/paint.webp"
    pot = Image.open(file).convert("RGBA")
    data = np.asarray(pot).astype(float)
    r, g, b, a = (data[..., i] for i in range(4))
    # how blue a pixel is: the contour and the light on the paint keep their own colour as far as they have one
    blue = np.clip((b - np.maximum(r, g * 0.98)) / 60, 0, 1) * (a > 0)
    if blue.sum() < 200:
        return print("scenes/paint.webp has no blue in it")
    light = data[..., :3] @ [0.3, 0.55, 0.15]
    middle = np.median(light[blue > 0.95])
    ratio = (light / middle)[..., None]
    paint = np.array([226, 166, 38.0])
    # darker: towards the brown of the contour; lighter: towards the parchment
    shade = np.where(ratio < 1, paint * ratio ** np.array([0.8, 1.0, 1.3]), paint + (np.array([255, 243, 205]) - paint) * np.clip((ratio - 1) / 1.1, 0, 1))
    out = data.copy()
    out[..., :3] = data[..., :3] * (1 - blue[..., None]) + np.clip(shade, 0, 255) * blue[..., None]
    Image.fromarray(np.round(out).astype("uint8")).save(file, "WEBP", quality=92, method=6)
    print("scenes/paint.webp:", int(blue.sum()), "px of blue are gold")


if __name__ == "__main__":
    for step in sys.argv[1:] or ["shell", "gold"]:
        {"shell": shell, "gold": gold}[step]()
