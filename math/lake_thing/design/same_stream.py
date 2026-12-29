"""The dealer (game_dealer.py) and the rules against the C++ prototype on the SAME random numbers.

    /Applications/anaconda3/envs/math-sdk/bin/python games/lake_thing/design/same_stream.py [seed] [multiplier]

crosscheck_proto.py proves the rules on cells dog.cpp drew. Here Python runs dog.cpp's generator itself, deals its own
cells and plays the hand; every cell in dealing order and every payout has to be the same. So the odds in game_config.py
and the order and number of draws are the prototype's.
"""

import json
import os
import sys
from collections import Counter

import crosscheck_proto as proto  # compiles dog if needed, sets the paths
import game_calculations as g
from game_config import BIG, BREAD, HOLD, JAM, MODES, PROTO_KEY, REELS, SPIN
from game_dealer import Dealer, scatter_cells

M64 = (1 << 64) - 1
SEED = int(sys.argv[1]) if len(sys.argv) > 1 else 977
TIMES = float(sys.argv[2]) if len(sys.argv) > 2 else 1


def stream(seed):
    """dog.cpp `Rng`: xorshift128+ seeded by splitmix64, 53-bit floats."""
    def mix(x):
        x = (x + 0x9E3779B97F4A7C15) & M64
        z = ((x ^ (x >> 30)) * 0xBF58476D1CE4E5B9) & M64
        z = ((z ^ (z >> 27)) * 0x94D049BB133111EB) & M64
        return x, z ^ (z >> 31)

    seed, a = mix(seed)
    _, b = mix(seed)

    def u():
        nonlocal a, b
        x, y = a, b
        a = y
        x ^= (x << 23) & M64
        b = x ^ y ^ (x >> 17) ^ (y >> 26)
        return (((b + y) & M64) >> 11) * 1.1102230246251565e-16

    return u


def token(cell):
    return 200 + cell - JAM if cell > JAM else 100 + cell - BREAD if cell > BREAD else cell


class Logged(Dealer):
    """Writes every dealt cell down in dog.cpp's order."""

    def __init__(self, table, rnd, log):
        super().__init__(table, rnd)
        self.log = log

    def board(self):
        grid = super().board()
        self.log += [token(c) for column in grid for c in column]
        return grid

    def refill(self, reel, count, kind):
        new = super().refill(reel, count, kind)
        self.log += [token(c) for c in reversed(new)]
        return new


def hold(setup, rnd, log):
    opened, ledger = [False] * REELS, [0]
    while sum(opened) < setup["open"]:
        opened[int(rnd() * REELS)] = True
    log.append(1000 + sum(1 << r for r in range(REELS) if opened[r]))
    dealer = Logged(setup["table"], rnd, log)

    def settle(tenths):
        ledger[0] += tenths
        return ledger[0] >= g.CAP10

    g.play_hold_still(setup["spins"], opened, dealer.board, dealer.refill, g.mute, lambda *_: 1 << 60, settle)
    return min(g.CAP10, ledger[0])


def big(setup, rnd, log):
    dealer, ledger = Logged(setup["table"], rnd, log), [0]

    def settle(tenths):
        ledger[0] += tenths

    g.play_this_big(setup["spins"], setup["start"], dealer.board, dealer.refill, g.mute, lambda *_: 1 << 60, settle)
    return min(g.CAP10, ledger[0])


def play(mode, rnd, log):
    if mode in HOLD:
        return hold(HOLD[mode], rnd, log)
    if mode in BIG:
        return big(BIG[mode], rnd, log)
    dealer = Logged(SPIN[mode], rnd, log)
    grid = dealer.board()
    scatters = len(scatter_cells(grid))
    total = min(g.CAP10, g.play_spin(grid, dealer.refill).win)
    if scatters >= 3 and total < g.CAP10:
        total = min(g.CAP10, total + (big(BIG["natural"], rnd, log) if scatters > 3 else hold(HOLD["natural"], rnd, log)))
    return total


if __name__ == "__main__":
    P, wrong, total = json.load(open(proto.PROTO + "/params.json", encoding="utf-8")), 0, 0
    for mode, hands in (("base", 200000), ("tipoff", 40000), ("twologs", 40000), ("holdstill", 8000), ("thisbig", 8000), ("endtoend", 30000), ("evenbigger", 6000)):
        assert mode in MODES
        hands, dump = int(hands * TIMES), proto.WORK + f"/same_{os.getpid()}.txt"
        proto.design.play(P, PROTO_KEY[mode], hands, seed=SEED, dump=dump)
        rnd, bad, cells, kinds = stream(SEED * 1000003 + 7), 0, 0, Counter()
        with open(dump, encoding="utf-8") as handle:
            for n, line in enumerate(handle):
                head, body = line.rstrip("\n").split("|")
                log, want = [], [int(x) for x in body.split()]
                got = play(mode, rnd, log)
                cells += len(log)
                if got != int(head.split()[0]) or log != want:
                    bad += 1
                    print("  DIFFERENT", mode, "hand", n, got, head, flush=True)
                    break  # the streams have parted: nothing after this means anything
                kinds["capped"] += got == g.CAP10
        os.remove(dump)
        wrong, total = wrong + bad, total + n + 1
        print(f"{mode:<11}{n + 1:>7} hands, {cells:>9} cells dealt, {bad} different  {dict(kinds)}", flush=True)
    print(f"TOTAL {total} hands, {wrong} different")
    sys.exit(bool(wrong))
