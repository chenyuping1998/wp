"""Deterministic reel-strip generator for Wild Alchemy.

Run from this directory:
    python make_reels.py

Two kinds of strip:

  * 1x1 strips, six columns, one per reel (BR0 base, BR1 trigger-rich,
    FR0 free game, WCAP max-win). Composition is symbol counts per reel.
  * block strips, ONE column each, for the wide reels: <family><size>.csv,
    family B (base) / T (trigger-rich) / F (free) / P (max-win), size 2..6.
    A reel group of width s spins one of these as a single wide reel of
    s x s symbols; the board builder picks the family from the 1x1 strip set
    in play (game_config.bar_family).

WILD is never on a strip: it only appears when the character converts a
person symbol (H1-H4). The reference boards showed the four persons and the
four royals at near-equal shares (10-13% each), scatter at about 3.5% of
cells in the base game and absent from the free game, and no scatter inside
any block of 3x3 or larger — the compositions below keep those shapes. The
optimizer sets RTP from lookup weights, so these counts shape hit rate and
volatility, not return.
"""

import csv
import os
import random

NUM_REELS = 6
STRIP_LEN = 64
BLOCK_LEN = 32

SYMBOLS = ["H1", "H2", "H3", "H4", "L1", "L2", "L3", "L4", "S"]

# name -> count per reel (same on every reel; the order is shuffled per reel)
BASE = {"H1": 7, "H2": 7, "H3": 7, "H4": 7, "L1": 9, "L2": 9, "L3": 8, "L4": 8, "S": 2}
# Forced-trigger books are drawn by rejection until the board shows the exact
# scatter-cell count asked for, so the strip the trigger spins use carries
# more scatters than the base strip. Everything else matches BASE.
TRIGGER = {"H1": 7, "H2": 7, "H3": 7, "H4": 7, "L1": 8, "L2": 8, "L3": 8, "L4": 7, "S": 5}
# Free game: no scatter at all (the feature never retriggers from scatters).
FREE = {"H1": 8, "H2": 8, "H3": 8, "H4": 8, "L1": 8, "L2": 8, "L3": 8, "L4": 8, "S": 0}
# Max-win books: person-heavy so conversions pile points onto the ladder.
WINCAP = {"H1": 11, "H2": 11, "H3": 11, "H4": 11, "L1": 5, "L2": 5, "L3": 5, "L4": 5, "S": 0}

BLOCKS = {
    # 2x2 blocks in the base game can be scatters (a 2x2 castle counts 4 cells)
    "B2": {"H1": 4, "H2": 4, "H3": 4, "H4": 4, "L1": 4, "L2": 4, "L3": 3, "L4": 4, "S": 1},
    "B": {"H1": 4, "H2": 4, "H3": 4, "H4": 4, "L1": 4, "L2": 4, "L3": 4, "L4": 4, "S": 0},
    "T2": {"H1": 4, "H2": 4, "H3": 4, "H4": 4, "L1": 3, "L2": 3, "L3": 3, "L4": 3, "S": 4},
    "T": {"H1": 4, "H2": 4, "H3": 4, "H4": 4, "L1": 4, "L2": 4, "L3": 4, "L4": 4, "S": 0},
    "F": {"H1": 4, "H2": 4, "H3": 4, "H4": 4, "L1": 4, "L2": 4, "L3": 4, "L4": 4, "S": 0},
    "P": {"H1": 6, "H2": 6, "H3": 6, "H4": 6, "L1": 2, "L2": 2, "L3": 2, "L4": 2, "S": 0},
}


def strip_from(counts: dict, length: int, rng: random.Random) -> list:
    out = []
    for name in SYMBOLS:
        out += [name] * counts.get(name, 0)
    assert len(out) == length, (counts, len(out))
    rng.shuffle(out)
    # no two scatters adjacent on a strip, so a window never stacks them
    for _ in range(20):
        bad = [i for i in range(length) if out[i] == "S" and out[(i + 1) % length] == "S"]
        if not bad:
            break
        for i in bad:
            j = rng.randrange(length)
            out[i], out[j] = out[j], out[i]
    return out


def write_reelset(filename: str, counts: dict, seed: int) -> None:
    rng = random.Random(seed)
    columns = [strip_from(counts, STRIP_LEN, rng) for _ in range(NUM_REELS)]
    with open(filename, "w", newline="", encoding="utf-8") as handle:
        writer = csv.writer(handle)
        for row in range(STRIP_LEN):
            writer.writerow([columns[reel][row] for reel in range(NUM_REELS)])


def write_block(filename: str, counts: dict, seed: int) -> None:
    rng = random.Random(seed)
    column = strip_from(counts, BLOCK_LEN, rng)
    with open(filename, "w", newline="", encoding="utf-8") as handle:
        writer = csv.writer(handle)
        for name in column:
            writer.writerow([name])


def main():
    here = os.path.dirname(os.path.abspath(__file__))
    write_reelset(os.path.join(here, "BR0.csv"), BASE, 1001)
    write_reelset(os.path.join(here, "BR1.csv"), TRIGGER, 1002)
    write_reelset(os.path.join(here, "FR0.csv"), FREE, 1003)
    write_reelset(os.path.join(here, "WCAP.csv"), WINCAP, 1004)
    seed = 2000
    for family in "BTFP":
        for size in range(2, 7):
            key = f"{family}{size}" if f"{family}{size}" in BLOCKS else family
            write_block(os.path.join(here, f"{family}{size}.csv"), BLOCKS[key], seed)
            seed += 1
    print("wrote 4 reel sets and 20 block strips")


if __name__ == "__main__":
    main()
