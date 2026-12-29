"""Dragon Tide executables: end-of-chain pearl settlement, S pay, free-spin bookkeeping."""

from game_calculations import GameCalculations
from game_events import board_mult_info_event
from src.calculations.scatter import Scatter
from src.calculations.statistics import get_random_outcome
from src.events.events import (
    set_win_event,
    set_total_event,
    update_tumble_win_event,
    update_freespin_event,
    update_global_mult_event,
)


class GameExecutables(GameCalculations):

    def get_scatterpays_update_wins(self):
        self.win_data = Scatter.get_scatterpay_wins(self.config, self.board, global_multiplier=1)
        Scatter.record_scatter_wins(self)
        self.win_manager.tumble_win = self.win_data["totalWin"]
        self.win_manager.update_spinwin(self.win_data["totalWin"])

    def end_of_chain(self):
        """Pearls, S pay, then setWin / setTotalWin (reference order)."""
        tumble_win = self.win_manager.spin_win
        is_free = self.gametype == self.config.freegame_type
        pearls = self.board_pearls()
        if pearls and tumble_win == 0:
            self.redraw_wasted_pearls()
            pearls = self.board_pearls()

        if pearls and tumble_win > 0 and not self.wincap_triggered:
            eye_sum = sum(p["value"] for p in pearls)
            if is_free:
                self.global_multiplier += eye_sum
                board_mult = self.global_multiplier
            else:
                board_mult = eye_sum
            total = tumble_win * board_mult
            self.win_manager.set_spin_win(total)
            self.record({"kind": len(pearls), "symbol": "pearl", "gametype": self.gametype})
            board_mult_info_event(self, pearls, eye_sum, board_mult, tumble_win, total)
            if is_free:
                update_global_mult_event(self)
            update_tumble_win_event(self)
            self.evaluate_wincap()

        count = self.count_special_symbols("scatter")
        s_pay = self.scatter_pay(count)
        if s_pay > 0 and not self.wincap_triggered:
            self.win_manager.update_spinwin(s_pay)
            self.book.add_event(
                {
                    "index": len(self.book.events),
                    "type": "winInfo",
                    "totalWin": int(round(s_pay * 100)),
                    "wins": [
                        {
                            "symbol": "S",
                            "kind": int(count),
                            "win": int(round(s_pay * 100)),
                            "positions": self.scatter_positions_padded(),
                            "meta": {"globalMult": 1, "clusterMult": 1, "winWithoutMult": int(round(s_pay * 100)),
                                     "overlay": self.scatter_positions_padded()[0] if count else {}},
                        }
                    ],
                }
            )
            update_tumble_win_event(self)
            self.evaluate_wincap()

        if self.win_manager.running_bet_win >= self.config.wincap:
            over = self.win_manager.running_bet_win - self.config.wincap
            self.win_manager.set_spin_win(self.win_manager.spin_win - over)

        if self.win_manager.spin_win > 0:
            set_win_event(self)
        set_total_event(self)

    def redraw_wasted_pearls(self) -> None:
        """Pearls on a spin with no tumble win multiply nothing (and in the free game do not join
        TOTAL), so their values are presentation only: redraw them from config.dead_pearls, on the
        board and in this spin's reveal event (the only event that shows them: no win, no refill).
        Hidden padding rows keep their values."""
        reveal = next(e for e in reversed(self.book.events) if e["type"] == "reveal")
        dist = self.config.dead_pearls_by_mode.get(self.betmode, self.config.dead_pearls)[self.gametype]
        for reel, column in enumerate(self.board):
            for row, sym in enumerate(column):
                if not sym.check_attribute("multiplier"):
                    continue
                value = int(get_random_outcome(dist))
                sym.assign_attribute({"multiplier": value})
                cell = reveal["board"][reel][row + 1]
                assert cell["name"] == "M", (reel, row, cell)
                cell["multiplier"] = value

    def update_freespin(self) -> None:
        self.fs += 1
        update_freespin_event(self)
        self.win_manager.reset_spin_win()
        self.win_data = {}
