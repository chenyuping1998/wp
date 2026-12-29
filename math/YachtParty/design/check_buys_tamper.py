"""Negative controls for check_books.py's 2026-12-06 buy assertions.

    /Applications/anaconda3/envs/math-sdk/bin/python games/YachtParty/design/check_buys_tamper.py [N]

Plays N rounds per control through GameState.run_spin with ONE buy guarantee switched off in memory
(game_config is not changed) and checks them as books of that buy mode. Each control must be
flagged; the clean controls (the buy as configured) must pass. Printed per control:
pass / fail counts and the first failure message.
"""
import collections
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
GAME = os.path.abspath(os.path.join(HERE, ".."))
ROOT = os.path.abspath(os.path.join(GAME, "..", ".."))
sys.path.insert(0, HERE)
sys.path.insert(0, GAME)
sys.path.insert(0, ROOT)
os.chdir(ROOT)

import check_books as CB  # noqa: E402
from game_config import BONUS, FG, GameConfig  # noqa: E402
from gamestate import GameState  # noqa: E402
from src.wins.win_manager import WinManager  # noqa: E402

CONTROLS = [
    # (label, mode, criteria, condition patch, should fail)
    ("buy_fg clean", "buy_fg", "freegame", {}, False),
    ("buy_fg natural balloons", "buy_fg", "freegame", {"fg": FG}, True),
    ("buy_fg MORE HOSTS allowed", "buy_fg", "freegame", {"fg": dict(FG, balloon_fixed=("freeSpinsPlus2",))}, True),
    ("buy_fg three S1", "buy_fg", "freegame", {"trigger_count": 3}, True),
    ("buy_fg_deluxe clean", "buy_fg_deluxe", "freegame", {}, False),
    ("buy_fg_deluxe natural balloons", "buy_fg_deluxe", "freegame", {"fg": FG}, True),
    ("buy_fg_deluxe four S1", "buy_fg_deluxe", "freegame", {"trigger_count": 4}, True),
    ("buy_bonus clean", "buy_bonus", "bonus", {}, False),
    ("buy_bonus natural drops", "buy_bonus", "bonus", {"bonus": BONUS}, True),
    ("buy_bonus four sure drops", "buy_bonus", "bonus", {"bonus": dict(BONUS, sure_drops=4)}, True),
]


def main():
    n = int(sys.argv[1]) if len(sys.argv) > 1 else 300
    bad_controls = 0
    for label, mode, criteria, patch, should_fail in CONTROLS:
        config = GameConfig()
        state = GameState(config)
        dist = next(d for bm in config.bet_modes if bm.get_name() == mode for d in bm.get_distributions()
                    if d._criteria == criteria)
        dist._conditions.update(patch)
        state.betmode, state.criteria = mode, criteria
        state.win_manager = WinManager(config.basegame_type, config.freegame_type, config.wincap)
        state.library, state.recorded_events, state._recorded_book_ids, state._payout_ints = {}, {}, {}, []
        fails, first = 0, None
        for sim in range(n):
            state.run_spin(sim)
            book = state.library[sim + 1]
            state.library = {}
            try:
                CB.check_book(book, collections.Counter(), mode)
            except (CB.Fail, KeyError, IndexError, TypeError) as error:
                fails += 1
                first = first or str(error)
        ok = (fails > 0) if should_fail else (fails == 0)
        bad_controls += not ok
        print(f"{'OK ' if ok else 'BAD'} {label:34s} {n - fails}/{n} pass, {fails} flagged"
              f"{'' if first is None else '  first: ' + first}", flush=True)
    print("all controls behave" if not bad_controls else f"{bad_controls} control(s) misbehave")
    sys.exit(1 if bad_controls else 0)


if __name__ == "__main__":
    main()
