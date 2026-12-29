"""Optimization targets for Tan Lines (Aurum Tower machine), math v1, 2026-12-16 (SPEC §1).

Seven modes, RTP rising with the price (house-rules A1): base 96.02, WARM UP 3x 96.03, POWER SERVE 6x 96.04,
QUALIFIER 100x 96.05, ROUND OF 16 250x 96.06, DRAW 500x 96.07, SEMIFINAL 1,000x 96.08. Max win 25,000x.

How the shape is set (house-rules A8: base SD 25-50; Aurum v3 shipped 8.7):
  The optimizer below only fixes each fence's RATE and MEAN. design/natural_features.py then gives every fence
  (freegame, basegame, draw0..draw5) its natural per-book distribution back with two flat factors, keeping that
  rate and mean. So no scaling rows here: they would be overwritten (one inert row satisfies the SDK).
  The figures come from natural samples measured 12-16 and a synthetic table per mode checked by stakecli
  (design/table_estimate.py, design/buy_estimate.py; numbers in new-games/tan-lines/qa/math-v1-plan.md):
    base   FG 0.62 of RTP every 150 spins (mean ~93x), cap 0.8%, base-only wins 1 in 2.5   -> SD ~26.4
           (full run 12-16 with cap 0.3% measured SD 23.0 after the natural shape: FG part 491.7 of the variance;
            cap 0.8% adds 25000^2 x 3.2e-7 = 200, i.e. one cap in ~3.1M base spins)
    ante   same base-only return per 1x spin as base, same FG, every 37 spins             -> SD ~17.6 per cost
    power  every spin converts a person block; base-only wins at their natural value (hit 0.756, 4.99x per
           spin on 1x = 0.83 of the 6x price), FG every 120                                -> SD ~7.0 per cost
    buys   one fence per opening ladder step, mean = natural mean x one factor per mode
"""

from optimization_program.optimization_config import (
    ConstructScaling,
    ConstructParameters,
    ConstructConditions,
    verify_optimization_input,
)
from game_config import DRAW_ODDS

WINCAP = 25000.0

# base (SPEC §1, A8/A9): FG share and cycle
BASE_RTP = 0.9602
BASE_FG_RTP = 0.62
BASE_FG_HR = 150
BASE_WINCAP = 0.008
BASE_HR = 2.5
BASE_RETURN = round(BASE_RTP - BASE_FG_RTP - BASE_WINCAP, 5)   # base-only wins per 1x spin (0.3322)
FG_MEAN = BASE_FG_RTP * BASE_FG_HR                             # ~93x, every paid-spin mode's free game

# WARM UP 3x: base's base-only return per 1x spin, cap the same share, the rest is the free game (mean ~93x)
ANTE_COST, ANTE_RTP, ANTE_WINCAP = 3.0, 0.9603, 0.003
ANTE_BASE = round(BASE_RETURN / ANTE_COST, 5)
ANTE_FG = round(ANTE_RTP - ANTE_WINCAP - ANTE_BASE, 5)
ANTE_FG_HR = round(FG_MEAN / (ANTE_FG * ANTE_COST), 1)          # ~37
ANTE_TEST_SPINS = (12, 24, 48)   # Fishnet 12-14: short sessions at a short FG cycle squeeze the optimizer's FG

# POWER SERVE 6x: natural spike value (12-16, 3,000 sims: hit 0.756, 4.991x per spin on the 1x bet)
POWER_COST, POWER_RTP, POWER_WINCAP = 6.0, 0.9604, 0.003
POWER_FG_HR = 120
POWER_FG = round(FG_MEAN / POWER_FG_HR / POWER_COST, 5)
POWER_BASE = round(POWER_RTP - POWER_WINCAP - POWER_FG, 5)
POWER_HR = 1.3228

# buys: wincap slice of RTP
BUY_WINCAP = {"bonus": 0.002, "round16": 0.003, "draw": 0.003, "semifinal": 0.003}
# DRAW: natural mean of the free game by opening step (12-16, 3,000 books each, fg_tail_experiment.py --start k)
NATURAL_STEP_MEAN = {0: 154.5, 1: 552.1, 2: 1136.2, 3: 1783.5, 4: 2360.5, 5: 2911.0}


def inert_scaling():
    return ConstructScaling(
        [{"criteria": "basegame", "scale_factor": 1.0, "win_range": (1, 2), "probability": 1.0}]
    ).return_dict()


