"""Midnight Bloom moth (2026-12-20, batch 4): the night moth replaces the Fang bat everywhere FangBatActor flies
(win lines, the free-games transition, the scatter burst).

B4-moth-spread is the approved drawing; B4-moth-body is the same moth with the wings edited out. The body layer is
the body image itself (its fur was repainted, so it is never mixed with the spread's); the wings are the spread's
pixels outside the body's core, so they run a few px under the body edge and no gap opens when they beat.
Laid on the bat's registration (FangBatActor: wing hinges at 103,146 and 153,146 of 256, 512 px textures).
usage: python design/build_bloom_moth.py
"""
from pathlib import Path

import cv2
import numpy as np
from PIL import Image

APP = Path(__file__).resolve().parents[1]
C = Path("E:/stake/proposals/MidnightBloom午夜花開/cels/batch4")
OUT = APP / "static/assets/sprites/bloomMoth"
OUT.mkdir(parents=True, exist_ok=True)
N = 512
HINGE_Y, CX, HALF = 560, 627, 104       # measured on the 1254 drawing: thorax row, body centre, body half-width
K = (25 / 256 * N) / HALF                # hinge half-gap 25 of 256 on the bat rig
OX, OY = N / 2 - CX * K, 146 / 256 * N - HINGE_Y * K

spread = np.asarray(Image.open(C / "B4-moth-spread.png").convert("RGBA")).astype(np.float32)
body = np.asarray(Image.open(C / "B4-moth-body.png").convert("RGBA")).astype(np.float32)
core = cv2.erode((body[..., 3] > 128).astype(np.uint8), np.ones((17, 17), np.uint8))
core = cv2.GaussianBlur(core.astype(np.float32), (0, 0), 2.0)
H, W = core.shape
side = np.clip((np.arange(W)[None, :] - CX) / 3 + .5, 0, 1)    # 0 left .. 1 right, 6 px soft split
parts = {"body": body}
for name, w in (("wing_l", 1 - side), ("wing_r", side)):
    p = spread.copy()
    p[..., 3] *= (1 - core) * w
    parts[name] = p


def place(arr, name):
    im = Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8), "RGBA")
    im = im.resize((round(W * K), round(H * K)), Image.LANCZOS)
    out = Image.new("RGBA", (N, N), (0, 0, 0, 0))
    out.alpha_composite(im, (round(OX), round(OY)))
    out.save(OUT / f"{name}.png", optimize=True)
    return out


ims = {n: place(a, n) for n, a in parts.items()}
rest = Image.open(C / "B4-moth-rest.png").convert("RGBA")
rest.crop(rest.getbbox()).save(OUT / "rest.png", optimize=True)

# check: body over both wings at rest = the approved drawing
re = Image.new("RGBA", (N, N), (29, 20, 36, 255))
for n in ("wing_l", "wing_r", "body"):
    re.alpha_composite(ims[n])
ref = Image.new("RGBA", (N, N), (29, 20, 36, 255))
ref.alpha_composite(place(spread, "_ref"))
(OUT / "_ref.png").unlink()
d = np.abs(np.asarray(re).astype(int) - np.asarray(ref).astype(int))[..., :3].mean(2)
print(f"restack vs approved: mean {d.mean():.2f}, px>60 {(d > 60).mean() * 100:.2f}%")
