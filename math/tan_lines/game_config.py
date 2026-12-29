"""Tan Lines (Aurum Tower machine) - game configuration.

6x6 lines game, 50 fixed paylines, left to right from reel 1, three or more of a
kind, highest win per line. Symbols come in 1x1 to 6x6 blocks: a group of
adjacent reels spins as ONE wide reel of s x s symbols ("bars"). The strips only
deal 1x1 and 2x2 blocks; 3x3 and larger are what the client shows as a merge of
adjacent reels during the spin, so the math only decides the final block layout
of every board (see `bar_layouts`).

WILD is never on a strip. The side character converts the four person symbols
(H1-H4) into their own WILD cards: on every free spin, and on a fraction of base
spins. Every person block succeeds or fails on its own; a 2x2 block converts as
one unit. A base-game conversion with no success is neither shown nor emitted.

Free game: five or more castle (S) cells on a base board award 6 spins (a 2x2
castle is four cells). On every free spin each WILD cell on the final board is
one point; every 12 points move the ladder x1 -> x2 -> x3 -> x5 -> x8 -> x12
(no further) and add 3 spins (still added past x12). Line wins are multiplied by
the ladder step reached AFTER this spin's points, so sum(winInfo) == finalWin.
Castles pay nothing and never retrigger. Spins always equal 6 + 3 x steps.

Spec, presentation timing and the 125-round reference regression live in
new-games/aurum-tower/SPEC.md. Nothing from the reference game ships.

Stake compliance notes:
  * No jackpots. Multipliers are bet multiples, never currency amounts.
  * Max win 25,000x (Tan Lines, house-rules A10), reachable in every mode (the `wincap` distributions).
  * Every mode within the 96.00-96.10 house band, base lowest.
  * Every paytable value is a multiple of 0.1x: `verify_lookup_format` asserts
    `payout % 10 == 0` on the x100 lookup table. The reference pays 0.05x for
    three L4; that single value is rounded up to 0.1x (same call as Dragon
    Tide's 0.25 -> 0.2, 2026-11-08). Everything else is verbatim.
"""

import json
import os

from src.config.config import Config
from src.config.distributions import Distribution
from src.config.betmode import BetMode

HERE = os.path.dirname(os.path.abspath(__file__))

# The four person symbols the character can convert, and the WILD they become.
PERSONS = ("H1", "H2", "H3", "H4")
WILD = "W"
SCATTER = "S"

# Free-game ladder: multiplier by step; every POINTS_PER_STEP WILD cells move
# one step and add FS_PER_STEP spins. Past the last step spins are still added.
LADDER = (1, 2, 3, 5, 8, 12)
POINTS_PER_STEP = 12
FS_START = 6
FS_PER_STEP = 3
# Castle cells on a base board needed for the feature (a 2x2 castle = 4 cells).
FS_TRIGGER_CELLS = 5

# Block layouts: bar widths left to right, summing to 6 reels. 3x3+ always
# grows from the right edge as in the reference (3x3 on reels 4-6, 4x4 on 2-5
# or 3-6, 5x5 on 2-6, 6x6 whole board).
#
# Weights from the 125 reference boards, every one of which carried at least
# one 2x2 (6x6 never observed, kept very rare). Stone 2026-11-11 tried plan B
# (40% base / 35% free all-1x1 boards, published as math v2) and on 11-12 went
# back: 「改回每手必定至少有2x2好了」. Plan B's weights, for the record:
#   base {"1,1,1,1,1,1": 40, "1,1,1,2,1": 23, "1,1,1,1,2": 16, "1,1,2,1,1": 6,
#         "1,1,2,2": 2, "1,1,1,3": 9.5, "1,1,4": 1.4, "1,4,1": 0.7, "1,5": 0.7,
#         "2,1,3": 0.5, "6": 0.2}
#   free {"1,1,1,1,1,1": 35, "1,1,1,2,1": 22, "1,1,1,1,2": 17, "1,1,2,1,1": 15,
#         "1,1,1,3": 7, "1,1,2,2": 2, "1,1,4": 1, "1,4,1": 0.6, "1,5": 0.3, "6": 0.1}
BAR_LAYOUTS_BASE = {
    "1,1,1,2,1": 52,
    "1,1,1,1,2": 36,
    "1,1,1,3": 14,
    "1,1,2,1,1": 13,
    "1,1,2,2": 5,
    # Tan Lines 12-16 (SPEC §0, expectation point 2): the 4x4+ person portrait with >=3 rows on the board came 1 in 74
    # base spins on Aurum v3 (Aurum weights 2 / 1 / 1 / 0.3); target about 1 in 45, so the 4-wide and wider layouts
    # x1.7. Checked on the published table (natural_features.py summary, spotlight_one_in), not on raw books.
    # Full run 12-16 at x1.7 measured 1 in 56 (POWER 1 in 45): the 4- and 5-wide layouts x1.45 again (x2.45 Aurum),
    # the 6-wide stays (SPEC: 6x6 almost never).
    "1,1,4": 4.9,
    "1,4,1": 2.5,
    "1,5": 2.5,
    "2,1,3": 1,
    "6": 0.5,
}
BAR_LAYOUTS_FREE = {
    "1,1,1,2,1": 20,
    "1,1,1,1,2": 15,
    "1,1,2,1,1": 13,
    "1,1,1,3": 4,
    "1,1,2,2": 2,
    "1,1,4": 0.5,
    "1,4,1": 0.3,
    "1,5": 0.2,
    "6": 0.1,
}

