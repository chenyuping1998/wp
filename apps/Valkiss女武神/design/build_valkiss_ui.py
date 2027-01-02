"""VALKISS interface art (2026-12-27): VK-G / VK-B plates -> logo, pick cards, loading poster, loading cards, plaques, info head.

The round shields painted on the free spins sign and on card 3 carry a wheel cross; the winged shields of VK-F are laid
over them (see vk_art.shield). usage: python design/build_valkiss_ui.py
"""
import cv2
import numpy as np
from PIL import Image
from vk_art import CELS, SP, TMP, load, put_shield, rs, save, solid, trim, wide

save(wide(trim(load("G-logo")), 1100), "bloomUi/logo")
for w in ("sigrun", "freya"):
    im = trim(load(f"B-card-{w}")); k = max(560 / im.width, 0); im = rs(im, 560, im.height * k); q = Image.new("RGBA", (560, 700))
    q.alpha_composite(im, (0, 700 - im.height) if im.height <= 700 else (0, 0)); save(q, f"bloomFx/portrait_{w}")
im = trim(load("B-poster")); im = rs(im, 1000 * im.width / im.height, 1000); save(im, "fangLoading/poster_hero"); print("  heroAspect", round(im.width / im.height, 4))
for i in (1, 2, 3):
    im = load(f"G-card-{i}")
    if i == 3 and not (CELS / "VK-G-card-3-v2.png").exists():
        for v, x, y, r in ((2, 243, 596, 160), (3, 627, 593, 203), (5, 1014, 596, 160)): im = put_shield(im, v, x, y, r)
    im = trim(im); k = 512 / max(im.size); im = rs(im, im.width * k, im.height * k); q = Image.new("RGBA", (512, 512)); q.alpha_composite(im, ((512 - im.width) // 2, (512 - im.height) // 2)); save(q, f"bloomUi/intro_{i}")
sm = lambda v: np.clip(v, 0, 1) ** 2 * (3 - 2 * np.clip(v, 0, 1))
for n, o in (("G-loading-bg-wide", "poster_bg"), ("G-loading-bg", "poster_bg_tall")):
    a = np.asarray(load(n).convert("RGB")).astype(np.float32); y = np.linspace(0, 1, a.shape[0])[:, None, None]
    # the sky overhead is nearly black: lift it a little; the foot is lowered for the loader and the prompt
    a = a + (np.float32([46, 20, 14]) * (1 - sm(y / .55))); save(Image.fromarray((a * (1 - sm((y - .7) / .3) * .55)).clip(0, 255).astype(np.uint8)), f"fangLoading/{o}", 88)


def plaque(im, W, H, w, cy, dim, pts):
    """the art `w` wide on a W x H box with its blank panel (polygon in plate pixels) centred on cy, the panel dimmed for text"""
    im = solid(im); bb = im.getbbox(); im = im.crop(bb); k = w / im.width; im = rs(im, w, im.height * k); a = np.asarray(im).astype(np.float32)
    p = (np.float32(pts) - bb[:2]) * k; m = np.zeros(a.shape[:2], np.uint8); cv2.fillPoly(m, [np.int32(p)], 1)
    s = cv2.GaussianBlur(m.astype(np.float32), (0, 0), 5)[..., None]; a[..., :3] *= 1 - s * (1 - dim)
    q = Image.new("RGBA", (W, H)); y = round(H * cy - (p[:, 1].min() + p[:, 1].max()) / 2); q.alpha_composite(Image.fromarray(a.clip(0, 255).astype(np.uint8)), ((W - w) // 2, max(0, y)))
    print("  panel", np.round([p[:, 0].min() + (W - w) / 2, p[:, 1].min() + max(0, y), p[:, 0].max() + (W - w) / 2, p[:, 1].max() + max(0, y)]), "of", (W, H)); return q


t = np.linspace(0, 2 * np.pi, 48, endpoint=False)
win = plaque(load("G-win-plate"), 1280, 720, 1260, .53, .5, np.stack([890 + 438 * np.cos(t), 442 + 172 * np.sin(t)], 1)); save(win, "bloomUi/win_plate")
fg = load("G-fg-plate")
if not (CELS / "VK-G-fg-plate-v2.png").exists(): fg = put_shield(fg, 5, 1561, 456, 206)
box = [(400, 322), (1330, 322), (1330, 580), (400, 580), (365, 520), (365, 380)]
sign = plaque(fg, 1280, 1000, 1250, .552, .62, box); save(sign, "bloomUi/fg_sign")
panel = plaque(fg, 1280, 966, 1250, .51, .62, box); save(rs(panel, 960, 724.5), "bloomUi/fg_panel")
ih = load("G-info-head").convert("RGB"); save(ih.resize((1600, round(1600 * ih.height / ih.width)), Image.LANCZOS), "bloomUi/info_head", 86)
o = Image.new("RGB", (1500, 900), (90, 84, 80))
for i, q in enumerate((win, sign, Image.open(SP / "bloomUi/intro_3.webp"), Image.open(SP / "fangLoading/poster_bg.webp"), Image.open(SP / "bloomFx/portrait_sigrun.webp"), Image.open(SP / "bloomFx/portrait_freya.webp"))):
    z = q.convert("RGBA"); z.thumbnail((495, 440)); o.paste(z, (i % 3 * 500, i // 3 * 450), z)
o.save(TMP / "ui.jpg", quality=88)
