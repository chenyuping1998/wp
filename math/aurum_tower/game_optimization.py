"""Optimization targets for Wild Alchemy.

House band: base 96.02 / bonus (100x) 96.05 / super_bonus (250x) 96.08.

FIRST-PASS FIGURES. Nothing below has been measured on this game's books yet.
The reference game's 120 base spins showed a 40.8% line hit rate and a 0.53x
mean spin with no natural feature; its removed card-flip bonus carried part of
the return, which here goes back into the feature slice. Re-measure after the
first full run (references/math-retarget.md) and replace these notes with what
was found.

Base slices:
    wincap    0.0015  max-win frequency, held across retargets
    freegame  0.28 at 1 in 220  (average feature about 62x)
    basegame  the rest, at a 1 in 2.5 hit rate (about 1.70x per winning spin)
"""

from optimization_program.optimization_config import (
    ConstructScaling,
    ConstructParameters,
    ConstructConditions,
    ConstructFenceBias,
    verify_optimization_input,
)

WINCAP_SLICE_BASE = 0.0015
WINCAP_SLICE_BUY = 0.001
FREEGAME_RTP = 0.28
FREEGAME_HR = 220
BASEGAME_HR = 2.5


class OptimizationSetup:
    """Optimization parameters for every Wild Alchemy bet mode."""

    def __init__(self, game_config):
        self.game_config = game_config
        wincaps = {bm.get_name(): bm.get_wincap() for bm in game_config.bet_modes}
        mode_rtps = {bm.get_name(): bm.get_rtp() for bm in game_config.bet_modes}

        # Tail shape: keep the 5,000x+ return in check for Stake's tail checks
        # (etl10k has a floor of wincap_slice x cost, so the 250x buy's floor
        # is 0.25 against a 0.8 limit — plenty of room, but the band above the
        # cap-fence still needs a suppressor so the mass does not pile there).
        tail_scaling = [
            {"criteria": "freegame", "scale_factor": 0.6, "win_range": (5000, 9999), "probability": 1.0},
            {"criteria": "freegame", "scale_factor": 0.25, "win_range": (10000, 19999), "probability": 1.0},
        ]

        buy_parameters = ConstructParameters(
            num_show=5000,
            num_per_fence=10000,
            min_m2m=4,
            max_m2m=8,
            pmb_rtp=1.0,
            sim_trials=5000,
            test_spins=[10, 20, 50],
            test_weights=[0.6, 0.2, 0.2],
            score_type="rtp",
        ).return_dict()
        buy_scaling = ConstructScaling(tail_scaling).return_dict()

        basegame_rtp = round(mode_rtps["base"] - WINCAP_SLICE_BASE - FREEGAME_RTP, 5)
        self.game_config.opt_params = {
            "base": {
                "conditions": {
                    "wincap": ConstructConditions(
                        rtp=WINCAP_SLICE_BASE, av_win=wincaps["base"], search_conditions=wincaps["base"]
                    ).return_dict(),
                    "0": ConstructConditions(rtp=0, av_win=0, search_conditions=0).return_dict(),
                    "freegame": ConstructConditions(
                        rtp=FREEGAME_RTP, hr=FREEGAME_HR, search_conditions={"symbol": "scatter"}
                    ).return_dict(),
                    "basegame": ConstructConditions(hr=BASEGAME_HR, rtp=basegame_rtp).return_dict(),
                },
                "scaling": ConstructScaling(
                    [
                        {"criteria": "basegame", "scale_factor": 1.2, "win_range": (1, 2), "probability": 1.0},
                        {"criteria": "basegame", "scale_factor": 1.5, "win_range": (10, 20), "probability": 1.0},
                    ]
                    + tail_scaling
                ).return_dict(),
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
                ).return_dict(),
                "distribution_bias": ConstructFenceBias(
                    applied_criteria=["basegame", "freegame"],
                    bias_ranges=[(1.0, 3.0), (30.0, 100.0)],
                    bias_weights=[0.7, 0.2],
                ).return_dict(),
            },
        }

        for mode in ("bonus", "super_bonus"):
            self.game_config.opt_params[mode] = {
                "conditions": {
                    "wincap": ConstructConditions(
                        rtp=WINCAP_SLICE_BUY, av_win=wincaps[mode], search_conditions=wincaps[mode]
                    ).return_dict(),
                    "freegame": ConstructConditions(
                        rtp=round(mode_rtps[mode] - WINCAP_SLICE_BUY, 5), hr="x"
                    ).return_dict(),
                },
                "scaling": buy_scaling,
                "parameters": buy_parameters,
            }

        verify_optimization_input(self.game_config, self.game_config.opt_params)
