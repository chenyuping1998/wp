"""Natural free-game shape under trial weights, before any full run (Tan Lines, 12-16).

    /Applications/anaconda3/envs/math-sdk/bin/python games/tan_lines/design/fg_tail_experiment.py \
        [--n 3000] [--mode bonus] [--big 1.0] [--succ 1.0] [--start 0] [--seed 1]

Plays N 'freegame' books of a buy mode straight through the game's own round logic (no files written, one
thread) with the free-game block layouts' 3x3+ weights multiplied by --big and SUCCESS_FREE multiplied by --succ,
opening on ladder step --start. Prints the natural distribution the optimizer would start from: mean, SD, CV,
median, P(>=500/1000/2000/5000x), cap hits, spins and final ladder step. Weights only; the rules do not change.
"""
import argparse
import collections
import math
import os
import random
import statistics
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
GAME = os.path.abspath(os.path.join(HERE, ".."))
ROOT = os.path.abspath(os.path.join(GAME, "..", ".."))
sys.path.insert(0, GAME)
sys.path.insert(0, ROOT)
os.chdir(ROOT)

from game_config import GameConfig  # noqa: E402
from gamestate import GameState  # noqa: E402
from src.wins.win_manager import WinManager  # noqa: E402


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--n", type=int, default=3000)
    ap.add_argument("--mode", default="bonus")
    ap.add_argument("--big", type=float, default=1.0)
    ap.add_argument("--succ", type=float, default=1.0)
    ap.add_argument("--start", type=int, default=None)
    ap.add_argument("--criteria", default="freegame", help="which distribution of the mode to play (freegame, basegame, 0)")
    ap.add_argument("--seed", type=int, default=1)
    ap.add_argument("--dump", default=None, help="write the N payouts (x bet) here, one per line")
    a = ap.parse_args()

    config = GameConfig()
    free = config.freegame_type
    lay = dict(config.bar_layouts[free])
    for k in lay:
        if max(int(p) for p in k.split(",")) >= 3:
            lay[k] *= a.big
    config.bar_layouts[free] = lay
    bm = next(b for b in config.bet_modes if b.get_name() == a.mode)
    for d in bm.get_distributions():
        c = d._conditions if hasattr(d, "_conditions") else d.get_conditions()
        if d._criteria == a.criteria:
            c["transfer_success"][free] = {s: min(0.95, p * a.succ) for s, p in c["transfer_success"][free].items()}
            if a.start is not None:
                c["fs_start_step"] = a.start
    gs = GameState(config)
    gs.betmode = a.mode
    gs.win_manager = WinManager(config.basegame_type, config.freegame_type, bm.get_wincap())
    gs.library, gs.recorded_events, gs._recorded_book_ids, gs._payout_ints = {}, {}, {}, []
    cost = bm.get_cost()
    wins, spins, steps = [], [], collections.Counter()
    attempts = 0
    # game_override.check_repeat does not bump repeat_count: count the attempts here
    counter = {"n": 0}
    orig_check = gs.check_repeat

    def counting_check():
        counter["n"] += 1
        orig_check()

    gs.check_repeat = counting_check
    for sim in range(a.n):
        gs.criteria = a.criteria
        gs.run_spin(sim, a.seed * 1_000_003 + sim)
        wins.append(gs.final_win)
        spins.append(gs.tot_fs)
        steps[gs.ladder_step] += 1
        gs.library.clear()
        gs.recorded_events.clear()
        gs._recorded_book_ids.clear()
    attempts = counter["n"]
    if a.dump:
        with open(a.dump, "w") as fh:
            fh.write("\n".join(f"{w:.2f}" for w in wins) + "\n")
    m = statistics.mean(wins)
    sd = statistics.pstdev(wins)
    srt = sorted(wins)
    cap = bm.get_wincap()
    print(f"mode {a.mode} cost {cost:g} big x{a.big} succ x{a.succ} start {a.start} n {a.n}")
    print(f"  natural mean {m:.1f}x ({m / cost:.2f} of cost)  sd {sd:.1f}  CV {sd / max(m, 1e-9):.2f}  median {srt[len(srt) // 2]:.1f}")
    for t in (500, 1000, 2000, 5000, 10000):
        print(f"  P(>={t}) {sum(1 for w in wins if w >= t) / a.n:.4f}", end="")
    print(f"\n  cap hits {sum(1 for w in wins if w >= cap) / a.n:.4f}  mean spins {statistics.mean(spins):.1f}  max spins {max(spins)}")
    # game_override.check_repeat rejects zero-win sims outside criteria "0": accepted / attempts is the natural hit rate
    print(f"  attempts per accepted sim {attempts / a.n:.3f} (criteria basegame: natural hit rate {a.n / attempts:.3f}; natural return per spin {sum(wins) / attempts:.3f}x)")
    print("  final step " + " ".join(f"{k}:{v / a.n:.3f}" for k, v in sorted(steps.items())))


if __name__ == "__main__":
    main()
