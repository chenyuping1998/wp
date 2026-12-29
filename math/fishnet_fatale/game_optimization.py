"""Set conditions/parameters for optimization program program"""

from game_config import WINCAP

# Fishnet Fatale v1 (2026-12-13, SPEC 3.1): Delft math v2's shape (sd ~35x bet), but the free game every ~140
# base spins instead of ~250 (house-rules A9: FS within 150, keep the per-spin chance of the big rounds). A
# shorter cycle pays a smaller average free game, so the tail scaling below carries the big rounds.
FS_HR_BASE = 140
# math v2 (12-14, SPEC 3.1b, house-rules A10): FRONT ROW 3x / VIP BOOTH 6x. Budget per spin on the 1x bet:
# cost x RTP = base-game return + FS mean / FS period + cap. The base-game return stays base's (0.3573x, so a
# priced-up spin looks like a 1x spin), the cap keeps 0.3% of RTP (same cap chance per unit staked as base), and
# the rest is the free game: 3x -> 0.838 every 34 spins (mean ~85x), 6x -> 0.898 every 15 (mean ~81x; base 84x).
FS_HR_ANTE = 34   # v1: 106 at 1.25x
FS_HR_VIP = 15
BASE_RETURN = 0.3573  # base's basegame criteria RTP (0.9603 - 0.60 - 0.003), per 1x spin
BASE_V3 = {
    "wincap": 0.003,
    "freegame": 0.60,
    "base_hr": 4.3,
    # Stake's 2-star limit caps ETL 40x (the RTP share paid by wins of 40x+) at 0.8, so the swing comes from the
    # free game's shape, not from more RTP in it: more of its small endings (<40x, outside ETL 40x) and far more
    # 1000x+ ones
    "scaling": [("basegame", 5.0, (100.0, WINCAP)), ("freegame", 2.0, (0.0, 40.0)), ("freegame", 5.0, (300.0, 500.0)),
                ("freegame", 15.0, (500.0, 1000.0)), ("freegame", 100.0, (1000.0, 3000.0)), ("freegame", 220.0, (3000.0, WINCAP))],
}
# ante tiers: base's shape (same tail scaling, so each free game looks like base's), more often
ANTE_COST, VIP_COST = 3.0, 6.0
ANTE_RTP, VIP_RTP = 0.9604, 0.96045
ANTE_V3 = {
    "wincap": 0.003,
    "basegame": round(BASE_RETURN / ANTE_COST, 5),
    "base_hr": 4.3,
    "scaling": BASE_V3["scaling"],
}
ANTE_V3["freegame"] = round(ANTE_RTP - ANTE_V3["wincap"] - ANTE_V3["basegame"], 5)
VIP_V1 = {
    "wincap": 0.003,
    "basegame": round(BASE_RETURN / VIP_COST, 5),
    "base_hr": 4.3,
    "scaling": BASE_V3["scaling"],
}
VIP_V1["freegame"] = round(VIP_RTP - VIP_V1["wincap"] - VIP_V1["basegame"], 5)
# the optimizer scores candidate tables on short sessions (base: 50/100/200 spins, ~0.4-1.4 free games each). At a free
# game every 15 spins those sessions hold 3-13 free games and the scoring squeezes the free game into a lump
# (12-14 full pool, three runs: 500x+ endings 1 in 18 free games vs base's 1 in 88, 3,000x+ 1 in 1,400-2,000 vs 328).
# VIP sessions are scaled to hold as many free games as base's: 5/10/20 spins; FRONT ROW (a free game every 34) the
# same way, 12/24/48 (its 50/100/200 run gave 76% of the free-game RTP from 120x+ endings, base's free game 60%).
VIP_TEST_SPINS = (5, 10, 20)
ANTE_TEST_SPINS = (12, 24, 48)
# buys (cost 100x / 200x): fewer small endings, more 1000x+ and cap rounds
BONUS_V3 = {
    "wincap": 0.002,
    "scaling": [("freegame", 0.4, (0.0, 60.0)), ("freegame", 6.0, (1000.0, 3000.0)), ("freegame", 30.0, (3000.0, WINCAP))],
}
SUPER_V3 = {
    "wincap": 0.003,
    "scaling": [("freegame", 0.4, (0.0, 120.0)), ("freegame", 6.0, (2000.0, 5000.0)), ("freegame", 30.0, (5000.0, WINCAP))],
}

