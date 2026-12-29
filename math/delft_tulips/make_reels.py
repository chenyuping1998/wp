"""Build BR0 / BRA / FR0 / WCAP for the 6-reel x 5-row board.

Pay-anywhere on 30 cells needs symbols to arrive in runs, or 8-of-a-kind is too rare:
each strip is a sequence of runs whose length is drawn from RUN, symbols by weight.
S and M are single and never next to each other. BRA (ante) carries more S.

  python make_reels.py [seed]
"""

import csv
import random
import sys

REELS, LENGTH = 6, 400
LOW = {"L5": 16, "L4": 15, "L3": 14, "L2": 13, "L1": 12}
PAYING = {
    "BR0": {**LOW, "H4": 10, "H3": 9, "H2": 7, "H1": 5},
    "BRA": {**LOW, "H4": 10, "H3": 9, "H2": 7, "H1": 5},
    "FR0": {**LOW, "H4": 10, "H3": 9, "H2": 7, "H1": 5},
    "WCAP": {"L5": 4, "L4": 4, "L3": 4, "L2": 4, "L1": 4, "H4": 6, "H3": 8, "H2": 12, "H1": 40},
}
SCATTERS = {"BR0": 6, "BRA": 8, "FR0": 5, "WCAP": 4}
PEARLS = {"BR0": 3, "BRA": 3, "FR0": 8, "WCAP": 10}
RUN = {
    "BR0": {1: 62, 2: 26, 3: 9, 4: 3},
    "BRA": {1: 62, 2: 26, 3: 9, 4: 3},
    "FR0": {1: 45, 2: 32, 3: 15, 4: 6, 5: 2},
    "WCAP": {1: 45, 2: 32, 3: 15, 4: 6, 5: 2},
}


def pick(rng, table):
    return rng.choices(list(table), weights=list(table.values()))[0]


def strip(rng, name):
    out = []
    while len(out) < LENGTH:
        sym = pick(rng, PAYING[name])
        if out and out[-1] == sym:
            continue
        out.extend([sym] * pick(rng, RUN[name]))
    out = out[:LENGTH]
    # specials on their own cells, at least 3 apart
    cells = list(range(2, LENGTH - 2, 3))
    rng.shuffle(cells)
    for s in cells[: SCATTERS[name]]:
        out[s] = "S"
    for s in cells[SCATTERS[name]: SCATTERS[name] + PEARLS[name]]:
        out[s] = "M"
    return out


def main(seed=11):
    rng = random.Random(seed)
    for name in PAYING:
        cols = [strip(rng, name) for _ in range(REELS)]
        with open(f"reels/{name}.csv", "w", newline="") as f:
            csv.writer(f).writerows(zip(*cols))


if __name__ == "__main__":
    main(int(sys.argv[1]) if len(sys.argv) > 1 else 11)
