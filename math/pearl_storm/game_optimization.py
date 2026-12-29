"""Set conditions/parameters for optimization program program"""

from game_config import WINCAP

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
                    "wincap": ConstructConditions(rtp=0.001, av_win=WINCAP, search_conditions=WINCAP).return_dict(),
                    "0": ConstructConditions(rtp=0, av_win=0, search_conditions=0).return_dict(),
                    "freegame": ConstructConditions(
                        rtp=0.46, hr=250, search_conditions={"symbol": "scatter"}
                    ).return_dict(),
                    "basegame": ConstructConditions(hr=3.8, rtp=0.4993).return_dict(),
                },
                # v2b: a smooth FG tail (300-1000x was thinner than 1000x+ with one x3 step at 1000)
                "scaling": scaling([("basegame", 3.0, (100.0, WINCAP)), ("freegame", 5.0, (300.0, 500.0)),
                                    ("freegame", 10.0, (500.0, 1000.0)),
                                    ("freegame", 18.0, (1000.0, WINCAP)), ("freegame", 0.6, (0.0, 40.0))]),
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
                    "wincap": ConstructConditions(rtp=0.001, av_win=WINCAP, search_conditions=WINCAP).return_dict(),
                    "0": ConstructConditions(rtp=0, av_win=0, search_conditions=0).return_dict(),
                    "freegame": ConstructConditions(
                        rtp=0.50, hr=190, search_conditions={"symbol": "scatter"}
                    ).return_dict(),
                    "basegame": ConstructConditions(hr=3.8, rtp=0.4594).return_dict(),
                },
                # v2b: a smooth FG tail (300-1000x was thinner than 1000x+ with one x3 step at 1000)
                "scaling": scaling([("basegame", 3.0, (100.0, WINCAP)), ("freegame", 5.0, (300.0, 500.0)),
                                    ("freegame", 10.0, (500.0, 1000.0)),
                                    ("freegame", 18.0, (1000.0, WINCAP)), ("freegame", 0.6, (0.0, 40.0))]),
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
                    "wincap": ConstructConditions(rtp=0.001, av_win=WINCAP, search_conditions=WINCAP).return_dict(),
                    "freegame": ConstructConditions(rtp=0.9596, hr="x").return_dict(),
                },
                "scaling": scaling([("freegame", 3.0, (1000.0, WINCAP)), ("freegame", 0.6, (0.0, 60.0))]),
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
                    "wincap": ConstructConditions(rtp=0.002, av_win=WINCAP, search_conditions=WINCAP).return_dict(),
                    "freegame": ConstructConditions(rtp=0.9588, hr="x").return_dict(),
                },
                "scaling": scaling([("freegame", 3.0, (2000.0, WINCAP)), ("freegame", 0.6, (0.0, 120.0))]),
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
