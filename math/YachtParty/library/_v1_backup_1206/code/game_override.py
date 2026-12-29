"""State overrides for Yacht Party."""

from game_executables import GameExecutables


class GameStateOverride(GameExecutables):
    """Per-round bookkeeping and the distribution acceptance rules."""

    # A scripted round (see game_executables) replaces every random draw when set:
    # design/regress_reference.py replays the reference rounds through the very same
    # round logic this way.
    script = None
    scripted_spin = None

    def reset_book(self):
        super().reset_book()
        self.feature = None
        self.trigger_cells = None
        self.respins = 0
        self.base_x100 = 0
        self.total_x100 = 0
        self.fg_win_x100 = 0
        self.bonus_win_x100 = 0
        self.bonus_rounds = 0
        self.fg_spins_played = 0

    def assign_special_sym_function(self):
        """Scatters, W and F act through the round logic, not per-symbol constructors."""
        self.special_symbol_functions = {}

    def check_repeat(self) -> None:
        """Reject rounds that do not belong to their distribution:
        win_criteria   the payout must equal it (wincap 20,000x, "0" 0x)
        feature        "FREE" / "BONUS" must trigger that feature; None: nothing may trigger
        basegame       must pay something
        and in every criteria (buys included) a FREE GAME or a BONUS that settles at 0 is
        redrawn (coordinator 2026-12-04: a feature never pays 0)."""
        if self.repeat is False:
            conditions = self.get_current_distribution_conditions()
            win_criteria = self.get_current_betmode_distributions().get_win_criteria()
            if win_criteria is not None and self.final_win != win_criteria:
                self.repeat = True
            if self.feature != conditions["feature"]:
                self.repeat = True
            if self.criteria == "basegame" and self.final_win == 0:
                self.repeat = True
            if self.feature == "BONUS" and self.bonus_win_x100 == 0:
                self.repeat = True
            if self.feature == "FREE" and self.fg_win_x100 == 0:
                self.repeat = True
        self.repeat_count += 1
        self.check_current_repeat_count(warn_after_count=50000)
