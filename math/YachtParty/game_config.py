"""Yacht Party (working name) - game configuration.

The book event contract is new-games/yacht-party/EVENTS.md; the rules are
new-games/yacht-party/SPEC.md §1. The rules and timing follow the reference
game; design/regress_reference.py replays the reference rounds through this
game's own round logic. Nothing from the reference game ships.

Board: 5 reels x 3 rows, 10 fixed lines (LINES), left to right from reel 1,
H1 pays from two of a kind, every other symbol from three. W (FREE GAME only)
substitutes for every paying symbol; the paying symbol of a line is its first
non-W cell (five W pay nothing, as in the reference).

Symbols (internal names = EVENTS.md):
    H1-H4, F, L1-L5   paying symbols (F carries a multiplier in the FREE GAME)
    S1   scatter -> FREE GAME      S2   scatter -> BONUS      (base game only)
    W    wild + collector, FREE GAME only

Base game
    The 5x3 window comes from the base strip (BR0, paying symbols only). The
    scatters are placed by the board builder, never on a strip: the count of
    each kind is drawn from its own table (SCATTER_COUNT), each scatter on a
    distinct reel (at most ONE scatter of either kind per reel), its row from
    SCATTER_ROWS. A kind is "paired" when exactly two of it show and neither is
    on row 2 (the bottom). Paired and no kind at 3 or more -> respin: every
    paired scatter moves down one row, every other scatter stays where it is,
    every other cell is redrawn (a reel without a scatter may show a new one,
    RESPIN_NEW per kind). Every board's lines pay. After the last board the
    card hook (CARD_HOOK_P) may turn one ordinary cell, on a reel without
    a scatter, into a kind that already shows two or more; lines use the board
    before the hook. S1 >= 3 -> FREE GAME (3/4/5 -> 10/15/20 spins); S2 >= 3
    -> BONUS. Both kinds at 3 or more cannot happen: it needs six scatters and
    a board holds at most five (one per reel).

FREE GAME
    Balloon prizes are drawn up front (presentation only in the front end):
    wildPlus (this FG spins the W-heavier strip FRW), guestPlus (one more F
    on every spin: a random ordinary cell becomes F), freeSpinsPlus2 (+2 spins),
    level2 (the W count starts at 4, i.e. x2 from the first spin), reelIn
    (reelIn at REEL_IN_P_PLUS instead of REEL_IN_P), end. Each prize at most
    once (six balloons, END among them).
    F multipliers 2 ... 5000 (FG_MULTS). Collect when W and F share the
    board: sum(F multipliers) x bet x level x (number of W). Level from the W
    collected BEFORE this spin: 0/4/8/12 -> x1/x2/x3/x10.
    At most one special per spin, decided after the stop:
        reelIn     F on the board and no W: one reel with no F is replaced by
                   three cells holding one W (no F is brought up or removed,
                   so fromSymbols/toSymbols stay plain names).
        spotlight  W on the board: 1-3 cells that are neither W nor F become F.
        fireworks  W on the board, rarer: 3-6 cells become F, multipliers from
                   the heavier table FIREWORKS_MULTS.
    Lines and collect use the board after the special. A FREE GAME that
    settles at 0 is redrawn, natural and bought alike (game_override.check_repeat).

BONUS (hold and respin; `freeSpinTrigger` totalFs 4 = the starting RESPINS)
    5 reels x 3 seats plus a booth under every reel. RESPINS 4, minus 1 at
    the start of every round, back to 4 when anything drops. A drop round:
    1-4 seats fill (BONUS_MULTS), then the champagne tower picks a reel: its
    seats and its booth are doubled (success if it had any), then every reel
    with three filled seats is collected into its booth (seats cleared).
    Settlement = the sum of the booths. A BONUS that settles at 0 is
    redrawn, natural and bought alike (game_override.check_repeat).

Win cap 20,000x (`wincap`): base game - the round stops; FREE GAME - checked
after every spin, BONUS - after every round; at the cap that spin's / the
settlement's winInfo entries are clamped in listing order, `wincap` is sent and
nothing else is played.

Bet modes
    base       cost 1
    ante       cost 1.5, both scatter kinds more often (ANTE_* tables); wins and
               win levels on the 1x bet
    Buy prices (Stone 2026-12-06: v1's 65 / 39 too low; 100 / 80 plus a third buy at 250). Every
    buy plays the same FREE GAME / BONUS rules; what the buy fixes is listed here and checked per
    book by design/check_books.py. The first board never respins and has no card hook.
    buy_fg         cost 100: the first board shows exactly four S1 -> 15 FREE GAMEs; the balloons
                   always hold +2 GAMES (17 spins); the other prizes are drawn as usual, except
                   MORE HOSTS (wildPlus), which a bought 100x FREE GAME never gives.
    buy_fg_deluxe  cost 250: the first board shows exactly five S1 -> 20 FREE GAMEs; the balloons
                   hold at least one prize (the natural prize draw without its "none" row).
    buy_bonus      cost 80: the first board shows exactly three S2; the first five BONUS rounds
                   always seat guests (from the sixth round on, drops as in the natural BONUS).

Stake compliance notes
  * No jackpots: every prize is a bet multiple; no ladder, no currency figures.
  * Max win 20,000x in every mode (`wincap` distributions, forced books).
  * Every paytable value is already a multiple of 0.1x (reference paytable).
"""

