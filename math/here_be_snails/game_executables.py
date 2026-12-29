"""SDK bookkeeping around the pure rules: settle a spin, run a feature, end a round."""

import game_calculations as rules
from game_config import (
    BOOSTED, BOOST_GOLD, BOOST_SEASON, BOOST_SEASON_REWARDS, GOLD_TABLE, MAX_SPINS, SEASON_REWARDS, SEASON_TABLE, WINCAP,
    win_level,
)
from src.executables.executables import Executables

CAP10 = WINCAP * 10


class GameExecutables(Executables):
    """Money and the two features. self.tally is our own ledger in tenths, uncapped."""

    def room(self) -> int:
        """Tenths left below the cap."""
        return CAP10 - self.tally

    def settle(self, win10: int, retrigger=None, own_win: bool = True) -> bool:
        """Book one settlement given in uncapped tenths; returns True once the round is capped.

        [freeSpinRetrigger] -> [wincap] -> [setWin] -> setTotalWin. Every amount is what the cap leaves of it, so the
        spins of a round always add up to its total. own_win=False: the bosses at the end of a season (no setWin)."""
        paid = min(win10, self.room())
        self.tally += win10
        self.win_manager.set_spin_win(win10 / 10)
        self.wincap_triggered = self.tally >= CAP10
        if retrigger and not self.wincap_triggered:
            self.emit("freeSpinRetrigger", totalFs=retrigger[0], added=retrigger[1])
        if self.wincap_triggered:
            self.emit("wincap", amount=CAP10 * 10)
        if paid and own_win:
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

    def close_season(self, boss10: int) -> None:
        """The bosses are paid once, at the very end of the season."""
        if boss10:
            self.settle(boss10, own_win=False)

    def run_feature(self, setup: dict, feature: str, source: str) -> None:
        """HEAD COUNT ("season") or GILT TRIP ("gold"), from its trigger to freeSpinEnd."""
        before = min(self.tally, CAP10)
        boost = self.criteria == "wincap" and self.betmode in BOOSTED
        self.record({"feature": feature, "source": source})
        self.reset_fs_spin()
        self.emit("freeSpinTrigger", totalFs=setup["spins"], feature=feature, startMult=setup["mult"],
                  perKill=setup["per_kill"], source=source, positions=[])
        if feature == "season":
            table, rewards = (BOOST_SEASON, BOOST_SEASON_REWARDS) if boost else (SEASON_TABLE, SEASON_REWARDS)
            rules.play_season(setup, table, rewards, MAX_SPINS, self.emit, self.begin_free_spin, self.settle,
                              self.close_season)
        else:
            table = BOOST_GOLD if boost else GOLD_TABLE
            rules.play_gold(setup, table, self.emit, self.begin_free_spin, self.settle)
        self.feature_win = min(self.tally, CAP10) - before
        self.emit("freeSpinEnd", amount=self.feature_win * 10, winLevel=win_level(self.feature_win / 10))
