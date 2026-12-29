"""State overrides for Here Be Snails."""

from game_executables import GameExecutables


class GameStateOverride(GameExecutables):
    """Round bookkeeping and the acceptance test of every criteria."""

    def reset_book(self):
        super().reset_book()
        self.tally = 0  # tenths, uncapped: our own ledger next to the SDK's win_manager
        self.feature_win = None  # tenths, capped; None when no feature was played

    def emit(self, event_type: str, **fields) -> None:
        """The sink game_calculations.py writes to: {"index", "type", **fields} appended to the book. Amounts are x100
        integers, row 0 is the top visible row (no padding). Custom events for the validator:
        beastSpawn,beastDamage,strikeOut,beastReward,bossPrize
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
        """Reject finished rounds that fail their criteria (the paid spin was already sorted by play_paid_spin)."""
        win = self.final_win
        if self.criteria == "wincap":
            ok = win == self.config.wincap
        elif self.criteria == "0":
            ok = win == 0
        else:
            ok = win > 0 and self.feature_win != 0  # a feature never ends on nothing
        self.repeat = not ok
        self.repeat_count += 1
