"""Starboard Sweetheart: the lit state of the lamps painted on a background plate (house-rules C2, INTERIM run 2).

The BONUS lounge's ceiling lamps and the bar canopy's downlights are part of the painted plate. Each lamp's glass is
cut from the plate itself (a flood fill of its cream colour from a seed, bounded by the navy contour) and recoloured
to its lit state with the plate's own paper grain: sun yellow inside a white rim, the seven-ink palette, no glow
haze. backgroundScene.ts draws them over the plate (kind 'lit'); a warm run travels along each group.

    /Applications/anaconda3/bin/python3 design/cut_plate_lights.py

Writes static/assets/yacht/lights/<key>.png and design/plate_lights.json ({key: plate box}) for backgroundScene.ts.
"""
import json
from pathlib import Path

import numpy as np
from PIL import Image
from scipy import ndimage as ndi

APP = Path(__file__).resolve().parent.parent
OUT = APP / 'static/assets/yacht/lights'
SUN = np.array([244, 192, 74], float)
WHITE = np.array([251, 248, 240], float)

# plate key -> [(sprite key, seed (plate px), colour tolerance)]; seeds measured on the plates 12-06
PLATES = {
    'ypBgBonus': [('ypLitBonusL1', (437, 135), 30), ('ypLitBonusL2', (960, 135), 30), ('ypLitBonusL3', (1487, 135), 30),
                  ('ypLitBonusD1', (1710, 335), 26), ('ypLitBonusD2', (1765, 305), 26), ('ypLitBonusD3', (1870, 285), 26)],
    # run 2's own portrait plate (art/2026-12-06-batch-b-run2 bg-bonus-portrait-a): the same three ceiling lamps across
    # the top, the bar canopy's downlights at the right (measured 12-06)
    'ypBgBonusPortrait': [('ypLitBonusPL1', (140, 133), 30), ('ypLitBonusPL2', (540, 133), 30), ('ypLitBonusPL3', (940, 133), 30),
                          ('ypLitBonusPD1', (843, 1160), 26), ('ypLitBonusPD2', (910, 1125), 26), ('ypLitBonusPD3', (1025, 1102), 26)],
}


def glass(a: np.ndarray, seed, tol: int) -> np.ndarray:
    """soft mask (0..1) of the cream glass at `seed`: pixels near the seed's colour connected to it, inside a box"""
    x, y = seed; r = 220
    x0, y0 = max(0, x - r), max(0, y - r)
    sub = a[y0:y + r, x0:x + r]
    ref = np.median(a[y - 2:y + 3, x - 2:x + 3].reshape(-1, 3), 0)
    d = np.linalg.norm(sub - ref, axis=-1)
    lab, _ = ndi.label(d < tol)
    core = lab == lab[y - y0, x - x0]
    core = ndi.binary_fill_holes(ndi.binary_closing(core, iterations=2))
    # anti-aliased edge: half a pixel into the contour, softened by the colour distance there
    edge = ndi.binary_dilation(core, iterations=1) & ~core
    soft = core.astype(float)
    soft[edge] = np.clip(1 - (d[edge] - tol) / 60, 0, 1) * 0.8
    m = np.zeros(a.shape[:2]); m[y0:y0 + sub.shape[0], x0:x0 + sub.shape[1]] = soft
    return m


def lit(a: np.ndarray, m: np.ndarray):
    """the lit glass: sun yellow in a concentric ellipse at 0.8 of the glass, white around it (a small downlight is
    all sun yellow), the plate's grain kept"""
    ys, xs = np.where(m > 0.05)
    x0, x1, y0, y1 = xs.min() - 1, xs.max() + 2, ys.min() - 1, ys.max() + 2
    mm = m[y0:y1, x0:x1]; core = mm > 0.5
    cy, cx = np.argwhere(core).mean(0)
    hx, hy = (np.where(core.any(0))[0].ptp() + 1) / 2, (np.where(core.any(1))[0].ptp() + 1) / 2
    yy, xx = np.mgrid[0:mm.shape[0], 0:mm.shape[1]]
    r = np.sqrt(((xx - cx) / hx) ** 2 + ((yy - cy) / hy) ** 2)          # 1 on the glass edge
    k = 0.8 if hy >= 8 else 1.2
    t = np.clip((k - r) * max(hx, hy) / 1.2, 0, 1)[..., None]           # ~1 px soft step
    lum = a[y0:y1, x0:x1].mean(-1, keepdims=True)
    grain = lum / max(1.0, float(np.median(lum[core])))
    rgb = (WHITE * (1 - t) + SUN * t) * np.clip(grain, 0.92, 1.04)
    out = np.dstack([np.clip(rgb, 0, 255), mm * 255]).round().astype(np.uint8)
    return out, (int(x0), int(y0), int(x1), int(y1))


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    boxes = {}
    for plate, lamps in PLATES.items():
        a = np.asarray(Image.open(APP / 'static/assets/yacht' / f'{plate}.webp').convert('RGB')).astype(float)
        for key, seed, tol in lamps:
            m = glass(a, seed, tol)
            area = int((m > 0.5).sum())
            if not 80 < area < 40000:
                raise SystemExit(f'{key}: glass area {area} px at {seed} — seed off the glass?')
            img, box = lit(a, m)
            Image.fromarray(img).save(OUT / f'{key}.png', optimize=True)
            boxes[key] = {'plate': plate, 'box': box, 'area': area}
            print(key, box, area)
    (APP / 'design/plate_lights.json').write_text(json.dumps(boxes, indent=1) + '\n')


if __name__ == '__main__':
    main()
