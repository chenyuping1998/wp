"""State overrides for Tunnel Teller."""

from game_executables import GameExecutables


class GameStateOverride(GameExecutables):
    """Per-round bookkeeping and the distribution acceptance rules."""

    # A forced round ({"base": {...}, "bonus": [...] or None}) replaces every
    # random draw when set: design/regress_reference.py replays the reference
    # rounds through the very same round logic this way.
    script = None

    def reset_book(self):
        super().reset_book()
        self.names = [[None] * self.config.num_rows[r] for r in range(self.config.num_reels)]
        self.flips = {}
        self.pots = {}
        self.spark_cell = None
        self.sparked = False
        self.trigger_cells = None
        self.base_x100 = 0
        self.total_x100 = 0
        self.bonus_win_x100 = 0
        self.bonus_rounds = 0
        self.unlocked, self.grid, self.vaults, self.teller = set(), {}, {}, None

    def assign_special_sym_function(self):
        """Coins, sacks and scatters act on the board, not through per-symbol constructors."""
        self.special_symbol_functions = {}

    def check_repeat(self) -> None:
        """Reject rounds that do not belong to their distribution:
        wincap     must end exactly on the cap
        freegame   must trigger the BONUS
        0          must not trigger and must pay 0
        basegame   must not trigger and must pay something
        and in every criteria a BONUS that settles at 0 is redrawn [OURS-9]."""
        if self.repeat is False:
            conditions = self.get_current_distribution_conditions()
            win_criteria = self.get_current_betmode_distributions().get_win_criteria()
            if win_criteria is not None and self.final_win != win_criteria:
                self.repeat = True
            if conditions["force_freegame"] and not self.triggered_freegame:
                self.repeat = True
            if not conditions["force_freegame"] and self.triggered_freegame:
                self.repeat = True
            if self.criteria == "basegame" and self.final_win == 0:
                self.repeat = True
            if self.triggered_freegame and self.bonus_win_x100 == 0:
                self.repeat = True
        self.repeat_count += 1
        self.check_current_repeat_count(warn_after_count=20000)
