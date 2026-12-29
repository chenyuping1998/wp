"""Guest tier tiles: one ground colour per tier (Stone 2026-12-06, option A in
new-games/yacht-party/qa/2026-12-06-anticipation/guest_tiers_mock.jpg).

    /Applications/anaconda3/bin/python3 -I design/tier_tiles.py

Why: the four FREE GAME guests sat on the same teal ground, so a 500x guest read like a 2x one (and the tier-2 teal
plaque vanished on the teal ground). The reference's prize tiers read by tag colour and size, the top tier overflowing
its cell. Tier 1 keeps teal; tier 2 cobalt; tier 3 plum; tier 4 gold with sunburst rays. The size step (tier 3 1.06x,
tier 4 1.18x) is code: constants.ts presenceScale.

Recolours the shipped rest tile static/assets/yacht/ypF<t>.png and its drawn act static/assets/symbolFrames/ypF<t>f<2..7>.webp
for t = 2..4, keeping the painted grain (each pixel keeps its offset from the flat teal). Idempotent: the untouched
originals are kept in design/_tier_src_1206/ and every run works from them. If an installer (install_symbols_a.py,
art/2026-12-06-symbol-frames/process.py --export) has since replaced a file, its hash no longer matches this script's
last output (design/tier_tiles.json) and the new file is taken as the original. Re-run after any such install.

12-23: the sources in design/_tier_src_1206 still have the rope ring. After this script run
design/strip_rope_rings.py (it takes the ring off and enlarges the card; idempotent).
"""
import hashlib, json, math, shutil
from pathlib import Path

import numpy as np
from PIL import Image
from scipy import ndimage

APP = Path(__file__).resolve().parents[1]
TILES = APP / 'static/assets/yacht'
FRAMES = APP / 'static/assets/symbolFrames'
KEEP = APP / 'design/_tier_src_1206'
REC = APP / 'design/tier_tiles.json'
TEAL = np.array([14, 108, 114], float)
MIN_AREA = 400
FRINGE = 3
GROUND = {2: (36, 84, 150), 3: (104, 52, 112), 4: (240, 178, 50)}
RAYS = {4: (250, 214, 110)}


def sha(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()[:16]


def ground_mask(a: np.ndarray) -> np.ndarray:
    """The teal ground, its shading included. Near the flat teal by distance; plus any teal-hued pixel (green and
    blue well above red) in a region of at least MIN_AREA px - the drawn acts put a darker / lighter teal shade
    behind the figure that the distance alone misses, and the area floor keeps small teal bits of the figure
    (an iris) out."""
    d = np.sqrt(((a[..., :3] - TEAL) ** 2).sum(-1))
    near = np.clip((48 - d) / 20, 0, 1)
    r, g, b = a[..., 0], a[..., 1], a[..., 2]
    hue = np.clip((np.minimum(g - r, b - r) - 28) / 20, 0, 1) * np.clip((60 - np.abs(g - b)) / 20, 0, 1)
    lab, n = ndimage.label(hue > 0)
    if n:
        area = ndimage.sum(np.ones_like(hue), lab, index=np.arange(1, n + 1))
        keep = np.concatenate([[False], area >= MIN_AREA])[lab]
        hue = hue * keep
    m = np.maximum(near, hue)
    # the blend ring round anything drawn on the ground (the pale floor line, a hand): pixels part teal, part the
    # other colour, missed by both tests above and left as a green fringe on the new ground. Within FRINGE px of the
    # ground, a pixel still leaning teal (green and blue above red) and not ink-dark joins in proportion.
    core = m > 0.5
    band = ndimage.binary_dilation(core, iterations=FRINGE) & ~core
    lum = a[..., :3].mean(-1)
    lean = np.clip(np.minimum(g - r, b - r) / 30, 0, 1) * (lum > 90)
    return np.maximum(m, lean * band)


def recolour(img: Image.Image, tier: int) -> Image.Image:
    a = np.array(img.convert('RGBA')).astype(float)
    m = ground_mask(a)
    grain = (a[..., :3] - TEAL).mean(-1, keepdims=True)
    new = np.clip(np.array(GROUND[tier], float) + grain, 0, 255)
    if tier in RAYS:
        h, w = a.shape[:2]
        yy, xx = np.mgrid[0:h, 0:w]
        ang = np.arctan2(yy - h * 0.42, xx - w / 2)
        stripe = ((ang / (2 * math.pi) * 16) % 1 < 0.5)[..., None]
        ray = np.clip(np.array(RAYS[tier], float) + grain, 0, 255)
        new = np.where(stripe, ray, new)
    a[..., :3] = a[..., :3] * (1 - m[..., None]) + new * m[..., None]
    return Image.fromarray(a.round().astype(np.uint8))


def main() -> None:
    rec = json.loads(REC.read_text()) if REC.exists() else {}
    KEEP.mkdir(exist_ok=True)
    targets = []
    for t in GROUND:
        targets.append((TILES / f'ypF{t}.png', t))
        targets += [(FRAMES / f'ypF{t}f{i}.webp', t) for i in range(2, 8)]
    for path, tier in targets:
        kept = KEEP / path.name
        last = rec.get(path.name, {}).get('out')
        if not kept.exists() or (last and sha(path) != last):
            shutil.copy2(path, kept)          # first run, or an installer replaced the file since
        out = recolour(Image.open(kept), tier)
        if path.suffix == '.webp':
            out.save(path, 'WEBP', quality=92, method=6)
        else:
            out.save(path, optimize=True)
        rec[path.name] = {'src': sha(kept), 'out': sha(path), 'tier': tier}
    REC.write_text(json.dumps(rec, indent=1))
    print(f'recoloured {len(targets)} files; originals in {KEEP}')


if __name__ == '__main__':
    main()
