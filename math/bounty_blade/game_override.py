"""State overrides for Bounty Blade."""

from game_executables import GameExecutables


class GameStateOverride(GameExecutables):
    """Extend the universal state with the per-round feature bookkeeping."""

    # A list of forced boards ({"names", "fires", "duels"}) replaces the random
    # draws when set: design/regress_reference.py replays the reference rounds
    # through the very same round logic this way.
    script = None

    def reset_book(self):
        super().reset_book()
        self.plan = {"fires": [], "duels": []}
        self.super_feature = False
        self.duel_points = 0
        self.duels_done = 0
        self.first_board = True

    def assign_special_sym_function(self):
        """Special symbols act on the board, not through per-symbol constructors."""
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
