"""The lake (internal: lake_thing) - game configuration.

6 reels x 4 rows, 4,096 ways from reel 1, no WILD. Winning symbols leave with every cell of their kind, the rest falls, new
cells enter on top. BREAD (2-10) opens the stretch of water above its reel; JAM (1-6) feeds the BREAD around it. Open
neighbours multiply, a reel on its own pays a tenth of its number. A closed reel between two open ones is stirred once:
its paying symbols leave and it is dealt again.
  hold = HOLD STILL (FG A): reels stay open for the whole feature.
  big  = THIS BIG (FG B): six numbers grow all feature long and are multiplied once.

Rules: new-games/lake-thing/SPEC.md section 4 (reading by reading: game_calculations.py). Events: math-proto/EVENTS.md.
Numbers: math-proto/params.json, copied below and compared on every run by check_params.
Boards are dealt cell by cell from weight tables; the CSVs in reels/ only feed the client's spin blur.

Units: money is an integer number of TENTHS of the bet inside the rules, x100 integers in the books.
"""

import json
import os
from itertools import accumulate

from src.config.betmode import BetMode
from src.config.config import Config
from src.config.distributions import Distribution

HERE = os.path.dirname(os.path.abspath(__file__))
PARAMS = "/Users/stone/stake-engine/new-games/lake-thing/math-proto/params.json"

REELS, ROWS = 6, 4
WINCAP = 25000
NAMES = ("H1", "H2", "H3", "H4", "H5", "L1", "L2", "L3", "L4", "L5")
# Cell codes: 0-9 paying symbols, SCATTER, BREAD + value, JAM + value (game_calculations.py)
SCATTER, BREAD, JAM = 10, 100, 100_000
PAY_TENTHS = {
    "H1": (5, 12, 30, 80), "H2": (4, 10, 20, 50), "H3": (3, 7, 14, 35), "H4": (2, 5, 10, 25), "H5": (2, 4, 8, 20),
    "L1": (1, 2, 4, 10), "L2": (1, 2, 4, 10), "L3": (1, 2, 3, 8), "L4": (1, 2, 3, 8), "L5": (1, 2, 3, 8),
}
PAY10 = [dict(zip((3, 4, 5, 6), PAY_TENTHS[name])) for name in NAMES]  # PAY10[symbol][reels]

SYMBOL_WEIGHTS = (6, 7, 8, 9, 10, 12, 12, 12, 12, 12)
STICK = 0.2  # opening board only: chance that a paying cell copies the one under it
MAX_JARS = 4  # per spin, refills included


def steps(weights):
    """Running totals for bisect; the last one is open so that a draw can never fall off the end."""
    last = max(i for i, w in enumerate(weights) if w)
    return tuple(accumulate(weights[:last])) + (float("inf"),)


def deck(name, w, opens, two, re, gap, mu, mre, big=0.0):
    """One set of odds, drawn per spin. opens: chance of BREAD per reel on the opening board; two: of a second one; re / gap:
    BREAD per refilled cell, gap = in the reel that was stirred; mu / mre: JAM per opening / refilled cell; big: chance that
    a BREAD draws its number from the big table."""
    return {"name": name, "w": w, "open": tuple(opens), "two": two, "re": re, "gap": gap, "mu": mu, "mre": mre, "big": big}


def table(decks, values, jam, scatter=(1, 0, 0, 0, 0, 0, 0), force=0):
    """force: 0 nothing, 2 BREAD on all six reels, 3 at least one BREAD, 4 BREAD on two reels with one closed reel between."""
    return {"decks": tuple(decks), "deck_steps": steps([d["w"] for d in decks]), "deck_total": sum(d["w"] for d in decks),
            "values": steps(values), "values_total": sum(values), "jam": steps(jam), "jam_total": sum(jam),
            "scatter": tuple(scatter), "force": force}


