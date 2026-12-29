"""Board helpers for Tunnel Teller: line evaluation, anticipation, cell lists.

The base board is kept as names (`self.names[reel][row]`), which is what every
event prints; the flipped state lives in `self.flips` ({(reel, row): {"type":
"wild"} or {"type": "multiplier", "multiplier": m}}) and `self.pots`
({(reel, row): multiplier}). Lines read the board after the flips (and after a
spark): a wild coin is `W`, a prize coin breaks a line like any non-paying cell.
All amounts are integers in bet x 100, exactly like the reference converter.
"""

from src.executables.executables import Executables

WILDS = ("W", "POT")


class GameCalculations(Executables):
    """Line wins and board inspection."""

    def resolved_board(self) -> list:
        """Names as the lines see them: W for a wild coin, M for a prize coin."""
        out = [list(column) for column in self.names]
        for (reel, row), flip in self.flips.items():
            out[reel][row] = "W" if flip["type"] == "wild" else "M"
        return out

    def line_wins(self) -> list:
        """50 lines, leftmost reel first, three or more; W and POT substitute for
        every paying symbol. The run's symbol is the first non-wild cell (all
        five wild: W, 15x). Sacks on the run multiply the line, several sacks
        multiply each other. Reference: rb_proto.line_wins + rb_stake.ng_wins."""
        board = self.resolved_board()
        pays = self.config.pay_x100
        wins = []
        for index, line in self.config.paylines.items():
            cells = [board[reel][line[reel]] for reel in range(self.config.num_reels)]
            symbol = next((s for s in cells if s not in WILDS), "W")
            if symbol not in pays:
                continue
            count = 0
            for s in cells:
                if s == symbol or s in WILDS:
                    count += 1
                else:
                    break
            if count < 3 or pays[symbol][count - 3] == 0:
                continue
            on_line = [
                {"reel": reel, "row": line[reel], "multiplier": self.pots[(reel, line[reel])]}
                for reel in range(count)
                if (reel, line[reel]) in self.pots
            ]
            multiplier = 1
            for pot in on_line:
                multiplier *= pot["multiplier"]
            base = pays[symbol][count - 3]
            wins.append({
                "symbol": symbol,
                "kind": count,
                "win": base * multiplier,
                "positions": [{"reel": reel, "row": line[reel]} for reel in range(count)],
                "meta": {"lineIndex": index, "multiplier": multiplier, "winWithoutMult": base, "globalMult": 1,
                         "lineMultiplier": multiplier, "potMultipliers": on_line},
            })
        return wins

    def coin_prize(self):
        """One winInfo entry for every prize coin together (bet x sum), or None."""
        coins = [(cell, flip["multiplier"]) for cell, flip in sorted(self.flips.items()) if flip["type"] == "multiplier"]
        if not coins:
            return None
        total = sum(m for _, m in coins)
        return {
            "symbol": "C",
            "kind": len(coins),
            "win": total * 100,
            "positions": [{"reel": r, "row": w} for (r, w), _ in coins],
            "meta": {"coinPrize": True, "multiplier": total, "winWithoutMult": 100, "globalMult": 1,
                     "coinMultipliers": [{"reel": r, "row": w, "multiplier": m} for (r, w), m in coins]},
        }

    def cells_named(self, name: str) -> list:
        """(reel, row) cells holding `name`, reel-major, rows top to bottom."""
        return [(reel, row) for reel, column in enumerate(self.names) for row, s in enumerate(column) if s == name]

    def board_anticipation(self) -> list:
        """Two scatters already down: every later reel spins on, numbered 1, 2 ..."""
        out, seen, step = [], 0, 0
        for reel in range(self.config.num_reels):
            if seen >= 2:
                step += 1
                out.append(step)
            else:
                out.append(0)
            seen += sum(1 for s in self.names[reel] if s == self.config.scatter_name)
        return out

    def win_level(self, x100: int) -> int:
        return self.config.get_win_level(x100 / 100)
