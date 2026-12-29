"""Deterministic reel-strip generator for Bounty Blade.

Run from this directory:
    python make_reels.py

The strips carry ONLY the nine paying symbols. The special symbols (VOLLEY
`FIRE`, DUEL `VS`, SLASH `KILL`, bounty scatter `S`) are never on a strip: the
board builder places them from per-mode layout weights (game_config), because
the game's rules about them are board-level (at most one per reel, never two
kinds on the same board, an exact count for a bought feature) and their
frequency is the thing Stone signs off on. WILD is never on a strip either: it
only appears where a VOLLEY lands.

Composition follows the reference boards (13,050 cells): the four royals at
about 15-16% each, H4/H5 about 10%, H2/H3 about 5-6%, H1 about 4.4%; the free
game runs a little richer in H4/H5. About one cell in ten sits under an equal
neighbour (vertical runs of two), which a plain shuffle of these counts already
gives, so nothing is stacked on purpose except on the max-win strip.

The optimizer sets RTP from lookup weights; these counts shape hit rate and
volatility, not return.
"""

import csv
import os
import random

NUM_REELS = 5
STRIP_LEN = 100

SYMBOLS = ["H1", "H2", "H3", "H4", "H5", "L1", "L2", "L3", "L4"]

BASE = {"H1": 5, "H2": 6, "H3": 6, "H4": 10, "H5": 10, "L1": 16, "L2": 16, "L3": 16, "L4": 15}
FREE = {"H1": 5, "H2": 7, "H3": 6, "H4": 12, "H5": 12, "L1": 15, "L2": 15, "L3": 15, "L4": 13}
# Max-win books: nearly every line is five H1 through the multiplier reels.
WINCAP = {"H1": 88, "H2": 4, "H3": 4, "H4": 2, "H5": 2, "L1": 0, "L2": 0, "L3": 0, "L4": 0}


def strip_from(counts: dict, rng: random.Random) -> list:
    out = []
    for name in SYMBOLS:
        out += [name] * counts.get(name, 0)
    assert len(out) == STRIP_LEN, (counts, len(out))
    rng.shuffle(out)
    return out


def write_reelset(filename: str, counts: dict, seed: int) -> None:
    rng = random.Random(seed)
    columns = [strip_from(counts, rng) for _ in range(NUM_REELS)]
    with open(filename, "w", newline="", encoding="utf-8") as handle:
        writer = csv.writer(handle)
        for row in range(STRIP_LEN):
            writer.writerow([columns[reel][row] for reel in range(NUM_REELS)])


def main():
    here = os.path.dirname(os.path.abspath(__file__))
    write_reelset(os.path.join(here, "BR0.csv"), BASE, 3001)
    write_reelset(os.path.join(here, "FR0.csv"), FREE, 3002)
    write_reelset(os.path.join(here, "WCAP.csv"), WINCAP, 3003)
    print("wrote BR0, FR0, WCAP")


if __name__ == "__main__":
    main()
