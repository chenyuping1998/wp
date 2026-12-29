"""Round flow of Sold to the Swan.

paid spin : reveal -> [paddleRaise] -> {winInfo -> updateTumbleWin -> rowPush -> [paddleRaise]}*
            -> [swanCall] -> [bidRead] -> [setWin | wincap] -> setTotalWin
reserve   : freeSpinTrigger -> {updateFreeSpin -> reveal -> the same spin, with reserveCount after each paddleRaise
            -> [freeSpinRetrigger] -> [reserveUp]*}* -> freeSpinEnd
glove     : freeSpinTrigger -> saleStart -> reveal -> {[paddleRaise] -> [winInfo -> updateTumbleWin -> saleCount]
            -> rowPush}* -> bidRead -> [setWin | wincap] -> setTotalWin -> freeSpinEnd
every book: ... -> finalWin

A bought feature opens on a paid spin that shows its scatters (3 or 4), no paddle and no win.
"""

import random

import game_calculations as rules
from game_config import SPIN
from game_override import GameStateOverride

FEATURE_SCATTERS = {"fgA": (3,), "fgB": (4, 5)}
NO_FEATURE = (0, 1, 2)


class GameState(GameStateOverride):
    """Handle all game logic and event emission for one simulation."""

    def run_spin(self, sim, simulation_seed=None):
        """Play one round until it fits its criteria."""
        self.reset_seed(sim)
        self.repeat = True
        while self.repeat:
            self.reset_book()
            if self.betmode in SPIN:
                self.play_paid_spin()
            else:
                self.play_bought_feature()
            self.evaluate_finalwin()
            assert round(self.final_win * 10) == min(self.tally, int(self.config.wincap) * 10), "ledger mismatch"
            self.check_repeat()
        self.imprint_wins()

    def play_paid_spin(self):
        """base, warm, packed: one natural spin, then the feature its opening board triggers."""
        table, capped = SPIN[self.betmode], self.criteria == "wincap"
        feature = random.choice("AB") if capped else None
        wanted = {"A": (3,), "B": (4, 5)}[feature] if capped else FEATURE_SCATTERS.get(self.criteria, NO_FEATURE)
        grid, scatters = rules.draw_board(table, wanted)
        self.emit("reveal", **rules.reveal_fields(grid, self.gametype, rules.anticipation(scatters)))
        self.base_result = rules.play_spin(table, 1, grid, self.emit)
        self.settle(self.base_result["win"])
        if len(scatters) >= 3 and not self.wincap_triggered:
            self.run_feature("A" if len(scatters) == 3 else "B", scatters, boost=capped)

    def play_bought_feature(self):
        """reserve, grandreserve: feature A. glove, grandglove: feature B."""
        feature = self.get_current_distribution_conditions()["feature"]
        grid, scatters = rules.draw_trigger_board(3 if feature == "A" else 4)
        self.emit("reveal", **rules.reveal_fields(grid, self.gametype, rules.anticipation(scatters)))
        self.settle(0)
        self.run_feature(feature, scatters, boost=self.criteria == "wincap")
