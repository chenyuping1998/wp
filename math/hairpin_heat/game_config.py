"""Hairpin Heat - game configuration.

5 reels x 5 rows, 19 fixed paylines, left to right from reel 1, three or more of
a kind. A fork of games/bounty_blade (our own game); spec in
new-games/hairpin-heat/SPEC.md. The VOLLEY (`FIRE`) of the source game is gone:
its place is taken by the racing car.

    CAR   lands anywhere on a reel, always drives DOWN from its landing cell to
          the bottom of the reel, takes one multiplier; every cell it covers
          (landing cell included: 1-5 cells) becomes WILD carrying that
          multiplier. The cells above the landing cell are untouched.
    VS    HEAD TO HEAD: takes one multiplier (the winner's); the reel counts as
          a whole WILD reel with that multiplier
    KILL  same as VS, only on the extra board of the super free game (`duelSpin`)
    S     scatter: pays nothing; 3 -> free game, 4 -> super free game
    W     WILD    never on a strip, only where a car has driven / a reel expanded

Line win = bet x pay x SUM of the multipliers on the cells of the winning run of
that line (x1 when it crosses none). A line crosses one cell per reel, so a car
multiplies a line only when the line's cell on that reel is one the car covered;
an expanded VS / KILL reel multiplies every line that reaches it. This is the
SDK's `multiplier_method="symbol"`. sum(winInfo) == finalWin.

Whether a VS/KILL reel is SHOWN expanded is a presentation fact carried in
`duelReel.expanded` (true when some winning line's run reaches that reel). A car
always drives, win or no win.

Free game (3 scatters): 10 spins; 2 scatters on a free spin +2, 3 scatters +4.
Super free game (4 scatters): 10 spins, no VS and no scatter. Every cell a car
covers adds one point; each `DUEL_STEP` points unlock one extra board (costs no
spin, shows only KILL symbols: 2 on the first, 3 on the second, ... up to 5 on
the fourth, which is the last) and add 3 spins.

Special symbols are placed by the board builder, not by the strips: one kind
per board, at most one per reel. A car's landing row is drawn from the
`drive_weights` of the context as "cells covered" (5 == top row == whole reel).

Stake compliance notes:
  * No jackpots. Multipliers are bet multiples, never currency amounts.
  * Max win 20,000x, reachable in every mode (the `wincap` distributions).
  * Every mode within the 96.00-96.10 house band, base lowest.
  * Every paytable value is a multiple of 0.1x.

FIRST-PASS WEIGHTS (2026-11-23): layout shares are the source game's with CAR in
the place of FIRE; drive-length and multiplier weights are first guesses.
Nothing here has been through a full simulation or the book weighting yet.
"""

import json
import os

from src.config.config import Config
from src.config.distributions import Distribution
from src.config.betmode import BetMode

HERE = os.path.dirname(os.path.abspath(__file__))

WILD = "W"
CAR = "CAR"
VS = "VS"
KILL = "KILL"
SCATTER = "S"

MULTIPLIERS = (2, 4, 5, 6, 7, 8, 9, 10, 15, 20, 25, 50, 75, 100, 200)
MAX_CELLS = 5
FS_START = 10
FG_RETRIGGER = {2: 2, 3: 4}
DUEL_STEP = 10  # cells covered per extra board (source game: 6 thrown WILDs)
DUEL_ADD_FS = 3
MAX_KILLS = 5
# At most four extra boards in one super free game (2, 3, 4, 5 KILL symbols);
# WILDs landed after the fourth still count on the meter but unlock nothing.
MAX_DUEL_SPINS = 4

# ---------------------------------------------------------------------------
# Layout weights. A key is "<symbol><count>" or "none".
# Reference base game (307 spins): none 191, S1 57, VS1 30, FIRE1(now CAR1) 22, VS2 3,
# S2 1 (natural features are forced through their own criteria, so S3/S4 are
# not here). FIRE2 is allowed by the rules and was not seen in a base spin.
# ---------------------------------------------------------------------------
LAYOUTS_BASE = {"none": 620, "S1": 185, "S2": 4, "VS1": 100, "VS2": 10, "CAR1": 55, "CAR2": 18}
# Reference free game (60 boards): none 44, FIRE1(now CAR1) 8, S2 3, S3 1, VS1 2, VS2 2.
LAYOUTS_FREE = {"none": 640, "CAR1": 130, "CAR2": 60, "VS1": 50, "VS2": 40, "S1": 30, "S2": 35, "S3": 15}
# Reference super free game (130 boards): none 113, FIRE1(now CAR1) 15, FIRE2 2.
# The super free game draws its layout by how many extra boards are already unlocked: generous until
# the first one (the reference unlocked at least one in nine features out of ten), then thinner each
# time, because the third and fourth extra board (four and five WILD reels) are the top of the game.
LAYOUTS_SUPER = [
    {"none": 560, "CAR1": 300, "CAR2": 140},
    {"none": 760, "CAR1": 170, "CAR2": 70},
    {"none": 880, "CAR1": 90, "CAR2": 30},
    {"none": 940, "CAR1": 50, "CAR2": 10},
    {"none": 940, "CAR1": 50, "CAR2": 10},
]
# Bought free game: the car and HEAD TO HEAD land more often than in a naturally triggered one.
LAYOUTS_FREE_BUY = {"none": 580, "CAR1": 150, "CAR2": 90, "VS1": 60, "VS2": 50, "S1": 30, "S2": 40, "S3": 15}

