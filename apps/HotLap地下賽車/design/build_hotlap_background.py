"""HOT LAP backgrounds and side props (2026-12-26): HL-C plates -> day_main / day_fg_roxy / day_fg_jade, HL-C-obj -> hl_*.webp.

Props only ever stand left and right of the board (src/components/BloomScene.svelte places them).
  hl_lamp, hl_hose   hang from their top edge and sway
  hl_flag            cloth is waved by a mesh, the pole stays (the pole is the first POLE part of the width)
  hl_fan             the frame, motor and grille with the blade disc emptied; hl_fan_blades = the blades smeared along
                     the turn, so the disc can rotate under the still grille
  hl_steam           ground steam strip
usage: python design/build_hotlap_background.py
"""
from pathlib import Path

import cv2
import numpy as np
from PIL import Image

APP = Path(__file__).resolve().parents[1]
CELS = Path("E:/stake/proposals/HotLap地下賽車/cels")
OUT = APP / "static/assets/sprites/bloomBackground"
TMP = Path("D:/AI-work/temp/hotlap/build")
load = lambda n: Image.open(CELS / f"HL-C-{n}.png")


def rs(im, w, h):
    return im.convert("RGBa").resize((round(w), round(h)), Image.LANCZOS).convert("RGBA")


def trim(im, lo=12):
    a = np.asarray(im.convert("RGBA")).copy()
    a[a[..., 3] < lo] = 0
    im = Image.fromarray(a)
    return im.crop(im.getbbox())


for n, o in (("bg-main", "day_main"), ("bg-fg-roxy", "day_fg_roxy"), ("bg-fg-jade", "day_fg_jade")):
    im = load(n).convert("RGB")
    assert im.size == (1672, 941)
    im.save(OUT / f"{o}.webp", quality=90, method=4)

for n, w in (("lamp", 230), ("hose", 200), ("flag", 360)):
    im = trim(load(f"obj-{n}"))
    im = rs(im, w, w * im.height / im.width)
    im.save(OUT / f"hl_{n}.webp", quality=92, method=4)
    print(n, im.size)
im = trim(load("obj-steam"), 4)
im = rs(im, 900, 900 * im.height / im.width)
im.save(OUT / "hl_steam.webp", quality=88, method=4); print("steam", im.size)

# ---------------------------------------------------------------- fan
f = np.asarray(trim(load("obj-fan"))).astype(np.float32)
h, w = f.shape[:2]
g = cv2.medianBlur(np.asarray(Image.fromarray(f.astype(np.uint8)).convert("L")), 5)
c = cv2.HoughCircles(g, cv2.HOUGH_GRADIENT, 2, 2000, param1=100, param2=40, minRadius=440, maxRadius=560)
cx, cy, R = [float(v) for v in c[0][0]]
print("fan disc", cx, cy, R, "of", w, h)
Rin = R * 1.012
yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
rr = np.hypot(xx - cx, yy - cy)
hub = R * .19
p = f.copy(); p[..., :3] *= p[..., 3:] / 255
# blades smeared 26 degrees along the turn, brighter on the leading edge
acc = np.zeros_like(p); wsum = 0
for i in range(27):
    k = (i + 1) / 27
    M = cv2.getRotationMatrix2D((cx, cy), -i, 1)
    acc += cv2.warpAffine(p, M, (w, h), flags=cv2.INTER_LINEAR) * k; wsum += k
acc /= wsum
fade = np.clip((Rin - rr) / 6, 0, 1) * np.clip((rr - hub * .8) / 10, 0, 1)
bl = acc * fade[..., None]
r = int(Rin) + 4
bl = bl[int(cy) - r:int(cy) + r, int(cx) - r:int(cx) + r]
al = bl[..., 3:].clip(1, 255)
bl[..., :3] = np.clip(bl[..., :3] * 255 / al, 0, 255)
body = f.copy()
hole = np.clip((Rin - rr) / 4, 0, 1) * np.clip((rr - hub) / 4, 0, 1)
strut = np.maximum(np.clip((9 - abs(xx - cx)) / 3, 0, 1), np.clip((9 - abs(yy - cy)) / 3, 0, 1))
wire = np.zeros((h, w), np.float32)
for q in np.linspace(.27, .9, 9):
    wire = np.maximum(wire, np.clip((2.6 - abs(rr - R * q)) / 1.4, 0, 1))
light = 150 + 70 * np.cos(np.arctan2(yy - cy, xx - cx) + 2.3)
grille = np.stack([light * 1.02, light * .96, light * .92], -1)
body[..., 3] = f[..., 3] * (1 - hole * (1 - strut))
m = (wire * hole * (1 - strut))[..., None]
body[..., :3] = body[..., :3] * (1 - m) + grille * m
body[..., 3] = np.maximum(body[..., 3], (m[..., 0] * 190))
W = 300
k = W / w
fan = rs(Image.fromarray(body.clip(0, 255).astype(np.uint8)), W, h * k); fan.save(OUT / "hl_fan.webp", quality=92, method=4)
blades = rs(Image.fromarray(bl.clip(0, 255).astype(np.uint8)), 2 * r * k, 2 * r * k); blades.save(OUT / "hl_fan_blades.webp", quality=92, method=4)
print("fan", fan.size, "blade disc", blades.size, "centre", round(cx * k, 1), round(cy * k, 1))
s = Image.new("RGBA", (700, 620), (70, 72, 84, 255))
s.alpha_composite(blades, (round(cx * k - blades.width / 2), round(cy * k - blades.height / 2))); s.alpha_composite(fan, (0, 0))
s.alpha_composite(blades, (330, 10)); s.alpha_composite(fan, (330, 310))
s.convert("RGB").save(TMP / "fan.jpg", quality=90)
