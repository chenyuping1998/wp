"""SCARLET DRAW frame-by-frame effects: the painted 4x4 cels cleaned and repacked as 4x4 sheets (read by components/Cel.svelte).
usage: python design/scarlet/build_fx.py"""
import json

import cv2
import numpy as np
from PIL import Image, ImageFilter

from common import APP, resize, save, src

def cells(code):
    im = np.asarray(src(code)).copy()
    h, w = im.shape[0] / 4, im.shape[1] / 4
    return [im[round(r * h):round((r + 1) * h), round(c * w):round((c + 1) * w)] for r in range(4) for c in range(4)]


def pack(frames, size, name):
    sh = Image.new("RGBA", (size * 4, size * 4), (0, 0, 0, 0))
    for i, f in enumerate(frames):
        f = np.asarray(f).copy()
        b = 3                                                        # no neighbour may leak in at the cell edge
        f[:b, :, 3] = f[-b:, :, 3] = 0
        f[:, :b, 3] = f[:, -b:, 3] = 0
        sh.paste(resize(Image.fromarray(f), size, size), (i % 4 * size, i // 4 * size))
    save(sh, f"fx/{name}.webp", 86)


def lift(f, lo, hi=255):
    """drop the faint film the generator leaves round an effect"""
    a = f[..., 3].astype(np.float32)
    f[..., 3] = np.clip((a - lo) / (hi - lo), 0, 1) * 255
    return f


pack([lift(f, 14) for f in cells("F-cel-gunsmoke")], 200, "smoke")
pack([lift(f, 10) for f in cells("F-cel-muzzle")], 256, "muzzle")
pack([lift(f, 8) for f in cells("F-cel-level-up")], 256, "level")
pack([lift(f, 14) for f in cells("F-cel-dust-land")], 220, "dust_land")
pack([lift(f, 10) for f in cells("F-cel-bigwin")], 313, "burst")
pack([lift(f, 20) for f in cells("F-cel-paper-fly")], 220, "crumple")
# paper hit: a grey film fills each cell; only the spark and the scraps stay
out = []
for f in cells("F-cel-hit-paper"):
    lum = f[..., :3].astype(np.float32).mean(-1)
    a = f[..., 3].astype(np.float32)
    local = cv2.GaussianBlur(a, (0, 0), 16)
    k = np.clip((a - local - 12) / 60, 0, 1) + np.clip((a - 175) / 70, 0, 1)
    f[..., 3] = np.clip(a * np.clip(k, 0, 1), 0, 255)
    out.append(f)
pack(out, 220, "hit_paper")
# dust wall: soften the straight sides of the picture so big copies overlap without an edge
out = []
for f in cells("F-cel-dust-wall"):
    f = lift(f, 14)
    h, w = f.shape[:2]
    y, x = np.mgrid[0:h, 0:w] / h
    n = cv2.GaussianBlur(np.random.default_rng(5).random((h, w)).astype(np.float32), (0, 0), 14)
    n = (n - n.min()) / (n.max() - n.min()) * .10
    m = np.clip((np.minimum.reduce([x, y, 1 - x, 1 - y]) - .03 - n) / .16, 0, 1)
    m = m * m * (3 - 2 * m)
    f[..., 3] = f[..., 3] * m
    out.append(f)
pack(out, 313, "dust_wall")
# the coin sheet came on green: key it, and take the green spill out of the rim
frames = []
for f in cells("F-cel-coin-spin"):
    rgb = f[..., :3].astype(np.float32)
    spill = rgb[..., 1] - np.maximum(rgb[..., 0], rgb[..., 2])
    a = np.clip(1 - (spill - 12) / 70, 0, 1)
    rgb[..., 1] = np.minimum(rgb[..., 1], rgb[..., 0] * .86 + 8)
    a = cv2.erode(a.astype(np.float32), np.ones((3, 3)))
    ys, xs = np.where(a > .5)
    cy, cx = (ys.min() + ys.max()) / 2, (xs.min() + xs.max()) / 2
    im = Image.fromarray(np.dstack([np.clip(rgb, 0, 255), a * 255]).astype(np.uint8), "RGBA")
    R = 128
    frames.append(im.crop((round(cx - R), round(cy - R), round(cx + R), round(cy + R))))
# one even turn: the sheet drew two half turns, 0-7 is a clean one
turn = frames[:8]
sheet = Image.new("RGBA", (128 * 4, 128 * 2), (0, 0, 0, 0))
atlas = {"frames": {}, "animations": {"coin": []}, "meta": {"image": "coins.webp", "format": "RGBA8888", "size": {"w": 512, "h": 256}, "scale": "1"}}
for i, f in enumerate(turn):
    x, y = i % 4 * 128, i // 4 * 128
    sheet.paste(resize(f, 128, 128), (x, y))
    n = f"coin_{i}.png"
    atlas["frames"][n] = {"frame": {"x": x, "y": y, "w": 128, "h": 128}, "rotated": False, "trimmed": False,
                          "spriteSourceSize": {"x": 0, "y": 0, "w": 128, "h": 128}, "sourceSize": {"w": 128, "h": 128}}
    atlas["animations"]["coin"].append(n)
save(sheet, "fx/coins.webp", 92)
(APP / "static/assets/sprites/scarlet/fx/coins.json").write_text(json.dumps(atlas), encoding="utf-8")
# soft helpers: a round glow and a wide warm haze
y, x = np.mgrid[0:256, 0:256] / 127.5 - 1
r = np.hypot(x, y)
g = np.zeros((256, 256, 4), np.uint8)
g[..., :3] = 255
g[..., 3] = (np.clip(1 - r, 0, 1) ** 2.2 * 255).astype(np.uint8)
save(Image.fromarray(g), "fx/glow.webp", 95)
# a hot streak, thick at the head (right) and drawn out to nothing behind it: the tracer
y, x = np.mgrid[0:64, 0:512].astype(np.float32)
u, v = x / 511, np.abs(y - 31.5) / 31.5
core = np.clip(1 - v / (.05 + .22 * u ** 2), 0, 1)
halo = np.clip(1 - v / (.12 + .8 * u ** 2), 0, 1) ** 2
a = (u ** 1.8) * (core + halo * .55) * np.clip((1 - u) / .03, 0, 1)
t = np.zeros((64, 512, 4), np.uint8)
t[..., 0] = 255
t[..., 1] = np.clip(170 + 80 * core, 0, 255)
t[..., 2] = np.clip(70 + 150 * core, 0, 255)
t[..., 3] = np.clip(a * 255, 0, 255)
save(Image.fromarray(t), "fx/tracer.webp", 92)
print("fx ok")
