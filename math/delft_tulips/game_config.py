"""Dragon Tide: 6 reels x 5 rows pay-anywhere tumble with dragon-pearl multipliers.

Spec: new-games/sea-dragon/SPEC.md (rules and rhythm of the reference game; art original).
  * 8+ of a symbol anywhere pays (8-9 / 10-11 / 12+); winners clear and the board tumbles.
  * Pearls (M) are board symbols: they land with the reveal or with a refill, never clear,
    and carry a multiplier (2..1000). Any number may sit on a board; their values add up.
  * When the tumbling ends and the spin had a TUMBLE win:
      base game  -> tumble win x (sum of pearls on the board)
      free game  -> the pearls' sum joins TOTAL (starts at 0, never resets),
                    tumble win x TOTAL
    A spin with pearls but no tumble win (nothing, or scatter pay only) multiplies nothing
    and TOTAL does not move (Stone 11-05 / reference server 11-06).
  * 4 / 5 / 6+ S pay 3x / 5x / 100x on the final board, never multiplied.
    Base 4+ S -> 15 free spins; free game 3+ S -> +5.
  * Modes: base (1x), ante (1.25x, more S; wins and big-win tiers on the 1x bet),
    bonus (100x buy), super_bonus (200x buy, higher pearls). Win cap 20,000x.
"""

import os
from src.config.config import Config
from src.config.distributions import Distribution
from src.config.betmode import BetMode

# pearl values the front end can draw (tier colours: <=8, <=25, <=50, <=500, 1000)
PEARL_VALUES = [2, 3, 4, 5, 6, 8, 10, 12, 15, 20, 25, 50, 100, 250, 500, 1000]
WINCAP = 20000.0