import os

from src.config.betmode import BetMode
from src.config.config import Config
from src.config.distributions import Distribution

HERE = os.path.dirname(os.path.abspath(__file__))

S1, S2 = "S1", "S2"
SCATTERS = (S1, S2)
FEATURE_OF = {S1: "FREE", S2: "BONUS"}
WILD = "W"
GUEST = "F"
PAYING = ("H1", "H2", "H3", "H4", "F", "L1", "L2", "L3", "L4", "L5")

# Reference paytable, x bet, 2/3/4/5 of a kind (0 = no pay). Unchanged: every value
# is already a multiple of 0.1x.
PAYTABLE = {
    "H1": (0.5, 5, 20, 200),
    "H2": (0, 3, 15, 100),
    "H3": (0, 2, 10, 50),
    "H4": (0, 2, 10, 50),
    "F": (0, 1, 5, 20),
    "L1": (0, 0.2, 2.5, 10),
    "L2": (0, 0.2, 2.5, 10),
    "L3": (0, 0.2, 1, 5),
    "L4": (0, 0.2, 1, 5),
    "L5": (0, 0.2, 1, 5),
}
# 10 fixed lines, one row per reel, row 0 = top (reference line table)
LINES = [
    [1, 1, 1, 1, 1], [0, 0, 0, 0, 0], [2, 2, 2, 2, 2], [1, 0, 0, 0, 1], [1, 2, 2, 2, 1],
    [2, 1, 0, 1, 2], [0, 1, 2, 1, 0], [2, 2, 1, 0, 0], [0, 0, 1, 2, 2], [2, 1, 1, 1, 0],
]

FG_SPINS = {3: 10, 4: 15, 5: 20}
LEVELS = {0: 1, 4: 2, 8: 3, 12: 10}          # W collected before the spin -> collect multiplier
FG_MULT_VALUES = (2, 5, 10, 15, 20, 25, 50, 100, 200, 500, 5000)
BONUS_RESPINS = 4
BONUS_MULT_VALUES = (1, 2, 3, 4, 5, 8, 10, 20, 50)
BALLOON_PRIZES = ("wildPlus", "guestPlus", "freeSpinsPlus2", "level2", "reelIn")

# ---------------------------------------------------------------------------
# Base game scatters (shaped by design/measure_raw.py probes; design/logs/probe_*.log)
# ---------------------------------------------------------------------------
# Count of each kind on the first board. Independent draws per kind; a pair of
# counts above five scatters in all is redrawn.
SCATTER_COUNT = {
    S1: {1: 0.25, 2: 0.080, 3: 0.0016, 4: 0.00025, 5: 0.00002},
    S2: {1: 0.24, 2: 0.080, 3: 0.0030, 4: 0.0004, 5: 0.00002},
}
# Row of a placed scatter (top, middle, bottom). A pair moves only when neither
# is on the bottom row.
SCATTER_ROWS = {0: 1.0, 1: 1.0, 2: 1.0}
# On a respin board: probability that a reel without a scatter shows a new one, per kind.
RESPIN_NEW = {S1: 0.050, S2: 0.080}
# Card hook after the last board, by the kind and its count before the hook.
# "S1_3"/"S1_4" upgrade a FREE GAME trigger (10 -> 15 -> 20 spins); "*_2" make one.
CARD_HOOK_P = {"S1_2": 0.015, "S2_2": 0.030, "S1_3": 0.15, "S1_4": 0.15}

