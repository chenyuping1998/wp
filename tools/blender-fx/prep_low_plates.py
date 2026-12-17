"""Low symbols ship as one picture (plate + letter) and the letter alone; make the empty plate by painting over the
letter with the stone around it.   python tools/blender-fx/prep_low_plates.py <sprites dir> <out dir> l1 l2 ..."""
import sys
from pathlib import Path
import numpy as np
from PIL import Image, ImageFilter
from scipy.ndimage import gaussian_filter

SRC, OUT = Path(sys.argv[1]), Path(sys.argv[2]); OUT.mkdir(parents=True, exist_ok=True)
for n in sys.argv[3:]:
    full = np.asarray(Image.open(SRC / f'{n}.webp').convert('RGBA'), np.float32)
    letter = Image.open(SRC / f'{n}_letter.webp').convert('RGBA').getchannel('A').filter(ImageFilter.MaxFilter(9))
    hole = np.asarray(letter, np.float32)[..., None] / 255
    rgb = full[..., :3] * (1 - hole); weight = 1 - hole[..., 0]
    for radius in (24, 10, 4):
        br = np.stack([gaussian_filter(rgb[..., c], radius) for c in range(3)], axis=2); bw = gaussian_filter(weight, radius)[..., None]
        rgb = full[..., :3] * (1 - hole) + br / np.maximum(bw, 1e-4) * hole; weight = np.ones_like(weight)
    rgb = rgb + np.random.default_rng(3).normal(0, 6, rgb.shape[:2])[..., None] * hole       # the stone's grain back over the fill
    Image.fromarray(np.concatenate([np.clip(rgb, 0, 255), full[..., 3:]], axis=2).astype(np.uint8), 'RGBA').save(OUT / f'{n}_plate.png')
    print(n)
