"""Weighting targets for the published tables (what the full-simulation round must hit).

Agreed with Stone 2026-11-23 (the "middle" volatility option, measured with try_volatility.py hv2c).
design/weigh_books.py is still the source game's script: when it is rewritten for this game it reads
these, and try_volatility.py reads them now.

Inside a kind of round the simulated spread is weighted exp(-a*L + b*L^2), L = log(1 + win): `a` is
solved for the mean, `b` > 0 moves probability from the middle to both ends (the volatility knob).
"""

RTP = {"base": 0.9603, "buy_car": 0.9604, "buy_vs": 0.9605, "bonus": 0.9606, "super_bonus": 0.9608}
COST = {"base": 1, "buy_car": 30, "buy_vs": 60, "bonus": 100, "super_bonus": 200}
CAP_RTP = 0.001                       # share of each mode's RTP from the 20,000x rounds

BASE = {
    "car": 1 / 14,                    # a car board about one spin in 14 (about a quarter of them two cars)
    # Stone 2026-11-26 「理論上強度是一般賽車圖騰<對決」 (picked "the duel rarer and stronger"): the shown
    # duel was 1 in 12 at 2.0x (x2 plates two thirds of the time) while a car board paid 4.5x. Now it is
    # rarer than the car and pays more; VS tables start at x5 (game_config DUEL_MIN / MULT_VS_BASE).
    # A landed duel expands 73% of the time (natural share 57%: fewer VS that land and do nothing).
    "duel_lands": 1 / 22,             # was 1 / 9
    "duel_shown": 1 / 30,             # was 1 / 12
    "duel_shown_mean": 5.5,           # was 2.0 (source game 2.9); the car board keeps ~4.2x (was 4.5x)
    "fg": (1 / 250, 75.0),            # source game 1/200 @ 60x
    "sfg": (1 / 2000, 200.0),         # source game 1/1500 @ 150x
}
B_FEATURES = 0.06                     # U-shape for free game, super free game and every bought mode
B_CAR = 0.0                           # the base-game car keeps the plain tilt (b > 0 drops its median from 2.0x to 1.3x)
B_DUEL = 0.0
ETL_MAX = 0.80                        # bought modes: return from wins >= 40x cost, in bet units (SDK 3-star limit 0.9)

# What that gave in the in-memory trial (base 300k spins, features 12-60k rounds), Bounty Blade in brackets:
#   base   std 16.9x (13.2)   >=100x 1 in 678 (781)   >=1,000x 1 in ~23,000 (40,229)   return from >=100x wins 42% (30.5%)
#          car board: pays 55.5%, median when it pays 2.0x, >=10x on 10.2% of car boards
#   bonus 100x        median 31x (60x)   >=1,000x 1 in 154 (348)
#   super_bonus 200x  median 45x (79x)   >=5,000x 1 in ~1,200 (2,117)
#   buy_car 30x       median 8x          buy_vs 60x  median 23x (36x)
# The >=1,000x figures come from a small sample and are rough until the full simulation.
