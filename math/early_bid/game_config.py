"""Sold to the Swan (internal: early_bid) - game configuration.

5 reels x 4 rows, 20 fixed lines, left to right from reel 1, three or more of a kind. Boards are dealt cell by
cell from one weight table (no reel strips): the CSVs in reels/ only feed the client's spin blur.

One bidder sits above every reel. A PADDLE landing on a reel makes that bidder raise a digit (1-9) at once, win or
not; the paddle then counts as WILD. Another paddle on an open reel adds 1 (max 9). While the board pays, the whole
bottom row leaves, everything moves down one and a new row enters on top. When it stops paying, the digits open
without a gap from reel 1 are read left to right as ONE multiplier on the line wins of the spin.
Reel 1 is the swan: if the spin won, another bidder is up and she is not, she may wake and open a digit.

Rules: new-games/early-bid/SPEC.md section 3. Numbers: new-games/early-bid/math-proto/params.json (copied below, checked by
design/natural_check.py). Reference implementation: math-proto/swan.cpp (`spin`, `fa`, `fb`).

Units: every line pay is an integer number of TENTHS of the bet. Digits come from weight tables, never from strips.
"""

import json
import os

from src.config.betmode import BetMode
from src.config.config import Config
from src.config.distributions import Distribution

HERE = os.path.dirname(os.path.abspath(__file__))

# Cell codes, same order as params.json symbols_order; PADDLE and SCATTER follow.
NAMES = ("L4", "L3", "L2", "L1", "H5", "H4", "H3", "H2", "H1", "W", "P", "S")
L4, L3, L2, L1, H5, H4, H3, H2, H1, W, P, S = range(12)
SYMBOL_WEIGHTS = (17, 17, 16, 16, 10, 9, 8, 7, 5, 0.3)
STICK = 0.12  # chance that a cell copies the plain symbol under it

# 20 fixed lines, one row per reel, row 0 = top (swan.cpp `L`, same order; lineIndex = position here)
PAYLINES = (
    (0, 0, 0, 0, 0), (1, 1, 1, 1, 1), (2, 2, 2, 2, 2), (3, 3, 3, 3, 3), (0, 1, 0, 1, 0),
    (1, 2, 1, 2, 1), (2, 3, 2, 3, 2), (1, 0, 1, 0, 1), (2, 1, 2, 1, 2), (3, 2, 3, 2, 3),
    (0, 1, 2, 1, 0), (1, 2, 3, 2, 1), (3, 2, 1, 2, 3), (2, 1, 0, 1, 2), (0, 0, 1, 0, 0),
    (1, 1, 2, 1, 1), (2, 2, 3, 2, 2), (1, 1, 0, 1, 1), (2, 2, 1, 2, 2), (3, 3, 2, 3, 3),
)

# bet multiples for 3 / 4 / 5 of a kind; WILD pays only as five of a kind
PAYTABLE_345 = {
    "H1": (0.4, 1, 3), "H2": (0.3, 0.8, 2), "H3": (0.2, 0.6, 1.5), "H4": (0.2, 0.5, 1.2), "H5": (0.2, 0.4, 1),
    "L1": (0.1, 0.2, 0.5), "L2": (0.1, 0.2, 0.5), "L3": (0.1, 0.2, 0.4), "L4": (0.1, 0.2, 0.4),
    "W": (0, 0, 5),
}
# PAY10[symbol][count] in tenths of the bet
PAY10 = [[0] * 6 for _ in range(12)]
for _name, _pays in PAYTABLE_345.items():
    for _count, _pay in zip((3, 4, 5), _pays):
        PAY10[NAMES.index(_name)][_count] = round(_pay * 10)

WINCAP = 25000


def geometric(ratio):
    """Digit weights 1..9 (index 0 unused): ratio^(digit-1)."""
    return (0.0,) + tuple(ratio ** (n - 1) for n in range(1, 10))