# ante: both kinds more often. SPEC asks about twice the base trigger rates; at equal RTP and
# equal lines that needs the features to return 0.48 of the bet, and shaping C's features return
# about 0.77, so the raw tables aim at about 1.63x (game_optimization.ANTE_FACTOR; Stone accepted
# "about 1.7" on 2026-12-04).
ANTE_SCATTER_COUNT = {
    S1: {1: 0.27, 2: 0.095, 3: 0.0027, 4: 0.0004, 5: 0.00003},
    S2: {1: 0.26, 2: 0.095, 3: 0.0058, 4: 0.0006, 5: 0.00003},
}
ANTE_RESPIN_NEW = {S1: 0.062, S2: 0.106}
ANTE_CARD_HOOK_P = {"S1_2": 0.024, "S2_2": 0.048, "S1_3": 0.15, "S1_4": 0.15}

# ---------------------------------------------------------------------------
# FREE GAME
# ---------------------------------------------------------------------------
# F multipliers on the strips / guestPlus / spotlight (reference sample of 796 F:
# 2 x562, 5 x199, 10 x9, 15 x8, 20 x2, 25 x5, 50 x9, 500 x1, 5000 x1)
# Shaping C "levels first" (Stone 2026-12-04; options A/B/C in design/shapes.py and
# design/logs/probe_shapes_summary.log): more W (FR0 3 per reel, FRW 8) and fewer F (FG strip F
# weight 10) so the levels show (x3 ~11%, x10 ~1.7% of natural FGs); the 500/5000 weight holds a
# 500/5000 F collected in about 1 of 25 FGs (on the board about 1 of 7); 2-200 lean on 2 (mean 2.7).
FG_MULTS = {2: 700, 5: 130, 10: 7, 15: 4.5, 20: 3, 25: 2.5, 50: 2.5, 100: 1, 200: 0.4, 500: 6.3, 5000: 0.04}
# fireworks lean high: 38% of its F at 10+ (FG_MULTS: 4%), mean 11.6
FIREWORKS_MULTS = {2: 200, 5: 220, 10: 100, 15: 60, 20: 40, 25: 30, 50: 20, 100: 6, 200: 2, 500: 1.5, 5000: 0.03}
REEL_IN_P = 0.015         # per spin with F and no W
REEL_IN_P_PLUS = 0.10     # the same with the "reelIn" balloon prize
SPOTLIGHT_P = 0.13        # per spin with W (more W spins in C: still ~1 in 3 FGs)
FIREWORKS_P = 0.027       # per spin with W (checked first; at most one special; ~1 in 15 FGs)
SPOTLIGHT_CELLS = {1: 50, 2: 35, 3: 15}
FIREWORKS_CELLS = {3: 40, 4: 30, 5: 20, 6: 10}
# Balloon prizes: how many before END, then which (without repeats)
BALLOON_COUNT = {0: 45, 1: 35, 2: 15, 3: 4, 4: 1}
BALLOON_WEIGHTS = {"wildPlus": 12, "guestPlus": 28, "freeSpinsPlus2": 22, "level2": 30, "reelIn": 13}

FG = {
    "strips": "FR0", "strips_plus": "FRW", "mults": FG_MULTS, "fireworks_mults": FIREWORKS_MULTS,
    "reel_in_p": REEL_IN_P, "reel_in_p_plus": REEL_IN_P_PLUS, "spotlight_p": SPOTLIGHT_P,
    "fireworks_p": FIREWORKS_P, "spotlight_cells": SPOTLIGHT_CELLS, "fireworks_cells": FIREWORKS_CELLS,
    "balloon_count": BALLOON_COUNT, "balloon_weights": BALLOON_WEIGHTS,
}
# Max-win books: generous settings so a forced 20,000x book is found quickly.
FG_WINCAP = dict(FG, mults={2: 300, 5: 200, 10: 100, 50: 60, 500: 60, 5000: 40},
                 fireworks_mults={50: 50, 500: 30, 5000: 20}, spotlight_p=0.35, fireworks_p=0.2,
                 balloon_count={3: 1}, balloon_weights={"wildPlus": 1, "level2": 1, "freeSpinsPlus2": 1})

