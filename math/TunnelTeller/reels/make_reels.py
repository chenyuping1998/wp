"""Deterministic reel-strip generator for Tunnel Teller.

Run from anywhere:
    python reels/make_reels.py

The strips carry the seven paying symbols, the unflipped coin `C` (every reel)
and the sack WILD `POT` (reels 2-4 only). The dynamite scatter `S` is never on
a strip: the board builder places it from the scatter-count table in
game_config (SPEC §0 asks for two scatters about 1 in 59 AND a natural three
about 1 in 350, which independent strip cells cannot give together).

Coin and sack frequencies follow the reference boards (15,000 cells, S§3): a
coin on about one board in 4.9 (reference 4.6), a sack on one in 12.5. The
paying symbols do NOT follow the reference's even 13.6% each (see PATTERN). A
coin or sack is never within two cells of another of its kind on the same
strip, so one reel never shows two.

The optimizer sets RTP from lookup weights; these counts shape the base game's
hit rate, coin and sack frequencies and its share of the return.
"""

import csv
import os
import random

NUM_REELS = 5
STRIP_LEN = 300
PAYING = ["H1", "H2", "H3", "H4", "L1", "L2", "L3"]

# per reel: coins, sacks, then paying-symbol weights (the remainder is split by these)
COINS = (4, 4, 4, 5, 5)          # about one board in 4.9 shows a coin (reference 1 in 4.6)
POTS = (0, 3, 2, 3, 0)           # about one board in 12.5 shows a sack (reference 1 in 12.5)
# Paytable A pays more than the reference's (0.35 -> 0.4, 0.05 -> 0.1 ...), and the
# base game has to give up return to the BONUS (SPEC §1: base about 70%). Rather
# than thin the symbols, reels 1-4 alternate which group they favour 3.5 : 1:
# group A = H1 H3 L1 L3, group B = H2 H4 L2, reel 5 even. Fewer runs start, so
# both the line return and the hit rate fall (100,000-spin probe with the coin changes in
# game_config: lines 54% -> 39%, coin prize 44% -> 30%, raw hit rate 1 in 2.37 -> 1 in
# 3.09 counting BONUS rounds), and every symbol still lands on every reel.
GROUP_A, GROUP_B, FAVOUR = ("H1", "H3", "L1", "L3"), ("H2", "H4", "L2"), 3.5
PATTERN = ("A", "B", "A", "B", "-")


def pay_weights(reel: int) -> dict:
    group = {"A": GROUP_A, "B": GROUP_B}.get(PATTERN[reel], ())
    return {s: (FAVOUR if s in group else 1.0) for s in PAYING}


def paying_counts(remaining: int, weights: dict) -> dict:
    total = sum(weights.values())
    counts = {s: int(remaining * w / total) for s, w in weights.items()}
    left = remaining - sum(counts.values())
    for s in sorted(weights, key=lambda s: (-((remaining * weights[s] / total) % 1), s))[:left]:
        counts[s] += 1
    return counts


def spaced_ok(strip: list, name: str, gap: int = 3) -> bool:
    idx = [i for i, s in enumerate(strip) if s == name]
    n = len(strip)
    return all(min((b - a) % n, (a - b) % n) >= gap for i, a in enumerate(idx) for b in idx[i + 1:])


# buy_coin (cost 30) strip BRC: the same paying-symbol pattern, a coin in about 22%
# of cells (so a board shows about 3.4 coins, often two on one reel: no spacing rule
# for coins here) and twice the sacks. Sacks keep the spacing rule.
COINS_BRC = (66, 66, 66, 70, 70)
POTS_BRC = (0, 6, 5, 6, 0)


def make_strip(reel: int, rng: random.Random, coins=COINS, pots=POTS, coin_gap=3) -> list:
    specials = [("C", coins[reel]), ("POT", pots[reel])]
    remaining = STRIP_LEN - sum(n for _, n in specials)
    out = []
    for s, n in paying_counts(remaining, pay_weights(reel)).items():
        out += [s] * n
    for s, n in specials:
        out += [s] * n
    assert len(out) == STRIP_LEN
    while True:
        rng.shuffle(out)
        if spaced_ok(out, "C", coin_gap) and spaced_ok(out, "POT"):
            return out


def write(name: str, seed: int, coins, pots, coin_gap=3) -> None:
    here = os.path.dirname(os.path.abspath(__file__))
    rng = random.Random(seed)
    columns = [make_strip(reel, rng, coins, pots, coin_gap) for reel in range(NUM_REELS)]
    with open(os.path.join(here, f"{name}.csv"), "w", newline="", encoding="utf-8") as handle:
        writer = csv.writer(handle)
        for row in range(STRIP_LEN):
            writer.writerow([columns[reel][row] for reel in range(NUM_REELS)])
    for reel, col in enumerate(columns):
        print(f"{name} reel {reel + 1}: " + " ".join(f"{s}={col.count(s)}" for s in PAYING + ["C", "POT"]))
    print(f"wrote {name}.csv")


def main():
    write("BR0", 20261127, COINS, POTS)
    write("BRC", 20261128, COINS_BRC, POTS_BRC, coin_gap=1)


if __name__ == "__main__":
    main()