def spin_table(chip, k, q1, q2, wake, scatter, force=False):
    """One spin's odds. chip: paddle per reel on the opening board; chip x k: on a pushed-in row."""
    return {
        "chip": tuple(chip), "refill": tuple(c * k for c in chip), "d1": geometric(q1), "d2": geometric(q2),
        "wake": wake, "scatter": scatter, "force": force,
    }


def sale_table(q, d1, d2):
    """WHITE GLOVE SALE odds. q: paddle per reel on every pushed-in row."""
    return {"q": tuple(q), "d1": geometric(d1), "d2": geometric(d2)}


# --- params.json ------------------------------------------------------------------------------------------------
BASE = dict(chip=(0.0557, 0.0582, 0.0026, 0.00156, 0.00104), k=0.22, q1=0.222, q2=0.348, wake=0.54)
SPIN = {
    "base": spin_table(**BASE, scatter=0.0915),
    "warm": spin_table(**BASE, scatter=0.16),
    "packed": spin_table(
        chip=(0.2655, 0.0811, 0.0093, 0.00558, 0.00372), k=0.16, q1=0.109, q2=0.350, wake=0.49, scatter=0.13, force=True
    ),
}
# RISING RESERVE (feature A)
RESERVE_SPINS = 10
RESERVE_TARGET = 5  # paddles raised per retired number
RETRIGGER = {2: 2, 3: 4, 4: 4, 5: 4}  # scatters on a free-spin board -> extra spins
FREE_NATURAL = spin_table(
    chip=(0.1754, 0.3187, 0.0067, 0.00402, 0.00268), k=0.20, q1=0.176, q2=0.440, wake=1.0, scatter=0.05
)
FREE_GRAND = spin_table(
    chip=(0.333, 0.251, 0.0038, 0.00228, 0.00152), k=0.30, q1=0.203, q2=0.369, wake=1.0, scatter=0.05, force=True
)
# WHITE GLOVE SALE (feature B)
SALE_TARGET = 20  # winning lines
SALE_OPEN = 2  # bidders already up when it starts (reels 1 and 2)
SALE_MAX_STEPS = 60
SALE_NATURAL = sale_table((0.036, 0.089, 0.0026, 0.0013, 0.00078), 0.184, 0.768)
SALE_GRAND = sale_table((0.074, 0.086, 0.0065, 0.00325, 0.00195), 0.535, 0.440)
# lowest number the draw can still give when the feature starts
RESERVE_START = {"natural": 1, "reserve": 2, "grandreserve": 3}
SALE_START = {"natural": 1, "glove": 1, "grandglove": 4}

FEATURE_A = {
    "natural": dict(table=FREE_NATURAL, start=1),
    "reserve": dict(table=FREE_NATURAL, start=2),
    "grandreserve": dict(table=FREE_GRAND, start=3),
}
FEATURE_B = {
    "natural": dict(table=SALE_NATURAL, start=1),
    "glove": dict(table=SALE_NATURAL, start=1),
    "grandglove": dict(table=SALE_GRAND, start=4),
}
RTP = {
    "base": 0.9602, "warm": 0.9603, "packed": 0.9604, "reserve": 0.9605, "glove": 0.9606, "grandreserve": 0.9607,
    "grandglove": 0.9608,
}
COST = {"base": 1, "warm": 3, "packed": 6, "reserve": 100, "glove": 250, "grandreserve": 500, "grandglove": 1000}
MODES = tuple(COST)

# --- max-win books only -----------------------------------------------------------------------------------------
# Same rules, heavier odds, so a 25,000x round can be found by rejection. Every other criteria plays the natural odds
# above; the weights give the cap its own probability (design/solve_weights.py).
BOOST_A = spin_table(chip=(0.35, 0.38, 0.04, 0.012, 0.004), k=0.35, q1=0.4, q2=0.6, wake=1.0, scatter=0.05)
BOOST_B = sale_table((0.05, 0.09, 0.02, 0.008, 0.003), 0.4, 0.85)


