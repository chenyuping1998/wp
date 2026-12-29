"""Our integer line evaluator against the SDK's own Lines.get_lines on random boards (names, kinds, amounts, positions)."""

import os
import random
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [os.path.join(HERE, ".."), os.path.join(HERE, "..", "..", "..")]
import game_calculations as rules  # noqa: E402
import game_config as g  # noqa: E402
from gamestate import GameState  # noqa: E402
from src.calculations.lines import Lines  # noqa: E402

config = g.GameConfig()
state = GameState(config)
random.seed(1)
paid = 0
N = 20000
for n in range(N):
    grid = [rules.deal_column() for _ in range(5)]
    for reel in range(5):  # far more wilds and scatters than the game deals
        for row in range(4):
            x = random.random()
            if x < 0.15:
                grid[reel][row] = g.W
            elif x < 0.19:
                grid[reel][row] = g.S
    total, wins = rules.line_wins(grid)
    board = [[state.create_symbol(g.NAMES[c]) for c in column] for column in grid]
    sdk = Lines.get_lines(board, config)
    ours = [(g.NAMES[s], k, p, i) for i, s, k, p in wins]
    # a line that ends in a scatter right after wilds has no paying symbol in either
    theirs = [(w["symbol"], w["kind"], round(w["win"] * 10), w["meta"]["lineIndex"]) for w in sdk["wins"]]
    assert ours == theirs and total == round(sdk["totalWin"] * 10), (grid, ours, theirs)
    paid += bool(wins)
print(f"PASS {N} boards identical ({paid} paid)")
