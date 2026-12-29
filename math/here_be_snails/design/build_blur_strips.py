"""Blur strips for the client (reels/*.csv, paddingReels in the config). The maths never reads them.

BR0 paid spins, FR0 features. Six paying symbols by the refill weights of game_config, no WILD. No column shows three
of a kind in a row, and no 7x5 window with every reel at the same offset holds 5 joined cells (EVENTS.md, addendum 6).
"""

import os
import random
import sys
from collections import Counter

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [os.path.join(HERE, ".."), os.path.join(HERE, "..", "..", "..")]
from game_calculations import clusters  # noqa: E402
from game_config import BASE_FILL, NAMES, REELS, ROWS, SEASON_WEIGHTS  # noqa: E402

LENGTH = 48


def window(strips, top):
    return [strip[(top + row) % LENGTH] for strip in strips for row in range(ROWS)]


def build(rng, weights):
    """Exact symbol counts by weight on every reel, then swaps inside a reel until no window pays."""
    total, strips = sum(weights), []
    for _ in range(REELS):
        counts = [int(LENGTH * w / total) for w in weights]
        for i in sorted(range(6), key=lambda i: LENGTH * weights[i] / total % 1, reverse=True)[:LENGTH - sum(counts)]:
            counts[i] += 1
        strip = [s for s, n in enumerate(counts) for _ in range(n)]
        rng.shuffle(strip)
        strips.append(strip)

    def bad(rows):
        n = 0
        for top in rows:
            n += 3 * len(clusters(window(strips, top)))
            n += sum(s[top] == s[(top + 1) % LENGTH] == s[(top + 2) % LENGTH] for s in strips)
        return n

    everything, score = range(LENGTH), None
    score = bad(everything)
    while score:
        strip = strips[rng.randrange(REELS)]
        a, b = rng.randrange(LENGTH), rng.randrange(LENGTH)
        near = {(x - k) % LENGTH for x in (a, b) for k in range(ROWS)}
        before = bad(near)
        strip[a], strip[b] = strip[b], strip[a]
        after = bad(near)
        if after > before:
            strip[a], strip[b] = strip[b], strip[a]
        else:
            score += after - before
    assert not bad(everything)
    return strips


if __name__ == "__main__":
    rng = random.Random(20261224)
    os.makedirs(os.path.join(HERE, "..", "reels"), exist_ok=True)
    for name, weights in (("BR0", BASE_FILL), ("FR0", SEASON_WEIGHTS)):
        strips = build(rng, weights)
        with open(os.path.join(HERE, "..", "reels", f"{name}.csv"), "w", encoding="utf-8") as handle:
            handle.writelines(",".join(NAMES[c] for c in row) + "\n" for row in zip(*strips))
        print(name, REELS, "x", LENGTH, dict(Counter(NAMES[c] for s in strips for c in s)), "windows that pay: 0")