# Conversion success per block size. Reference free game: 1x1 110/669, 2x2
# 11/96, 3x3 0/3. The base-game trigger rate is invisible in the reference
# data (a conversion with no success is not shown), so TRANSFER_CHANCE_BASE
# and SUCCESS_BASE are estimates that the optimizer will tune around.
#
# Stone 2026-11-11 (「施法變 wild 次數變多」): the character should visibly cast
# in the base game noticeably more often. Casts are now ~2.8x as frequent
# before the optimizer (TRANSFER_CHANCE_BASE 0.09 -> 0.25) and each one a
# little lighter, so the raw base return stays where it was instead of
# piling onto the casting books (which the optimizer would then cut back).
# Exact, per board before the optimizer: visible casts 8.6% -> 22.8% of base
# boards, 3.4 -> 2.8 successful units (4.3 -> 3.2 WILD cells) per cast,
# raw base-board mean 2.34x -> 2.27x per spin.
# Before 2026-11-11:
# SUCCESS_BASE = {1: 0.30, 2: 0.20, 3: 0.12, 4: 0.08, 5: 0.05, 6: 0.03}
# TRANSFER_CHANCE_BASE = 0.09
# Stone 2026-11-12 (「施法也會施法到大格圖騰上，像星城那樣」): every person
# block already took part (as in the reference, a block converts whole), but a
# 2x2 at 0.14 and a 3x3 at 0.09 meant about two big WILDs per hundred base
# spins. A base 2x2 now succeeds as often as a single cell, a 3x3 nearly, and the
# bigger ones less steeply. Plan B (math v2): {1: 0.20, 2: 0.14, 3: 0.09,
# 4: 0.06, 5: 0.04, 6: 0.02}. The free game keeps the reference's own rates.
SUCCESS_BASE = {1: 0.20, 2: 0.20, 3: 0.18, 4: 0.12, 5: 0.08, 6: 0.05}
SUCCESS_FREE = {1: 0.165, 2: 0.115, 3: 0.08, 4: 0.05, 5: 0.03, 6: 0.02}
# SUPER FREE GAME (our own definition; the reference did not describe what
# made its super buy super): the SAME conversion rates, but the feature opens
# with the first ladder step already taken — 12 points banked, x2, 9 spins.
# A higher success rate was tried first (1x1 0.25) and runs away: points per
# spin pass the +3-spins-per-12-points break-even, the feature averaged 102
# spins and three quarters of the books hit the 20,000x cap (smoke run,
# 2026-11-09). The head start keeps the spin dynamics of the ordinary feature.
SUPER_START_STEP = 1
# Max-win books: conversions nearly always land so the ladder and the spin
# count run away until the cap.
SUCCESS_WINCAP = {size: 0.7 for size in range(1, 7)}
TRANSFER_CHANCE_BASE = 0.25

