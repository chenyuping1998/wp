"""SDK bookkeeping around the pure rules: settle a spin, run a feature, end a round."""

import game_calculations as rules
from game_config import BOOST_A, BOOST_B, FEATURE_A, FEATURE_B, RESERVE_SPINS, WINCAP
from src.events.events import set_total_event, set_win_event, wincap_event
from src.executables.executables import Executables

CAP10 = WINCAP * 10


class GameExecutables(Executables):
    """Wins, triggers and the two features."""

    def settle(self, win10: int) -> bool:
        """Book one settlement (a spin, or the whole sale) given in uncapped tenths. Returns True once capped.

        Events: bidRead (already emitted, uncapped) -> wincap instead of setWin when the round reaches 25,000x,
        else setWin when something was won -> setTotalWin."""
        self.tally += win10
        self.win_manager.set_spin_win(win10 / 10)
        if self.tally >= CAP10:
            self.wincap_triggered = True
            wincap_event(self)
        elif win10:
            set_win_event(self)
        set_total_event(self)
        self.win_manager.update_gametype_wins(self.gametype)
        return self.wincap_triggered

    def begin_free_spin(self, total: int) -> None:
        """updateFreeSpin {amount: spins already played, total}."""
        self.tot_fs = total
        self.update_freespin()

    def run_feature(self, feature: str, scatters: list, boost: bool = False) -> None:
        """RISING RESERVE ("A") or WHITE GLOVE SALE ("B"), from its trigger to freeSpinEnd."""
        setup = (FEATURE_A if feature == "A" else FEATURE_B).get(self.betmode)
        if setup is None:
            setup = (FEATURE_A if feature == "A" else FEATURE_B)["natural"]
        table, start = setup["table"], setup["start"]
        self.record({"feature": feature})
        self.reset_fs_spin()
        self.feature_played = feature
        self.emit(
            "freeSpinTrigger",
            totalFs=RESERVE_SPINS if feature == "A" else 0,
            positions=rules.positions(scatters),
            feature="reserve" if feature == "A" else "glove",
            reserveStart=start,
        )
        if feature == "A":
            if boost:
                table = {**BOOST_A, "force": table["force"]}
            rules.play_reserve(table, start, self.emit, self.begin_free_spin, self.settle)
        else:
            result = rules.play_sale(BOOST_B if boost else table, start, self.emit, self.gametype)
            self.settle(result["win"])
        self.end_freespin()
