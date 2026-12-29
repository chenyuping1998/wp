"""Set conditions/parameters for optimization program program"""

from game_config import WINCAP

# math v2 (Stone 2026-11-24 「起伏加大」大幅, sd ~35x bet; FS stays ~1/250): RTP moves from base-game wins
# into the free game and the cap, and weight inside each moves toward the big rounds
BASE_V3 = {
    "wincap": 0.003,
    "freegame": 0.53,
    "base_hr": 4.3,
    # Stake's 2-star limit caps ETL 40x (the RTP share paid by wins of 40x+) at 0.8, so the swing comes from the
    # free game's shape, not from more RTP in it: more of its small endings (<40x, outside ETL 40x) and far more
    # 1000x+ ones
    "scaling": [("basegame", 5.0, (100.0, WINCAP)), ("freegame", 2.0, (0.0, 40.0)), ("freegame", 5.0, (300.0, 500.0)),
                ("freegame", 15.0, (500.0, 1000.0)), ("freegame", 100.0, (1000.0, 3000.0)), ("freegame", 220.0, (3000.0, WINCAP))],
}
# ante: same shape as base; the ante triggers the free game more often (~1/190), so a bit more RTP sits there
ANTE_V3 = {
    "wincap": 0.003,
    "freegame": 0.49,
    "base_hr": 4.3,
    "scaling": BASE_V3["scaling"],
}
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
                        rtp=BASE_V3["freegame"], hr=250, search_conditions={"symbol": "scatter"}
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
            "ante": {
                "conditions": {
                    "wincap": ConstructConditions(rtp=ANTE_V3["wincap"], av_win=WINCAP, search_conditions=WINCAP).return_dict(),
                    "0": ConstructConditions(rtp=0, av_win=0, search_conditions=0).return_dict(),
                    "freegame": ConstructConditions(
                        rtp=ANTE_V3["freegame"], hr=190, search_conditions={"symbol": "scatter"}
                    ).return_dict(),
                    "basegame": ConstructConditions(hr=ANTE_V3["base_hr"], rtp=round(0.9604 - ANTE_V3["freegame"] - ANTE_V3["wincap"], 4)).return_dict(),
                },
                # math v2 (Stone 11-24 「起伏加大」): see ANTE_V3
                "scaling": scaling(ANTE_V3["scaling"]),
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
                    "freegame": ConstructConditions(rtp=round(0.9608 - SUPER_V3["wincap"], 4), hr="x").return_dict(),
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
        }

        verify_optimization_input(self.game_config, self.game_config.opt_params)