# --- params.json ---------------------------------------------------------------------------------------------------
VALUES = (0, 83, 12.5, 2.8, 0.9, 0.35, 0.2, 0.12, 0.07, 0.06)  # BREAD 1-10; a 1 is never dealt
END_VALUES = (0, 100, 44.353, 12, 3, 1, 0.6, 0.4, 0.3, 0.2)  # END TO END
BIG_VALUES = (0, 20, 22, 18, 14, 10, 7, 4, 3, 2)
JAMS = (78, 15, 4, 1.4, 0.8, 0.8, 0, 0, 0, 0)  # +1 to +6
ONES = (1, 0, 0, 0, 0, 0, 0, 0, 0, 0)  # THIS BIG: everything counts 1
BIG_STEPS, BIG_TOTAL = steps(BIG_VALUES), sum(BIG_VALUES)
SYMBOL_STEPS, SYMBOL_TOTAL = steps(SYMBOL_WEIGHTS), sum(SYMBOL_WEIGHTS)

BASE_DECKS = (
    deck("cold", 0.8182400000000001, (0,) * 6, 0.005, 0.002, 0.081, 0.0, 0.0),
    deck("warm", 0.0877, (0.15,) * 6, 0.005, 0.008, 0.081, 0.0505, 0.01),
    deck("gap13", 0.0235, (0.6, 0.01, 0.6, 0.01, 0.01, 0.01), 0.005, 0.008, 0.081, 0.006, 0.01),
    deck("gap24", 0.0235, (0.01, 0.6, 0.01, 0.6, 0.01, 0.01), 0.005, 0.008, 0.081, 0.006, 0.01),
    deck("gap35", 0.0235, (0.01, 0.01, 0.6, 0.01, 0.6, 0.01), 0.005, 0.008, 0.081, 0.006, 0.01),
    deck("gap46", 0.0235, (0.01, 0.01, 0.01, 0.6, 0.01, 0.6), 0.005, 0.008, 0.081, 0.006, 0.01),
    deck("long", 6e-05, (0.9,) * 6, 0.005, 0.008, 0.081, 0.01, 0.01, 0.4),
)


def hold_decks(p, hot):
    return (deck("warm", 1 - hot, (p,) * 6, 0.02, 0.02, 0.08, 0.01, 0.005), deck("hot", hot, (0.6,) * 6, 0.02, 0.02, 0.08, 0.01, 0.005, 0.3))


def big_decks(p, hot):
    return (deck("walk", 1 - hot, (p,) * 6, 0.02, 0.005, 0, 0.01, 0.003), deck("parade", hot, (0.85,) * 6, 0.35, 0.03, 0, 0.03, 0.01))


# the paid spin of every mode that has one
SPIN = {
    "base": table(BASE_DECKS, VALUES, JAMS, (0.633055889, 0.31, 0.05, 0.006535947712418301, 0.00040816326530612246, 0, 0)),
    "tipoff": table(BASE_DECKS, VALUES, JAMS, (0.221175, 0.62, 0.1, 0.0557, 0.003125, 0, 0)),
    "twologs": table((deck("logs", 1, (0.005,) * 6, 0.005, 0.005, 0.081, 0.008, 0.005),), VALUES, JAMS,
                     (0.2516, 0.62, 0.1, 0.0271, 0.0013, 0, 0), force=4),
    "endtoend": table((deck("six", 1, (1,) * 6, 0.02, 0.008, 0, 0.02, 0.005),), END_VALUES, JAMS, force=2),
}
# the features. open: reels open before the first spin; start: the six numbers of THIS BIG
HOLD = {
    "natural": {"spins": 8, "open": 0, "table": table(hold_decks(0.1265, 0.008), VALUES, JAMS)},
    "holdstill": {"spins": 12, "open": 3, "table": table(hold_decks(0.2533, 0.012), VALUES, JAMS)},
}
BIG = {
    "natural": {"spins": 8, "start": 1, "table": table(big_decks(0.0983, 0.002), ONES, ONES, force=3)},
    "evenbigger": {"spins": 12, "start": 1, "table": table(big_decks(0.0764, 0.0015), ONES, ONES, force=3)},
}
BIG["thisbig"] = BIG["natural"]
FEATURE_OF = {"holdstill": "hold", "thisbig": "big", "evenbigger": "big"}  # bought features
TRIGGER = {"hold": 3, "big": 4}  # SCATTERs on the opening board

COST = {"base": 1, "tipoff": 3, "twologs": 6, "holdstill": 100, "thisbig": 250, "endtoend": 500, "evenbigger": 1000}
RTP = {"base": 0.9602, "tipoff": 0.9603, "twologs": 0.9604, "holdstill": 0.9605, "thisbig": 0.9606, "endtoend": 0.9607, "evenbigger": 0.9608}
MODES = tuple(COST)
# the prototype keeps the first draft's keys
PROTO_KEY = {
    "base": "base", "tipoff": "sniff", "twologs": "hungry", "holdstill": "show", "thisbig": "walk", "endtoend": "sixpack",
    "evenbigger": "grandwalk",
}

