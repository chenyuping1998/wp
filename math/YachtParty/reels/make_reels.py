"""Deterministic reel-strip generator for Yacht Party.

    /Applications/anaconda3/envs/math-sdk/bin/python reels/make_reels.py

BR0  base game: the ten paying symbols only. The scatters S1/S2 are never on a
     strip: the board builder places them (game_config SCATTER_COUNT), which
     keeps one scatter per reel and lets respins redraw everything else.
FR0  FREE GAME: the paying symbols plus W.
FRW  FREE GAME with the wildPlus balloon prize: the same with more W.

Strips are built from blocks: a symbol (by weight, never the previous block's)
repeated 1-3 times (block-length weights *_STACK). The reference boards are
clustered like this: 22% of vertically adjacent cells match (a shuffled strip
gives about 11%) and 6.6% of reel windows show one symbol three times, which is
why its lines return about 60%. A W is a single cell, never within three cells
of another W, so one reel never shows two. The shapes come from the probes in
design/measure_raw.py (logs in design/logs/).
"""

import csv
import os
import random

NUM_REELS = 5
STRIP_LEN = 200
PAYING = ["H1", "H2", "H3", "H4", "F", "L1", "L2", "L3", "L4", "L5"]

# Relative weights of the paying symbols per strip; W is a fixed count per reel.
BASE_WEIGHTS = {"H1": 4.9, "H2": 4.9, "H3": 7.7, "H4": 7.1, "F": 15.4,
                "L1": 11.2, "L2": 11.5, "L3": 12.4, "L4": 12.2, "L5": 12.7}
FG_WEIGHTS = {"H1": 6.8, "H2": 9.4, "H3": 9.2, "H4": 9.3, "F": 10.0,
              "L1": 8.1, "L2": 8.0, "L3": 10.1, "L4": 10.0, "L5": 10.0}
# Shaping C (game_config FG section): W 3 per reel, 8 on the wildPlus strip; F weight 10.
FR0_WILDS = (3, 3, 3, 3, 3)
FRW_WILDS = (8, 8, 8, 8, 8)
BASE_STACK = {1: 1.0}   # C: unstacked (paying base mean 0.95x, see game_optimization BASEGAME_HR)
FG_STACK = {1: 1.0}


def spaced_ok(strip: list, name: str, gap: int = 3) -> bool:
    idx = [i for i, s in enumerate(strip) if s == name]
    n = len(strip)
    return all(min((b - a) % n, (a - b) % n) >= gap for i, a in enumerate(idx) for b in idx[i + 1:])


def make_strip(rng: random.Random, weights: dict, wilds: int, stack=None) -> list:
    """STRIP_LEN cells: blocks of paying symbols, then `wilds` single W spaced >= 3 apart."""
    stack = stack or {1: 1.0}
    cells = STRIP_LEN - wilds
    syms = list(weights)
    out, prev = [], None
    while len(out) < cells:
        while True:
            sym = rng.choices(syms, [weights[x] for x in syms])[0]
            if sym != prev or len(syms) == 1:
                break
        out += [sym] * rng.choices(list(stack), list(stack.values()))[0]
        prev = sym
    out = out[:cells]
    if wilds:
        while True:
            picks = sorted(rng.sample(range(cells), wilds))
            gaps = [b - a for a, b in zip(picks, picks[1:])] + [picks[0] + cells - picks[-1]]
            if min(gaps) >= 3:
                break
        for k, at in enumerate(picks):
            out.insert(at + k, "W")
    assert len(out) == STRIP_LEN and spaced_ok(out, "W")
    return out


SEEDS = {"BR0": 20261204, "FR0": 20261205, "FRW": 20261206}


def build(name: str, weights: dict, wilds=(0,) * NUM_REELS, stack=None) -> list:
    """The five strips of `name` (also used in memory by design/measure_raw.py)."""
    rng = random.Random(SEEDS[name])
    return [make_strip(rng, weights, wilds[reel], stack) for reel in range(NUM_REELS)]


def write(name: str, weights: dict, wilds=(0,) * NUM_REELS, stack=None) -> None:
    here = os.path.dirname(os.path.abspath(__file__))
    columns = build(name, weights, wilds, stack)
    with open(os.path.join(here, f"{name}.csv"), "w", newline="", encoding="utf-8") as handle:
        writer = csv.writer(handle)
        for row in range(STRIP_LEN):
            writer.writerow([columns[reel][row] for reel in range(NUM_REELS)])
    for reel, col in enumerate(columns):
        print(f"{name} reel {reel + 1}: " + " ".join(f"{s}={col.count(s)}" for s in PAYING + ["W"] if col.count(s)))
    print(f"wrote {name}.csv")


def main():
    write("BR0", BASE_WEIGHTS, stack=BASE_STACK)
    write("FR0", FG_WEIGHTS, FR0_WILDS, FG_STACK)
    write("FRW", FG_WEIGHTS, FRW_WILDS, FG_STACK)


if __name__ == "__main__":
    main()
