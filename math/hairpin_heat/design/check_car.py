"""Assert the car rules on rounds straight from the round logic (no books written).

    /Applications/anaconda3/envs/math-sdk/bin/python games/hairpin_heat/design/check_car.py [base_spins] [feature_rounds]

What the rules page will promise, checked event by event:
  1. a car covers its landing cell and every cell below it, nothing above, on its own reel only;
  2. at most one car per reel, at most two per board, never on a board with a VS, KILL or scatter;
  3. the bought board has two cars, each covering at least three cells;
  4. every line win == bet x paytable x (sum of the multipliers on the cells of its run, or 1),
     where a car's multiplier counts only on the cells it covered;
  5. super free game: the meter goes up by exactly the cells covered, every DUEL_STEP unlock one
     extra board (+3 spins), the n-th extra board shows n+1 KILL reels, four at most.
Also two scripted boards with hand-computed wins (a line that crosses a covered cell, one that passes above it).
"""
import os
import random
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
GAME = os.path.abspath(os.path.join(HERE, ".."))
ROOT = os.path.abspath(os.path.join(GAME, "..", ".."))
sys.path.insert(0, GAME)
sys.path.insert(0, ROOT)
sys.path.insert(0, HERE)
os.chdir(ROOT)

from game_config import GameConfig  # noqa: E402
from gamestate import GameState  # noqa: E402
from measure_raw import setup  # noqa: E402

ROWS = 5


def boards_of(events):
    """Split a round into boards: (reveal, [events until the next reveal])."""
    out = []
    for event in events:
        if event["type"] == "reveal":
            out.append([event])
        elif out:
            out[-1].append(event)
    return out