# --- max-win books only ---------------------------------------------------------------------------------------------
# Same rules and the same decks; the rare deck simply comes up more often, so that a 25,000x round can be found by rejection.
# Every other criteria plays the natural odds above. All 25,000x books of a mode share one probability, set in
# design/solve_weights.py.
BOOST_HOLD, BOOST_BIG = 0.5, 0.15  # chance of the rare deck per free spin
CAP_FROM = {"base": (("long", 0.6), ("hold", 0.25), ("big", 0.15)), "tipoff": (("long", 0.2), ("hold", 0.6), ("big", 0.2)),
            "twologs": (("hold", 0.75), ("big", 0.25))}


def boosted(source, chance):
    rare = source["decks"][1]
    return {**source, "decks": ({**source["decks"][0], "w": 1 - chance}, {**rare, "w": chance}), "deck_steps": steps([1 - chance, chance]),
            "deck_total": 1}


class GameConfig(Config):
    """lake_thing configuration."""

    _instance = None

    def __new__(cls):
        if cls._instance is None:
            cls._instance = super().__new__(cls)
        return cls._instance

    def __init__(self):
        super().__init__()
        self.game_id = "lake_thing"
        self.provider_number = 0
        self.provider_name = "igs"
        self.game_name = "lake_thing"
        self.working_name = "Probably a Log"
        self.wincap = float(WINCAP)
        self.win_type = "ways"
        self.rtp = RTP["base"]
        self.construct_paths()

        self.num_reels = REELS
        self.num_rows = [ROWS] * REELS
        self.paytable = {(kind, name): pay / 10 for name, pays in PAY_TENTHS.items() for kind, pay in zip((3, 4, 5, 6), pays)}
        # The board is a hard 6x4 window: row 0 is the top visible row in every event.
        self.include_padding = False
        self.special_symbols = {"wild": [], "scatter": ["S"], "bread": ["B"], "jam": ["J"]}
        self.freespin_triggers = {self.basegame_type: {3: HOLD["natural"]["spins"], 4: BIG["natural"]["spins"]}, self.freegame_type: {}}
        self.anticipation_triggers = {self.basegame_type: 2, self.freegame_type: 0}

        # Blur strips for the client only (design/build_blur_strips.py): the ten paying symbols.
        self.reels = {name: self.read_reels_csv(os.path.join(self.reels_path, f"{name}.csv")) for name in ("BR0", "FR0")}
        self.padding_reels = {self.basegame_type: self.reels["BR0"], self.freegame_type: self.reels["FR0"]}
        self.bet_modes = [self._mode(name) for name in MODES]

    # ------------------------------------------------------------------------------------------------------------
    # Criteria are a partition of the natural game by things that are DRAWN, so every cell's probability is known exactly
    # and no cell needs rejection: hold / big = the feature (3 or 4 SCATTERs); the paid spins without one by the deck they
    # were dealt from (cold, warm, gap = the four gap decks, long). A book is the natural game conditioned on its cell.
    # Rounds that reach 25,000x are one group whatever criteria dealt them.
    QUOTAS = {
        "base": {"wincap": 0.0012, "hold": 0.16, "big": 0.08, "long": 0.06, "gap": 0.26, "warm": 0.16},
        "tipoff": {"wincap": 0.0012, "hold": 0.34, "big": 0.12, "long": 0.05, "gap": 0.17, "warm": 0.10},
        "twologs": {"wincap": 0.0012, "hold": 0.24, "big": 0.10},
        "holdstill": {"wincap": 0.0012}, "thisbig": {"wincap": 0.0012}, "endtoend": {"wincap": 0.0012}, "evenbigger": {"wincap": 0.0016},
    }
    REST = {"base": "cold", "tipoff": "cold", "twologs": "logs", "endtoend": "spin"}

    def _mode(self, name):
        quotas = dict(self.QUOTAS[name])
        quotas[self.REST.get(name, "feature")] = 1 - sum(quotas.values())
        dists = []
        for criteria, quota in quotas.items():
            conditions = {  # the SDK wants reel weights; the game never reads them (boards are dealt cell by cell)
                "reel_weights": {self.basegame_type: {"BR0": 1}, self.freegame_type: {"FR0": 1}},
                "force_wincap": criteria == "wincap", "force_freegame": criteria in ("hold", "big", "feature"),
            }
            win = self.wincap if criteria == "wincap" else None
            dists.append(Distribution(criteria=criteria, quota=quota, win_criteria=win, conditions=conditions))
        buy = COST[name] >= 100
        return BetMode(
            name=name, cost=float(COST[name]), rtp=RTP[name], max_win=self.wincap, auto_close_disabled=False,
            is_feature=not buy, is_buybonus=buy, distributions=dists,
        )

    # ------------------------------------------------------------------------------------------------------------
    def get_win_level(self, win_amount: float, winlevel_key: str) -> int:
        return win_level(win_amount)


