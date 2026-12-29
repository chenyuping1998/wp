"""Round flow of Here Be Snails (new-games/marginalia/EVENTS.md).

paid spin : beastSpawn(6) -> reveal -> SPIN -> [bossPrize]* -> [wincap] -> [setWin] -> setTotalWin
SPIN      : {winInfo -> [beastDamage] -> updateTumbleWin -> [strikeOut] -> tumbleBoard}* until nothing pays
            -> per defeated beast: [updateGlobalMult] -> beastReward -> [updateTumbleWin] -> beastSpawn(1)
            -> SPIN again when a reward changed the board
season    : freeSpinTrigger -> beastSpawn(6) -> updateGlobalMult -> {updateFreeSpin -> reveal -> SPIN
            -> [freeSpinRetrigger] -> [wincap] -> [setWin] -> setTotalWin}* -> [bossPrize]* -> [wincap] -> setTotalWin
            -> freeSpinEnd
gold      : freeSpinTrigger -> updateGlobalMult -> {updateFreeSpin -> [updateGlobalMult] -> reveal
            -> {winInfo -> updateTumbleWin -> tumbleBoard}* -> [wincap] -> [setWin] -> setTotalWin}* -> freeSpinEnd
every book: ... -> finalWin. A bought feature opens on freeSpinTrigger: there is no paid board.
"""

import game_calculations as rules
from game_config import BASE_REWARDS, BASE_TABLE, BUY, FULL_HP, NATURAL_FEATURE, SPIN
from game_override import GameStateOverride


class GameState(GameStateOverride):
    """Handle all game logic and event emission for one simulation."""

    def run_spin(self, sim, simulation_seed=None):
        """Play one round until it fits its criteria."""
        self.reset_seed(sim)
        self.repeat = True
        while self.repeat:
            self.reset_book()
            if self.betmode in BUY:
                setup = BUY[self.betmode]
                self.run_feature(setup, setup["feature"], "buy")
            elif not self.play_paid_spin():
                self.repeat = True
                self.repeat_count += 1
                continue
            self.evaluate_finalwin()
            assert round(self.final_win * 10) == min(self.tally, int(self.config.wincap) * 10), "ledger mismatch"
            self.check_repeat()
        self.imprint_wins()

    def play_paid_spin(self) -> bool:
        """base, salted, wounded: one natural spin, then the feature its SNAIL gave. False: outside the criteria."""
        setup, criteria = SPIN[self.betmode], self.criteria
        grid = rules.deal_board(BASE_TABLE)
        if bool(rules.clusters(grid)) == (criteria == "0"):  # a spin pays exactly when its first board does
            return False
        hp = list(setup["hp"])
        self.emit("beastSpawn", beasts=[rules.beast_json(s, hp[s]) for s in range(6)])
        self.emit("reveal", board=rules.board_json(grid), gameType=self.gametype, anticipation=rules.FLAT)
        spin = rules.play_spin(BASE_TABLE, grid, hp, 1, self.emit, self.room(), rewards=BASE_REWARDS,
                               season_share=setup["season_share"])
        if criteria == "wincap":
            if not spin.feature:
                return False
        elif criteria != cell_of(spin, hp):
            return False
        bosses = rules.boss_prizes(hp, self.emit)
        if not self.settle(spin.win + bosses) and spin.feature:
            self.run_feature(NATURAL_FEATURE[spin.feature], spin.feature, "snail")
        return True


def cell_of(spin, hp) -> str:
    """The criteria a paid spin belongs to (the partition in game_config._spin_mode)."""
    if spin.feature:
        return spin.feature
    if max(rules.boss_stage(FULL_HP[s] - hp[s]) for s in (4, 5)) >= 3:
        return "boss"
    if sum(spin.kills) >= 2:
        return "multi"
    return "basegame" if spin.win else "0"
