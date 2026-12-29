"""Blur strips for the client (reels/*.csv). The maths never reads them: boards are dealt cell by cell.

BR0 base, FR0 RISING RESERVE, SR0 WHITE GLOVE SALE (no A K Q J, no scatter). Same symbol weights as the deal, a few
paddles and scatters so they are seen passing by. No digits on any strip (SPEC 3.1).
"""

import os
import random

NAMES = ("L4", "L3", "L2", "L1", "H5", "H4", "H3", "H2", "H1")
WEIGHTS = (17, 17, 16, 16, 10, 9, 8, 7, 5)
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "reels")
LENGTH = 60


def strip(rng, names, weights, extras):
    cells = rng.choices(names, weights, k=LENGTH)
    spots = rng.sample(range(0, LENGTH, 5), sum(extras.values()))
    for name, count in extras.items():
        for _ in range(count):
            cells[spots.pop()] = name
    return cells


rng = random.Random(20261223)
for file, names, weights, extras in (
    ("BR0", NAMES, WEIGHTS, {"W": 1, "P": 2, "S": 2}),
    ("FR0", NAMES, WEIGHTS, {"W": 1, "P": 4, "S": 1}),
    ("SR0", NAMES[4:], WEIGHTS[4:], {"W": 1, "P": 3}),
):
    reels = [strip(rng, names, weights, extras) for _ in range(5)]
    with open(os.path.join(OUT, f"{file}.csv"), "w", encoding="utf-8") as handle:
        for row in zip(*reels):
            handle.write(",".join(row) + "\n")
    print(file, LENGTH, "rows")