class GameConfig(Config):
    """Sold to the Swan configuration."""

    _instance = None

    def __new__(cls):
        if cls._instance is None:
            cls._instance = super().__new__(cls)
        return cls._instance

    def __init__(self):
        super().__init__()
        self.game_id = "early_bid"
        self.provider_number = 0
        self.provider_name = "igs"
        self.game_name = "early_bid"
        self.working_name = "Sold to the Swan"
        self.wincap = float(WINCAP)
        self.win_type = "lines"
        self.rtp = RTP["base"]
        self.construct_paths()

        self.num_reels = 5
        self.num_rows = [4] * self.num_reels
        self.paytable = {
            (count, name): pay
            for name, pays in PAYTABLE_345.items()
            for count, pay in zip((3, 4, 5), pays)
            if pay > 0
        }
        self.paylines = {index: list(line) for index, line in enumerate(PAYLINES)}
        # The board is a hard 5x4 window: row 0 is the top visible row in every event.
        self.include_padding = False
        self.special_symbols = {"wild": ["W"], "scatter": ["S"], "paddle": ["P"]}
        self.freespin_triggers = {
            self.basegame_type: {3: RESERVE_SPINS, 4: 0, 5: 0},
            self.freegame_type: dict(RETRIGGER),
        }
        # Slow the reels after the 2nd scatter, in both games.
        self.anticipation_triggers = {self.basegame_type: 2, self.freegame_type: 2}

        # Blur strips for the client only; "sale" has no A K Q J and no scatter.
        self.reels = {
            name: self.read_reels_csv(os.path.join(self.reels_path, f"{name}.csv")) for name in ("BR0", "FR0", "SR0")
        }
        self.padding_reels = {
            self.basegame_type: self.reels["BR0"],
            self.freegame_type: self.reels["FR0"],
            "sale": self.reels["SR0"],
        }

        self.bet_modes = [self._spin_mode(name) for name in ("base", "warm", "packed")] + [
            self._buy_mode("reserve", "A"),
            self._buy_mode("glove", "B"),
            self._buy_mode("grandreserve", "A"),
            self._buy_mode("grandglove", "B"),
        ]

    # ------------------------------------------------------------------------------------------------------------
    # Criteria are a partition of the natural game; every book is the natural game conditioned on its own cell:
    #   fgA  = exactly 3 scatters            fgB  = 4 or 5 scatters
    #   bid3 = no feature, paid, 3+ digits   bid2 = no feature, paid, 2 digits
    #   line = no feature, paid, 0-1 digit   0    = no feature, nothing paid (paddles stay at their natural rate)
    def _spin_mode(self, name):
        dead = {"base": 0.38, "warm": 0.38, "packed": 0.30}[name]
        quotas = {"wincap": 0.001, "fgA": 0.13, "fgB": 0.05, "bid3": 0.01, "bid2": 0.12, "0": dead}
        quotas["line"] = 1 - sum(quotas.values())
        dists = []
        for criteria, quota in quotas.items():
            conditions = {
                "reel_weights": {self.basegame_type: {"BR0": 1}, self.freegame_type: {"FR0": 1}},
                "force_wincap": criteria == "wincap",
                "force_freegame": criteria in ("wincap", "fgA", "fgB"),
            }
            win = {"wincap": self.wincap, "0": 0.0}.get(criteria)
            dists.append(Distribution(criteria=criteria, quota=quota, win_criteria=win, conditions=conditions))
        return self._mode(name, dists, buy=False)

    def _buy_mode(self, name, feature):
        dists = []
        for criteria, quota in (("wincap", 0.001), ("feature", 0.999)):
            conditions = {
                "reel_weights": {self.basegame_type: {"BR0": 1}, self.freegame_type: {"FR0": 1}},
                "force_wincap": criteria == "wincap",
                "force_freegame": True,
                "feature": feature,
            }
            win = self.wincap if criteria == "wincap" else None
            dists.append(Distribution(criteria=criteria, quota=quota, win_criteria=win, conditions=conditions))
        return self._mode(name, dists, buy=True)

    def _mode(self, name, distributions, buy):
        return BetMode(
            name=name, cost=float(COST[name]), rtp=RTP[name], max_win=self.wincap, auto_close_disabled=False,
            is_feature=not buy, is_buybonus=buy, distributions=distributions,
        )

    # ------------------------------------------------------------------------------------------------------------
    def get_win_level(self, win_amount: float, winlevel_key: str) -> int:
        """1 regular, 2 BIG 25-50, 3 SUPER 50-100, 4 MEGA 100-200, 5 EPIC >= 200 (bet multiples, same thresholds as
        Tan Lines). Rounded to the cent first so exactly 25x is BIG."""
        win_amount = round(win_amount, 2)
        for level, floor in ((5, 200), (4, 100), (3, 50), (2, 25)):
            if win_amount >= floor:
                return level
        return 1


