"""Optimization targets for Hairpin Heat.

House band 96.00-96.10, base lowest, buys rising with price:
    base 96.03 / buy_car (30x) 96.04 / buy_vs (60x) 96.05 / bonus (100x) 96.06 / super_bonus (200x) 96.08

Base slices (Stone 2026-11-13: free game about 1 in 200, super free game about 1 in 1,500):
    wincap         0.0010
    superfreegame  0.10 at 1 in 1,500  (average about 150x)
    freegame       0.30 at 1 in 200    (average about 60x)
    basegame       the rest (0.5593) at a 1 in 3.0 hit rate (about 1.68x per winning spin)

Raw (pre-optimizer) returns measured with design/measure_raw.py after the weights in game_config were
shaped to the reference sample: buy_car about 101%, buy_vs 94%, bonus 93%; base and super_bonus see
the notes in new-games/hairpin-heat/SPEC.md section 8.
"""

from optimization_program.optimization_config import (
    ConstructScaling,
    ConstructParameters,
    ConstructConditions,
    ConstructFenceBias,
    verify_optimization_input,
)

WINCAP_SLICE = 0.001
SFG_RTP, SFG_HR = 0.10, 1500
FG_RTP, FG_HR = 0.30, 200
BASEGAME_HR = 3.0
# share of bought single spins that pay nothing (VS off every winning line, a car off every line)
BUY_HR = {"buy_car": 1.08, "buy_vs": 1.22}


def _params(test_spins, test_weights):
    return ConstructParameters(
        num_show=5000, num_per_fence=10000, min_m2m=4, max_m2m=8, pmb_rtp=1.0, sim_trials=5000,
        test_spins=test_spins, test_weights=test_weights, score_type="rtp",
    ).return_dict()


class OptimizationSetup:
    """Optimization parameters for every Hairpin Heat bet mode."""

    def __init__(self, game_config):
        self.game_config = game_config
        wincaps = {bm.get_name(): bm.get_wincap() for bm in game_config.bet_modes}
        rtps = {bm.get_name(): bm.get_rtp() for bm in game_config.bet_modes}
        costs = {bm.get_name(): bm.get_cost() for bm in game_config.bet_modes}

        def tail(criteria):
            # keep the 5,000x+ return in check for the platform's tail-probability checks
            return [
                {"criteria": criteria, "scale_factor": 0.6, "win_range": (5000, 9999), "probability": 1.0},
                {"criteria": criteria, "scale_factor": 0.25, "win_range": (10000, 19999), "probability": 1.0},
            ]

        def wincap(mode):
            return ConstructConditions(rtp=WINCAP_SLICE, av_win=wincaps[mode], search_conditions=wincaps[mode]).return_dict()

        zero = ConstructConditions(rtp=0, av_win=0, search_conditions=0).return_dict()
        basegame_rtp = round(rtps["base"] - WINCAP_SLICE - SFG_RTP - FG_RTP, 5)
        params = {
            "base": {
                "conditions": {
                    "wincap": wincap("base"),
                    "0": zero,
                    "superfreegame": ConstructConditions(rtp=SFG_RTP, hr=SFG_HR, search_conditions={"symbol": "scatter_sfg"}).return_dict(),
                    "freegame": ConstructConditions(rtp=FG_RTP, hr=FG_HR, search_conditions={"symbol": "scatter_fg"}).return_dict(),
                    "basegame": ConstructConditions(hr=BASEGAME_HR, rtp=basegame_rtp).return_dict(),
                },
                "scaling": ConstructScaling(
                    [
                        {"criteria": "basegame", "scale_factor": 1.2, "win_range": (1, 2), "probability": 1.0},
                        {"criteria": "basegame", "scale_factor": 1.5, "win_range": (10, 25), "probability": 1.0},
                    ]
                    + tail("freegame") + tail("superfreegame")
                ).return_dict(),
                "parameters": _params([50, 100, 200], [0.3, 0.4, 0.3]),
                "distribution_bias": ConstructFenceBias(
                    applied_criteria=["basegame", "freegame"],
                    bias_ranges=[(1.0, 3.0), (30.0, 100.0)],
                    bias_weights=[0.7, 0.2],
                ).return_dict(),
            },
        }
        for mode in ("buy_car", "buy_vs"):
            main = round(rtps[mode] - WINCAP_SLICE, 5)
            params[mode] = {
                "conditions": {
                    "wincap": wincap(mode),
                    "0": zero,
                    "basegame": ConstructConditions(rtp=main, hr=BUY_HR[mode]).return_dict(),
                },
                "scaling": ConstructScaling(tail("basegame")).return_dict(),
                "parameters": _params([10, 20, 50], [0.6, 0.2, 0.2]),
            }
        for mode, criteria in (("bonus", "freegame"), ("super_bonus", "superfreegame")):
            params[mode] = {
                "conditions": {
                    "wincap": wincap(mode),
                    criteria: ConstructConditions(rtp=round(rtps[mode] - WINCAP_SLICE, 5), hr="x").return_dict(),
                },
                "scaling": ConstructScaling(tail(criteria)).return_dict(),
                "parameters": _params([10, 20, 50], [0.6, 0.2, 0.2]),
            }
        # ConstructConditions takes RTP in bet multiples of the mode's own cost
        self.game_config.opt_params = params
        verify_optimization_input(self.game_config, self.game_config.opt_params)
