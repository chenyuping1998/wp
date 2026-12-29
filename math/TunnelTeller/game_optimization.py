"""Optimization targets for Tunnel Teller.

House band 96.00-96.10, base lowest, buys rising with price:
    base 96.03 / buy_coin (30x) 96.04 / bonus (80x, math v3; 55x before) 96.05 / bonus_plus (250x; 79x before) 96.07

Units: every fence `rtp` is in multiples of the mode's own cost (the Rust optimizer
multiplies avg_win by the cost; optimization_program/src/main.rs parse_fence_info).

Base slices (SPEC §0-§1: BONUS about 1 in 200, base game about 70%):
    wincap     0.0010 at 15,000x       -> 1 in 15,000,000 (gate: 1 in 20,000,000 or better)
    0          the zero-win base spins
    freegame   0.2600 at 1 in 200      (average 52x; raw BONUS mean 53-54x with no zero BONUS)
    basegame   the rest (0.6993) at 1 in 3.4 -> a non-zero hit rate of about 1 in 3.34
               with the BONUS books (gate 3-8; raw unconditioned hit rate 1 in 3.09 in v1,
               1 in 2.99 in math v2 2026-12-02; BASEGAME_HR held at 3.4)

buy_coin (cost 30): every book pays (a prize coin is at least 2x), so no "0" fence.
    wincap     0.0010                   -> 1 in 500,000 buys
    freegame   BONUS books at 1 in 200, average 79.3x (trigger board 26.7x + BONUS):
               79.3 / 200 / 30 = 0.01322 of cost
    basegame   the rest, whatever hit rate is left ("x")

bonus / bonus_plus: the wincap slice (0.001: 1 in 272,727 at 55x, 1 in 189,873 at 79x) and
one freegame fence holding every other bought BONUS.

Fence order: payout-identity fences ("wincap" at 15,000x, "0" at 0x) take every remaining
book with that payout whatever its criteria. No BONUS settles at 0 any more (Stone
2026-11-27, game_override.check_repeat), so the usual order wincap -> 0 -> freegame -> basegame
is safe again: "0" can only hold dead base spins.

BONUS shape (Stone 2026-11-27 (2)): the BONUS fences must keep the game's own rates for the
TELLER landing and BONUS >= 1,000x. The optimizer cannot hold that (weights depend on the win
amount only; its score is the chance a short session ends at break-even): with TAIL_BOOST and
the BONUS bias removed, 0 of 40 candidates were within the targets
(design/logs/score_shape_levers_1127.log). run.py therefore keeps the optimizer's tables in
library/optimizer_tables_run/ and reweights every BONUS fence, and buy_coin's coin spins, to the
raw shape (design/reweight_bonus.py), keeping each fence's weight and return. stakecli scores bought
modes in multiples of their own cost and passes 2-star and 3-star; the SDK's local etl40b check
flags bonus / bonus_plus in base-bet units, the known false positive in math-retarget.md.
"""

from optimization_program.optimization_config import (
    ConstructConditions,
    ConstructFenceBias,
    ConstructParameters,
    ConstructScaling,
    verify_optimization_input,
)

WINCAP_SLICE = 0.001
# Fence means measured from the 11-27 books (BONUS books, 15,000x books left out):
# base 52.71x, buy_coin 79.97x (design/logs/score_shape_draw3.log).
FG_RTP, FG_HR = round(52.71 / 200, 5), 200
BASEGAME_HR = 3.4
COIN_FG_AVG, COIN_FG_HR = 79.97, 200     # buy_coin BONUS books, base-bet units
# Stone 2026-11-27: keep the BONUS top beats at the game's own rates. One bounded optimizer
# try boosts the upper bands of every BONUS fence (see TAIL_BOOST); the optimizer's weights
# depend on the win amount only and its score is the chance of a short session ending at
# break-even, so this may not be enough: design/reweight_bonus.py is the fallback.
TAIL_BOOST = [((100, 499), 1.5), ((500, 14999), 5.0)]


def tail_boost(criteria):
    return [{"criteria": criteria, "scale_factor": f, "win_range": r, "probability": 1.0} for r, f in TAIL_BOOST]


def _params(test_spins, test_weights):
    return ConstructParameters(
        num_show=5000, num_per_fence=10000, min_m2m=4, max_m2m=8, pmb_rtp=1.0, sim_trials=5000,
        test_spins=test_spins, test_weights=test_weights, score_type="rtp",
    ).return_dict()


class OptimizationSetup:
    """Optimization parameters for every Tunnel Teller bet mode."""

    def __init__(self, game_config):
        self.game_config = game_config
        wincaps = {bm.get_name(): bm.get_wincap() for bm in game_config.bet_modes}
        rtps = {bm.get_name(): bm.get_rtp() for bm in game_config.bet_modes}
        costs = {bm.get_name(): bm.get_cost() for bm in game_config.bet_modes}

        def wincap(mode):
            return ConstructConditions(rtp=WINCAP_SLICE, av_win=wincaps[mode], search_conditions=wincaps[mode]).return_dict()

        zero = ConstructConditions(rtp=0, av_win=0, search_conditions=0).return_dict()
        basegame_rtp = round(rtps["base"] - WINCAP_SLICE - FG_RTP, 5)
        coin_fg_rtp = round(COIN_FG_AVG / COIN_FG_HR / costs["buy_coin"], 5)
        params = {
            "base": {
                "conditions": {
                    "wincap": wincap("base"),
                    "0": zero,
                    "freegame": ConstructConditions(rtp=FG_RTP, hr=FG_HR, search_conditions={"symbol": "scatter"}).return_dict(),
                    "basegame": ConstructConditions(hr=BASEGAME_HR, rtp=basegame_rtp).return_dict(),
                },
                "scaling": ConstructScaling(
                    [
                        {"criteria": "basegame", "scale_factor": 1.2, "win_range": (1, 2), "probability": 1.0},
                        {"criteria": "basegame", "scale_factor": 1.5, "win_range": (10, 25), "probability": 1.0},
                    ]
                    + tail_boost("freegame")
                ).return_dict(),
                "parameters": _params([50, 100, 200], [0.3, 0.4, 0.3]),
                # the inherited (30, 100) bias on the BONUS fence is gone: it pulled BONUS books
                # toward 30-100x, against the raw shape
                "distribution_bias": ConstructFenceBias(
                    applied_criteria=["basegame"],
                    bias_ranges=[(1.0, 3.0)],
                    bias_weights=[0.7],
                ).return_dict(),
            },
            "buy_coin": {
                "conditions": {
                    "wincap": wincap("buy_coin"),
                    "freegame": ConstructConditions(rtp=coin_fg_rtp, hr=COIN_FG_HR, search_conditions={"symbol": "scatter"}).return_dict(),
                    "basegame": ConstructConditions(rtp=round(rtps["buy_coin"] - WINCAP_SLICE - coin_fg_rtp, 5), hr="x").return_dict(),
                },
                "scaling": ConstructScaling(tail_boost("freegame")).return_dict(),
                "parameters": _params([10, 20, 50], [0.6, 0.2, 0.2]),
            },
        }
        for mode in ("bonus", "bonus_plus"):
            params[mode] = {
                "conditions": {
                    "wincap": wincap(mode),
                    "freegame": ConstructConditions(rtp=round(rtps[mode] - WINCAP_SLICE, 5), hr="x").return_dict(),
                },
                "scaling": ConstructScaling(tail_boost("freegame")).return_dict(),
                "parameters": _params([10, 20, 50], [0.6, 0.2, 0.2]),
            }
        self.game_config.opt_params = params
        verify_optimization_input(self.game_config, self.game_config.opt_params)
