"""FREE GAME shaping options for design/measure_raw.py --shape (probes only).

Stone picked C on 2026-12-04: game_config.py / reels/make_reels.py now hold C, so "C" is empty
(= the config) and A / B are kept as overrides of it for the record (the same keys as the
measure_raw flags). Results: design/logs/probe_shapes_*.log (run while the config was still A;
those logs spelled C out as overrides). The base strips are C's now (unstacked, BASE_STACK in
reels/make_reels.py) and so are the ante tables; A / B override only the FG and base-scatter knobs,
so re-running them reproduces their FG figures but not their old base-only line figures. The
stacked base strips A / B were probed on: --base-stack '{"1": 0.8, "2": 0.12, "3": 0.08}'
(BASE_STACK before 2026-12-04 round 3; paying base-only mean 1.14-1.19x raw, 1 in ~9.8).

A  the first shaping (FR0 2 W/reel, 500/5000 on the board ~1 in 6 FGs, FG ~1 in 120).
B  "richer and rarer": FG mean ~100x, levels x3 >= 8% / x10 >= 1%, 500/5000 collected >= 1 in 15
   FGs, FG as frequent as the RTP budget allows (~1 in 190).
C  "levels first": FG ~1 in 120 and mean <= ~70x; value moved from the 500/5000 tier into W
   density and levels (x3 >= 8%, x10 >= 1%, 500/5000 collected no rarer than 1 in 30 FGs).
"""

# Shared by B and C: more W (FR0 3 per reel instead of 2, FRW 8 instead of 4), fewer F
# (FG_WEIGHTS F 10-12 instead of 18), level2 balloon weight 30 instead of 25, 2-heavy multipliers;
# spotlight / fireworks per W-spin lowered so they stay ~1 in 3 / ~1 in 15 FGs with more W spins.
_BALLOONS = {"wildPlus": 12, "guestPlus": 28, "freeSpinsPlus2": 22, "level2": 30, "reelIn": 13}

SHAPES = {
    "A": {
        "fr0_wilds": "2", "frw_wilds": "4", "fg_weights": {"F": 18},
        "fgset": {"spotlight_p": 0.20, "fireworks_p": 0.040,
                  "balloon_weights": {**_BALLOONS, "level2": 25},
                  "mults": {"2": 640, "5": 165, "10": 9, "15": 6, "20": 3.5, "25": 3, "50": 3.5, "100": 1.4,
                            "200": 0.5, "500": 5.0, "5000": 0.06}},
    },
    "C": {},
    "B": {
        "fr0_wilds": "3", "frw_wilds": "8", "fg_weights": {"F": 12},
        "fgset": {"spotlight_p": 0.13, "fireworks_p": 0.027, "balloon_weights": _BALLOONS,
                  "mults": {"2": 640, "5": 165, "10": 9, "15": 6, "20": 3.5, "25": 3, "50": 3.5, "100": 1.4,
                            "200": 0.5, "500": 11.5, "5000": 0.08}},
        # FG rarer: every S1 trigger route x 0.625 (120 -> ~190), S1 pairs (respins) unchanged
        "scatter": {"count": {"S1": {"1": 0.25, "2": 0.080, "3": 0.0010, "4": 0.000156, "5": 0.0000125}},
                    "respin_new": {"S1": 0.031}, "card_hook": {"S1_2": 0.0094}},
    },
}
