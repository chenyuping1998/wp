"""Round logic for Yacht Party (event contract: new-games/yacht-party/EVENTS.md).

    base:   reveal -> [winInfo] -> (scatterRespin -> reveal -> [winInfo])* -> [cardHook]
            -> [setWin] -> setTotalWin
    FREE:   freeSpinTrigger "FREE" -> balloonPick -> [freeSpinRetrigger] -> [levelUp]
            per spin: updateFreeSpin -> reveal -> [reelIn | spotlight | fireworks] -> [wildCollect]
                      -> [winInfo] -> setTotalWin -> [wincap] -> [levelUp]
            setWin -> setTotalWin -> freeSpinEnd
    BONUS:  freeSpinTrigger "BONUS" (totalFs 4)
            per round: reveal (5x4) -> bonusRespins -> [seatDrop -> champagneTower] -> [boothCollect]*
                       -> [bonusRespins 4] -> [wincap]
            winInfo (booths) -> setWin -> setTotalWin -> freeSpinEnd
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
        """The base round, the feature it triggers (if any), the final win.
        `trigger` = "S1"/"S2" forces a first board with exactly three of that kind."""
        self.play_base(trigger)
        if self.feature is not None:
            self.run_freespin()
        self.evaluate_finalwin()

    def run_freespin(self):
        if self.feature == "FREE":
            self.run_fg()
        else:
            self.run_bonus()
