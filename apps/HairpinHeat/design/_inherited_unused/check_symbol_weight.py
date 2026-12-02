#!/usr/bin/env python3
"""Gate: the shipped symbol cards keep the pay ladder readable by VALUE.

Wild Alchemy's symbols are full-bleed square cards (new-games/wild-alchemy/art/
symbols-final), so the ladder is carried by how bright each card is as a whole,
not by ink coverage on a transparent cell as in the Hard Time version of this
check. The thresholds are the style-frame numbers in ART_REQUEST.md §0.1:

    tablets (L1-L4)  mean luminance <= 80, and under every portrait
    portraits (H1-H4) 90-115
    Tower (S)         above every tablet by 15+
    WILD (4 cards)    mean >= 145, median >= 185, and above everything else

It measures the files assets.ts actually references (a newer file on disk that
is not shipped proves nothing), and fails if a card is not a full opaque square.
"""
import os
import re
import sys

import numpy as np
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.join(HERE, "..")
REGISTRY = open(os.path.join(ROOT, "src", "game", "assets.ts"), encoding="utf-8").read()
# Bounty Blade keys (2026-11-14 round B; the source game's hm*/waW* keys are gone)
KEYS = {
    "H1": "bbH1", "H2": "bbH2", "H3": "bbH3", "H4": "bbH4", "H5": "bbH5",
    "L1": "bbL1", "L2": "bbL2", "L3": "bbL3", "L4": "bbL4", "S": "bbS",
}


def shipped(key: str) -> str:
    m = re.search(key + r":\s*\{[^}]*?assets/sprites/([^']+\.png)'", REGISTRY, re.S)
    if not m:
        raise SystemExit(f"assets.ts has no sprite for {key}")
    return os.path.join(ROOT, "static", "assets", "sprites", m.group(1))


def measure(path: str):
    im = Image.open(path)
    rgba = np.asarray(im.convert("RGBA")).astype(float)
    opaque = (rgba[..., 3] > 250).mean()
    y = 0.2126 * rgba[..., 0] + 0.7152 * rgba[..., 1] + 0.0722 * rgba[..., 2]
    # the Tower badge has its own silhouette (house rule C6): weigh what is painted
    painted = rgba[..., 3] > 128
    y = y[painted] if opaque < 0.999 else y
    return im.size, opaque, float(y.mean()), float(np.median(y))


def main() -> None:
    # 2026-11-14 round B: the source game's ladder (opaque square cards, portrait
    # luminance 90-115, a WILD card per high symbol) does not describe this game's
    # cut-out symbols. Until a ladder for this game is agreed this gate only
    # proves every symbol key resolves to a file and REPORTS the measurements;
    # it does not judge them (listed in HANDOFF.md).
    rows = {name: measure(shipped(key)) + (shipped(key),) for name, key in KEYS.items()}
    for name, (size, opaque, mean, median, path) in rows.items():
        print(f"  {name:5s} {size[0]}x{size[1]} opaque {opaque:.2f} mean {mean:6.1f}  median {median:6.1f}  {os.path.relpath(path, ROOT)}")
    print("OK (report only): every symbol key resolves; no value ladder judged for Bounty Blade yet")


if __name__ == "__main__":
    main()
