"""Bounty Blade - game configuration.

5 reels x 5 rows, 19 fixed paylines, left to right from reel 1, three or more of
a kind. Spec, presentation timing and the 322-round reference regression live in
new-games/bounty-blade/SPEC.md. Nothing from the reference game ships.

Internal symbol names follow the reference books so the regression can compare
events verbatim; the player-facing names are in the SPEC:

    FIRE  VOLLEY  lands, always expands to the whole reel, takes one multiplier
                  and a throw count n, turns n cells elsewhere into WILD
    VS    DUEL    takes one multiplier (the winner's); the reel counts as a
                  whole WILD reel with that multiplier
    KILL  SLASH   same as VS, only on a SLASH SPIN (`duelSpin`)
    S     bounty scatter: pays nothing; 3 -> free game, 4 -> super free game
    W     WILD    never on a strip, only where a VOLLEY lands

Line win = bet x pay x SUM of the multipliers of the expanded reels inside the
winning run of that line (x1 when it crosses none). An expanded reel is five
WILD cells that all carry its multiplier, and a line crosses one cell per reel,
so the SDK's `multiplier_method="symbol"` (multipliers on winning positions are
added) is exactly this rule. sum(winInfo) == finalWin.

Whether a VS/KILL reel is SHOWN expanded is a presentation fact carried in
`duelReel.expanded`: true when some winning line's run reaches that reel. The
win is the same either way (a line that does not reach the reel is not
multiplied by it).

Free game (3 scatters): 10 spins; 2 scatters on a free spin +2, 3 scatters +4.
Super free game (4 scatters): 10 spins, no VS and no scatter. Every WILD a
VOLLEY lands adds one point; each 6 points unlock one SLASH SPIN (an extra
board that costs no spin and shows only KILL symbols: 2 on the first, 3 on the
second, ... up to 5 on the fourth, which is the last) and add 3 spins.

Special symbols are placed by the board builder, not by the strips: one kind
per board (the reference never showed a VOLLEY, a DUEL and a scatter together),
at most one per reel. `layouts` holds the weights per context:
    base   a base-game board         free   a free-game board
    super  a super-free-game board   (SLASH SPIN boards are built from the count)

Stake compliance notes:
  * No jackpots. Multipliers are bet multiples, never currency amounts.
  * Max win 20,000x, reachable in every mode (the `wincap` distributions).
  * Every mode within the 96.00-96.10 house band, base lowest.
  * Every paytable value is a multiple of 0.1x (reference values, verbatim).

FIRST-PASS WEIGHTS. The layout shares come from the reference sample (307 base
spins, 60 free and 130 super-free boards); multiplier and throw-count weights
above x10 are our own. Nothing here has been through the optimizer yet.
"""

import json
import os

from src.config.config import Config
from src.config.distributions import Distribution
from src.config.betmode import BetMode

HERE = os.path.dirname(os.path.abspath(__file__))

WILD = "W"
FIRE = "FIRE"
VS = "VS"
KILL = "KILL"
SCATTER = "S"

MULTIPLIERS = (2, 4, 5, 6, 7, 8, 9, 10, 15, 20, 25, 50, 75, 100, 200)
MAX_THROWS = 6
FS_START = 10
FG_RETRIGGER = {2: 2, 3: 4}
DUEL_STEP = 6
DUEL_ADD_FS = 3
MAX_KILLS = 5
# At most four SLASH SPINs in one super free game (2, 3, 4, 5 KILL symbols);
# WILDs landed after the fourth still count on the meter but unlock nothing.
MAX_DUEL_SPINS = 4

# ---------------------------------------------------------------------------
# Layout weights. A key is "<symbol><count>" or "none".
# Reference base game (307 spins): none 191, S1 57, VS1 30, FIRE1 22, VS2 3,
# S2 1 (natural features are forced through their own criteria, so S3/S4 are
# not here). FIRE2 is allowed by the rules and was not seen in a base spin.
# ---------------------------------------------------------------------------
LAYOUTS_BASE = {"none": 620, "S1": 185, "S2": 4, "VS1": 100, "VS2": 10, "FIRE1": 72, "FIRE2": 2}
# Reference free game (60 boards): none 44, FIRE1 8, S2 3, S3 1, VS1 2, VS2 2.
LAYOUTS_FREE = {"none": 700, "FIRE1": 130, "VS1": 45, "VS2": 30, "S1": 30, "S2": 50, "S3": 15}
# Reference super free game (130 boards): none 113, FIRE1 15, FIRE2 2.
# The super free game draws its layout by how many SLASH SPINs are already unlocked: generous until
# the first one (the reference unlocked at least one in nine features out of ten), then thinner each
# time, because the third and fourth SLASH SPIN (four and five WILD reels) are the top of the game.
LAYOUTS_SUPER = [
    {"none": 760, "FIRE1": 215, "FIRE2": 25},
    {"none": 905, "FIRE1": 90, "FIRE2": 5},
    {"none": 955, "FIRE1": 43, "FIRE2": 2},
    {"none": 975, "FIRE1": 25},
    {"none": 975, "FIRE1": 25},
]
# Bought free game: VOLLEY and DUEL land more often than in a naturally triggered one.
LAYOUTS_FREE_BUY = {"none": 600, "FIRE1": 170, "VS1": 70, "VS2": 50, "S1": 30, "S2": 60, "S3": 20}

