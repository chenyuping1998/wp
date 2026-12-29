"""Board helpers for Hairpin Heat."""

from src.executables.executables import Executables


class GameCalculations(Executables):
    """Inspection helpers: where the special symbols are, what a board teases."""

    def cells_named(self, *names) -> list:
        """Cells holding one of `names`, reel-major, rows top to bottom."""
        out = []
        for reel, column in enumerate(self.board):
            for row, symbol in enumerate(column):
                if symbol.name in names:
                    out.append({"reel": reel, "row": row})
        return out

    def scatter_cells(self) -> list:
        return self.cells_named(self.config.scatter_name)

    def board_anticipation(self, duel: bool) -> list:
        """Reels that spin on under a flame frame. Two scatters already down:
        every later reel, one at a time (1, 2, 3 ...). A extra board: all five
        framed from the start, released left to right (1-5)."""
        reels = self.config.num_reels
        if duel:
            return list(range(1, reels + 1))
        out, seen, step = [], 0, 0
        for reel in range(reels):
            if seen >= 2:
                step += 1
                out.append(step)
            else:
                out.append(0)
            seen += sum(1 for symbol in self.board[reel] if symbol.name == self.config.scatter_name)
        return out

    def print_plan(self) -> None:
        """Terminal view of the board and what its special symbols will do."""
        for row in range(self.config.num_rows[0]):
            print("".join(self.board[reel][row].name.ljust(5) for reel in range(self.config.num_reels)))
        print("plan:", self.plan, "\n")
