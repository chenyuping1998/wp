#!/usr/bin/env python3
"""Rap Sheet's character pictures for the game's Media tab in Studio (Stone 2026-12-23, house-rules G1b: the cover and
the thumbnail show ONE character; the others go to Media). Uploaded by hand, tag `asset`.

    python3 design/build_media_art.py

Writes design/media/asset/characters/RapSheet-Character-<Boss|Digger|Bruiser|Warden>.png: full body on transparency, each at
its own drawing's size (never enlarged), 40 px of air around it; and RapSheet-Inmates-16x9.png, the three to pick from,
on the cover's backdrop."""
import numpy as np
from PIL import Image

import build_cover_art as cover

D, OUT = cover.D, cover.D / "media/asset/characters"
WHO = {"Boss": cover.boss_drawing(), "Digger": D / "cast_v7/digger/assembled.png",
       "Bruiser": D / "cast_v7/bruiser/assembled.png", "Warden": D / "_incoming/fg/full.png"}


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    fig = {}
    for name, src in WHO.items():
        im = src if isinstance(src, Image.Image) else Image.open(src).convert("RGBA")
        a = np.asarray(im).copy()
        a[a[..., 3] < 8] = 0  # no faint specks far from the figure
        im = Image.fromarray(a)
        im = im.crop(im.getchannel("A").point(lambda v: 255 * (v > 40)).getbbox())
        fig[name] = im
        sheet = Image.new("RGBA", (im.width + 80, im.height + 80), (0, 0, 0, 0))
        sheet.paste(im, (40, 40))
        sheet.save(OUT / f"RapSheet-Character-{name}.png", optimize=True)
        print(name, sheet.size)
    scene = cover.backdrop((-4000, -4000))  # no searchlight in this one
    # name, height, centre x, mirrored: back to front
    for name, h, cx, flip in (("Digger", 960, 520, False), ("Bruiser", 905, 1400, True), ("Boss", 1005, 945, False)):
        f = cover.cutout(fig[name], h)
        f = f.transpose(Image.Transpose.FLIP_LEFT_RIGHT) if flip else f
        cover.place(scene, f, cx - f.width // 2, cover.H - f.height - 14, offset=(14, 12))
    scene.convert("RGB").save(OUT / "RapSheet-Inmates-16x9.png", optimize=True)


if __name__ == "__main__":
    main()
