#!/usr/bin/env python3
"""Gate: the shipped symbols keep the pay ladder readable by VALUE (Tan Lines, house-rules C7).

Tan Lines' symbols are not Aurum's full-bleed cards any more (12-17 batch B): the four players and the four WILDs are
whole opaque paintings, but the lows are bare letters and the Scatter a starburst, both drawn on the dark painted
cell (game/symbolCards.ts, tlCardLow). So the lows and the Scatter are measured the way the board shows them: the
cell at its footprint (CARD_SHARE 0.94 of a symbol) with the letter (CARD_RATIOS 0.94, the same footprint) or the
Scatter (SCATTER_RATIOS 1.0, overhanging) on top. Numbers are new-games/tan-lines/ART_BRIEF.md §0 「亮度階梯」:
grey = 0.299 R + 0.587 G + 0.114 B over the pixels with alpha > 200 of each composed cell.

    lows (cell + letter)  mean <= 85, and under every player
    players (H1-H4)       mean 95-130
    Scatter (on its cell) mean >= the players' average, and under every WILD
    WILD (4 cards)        mean >= 145, median >= 170, and above every player

It measures the files assets.ts actually references (a newer file on disk that is not shipped proves nothing).
12-17: the inherited Aurum version (opaque square tablets <= 80, portraits 90-115) had failed every build since the
batch-B symbols went in; the gate now reads this game's ladder instead.
"""
import os
import re
import sys

import numpy as np
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.join(HERE, "..")
REGISTRY = open(os.path.join(ROOT, "src", "game", "assets.ts"), encoding="utf-8").read()
KEYS = {
    "H1": "hmH1", "H2": "hmH2", "H3": "hmH3", "H4": "hmH4",
    "L1": "hmL1", "L2": "hmL2", "L3": "hmL3", "L4": "hmL4", "S": "hmS",
    "W_H1": "waWH1", "W_H2": "waWH2", "W_H3": "waWH3", "W_H4": "waWH4",
}
CELL_KEY = "tlCardLow"
S = 512                      # the cell's footprint, px
CARD_SHARE = 0.94            # symbolCards.ts: the cell is drawn at the player card's footprint
SCATTER_OVER = 1.0 / 0.94    # constants.ts: SCATTER_RATIOS 1.0 against the 0.94 card footprint


def shipped(key: str) -> str:
    m = re.search(key + r":\s*\{[^}]*?assets/sprites/([^']+\.png)'", REGISTRY, re.S)
    if not m:
        raise SystemExit(f"assets.ts has no sprite for {key}")
    return os.path.join(ROOT, "static", "assets", "sprites", m.group(1))


def grey_stats(rgba: Image.Image):
    a = np.asarray(rgba.convert("RGBA")).astype(float)
    m = a[..., 3] > 200
    g = (0.299 * a[..., 0] + 0.587 * a[..., 1] + 0.114 * a[..., 2])[m]
    return float(g.mean()), float(np.median(g))


def on_cell(path: str, over: float) -> Image.Image:
    """the symbol drawn over the cell as the board draws it: the cell S px, the symbol S * over px, both centred"""
    side = max(S, round(S * over))
    out = Image.new("RGBA", (side, side), (0, 0, 0, 0))
    cell = Image.open(shipped(CELL_KEY)).convert("RGBA").resize((S, S), Image.LANCZOS)
    out.alpha_composite(cell, ((side - S) // 2, (side - S) // 2))
    k = round(S * over)
    sym = Image.open(path).convert("RGBA").resize((k, k), Image.LANCZOS)
    out.alpha_composite(sym, ((side - k) // 2, (side - k) // 2))
    return out


def main() -> None:
    rows, fails = {}, []
    for name, key in KEYS.items():
        path = shipped(key)
        im = Image.open(path).convert("RGBA")
        opaque = float((np.asarray(im)[..., 3] > 250).mean())
        if name.startswith(("H", "W_")):
            # players and WILDs are whole paintings: a full opaque square
            if im.size[0] != im.size[1] or opaque < 0.999:
                fails.append(f"{name}: not a full opaque square card ({im.size}, {opaque:.3f} opaque)")
            mean, median = grey_stats(im)
        else:
            # lows and the Scatter carry no card of their own (C7): a letter / a starburst on the shared cell
            if opaque > 0.95:
                fails.append(f"{name}: an opaque square, but it is drawn on the shared cell (C7) ({opaque:.3f} opaque)")
            mean, median = grey_stats(on_cell(path, SCATTER_OVER if name == "S" else 1.0))
        rows[name] = (mean, median, path)
    lows = {n: rows[n][0] for n in ("L1", "L2", "L3", "L4")}
    players = {n: rows[n][0] for n in ("H1", "H2", "H3", "H4")}
    wilds = {n: rows[n] for n in ("W_H1", "W_H2", "W_H3", "W_H4")}
    for n, v in lows.items():
        if v > 85:
            fails.append(f"{n}: low too bright on its cell ({v:.1f} > 85)")
        if v >= min(players.values()):
            fails.append(f"{n}: low as bright as a player ({v:.1f})")
    for n, v in players.items():
        if not 95 <= v <= 130:
            fails.append(f"{n}: player outside 95-130 ({v:.1f})")
    avg = sum(players.values()) / len(players)
    s = rows["S"][0]
    if s < avg:
        fails.append(f"S: Scatter under the players' average ({s:.1f} < {avg:.1f})")
    for n, (mean, median, path) in wilds.items():
        if mean < 145 or median < 170:
            fails.append(f"{n}: WILD not bright enough (mean {mean:.1f}, median {median:.1f})")
        if mean <= max(players.values()):
            fails.append(f"{n}: WILD not above every player ({mean:.1f})")
        if s >= mean:
            fails.append(f"S: Scatter as bright as {n} ({s:.1f} vs {mean:.1f})")
    for name, (mean, median, path) in rows.items():
        how = "on its cell" if name[0] in "LS" else "card"
        print(f"  {name:5s} mean {mean:6.1f}  median {median:6.1f}  {how:11s} {os.path.relpath(path, ROOT)}")
    if fails:
        print("FAIL: symbol value ladder")
        for f in fails:
            print("  - " + f)
        sys.exit(1)
    print("OK: 視覺重量與賠付階級一致 (lows < players <= Scatter < WILD)")


if __name__ == "__main__":
    main()
