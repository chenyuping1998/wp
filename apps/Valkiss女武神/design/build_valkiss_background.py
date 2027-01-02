"""VALKISS backgrounds and side props (2026-12-27): VK-C plates -> day_main / day_fg_sigrun / day_fg_freya, VK-C-obj -> vk_*.webp.

The fire painted in the two bowls is taken out of every plate: BloomScene.svelte plays the drawn flame cels there.
usage: python design/build_valkiss_background.py
"""
import cv2
import numpy as np
from PIL import Image
from vk_art import TMP, load, rs, save, trim, wide

# outline of each painted fire (it must not touch the banner beside the right one), rim row, colour of the stone behind
BOWLS = [([(14, 508), (22, 440), (84, 322), (150, 322), (204, 420), (208, 508)], 503), ([(1494, 526), (1498, 482), (1548, 442), (1572, 380), (1672, 380), (1672, 526)], 520)]
prev = []
for n, o in (("bg-main", "day_main"), ("bg-fg-sigrun", "day_fg_sigrun"), ("bg-fg-freya", "day_fg_freya")):
    a = np.asarray(load(f"C-{n}").convert("RGB")).copy(); assert a.shape[:2] == (941, 1672)
    for poly, rim in BOWLS:
        m = np.zeros(a.shape[:2], np.uint8); cv2.fillPoly(m, [np.int32(poly)], 1); m[rim:] = 0
        soft = cv2.GaussianBlur(m.astype(np.float32), (0, 0), 7); soft[rim:] = 0
        # plain dark stone, warmer toward the bowl: the flame that is played here lights it
        ys = np.clip((np.arange(a.shape[0]) - (rim - 180)) / 180, 0, 1)[:, None, None]; stone = np.float32([34, 19, 14]) * (1 - ys) + np.float32([104, 42, 16]) * ys
        a = (a * (1 - soft[..., None]) + stone * soft[..., None]).clip(0, 255).astype(np.uint8)
    im = Image.fromarray(a); save(im, f"bloomBackground/{o}", 90); prev.append(im.resize((836, 470)))
for n, w in (("banner", 220), ("bell", 260)):
    save(wide(trim(load(f"C-obj-{n}")), w), f"bloomBackground/vk_{n}", 92)
for n in ("cloud-far", "cloud-near"):
    save(wide(trim(load(f"C-obj-{n}"), 4), 900), f"bloomBackground/vk_{n.replace('-', '_')}", 88)
# the six feathers, one sprite each
f = trim(load("C-obj-feathers"), 60); a = np.asarray(f); k, lab, st, _ = cv2.connectedComponentsWithStats((cv2.dilate((a[..., 3] > 90).astype(np.uint8), np.ones((5, 5), np.uint8))))
big = sorted(range(1, k), key=lambda i: -st[i, 4])[:6]
for i, l in enumerate(big):
    b = a.copy(); b[lab != l] = 0; im = Image.fromarray(b); im = im.crop(im.getbbox()); s = 150 / max(im.size); save(rs(im, im.width * s, im.height * s), f"bloomBackground/vk_feather_{i}", 92)
s = Image.new("RGB", (1672, 940)); [s.paste(p, (i % 2 * 836, i // 2 * 470)) for i, p in enumerate(prev)]; s.save(TMP / "bg.jpg", quality=88)
