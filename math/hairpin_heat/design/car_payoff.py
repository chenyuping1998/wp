"""How a car board pays in the base game (raw, pre-weighting): share that pays, median, by cells covered.

    /Applications/anaconda3/envs/math-sdk/bin/python games/hairpin_heat/design/car_payoff.py [base_spins]
"""
import os
import random
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
GAME = os.path.abspath(os.path.join(HERE, ".."))
ROOT = os.path.abspath(os.path.join(GAME, "..", ".."))
sys.path.insert(0, GAME); sys.path.insert(0, ROOT); sys.path.insert(0, HERE)
os.chdir(ROOT)

from game_config import GameConfig  # noqa: E402
from gamestate import GameState  # noqa: E402
from measure_raw import setup  # noqa: E402


def main():
    n = int(sys.argv[1]) if len(sys.argv) > 1 else 150000
    random.seed(20261123)
    config = GameConfig(); state = GameState(config)
    setup(state, "base", "basegame")
    by = {}; plain = []; allcar = []; mult10 = 0; cars = 0
    for sim in range(n):
        state.sim = sim; state.reset_book(); state.play_round(None); state.temp_wins = []
        ev = state.book.events
        car = [e for e in ev if e["type"] == "carReel"]
        if not car:
            if not any(e["type"] == "duelReel" for e in ev):
                plain.append(state.final_win)
            continue
        cars += 1
        cells = sum(len(c["cells"]) for c in car) if len(car) == 1 else 0   # 0 == two cars
        by.setdefault(cells, []).append(state.final_win); allcar.append(state.final_win)
        mult10 += any(c["multiplier"] >= 10 for c in car)

    def line(label, wins):
        wins = sorted(wins); k = len(wins); paid = [w for w in wins if w > 0]
        med = paid[len(paid) // 2] if paid else 0
        print(f"{label:22s} n={k:6d}  pays {len(paid) / k:5.1%}  mean {sum(wins) / k:6.2f}x  median when it pays {med:5.1f}x  "
              f"p90 {wins[int(k * .9)]:6.1f}x  >=10x {sum(w >= 10 for w in wins) / k:5.1%}")
    print(f"base spins {n}: a car board 1 in {n / cars:.1f}; a x10+ car 1 in {n / max(mult10, 1):.0f}")
    line("any car board", allcar)
    for cells in sorted(by):
        line(f"one car, {cells} cells" if cells else "two cars", by[cells])
    line("no special symbol", plain)


if __name__ == "__main__":
    main()
