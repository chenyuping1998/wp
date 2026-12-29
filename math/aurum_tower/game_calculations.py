"""Helper calculations for Wild Alchemy: block bookkeeping on the board."""

from src.executables.executables import Executables


class GameCalculations(Executables):
    """Board inspection helpers for blocks (bars) and conversions."""

    def person_units(self) -> list:
        """Every person block on the board, as one unit per block.

        A unit is {reel, row (top edge, may be negative), size, symbol, bar,
        index}: `bar`/`index` locate it inside `self.bars` so a successful
        conversion can rewrite the block's symbol there too.
        """
        units = []
        for bar_index, bar in enumerate(self.bars):
            size = bar["size"]
            for k, entry in enumerate(bar["symbols"]):
                if entry["name"] in self.config.persons:
                    units.append(
                        {
                            "reel": bar["reel"],
                            "row": k * size - bar["offset"],
                            "size": size,
                            "symbol": entry["name"],
                            "bar": bar_index,
                            "index": k,
                        }
                    )
        return units

    def wild_positions(self) -> list:
        """Every WILD cell on the board, reel-major, rows top to bottom."""
        out = []
        for reel, column in enumerate(self.board):
            for row, symbol in enumerate(column):
                if symbol.name == "W":
                    out.append({"reel": reel, "row": row})
        return out

    def print_blocks(self) -> None:
        """Terminal view of the board with block widths, for debugging."""
        rows = self.config.num_rows[0]
        for row in range(rows):
            print("".join(self.board[reel][row].name.ljust(4) for reel in range(self.config.num_reels)))
        print("bars:", [(b["reel"], b["size"], b["offset"]) for b in self.bars], "\n")