# ---------------------------------------------------------------------------
# BONUS
# ---------------------------------------------------------------------------
# Shaped 12-04 (design/logs/probe_shaping.log, probe_final.log). Every drop round brings a
# champagne tower that doubles a reel, so more drops raise the booth-collect rate AND the mean
# together (see the log).
BONUS_DROP_P = 0.24                     # a round drops anything (reference: 14 of 44 rounds)
BONUS_DROP_COUNT = {1: 5, 2: 15, 3: 30, 4: 50}    # seats per drop round (reference 4/5/4/4 of 17)
BONUS_MULTS = {1: 700, 2: 220, 3: 40, 4: 20, 5: 12, 8: 5, 10: 3, 20: 1, 50: 0.25}
BONUS = {"drop_p": BONUS_DROP_P, "drop_count": BONUS_DROP_COUNT, "mults": BONUS_MULTS}
BONUS_WINCAP = {"drop_p": 0.85, "drop_count": {2: 1, 3: 1, 4: 1}, "mults": {10: 1, 20: 1, 50: 2}}

BASE_SCATTER = {"count": SCATTER_COUNT, "rows": SCATTER_ROWS, "respin_new": RESPIN_NEW, "card_hook": CARD_HOOK_P}
ANTE_SCATTER = {"count": ANTE_SCATTER_COUNT, "rows": SCATTER_ROWS, "respin_new": ANTE_RESPIN_NEW,
                "card_hook": ANTE_CARD_HOOK_P}

# Buy prices (Stone 2026-12-06): v1 (math v1, 12-04) sold a natural three-S1 10-spin FG at 65x
# (mean 62.4x, median 18x) and a natural BONUS at 39x. Stone set 100 / 80 and a third buy at 250.
# Each buy is made richer with natural outcomes of the game (design/probe_buys.py,
# design/logs/probe_buys_1206*.log): the FG by more love letters (FG_SPINS) and fixed balloon
# prizes, the BONUS by seating rounds at its start. v1's files: library/_v1_backup_1206/.
BUY_FG_COST = 100.0
BUY_BONUS_COST = 80.0
BUY_FG_DELUXE_COST = 250.0
# love letters (S1) on the bought first board -> FG_SPINS
BUY_FG_TRIGGER = 4
BUY_FG_DELUXE_TRIGGER = 5
# buy_fg: +2 GAMES always (draw_balloons "balloon_fixed": 17 spins); the other balloons drawn as usual
# (BALLOON_COUNT, BALLOON_WEIGHTS) except MORE HOSTS (wildPlus), which only the natural and the deluxe FREE
# GAME can give. Why it is out: it was meant to keep the 100x buy less swingy than the 250x one.
# Raw probes: natural four-S1 balloons SD/cost 3.47 (100k) vs this design 2.72 (50k) vs the deluxe
# 2.91 (100k) (design/logs/probe_buys_1206_final100k.log, probe_buys_1206i.log). In the published
# 12-06 tables the gap did NOT hold: buy_fg 2.89 vs buy_fg_deluxe 2.76 (design/logs/buy_profile_
# published_1206.log); a handful of 10,000x+ books decide it. Without MORE HOSTS the level ladder still
# shows (published x3 23.2%, x10 2.0%). This buy's natural mean is 102.7x against a 95.95x fence, so
# design/natural_features.py tilts it down (above-mean factor 0.8835).
BUY_FG = dict(FG, balloon_fixed=("freeSpinsPlus2",),
              balloon_weights={k: w for k, w in BALLOON_WEIGHTS.items() if k != "wildPlus"})