# Multiplier weights. The reference showed 2-10 only (plus one x20 on a bought
# VOLLEY): FIRE 2x21 4x4 5x7 6x4 7x6 8x6 9x1; VS 2x26 4x9 5x5 6 8 9x2 10;
# KILL 2x11 4 5x3 6x2 7x3 8. The tail above 10 is ours.
# Base game: the shape of the reference sample (2x about half the time, mean about 3.3) with a thin
# tail of our own above x10: a x50+ reel is an event, not noise.
MULT_LOW = {2: 560, 4: 150, 5: 100, 6: 50, 7: 45, 8: 40, 9: 20, 10: 15,
            15: 6, 20: 3.5, 25: 2, 50: 0.8, 75: 0.3, 100: 0.15, 200: 0.05}
# Free games and bought features: "higher multipliers more often".
MULT_FREE = {2: 300, 4: 150, 5: 130, 6: 90, 7: 80, 8: 70, 9: 50, 10: 50,
             15: 28, 20: 20, 25: 12, 50: 5, 75: 2, 100: 1.2, 200: 0.3}
# SLASH: every line crosses every KILL reel it reaches and the multipliers ADD, so two reels of x50
# already multiply the whole board by 100. Kept mostly 2-10 with a thin tail.
MULT_KILL = {2: 300, 4: 160, 5: 150, 6: 100, 7: 90, 8: 70, 9: 50, 10: 50,
             15: 16, 20: 8, 25: 4, 50: 1.2, 75: 0.4, 100: 0.2, 200: 0.05}
# Four or five KILL reels turn (nearly) the whole board WILD: 19 lines of five WILDs are 190x before
# any multiplier. Those boards draw from a low table so the third and fourth SLASH SPIN are a big
# win by themselves, not an automatic cap.
MULT_KILL_HI = {2: 600, 4: 200, 5: 120, 6: 40, 7: 20, 8: 10, 9: 5, 10: 5}
# VOLLEY inside the super free game: a little above the base table.
MULT_SUPER = {2: 400, 4: 160, 5: 130, 6: 80, 7: 70, 8: 60, 9: 40, 10: 40,
              15: 12, 20: 6, 25: 3, 50: 1, 75: 0.3, 100: 0.15, 200: 0.05}
# Bought VOLLEY (60x for one spin): the multiplier is what was paid for (the reference buy showed x20).
MULT_BUY_FIRE = {5: 90, 6: 90, 7: 100, 8: 100, 9: 90, 10: 130, 15: 130, 20: 110, 25: 70, 50: 25, 75: 7, 100: 3.5, 200: 1}
# Bought DUEL (60x for one spin, two VS).
MULT_BUY_VS = {2: 160, 4: 140, 5: 140, 6: 110, 7: 100, 8: 90, 9: 70, 10: 80,
               15: 45, 20: 30, 25: 18, 50: 7, 75: 2.5, 100: 1.5, 200: 0.4}
MULT_WINCAP = {100: 1, 200: 1}

# Throw counts. Reference base boards averaged 2.2 throws, the features more (all boards together:
# 1x9 2x9 3x14 4x7 5x5 6x6).
THROWS_BASE = {1: 38, 2: 34, 3: 16, 4: 7, 5: 3, 6: 2}
THROWS_FREE = {1: 14, 2: 18, 3: 28, 4: 16, 5: 12, 6: 12}
THROWS_SUPER = {1: 10, 2: 18, 3: 28, 4: 22, 5: 12, 6: 10}
THROWS = {"base": THROWS_BASE, "free": THROWS_FREE, "super": THROWS_SUPER}
THROWS_BUY_FIRE = {"base": {2: 20, 3: 30, 4: 25, 5: 13, 6: 12}, "free": THROWS_FREE, "super": THROWS_SUPER}
THROWS_WINCAP = {"base": {6: 1}, "free": {6: 1}, "super": {6: 1}}


def _ctx(base, free=None, kill=MULT_KILL):
    """Multiplier weights per context: base board / free and super boards / SLASH SPIN."""
    free = base if free is None else free
    return {"base": {FIRE: base, VS: base}, "free": {FIRE: free, VS: free},
            "super": {FIRE: MULT_SUPER if free is MULT_FREE else free, VS: free},
            "duel": {KILL: kill}, "duel_hi": {KILL: MULT_KILL_HI if kill is MULT_KILL else kill}}