class GameConfig(Config):
    """Load all game specific parameters and elements"""

    _instance = None

    def __new__(cls):
        if cls._instance is None:
            cls._instance = super().__new__(cls)
        return cls._instance

    def __init__(self):
        super().__init__()
        self.game_id = "delft_tulips"
        self.game_name = "delft_tulips"
        self.provider_numer = 0
        self.working_name = "Obsidian Sun"
        self.wincap = WINCAP
        self.win_type = "scatter"
        self.rtp = 0.9603
        self.construct_paths()

        self.num_reels = 6
        self.num_rows = [5] * self.num_reels

        t1, t2, t3 = (8, 9), (10, 11), (12, 30)
        pays = {
            "H1": (10.0, 25.0, 50.0),
            "H2": (2.5, 10.0, 25.0),
            "H3": (2.0, 5.0, 15.0),
            "H4": (1.5, 2.0, 12.0),
            "L1": (1.0, 1.5, 10.0),
            "L2": (0.8, 1.2, 8.0),
            "L3": (0.5, 1.0, 5.0),
            "L4": (0.4, 0.9, 4.0),
            "L5": (0.2, 0.7, 2.0),  # reference 0.25/0.75; Stake needs 0.1x steps (Stone 11-08)
        }
        pay_group = {}
        for sym, (a, b, c) in pays.items():
            pay_group[(t1, sym)] = a
            pay_group[(t2, sym)] = b
            pay_group[(t3, sym)] = c
        self.paytable = self.convert_range_table(pay_group)

        self.include_padding = True
        self.special_symbols = {"wild": [], "scatter": ["S"], "multiplier": ["M"]}

        # S pay by count on the final board (6+ pays as 6); never multiplied
        self.scatter_pays = {4: 3.0, 5: 5.0, 6: 100.0}

        self.freespin_triggers = {
            self.basegame_type: {n: 15 for n in range(4, 31)},
            self.freegame_type: {n: 5 for n in range(3, 31)},
        }
        self.anticipation_triggers = {
            self.basegame_type: min(self.freespin_triggers[self.basegame_type].keys()) - 1,
            self.freegame_type: min(self.freespin_triggers[self.freegame_type].keys()) - 1,
        }

        # FRS: FR0 with twice the gems, for the second buy tier (make_super_reels.py, math v2 2026-11-24)
        reels = {"BR0": "BR0.csv", "BRA": "BRA.csv", "FR0": "FR0.csv", "WCAP": "WCAP.csv", "FRS": "FRS.csv"}
        self.reels = {}
        for r, f in reels.items():
            self.reels[r] = self.read_reels_csv(os.path.join(self.reels_path, f))

        self.padding_reels[self.basegame_type] = self.reels["BR0"]
        self.padding_reels[self.freegame_type] = self.reels["FR0"]
        self.pearl_values = PEARL_VALUES

        # Pearl values. Low pearls dominate; 100+ shake the board.
        # v2 (Stone 11-10 「這款起伏做大一點」, the larger option): the 100+ tail is about three
        # times as likely as v1, so big rounds come from big pearls; the optimizer pays for it
        # with fewer small wins.
        base_pearls = {2: 300, 3: 220, 4: 150, 5: 120, 6: 80, 8: 60, 10: 45, 12: 30, 15: 22, 20: 15,
                       25: 10, 50: 6, 100: 6, 250: 2.4, 500: 1.0, 1000: 0.35}
        free_pearls = {2: 300, 3: 220, 4: 150, 5: 120, 6: 80, 8: 60, 10: 45, 12: 30, 15: 22, 20: 15,
                       25: 10, 50: 6, 100: 5, 250: 2.0, 500: 0.8, 1000: 0.3}
        super_pearls = {10: 120, 12: 80, 15: 60, 20: 40, 25: 30, 50: 14, 100: 10, 250: 4, 500: 1.5, 1000: 0.5}
        # A spin whose pearls multiply nothing (no tumble win) shows them anyway: redraw them big
        # (Stone 11-10 「常看到大球但空丟沒關係」). A wasted pearl pays nothing and, in the free game,
        # does not join TOTAL, so this moves no money.
        # v2 (= Dragon Tide math v4, Stone 11-16 「空丟大球的比率有點太高」, picked "every ~30 spins"): x100+ is
        # one fifth of these (v1: half, a wasted x100+ every ~12 base spins); the x100+ weights are x0.25.
        # The published books were re-drawn to this table (repaint_wasted_pearls.py; same seeds as Dragon Tide).
        DEAD_HIGH = {100: 20, 250: 11.25, 500: 5.5, 1000: 2}
        dead_pearls = {2: 40, 3: 30, 5: 20, 8: 15, 10: 12, 15: 10, 20: 8, 25: 8, 50: 12, **DEAD_HIGH}
        self.dead_pearls = {self.basegame_type: dead_pearls, self.freegame_type: dead_pearls}
        # math v2 (Stone 2026-11-24): the second buy tier no longer promises 10x+ pearls (it drops twice as
        # many instead), so its wasted pearls use the normal table like every other mode
        self.dead_pearls_by_mode = {}
        cap_pearls = {50: 20, 100: 20, 250: 10, 500: 6, 1000: 2}

        def cond(reel_weights, force_freegame, force_wincap=False, base=base_pearls, free=free_pearls, scatters=None):
            c = {
                "reel_weights": reel_weights,
                "mult_values": {self.basegame_type: base, self.freegame_type: free},
                "force_wincap": force_wincap,
                "force_freegame": force_freegame,
            }
            if scatters:
                c["scatter_triggers"] = scatters
            return c

        trig = {4: 20, 5: 3}
        fs_reels = {self.basegame_type: {"BR0": 1}, self.freegame_type: {"FR0": 1}}
        cap_reels = {self.basegame_type: {"BR0": 1}, self.freegame_type: {"FR0": 1, "WCAP": 5}}

        def spin_mode(name, cost, rtp, base_reel):
            reels_b = {self.basegame_type: {base_reel: 1}}
            return BetMode(
                name=name,
                cost=cost,
                rtp=rtp,
                max_win=WINCAP,
                auto_close_disabled=False,
                is_feature=True,
                is_buybonus=False,
                distributions=[
                    Distribution(criteria="wincap", quota=0.001, win_criteria=WINCAP,
                                 conditions=cond({**cap_reels, self.basegame_type: {base_reel: 1}}, True, True,
                                                 free=cap_pearls, scatters=trig)),
                    Distribution(criteria="freegame", quota=0.1,
                                 conditions=cond({**fs_reels, self.basegame_type: {base_reel: 1}}, True, scatters=trig)),
                    Distribution(criteria="0", quota=0.4, win_criteria=0.0, conditions=cond(reels_b, False)),
                    Distribution(criteria="basegame", quota=0.5, conditions=cond(reels_b, False)),
                ],
            )

        # the second buy tier's free game runs on FRS (twice the gems); its wincap books too
        super_fs_reels = {self.basegame_type: {"BR0": 1}, self.freegame_type: {"FRS": 1}}
        super_cap_reels = {self.basegame_type: {"BR0": 1}, self.freegame_type: {"FRS": 1, "WCAP": 5}}

        def buy_mode(name, cost, rtp, free, base=base_pearls, fs=fs_reels, cap=cap_reels):
            return BetMode(
                name=name,
                cost=cost,
                rtp=rtp,
                max_win=WINCAP,
                auto_close_disabled=False,
                is_feature=False,
                is_buybonus=True,
                distributions=[
                    Distribution(criteria="wincap", quota=0.002, win_criteria=WINCAP,
                                 conditions=cond(cap, True, True, base=base, free=cap_pearls, scatters=trig)),
                    Distribution(criteria="freegame", quota=0.998,
                                 conditions=cond(fs, True, base=base, free=free, scatters=trig)),
                ],
            )

        self.bet_modes = [
            spin_mode("base", 1.0, 0.9603, "BR0"),
            spin_mode("ante", 1.25, 0.9604, "BRA"),
            buy_mode("bonus", 100.0, 0.9606, free_pearls),
            # math v2 (Stone 2026-11-24 「第二檔改成丟球機率提升」, 2x): normal pearl values, twice the gems (FRS)
            buy_mode("super_bonus", 200.0, 0.9608, free_pearls, fs=super_fs_reels, cap=super_cap_reels),
        ]

    def get_win_level(self, win_amount: float, winlevel_key: str) -> int:
        """Reference-game tiers on the 1x bet: setWin 1 normal / 2 BIG 25+ / 3 SUPER 50+ /
        4 MEGA 100+ / 5 EPIC 200+; freeSpinEnd 2 when the free game won 50x+, else 1."""
        if winlevel_key == "endFeature":
            return 2 if win_amount >= 50 else 1
        for level, low in ((5, 200), (4, 100), (3, 50), (2, 25)):
            if win_amount >= low:
                return level
        return 1