# ---------------------------------------------------------------------------
# VOLATILITY (Stone 2026-11-23: 「這款整體起伏要比 Bounty 大」, picked the middle of three strengths).
# Compared with the first pass (= the source game's shape): the x15+ end of every multiplier table is
# heavier, free games carry fewer special symbols but bigger multipliers, and the weighting targets in
# design/targets.py move return from the middle of each feature's distribution to both ends.
# Measured with design/try_volatility.py (variant hv2c) against Bounty Blade's published tables.
# ---------------------------------------------------------------------------
# Multiplier weights. The reference showed 2-10 only (plus one x20 on a bought
# VOLLEY): FIRE 2x21 4x4 5x7 6x4 7x6 8x6 9x1; VS 2x26 4x9 5x5 6 8 9x2 10;
# KILL 2x11 4 5x3 6x2 7x3 8. The tail above 10 is ours.
# Base game: the shape of the reference sample (2x about half the time, mean about 3.3) with a thin
# tail of our own above x10: a x50+ reel is an event, not noise.
MULT_LOW = {2: 560, 4: 150, 5: 100, 6: 50, 7: 45, 8: 40, 9: 20, 10: 15,
            15: 12, 20: 7, 25: 4, 50: 1.6, 75: 0.6, 100: 0.3, 200: 0.1}
# Base-game CARS (Stone 2026-11-23: "倍數拉高＋兩台同盤變多"): a lone car with the table above paid on
# half its boards with a median of 1x. x2 is no longer half the draws, and about a quarter of the car
# boards carry two cars (LAYOUTS_BASE).
MULT_CAR_BASE = {2: 200, 4: 180, 5: 170, 6: 110, 7: 90, 8: 80, 9: 50, 10: 60,
                 15: 62.5, 20: 35, 25: 20, 50: 7.5, 75: 2.5, 100: 1.25, 200: 0.375}
# Free games and bought features: "higher multipliers more often".
MULT_FREE = {2: 150, 4: 120, 5: 130, 6: 100, 7: 90, 8: 90, 9: 70, 10: 90,
             15: 60, 20: 45, 25: 30, 50: 14, 75: 6, 100: 4, 200: 1.2}
# KILL reels: every line crosses every KILL reel it reaches and the multipliers ADD, so two reels of x50
# already multiply the whole board by 100. Kept mostly 2-10 with a thin tail.
MULT_KILL = {2: 300, 4: 160, 5: 150, 6: 100, 7: 90, 8: 70, 9: 50, 10: 50,
             15: 32, 20: 16, 25: 8, 50: 2.4, 75: 0.8, 100: 0.4, 200: 0.1}
# Four or five KILL reels turn (nearly) the whole board WILD: 19 lines of five WILDs are 190x before
# any multiplier. Those boards draw from a low table so the third and fourth extra board are a big
# win by themselves, not an automatic cap.
MULT_KILL_HI = {2: 600, 4: 200, 5: 120, 6: 40, 7: 20, 8: 10, 9: 5, 10: 5}
# Car inside the super free game: a little above the base table.
MULT_SUPER = {2: 220, 4: 130, 5: 130, 6: 90, 7: 80, 8: 80, 9: 60, 10: 70,
              15: 36, 20: 22, 25: 12, 50: 5, 75: 1.8, 100: 1, 200: 0.3}
# Bought cars (30x for one spin, two cars of at least three cells each).
MULT_BUY_CAR = dict(MULT_FREE)  # 30x for two cars (Stone 2026-11-23: 30x, not 60x): the free-game table returns about 34x raw
# Bought DUEL (60x for one spin, two VS).
MULT_BUY_VS = {2: 160, 4: 140, 5: 140, 6: 110, 7: 100, 8: 90, 9: 70, 10: 80,
               15: 90, 20: 60, 25: 36, 50: 14, 75: 5, 100: 3, 200: 0.8}
MULT_WINCAP = {100: 1, 200: 1}

# Drive length = cells the car covers (1 = lands on the bottom row, 5 = lands on the top row and
# covers the whole reel). The landing row follows from it: row = 5 - cells (0 == top).
DRIVE_BASE = {1: 26, 2: 24, 3: 22, 4: 16, 5: 12}
DRIVE_FREE = {1: 14, 2: 18, 3: 24, 4: 22, 5: 22}
DRIVE_SUPER = {1: 12, 2: 18, 3: 26, 4: 22, 5: 22}
DRIVE = {"base": DRIVE_BASE, "free": DRIVE_FREE, "super": DRIVE_SUPER}
# Bought cars (30x for one spin, two cars): at least three cells each.
DRIVE_BUY_CAR = {"base": {3: 40, 4: 32, 5: 28}, "free": DRIVE_FREE, "super": DRIVE_SUPER}
DRIVE_WINCAP = {"base": {5: 1}, "free": {5: 1}, "super": {5: 1}}


