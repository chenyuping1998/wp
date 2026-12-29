"""Optimization targets for Yacht Party (used by the 2026-12-04 full run).

The optimizer meets each fence's rate and mean; design/natural_features.py then restores the
natural shape inside the freegame / bonus / basegame fences (run.py), keeping rate and mean.

House band 96.00-96.10, base lowest, buys a little higher, the dearest highest (game_config bet modes):
    base 96.02 / ante 96.03 / buy_bonus (80x) 96.05 / buy_fg (100x) 96.05 / buy_fg_deluxe (250x) 96.07

Units: every fence `rtp` is in multiples of the mode's own cost (the Rust optimizer
multiplies avg_win by the cost; optimization_program/src/main.rs parse_fence_info).

Base slices (SPEC §0: FREE GAME about 1 in 120, BONUS about 1 in 220):
    wincap     WINCAP_RTP at 20,000x -> 1 in 20,000 / WINCAP_RTP (gate: 1 in 20,000,000 or
               better; 0.0015 -> 1 in 13.3M, so the base slice is NOT the bare 0.001 = exactly
               1 in 20M)
    0          the zero-win base spins
    freegame   FG_MEAN / FG_HR       natural FREE GAME books (force record feature=FREE)
    bonus      BONUS_MEAN / BONUS_HR natural BONUS books (feature=BONUS)
    basegame   the rest, at BASEGAME_HR (gate 3-8 for the non-zero hit rate)
ante (cost 1.5): the same means at the base hit rates / ANTE_FACTOR; fences in multiples of 1.5.
    ANTE_FACTOR is solved so the ante basegame fence holds the SAME lines return as base
    (equal RTP and equal lines need (k - 1) x (feature return) = about 0.48 of the 1x bet).
    SPEC asks k = 2, which needs the features to return 0.48; the shaped features return about
    0.76 (FG 71x at 1/120 + BONUS 37.5x at 1/220), so k comes out at about 1.63
    (design/logs/probe_final_C.log). Stone 2026-12-04: "about 1.7" accepted; 2x not forced.
buy_fg / buy_bonus / buy_fg_deluxe: the wincap slice and one fence for every other bought feature
    (2026-12-06 prices 100 / 80 / 250, game_config BUY_*); every buy's wincap slice is 0.0010 of RTP,
    as in v1 (see WINCAP_RTP).

Fence order: payout-identity fences ("wincap" at 20,000x, "0" at 0x) take every remaining
book with that payout whatever its criteria. FREE GAMEs and BONUSes paying 0 are redrawn
(EVENTS.md, 12-04), so no feature book sits in the "0" fence.
"""

from optimization_program.optimization_config import (
    ConstructConditions,
    ConstructParameters,
    ConstructScaling,
    verify_optimization_input,
)

# 12-06: every buy keeps v1's 0.0010 slice (1 in 200,000 / 250,000 / 80,000 at 100 / 80 / 250x). The deluxe's
# natural 20,000x rate is uncertain (16 in the 100k probe, 1 in its 50k full-run books); a larger slice would be
# carried almost wholly by the forced FG_WINCAP books, i.e. tail-only value.
WINCAP_RTP = {"base": 0.0015, "ante": 0.0010, "buy_fg": 0.0010, "buy_bonus": 0.0010, "buy_fg_deluxe": 0.0010}
# Means in x of the 1x bet, shaping C (Stone 2026-12-04), FREE GAMEs and BONUSes paying 0 redrawn
# (design/logs/probe_final_C.log, seed 20261204): natural FG 71.2 +- 2.0 (n 20,000; book payout,
# trigger-round lines included) at 1 in 121; BONUS 37.5 +- 0.6 (n 20,000). Provisional until the
# full run. A / B for the record: design/shapes.py, design/logs/probe_shapes_summary.log.
FG_MEAN, FG_HR = 71.2, 120
BONUS_MEAN, BONUS_HR = 37.5, 220
# Base-game fence (shaping C): the lines keep only ~0.19 of the bet. With the unstacked base strips
# a paying base-only round averages 0.95x raw (1 in 7.5 raw), so the fence sits naturally at about
# 1 in 5.0-5.3; 1 in 5.0 needs a 0.975x mean (0.195 x 5, ~2% over raw - a light reweight) and keeps the base hit rate about
# 1 in 4.7 with the features - inside the 3-8 gate with room either side. (The stacked strips,
# {1: 0.8, 2: 0.12, 3: 0.08}, paid 1.14-1.19x at 1 in 9.8 raw: 1 in 6.6 would need ~1.29x and leave
# the overall base hit rate at ~1 in 6.1; 1 in 4.5 would need 0.88x, ~25% under raw.)
BASEGAME_HR = 5.0
RTP = {"base": 0.9602, "ante": 0.9603}
ANTE_COST = 1.5
_FEATURES = FG_MEAN / FG_HR + BONUS_MEAN / BONUS_HR
_LINES = RTP["base"] - WINCAP_RTP["base"] - _FEATURES
ANTE_FACTOR = round((ANTE_COST * (RTP["ante"] - WINCAP_RTP["ante"]) - _LINES) / _FEATURES, 4)