def feature_rules():
    """What the client's rules page needs to know (no odds). Written next to the config by run.py."""
    return {
        "reserveSpins": RESERVE_SPINS,
        "reserveTarget": RESERVE_TARGET,
        "retrigger": {str(k): v for k, v in RETRIGGER.items()},
        "reserveStart": dict(RESERVE_START),
        "saleTarget": SALE_TARGET,
        "saleOpen": SALE_OPEN,
        "saleStart": dict(SALE_START),
        "saleMaxSteps": SALE_MAX_STEPS,
        "scattersReserve": 3,
        "scattersSale": 4,
        "digitMin": 1,
        "digitMax": 9,
        "wincap": WINCAP,
    }


def check_params(path="/Users/stone/stake-engine/new-games/early-bid/math-proto/params.json"):
    """The constants above against params.json. Raises on the first difference."""
    p = json.load(open(path, encoding="utf-8"))
    assert tuple(p["symbols_order"]) == NAMES[:10] and tuple(p["symbol_weights"]) == SYMBOL_WEIGHTS
    assert p["stick"] == STICK
    assert {k: tuple(v) for k, v in p["paytable_3_4_5"].items()} == PAYTABLE_345

    def same(table, q, **more):
        q = {**q, **more}
        want = spin_table(q["chip"], q["k"], q["q1"], q["q2"], q["wake"], q["scatter"], q.get("force", False))
        assert table == want, (table, want)

    a = p["fsA_common"]
    common = dict(wake=a["wake"], scatter=a["scatter"])
    same(SPIN["base"], p["base"])
    same(SPIN["warm"], p["base"], scatter=p["warm"]["scatter"])
    same(SPIN["packed"], p["packed"])
    same(FREE_NATURAL, p["fsA_natural_and_reserve"], **common)
    same(FREE_GRAND, p["fsA_grandreserve"], **common)
    assert (a["spins"], a["per"]) == (RESERVE_SPINS, RESERVE_TARGET)
    assert a["retrigger"] == {"2": RETRIGGER[2], "3+": RETRIGGER[3]}
    n = p["fsA_natural_and_reserve"]
    assert RESERVE_START == dict(
        natural=n["start_natural"], reserve=n["start_reserve"], grandreserve=p["fsA_grandreserve"]["start"]
    )
    for table, key in ((SALE_NATURAL, "fsB_glove"), (SALE_GRAND, "fsB_grandglove")):
        b = p[key]
        assert table == sale_table(b["q"], b["d1"], b["d2"]), key
        assert (b["wins"], b["open"], b["max_steps"]) == (SALE_TARGET, SALE_OPEN, SALE_MAX_STEPS)
    assert SALE_START == dict(natural=p["fsB_glove"]["start"], glove=p["fsB_glove"]["start"],
                              grandglove=p["fsB_grandglove"]["start"])
    assert RTP == p["rtp"]
    return True
