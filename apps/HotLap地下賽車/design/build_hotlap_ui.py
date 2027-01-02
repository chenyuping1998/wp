"""HOT LAP interface art (2026-12-26): HL-G / HL-B plates -> logo, driver cards, loading poster and cards, plaques, info head.

  bloomUi/logo.webp               loading screen logo
  bloomFx/portrait_roxy|jade      driver pick cards (HostessPick.svelte)
  fangLoading/poster_hero, poster_bg     the two drivers; the garage behind them, landscape and portrait (poster_bg_tall)
  bloomUi/intro_1..3              the three loading cards
  bloomUi/win_plate               1280x720, one blank plate for every win tier; Win.svelte writes the tier on it
  bloomUi/fg_sign, fg_panel       free spins sign and counter, on the boxes the meshes expect
  bloomUi/info_head               header strip of the info pages
usage: python design/build_hotlap_ui.py
"""
from pathlib import Path

import cv2
import numpy as np
from PIL import Image

APP = Path(__file__).resolve().parents[1]
CELS, SP = Path("E:/stake/proposals/HotLap地下賽車/cels"), APP / "static/assets/sprites"
TMP = Path("D:/AI-work/temp/hotlap/build")
load = lambda n: Image.open(CELS / f"HL-{n}.png").convert("RGBA")
rs = lambda im, w, h: im.convert("RGBa").resize((round(w), round(h)), Image.LANCZOS).convert("RGBA")
def save(im, rel, q=91): im.save(SP / f"{rel}.webp", quality=q, method=4); print(rel, im.size)
def trim(im, lo=14, solid=False):
    a = np.asarray(im).copy(); a[a[..., 3] < lo] = 0
    if solid:
        _, lab, st, _ = cv2.connectedComponentsWithStats((a[..., 3] > 120).astype(np.uint8))
        keep = cv2.dilate((lab == 1 + np.argmax(st[1:, 4])).astype(np.uint8), np.ones((5, 5), np.uint8)); a[keep == 0] = 0
    im = Image.fromarray(a); return im.crop(im.getbbox())


im = trim(load("G-logo")); save(rs(im, 1100, 1100 * im.height / im.width), "bloomUi/logo")
for w in ("roxy", "jade"):
    im = trim(load(f"B-card-{w}")); k = 560 / im.width; im = rs(im, 560, im.height * k); q = Image.new("RGBA", (560, 700))
    q.alpha_composite(im, (0, 700 - im.height) if im.height <= 700 else (0, 0)); save(q, f"bloomFx/portrait_{w}")
im = trim(load("B-poster")); im = rs(im, 1000 * im.width / im.height, 1000); save(im, "fangLoading/poster_hero"); print("  heroAspect", round(im.width / im.height, 4))
for i in (1, 2, 3):
    im = trim(load(f"G-card-{i}")); k = 512 / max(im.size); im = rs(im, im.width * k, im.height * k); q = Image.new("RGBA", (512, 512)); q.alpha_composite(im, ((512 - im.width) // 2, (512 - im.height) // 2)); save(q, f"bloomUi/intro_{i}")

# backdrops: the plates are already dark overhead; only the foot is lowered, for the loader and the prompt
sm = lambda v: np.clip(v, 0, 1) ** 2 * (3 - 2 * np.clip(v, 0, 1))
for n, o in (("G-loading-bg-wide-v2", "poster_bg"), ("G-loading-bg-v2", "poster_bg_tall")):
    a = np.asarray(load(n).convert("RGB")).astype(np.float32); y = np.linspace(0, 1, a.shape[0])[:, None, None]
    save(Image.fromarray((a * (1 - sm((y - .72) / .28) * .5)).astype(np.uint8)), f"fangLoading/{o}", 88)

# ---------------------------------------------------------------- plaques
def plaque(n, W, H, w, cy, dim, seed, outline=None):
    """the art `w` wide on a W x H box with its blank panel centred on cy; the panel is darkened so text stands out"""
    im = trim(load(n), solid=True); k = w / im.width; im = rs(im, w, im.height * k); a = np.asarray(im).astype(np.float32)
    # the panel: flood from its middle over what is flat and unlike the bright rim
    g = cv2.GaussianBlur(a[..., :3].astype(np.uint8), (0, 0), 3); m = np.zeros((im.height + 2, im.width + 2), np.uint8)
    p = (round(im.width * seed[0]), round(im.height * seed[1])); cv2.floodFill(g.copy(), m, p, 0, (seed[2],) * 3, (seed[2],) * 3, 4 | cv2.FLOODFILL_MASK_ONLY | (1 << 8))
    m = cv2.morphologyEx(m[1:-1, 1:-1], cv2.MORPH_CLOSE, np.ones((21, 21), np.uint8)); m = cv2.morphologyEx(m, cv2.MORPH_OPEN, np.ones((31, 31), np.uint8))
    if outline: m[:] = 0; cv2.fillPoly(m, [np.int32([((x - 2) * k, (y - 7) * k) for x, y in outline])], 1)
    ys, xs = np.where(m > 0); print("  panel", n, xs.min(), ys.min(), xs.max(), ys.max(), "of", im.size)
    soft = cv2.GaussianBlur(cv2.erode(m, np.ones((5, 5), np.uint8)).astype(np.float32), (0, 0), 3)[..., None]
    v = (np.linspace(0, 1, im.height)[:, None, None]) ; tone = np.array(dim, np.float32) * (1.15 - .4 * v)
    a[..., :3] = a[..., :3] * (1 - soft) + a[..., :3] * tone * soft
    q = Image.new("RGBA", (W, H)); q.alpha_composite(Image.fromarray(a.clip(0, 255).astype(np.uint8)), ((W - w) // 2, max(0, round(H * cy - (ys.min() + ys.max()) / 2)))); return q


win = plaque("G-win-plate", 1280, 720, 1240, .56, (.2, .215, .25), (.5, .62, 3), [(312, 268), (1462, 268), (1582, 380), (1582, 548), (1462, 666), (1200, 668), (1080, 690), (890, 712), (700, 690), (560, 668), (312, 666), (196, 548), (196, 380)]); save(win, "bloomUi/win_plate")
sign = plaque("G-fg-plate", 1280, 1000, 1250, .552, (.62, .62, .66), (.5, .5, 3)); save(sign, "bloomUi/fg_sign")
panel = plaque("G-fg-plate", 1280, 966, 1250, .51, (.62, .62, .66), (.5, .5, 3)); save(rs(panel, 960, 724.5), "bloomUi/fg_panel")
ih = load("G-info-head").convert("RGB"); ih = ih.resize((1600, round(1600 * ih.height / ih.width)), Image.LANCZOS); save(ih, "bloomUi/info_head", 86)
sm_ = Image.new("RGB", (1500, 900), (60, 62, 74)); xx = 0
for q in (win, sign, panel): z = q.copy(); z.thumbnail((495, 400)); sm_.paste(z, (xx, 0), z); xx += 500
z = Image.open(SP / "fangLoading/poster_bg.webp"); z.thumbnail((700, 480)); sm_.paste(z, (0, 400))
for i in (1, 2): z = Image.open(SP / f"bloomFx/portrait_{('roxy', 'jade')[i - 1]}.webp"); z.thumbnail((380, 480)); sm_.paste(z, (330 + 390 * i, 400), z)
sm_.save(TMP / "ui_out.jpg", quality=88)
