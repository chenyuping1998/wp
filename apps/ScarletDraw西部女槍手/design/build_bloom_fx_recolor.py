"""12-20: recolour the two Fang additive sheets that still read as blood (red crescents).

fx_tease  (anticipation column)  -> moonlight lilac, white at the core
fx_bigwin (big-win swirl)        -> petal rose to pale gold
The sheets are drawn with add blending, so only colour changes; luminance and alpha are kept.
Originals are kept in design/source/fang_fx/ so this can be re-run.
"""
from pathlib import Path
import numpy as np
from PIL import Image

APP = Path(__file__).resolve().parents[1]
FX = APP / "static/assets/sprites/blenderFx"
SRC = APP / "design/source/fang_fx"
SRC.mkdir(parents=True, exist_ok=True)

RAMPS = {
    "fx_tease": [(0, (40, 30, 90)), (.45, (150, 130, 235)), (.8, (214, 205, 255)), (1, (255, 255, 255))],
    "fx_bigwin": [(0, (70, 25, 60)), (.4, (226, 120, 176)), (.75, (246, 206, 150)), (1, (255, 248, 228))],
}

for name, ramp in RAMPS.items():
    keep = SRC / f"{name}.webp"
    if not keep.exists():
        keep.write_bytes((FX / f"{name}.webp").read_bytes())
    im = np.asarray(Image.open(keep).convert("RGBA"), np.float32) / 255
    lum = im[..., :3].max(-1)                       # red sheet: brightness lives in R
    xs = [p for p, _ in ramp]
    out = np.stack([np.interp(lum, xs, [c[i] / 255 for _, c in ramp]) for i in range(3)], -1) * lum[..., None] ** .15
    rgba = np.concatenate([out, im[..., 3:]], -1)
    Image.fromarray((rgba.clip(0, 1) * 255).astype(np.uint8)).save(FX / f"{name}.webp", quality=88, method=6)
    print(name)
