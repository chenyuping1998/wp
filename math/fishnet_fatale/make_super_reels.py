"""Plumed Altar math v2 (Stone 2026-11-24): the second buy tier (super_bonus, 200x) drops twice as many gems
instead of promising 10x+ gems. FRS = FR0 with 8 more M per reel (8 -> 16 of 400 cells, density 2% -> 4%);
every other cell is FR0's, so the tier differs from the first buy only in how often gems land.
Specials keep make_reels.py's rule: on their own cells, at least 3 apart.

  python make_super_reels.py [seed]
"""

import csv
import random
import sys

EXTRA = 8


def main(seed=24):
    rng = random.Random(seed)
    rows = list(csv.reader(open("reels/FR0.csv")))
    cols = [list(c) for c in zip(*rows)]
    for col in cols:
        n = len(col)
        for _ in range(EXTRA):
            free = [i for i in range(2, n - 2)
                    if col[i] not in ("S", "M") and all(col[j] not in ("S", "M") for j in range(i - 2, i + 3))]
            col[rng.choice(free)] = "M"
    with open("reels/FRS.csv", "w", newline="") as f:
        csv.writer(f).writerows(zip(*cols))
    for k, col in enumerate(cols):
        print(f"reel {k}: M {col.count('M')}, S {col.count('S')}, len {len(col)}")


if __name__ == "__main__":
    main(int(sys.argv[1]) if len(sys.argv) > 1 else 24)
