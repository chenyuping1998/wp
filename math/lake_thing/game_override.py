"""State overrides for lake_thing."""

import random

from game_executables import GameExecutables


class GameStateOverride(GameExecutables):
    """Round bookkeeping and the acceptance test of every criteria."""

    def reset_seed(self, sim: int = 0, seed_override=None) -> None:
        """One stream per mode and book: with the SDK's plain sim + 1, book n would open the same way in every mode."""
        super().reset_seed(sim, seed_override)
        random.seed(f"lake_thing/{getattr(self, 'betmode', None)}/{sim}")

    def reset_book(self):
        super().reset_book()
        self.tally = 0  # tenths, uncapped: our own ledger next to the SDK's win_manager
        self.feature_win = None  # tenths, capped; None when no feature was played
        self.broken_promise = False

    def emit(self, event_type: str, **fields) -> None:
        """The sink game_calculations.py writes to: {"index", "type", **fields} appended to the book. Amounts are x100
        integers, row 0 is the top visible row (no padding). Custom events for the validator:
        lakeStir,jamBurst,lakePay,backsGrow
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
        """Every criteria but the cap is dealt right the first time. A feature never ends on nothing (1 HOLD STILL in 8,500)."""
        short = self.final_win != self.config.wincap if self.criteria == "wincap" else self.feature_win == 0
        self.repeat = short or self.broken_promise
        self.repeat_count += 1
