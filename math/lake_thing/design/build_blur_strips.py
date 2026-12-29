"""Blur strips for the client (reels/*.csv, paddingReels in the config). The maths never reads them.

Ten paying symbols by the weights of game_config, no BREAD, JAM or SCATTER. No column shows three of a kind in a row and no
6x4 window with every reel at the same offset pays.
"""

import os
import random
import sys
from collections import Counter

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [os.path.join(HERE, ".."), os.path.join(HERE, "..", "..", "..")]
from game_calculations import ways  # noqa: E402
from game_config import NAMES, REELS, ROWS, SYMBOL_WEIGHTS  # noqa: E402

LENGTH = 50


def build(rng):
    """Exact symbol counts by weight on every reel, then swaps inside a reel until no window pays."""
    total = sum(SYMBOL_WEIGHTS)
    counts = [round(LENGTH * w / total) for w in SYMBOL_WEIGHTS]
    assert sum(counts) == LENGTH, counts
    strips = [[s for s, n in enumerate(counts) for _ in range(n)] for _ in range(REELS)]
    for strip in strips:
        rng.shuffle(strip)

    def bad():
        n = 0
        for top in range(LENGTH):
            n += len(ways([[strip[(top + row) % LENGTH] for row in range(ROWS)] for strip in strips]))
            n += sum(s[top] == s[(top + 1) % LENGTH] == s[(top + 2) % LENGTH] for s in strips)
        return n

    score = bad()
    while score:
        strip, a, b = strips[rng.randrange(REELS)], rng.randrange(LENGTH), rng.randrange(LENGTH)
        strip[a], strip[b] = strip[b], strip[a]
        after = bad()
        if after > score:
            strip[a], strip[b] = strip[b], strip[a]
        else:
            score = after
    return strips


if __name__ == "__main__":
    rng = random.Random(20261226)
    for name in ("BR0", "FR0"):
        strips = build(rng)
        with open(os.path.join(HERE, "..", "reels", f"{name}.csv"), "w", encoding="utf-8") as handle:
            handle.writelines(",".join(NAMES[c] for c in row) + "\n" for row in zip(*strips))
        print(name, REELS, "x", LENGTH, dict(Counter(NAMES[c] for s in strips for c in s)), "windows that pay: 0")
