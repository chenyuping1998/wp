"""SDK bookkeeping around the pure rules: settle a spin, run a feature, end a round."""

import game_calculations as rules
from game_config import BIG, BOOST_BIG, BOOST_HOLD, HOLD, REELS, WINCAP, boosted, win_level
from game_dealer import Dealer, open_reels, scatter_cells
from src.executables.executables import Executables

CAP10 = WINCAP * 10


class GameExecutables(Executables):
    """Money and the two features. self.tally is our own ledger in tenths, uncapped."""

    def room(self) -> int:
        """Tenths left below the cap."""
        return CAP10 - self.tally

    def settle(self, win10: int) -> bool:
        """Book one settlement given in uncapped tenths; returns True once the round is capped.

        [wincap] -> [setWin] -> setTotalWin. Every amount is what the cap leaves of it, so the settlements of a round always
        add up to its total."""
        paid = min(win10, self.room())
        self.tally += win10
        self.win_manager.set_spin_win(win10 / 10)
        self.wincap_triggered = self.tally >= CAP10
        if self.wincap_triggered:
            self.emit("wincap", amount=CAP10 * 10)
        if paid:
            self.emit("setWin", amount=paid * 10, winLevel=win_level(paid / 10))
        self.emit("setTotalWin", amount=min(self.tally, CAP10) * 10)
        self.win_manager.update_gametype_wins(self.gametype)
        self.win_manager.reset_spin_win()
        return self.wincap_triggered

    def begin_free_spin(self, number: int, total: int) -> int:
        """updateFreeSpin {amount: this spin, from 1; total}. Returns the room below the cap."""
        self.fs, self.tot_fs = number, total
        self.emit("updateFreeSpin", amount=number, total=total)
        return self.room()

    def run_feature(self, feature: str, grid: list, source: str) -> None:
        """HOLD STILL ("hold") or THIS BIG ("big"), from its trigger to freeSpinEnd. grid: the settled triggering board."""
        before = self.tally
        setup = (HOLD if feature == "hold" else BIG).get(self.betmode, (HOLD if feature == "hold" else BIG)["natural"])
        table = setup["table"]
        if self.criteria == "wincap":
            table = boosted(table, BOOST_HOLD if feature == "hold" else BOOST_BIG)
        dealer = Dealer(table)
        self.record({"feature": feature, "source": source})
        self.reset_fs_spin()
        opened = open_reels(setup["open"]) if feature == "hold" else [True] * REELS
        self.emit("freeSpinTrigger", totalFs=setup["spins"], feature=feature, source=source,
                  positions=[rules.POS[reel][row] for reel, row in scatter_cells(grid)], lake=[int(o) for o in opened])
        play = (setup["spins"], opened) if feature == "hold" else (setup["spins"], setup["start"])
        how = (dealer.board, dealer.refill, self.emit, self.begin_free_spin, self.settle)
        (rules.play_hold_still if feature == "hold" else rules.play_this_big)(*play, *how)
        self.feature_win = min(self.tally, CAP10) - before
        self.emit("freeSpinEnd", amount=self.feature_win * 10, winLevel=win_level(self.feature_win / 10))
