"""Round logic for Tan Lines (Aurum Tower machine).

Event ordering per spin (the reveal is already post-conversion, so the client
plays the conversion from `wildTransfer` on a board it has not shown yet):

    base:  reveal -> [wildTransfer] -> [winInfo] -> [setWin] -> setTotalWin
           -> [freeSpinTrigger -> updateGlobalMult(1)]
    free:  updateFreeSpin -> reveal -> [wildTransfer] -> [rallyPoints]
           -> [updateGlobalMult -> freeSpinRetrigger]* -> [winInfo] -> [setWin]
           -> setTotalWin
    end:   freeSpinEnd -> finalWin
"""

from game_override import GameStateOverride
from game_events import reveal_event, wild_transfer_event
from src.calculations.lines import Lines
from src.events.events import (
    set_total_event,
    set_win_event,
    update_global_mult_event,
    win_info_event,
)


class GameState(GameStateOverride):
    """Handle all game logic and event emission for one simulation."""

    def run_spin(self, sim, simulation_seed=None):
        """Play one base-game round, including any free-spin feature."""
        self.reset_seed(sim)
        self.repeat = True
        while self.repeat:
            self.reset_book()

            self.draw_board(emit_event=False)
            transfer = self.wild_transfer()
            reveal_event(self)
            if transfer:
                wild_transfer_event(self, transfer)

            self.resolve_spin()
            self.win_manager.update_gametype_wins(self.gametype)

            if self.check_fs_condition() and self.check_freespin_entry():
                self.run_freespin_from_base()

            self.evaluate_finalwin()
            self.check_repeat()

        self.imprint_wins()

    def resolve_spin(self) -> None:
        """Evaluate line wins under the current ladder multiplier."""
        self.win_data = Lines.get_lines(
            self.board,
            self.config,
            multiplier_method="global",
            global_multiplier=self.global_multiplier,
        )
        # Force-file records: base-game line wins only. The free game pays on
        # up to 50 lines per spin for a dozen spins, and recording every one of
        # them (kind x symbol x ladder multiplier, with every book id) made each
        # worker's result tens of MB; the full run then deadlocked while the
        # parent waited to join workers blocked on sending it (2026-11-09).
        # Feature outcomes are still searchable through the scatter trigger
        # record (run_freespin_from_base) and the payout range.
        if self.gametype == self.config.basegame_type:
            Lines.record_lines_wins(self)
        self.win_manager.update_spinwin(self.win_data["totalWin"])
        if self.win_data["totalWin"] > 0:
            win_info_event(self, include_padding_index=False)

        if self.win_manager.spin_win > 0:
            self.evaluate_wincap()
            set_win_event(self)
        set_total_event(self)

    def run_freespin(self):
        """Six spins, growing with the ladder, until the spins run out or the cap."""
        self.reset_fs_spin()
        # SUPER FREE GAME opens with the first step already taken: 12 points
        # banked (the vial shows 0 of 12 again), x2 lit, 9 spins.
        step = self.feature_start_step()
        self.ladder_step = step
        self.points = self.config.points_per_step * step
        self.global_multiplier = self.config.ladder[min(step, len(self.config.ladder) - 1)]
        update_global_mult_event(self)

        while self.fs < self.tot_fs and not self.wincap_triggered:
            self.update_freespin()
            self.draw_board(emit_event=False)
            transfer = self.wild_transfer()
            reveal_event(self)
            if transfer:
                wild_transfer_event(self, transfer)
            self.collect_points()
            self.resolve_spin()
            self.win_manager.update_gametype_wins(self.gametype)

        self.end_freespin()