def _params(test_spins, test_weights):
    return ConstructParameters(
        num_show=5000, num_per_fence=10000, min_m2m=4, max_m2m=8, pmb_rtp=1.0, sim_trials=5000,
        test_spins=test_spins, test_weights=test_weights, score_type="rtp",
    ).return_dict()


def implied_lines(rtps: dict, costs: dict) -> dict:
    """Lines return (x of the 1x bet) the basegame fence holds in base and ante."""
    out = {}
    for mode, factor in (("base", 1.0), ("ante", ANTE_FACTOR)):
        c = costs[mode]
        feature = FG_MEAN / (FG_HR / factor) + BONUS_MEAN / (BONUS_HR / factor)
        out[mode] = round(rtps[mode] * c - WINCAP_RTP[mode] * c - feature, 4)
    return out


class OptimizationSetup:
    """Optimization parameters for every Yacht Party bet mode."""

    def __init__(self, game_config):
        self.game_config = game_config
        wincaps = {bm.get_name(): bm.get_wincap() for bm in game_config.bet_modes}
        rtps = {bm.get_name(): bm.get_rtp() for bm in game_config.bet_modes}
        costs = {bm.get_name(): bm.get_cost() for bm in game_config.bet_modes}
        assert all(round(rtps[m], 5) == round(RTP[m], 5) for m in RTP) and costs["ante"] == ANTE_COST, \
            "RTP / ANTE_COST here must match game_config (ANTE_FACTOR is solved from them)"

        def wincap(mode):
            return ConstructConditions(rtp=WINCAP_RTP[mode], av_win=wincaps[mode],
                                       search_conditions=wincaps[mode]).return_dict()

        zero = ConstructConditions(rtp=0, av_win=0, search_conditions=0).return_dict()
        params = {}
        for mode, factor in (("base", 1.0), ("ante", ANTE_FACTOR)):
            c = costs[mode]
            fg_rtp = round(FG_MEAN / (FG_HR / factor) / c, 5)
            bonus_rtp = round(BONUS_MEAN / (BONUS_HR / factor) / c, 5)
            params[mode] = {
                "conditions": {
                    "wincap": wincap(mode),
                    "0": zero,
                    "freegame": ConstructConditions(rtp=fg_rtp, hr=FG_HR / factor,
                                                    search_conditions={"feature": "FREE"}).return_dict(),
                    "bonus": ConstructConditions(rtp=bonus_rtp, hr=BONUS_HR / factor,
                                                 search_conditions={"feature": "BONUS"}).return_dict(),
                    "basegame": ConstructConditions(
                        hr=BASEGAME_HR, rtp=round(rtps[mode] - WINCAP_RTP[mode] - fg_rtp - bonus_rtp, 5)).return_dict(),
                },
                "scaling": ConstructScaling([]).return_dict(),
                "parameters": _params([50, 100, 200], [0.3, 0.4, 0.3]),
            }
        for mode, criteria in (("buy_fg", "freegame"), ("buy_bonus", "bonus"), ("buy_fg_deluxe", "freegame")):
            params[mode] = {
                "conditions": {
                    "wincap": wincap(mode),
                    criteria: ConstructConditions(rtp=round(rtps[mode] - WINCAP_RTP[mode], 5), hr="x").return_dict(),
                },
                "scaling": ConstructScaling([]).return_dict(),
                "parameters": _params([10, 20, 50], [0.6, 0.2, 0.2]),
            }
        self.game_config.opt_params = params
        verify_optimization_input(self.game_config, self.game_config.opt_params)
        self.implied_lines = implied_lines(rtps, costs)