def win_level(bets: float) -> int:
    """1 regular, 2 from 25x, 3 from 50x, 4 from 100x, 5 from 200x (EVENTS.md)."""
    bets = round(bets, 2)
    for level, floor in ((5, 200), (4, 100), (3, 50), (2, 25)):
        if bets >= floor:
            return level
    return 1


def feature_rules():
    """What the client's rules page needs to know (no odds). Written next to the config by run.py."""
    return {
        "ways": ROWS ** REELS,
        "minReels": 3,
        "breadValues": [2, 10],
        "jamValues": [1, 6],
        "maxJars": MAX_JARS,
        "logPaysTenthOfNumber": True,
        "stirsPerSpin": 1,
        "scatters": dict(TRIGGER),
        "features": {
            "natural": {"hold": {"spins": HOLD["natural"]["spins"], "open": 0}, "big": {"spins": BIG["natural"]["spins"], "start": 1}},
            "holdstill": {"feature": "hold", "spins": HOLD["holdstill"]["spins"], "open": 3},
            "thisbig": {"feature": "big", "spins": BIG["thisbig"]["spins"], "start": 1},
            "evenbigger": {"feature": "big", "spins": BIG["evenbigger"]["spins"], "start": 1},
        },
        "endtoendMinimum": 64,
        "wincap": WINCAP,
    }


def check_params(path=PARAMS):
    """The constants above against params.json. Raises on the first difference."""
    p = json.load(open(path, encoding="utf-8"))

    def same(got, want, what):
        assert got == want, (what, got, want)

    same({k: tuple(round(x * 10) for x in v) for k, v in p["paytable"].items()}, PAY_TENTHS, "paytable")
    same(p["rule"], {"lone_tenths": 1, "unit_tenths": 10, "from_first": 0, "stretch": 1}, "rule")

    def read(key):
        t = p["tables"][key]
        same(tuple(t["weights"]), SYMBOL_WEIGHTS, key + " symbols")
        same(t["stick"], STICK, key + " stick")
        same(tuple(t["big_values"]), BIG_VALUES, key + " big values")
        decks = [deck(s["name"], s["w"], s["open"], s["two"], s["re"], s["gap"], s["mu"], s["mre"], s["big"]) for s in t["sets"]]
        return table(decks, t["values"], t["mustard"], t["scatter"], t["force"])

    def plain(t):  # deck names may differ from the prototype's
        return {**t, "decks": [{k: v for k, v in d.items() if k != "name"} for d in t["decks"]]}

    def same_table(ours, key):
        same(plain(ours), plain(read(key)), key)

    for mode, t in SPIN.items():
        same_table(t, PROTO_KEY[mode])
    for ours, key in (("natural", "show_natural"), ("holdstill", "show")):
        same_table(HOLD[ours]["table"], key)
        same({"spins": HOLD[ours]["spins"], "open": HOLD[ours]["open"]}, p["fga_play"][key], key)
    for ours, key in (("natural", "walk"), ("thisbig", "walk"), ("evenbigger", "grandwalk")):
        same_table(BIG[ours]["table"], key)
        same({"spins": BIG[ours]["spins"], "start": BIG[ours]["start"]}, p["fgb_play"][key], key)
    for mode, key in PROTO_KEY.items():
        same(p["modes"][key], {"cost": COST[mode], "rtp": RTP[mode]}, mode)
    assert set(PROTO_KEY.values()) == set(p["modes"])
    return True
