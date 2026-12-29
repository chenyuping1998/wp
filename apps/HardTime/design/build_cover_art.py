#!/usr/bin/env python3
"""Rap Sheet's cover art (Hard Time until 2026-12-23) — the wide banner on the game's Stake Engine page.

    python3 design/build_cover_art.py [out dir]

ONE character and no text (Stone 2026-12-23, house-rules G1b; the page sets the name): the boss, the inmate a player
starts with and the one on the thumbnail. The other inmates and the warden are Media pictures: build_media_art.py.

Writes design/cover/RapSheet-Cover-BG.png (opaque backdrop) and RapSheet-Cover-FG.png
(figure and props on transparency), both 1920x1080 — the same BG/FG split as
the thumbnail — and _preview_overlays.png with the dashboard's two overlays drawn on
(game-reskin references/packaging.md §6b):

  top-right    the star-rating pill            -> keep 16% x 14% empty
  bottom-left  the square game thumbnail tile  -> keep 24% x 34% empty

Built from the game's own art: the moonlit breach in the wall (bg_breakout, the top
free-spin tier), the boss, the Searchlight — the game's wild — with its beam swept up
across the sky behind him, the key ring and the handcuffs. The backdrop is knocked back
with a haze strongest behind the figure (never a pale panel); cut-outs carry a hard ink
offset shadow. The figure is the approved drawing the rig in the game was cut from: the
layers put back together show their cuts at this size (sleeve under the hand, fingertips).
"""

from __future__ import annotations

from pathlib import Path

import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

D = Path(__file__).resolve().parent
APP = D.parent
OUT = Path(sys.argv[1]) if __name__ == "__main__" and len(sys.argv) > 1 else D / "cover"
SPR = APP / "static/assets/sprites"

W, H = 1920, 1080
INK = (0x0F, 0x0F, 0x0F, 255)
NIGHT = (0x0B, 0x0E, 0x14)
BEAM = np.array((255, 236, 190))

PILL = (int(W * 0.84), 0, W, int(H * 0.14))
TILE = (0, int(H * 0.66), int(W * 0.24), H)

# the searchlight's placement on the FG layer; its lens is 68% across and 41% down
# the art (measured off the brightest pixels), and it faces front-right, so the beam
# leaves the lens upward, a little to the right
LIGHT_H = 470
LIGHT_CX, LIGHT_TOP = 690, 560
LENS_FRAC = (0.68, 0.41)
BEAM_TO = (930, -int(H * 0.20))  # up through the open sky between the tower and the head


def lift(a: np.ndarray, haze, behind: np.ndarray) -> np.ndarray:
    """Lift a night plate into the store's brightness band (2026-10-11).

    The platform auto-lightened Turf War's first cover by 35% (mean luma 18).
    Store art must not be dark: gamma opens the shadows (contrast survives,
    unlike a flat fog), then a light haze leans in, hardest behind the cast —
    the backdrop goes TOWARD light behind a figure, never toward black.
    """
    a = 255 * np.clip(1.15 * (a / 255) ** 0.40, 0, 1)
    k = (0.10 + 0.22 * behind)[..., None]
    return a * (1 - k) + np.array(haze) * k


def check_brightness(im: Image.Image) -> None:
    """Same gate as game-reskin scripts/check_thumbnail.py, plus a house margin."""
    v = np.asarray(im.convert("RGB").resize((356, 200), Image.LANCZOS)).astype(float) @ [0.2126, 0.7152, 0.0722]
    v = np.sort(v.ravel())
    mean, p10, dark = v.mean(), v[int(len(v) * 0.10)], (v < 32).mean()
    print(f"BG mean={mean:.0f} p10={p10:.0f} dark<32={dark:.1%}")
    assert mean >= 100 and p10 >= 35 and dark <= 0.30, "cover backdrop too dark for the store (keep mean >= 100)"


def backdrop(lens: tuple[int, int]) -> Image.Image:
    bg = Image.open(SPR / "hardTimeBackground/bg_breakout.jpg").convert("RGB").resize((W, H), Image.LANCZOS)
    a = np.asarray(bg).astype(float)
    yy, xx = np.mgrid[0:H, 0:W]
    behind = np.exp(-(((xx - W * 0.57) / (W * 0.28)) ** 2 + ((yy - H * 0.55) / (H * 0.65)) ** 2))
    a = lift(a, (176, 190, 208), behind)  # moonlit haze

    # the searchlight's beam: a soft cone from the lens toward the upper left
    lx, ly = lens
    vx, vy = BEAM_TO[0] - lx, BEAM_TO[1] - ly
    length = np.hypot(vx, vy)
    ux, uy = vx / length, vy / length
    px, py = xx - lx, yy - ly
    along = px * ux + py * uy
    across = np.abs(-px * uy + py * ux)
    half = 40 + along * 0.15  # the cone widens with distance
    inside = np.clip(1 - across / np.maximum(half, 1), 0, 1) ** 1.6
    fade = np.clip(along / 120, 0, 1) * np.exp(-np.clip(along, 0, None) / (length * 1.1))
    beam = (inside * fade * (along > 0))[..., None]
    a = a + beam * (BEAM - a) * 0.55
    return Image.fromarray(np.clip(a, 0, 255).astype(np.uint8)).convert("RGBA")


