"""Board helpers for Yacht Party: line evaluation, anticipation, cell lists.

Boards are kept as names, `board[reel][row]` (row 0 = top). FREE GAME F
multipliers live beside the board in a {(reel, row): multiplier} dict. All
amounts are integers in bet x 100.
"""

from src.executables.executables import Executables


class GameCalculations(Executables):
    """Line wins and board inspection."""

    def line_wins(self, board: list) -> list:
        """10 lines from the leftmost reel. The line's symbol is its first non-W
        cell (five W pay nothing); W substitutes for every paying symbol. H1 pays
        from two of a kind, the rest from three."""
        pays = self.config.pay_x100
        wild = self.config.wild_name
        wins = []
        for index, line in self.config.paylines.items():
            cells = [board[reel][line[reel]] for reel in range(self.config.num_reels)]
            symbol = next((s for s in cells if s != wild), wild)
            if symbol not in pays:
                continue
            count = 0
            for s in cells:
                if s == symbol or s == wild:
                    count += 1
                else:
                    break
            if count < 2 or pays[symbol][count - 2] == 0:
                continue
            amount = pays[symbol][count - 2]
            wins.append({
                "symbol": symbol,
                "kind": count,
                "win": amount,
                "positions": [{"reel": reel, "row": line[reel]} for reel in range(count)],
                "meta": {"lineIndex": index, "multiplier": 1, "winWithoutMult": amount, "globalMult": 1,
                         "lineMultiplier": 1},
            })
        return wins

    @staticmethod
    def cells_of(board: list, names) -> list:
        """(reel, row) cells holding any of `names`, reel-major, rows top to bottom."""
        if isinstance(names, str):
            names = (names,)
        return [(reel, row) for reel, column in enumerate(board) for row, s in enumerate(column) if s in names]

    def scatter_counts(self, board: list) -> dict:
        return {kind: sum(column.count(kind) for column in board) for kind in self.config.scatters}

    def board_anticipation(self, board: list) -> list:
        """Once either kind shows two, every later reel spins on, numbered 1, 2 ..."""
        out, seen, step = [], {kind: 0 for kind in self.config.scatters}, 0
        for reel in range(self.config.num_reels):
            if max(seen.values()) >= 2:
                step += 1
                out.append(step)
            else:
                out.append(0)
            for kind in self.config.scatters:
                seen[kind] += board[reel].count(kind)
        return out

    def paired_kinds(self, board: list) -> list:
        """Kinds with exactly two on the board, neither on the bottom row."""
        bottom = self.config.num_rows[0] - 1
        out = []
        for kind in self.config.scatters:
            cells = self.cells_of(board, kind)
            if len(cells) == 2 and all(row != bottom for _, row in cells):
                out.append(kind)
        return out

    def needs_respin(self, board: list) -> list:
        """The paired kinds if this board respins, else []. No kind may be at 3 or more."""
        if max(self.scatter_counts(board).values()) >= 3:
            return []
        return self.paired_kinds(board)

    def level_of(self, wilds: int) -> int:
        levels = self.config.levels
        return levels[max(k for k in levels if k <= wilds)]

    def win_level(self, x100: int) -> int:
        return self.config.get_win_level(x100 / 100)
