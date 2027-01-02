"""Scarlet Draw background (2026-12-20): batch-3 plates and movable objects -> static/assets/sprites/bloomBackground.

Plates stay 1672x941 (the size BloomScene / Background.svelte lay out). Objects are trimmed and sized for the
scene: they move on the two sides only (the board covers the middle).
usage: python design/build_bloom_background.py
"""
from pathlib import Path

import cv2
import numpy as np
from PIL import Image

APP = Path(__file__).resolve().parents[1]
CELS = Path("E:/stake/proposals/ScarletDraw西部女槍手/cels")
OUT = APP / "static/assets/sprites/bloomBackground"
OUT.mkdir(parents=True, exist_ok=True)


def src(code):
    for d in ("batch3_fixed", "batch3"):
        p = CELS / d / f"{code}.png"
        if p.exists():
            return Image.open(p)
    raise SystemExit(code)


def trim(im, pad=4):
    a = np.asarray(im)[..., 3]
    ys, xs = np.where(a > 6)
    return im.crop((max(0, xs.min() - pad), max(0, ys.min() - pad), xs.max() + pad + 1, ys.max() + pad + 1))


def fit(im, w=None, h=None):
    k = (w / im.width) if w else (h / im.height)
    return im.resize((max(1, round(im.width * k)), max(1, round(im.height * k))), Image.LANCZOS)


for code, name in (("B3-bg-main", "main"), ("B3-bg-fg-scarlett", "fg_scarlett"), ("B3-bg-fg-delilah", "fg_delilah")):
    src(code).convert("RGB").save(OUT / f"{name}.webp", quality=90, method=6)

objs = {
    "mist": (trim(src("B3-obj-mist").convert("RGBA")), dict(w=900)),
    "moonbeam": (trim(src("B3-obj-moonbeam").convert("RGBA")), dict(h=640)),
    "vine_curtain": (trim(src("B3-obj-vine-curtain").convert("RGBA")), dict(h=560)),
}
for name, (im, size) in objs.items():
    fit(im, **size).save(OUT / f"{name}.webp", quality=92, method=6)

# the bloom pair shares one canvas so the cross-fade does not jump
op, cl = src("B3-obj-bloom-open").convert("RGBA"), src("B3-obj-bloom-closed").convert("RGBA")
a = np.maximum(np.asarray(op)[..., 3], np.asarray(cl)[..., 3])
ys, xs = np.where(a > 6)
box = (xs.min(), ys.min(), xs.max() + 1, ys.max() + 1)
for im, name in ((op, "bloom_open"), (cl, "bloom_closed")):
    fit(im.crop(box), w=340).save(OUT / f"{name}.webp", quality=92, method=6)

# bubbles: the set is one row of separate bubbles; keep the four largest, each on its own
bs = src("B3-obj-bubble-set").convert("RGBA")
n, lab, st, _ = cv2.connectedComponentsWithStats((np.asarray(bs)[..., 3] > 20).astype(np.uint8))
comps = sorted([i for i in range(1, n) if st[i, 4] > 400], key=lambda i: -st[i, 4])[:4]
for k, i in enumerate(sorted(comps, key=lambda i: st[i, 0])):
    x, y, w, h = st[i, :4]
    b = bs.crop((x - 3, y - 3, x + w + 3, y + h + 3))
    fit(b, w=64).save(OUT / f"bubble_{k}.webp", quality=92, method=6)
print(sorted(p.name for p in OUT.iterdir()))