# buy_fg_deluxe: at least one balloon prize = BALLOON_COUNT without its 0 row, weights as natural
BUY_FG_DELUXE = dict(FG, balloon_count={n: w for n, w in BALLOON_COUNT.items() if n > 0})
# buy_bonus: rounds 1-5 always drop (draw_bonus_round "sure_drops"), then BONUS_DROP_P as usual
BUY_BONUS_SURE_DROPS = 5
BUY_BONUS = dict(BONUS, sure_drops=BUY_BONUS_SURE_DROPS)
# Their forced 20,000x books keep each buy's guarantees on top of the generous FG_WINCAP / BONUS_WINCAP
# (FG_WINCAP's three prizes already satisfy the deluxe's "at least one"). base / ante keep
# FG_WINCAP / BONUS_WINCAP unchanged.
BUY_FG_WINCAP = dict(FG_WINCAP, balloon_fixed=BUY_FG["balloon_fixed"],
                     balloon_weights={k: w for k, w in FG_WINCAP["balloon_weights"].items() if k != "wildPlus"})
BUY_FG_DELUXE_WINCAP = FG_WINCAP
BUY_BONUS_WINCAP = dict(BONUS_WINCAP, sure_drops=BUY_BONUS_SURE_DROPS)


def _x100(table: dict) -> dict:
    return {sym: tuple(int(round(v * 100)) for v in pays) for sym, pays in table.items()}


