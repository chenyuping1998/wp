"""State overrides for Sold to the Swan."""

from game_executables import GameExecutables


class GameStateOverride(GameExecutables):
    """Round bookkeeping and the acceptance test of every criteria."""

    def reset_book(self):
        super().reset_book()
        self.tally = 0  # tenths, uncapped: our own ledger next to the SDK's win_manager
        self.feature_played = None
        self.base_result = None

    def emit(self, event_type: str, **fields) -> None:
        """The sink game_calculations.py writes to: {"index", "type", **fields} appended to the book. Fields are fresh
        objects, so nothing is copied. Amounts are x100 integers, row 0 is the top visible row (no padding).
        Custom events for the validator: paddleRaise,rowPush,swanCall,bidRead,reserveCount,reserveUp,saleStart,saleCount
        """
        events = self.book.events
        events.append({"index": len(events), "type": event_type, **fields})

    def assign_special_sym_function(self):
        """Cells are integers; no per-symbol constructors."""
        self.special_symbol_functions = {}

    def run_freespin(self):
        """Unused: run_feature plays both features."""
        raise NotImplementedError

    def check_repeat(self) -> None:
        """Reject rounds outside their criteria's cell of the partition (game_config._spin_mode)."""
        criteria, win = self.criteria, self.final_win
        if criteria == "wincap":
            ok = win == self.config.wincap
        elif criteria in ("fgA", "fgB", "feature"):
            ok = win > 0  # a feature never ends on nothing
        elif criteria == "0":
            ok = win == 0
        else:
            length = self.base_result["length"]
            ok = win > 0 and {"line": length <= 1, "bid2": length == 2, "bid3": length >= 3}[criteria]
        self.repeat = not ok
        self.repeat_count += 1
