# Fang Frenzy base hall v2 (2026-11-28): the painting's own wall, brought out of the dark.
#
# The middle of castle_loading_far_v1.png is a painted brick wall at luminance ~25, so on screen it read as one flat
# purple field ("背景中段" in the review notes). Nothing new is drawn here; the painting is re-graded:
#   1. local contrast: the bricks and mortar that are already painted are lifted (high-pass of the painting itself)
#   2. light: a cool moon wash from the left window, warm pools spilling from the two candelabras onto the inner
#      walls (FangMoonlight's candle flicker plays over the same spots), a falloff toward the top of the wall
#   3. the floor: the two moonlit windows reflected in the polished tiles, soft and broken by the tile joints
#   4. the band the reels cover stays darker, so the light sits on the sides that show (background-fx-sides-only)
# Writes static/assets/sprites/fangIntro/castle_loading_far_v2.webp and repoints fangIntroBackdrop; v1 kept.
import os, re
import numpy as np
from PIL import Image, ImageFilter

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
SRC = os.path.join(ROOT, 'static/assets/sprites/fangIntro/castle_loading_far_v1.png')
OUT = os.path.join(ROOT, 'static/assets/sprites/fangIntro/castle_loading_far_v2.webp')

im = Image.open(SRC).convert('RGB'); W, H = im.size
a = np.asarray(im).astype(np.float32) / 255
yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)

def blur(x, r):
    if x.ndim == 2:
        return np.asarray(Image.fromarray((np.clip(x, 0, 1) * 65535).astype(np.uint16)).filter(ImageFilter.GaussianBlur(r))).astype(np.float32) / 65535 if False else \
            np.asarray(Image.fromarray(np.clip(x * 255, 0, 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(r))).astype(np.float32) / 255
    return np.dstack([blur(x[..., i], r) for i in range(3)])

def ramp(v, lo, hi): return np.clip((v - lo) / (hi - lo), 0, 1)
def smooth(v): return v * v * (3 - 2 * v)

FLOOR = 800                     # the skirting line of the painted wall (1672 x 941 canvas)
WALL_X = (335, 1340)            # between the window pillars
wall = smooth(ramp(xx, WALL_X[0] - 30, WALL_X[0] + 40)) * smooth(ramp(-xx, -(WALL_X[1] + 30), -(WALL_X[1] - 40))) * smooth(ramp(-yy, -(FLOOR + 6), -(FLOOR - 20)))
floor = smooth(ramp(yy, FLOOR - 4, FLOOR + 14))

# 1. local contrast from the painting itself (only where it was flat: wall + floor)
L = a.mean(2)
hp = L - blur(L, 14)
detail = np.clip(hp * 3.2, -.12, .12)
lift = (wall + floor * .8)[..., None]
out = a + detail[..., None] * lift * np.array([1.0, .92, 1.1])
# the wall's own colour, a touch brighter overall (Stake: no large near-black areas)
out = out * (1 + .38 * lift) + .012 * lift

# 2. light
def pool(cx, cy, rx, ry, color, strength):
    d = np.hypot((xx - cx) / rx, (yy - cy) / ry)
    return (np.clip(1 - d, 0, 1) ** 2.2)[..., None] * np.array(color, np.float32) * strength
warm = np.array([1.0, .62, .28])
cool = np.array([.45, .75, .95])
light = (pool(395, 610, 330, 300, warm, .16) + pool(1282, 610, 330, 300, warm, .13)          # candelabra spill
         + pool(300, 260, 520, 480, cool, .07)                                                # the moon window
         + pool(836, 830, 700, 120, warm * .6 + cool * .4, .05))                              # floor sheen
out = out + light * (wall + floor)[..., None]
# falloff toward the top of the wall
top = smooth(ramp(-yy, -420, 0))[..., None]
out = out * (1 - .28 * top * wall[..., None])

# 3. windows reflected in the floor
def reflect(x0, x1):
    src = a[FLOOR - (H - FLOOR) * 3: FLOOR, x0:x1]                   # the lower part of the window above
    src = src[::-1][::3]                                             # mirrored, squashed (a low viewing angle)
    src = blur(src, 2.2)
    h = min(src.shape[0], H - FLOOR)
    refl = np.zeros_like(a); refl[FLOOR:FLOOR + h, x0:x1] = src[:h]
    fade = (1 - ramp(yy, FLOOR, H)) ** 1.3
    return refl * fade[..., None]
refl = reflect(40, 330) + reflect(1342, 1632)
bright = np.clip(refl.max(2) - .12, 0, 1)[..., None]
out = out + refl * bright * .55 * floor[..., None]

# 4. the reels cover the middle: keep it calmer and a little darker than the sides
mid = np.clip(1 - np.hypot((xx - W / 2) / (W * .2), (yy - H * .42) / (H * .5)), 0, 1) ** 1.5
out = out * (1 - .14 * mid[..., None])

Image.fromarray((np.clip(out, 0, 1) * 255 + .5).astype(np.uint8)).save(OUT, quality=92, method=6)
p = os.path.join(ROOT, 'src/game/assets.ts'); s = open(p, encoding='utf8').read()
s2 = s.replace("assets/sprites/fangIntro/castle_loading_far_v1.png', import.meta.url).href, preload: true },", "assets/sprites/fangIntro/castle_loading_far_v2.webp', import.meta.url).href, preload: true },", 1)
if s2 == s and 'castle_loading_far_v2.webp' not in s: raise SystemExit('fangIntroBackdrop not found')
open(p, 'w', encoding='utf8', newline='').write(s2)
print('wrote', OUT, 'mean lum', round(float(np.clip(out, 0, 1).mean() * 255), 1), 'from', round(float(a.mean() * 255), 1))