def check_round(config, events, mode, stats):
    pad = 1 if config.include_padding else 0
    first = True
    points = 0
    extra_done = 0
    expect_kills = None
    for board in boards_of(events):
        reveal = board[0]
        names = [[cell["name"] for cell in column[pad:pad + ROWS]] for column in reveal["board"]]
        flat = [n for column in names for n in column]
        cars = [e for e in board if e["type"] == "carReel"]
        car_cells_on_board = [(r, row) for r, column in enumerate(names) for row, n in enumerate(column) if n == "CAR"]
        assert len(cars) == len(car_cells_on_board) <= 2, (len(cars), car_cells_on_board)
        assert len({c["reel"] for c in cars}) == len(cars)
        if cars:
            assert not any(n in ("VS", "KILL", "S") for n in flat), "car shares a board with another special"
        mult = {}
        covered = 0
        for car in cars:
            row = car["row"] - pad
            assert (car["reel"], row) in car_cells_on_board
            want = [{"reel": car["reel"], "row": r + pad} for r in range(row, ROWS)]
            assert car["cells"] == want, (car["cells"], want)
            assert car["multiplier"] in config.multipliers
            if first and mode == "buy_car":
                assert len(car["cells"]) >= 3, car
            for cell in car["cells"]:
                mult[(cell["reel"], cell["row"])] = car["multiplier"]
            covered += len(car["cells"])
            stats["cars"] += 1
            stats["cells"][len(car["cells"])] = stats["cells"].get(len(car["cells"]), 0) + 1
        if first and mode == "buy_car":
            assert len(cars) == 2
        for duel in (e for e in board if e["type"] == "duelReel"):
            for r in range(ROWS):
                mult[(duel["reel"], r + pad)] = duel["multiplier"]
        if expect_kills is not None:
            assert flat.count("KILL") == expect_kills and not cars, (flat.count("KILL"), expect_kills)
            expect_kills = None
        for info in (e for e in board if e["type"] == "winInfo"):
            for win in info["wins"]:
                total = sum(mult.get((p["reel"], p["row"]), 0) for p in win["positions"]) or 1
                assert win["meta"]["multiplier"] == total, (win["meta"], total)
                assert sum(m["multiplier"] for m in win["meta"]["reelMultipliers"]) in (total, 0 if total == 1 else total)
                pay = config.paytable[(win["kind"], win["symbol"])]
                assert win["win"] == round(pay * total * 100), (win, pay, total)
                stats["lines"] += 1
                stats["lines_with_car"] += bool(cars) and total > 1
        progress = [e for e in board if e["type"] == "duelProgress"]
        if progress:
            assert len(progress) == 1 and progress[0]["added"] == covered > 0
            points += covered
            assert progress[0]["points"] == points
        spins = [e for e in board if e["type"] == "duelSpin"]
        unlocked = min(points // config.duel_step, config.max_duel_spins)
        if spins:
            extra_done += 1
            assert spins[0]["count"] == extra_done <= unlocked
            expect_kills = min(extra_done + 1, config.max_kills)
            assert spins[0]["kills"] == expect_kills
        first = False
    stats["extra"][extra_done] = stats["extra"].get(extra_done, 0) + 1


def scripted(state):
    """Reel 3 (index 2) car on row 2 (index 1) x10: rows 1-4 of reel 3 are WILD x10; row 0 is not."""
    filler = [["L1", "L2", "L3", "L4", "H5"], ["L2", "L3", "L4", "H5", "L1"], ["L3", "L4", "H5", "L1", "L2"],
              ["L4", "H5", "L1", "L2", "L3"], ["H5", "L1", "L2", "L3", "L4"]]
    names = [list(c) for c in filler]
    # line 0 of paylines.json decides which row each reel uses; find a straight row-2 line and a row-0 line
    lines = state.config.paylines
    mid = next(i for i, l in lines.items() if l == [2] * 5)
    top = next(i for i, l in lines.items() if l == [0] * 5)
    for reel in range(5):
        names[reel][2] = "H1"   # H1 across row 2
        names[reel][0] = "H2"   # H2 across row 0
    names[2][1] = "CAR"         # lands on row 1, covers rows 1..4 (takes the H1 on row 2, not the H2 on row 0)
    state.script = [{"names": names, "cars": [{"reel": 2, "row": 1, "multiplier": 10}], "duels": []}]
    state.sim = 0
    state.reset_book()
    state.play_round()
    state.script = None
    wins = {w["meta"]["lineIndex"]: w for e in state.book.events if e["type"] == "winInfo" for w in e["wins"]}
    assert wins[mid]["win"] == 10 * 10 * 100 and wins[mid]["meta"]["multiplier"] == 10, wins[mid]   # H1 x5 = 10, x10
    assert wins[top]["win"] == 6 * 100 and wins[top]["meta"]["multiplier"] == 1, wins[top]          # H2 x5 = 6, x1
    print("scripted: line through a covered cell x10, line above the landing cell x1  OK")


def main():
    base_spins = int(sys.argv[1]) if len(sys.argv) > 1 else 20000
    feature_rounds = int(sys.argv[2]) if len(sys.argv) > 2 else 400
    random.seed(20261123)
    config = GameConfig()
    state = GameState(config)
    setup(state, "base", "basegame")
    scripted(state)
    for mode, criteria, rounds in (("base", "basegame", base_spins), ("buy_car", "basegame", feature_rounds * 5),
                                   ("buy_vs", "basegame", feature_rounds), ("bonus", "freegame", feature_rounds),
                                   ("super_bonus", "superfreegame", feature_rounds)):
        setup(state, mode, criteria)
        layout = state.get_current_distribution_conditions()["force_layout"]
        stats = {"cars": 0, "cells": {}, "lines": 0, "lines_with_car": 0, "extra": {}}
        for sim in range(rounds):
            state.sim = sim
            state.reset_book()
            state.play_round(layout)
            state.temp_wins = []
            check_round(config, state.book.events, mode, stats)
        cells = {k: v for k, v in sorted(stats["cells"].items())}
        line = f"{mode:12s} rounds {rounds:6d}  cars {stats['cars']:5d}  cells covered {cells}  lines {stats['lines']}"
        if mode == "super_bonus":
            line += f"  extra boards per feature {dict(sorted(stats['extra'].items()))}"
        print(line + "  OK", flush=True)
    print("all car rules hold")


if __name__ == "__main__":
    main()
