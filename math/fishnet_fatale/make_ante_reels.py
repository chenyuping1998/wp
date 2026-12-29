"""Fishnet Fatale math v2 (2026-12-14, SPEC 3.1b): base-game strips for the two ante tiers.

BRB (FRONT ROW, 3x) and BRV (VIP BOOTH, 6x) are BR0 with extra S per reel; every other cell is BR0's, so
the tiers' base spins differ from the 1x game only in how many Neon Stars land. The free-game trigger itself
is forced (4-5 S) and its frequency comes from the optimizer's weights; the S density only sets how often a
non-trigger spin shows 3 S. That is matched to each tier's trigger rate, as in base (3 S every ~131 spins,
FS every ~140): BRB 3 S every ~37 spins (FS ~34), BRV every ~14 (FS ~15).
Specials keep make_reels.py's rule: on their own cells, at least 3 apart.

  python make_ante_reels.py      (writes reels/BRB.csv, reels/BRV.csv; BR0 is only read)
"""

import csv
import random

STRIPS = {"BRB": (4, 1214), "BRV": (9, 1214)}  # extra S per reel, seed


def build(extra, seed):
    rng = random.Random(seed)
    rows = list(csv.reader(open("reels/BR0.csv")))
    cols = [list(c) for c in zip(*rows)]
    for col in cols:
        n = len(col)
        for _ in range(extra):
            free = [i for i in range(2, n - 2)
                    if col[i] not in ("S", "M") and all(col[j] not in ("S", "M") for j in range(i - 2, i + 3))]
            col[rng.choice(free)] = "S"
    return cols


def s_counts(cols, rows=5):
    """P(k S on the 5 visible rows), exact over every stop of every reel."""
    tot = [1.0]
    for c in cols:
        n = len(c)
        cnt = [0] * 4
        for s in range(n):
            cnt[sum(1 for j in range(rows) if c[(s + j) % n] == "S")] += 1
        new = [0.0] * (len(tot) + 3)
        for i, a in enumerate(tot):
            for j, b in enumerate(cnt):
                new[i + j] += a * b / n
        tot = new
    return tot


def main():
    for name, (extra, seed) in STRIPS.items():
        cols = build(extra, seed)
        with open(f"reels/{name}.csv", "w", newline="") as f:
            csv.writer(f).writerows(zip(*cols))
        d = s_counts(cols)
        print(f"{name}: S per reel {[c.count('S') for c in cols]}, M {[c.count('M') for c in cols]}, "
              f"3 S 1 in {1 / d[3]:.1f}, 4+ S (redrawn) 1 in {1 / sum(d[4:]):.0f}")


if __name__ == "__main__":
    main()