def cutout(path, height: int) -> Image.Image:
    im = path if isinstance(path, Image.Image) else Image.open(path).convert("RGBA")
    im = im.crop(im.getchannel("A").point(lambda v: 255 * (v > 40)).getbbox())
    return im.resize((round(im.width * height / im.height), height), Image.LANCZOS)


def boss_drawing() -> Image.Image:
    """The approved drawing, without the 1 px bright line across the neck at y 387 (and its specks on the collar)."""
    a = np.asarray(Image.open(D / "cast_parts/crossed_arms/full.png").convert("RGBA")).astype(float)
    y0, y1 = 381, 390  # clean rows above and below
    for y in range(y0 + 1, y1):
        t = (y - y0) / (y1 - y0)
        a[y, 474:606, :3] = a[y0, 474:606, :3] * (1 - t) + a[y1, 474:606, :3] * t
    return Image.fromarray(a.round().astype(np.uint8))


def place(canvas: Image.Image, fig: Image.Image, x: int, y: int, offset=(12, 10)) -> Image.Image:
    a = fig.getchannel("A")
    sil = Image.new("RGBA", fig.size, INK)
    sil.putalpha(a.filter(ImageFilter.MaxFilter(3)).point(lambda v: int(v * 0.85)))
    canvas.alpha_composite(sil, (x + offset[0], y + offset[1]))
    canvas.alpha_composite(fig, (x, y))
    mask = Image.new("L", (W, H), 0)
    mask.paste(a, (x, y))
    mask.paste(a, (x + offset[0], y + offset[1]), a)
    return mask


def hits(mask: Image.Image, zone) -> bool:
    return np.asarray(mask.crop(zone)).max() > 8


BOSS_H, BOSS_CX, BOSS_TOP = 1500, 1095, 62  # head to mid-thigh; the drawing is 1601 px tall, so it is never enlarged


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    light = cutout(SPR / "hardTimeSymbols/sw.png", LIGHT_H)
    lx, ly = LIGHT_CX - light.width // 2, LIGHT_TOP
    lens = (lx + int(light.width * LENS_FRAC[0]), ly + int(light.height * LENS_FRAC[1]))
    bg = backdrop(lens)
    check_brightness(bg)
    bg.convert("RGB").save(OUT / "RapSheet-Cover-BG.png")

    fg = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    masks = {}
    cuffs = cutout(SPR / "hardTimeSymbols/h2.png", 300)
    masks["cuffs"] = place(fg, cuffs, 1620 - cuffs.width // 2, H - cuffs.height - 34)
    keys = cutout(SPR / "hardTimeSymbols/h1.png", 360)
    masks["keys"] = place(fg, keys, 1440 - keys.width // 2, H - keys.height - 52)
    masks["searchlight"] = place(fg, light, lx, ly)
    # a soft halo on the lens ties the lamp to the beam drawn behind it on the BG
    r = 150
    yy, xx = np.mgrid[-r:r, -r:r]
    halo = np.clip(1 - np.hypot(xx, yy) / r, 0, 1) ** 2.2
    glow = Image.new("RGBA", (2 * r, 2 * r), (255, 240, 205, 0))
    glow.putalpha(Image.fromarray((halo * 150).astype(np.uint8)))
    fg.alpha_composite(glow, (lens[0] - r, lens[1] - r))
    boss = cutout(boss_drawing(), BOSS_H).crop((0, 0, 9999, H - BOSS_TOP))
    boss = boss.crop((0, 0, boss.getchannel("A").getbbox()[2], boss.height))
    masks["boss"] = place(fg, boss, BOSS_CX - boss.width // 2, BOSS_TOP, offset=(16, 14))

    for name, mask in masks.items():
        for zname, zone in (("rating pill", PILL), ("thumbnail tile", TILE)):
            assert not hits(mask, zone), f"{name} reaches into the {zname} {zone}"
    fg.save(OUT / "RapSheet-Cover-FG.png")

    prev = Image.alpha_composite(bg, fg)
    d = ImageDraw.Draw(prev)
    d.rounded_rectangle(PILL, radius=30, outline=(255, 255, 255, 255), width=5)
    d.rectangle(TILE, outline=(255, 255, 255, 255), width=5)
    prev.convert("RGB").save(OUT / "_preview_overlays.png")
    print("wrote", ", ".join(p.name for p in sorted(OUT.glob("*.png"))))


if __name__ == "__main__":
    main()
