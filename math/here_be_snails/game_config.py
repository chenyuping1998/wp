"""Here Be Snails (internal: marginalia) - game configuration.

7 reels x 5 rows, cluster pays: 5 or more of a symbol joined up, down, left or right. Winning cells leave, the rest
fall and new cells enter from the top until nothing pays. Boards are dealt cell by cell from weight tables (no reel
strips); the CSVs in reels/ only feed the client's spin blur.

Six beasts live beside the board, one per symbol. Every cell cleared in a cluster deals 10 damage to its beast. A
beast at 0 is defeated: its reward is paid once the board has nothing left to clear, and a fresh one takes its place.
The SNAIL is the only way into the two features.
  season = HEAD COUNT: health is never restored between spins, every beast defeated raises the multiplier.
  gold   = GILT TRIP:  no beasts, the multiplier doubles after every winning page.

Rules: new-games/marginalia/SPEC.md section 4. Events: EVENTS.md. Numbers: math-proto/params.json (copied below,
compared on every run by check_params). Reference implementation: math-proto/core.h.

Units: money is an integer number of TENTHS of the bet inside the rules, x100 integers in the books.
"""

import json
import os
from itertools import accumulate

from src.config.betmode import BetMode
from src.config.config import Config
from src.config.distributions import Distribution

HERE = os.path.dirname(os.path.abspath(__file__))
PARAMS = "/Users/stone/stake-engine/new-games/marginalia/math-proto/params.json"

REELS, ROWS, CELLS = 7, 5, 35
# Cell codes, same order as core.h
NAMES = ("H1", "H2", "M1", "M2", "L1", "L2", "W")
H1, H2, M1, M2, L1, L2, W = range(7)
MIN_CLUSTER = 5
BANDS = ((5, 5), (6, 6), (7, 7), (8, 9), (10, 11), (12, 13), (14, CELLS))
PAY_TENTHS = {
    "H1": (5, 10, 15, 25, 100, 500, 5000), "H2": (5, 10, 15, 25, 100, 500, 5000),
    "M1": (3, 5, 7, 10, 50, 250, 2500), "M2": (3, 5, 7, 10, 50, 250, 2500),
    "L1": (1, 2, 3, 5, 20, 100, 1000), "L2": (1, 2, 3, 5, 20, 100, 1000),
}
# PAY10[symbol][cluster size]
PAY10 = [[0] * (CELLS + 1) for _ in range(6)]
for _s, _name in enumerate(NAMES[:6]):
    for (_low, _high), _pay in zip(BANDS, PAY_TENTHS[_name]):
        for _size in range(_low, _high + 1):
            PAY10[_s][_size] = _pay

# --- beasts: slot 0-3 pay rewards, 4 and 5 are the two bosses ----------------------------------------------------
BEASTS = ("DRAGON", "HARE", "CAT", "SNAIL", "LION", "OWL")
SLOT_SYMBOL = (L2, L1, M2, M1, H1, H2)
SYMBOL_SLOT = (4, 5, 3, 2, 1, 0)
FULL_HP = (60, 80, 100, 110, 200, 200)
SNAIL = 3
DAMAGE = 10
BOSS_STAGES = (60, 100, 150, 200)
BOSS_TENTHS = (0, 8, 40, 200, 1000)
STRIKE_MAX_HP = 30  # health left at which the quill may strike a beast out
TRANSFORM = {0: L1, 1: M2, 2: M1}  # "symbols" reward: what the cells become

WINCAP = 25000


def table(first, refill, stick, strike=0.0):
    """How cells are dealt. first / refill: weights of H1 H2 M1 M2 L1 L2; stick: chance to copy a neighbour on the
    opening board; strike: chance of a STRUCK OUT when a beast qualifies."""

    def steps(weights):  # running totals; the last one is open so that a draw can never fall off the end
        return tuple(accumulate(weights))[:-1] + (float("inf"),)

    return {"first": steps(first), "first_total": sum(first), "refill": steps(refill), "refill_total": sum(refill),
            "stick": stick, "strike": strike}


def reward(wild=0.0, big=0.0, sym=0.0, prize=0.0, other=0.0, wild_n=(0, 0), sym_n=(0, 0), prize_x=(0, 0), add=0):
    """One beast's reward table. other: the feature (paid spin) or extra spins (season)."""
    return {"weights": (wild, big, sym, prize, other), "wild_n": wild_n, "sym_n": sym_n, "prize_x": prize_x, "add": add}