# the super buy's fence bias sits around its cost (200), as bonus does around 100
SUPER_BIAS_LO, SUPER_BIAS_HI = 160.0, 300.0

# Fishnet Fatale buy tiers, same shape per cost as bonus / super: fewer endings under 0.6x cost, x6 at 10-25x cost,
# x30 beyond 25x cost; fence bias 0.8-1.5x cost. MATINEE 50x (10 spins), MIDNIGHT GALA 500x (20 spins, chips 10x+).
MATINEE_COST = 50.0
GALA_COST = 500.0
MATINEE_V1 = {
    "wincap": 0.002,
    "scaling": [("freegame", 0.4, (0.0, 30.0)), ("freegame", 6.0, (500.0, 1250.0)), ("freegame", 30.0, (1250.0, WINCAP))],
}
GALA_V1 = {
    "wincap": 0.003,
    "scaling": [("freegame", 0.4, (0.0, 300.0)), ("freegame", 6.0, (5000.0, 12500.0)), ("freegame", 30.0, (12500.0, WINCAP))],
}
# ALL-STAR REVUE 1,000x (v2): every buy's bands in cost multiples (x0.4 under 0.6x cost, x6 from 10x cost); at 1,000x
# the "25x cost" edge is the cap itself, so there is no x30 band. Cap 0.3% of RTP as gala -> 1 in ~8,300 buys.
# 12-14 10k probe: this "flat" shape (half the buys get 0.5x the price back, ~37% the price) vs heavier tail rows
# (x3.5-x10 from 5,000x) that flip the optimizer into a lottery shape (~9 in 10 buys under the price); the optimizer
# is not reproducible run to run, so the shape is judged on the 50k pool (SPEC 3.1b).
REVUE_COST, REVUE_RTP = 1000.0, 0.9609
REVUE_V1 = {
    "wincap": 0.003,
    "scaling": [("freegame", 0.4, (0.0, 600.0)), ("freegame", 6.0, (10000.0, WINCAP))],
}

from optimization_program.optimization_config import (
    ConstructScaling,
    ConstructParameters,
    ConstructFenceBias,
    ConstructConditions,
    verify_optimization_input,
)


def scaling(rows):
    """v2 (Stone 11-10 「這款起伏做大一點」, the larger option): weight moves toward the big rounds
    (x scale_factor inside win_range, in bet multiples) and away from the small ones."""
    return ConstructScaling(
        [dict(criteria=c, scale_factor=f, win_range=r, probability=1.0) for c, f, r in rows]
    ).return_dict()


def spin_params(v, rtp, fs_hr, test_spins=(50, 100, 200)):
    """Optimizer setup of a priced-up spin mode (v2 ante tiers): base's parameters and fence bias, the tier's budget."""
    assert round(v["wincap"] + v["basegame"] + v["freegame"], 5) == round(rtp, 5)
    return {
        "conditions": {
            "wincap": ConstructConditions(rtp=v["wincap"], av_win=WINCAP, search_conditions=WINCAP).return_dict(),
            "0": ConstructConditions(rtp=0, av_win=0, search_conditions=0).return_dict(),
            "freegame": ConstructConditions(rtp=v["freegame"], hr=fs_hr, search_conditions={"symbol": "scatter"}).return_dict(),
            "basegame": ConstructConditions(hr=v["base_hr"], rtp=v["basegame"]).return_dict(),
        },
        "scaling": scaling(v["scaling"]),
        "parameters": ConstructParameters(
            num_show=5000,
            num_per_fence=10000,
            min_m2m=4,
            max_m2m=8,
            pmb_rtp=1.0,
            sim_trials=5000,
            test_spins=list(test_spins),
            test_weights=[0.3, 0.4, 0.3],
            score_type="rtp",
            max_trial_dist=15,
        ).return_dict(),
        "distribution_bias": ConstructFenceBias(
            applied_criteria=["basegame"],
            bias_ranges=[(3.0, 8.0)],
            bias_weights=[0.5],
        ).return_dict(),
    }


