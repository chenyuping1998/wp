"""Round logic for Tunnel Teller.

Event ordering (new-games/tunnel-teller/SPEC.md §6, reference S§4):

    base:   reveal -> [coinReveal] -> [potMultiplier] -> [cloverKey]
            -> [winInfo -> setWin] -> setTotalWin
    BONUS:  freeSpinTrigger {totalFs 3, bonusType "BONUS"}
            per round: reveal (6x5) -> bonusRespins -> [bonusUnlock (+ bonusVault open)]*
                       -> [bonusDrop] -> [bonusCollect]* -> [bonusCollector land/collect]
                       -> [bonusVault collect] -> [bonusRespins 3] -> [wincap]
            winInfo (lower cells, vaults) -> setWin -> setTotalWin -> freeSpinEnd
    end:    finalWin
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
            self.play_round(self.get_current_distribution_conditions()["trigger"])
            self.check_repeat()
        self.imprint_wins()

    def play_round(self, trigger=None) -> None:
        """The base board, the BONUS it triggers (if any), the final win.
        `trigger` forces a BONUS trigger board ({"S3": w, "SPARK": w})."""
        while not self.play_base(trigger):
            self.reset_book()
        if self.trigger_cells and not self.wincap_triggered:
            self.run_freespin()
        self.evaluate_finalwin()

    def run_freespin(self):
        self.run_bonus()