class GameConfig(Config):
    """Yacht Party configuration."""

    _instance = None

    def __new__(cls):
        if cls._instance is None:
            cls._instance = super().__new__(cls)
        return cls._instance

    def __init__(self):
        super().__init__()
        self.game_id = "YachtParty"
        self.game_name = "YachtParty"
        self.provider_number = 0
        self.working_name = "Yacht Party"
        self.wincap = 20000.0
        self.win_type = "lines"
        # House band 96.00-96.10: base lowest, buys a little higher (set at the full run).
        self.rtp = 0.9602
        self.construct_paths()

        self.num_reels = 5
        self.num_rows = [3] * self.num_reels
        self.set_paytable(PAYTABLE)
        self.paylines = {index: list(line) for index, line in enumerate(LINES)}
        self.include_padding = False
        self.special_symbols = {"wild": [WILD], "scatter": list(SCATTERS), "multiplier": [GUEST]}

        self.scatters = SCATTERS
        self.feature_of = FEATURE_OF
        self.wild_name, self.guest_name = WILD, GUEST
        self.paying = PAYING
        self.fg_spins = FG_SPINS
        self.levels = LEVELS
        self.bonus_respins = BONUS_RESPINS
        self.win_levels = (25, 50, 100, 200)     # BIG / SUPER / MEGA / EPIC

        self.freespin_triggers = {self.basegame_type: dict(FG_SPINS), self.freegame_type: {}}
        self.anticipation_triggers = {self.basegame_type: 2, self.freegame_type: 99}

        # Base strip BR0 (paying symbols); FREE GAME strips FR0 and FRW (W-heavier, the
        # wildPlus prize). reels/make_reels.py writes them.
        self.reels = {name: self.read_reels_csv(os.path.join(self.reels_path, f"{name}.csv"))
                      for name in ("BR0", "FR0", "FRW")}
        self.padding_reels = {self.basegame_type: self.reels["BR0"], self.freegame_type: self.reels["FR0"]}

        self.buy_fg_cost = BUY_FG_COST
        self.buy_bonus_cost = BUY_BONUS_COST
        self.buy_fg_deluxe_cost = BUY_FG_DELUXE_COST
        cap = dict(force_wincap=True, win_criteria=self.wincap)
        self.bet_modes = [
            BetMode(
                name="base", cost=1.0, rtp=0.9602, max_win=self.wincap, auto_close_disabled=False,
                is_feature=True, is_buybonus=False,
                distributions=[
                    self._dist("wincap", 0.001, feature="FREE", trigger=S1, fg=FG_WINCAP, **cap),
                    self._dist("freegame", 0.1, feature="FREE"),
                    self._dist("bonus", 0.05, feature="BONUS"),
                    self._dist("0", 0.4, win_criteria=0.0),
                    self._dist("basegame", 0.449),
                ],
            ),
            BetMode(
                name="ante", cost=1.5, rtp=0.9603, max_win=self.wincap, auto_close_disabled=False,
                is_feature=True, is_buybonus=False,
                distributions=[
                    self._dist("wincap", 0.001, feature="FREE", trigger=S1, fg=FG_WINCAP, scatter=ANTE_SCATTER, **cap),
                    self._dist("freegame", 0.1, feature="FREE", scatter=ANTE_SCATTER),
                    self._dist("bonus", 0.05, feature="BONUS", scatter=ANTE_SCATTER),
                    self._dist("0", 0.4, win_criteria=0.0, scatter=ANTE_SCATTER),
                    self._dist("basegame", 0.449, scatter=ANTE_SCATTER),
                ],
            ),
            BetMode(
                name="buy_fg", cost=self.buy_fg_cost, rtp=0.9605, max_win=self.wincap, auto_close_disabled=False,
                is_feature=False, is_buybonus=True,
                distributions=[
                    self._dist("wincap", 0.001, feature="FREE", trigger=S1, trigger_count=BUY_FG_TRIGGER,
                               fg=BUY_FG_WINCAP, **cap),
                    self._dist("freegame", 0.999, feature="FREE", trigger=S1, trigger_count=BUY_FG_TRIGGER, fg=BUY_FG),
                ],
            ),
            BetMode(
                name="buy_bonus", cost=self.buy_bonus_cost, rtp=0.9605, max_win=self.wincap, auto_close_disabled=False,
                is_feature=False, is_buybonus=True,
                distributions=[
                    self._dist("wincap", 0.001, feature="BONUS", trigger=S2, bonus=BUY_BONUS_WINCAP, **cap),
                    self._dist("bonus", 0.999, feature="BONUS", trigger=S2, bonus=BUY_BONUS),
                ],
            ),
            # 2026-12-06 (Stone): the third buy, last so the earlier modes keep their order in every file
            BetMode(
                name="buy_fg_deluxe", cost=self.buy_fg_deluxe_cost, rtp=0.9607, max_win=self.wincap,
                auto_close_disabled=False, is_feature=False, is_buybonus=True,
                distributions=[
                    self._dist("wincap", 0.001, feature="FREE", trigger=S1, trigger_count=BUY_FG_DELUXE_TRIGGER,
                               fg=BUY_FG_DELUXE_WINCAP, **cap),
                    self._dist("freegame", 0.999, feature="FREE", trigger=S1, trigger_count=BUY_FG_DELUXE_TRIGGER,
                               fg=BUY_FG_DELUXE),
                ],
            ),
        ]

    # ----------------------------------------------------------------------
    def set_paytable(self, table: dict) -> None:
        """Install a paytable {symbol: (2, 3, 4, 5 of a kind)} in bet multiples; the
        round logic reads the x100 integer copy (`pay_x100`)."""
        self.pay_table = dict(table)
        self.pay_x100 = _x100(table)
        self.paytable = {(kind, sym): pays[kind - 2] for sym, pays in table.items()
                         for kind in (2, 3, 4, 5) if pays[kind - 2] > 0}

    def _dist(self, criteria, quota, feature=None, trigger=None, trigger_count=3, scatter=BASE_SCATTER, fg=FG,
              bonus=BONUS, force_wincap=False, win_criteria=None):
        conditions = {
            "reel_weights": {self.basegame_type: {"BR0": 1}, self.freegame_type: {fg["strips"]: 1}},
            # which feature the criteria needs: "FREE", "BONUS" or None (none may trigger)
            "feature": feature,
            # None = a natural base round; "S1"/"S2" = a forced first board with exactly
            # `trigger_count` of that kind (no respin, no hook): the buys and the max-win books
            "trigger": trigger,
            "trigger_count": trigger_count,
            "scatter": scatter,
            "fg": fg,
            "bonus": bonus,
            "force_wincap": force_wincap,
            "force_freegame": feature is not None,
        }
        if win_criteria is not None:
            return Distribution(criteria=criteria, quota=quota, win_criteria=win_criteria, conditions=conditions)
        return Distribution(criteria=criteria, quota=quota, conditions=conditions)

    def get_win_level(self, win_amount: float, winlevel_key: str = "standard") -> int:
        """1 regular, 2 BIG 25x, 3 SUPER 50x, 4 MEGA 100x, 5 EPIC 200x."""
        win_amount = round(win_amount, 2)
        return 1 + sum(1 for threshold in self.win_levels if win_amount >= threshold)
