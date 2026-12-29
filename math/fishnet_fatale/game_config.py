"""Fishnet Fatale (2026-12-13, Delft Tulips / Dragon Tide machine): 6 reels x 5 rows pay-anywhere
tumble with chip multipliers ("pearls" in the code).

Spec: new-games/fishnet-fatale/SPEC.md (machine from new-games/sea-dragon/SPEC.md; art original).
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
  * Modes (math v2, 2026-12-14, SPEC 3.1b / house-rules A10): base (1x); ante FRONT ROW (3x, BRB: more S,
    free game ~4x as often) and ante_vip VIP BOOTH (6x, BRV: free game ~every 15 spins), wins, big-win tiers
    and the cap on the 1x bet; matinee (50x buy, 10 free spins), bonus (100x buy, 15), super_bonus (200x buy,
    twice the chips, 15), gala (500x buy, 20 free spins, every chip 10x+), revue (1,000x buy: gala's 20 spins
    and 10x+ chips on FRS, twice the chips). Win cap 25,000x in every mode.
    v1 (12-13): ante was 1.25x on BRA; base / matinee / bonus / super_bonus / gala are unchanged in v2.
"""

import os
from src.config.config import Config
from src.config.distributions import Distribution
from src.config.betmode import BetMode

# pearl values the front end can draw (tier colours: <=8, <=25, <=50, <=500, 1000)
PEARL_VALUES = [2, 3, 4, 5, 6, 8, 10, 12, 15, 20, 25, 50, 100, 250, 500, 1000]
WINCAP = 25000.0


class GameConfig(Config):
    """Load all game specific parameters and elements"""

    _instance = None

    def __new__(cls):
        if cls._instance is None:
            cls._instance = super().__new__(cls)
        return cls._instance

    def __init__(self):
        super().__init__()
        self.game_id = "fishnet_fatale"
        self.game_name = "fishnet_fatale"
        self.provider_numer = 0
        self.working_name = "Fishnet Fatale"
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
        # Fishnet Fatale: the buy tiers differ in length (MATINEE 10, LATE SHOW / HEADLINER 15, MIDNIGHT GALA 20);
        # read by GameStateOverride.update_freespin_amount on the base-game trigger only
        self.fs_spins_by_mode = {"matinee": 10, "gala": 20, "revue": 20}
        self.anticipation_triggers = {
            self.basegame_type: min(self.freespin_triggers[self.basegame_type].keys()) - 1,
            self.freegame_type: min(self.freespin_triggers[self.freegame_type].keys()) - 1,
        }

        # FRS: FR0 with twice the gems, for the second buy tier (make_super_reels.py, math v2 2026-11-24)
        # math v2 (12-14): BRB / BRV = BR0 with more S for the 3x / 6x ante tiers (make_ante_reels.py); BRA (v1 ante) unused
        reels = {"BR0": "BR0.csv", "BRA": "BRA.csv", "FR0": "FR0.csv", "WCAP": "WCAP.csv", "FRS": "FRS.csv",
                 "BRB": "BRB.csv", "BRV": "BRV.csv"}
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
        # the MIDNIGHT GALA chip table, for the front end's rules and buy card (export_fe_extras.py); presentation only
        self.gala_values = sorted(super_pearls)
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
        # MIDNIGHT GALA promises every chip 10x+ (rules), so its wasted chips (presentation only) keep to 10x+ too
        dead_gala = {k: v for k, v in dead_pearls.items() if k >= 10}
        self.dead_pearls_by_mode["gala"] = {self.basegame_type: dead_gala, self.freegame_type: dead_gala}
        # ALL-STAR REVUE (v2) makes the same 10x+ promise
        self.dead_pearls_by_mode["revue"] = {self.basegame_type: dead_gala, self.freegame_type: dead_gala}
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

        # fs_quota: share of the simulated books that are free-game books (v1 0.1; the v2 ante tiers put 85-90% of
        # their RTP in the free game, so they simulate twice the free-game pool: 0.2, with 0 / basegame 0.35 / 0.45)
        def spin_mode(name, cost, rtp, base_reel, fs_quota=0.1, zero_quota=0.4, base_quota=0.5):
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
                    Distribution(criteria="freegame", quota=fs_quota,
                                 conditions=cond({**fs_reels, self.basegame_type: {base_reel: 1}}, True, scatters=trig)),
                    Distribution(criteria="0", quota=zero_quota, win_criteria=0.0, conditions=cond(reels_b, False)),
                    Distribution(criteria="basegame", quota=base_quota, conditions=cond(reels_b, False)),
                ],
            )

        # the second buy tier's free game runs on FRS (twice the gems); its wincap books too
        super_fs_reels = {self.basegame_type: {"BR0": 1}, self.freegame_type: {"FRS": 1}}
        super_cap_reels = {self.basegame_type: {"BR0": 1}, self.freegame_type: {"FRS": 1, "WCAP": 5}}

        gala_reel = os.environ.get("GALA_REELS", "FR0")
        gala_fs_reels = {self.basegame_type: {"BR0": 1}, self.freegame_type: {gala_reel: 1}}
        gala_cap_reels = {self.basegame_type: {"BR0": 1}, self.freegame_type: {gala_reel: 1, "WCAP": 5}}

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

        # prices from the 12-13 probe (probe_natural.sh, 10k books each, wincap books left out): natural averages
        # MATINEE 151x, LATE SHOW 287x, MIDNIGHT GALA 1,590x -> 50x / 100x / 500x, ~2.9-3.2x natural/price as
        # Delft (2.8). The 20-spin gala on twice the chips averaged 3,099x: too rich, so it runs on FR0.
        matinee_cost = float(os.environ.get("MATINEE_COST", 50.0))
        gala_cost = float(os.environ.get("GALA_COST", 500.0))
        # RTP rises with price (house-rules A1), all inside 96.00-96.10
        # math v2 (12-14, house-rules A10): ante 1.25x -> 3x on BRB, new ante_vip 6x on BRV, new revue 1,000x
        ante_quotas = dict(fs_quota=0.2, zero_quota=0.35, base_quota=0.45)
        self.bet_modes = [
            spin_mode("base", 1.0, 0.9603, "BR0"),
            spin_mode("ante", 3.0, 0.9604, "BRB", **ante_quotas),
            spin_mode("ante_vip", 6.0, 0.96045, "BRV", **ante_quotas),
            buy_mode("matinee", matinee_cost, 0.9605, free_pearls),
            buy_mode("bonus", 100.0, 0.9606, free_pearls),
            # Delft math v2: normal chip values, twice the chips (FRS)
            buy_mode("super_bonus", 200.0, 0.9607, free_pearls, fs=super_fs_reels, cap=super_cap_reels),
            # every chip 10x+ (Delft v1's super table), 20 spins; the trigger spin's chips too
            buy_mode("gala", gala_cost, 0.9608, super_pearls, base=super_pearls, fs=gala_fs_reels, cap=gala_cap_reels),
            # ALL-STAR REVUE (v2): MIDNIGHT GALA's content (20 spins, every chip 10x+, the trigger spin's too) on FRS,
            # HEADLINER's twice-the-chips strip; 12-13 probe natural average 3,099x -> 1,000x (natural/price 3.1)
            buy_mode("revue", 1000.0, 0.9609, super_pearls, base=super_pearls, fs=super_fs_reels, cap=super_cap_reels),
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