# --- params.json ---------------------------------------------------------------------------------------------------
BASE_FILL = (1.02, 1.02, 0.95, 0.95, 1, 1)
SEASON_WEIGHTS = (0.95, 0.95, 0.95, 0.95, 1.5, 1.5)
GOLD_WEIGHTS = (1, 1, 1.1, 1.1, 0.95, 0.95)
BASE_TABLE = table((0.95, 0.95, 1.05, 1.05, 1.12, 1.12), BASE_FILL, 0.015, 0.27)
SEASON_TABLE = table(SEASON_WEIGHTS, SEASON_WEIGHTS, 0.03, 0.16)
GOLD_TABLE = table(GOLD_WEIGHTS, GOLD_WEIGHTS, 0.08)
BASE_REWARDS = (
    reward(wild=0.28, sym=0.50, prize=0.22, wild_n=(2, 3), sym_n=(5, 7), prize_x=(2, 4)),
    reward(wild=0.36, sym=0.46, prize=0.18, wild_n=(3, 4), sym_n=(6, 8), prize_x=(5, 10)),
    reward(wild=0.26, big=0.16, sym=0.48, prize=0.10, wild_n=(4, 6), sym_n=(8, 10), prize_x=(15, 25)),
    reward(other=1, prize_x=(30, 50)),
)
SEASON_REWARDS = (
    reward(wild=0.16, sym=0.24, prize=0.60, wild_n=(2, 3), sym_n=(5, 7), prize_x=(1, 3)),
    reward(wild=0.19, sym=0.21, prize=0.60, wild_n=(3, 4), sym_n=(6, 8), prize_x=(2, 5)),
    reward(wild=0.12, big=0.12, sym=0.20, prize=0.42, other=0.14, wild_n=(4, 6), sym_n=(8, 10), prize_x=(5, 10), add=2),
    reward(wild=0.12, big=0.14, prize=0.46, other=0.28, wild_n=(5, 7), prize_x=(10, 20), add=3),
)
MAX_SPINS = 30
NATURAL_FEATURE = {
    "season": {"spins": 10, "mult": 1, "per_kill": 1},
    "gold": {"spins": 10, "mult": 2, "per_kill": 0},
}
# spin modes: health the beasts enter with, share of HEAD COUNT among the features
SPIN = {
    "base": {"hp": FULL_HP, "season_share": 0.70},
    "salted": {"hp": (60, 80, 100, 60, 200, 200), "season_share": 0.86},
    "wounded": {"hp": (40, 50, 60, 60, 200, 200), "season_share": 0.92},
}
BUY = {
    "headcount": {"feature": "season", "spins": 10, "mult": 6, "per_kill": 1},
    "gilt": {"feature": "gold", "spins": 10, "mult": 6, "per_kill": 0},
    "royalheadcount": {"feature": "season", "spins": 12, "mult": 10, "per_kill": 10},
    "royalgilt": {"feature": "gold", "spins": 12, "mult": 12, "per_kill": 0},
}
RTP = {
    "base": 0.9602, "salted": 0.9603, "wounded": 0.9604, "headcount": 0.9605, "gilt": 0.9606, "royalheadcount": 0.9607,
    "royalgilt": 0.9608,
}
COST = {"base": 1, "salted": 3, "wounded": 6, "headcount": 100, "gilt": 250, "royalheadcount": 500, "royalgilt": 1000}
MODES = tuple(COST)
# the prototype keeps the first draft's mode keys
PROTO_KEY = {
    "base": "base", "salted": "ante3", "wounded": "ante6", "headcount": "season", "gilt": "gold",
    "royalheadcount": "season_x", "royalgilt": "gold_x",
}

# --- max-win books only ---------------------------------------------------------------------------------------------
# Same rules, more clumping and more WILD / symbol rewards, so that a 25,000x round can be found by rejection. Only the
# modes whose natural odds are too thin use them (base, salted, wounded, headcount); gilt, royalheadcount and royalgilt
# reach the cap often enough on their own. Every other criteria plays the natural odds above and the weights give the
# cap its own probability (design/solve_weights.py). `clump`: a refilled cell copies the one it lands on.
BOOST_SEASON = {**SEASON_TABLE, "stick": 0.25, "clump": 0.18}
BOOST_GOLD = {**GOLD_TABLE, "stick": 0.15, "clump": 0.03}
BOOST_SEASON_REWARDS = tuple(
    {**r, "weights": tuple(w * k for w, k in zip(r["weights"], (2, 2, 1.5, 0.5, 1)))} for r in SEASON_REWARDS
)
BOOSTED = ("base", "salted", "wounded", "headcount")


