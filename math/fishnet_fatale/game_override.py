from game_executables import GameExecutables
from src.events.events import update_global_mult_event, fs_trigger_event
from src.calculations.statistics import get_random_outcome


class GameStateOverride(GameExecutables):

    def reset_book(self):
        super().reset_book()
        self.tumble_win = 0
        self.global_multiplier = 0

    def reset_fs_spin(self):
        super().reset_fs_spin()
        # TOTAL starts at 0 and only pearls add to it (reference game; not the SDK's 1)
        self.global_multiplier = 0
        update_global_mult_event(self)

    def update_freespin_amount(self, scatter_key: str = "scatter") -> None:
        """Buy tiers of different length (MATINEE 10, MIDNIGHT GALA 20): the base-game trigger of those
        modes awards the mode's count whatever the scatter count; every other trigger is the SDK's."""
        n = self.config.fs_spins_by_mode.get(self.betmode)
        if n and self.gametype == self.config.basegame_type:
            self.tot_fs = n
            fs_trigger_event(self, basegame_trigger=True, freegame_trigger=False)
            return
        super().update_freespin_amount(scatter_key)

    def assign_special_sym_function(self):
        self.special_symbol_functions = {"M": [self.assign_mult_property]}

    def assign_mult_property(self, symbol):
        value = get_random_outcome(self.get_current_distribution_conditions()["mult_values"][self.gametype])
        symbol.assign_attribute({"multiplier": value})

    def check_game_repeat(self):
        if self.repeat == False:
            win_criteria = self.get_current_betmode_distributions().get_win_criteria()
            if win_criteria is not None and self.final_win != win_criteria:
                self.repeat = True