# HEAD TO HEAD is stronger than a car (Stone 2026-11-26: 「理論上強度是一般賽車圖騰<對決」, picked "the duel
# rarer and stronger"): a VS reel never shows x2 or x4, in every mode (the car keeps x2 and x4). In the base
# game the duel also gets its own table (it used MULT_LOW: x2 on about two thirds of the duels shown, mean
# 2.0x, while a car board averaged 4.5x). With design/targets.py (duel shown 1 in 30 at 5.5x, car 1 in 14
# at ~4.2x) the in-memory trial gave: duel plate median x7, car plate median x5.
DUEL_MIN = 5
MULT_VS_BASE = {5: 130, 6: 120, 7: 110, 8: 110, 9: 80, 10: 110,
                15: 95, 20: 60, 25: 38, 50: 13, 75: 4.5, 100: 2.2, 200: 0.7}


def from_x5(table):
    """A VS table: the same weights from x5 up (Stone 2026-11-26, see DUEL_MIN)."""
    return {k: v for k, v in table.items() if k >= DUEL_MIN}


def _ctx(base, free=None, kill=MULT_KILL, car=None, vs=None):
    """Multiplier weights per context: base board / free and super boards / extra board.
    `car` overrides the base-board table for cars only, `vs` for HEAD TO HEAD only; a VS reel never
    draws below DUEL_MIN. KILL (EXTRA LAP) keeps its own tables."""
    free = base if free is None else free
    return {"base": {CAR: base if car is None else car, VS: from_x5(base if vs is None else vs)},
            "free": {CAR: free, VS: from_x5(free)},
            "super": {CAR: MULT_SUPER if free is MULT_FREE else free, VS: from_x5(free)},
            "duel": {KILL: kill}, "duel_hi": {KILL: MULT_KILL_HI if kill is MULT_KILL else kill}}


MULTS = _ctx(MULT_LOW, MULT_FREE, car=MULT_CAR_BASE, vs=MULT_VS_BASE)
MULTS_WINCAP = _ctx(MULT_WINCAP, MULT_WINCAP, MULT_WINCAP)


class GameConfig(Config):
    """Hairpin Heat configuration."""

    _instance = None

    def __new__(cls):
        if cls._instance is None:
            cls._instance = super().__new__(cls)
        return cls._instance

    def __init__(self):
        super().__init__()
        self.game_id = "hairpin_heat"
        self.provider_number = 0
        self.working_name = "Hairpin Heat"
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
        self.special_symbols = {"wild": [WILD, CAR, VS, KILL], "scatter": [SCATTER]}

        self.car, self.vs, self.kill, self.scatter_name = CAR, VS, KILL, SCATTER
        self.multipliers = MULTIPLIERS
        self.max_cells = MAX_CELLS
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
            layouts_free={"VS4": 1, "VS5": 2, "CAR2": 1},
            layouts_super={"CAR2": 1},
            mults=MULTS_WINCAP, drive=DRIVE_WINCAP,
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
                    # Quotas only decide how many books of each kind are simulated; the published weights
                    # come from design/weigh_books.py. More feature books than the source game (4% / 1%):
                    # the volatility weighting leans on their tails.
                    self._dist("wincap", 0.001, force_layout="S4", **wincap_feature),
                    self._dist("superfreegame", 0.03, force_layout="S4", force_freegame=True),
                    self._dist("freegame", 0.08, force_layout="S3", force_freegame=True),
                    self._dist("0", 0.30, win_criteria=0.0),
                    self._dist("basegame", 0.589),
                ],
            ),
            # Bought cars: two CARs, each covering at least three cells, on the first board (one car alone
            # returns about 6x; two average about 70x before weighting: design/buy_variants in the SPEC).
            BetMode(
                name="buy_car",
                cost=30.0,
                rtp=0.9604,
                max_win=self.wincap,
                auto_close_disabled=False,
                is_feature=False,
                is_buybonus=True,
                distributions=[
                    self._dist(
                        "wincap", 0.001, force_layout="CAR2", min_cells=3,
                        base_reels="WCAP", mults=MULTS_WINCAP, drive=DRIVE_WINCAP,
                        force_wincap=True, win_criteria=self.wincap,
                    ),
                    self._dist("0", 0.05, force_layout="CAR2", min_cells=3, win_criteria=0.0,
                               mults=_ctx(MULT_BUY_CAR), drive=DRIVE_BUY_CAR),
                    self._dist("basegame", 0.949, force_layout="CAR2", min_cells=3,
                               mults=_ctx(MULT_BUY_CAR), drive=DRIVE_BUY_CAR),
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
        min_cells=1,
        layouts_base=LAYOUTS_BASE,
        layouts_free=LAYOUTS_FREE,
        layouts_super=LAYOUTS_SUPER,
        mults=None,
        drive=DRIVE,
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
            # a bought car covers at least this many cells on the first board
            "min_cells": min_cells,
            "layouts": {"base": layouts_base, "free": layouts_free, "super": layouts_super},
            "mult_weights": mults if mults is not None else MULTS,
            "drive_weights": drive,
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