class GameConfig(Config):
    """Here Be Snails configuration."""

    _instance = None

    def __new__(cls):
        if cls._instance is None:
            cls._instance = super().__new__(cls)
        return cls._instance

    def __init__(self):
        super().__init__()
        self.game_id = "here_be_snails"
        self.provider_number = 0
        self.provider_name = "igs"
        self.game_name = "here_be_snails"
        self.working_name = "Here Be Snails"
        self.wincap = float(WINCAP)
        self.win_type = "cluster"
        self.rtp = RTP["base"]
        self.construct_paths()

        self.num_reels = REELS
        self.num_rows = [ROWS] * REELS
        self.paytable = self.convert_range_table(
            {(band, name): pay / 10 for name, pays in PAY_TENTHS.items() for band, pay in zip(BANDS, pays)}
        )
        # The board is a hard 7x5 window: row 0 is the top visible row in every event.
        self.include_padding = False
        self.special_symbols = {"wild": ["W"]}
        self.freespin_triggers = {self.basegame_type: {}, self.freegame_type: {}}
        self.anticipation_triggers = {self.basegame_type: 0, self.freegame_type: 0}

        # Blur strips for the client only (design/build_blur_strips.py): six paying symbols, no WILD.
        self.reels = {
            name: self.read_reels_csv(os.path.join(self.reels_path, f"{name}.csv")) for name in ("BR0", "FR0")
        }
        self.padding_reels = {self.basegame_type: self.reels["BR0"], self.freegame_type: self.reels["FR0"]}
        self.bet_modes = [self._spin_mode(name) for name in SPIN] + [self._buy_mode(name) for name in BUY]

    # ------------------------------------------------------------------------------------------------------------
    # Criteria are a partition of the natural game; every book is the natural game conditioned on its own cell:
    #   season / gold = the paid spin defeated the SNAIL and drew that feature (and the feature paid something)
    #   boss          = no feature, a boss at stage 3 or 4
    #   multi         = no feature, no boss at stage 3 or 4, two or more beasts defeated
    #   basegame      = everything else that pays          0 = nothing paid
    # Rounds that reach 25,000x are one group whatever criteria dealt them.
    def _spin_mode(self, name):
        # salted: 500 boss books once came out 14% below the natural mean by chance, so it gets 1,000
        boss = 0.01 if name == "salted" else 0.005
        quotas = {"wincap": 0.001, "season": 0.13, "gold": 0.06, "boss": boss, "multi": 0.10, "0": 0.36}
        quotas["basegame"] = 1 - sum(quotas.values())
        dists = []
        for criteria, quota in quotas.items():
            win = {"wincap": self.wincap, "0": 0.0}.get(criteria)
            conditions = self._conditions(criteria == "wincap", criteria in ("wincap", "season", "gold"))
            dists.append(Distribution(criteria=criteria, quota=quota, win_criteria=win, conditions=conditions))
        return self._mode(name, dists, buy=False)

    def _buy_mode(self, name):
        dists = []
        for criteria, quota in (("wincap", 0.001), ("feature", 0.999)):
            win = self.wincap if criteria == "wincap" else None
            conditions = self._conditions(criteria == "wincap", True)
            dists.append(Distribution(criteria=criteria, quota=quota, win_criteria=win, conditions=conditions))
        return self._mode(name, dists, buy=True)

    def _conditions(self, wincap, feature):
        """The SDK wants reel weights; the game never reads them (boards are dealt cell by cell)."""
        return {
            "reel_weights": {self.basegame_type: {"BR0": 1}, self.freegame_type: {"FR0": 1}},
            "force_wincap": wincap,
            "force_freegame": feature,
        }

    def _mode(self, name, distributions, buy):
        return BetMode(
            name=name, cost=float(COST[name]), rtp=RTP[name], max_win=self.wincap, auto_close_disabled=False,
            is_feature=not buy, is_buybonus=buy, distributions=distributions,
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
        "minCluster": MIN_CLUSTER,
        "damagePerSymbol": DAMAGE,
        "beasts": [
            {"slot": s, "name": BEASTS[s], "symbol": NAMES[SLOT_SYMBOL[s]], "hp": FULL_HP[s]} for s in range(6)
        ],
        "startHp": {mode: list(SPIN[mode]["hp"]) for mode in SPIN},
        "strikeOutMaxHp": STRIKE_MAX_HP,
        "bossStages": [
            {"stage": i + 1, "damage": need, "prize": BOSS_TENTHS[i + 1] / 10} for i, need in enumerate(BOSS_STAGES)
        ],
        "transform": {BEASTS[s]: NAMES[to] for s, to in TRANSFORM.items()},
        "rewards": {
            game: [
                {"beast": BEASTS[s], "wilds": list(r["wild_n"]), "symbols": list(r["sym_n"]), "prize": list(r["prize_x"]),
                 "bigWild": r["weights"][1] > 0, "addSpins": r["add"]}
                for s, r in enumerate(rewards)
            ]
            for game, rewards in (("basegame", BASE_REWARDS), ("season", SEASON_REWARDS))
        },
        "features": {
            **{mode: {"feature": "season", **NATURAL_FEATURE["season"]} for mode in ("naturalSeason",)},
            **{mode: {"feature": "gold", **NATURAL_FEATURE["gold"]} for mode in ("naturalGold",)},
            **{mode: dict(BUY[mode]) for mode in BUY},
        },
        "maxSpins": MAX_SPINS,
        "wincap": WINCAP,
    }