MULTS = _ctx(MULT_LOW, MULT_FREE)
MULTS_WINCAP = _ctx(MULT_WINCAP, MULT_WINCAP, MULT_WINCAP)


class GameConfig(Config):
    """Bounty Blade configuration."""

    _instance = None

    def __new__(cls):
        if cls._instance is None:
            cls._instance = super().__new__(cls)
        return cls._instance

    def __init__(self):
        super().__init__()
        self.game_id = "bounty_blade"
        self.provider_number = 0
        self.working_name = "Bounty Blade"
        self.wincap = 20000.0
        self.win_type = "lines"
        # House band 96.00-96.10: base lowest, buys a little higher.
        self.rtp = 0.9603
        self.construct_paths()

        # ------------------------------------------------------------------
        # Board
        # ------------------------------------------------------------------
        self.num_reels = 5
        self.num_rows = [5] * self.num_reels

        # Reference paytable, bet multiples (3/4/5 of a kind). WILD pays only as
        # five of a kind; a shorter wild run takes the first non-wild symbol.
        self.paytable = {
            (3, "H1"): 2, (4, "H1"): 5, (5, "H1"): 10,
            (3, "H2"): 1, (4, "H2"): 3, (5, "H2"): 6,
            (3, "H3"): 1, (4, "H3"): 3, (5, "H3"): 6,
            (3, "H4"): 0.5, (4, "H4"): 1.5, (5, "H4"): 3,
            (3, "H5"): 0.5, (4, "H5"): 1.5, (5, "H5"): 3,
            (3, "L1"): 0.1, (4, "L1"): 0.5, (5, "L1"): 1,
            (3, "L2"): 0.1, (4, "L2"): 0.5, (5, "L2"): 1,
            (3, "L3"): 0.1, (4, "L3"): 0.5, (5, "L3"): 1,
            (3, "L4"): 0.1, (4, "L4"): 0.5, (5, "L4"): 1,
            (5, WILD): 10,
        }

        # 19 fixed paylines, one row index per reel (row 0 == top). Keyed from 0:
        # `winInfo.meta.lineIndex` is 0-18 like the reference books.
        with open(os.path.join(HERE, "paylines.json"), encoding="utf-8") as handle:
            lines = json.load(handle)
        assert len(lines) == 19 and all(len(line) == self.num_reels for line in lines)
        self.paylines = {index: list(line) for index, line in enumerate(lines)}

        self.include_padding = True
        self.special_symbols = {"wild": [WILD, FIRE, VS, KILL], "scatter": [SCATTER]}

        self.fire, self.vs, self.kill, self.scatter_name = FIRE, VS, KILL, SCATTER
        self.multipliers = MULTIPLIERS
        self.max_throws = MAX_THROWS
        self.fs_start = FS_START
        self.fg_retrigger = FG_RETRIGGER
        self.duel_step = DUEL_STEP
        self.duel_add_fs = DUEL_ADD_FS
        self.max_kills = MAX_KILLS
        self.max_duel_spins = MAX_DUEL_SPINS

        # The SDK's own helpers read these; the round logic decides features
        # from the scatter count itself.
        self.freespin_triggers = {
            self.basegame_type: {3: FS_START, 4: FS_START},
            self.freegame_type: {2: 2, 3: 4},
        }
        self.anticipation_triggers = {self.basegame_type: 2, self.freegame_type: 2}

        # ------------------------------------------------------------------
        # Reels (paying symbols only; see reels/make_reels.py)
        # ------------------------------------------------------------------
        self.reels = {}
        for reel_name in ("BR0", "FR0", "WCAP"):
            self.reels[reel_name] = self.read_reels_csv(os.path.join(self.reels_path, f"{reel_name}.csv"))
        self.padding_reels = {
            self.basegame_type: self.reels["BR0"],
            self.freegame_type: self.reels["FR0"],
        }

        # ------------------------------------------------------------------
        # Bet modes
        # ------------------------------------------------------------------
        wincap_feature = dict(
            base_reels="WCAP", free_reels="WCAP",
            layouts_free={"VS4": 1, "VS5": 2, "FIRE2": 1},
            layouts_super={"FIRE2": 1},
            mults=MULTS_WINCAP, throws=THROWS_WINCAP,
            force_freegame=True, force_wincap=True, win_criteria=self.wincap,
        )
        self.bet_modes = [
            BetMode(
                name="base",
                cost=1.0,
                rtp=self.rtp,
                max_win=self.wincap,
                auto_close_disabled=False,
                is_feature=True,
                is_buybonus=False,
                distributions=[
                    self._dist("wincap", 0.001, force_layout="S4", **wincap_feature),
                    self._dist("superfreegame", 0.01, force_layout="S4", force_freegame=True),
                    self._dist("freegame", 0.04, force_layout="S3", force_freegame=True),
                    self._dist("0", 0.45, win_criteria=0.0),
                    self._dist("basegame", 0.499),
                ],
            ),
            # Bought VOLLEY: one FIRE with at least two throws on the first board.
            BetMode(
                name="buy_fire",
                cost=60.0,
                rtp=0.9604,
                max_win=self.wincap,
                auto_close_disabled=False,
                is_feature=False,
                is_buybonus=True,
                distributions=[
                    self._dist(
                        "wincap", 0.001, force_layout="FIRE1", min_throws=2,
                        base_reels="WCAP", mults=MULTS_WINCAP, throws=THROWS_WINCAP,
                        force_wincap=True, win_criteria=self.wincap,
                    ),
                    self._dist("0", 0.05, force_layout="FIRE1", min_throws=2, win_criteria=0.0,
                               mults=_ctx(MULT_BUY_FIRE), throws=THROWS_BUY_FIRE),
                    self._dist("basegame", 0.949, force_layout="FIRE1", min_throws=2,
                               mults=_ctx(MULT_BUY_FIRE), throws=THROWS_BUY_FIRE),
                ],
            ),
            # Bought DUEL: two VS on the first board.
            BetMode(
                name="buy_vs",
                cost=60.0,
                rtp=0.9605,
                max_win=self.wincap,
                auto_close_disabled=False,
                is_feature=False,
                is_buybonus=True,
                distributions=[
                    self._dist(
                        "wincap", 0.001, force_layout="VS2",
                        base_reels="WCAP", mults=MULTS_WINCAP,
                        force_wincap=True, win_criteria=self.wincap,
                    ),
                    self._dist("0", 0.15, force_layout="VS2", win_criteria=0.0, mults=_ctx(MULT_BUY_VS)),
                    self._dist("basegame", 0.849, force_layout="VS2", mults=_ctx(MULT_BUY_VS)),
                ],
            ),
            BetMode(
                name="bonus",
                cost=100.0,
                rtp=0.9606,
                max_win=self.wincap,
                auto_close_disabled=False,
                is_feature=False,
                is_buybonus=True,
                distributions=[
                    self._dist("wincap", 0.001, force_layout="S3", **wincap_feature),
                    self._dist("freegame", 0.999, force_layout="S3", force_freegame=True,
                               layouts_free=LAYOUTS_FREE_BUY),
                ],
            ),
            BetMode(
                name="super_bonus",
                cost=200.0,
                rtp=0.9608,
                max_win=self.wincap,
                auto_close_disabled=False,
                is_feature=False,
                is_buybonus=True,
                distributions=[
                    self._dist("wincap", 0.001, force_layout="S4", **wincap_feature),
                    self._dist("superfreegame", 0.999, force_layout="S4", force_freegame=True),
                ],
            ),
        ]

    # ----------------------------------------------------------------------
    def _dist(
        self,
        criteria,
        quota,
        base_reels="BR0",
        free_reels="FR0",
        force_layout=None,
        min_throws=1,
        layouts_base=LAYOUTS_BASE,
        layouts_free=LAYOUTS_FREE,
        layouts_super=LAYOUTS_SUPER,
        mults=None,
        throws=THROWS,
        force_freegame=False,
        force_wincap=False,
        win_criteria=None,
    ):
        conditions = {
            "reel_weights": {
                self.basegame_type: {base_reels: 1},
                self.freegame_type: {free_reels: 1},
            },
            # layout of the FIRST board of the round (None = draw from `layouts`)
            "force_layout": force_layout,
            # a bought VOLLEY guarantees at least this many throws on the first board
            "min_throws": min_throws,
            "layouts": {"base": layouts_base, "free": layouts_free, "super": layouts_super},
            "mult_weights": mults if mults is not None else MULTS,
            "throw_weights": throws,
            "force_wincap": force_wincap,
            "force_freegame": force_freegame,
        }
        if win_criteria is not None:
            return Distribution(criteria=criteria, quota=quota, win_criteria=win_criteria, conditions=conditions)
        return Distribution(criteria=criteria, quota=quota, conditions=conditions)

    # ----------------------------------------------------------------------
    def get_win_level(self, win_amount: float, winlevel_key: str) -> int:
        """Four levels (bet multiples): 1 regular, 2 BIG 25-50, 3 SUPER 50-100,
        4 MEGA >= 100. No fifth level in this game. The 10-25x "big number on
        the board" step is the client's, read from setWin.amount (still level 1).
        The same table serves setWin and freeSpinEnd. Rounded to the cent first:
        exactly 25x is BIG in the reference."""
        win_amount = round(win_amount, 2)
        if win_amount >= 100:
            return 4
        if win_amount >= 50:
            return 3
        if win_amount >= 25:
            return 2
        return 1
