"""The only random part: boards and refills, dealt cell by cell from the weight tables of game_config.py.

The draws come in the same order as in math-proto/dog.cpp, so design/same_stream.py can feed both the same random numbers and
compare cell by cell. `rnd` returns a float in [0, 1).
"""

import random
from bisect import bisect_right

from game_config import (
    BIG_STEPS, BIG_TOTAL, BREAD, JAM, MAX_JARS, REELS, ROWS, SCATTER, STICK, SYMBOL_STEPS, SYMBOL_TOTAL,
)


class Dealer:
    """One table. `board()` opens a spin, `refill()` fills the holes of that same spin."""

    def __init__(self, table, rnd=random.random):
        self.table, self.rnd = table, rnd
        self.deck, self.jars = table["decks"][0], 0

    def below(self, n):
        return int(self.rnd() * n)

    def bread(self):
        table, big = self.table, self.deck["big"]
        if big > 0 and self.rnd() < big:
            return BREAD + 1 + bisect_right(BIG_STEPS, self.rnd() * BIG_TOTAL)
        return BREAD + 1 + bisect_right(table["values"], self.rnd() * table["values_total"])

    def jam(self):
        self.jars += 1
        return JAM + 1 + bisect_right(self.table["jam"], self.rnd() * self.table["jam_total"])

    def draw_scatters(self, allowed=None):
        """How many SCATTERs; `allowed` conditions the draw on these counts."""
        odds = self.table["scatter"]
        if allowed is None:
            if odds[0] >= 1:
                return 0
            allowed = range(len(odds))
        x = self.rnd() * sum(odds[n] for n in allowed)
        for n in allowed:
            x -= odds[n]
            if x < 0:
                return n
        return max(n for n in allowed if odds[n])

    def board(self, scatters=None, decks=None):
        """grid[reel][row]. scatters: allowed counts. decks: names of the allowed decks (max one group per criteria)."""
        rnd, table = self.rnd, self.table
        if decks is None:
            self.deck = table["decks"][bisect_right(table["deck_steps"], rnd() * table["deck_total"]) if len(table["decks"]) > 1 else 0]
        else:
            allowed = [d for d in table["decks"] if d["name"] in decks]
            self.deck = random.choices(allowed, [d["w"] for d in allowed])[0]
        deck, force, self.jars = self.deck, table["force"], 0
        # --- which reels hold BREAD
        must = banned = ()
        if force == 2:
            must = range(REELS)
        elif force == 4:
            first = self.below(REELS - 2)
            must, banned = (first, first + 2), (first + 1,)
        open_ = [reel in must or rnd() < deck["open"][reel] for reel in range(REELS)]
        for reel in banned:
            open_[reel] = False
        count, scatter_reels = self.draw_scatters(scatters), set()
        while len(scatter_reels) < count:
            scatter_reels.add(self.below(REELS))
        if force == 3 and not any(open_):
            rnd()  # dog.cpp spends one draw here (a rule that is switched off)
            open_[self.below(REELS)] = True
        # --- the cells
        grid = []
        for reel in range(REELS):
            column, cell = [0] * ROWS, None
            for row in range(ROWS - 1, -1, -1):
                if cell is None or rnd() >= STICK:
                    cell = bisect_right(SYMBOL_STEPS, rnd() * SYMBOL_TOTAL)
                column[row] = cell
            taken = []
            if open_[reel]:
                taken.append(self.below(ROWS))
                column[taken[0]] = self.bread()
                if rnd() < deck["two"]:
                    row = self.below(ROWS)
                    while row in taken:
                        row = self.below(ROWS)
                    taken.append(row)
                    column[row] = self.bread()
            if reel in scatter_reels:
                row = self.below(ROWS)
                while row in taken:
                    row = self.below(ROWS)
                column[row] = SCATTER
            if deck["mu"] > 0:
                for row in range(ROWS):
                    if column[row] < SCATTER and self.jars < MAX_JARS and rnd() < deck["mu"]:
                        column[row] = self.jam()
            grid.append(column)
        return grid

    def refill(self, _reel, count, kind):
        """`count` new cells, top first (dealt from the bottom up). Never a SCATTER."""
        rnd, deck, out = self.rnd, self.deck, []
        bread = deck["gap"] if kind == "stir" else deck["re"]
        for _ in range(count):
            x = rnd()
            if x < bread:
                out.append(self.bread())
            elif x < bread + deck["mre"] and self.jars < MAX_JARS:
                out.append(self.jam())
            else:
                out.append(bisect_right(SYMBOL_STEPS, rnd() * SYMBOL_TOTAL))
        return out[::-1]


def scatter_cells(grid):
    return [(reel, row) for reel in range(REELS) for row in range(ROWS) if grid[reel][row] == SCATTER]


def anticipation(grid):
    """SDK meaning: 1, 2, 3... on every reel after the one that carries the 2nd SCATTER, else 0."""
    out, reels = [0] * REELS, [reel for reel, _ in scatter_cells(grid)]
    if len(reels) >= 2:
        for step, reel in enumerate(range(reels[1] + 1, REELS), start=1):
            out[reel] = step
    return out


def trigger_board(scatters, pays):
    """The board of a bought feature: exactly `scatters` SCATTERs, no BREAD, no JAM, nothing that pays."""
    while True:
        grid = []
        for _ in range(REELS):
            column, cell = [0] * ROWS, None
            for row in range(ROWS - 1, -1, -1):
                if cell is None or random.random() >= STICK:
                    cell = bisect_right(SYMBOL_STEPS, random.random() * SYMBOL_TOTAL)
                column[row] = cell
            grid.append(column)
        for reel in random.sample(range(REELS), scatters):
            grid[reel][random.randrange(ROWS)] = SCATTER
        if not pays(grid):
            return grid


def open_reels(count):
    """`count` different reels, all sets equally likely."""
    chosen = random.sample(range(REELS), count)
    return [reel in chosen for reel in range(REELS)]
