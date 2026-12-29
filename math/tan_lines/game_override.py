"""State overrides for Tan Lines (Aurum Tower machine)."""

from game_executables import GameExecutables


class GameStateOverride(GameExecutables):
    """Extend the universal state with block and ladder bookkeeping."""

    def reset_book(self):
        super().reset_book()
        self.bars = []
        self.wild_from = {}
        self.points = 0
        self.ladder_step = 0

    def assign_special_sym_function(self):
        """Conversion is a board operation, not a per-symbol constructor."""
        self.special_symbol_functions = {}

    def check_repeat(self) -> None:
        """Reject simulations that failed their distribution criteria."""
        if self.repeat is False:
            win_criteria = self.get_current_betmode_distributions().get_win_criteria()
            if win_criteria is not None and self.final_win != win_criteria:
                self.repeat = True

            if self.get_current_distribution_conditions()["force_freegame"] and not self.triggered_freegame:
                self.repeat = True

            if self.win_manager.running_bet_win == 0.0 and self.criteria != "0":
                self.repeat = True
