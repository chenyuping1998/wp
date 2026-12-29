"""Round flow of lake_thing (new-games/lake-thing/math-proto/EVENTS.md).

SPIN      : reveal -> {winInfo -> updateTumbleWin -> tumbleBoard}* -> [lakeStir -> {winInfo -> updateTumbleWin -> tumbleBoard}*]
            -> [jamBurst] -> [lakePay -> updateTumbleWin]
paid spin : SPIN -> [wincap] -> [setWin] -> setTotalWin
hold      : freeSpinTrigger -> {updateFreeSpin -> SPIN -> [wincap] -> [setWin] -> setTotalWin}* -> freeSpinEnd
big       : freeSpinTrigger -> {updateFreeSpin -> SPIN without lakeStir and lakePay -> backsGrow -> [setWin] -> setTotalWin}*
            -> lakePay -> [wincap] -> setWin -> setTotalWin -> freeSpinEnd
bought    : reveal (3 or 4 SCATTERs, nothing pays) -> setTotalWin 0 -> the feature
every book: ... -> finalWin
"""

import random

import game_calculations as rules
from game_config import CAP_FROM, FEATURE_OF, SPIN, TRIGGER
from game_dealer import Dealer, anticipation, trigger_board
from game_override import GameStateOverride

QUIET = (0, 1, 2)  # SCATTER counts that trigger nothing
COUNTS = {"hold": (3,), "big": (4, 5, 6)}
DECKS = {"cold": ("cold",), "warm": ("warm",), "gap": ("gap13", "gap24", "gap35", "gap46"), "long": ("long",)}


class GameState(GameStateOverride):
    """Handle all game logic and event emission for one simulation."""

    def run_spin(self, sim, simulation_seed=None):
        """Play one round until it fits its criteria."""
        self.reset_seed(sim)
        cell = self.criteria
        if cell == "wincap" and self.betmode in CAP_FROM:  # where this 25,000x round comes from; chosen once, not per attempt
            sources, odds = zip(*CAP_FROM[self.betmode])
            cell = random.choices(sources, odds)[0]
        self.repeat = True
        while self.repeat:
            self.reset_book()
            if self.betmode in FEATURE_OF:
                self.play_bought_feature(FEATURE_OF[self.betmode])
            else:
                self.play_paid_spin(cell)
            self.evaluate_finalwin()
            assert round(self.final_win * 10) == min(self.tally, int(self.config.wincap) * 10), "ledger mismatch"
            self.check_repeat()
        self.imprint_wins()

    def play_paid_spin(self, cell):
        """base, tipoff, twologs, endtoend: one spin, then the feature its opening board triggers. cell: the criteria."""
        dealer = Dealer(SPIN[self.betmode])
        grid = dealer.board(None if self.betmode == "endtoend" else COUNTS.get(cell, QUIET), DECKS.get(cell))
        tease = anticipation(grid)
        spin = rules.play_spin(grid, dealer.refill, self.emit, self.gametype, room=self.room(), anticipation=tease)
        # TWO LOGS promises that the lake stirs. In 1 of 905 deals a chain fills the gap first: not dealt.
        self.broken_promise = self.betmode == "twologs" and not spin.stirred
        if not self.settle(spin.win) and cell in COUNTS:
            self.run_feature(cell, spin.grid, "scatter")

    def play_bought_feature(self, feature):
        """holdstill, thisbig, evenbigger: a board that shows the SCATTERs and pays nothing, then the feature."""
        grid = trigger_board(TRIGGER[feature], rules.ways)
        rules.play_spin(grid, None, self.emit, self.gametype)
        self.settle(0)
        self.run_feature(feature, grid, "buy")
