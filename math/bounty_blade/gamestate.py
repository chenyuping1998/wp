"""Round logic for Bounty Blade.

Event ordering (new-games/bounty-blade/SPEC.md §6):

    every board:  reveal -> fireReel* -> duelReel* -> [winInfo -> setWin] -> setTotalWin
    base:         one board -> [freeSpinTrigger {bonusType}]
    free game:    updateFreeSpin -> board -> [freeSpinRetrigger]
    super:        updateFreeSpin -> board -> [duelProgress -> freeSpinRetrigger*
                  -> (duelSpin -> board)*]
    end:          [freeSpinEnd] -> finalWin
"""

from game_override import GameStateOverride


class GameState(GameStateOverride):
    """Handle all game logic and event emission for one simulation."""

    def run_spin(self, sim, simulation_seed=None):
        """Play one round, redrawing until it fits the distribution criteria."""
        self.reset_seed(sim)
        self.repeat = True
        while self.repeat:
            self.reset_book()
            self.play_round(self.get_current_distribution_conditions()["force_layout"])
            self.check_repeat()
        self.imprint_wins()

    def play_round(self, first_layout=None) -> None:
        """The base board, the feature it triggers (if any), the final win."""
        self.play_board("base", first_layout)
        if len(self.revealed_scatters) >= 3:
            self.run_freespin_from_base()
        self.evaluate_finalwin()

    def run_freespin(self):
        """Ten spins plus whatever the scatters or the meter add, or the cap."""
        self.reset_fs_spin()
        context = "super" if self.super_feature else "free"
        while self.fs < self.tot_fs and not self.wincap_triggered:
            self.update_freespin()
            self.play_board(context)
            if self.wincap_triggered:
                break
            if self.super_feature:
                self.super_game_progress()
            else:
                self.free_game_retrigger()
        self.end_freespin()
