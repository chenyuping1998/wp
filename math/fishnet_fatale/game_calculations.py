"""Dragon Tide calculations."""

from src.executables.executables import Executables


class GameCalculations(Executables):

    def board_pearls(self) -> list:
        """Pearls on the board in reveal order: reel left->right, row top->bottom (padded row index)."""
        out = []
        for reel, column in enumerate(self.board):
            for row, sym in enumerate(column):
                if sym.check_attribute("multiplier"):
                    out.append({"reel": reel, "row": row + 1, "value": int(sym.get_attribute("multiplier"))})
        return out

    def scatter_pay(self, count: int) -> float:
        if count < min(self.config.scatter_pays):
            return 0.0
        return self.config.scatter_pays[min(count, max(self.config.scatter_pays))]

    def scatter_positions_padded(self) -> list:
        return [
            {"reel": reel, "row": row + 1}
            for reel, column in enumerate(self.board)
            for row, sym in enumerate(column)
            if sym.name in self.config.special_symbols["scatter"]
        ]
