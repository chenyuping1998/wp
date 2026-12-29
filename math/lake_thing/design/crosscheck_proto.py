"""The pure rules (game_calculations.py) against the C++ prototype, hand by hand.

    /Applications/anaconda3/envs/math-sdk/bin/python games/lake_thing/design/crosscheck_proto.py [seed] [multiplier]

dog.cpp only hands over the cells it drew (opening boards and every refill); everything else is worked out again here.
Per hand: ways, lake pay, number of SCATTERs and the round's total have to be equal, and the drawn cells have to be used up
exactly. The prototype plays THIS BIG to its last spin even when the product has passed the cap; the books stop there
(reading R11). So the round is replayed without that stop here, and once more with it: same payout.
Same nine runs as math-proto/crosscheck.py (200,000 hands; two of them with loaded tables), our own seed.
"""

import copy
import json
import os
import subprocess
import sys
import tempfile
from collections import Counter

sys.dont_write_bytecode = True
HERE = os.path.dirname(os.path.abspath(__file__))
PROTO = "/Users/stone/stake-engine/new-games/lake-thing/math-proto"
WORK = os.path.join(tempfile.gettempdir(), "lake_thing_dog")  # the compiled prototype and its dumps; delete when done
os.makedirs(WORK, exist_ok=True)
os.environ["LD_TMP"] = WORK
if not os.path.exists(WORK + "/dog") or os.path.getmtime(WORK + "/dog") < os.path.getmtime(PROTO + "/dog.cpp"):
    subprocess.run(["clang++", "-O3", "-march=native", "-std=c++17", "-o", WORK + "/dog", PROTO + "/dog.cpp"], check=True)
sys.path[:0] = [os.path.join(HERE, "..")]
import game_calculations as g  # noqa: E402
from game_config import BREAD, JAM, REELS, ROWS  # noqa: E402

sys.path.append(PROTO)
import design  # noqa: E402  (the prototype's own caller: writes the cfg and runs `dog ... dump`)

seen = Counter()


def cell(token):
    return JAM + token - 200 if token > 200 else BREAD + token - 100 if token > 100 else token


class Tape:
    """The drawn cells of one hand, in dog.cpp's order: refills are listed reel by reel, from the bottom up."""

    def __init__(self, tokens):
        self.tokens, self.at = tokens, 0

    def next(self):
        self.at += 1
        return self.tokens[self.at - 1]

    def board(self):
        return [[cell(self.next()) for _ in range(ROWS)] for _ in range(REELS)]

    def refill(self, _reel, count, _kind):
        return [cell(self.next()) for _ in range(count)][::-1]


def note(spin):
    seen["steps"] += spin.steps
    seen["stirred"] += bool(spin.stirred)
    seen["two gaps"] += len(spin.stirred) == 2
    seen["filled"] += bool(spin.filled)
    seen["both filled"] += len(spin.filled) == 2
    seen["jars hit"] += spin.jars - spin.empty
    seen["jars empty"] += spin.empty
    seen["4 jars"] += spin.jars == 4
    for first, last, _values, _product, tenths in spin.segments:
        seen[f"run {last - first + 1}" if tenths else "dry segment"] += 1


def hold_still(tape, setup):
    mask, ledger = tape.next() - 1000, [0]
    opened = [bool(mask >> r & 1) for r in range(REELS)]
    assert sum(opened) == setup["open"]

    def settle(tenths):
        ledger[0] += tenths
        return ledger[0] >= g.CAP10

    g.play_hold_still(setup["spins"], opened, tape.board, tape.refill, g.mute, lambda *_: 1 << 60, settle, note)
    seen["hold still"] += 1
    return min(g.CAP10, ledger[0])


def this_big(tape, setup, before):
    pays = []
    for room in (1 << 60, g.CAP10 - before):  # without the early stop (the tape's length), then as in the books
        copy_ = Tape(tape.tokens)
        copy_.at, ledger = tape.at, [0]

        def settle(tenths):
            ledger[0] += tenths
            return room < 1 << 60 and ledger[0] >= room

        def begin(*_):
            return room - ledger[0]

        g.play_this_big(setup["spins"], setup["start"], copy_.board, copy_.refill, g.mute, begin, settle, note if not pays else None)
        pays.append((min(g.CAP10, before + ledger[0]), copy_.at))
    assert pays[0][0] == pays[1][0], pays
    seen["this big"] += 1
    seen["this big stopped early"] += pays[1][1] < pays[0][1]
    tape.at = pays[0][1]
    return pays[0][0]


def check(params, mode, hands, seed):
    dump = WORK + f"/dump_{os.getpid()}.txt"
    design.play(params, mode, hands, seed=seed, dump=dump)
    a, b = params["fga_play"], params["fgb_play"]
    count = bad = 0
    with open(dump, encoding="utf-8") as handle:
        for line in handle:
            head, body = line.rstrip("\n").split("|")
            want, tape = [int(x) for x in head.split()], Tape([int(x) for x in body.split()])
            if mode in a:
                got = [hold_still(tape, a[mode])]
            elif mode in b:
                got = [this_big(tape, b[mode], 0)]
            else:
                grid = tape.board()
                scatters = sum(c == g.SCATTER for column in grid for c in column)
                spin = g.play_spin(grid, tape.refill)
                note(spin)
                total = min(g.CAP10, spin.win)
                if mode != "sixpack" and total < g.CAP10 and scatters >= 3:
                    total = this_big(tape, b["walk"], total) if scatters >= 4 else min(g.CAP10, total + hold_still(tape, a["show_natural"]))
                got = [total, spin.ways, spin.lake, scatters]
            if got != want[:len(got)] or tape.at != len(tape.tokens):
                bad += 1
                if bad < 4:
                    print("  DIFFERENT", mode, "hand", count, "got", got, "want", want, "cells", tape.at, len(tape.tokens), flush=True)
            seen["capped"] += got[0] == g.CAP10
            count += 1
    os.remove(dump)
    return count, bad


if __name__ == "__main__":
    SEED = int(sys.argv[1]) if len(sys.argv) > 1 else 4242
    TIMES = float(sys.argv[2]) if len(sys.argv) > 2 else 1
    P = json.load(open(PROTO + "/params.json", encoding="utf-8"))
    LOADED = copy.deepcopy(P)
    for name in ("base", "show_natural"):
        LOADED["tables"][name]["sets"] = [design.S("x", 1, [.55] * 6, two=.5, re=.08, gap=.2, mu=.12, mre=.08, big=.6)]
        LOADED["tables"][name]["mustard"] = [1] * 6 + [0] * 4
    LOADED["tables"]["base"]["scatter"] = [.4, .1, .1, .2, .1, .05, .05]
    LOADED["tables"]["walk"]["sets"] = [design.S("x", 1, [.5] * 6, two=.5, re=.05, gap=0, mu=.1, mre=.05)]
    total = wrong = 0
    for name, params, mode, hands in (
        ("final", P, "base", 100000), ("loaded", LOADED, "base", 20000), ("final", P, "sniff", 20000), ("final", P, "hungry", 20000),
        ("final", P, "sixpack", 15000), ("final", P, "show", 10000), ("final", P, "show_natural", 5000), ("final", P, "walk", 5000),
        ("final", P, "grandwalk", 5000),
    ):
        seen.clear()
        n, bad = check(params, mode, int(hands * TIMES), SEED)
        total, wrong = total + n, wrong + bad
        print(f"{name:<7}{mode:<13} {n:>7} hands, {bad} different   {dict(sorted(seen.items()))}", flush=True)
    print(f"TOTAL {total} hands, {wrong} different")
    sys.exit(bool(wrong))