# Stone 2026-12-16 buy menu (SPEC §1): the ladder step each buy opens on (12 points banked per step, x LADDER[step],
# 6 + 3 x step spins). QUALIFIER 100x opens on x1, ROUND OF 16 250x on x2 (Aurum's SUPER), SEMIFINAL 1000x on x5.
BUY_START_STEP = {"bonus": 0, "round16": 1, "semifinal": 3}
# DRAW 500x (mystery): odds of each opening step (x1 30%, x2 30%, x3 20%, x5 12%, x8 6%, x12 2%). Every step pays its
# natural mean x one factor (0.56 at these odds), so x1/x2 draws lose and x3+ beat the price (qa/math-v1-plan.md).
DRAW_ODDS = {0: 30, 1: 30, 2: 20, 3: 12, 4: 6, 5: 2}


class GameConfig(Config):
    """Wild Alchemy configuration."""

    _instance = None

    def __new__(cls):
        if cls._instance is None:
            cls._instance = super().__new__(cls)
        return cls._instance

    def __init__(self):
        super().__init__()
        self.game_id = "tan_lines"
        self.provider_number = 0
        self.working_name = "Tan Lines"
        self.wincap = 25000.0
        self.win_type = "lines"
        # House band 96.00-96.10: base lowest, buys a little higher.
        self.rtp = 0.9602
        self.construct_paths()

        # ------------------------------------------------------------------
        # Board
        # ------------------------------------------------------------------
        self.num_reels = 6
        self.num_rows = [6] * self.num_reels

        # ------------------------------------------------------------------
        # Paytable - bet multiples per winning line (3/4/5/6 of a kind).
        # WILD pays only as six of a kind; shorter wild runs take the pay of the
        # first non-wild symbol, which is what Lines.get_lines does anyway.
        # ------------------------------------------------------------------
        self.paytable = {
            (3, "H1"): 2, (4, "H1"): 4, (5, "H1"): 8, (6, "H1"): 20,
            (3, "H2"): 1.6, (4, "H2"): 3.2, (5, "H2"): 6.4, (6, "H2"): 16,
            (3, "H3"): 1.2, (4, "H3"): 2.4, (5, "H3"): 4.8, (6, "H3"): 12,
            (3, "H4"): 0.8, (4, "H4"): 1.6, (5, "H4"): 3.2, (6, "H4"): 8,
            (3, "L1"): 0.4, (4, "L1"): 0.8, (5, "L1"): 1.6, (6, "L1"): 4,
            (3, "L2"): 0.2, (4, "L2"): 0.4, (5, "L2"): 0.8, (6, "L2"): 2,
            (3, "L3"): 0.1, (4, "L3"): 0.2, (5, "L3"): 0.4, (6, "L3"): 1,
            # reference 0.05 for three of a kind -> 0.1 (see module docstring)
            (3, "L4"): 0.1, (4, "L4"): 0.1, (5, "L4"): 0.2, (6, "L4"): 0.5,
            (6, WILD): 25,
        }

        # 50 fixed paylines, one row index per reel (row 0 == top).
        with open(os.path.join(HERE, "paylines.json"), encoding="utf-8") as handle:
            lines = json.load(handle)
        assert len(lines) == 50 and all(len(line) == self.num_reels for line in lines)
        # Keyed from 0: `winInfo.meta.lineIndex` is 0-49 like the reference books
        # (the SDK emits the dict key as the line index).
        self.paylines = {index: list(line) for index, line in enumerate(lines)}

        # No padding rows: the board is a hard 6x6 window and blocks are cut by
        # its top edge, so there is no meaningful "symbol above" to show. The
        # reveal carries the same shape as the reference books.
        self.include_padding = False
        self.special_symbols = {"wild": [WILD], "scatter": [SCATTER]}

        self.persons = PERSONS
        self.ladder = LADDER
        self.points_per_step = POINTS_PER_STEP
        self.fs_start = FS_START
        self.fs_per_step = FS_PER_STEP
        self.fs_trigger_cells = FS_TRIGGER_CELLS
        self.bar_layouts = {
            self.basegame_type: BAR_LAYOUTS_BASE,
            self.freegame_type: BAR_LAYOUTS_FREE,
        }

        # Any castle count from 5 cells up to a full board awards 6 spins. The
        # free game never retriggers from castles; the impossible key keeps the
        # SDK's min() lookups well-defined.
        self.freespin_triggers = {
            self.basegame_type: {count: FS_START for count in range(FS_TRIGGER_CELLS, 37)},
            self.freegame_type: {37: 0},
        }
        # No anticipation in this game (the reference never teases); the board
        # builder emits zeros regardless.
        self.anticipation_triggers = {
            self.basegame_type: FS_TRIGGER_CELLS - 1,
            self.freegame_type: 36,
        }

        # ------------------------------------------------------------------
        # Reels: 1x1 strip sets (six columns) and block strips (one column) per
        # family. The family of the block strips follows the 1x1 set in play.
        # ------------------------------------------------------------------
        reel_files = {"BR0": "BR0.csv", "BR1": "BR1.csv", "FR0": "FR0.csv", "WCAP": "WCAP.csv"}
        for family in "BTFP":
            for size in range(2, 7):
                reel_files[f"{family}{size}"] = f"{family}{size}.csv"
        self.reels = {}
        for reel_name, filename in reel_files.items():
            self.reels[reel_name] = self.read_reels_csv(os.path.join(self.reels_path, filename))
        self.bar_family = {"BR0": "B", "BR1": "T", "FR0": "F", "WCAP": "P"}

        self.padding_reels = {
            self.basegame_type: self.reels["BR0"],
            self.freegame_type: self.reels["FR0"],
        }

        # ------------------------------------------------------------------
        # Bet modes
        # ------------------------------------------------------------------
        natural_trigger = {5: 60, 6: 25, 7: 10, 8: 5}
        # Stone 2026-12-16 (SPEC §1): base, two antes, four buys. RTP rises with the price (house-rules A1).
        self.bet_modes = [
            self._spin_mode("base", 1.0, 0.9602, natural_trigger),
            # WARM UP 3x: the same game, the feature far more often (the optimizer sets the rate).
            self._spin_mode("ante", 3.0, 0.9603, natural_trigger),
            # POWER SERVE 6x: every paid spin spikes and at least one person card turns WILD.
            self._spin_mode("power", 6.0, 0.9604, natural_trigger, force_cast=True),
            self._buy_mode("bonus", 100.0, 0.9605, start_step=BUY_START_STEP["bonus"]),
            self._buy_mode("round16", 250.0, 0.9606, start_step=BUY_START_STEP["round16"]),
            self._draw_mode("draw", 500.0, 0.9607),
            self._buy_mode("semifinal", 1000.0, 0.9608, start_step=BUY_START_STEP["semifinal"]),
        ]

    # ----------------------------------------------------------------------
    def _spin_mode(self, name, cost, rtp, natural_trigger, force_cast=False):
        """A paid spin (base or ante): wincap, feature, dead spins, base-only wins."""
        cast = {"transfer_chance": 1.0, "force_cast": True} if force_cast else {}
        return BetMode(
            name=name,
            cost=cost,
            rtp=rtp,
            max_win=self.wincap,
            auto_close_disabled=False,
            is_feature=True,
            is_buybonus=False,
            distributions=[
                self._dist(
                    "wincap", 0.001,
                    base_reels="BR1", free_reels="WCAP",
                    success_free=SUCCESS_WINCAP,
                    scatter_triggers={5: 1, 6: 1, 7: 1, 8: 1},
                    force_freegame=True, force_wincap=True, win_criteria=self.wincap, **cast,
                ),
                self._dist(
                    "freegame", 0.06 if name == "base" else 0.2,
                    base_reels="BR1", free_reels="FR0",
                    scatter_triggers=natural_trigger,
                    force_freegame=True, **cast,
                ),
                # Dead spins: no conversion is attempted (except POWER SERVE, which always spikes), so the board the
                # player sees is exactly the board that paid nothing.
                self._dist(
                    "0", 0.4,
                    base_reels="BR0", free_reels="FR0",
                    **({"transfer_chance": 0.0} if not force_cast else cast),
                    win_criteria=0.0,
                ),
                self._dist(
                    "basegame", 0.539 if name == "base" else 0.399,
                    base_reels="BR0", free_reels="FR0", **cast,
                ),
            ],
        )

    def _dist(
        self,
        criteria,
        quota,
        base_reels,
        free_reels,
        transfer_chance=TRANSFER_CHANCE_BASE,
        success_base=SUCCESS_BASE,
        success_free=SUCCESS_FREE,
        scatter_triggers=None,
        force_freegame=False,
        force_wincap=False,
        win_criteria=None,
        start_step=0,
        force_cast=False,
    ):
        conditions = {
            # ladder step the feature opens on (buys: 12 points per step banked, x2/x3/x5..., 6 + 3 x step spins)
            "fs_start_step": start_step,
            "reel_weights": {
                self.basegame_type: {base_reels: 1},
                self.freegame_type: {free_reels: 1},
            },
            "transfer_chance": {self.basegame_type: transfer_chance, self.freegame_type: 1.0},
            "transfer_success": {self.basegame_type: success_base, self.freegame_type: success_free},
            "force_wincap": force_wincap,
            "force_freegame": force_freegame,
            # POWER SERVE: every base spin converts at least one person block (game_executables.wild_transfer)
            "force_cast": force_cast,
        }
        if scatter_triggers is not None:
            conditions["scatter_triggers"] = scatter_triggers
        if win_criteria is not None:
            return Distribution(criteria=criteria, quota=quota, win_criteria=win_criteria, conditions=conditions)
        return Distribution(criteria=criteria, quota=quota, conditions=conditions)

    def _buy_mode(self, name, cost, rtp, start_step=0):
        """A bought feature: the first spin is the trigger spin (gameType basegame)."""
        return BetMode(
            name=name,
            cost=cost,
            rtp=rtp,
            max_win=self.wincap,
            auto_close_disabled=False,
            is_feature=False,
            is_buybonus=True,
            distributions=[
                self._dist(
                    "wincap", 0.001,
                    base_reels="BR1", free_reels="WCAP",
                    success_free=SUCCESS_WINCAP,
                    scatter_triggers={5: 1, 6: 1, 7: 1, 8: 1},
                    force_freegame=True, force_wincap=True, win_criteria=self.wincap,
                    start_step=start_step,
                ),
                self._dist(
                    "freegame", 0.999,
                    base_reels="BR1", free_reels="FR0",
                    scatter_triggers={5: 60, 6: 25, 7: 10, 8: 5},
                    force_freegame=True,
                    start_step=start_step,
                ),
            ],
        )

    def _draw_mode(self, name, cost, rtp):
        """DRAW (mystery, Stone 12-16): a guaranteed feature whose opening ladder step is drawn. One criteria per step
        (draw0..draw5). The quota here only sets how many books each step gets; the draw odds themselves are the fence
        rates game_optimization.draw_mode hands the optimizer (DRAW_ODDS), and natural_features keeps each step's rate,
        mean and natural shape. The wincap books open on the top step."""
        dists = [
            self._dist(
                "wincap", 0.001,
                base_reels="BR1", free_reels="WCAP",
                success_free=SUCCESS_WINCAP,
                scatter_triggers={5: 1, 6: 1, 7: 1, 8: 1},
                force_freegame=True, force_wincap=True, win_criteria=self.wincap,
                start_step=max(DRAW_ODDS),
            )
        ]
        scale = 0.999 / sum(DRAW_ODDS.values())
        for step, odds in DRAW_ODDS.items():
            dists.append(
                self._dist(
                    f"draw{step}", odds * scale,
                    base_reels="BR1", free_reels="FR0",
                    scatter_triggers={5: 60, 6: 25, 7: 10, 8: 5},
                    force_freegame=True,
                    start_step=step,
                )
            )
        return BetMode(
            name=name,
            cost=cost,
            rtp=rtp,
            max_win=self.wincap,
            auto_close_disabled=False,
            is_feature=False,
            is_buybonus=True,
            distributions=dists,
        )

    # ----------------------------------------------------------------------
    def get_win_level(self, win_amount: float, winlevel_key: str) -> int:
        """Five levels on the shared big-win thresholds (bet multiples):
        1 regular, 2 BIG 25-50, 3 SUPER 50-100, 4 MEGA 100-200, 5 EPIC >= 200.
        The same table serves setWin and freeSpinEnd. Rounded to the cent first:
        a spin summing to 24.999999 is the 2500 the event prints, and exactly 25x
        is BIG in the reference."""
        win_amount = round(win_amount, 2)
        if win_amount >= 200:
            return 5
        if win_amount >= 100:
            return 4
        if win_amount >= 50:
            return 3
        if win_amount >= 25:
            return 2
        return 1