def params(test_spins=(50, 100, 200), test_weights=(0.3, 0.4, 0.3)):
    return ConstructParameters(
        num_show=5000,
        num_per_fence=10000,
        min_m2m=4,
        max_m2m=8,
        pmb_rtp=1.0,
        sim_trials=5000,
        test_spins=list(test_spins),
        test_weights=list(test_weights),
        score_type="rtp",
        max_trial_dist=15,
    ).return_dict()


def spin_mode(rtp, wincap, fg_rtp, fg_hr, base_rtp, base_hr, test_spins=(50, 100, 200)):
    assert round(wincap + fg_rtp + base_rtp, 5) == round(rtp, 5), (rtp, wincap, fg_rtp, base_rtp)
    return {
        "conditions": {
            "wincap": ConstructConditions(rtp=wincap, av_win=WINCAP, search_conditions=WINCAP).return_dict(),
            "0": ConstructConditions(rtp=0, av_win=0, search_conditions=0).return_dict(),
            "freegame": ConstructConditions(rtp=fg_rtp, hr=fg_hr, search_conditions={"symbol": "scatter"}).return_dict(),
            "basegame": ConstructConditions(hr=base_hr, rtp=base_rtp).return_dict(),
        },
        "scaling": inert_scaling(),
        "parameters": params(test_spins),
    }


def buy_mode(rtp, wincap):
    return {
        "conditions": {
            "wincap": ConstructConditions(rtp=wincap, av_win=WINCAP, search_conditions=WINCAP).return_dict(),
            "freegame": ConstructConditions(rtp=round(rtp - wincap, 5), hr="x").return_dict(),
        },
        "scaling": inert_scaling(),
        "parameters": params((10, 20, 50), (0.6, 0.2, 0.2)),
    }


def draw_mode(rtp, wincap, cost):
    """One fence per drawn step: rate = the draw odds (the optimizer must be told; quota only sets book counts),
    mean = natural mean x one common factor, so the buy keeps the natural value ratio between steps."""
    p_cap = wincap * cost / WINCAP
    total = sum(DRAW_ODDS.values())
    rate = {k: (1 - p_cap) * o / total for k, o in DRAW_ODDS.items()}
    natural = sum(rate[k] * NATURAL_STEP_MEAN[k] for k in DRAW_ODDS)
    factor = (rtp - wincap) * cost / natural
    conditions = {"wincap": ConstructConditions(rtp=wincap, av_win=WINCAP, search_conditions=WINCAP).return_dict()}
    steps = sorted(DRAW_ODDS)
    left = round(rtp - wincap, 5)
    for k in steps:
        share = round(rate[k] * factor * NATURAL_STEP_MEAN[k] / cost, 5) if k != steps[-1] else round(left, 5)
        left -= share
        conditions[f"draw{k}"] = ConstructConditions(
            rtp=share, hr=round(1 / rate[k], 4), search_conditions={"draw_step": k}
        ).return_dict()
    return {"conditions": conditions, "scaling": inert_scaling(), "parameters": params((10, 20, 50), (0.6, 0.2, 0.2))}


class OptimizationSetup:
    """Optimization parameters for every Tan Lines bet mode."""

    def __init__(self, game_config):
        self.game_config = game_config
        rtps = {bm.get_name(): bm.get_rtp() for bm in game_config.bet_modes}
        costs = {bm.get_name(): bm.get_cost() for bm in game_config.bet_modes}
        assert rtps["base"] == BASE_RTP and rtps["ante"] == ANTE_RTP and rtps["power"] == POWER_RTP
        assert costs["ante"] == ANTE_COST and costs["power"] == POWER_COST
        self.game_config.opt_params = {
            "base": spin_mode(BASE_RTP, BASE_WINCAP, BASE_FG_RTP, BASE_FG_HR, BASE_RETURN, BASE_HR),
            "ante": spin_mode(ANTE_RTP, ANTE_WINCAP, ANTE_FG, ANTE_FG_HR, ANTE_BASE, BASE_HR, ANTE_TEST_SPINS),
            "power": spin_mode(POWER_RTP, POWER_WINCAP, POWER_FG, POWER_FG_HR, POWER_BASE, POWER_HR),
            "bonus": buy_mode(rtps["bonus"], BUY_WINCAP["bonus"]),
            "round16": buy_mode(rtps["round16"], BUY_WINCAP["round16"]),
            "draw": draw_mode(rtps["draw"], BUY_WINCAP["draw"], costs["draw"]),
            "semifinal": buy_mode(rtps["semifinal"], BUY_WINCAP["semifinal"]),
        }
        verify_optimization_input(self.game_config, self.game_config.opt_params)
