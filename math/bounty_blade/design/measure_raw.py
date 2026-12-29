"""Raw (pre-optimizer) numbers straight from the round logic, no books written.

    /Applications/anaconda3/envs/math-sdk/bin/python games/bounty_blade/design/measure_raw.py [base_spins] [feature_rounds]

Plays unconditioned rounds (no criteria rejection): natural base spins, and
each bought feature from its forced first board. Prints hit rate, how often
the VOLLEY / DUEL show, mean win and the tail, then checks that every mode's
`wincap` criteria converges. Light on memory: nothing is kept per round.
"""
import os
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
GAME = os.path.abspath(os.path.join(HERE, ".."))
ROOT = os.path.abspath(os.path.join(GAME, "..", ".."))
sys.path.insert(0, GAME)
sys.path.insert(0, ROOT)
os.chdir(ROOT)

import random  # noqa: E402

from game_config import GameConfig  # noqa: E402
from gamestate import GameState  # noqa: E402
from src.wins.win_manager import WinManager  # noqa: E402


def setup(state, mode, criteria):
    state.betmode = mode
    state.criteria = criteria
    state.win_manager = WinManager(state.config.basegame_type, state.config.freegame_type, state.config.wincap)
    state.library = {}
    state.recorded_events = {}
    state._recorded_book_ids = {}
    state._payout_ints = []
    state.num_sims = 1


def raw(state, mode, criteria, rounds, cost):
    setup(state, mode, criteria)
    layout = state.get_current_distribution_conditions()["force_layout"]
    wins, hits, fire, duel, duel_shown, spins, slash = [], 0, 0, 0, 0, 0, 0
    slash_hist = {}
    for sim in range(rounds):
        state.sim = sim
        state.reset_book()
        state.play_round(layout)
        state.temp_wins = []
        win = state.final_win
        wins.append(win)
        hits += win > 0
        types = [e["type"] for e in state.book.events]
        first = types.index("setTotalWin")
        fire += "fireReel" in types[:first]
        duel += "duelReel" in types[:first]
        duel_shown += any(e["type"] == "duelReel" and e["expanded"] for e in state.book.events[:first])
        spins += types.count("updateFreeSpin")
        slash += types.count("duelSpin"); slash_hist[types.count("duelSpin")] = slash_hist.get(types.count("duelSpin"), 0) + 1
    wins.sort()
    n = len(wins)
    mean = sum(wins) / n
    line = (f"{mode:12s} {criteria:14s} n={n:6d} mean {mean:9.2f}x  raw RTP {mean / cost:7.2%}  hit {hits / n:6.1%}  "
            f"p50 {wins[n // 2]:7.1f}  p99 {wins[int(n * 0.99)]:8.1f}  max {wins[-1]:8.1f}")
    if mode == "base":
        line += f"  | VOLLEY 1 in {n / max(fire, 1):.1f}, DUEL lands 1 in {n / max(duel, 1):.1f}, shown 1 in {n / max(duel_shown, 1):.1f}"
    if spins:
        line += f"  | spins/round {spins / n:.1f}, SLASH SPINs/round {slash / n:.2f}"
        line += "  " + str({k: round(v / n, 4) for k, v in sorted(slash_hist.items())})
    print(line, flush=True)


def wincap(state, mode, tries=3):
    setup(state, mode, "wincap")
    start = time.time()
    for sim in range(tries):
        state.run_spin(sim)
        assert state.final_win == state.config.wincap, state.final_win
        state.library = {}
    print(f"{mode:12s} wincap reached {tries}/{tries} in {time.time() - start:.1f}s "
          f"({state.repeat_count if hasattr(state, 'repeat_count') else '?'} repeats on the last)", flush=True)


def main():
    base_spins = int(sys.argv[1]) if len(sys.argv) > 1 else 50000
    feature_rounds = int(sys.argv[2]) if len(sys.argv) > 2 else 3000
    random.seed(20261113)
    config = GameConfig()
    state = GameState(config)
    raw(state, "base", "basegame", base_spins, 1.0)
    raw(state, "buy_fire", "basegame", feature_rounds * 5, 60.0)
    raw(state, "buy_vs", "basegame", feature_rounds * 5, 60.0)
    raw(state, "bonus", "freegame", feature_rounds, 100.0)
    raw(state, "super_bonus", "superfreegame", feature_rounds, 200.0)
    for mode in ("base", "buy_fire", "buy_vs", "bonus", "super_bonus"):
        wincap(state, mode)


if __name__ == "__main__":
    main()