def check_params(path=PARAMS):
    """The constants above against params.json. Raises on the first difference."""
    p = json.load(open(path, encoding="utf-8"))

    def same(got, want, what):
        assert got == want, (what, got, want)

    same(p["board"], {"reels": REELS, "rows": ROWS, "min_cluster": MIN_CLUSTER}, "board")
    same(tuple(p["symbols"]), NAMES, "symbols")
    same({k: tuple(v) for k, v in p["paytable_tenths"].items() if k != "bands"}, PAY_TENTHS, "paytable")
    bands = [f"{a}+" if b == CELLS else str(a) if a == b else f"{a}-{b}" for a, b in BANDS]
    same(p["paytable_tenths"]["bands"], bands, "bands")
    want = [{"slot": s, "name": BEASTS[s], "symbol": NAMES[SLOT_SYMBOL[s]], "hp": FULL_HP[s]} for s in range(6)]
    same(p["beasts"], want, "beasts")
    same(p["damage_per_symbol"], DAMAGE, "damage")
    same(tuple(p["boss"]["thresholds"]), BOSS_STAGES, "boss stages")
    same([round(x * 10) for x in p["boss"]["prizes_x"]], list(BOSS_TENTHS[1:]), "boss prizes")
    strike = p["strike_out"]
    same(strike["max_hp"], STRIKE_MAX_HP, "strike-out health")
    b, s, g = p["base"], p["season"], p["gold"]
    same(table(b["weights_initial"], b["weights_fill"], b["stick_initial"], strike["chance_base"]), BASE_TABLE, "base table")
    same(table(s["weights"], s["weights"], s["stick_initial"], strike["chance_season"]), SEASON_TABLE, "season table")
    same(table(g["weights"], g["weights"], g["stick_initial"]), GOLD_TABLE, "gold table")

    def rewards(rows, natural):
        out = []
        for slot in "0123":
            r = rows[slot]
            prize = r.get("prize_x", r.get("prize_x_if_feature_already_won"))
            out.append(reward(
                r.get("wild", 0.0), r.get("big", 0.0), r.get("sym", 0.0), r.get("prize", 0.0),
                r.get("feature" if natural else "add", 0.0), tuple(r.get("wild_n", (0, 0))), tuple(r.get("sym_n", (0, 0))),
                tuple(prize), r.get("add_spins", 0),
            ))
        return tuple(out)

    same(rewards(b["rewards"], True), BASE_REWARDS, "base rewards")
    same(rewards(s["rewards"], False), SEASON_REWARDS, "season rewards")
    same(s["max_spins"], MAX_SPINS, "max spins")
    natural = {
        "season": {"spins": s["spins"], "mult": s["mult_start"], "per_kill": s["mult_per_kill"]},
        "gold": {"spins": g["spins"], "mult": g["mult_start"], "per_kill": 0},
    }
    same(natural, NATURAL_FEATURE, "natural features")
    same(p["cap_x"], WINCAP, "cap")
    for mode, key in PROTO_KEY.items():
        m = p["modes"][key]
        same((m["cost"], m["rtp"]), (COST[mode], RTP[mode]), mode)
        if mode in SPIN:
            hp = tuple(m.get("start_hp", FULL_HP[:4])) + FULL_HP[4:]
            same({"hp": hp, "season_share": m.get("season_share", b["season_share"])}, SPIN[mode], mode)
        else:
            f = natural[m["feature"]]
            want = {"feature": m["feature"], "spins": m.get("spins", f["spins"]), "mult": m["mult_start"],
                    "per_kill": m.get("mult_per_kill", f["per_kill"])}
            same(want, BUY[mode], mode)
    assert set(PROTO_KEY.values()) == set(p["modes"])
    return True