class OptimizationSetup:
    """Handle all game mode optimization parameters."""

    def __init__(self, game_config):
        self.game_config = game_config
        self.game_config.opt_params = {
            "base": {
                "conditions": {
                    "wincap": ConstructConditions(rtp=BASE_V3["wincap"], av_win=WINCAP, search_conditions=WINCAP).return_dict(),
                    "0": ConstructConditions(rtp=0, av_win=0, search_conditions=0).return_dict(),
                    "freegame": ConstructConditions(
                        rtp=BASE_V3["freegame"], hr=FS_HR_BASE, search_conditions={"symbol": "scatter"}
                    ).return_dict(),
                    "basegame": ConstructConditions(hr=BASE_V3["base_hr"], rtp=round(0.9603 - BASE_V3["freegame"] - BASE_V3["wincap"], 4)).return_dict(),
                },
                # math v2 (Stone 11-24 「起伏加大」, sd ~35): see BASE_V3
                "scaling": scaling(BASE_V3["scaling"]),
                "parameters": ConstructParameters(
                    num_show=5000,
                    num_per_fence=10000,
                    min_m2m=4,
                    max_m2m=8,
                    pmb_rtp=1.0,
                    sim_trials=5000,
                    test_spins=[50, 100, 200],
                    test_weights=[0.3, 0.4, 0.3],
                    score_type="rtp",
                    max_trial_dist=15,
                ).return_dict(),
                "distribution_bias": ConstructFenceBias(
                    applied_criteria=["basegame"],
                    bias_ranges=[(3.0, 8.0)],
                    bias_weights=[0.5],
                ).return_dict(),
            },
            "ante": spin_params(ANTE_V3, ANTE_RTP, FS_HR_ANTE, test_spins=ANTE_TEST_SPINS),
            "ante_vip": spin_params(VIP_V1, VIP_RTP, FS_HR_VIP, test_spins=VIP_TEST_SPINS),
            "matinee": {
                "conditions": {
                    "wincap": ConstructConditions(rtp=MATINEE_V1["wincap"], av_win=WINCAP, search_conditions=WINCAP).return_dict(),
                    "freegame": ConstructConditions(rtp=round(0.9605 - MATINEE_V1["wincap"], 4), hr="x").return_dict(),
                },
                # MATINEE (10 spins): see MATINEE_V1
                "scaling": scaling(MATINEE_V1["scaling"]),
                "parameters": ConstructParameters(
                    num_show=5000,
                    num_per_fence=10000,
                    min_m2m=4,
                    max_m2m=8,
                    pmb_rtp=1.0,
                    sim_trials=5000,
                    test_spins=[10, 20, 50],
                    test_weights=[0.6, 0.2, 0.2],
                    score_type="rtp",
                    max_trial_dist=15,
                ).return_dict(),
                "distribution_bias": ConstructFenceBias(
                    applied_criteria=["freegame"],
                    bias_ranges=[(MATINEE_COST * 0.8, MATINEE_COST * 1.5)],
                    bias_weights=[0.1],
                ).return_dict(),
            },
            "bonus": {
                "conditions": {
                    "wincap": ConstructConditions(rtp=BONUS_V3["wincap"], av_win=WINCAP, search_conditions=WINCAP).return_dict(),
                    "freegame": ConstructConditions(rtp=round(0.9606 - BONUS_V3["wincap"], 4), hr="x").return_dict(),
                },
                # math v2 (Stone 11-24 「起伏加大」): see BONUS_V3
                "scaling": scaling(BONUS_V3["scaling"]),
                "parameters": ConstructParameters(
                    num_show=5000,
                    num_per_fence=10000,
                    min_m2m=4,
                    max_m2m=8,
                    pmb_rtp=1.0,
                    sim_trials=5000,
                    test_spins=[10, 20, 50],
                    test_weights=[0.6, 0.2, 0.2],
                    score_type="rtp",
                    max_trial_dist=15,
                ).return_dict(),
                "distribution_bias": ConstructFenceBias(
                    applied_criteria=["freegame"],
                    bias_ranges=[(80.0, 150.0)],
                    bias_weights=[0.1],
                ).return_dict(),
            },
            "super_bonus": {
                "conditions": {
                    "wincap": ConstructConditions(rtp=SUPER_V3["wincap"], av_win=WINCAP, search_conditions=WINCAP).return_dict(),
                    "freegame": ConstructConditions(rtp=round(0.9607 - SUPER_V3["wincap"], 4), hr="x").return_dict(),
                },
                # math v2 (Stone 11-24 「起伏加大」; the tier drops twice the gems since v2): see SUPER_V3
                "scaling": scaling(SUPER_V3["scaling"]),
                "parameters": ConstructParameters(
                    num_show=5000,
                    num_per_fence=10000,
                    min_m2m=4,
                    max_m2m=8,
                    pmb_rtp=1.0,
                    sim_trials=5000,
                    test_spins=[10, 20, 50],
                    test_weights=[0.6, 0.2, 0.2],
                    score_type="rtp",
                    max_trial_dist=15,
                ).return_dict(),
                "distribution_bias": ConstructFenceBias(
                    applied_criteria=["freegame"],
                    bias_ranges=[(SUPER_BIAS_LO, SUPER_BIAS_HI)],
                    bias_weights=[0.1],
                ).return_dict(),
            },
            "gala": {
                "conditions": {
                    "wincap": ConstructConditions(rtp=GALA_V1["wincap"], av_win=WINCAP, search_conditions=WINCAP).return_dict(),
                    "freegame": ConstructConditions(rtp=round(0.9608 - GALA_V1["wincap"], 4), hr="x").return_dict(),
                },
                # MIDNIGHT GALA (20 spins, chips 10x+): see GALA_V1
                "scaling": scaling(GALA_V1["scaling"]),
                "parameters": ConstructParameters(
                    num_show=5000,
                    num_per_fence=10000,
                    min_m2m=4,
                    max_m2m=8,
                    pmb_rtp=1.0,
                    sim_trials=5000,
                    test_spins=[10, 20, 50],
                    test_weights=[0.6, 0.2, 0.2],
                    score_type="rtp",
                    max_trial_dist=15,
                ).return_dict(),
                "distribution_bias": ConstructFenceBias(
                    applied_criteria=["freegame"],
                    bias_ranges=[(GALA_COST * 0.8, GALA_COST * 1.5)],
                    bias_weights=[0.1],
                ).return_dict(),
            },
            "revue": {
                "conditions": {
                    "wincap": ConstructConditions(rtp=REVUE_V1["wincap"], av_win=WINCAP, search_conditions=WINCAP).return_dict(),
                    "freegame": ConstructConditions(rtp=round(REVUE_RTP - REVUE_V1["wincap"], 5), hr="x").return_dict(),
                },
                # ALL-STAR REVUE (20 spins, chips 10x+, FRS): see REVUE_V1
                "scaling": scaling(REVUE_V1["scaling"]),
                "parameters": ConstructParameters(
                    num_show=5000,
                    num_per_fence=10000,
                    min_m2m=4,
                    max_m2m=8,
                    pmb_rtp=1.0,
                    sim_trials=5000,
                    test_spins=[10, 20, 50],
                    test_weights=[0.6, 0.2, 0.2],
                    score_type="rtp",
                    max_trial_dist=15,
                ).return_dict(),
                "distribution_bias": ConstructFenceBias(
                    applied_criteria=["freegame"],
                    bias_ranges=[(REVUE_COST * 0.8, REVUE_COST * 1.5)],
                    bias_weights=[0.1],
                ).return_dict(),
            },
        }

        verify_optimization_input(self.game_config, self.game_config.opt_params)
