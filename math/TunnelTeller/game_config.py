"""Tunnel Teller - game configuration.

5 reels x 3 rows, 50 fixed paylines (the reference line table, `paylines.json`),
left to right from reel 1, three or more of a kind. Spec, presentation timing
and the 1,000-round reference regression: new-games/tunnel-teller/SPEC.md and
design/regress_reference.py. Nothing from the reference game ships.

Internal symbol names follow the reference books so the regression can compare
events verbatim; the player-facing names (ore, gold nugget, sack, dynamite,
teller) live in the SPEC:

    H1-H4, L1-L3   paying symbols
    C       an unflipped ore/coin. After the stop every C flips: a WILD (written
            `W` in wins) or a 2-30x prize coin. Prize coins pay bet x the SUM
            of their multipliers, no lines ("coin prize", one `symbol: "C"`
            entry in winInfo so sum(winInfo) == finalWin).
    POT     the sack WILD, reels 2-4 only. Multiplier = 1 + coins on the board
            (wild and prize coins both count). A line through it is multiplied;
            two sacks on one line MULTIPLY (S§6; no sample).
    W       a flipped coin. WILD. Five WILDs (W and/or POT) are their own line, 15x.
    S       dynamite scatter: 3 or more on the stopped board -> BONUS.

BONUS (hold and win; `freeSpinTrigger` totalFs 3 = the starting RESPINS)
    Upper row: 6 cells re-drawn every round. Lower grid: 6 columns x 4 rows,
    rows 1-2 open, rows 3-4 locked; one vault per column below the grid.
    Upper symbols: COINS 1-5x (drops BRONZE), GOLDS 10/15/20/30x (SILVER),
    BULLION 50x (GOLD), POT, KEY, TELLER (the collector).
    A coin dropping in column c takes the multiplier of upper cell c.
    POT: lands in the first empty open cell of its column (empty counted BEFORE
    it collects), collects every coin on the lower grid (coins only, in the
    order they landed), the collected cells are cleared, the pot keeps the sum.
    RESPINS: 3, minus 1 at the start of every round, back to 3 when a coin
    drops, a pot lands or the collector lands; the BONUS ends at 0 or when
    every open cell is full. BONUS win = bet x every lower cell + every vault.

Rules the reference never showed. OUR rules, each with its own event
(game_events.py) and its own book assertions (design/check_books.py):

    [OURS-1] TELLER, the collector. At most one per BONUS (once on the grid the
             upper row never draws another; a second TELLER in one row redraws).
             Lands in the first empty open cell of its column (after this
             round's pots have landed). From the round it lands, at the end of
             every round it adds the sum of every OTHER lower-grid cell (coins,
             pots; vaults excluded) to itself; nothing is cleared.
             Event `bonusCollector` (action "land" / "collect").
    [OURS-2] Vaults. Column c's vault opens the moment its rows 3 AND 4 are both
             unlocked (with [OURS-3]: when its row-4 cell opens). From that
             round on, after the collector, it adds the sum
             of its column's four cells (the TELLER included if she sits there)
             to itself every round; nothing is cleared. A vault has no cell in
             the 6x5 reveal: it is addressed by `reel` only (no `row`), and its
             settlement entry in winInfo has `positions: []` and `meta.vaultReel`.
             Event `bonusVault` (action "open" / "collect").
    [OURS-3] A KEY unlocks 1-4 cells (UNLOCK weights below). Each cell: a random
             locked cell of the top-most row that still has one (UNLOCK_RULE
             "row": all three reference unlocks opened row 3, never the key's
             own column), so row 4 - and with it a vault - opens only after
             all of row 3. One `bonusUnlock` per key, keys left to right (the
             reference never showed two keys in one round; one key per event
             keeps "which key opened which cells" unambiguous).
    [OURS-4] Drops: every empty open cell under a coin pile is filled with that
             pile's coin with probability DROP[pile] (so two coins can drop in
             one column, as reference book 752 round 12 did). Listed column by
             column, top to bottom.
    [OURS-5] The upper row never draws a POT or TELLER over a column with no
             empty open cell, nor a KEY when nothing is locked: such a cell is
             redrawn (the reference logic would lose a pot's sum there).
    [OURS-6] The spark ("clover") top-up: when the stopped board shows exactly
             two scatters, with probability SPARK_P one ordinary-symbol cell
             (H1-L3) on a reel that has no scatter becomes the third scatter
             (`cloverKey`). Lines are evaluated on the board AFTER the swap (the
             player sees dynamite there; the one reference sample paid no line
             either way).
    [OURS-7] Win cap 15,000x. In the base game: the round stops. In the BONUS:
             checked at the end of every round (base win + lower grid + vaults);
             at the cap the rounds stop, `wincap` is sent, and the settlement
             winInfo is clamped in listing order so its sum is the capped win.
    [OURS-9] No BONUS settles at 0 (Stone 2026-11-27): a round whose BONUS would
             pay nothing is redrawn, natural and bought alike
             (game_override.check_repeat), as Bounty Blade rejects. About 3% of
             raw BONUS rounds paid 0.
    [OURS-8] `bonusRespins.totalMultiplier` includes the vaults (0 in every
             reference round). `bonusCollector` / `bonusVault` "collect" carry
             the running `totalMultiplier` too, because they grow the total in
             rounds where nothing lands (no second `bonusRespins` then).

Bet modes
    base        cost 1.
    buy_coin    cost 30 (Stone 2026-11-27: "30 倍一手，主遊戲一定有分數金幣"): one
                base spin that always shows at least one coin flipping into a
                PRIZE (multiplier) coin. Played exactly like a base spin (lines,
                sacks, the BONUS from scatters or the spark); its own coin-rich
                strip BRC, flip odds and multiplier ladder (BUY_COIN_* below). A
                board without a prize coin is redrawn.
    bonus       cost 80 (math v3, 2026-12-02; 55 before): buy the BONUS: the round opens
                on a base board with exactly three scatters (no spark), whose lines and
                coins pay as usual; the upper row's POT and TELLER at double weight
                (the old 79x bonus_plus).
    bonus_plus  cost 250 (79 before): the same with POT x2, KEY x2, TELLER x12
                (UPPER_GRAND, TELLER x12), the swingier one.

Stake compliance notes:
  * No jackpots: every prize is a bet multiple; no ladder, no currency figures.
  * Max win 15,000x in every mode (`wincap` distributions, forced books).
  * House RTP band 96.00-96.10: base lowest, then the buys rising with price
    (base 96.03 / buy_coin 96.04 / bonus 96.05 / bonus_plus 96.07; math v3 costs 1 / 30 / 80 / 250).
  * Every paytable value is a multiple of 0.1x (v1 option A, SPEC §1; v2 = v1 x 0.70
    rounded, PAYTABLE_V2). The regression swaps the reference values back in
    (REFERENCE_PAYTABLE); it replays the reference coin flips, so COIN_WILD_P is not in it.

Weights were shaped with small probes (design/measure_raw.py; logs in design/logs/,
the "superseded_before_1127_answers__*" ones predate Stone's 11-27 answers). Full
run 2026-11-27 (base 100,000, each buy 20,000; logs full_run_1127.log,
optimizer_draw2/3.log, measure_published_1127_draw*.log). Stone 11-27 (2): the BONUS
top beats keep the game's own rates, so the published tables are the optimizer's
(library/optimizer_tables_levers_1127/) with every BONUS fence, and buy_coin's coin
spins, reweighted to the raw shape by design/reweight_bonus.py (score_shape_final_1127.log, stakecli_published_1127.log).

Math v2, 2026-12-02 (Stone: "每 12 手一次，倍數大小不變"): COIN_WILD_P down to 61% WILD,
COIN_MULTS unchanged, PAYTABLE_V2 = v1 x 0.70 pays for it; the BONUS and BUY_COIN_* untouched.
Raw base: lines 25.6% + coin 43.2% = 68.7% (v1 68.5-68.7%), hit 1 in 2.99, prize ore 1 in 12.1
(measure_raw_v2_1202.log, probe_more_prize_1202.log). Full run full_run_v2_1202.log, v1 kept in
library/_v1_backup_1127/. The optimizer alone shows a prize ore only 1 in 40.9 base spins (v1
published 1 in 88.6): it thins the 2-10x spins. So base's paying fence keeps its raw shape too
(reweight_bonus.py base_fence=True, wired into run.py; coordinator 12-02): published 1 in 12.33,
mean 5.4x, RTP and hit rate unchanged (prize_ore_v2_final_1202.log, base_shape_compare_1202.log,
stakecli_published_v2_final_1202.log).
"""

import json
import os

from src.config.betmode import BetMode
from src.config.config import Config
from src.config.distributions import Distribution

HERE = os.path.dirname(os.path.abspath(__file__))

SCATTER = "S"
COIN = "C"
POT = "POT"
WILD = "W"
PAYING = ("H1", "H2", "H3", "H4", "L1", "L2", "L3")
POT_REELS = (1, 2, 3)            # reels 2-4, 0-based

# Math v1 (published 2026-11-29), option A (SPEC §1): the seven off-grid reference
# values rounded UP to 0.1x. Kept for the record; v2 below is the one installed.
PAYTABLE_A = {
    "H1": (0.4, 1.1, 10.5), "H2": (0.3, 0.9, 9), "H3": (0.3, 0.8, 7.5), "H4": (0.2, 0.6, 6),
    "L1": (0.2, 0.5, 4.5), "L2": (0.1, 0.3, 3), "L3": (0.1, 0.2, 1.5), "W": (0, 0, 15),
}
# Math v2 (Stone 2026-12-02: "每 12 手一次，倍數大小不變" - more ores flip into prize coins,
# the prize ladder unchanged, the LINES pay for it). Every v1 value x 0.70, rounded to the
# nearest 0.1x, never below 0.1x; L3 4-of-a-kind 0.14 -> 0.2 (not 0.1) to keep 3 < 4 < 5.
# On the 0.1x grid the 3-of-a-kinds cannot follow the factor evenly: L2/L3 stay 0.1, H4/L1
# fall 0.2 -> 0.1 (four symbols now share 0.1). Five WILDs 15 -> 10.5, still above H1's 7.3.
# Lines with the v2 flips: 36.89% -> 25.72% raw (target 68.68% lines+coin - 42.95% coin
# = 25.73%; per-symbol line weights in design/logs/probe_line_weights_1202.log).
PAYTABLE_V2 = {
    "H1": (0.3, 0.8, 7.3), "H2": (0.2, 0.6, 6.3), "H3": (0.2, 0.6, 5.2), "H4": (0.1, 0.4, 4.2),
    "L1": (0.1, 0.3, 3.1), "L2": (0.1, 0.2, 2.1), "L3": (0.1, 0.2, 1.0), "W": (0, 0, 10.5),
}
# Reference paytable (S§6), regression only: 0.35, 1.05, 0.25 ... are not on the 0.1x grid.
REFERENCE_PAYTABLE = {
    "H1": (0.35, 1.05, 10.5), "H2": (0.3, 0.9, 9), "H3": (0.25, 0.75, 7.5), "H4": (0.2, 0.6, 6),
    "L1": (0.15, 0.45, 4.5), "L2": (0.1, 0.3, 3), "L3": (0.05, 0.15, 1.5), "W": (0, 0, 15),
}

# ---------------------------------------------------------------------------
# Base game
# ---------------------------------------------------------------------------
# Scatter count on a base board (scatters are placed by the board builder, on
# H1-L3 cells, never on a coin or sack). Reference sample (1,000 spins): 0/1/2/3
# = 792/189/17/2. SPEC §0: two scatters about 1 in 59, natural three about 1 in
# 350. Independent strip cells cannot give both (P3/P2 would be p/(1-p)), so the
# count is drawn from this table.
SCATTER_COUNT = {1: 0.189, 2: 1 / 59, 3: 1 / 350}
SCATTER_COUNT = {0: 1 - sum(SCATTER_COUNT.values()), **SCATTER_COUNT}
SPARK_P = 1 / 8                  # [OURS-6] Stone 11-27: "8 次補 1 次"
# A forced BONUS trigger board in the base game: natural three or two + spark,
# in the natural proportion (about 57 : 43).
TRIGGER_BASE = {"S3": SCATTER_COUNT[3], "SPARK": SCATTER_COUNT[2] * SPARK_P}
TRIGGER_BUY = {"S3": 1.0}

# Coin flips. Reference: 170 WILD / 70 prize over 240 coins, more WILDs on
# reels 4-5 (63/70/69/73/76% by reel). v1 sat about one standard error higher,
# (0.66, 0.72, 0.72, 0.75, 0.78) = 73% WILD. v2 (Stone 2026-12-02, setting B of
# design/logs/probe_more_prize_1202.log): 61% WILD, same per-reel tilt, so a raw base
# spin shows a prize ore 1 in 12.1 (v1 1 in 17.4); the lines paytable pays for it.
COIN_WILD_P = (0.54, 0.60, 0.60, 0.63, 0.66)
# Prize coin multipliers 2-30. Reference 70 flips: mostly 2-5, mean 6.3 (+-0.7).
# Ours: the same shape, mean 5.0 (unchanged in v2), so the coin prize is about 43%
# raw return in v2 (31% in v1; the reference's 44%), base game about 69% in all.
COIN_MULTS = {2: 240, 3: 210, 4: 160, 5: 110, 6: 65, 7: 45, 8: 35, 9: 25, 10: 20,
              11: 12, 12: 10, 13: 8, 14: 7, 15: 6, 16: 5, 17: 4, 18: 4, 19: 3, 20: 3,
              21: 2, 22: 2, 23: 2, 24: 1.5, 25: 1.5, 26: 1.5, 27: 1, 28: 1, 29: 1, 30: 1}

# ---------------------------------------------------------------------------
# BONUS
# ---------------------------------------------------------------------------
RESPINS = 3
BONUS_REELS, BONUS_ROWS = 6, 4
OPEN_ROWS = 2                     # lower rows 0-1 open at the start (Stake rows 1-2)

# Upper-row cell weights. Reference (288 cells, 48 rounds): COINS 224, GOLDS 58,
# BULLION 1, KEY 3, POT 2, TELLER 0. SPEC §0: a pot about every 25 rounds, a key
# about every 17 rounds (POT 80 gives 1 in 25 after [OURS-5] redraws). TELLER is
# ours: 2 in 10,000 cells lands her in about 1 BONUS in 80.
# Math v3 (Stone 2026-12-02: "fg 硬幣轉出率可以低一點點 才不會那麼拖"): DROP 0.08 -> 0.07 below
# (BONUS 13.0 -> 12.1 rounds raw), and 874 of COINS' weight moved to GOLDS (7780/2000 -> 6906/2874)
# so the BONUS keeps its value with fewer, bigger coins (raw natural BONUS 55.2x -> 54.0x;
# design/logs/probe_grand_vault_1202.log). POT, KEY, TELLER, BULLION per-cell rates unchanged.
UPPER_BASE = {"COINS": 6906, "GOLDS": 2874, "BULLION": 35, "POT": 80, "KEY": 98, "TELLER": 2}
GOOD_ITEMS = ("POT", "TELLER")        # doubled (KEY is not: Stone 2026-11-27)
# Math v3 (Stone 2026-12-02: "後面兩個是 80 跟 250 倍，250 的起伏要比 80 的大"):
#   bonus (Vault Bonus, 80x)        = the old 79x bonus_plus: POT and TELLER doubled.
#   bonus_plus (Grand Vault, 250x)  POT x2, KEY x2, TELLER x12 (x10 before the DROP change; x15 tried: full-run books 272x, too far over 250 to reshape). The KEY opens rows 3-4 and the
#     vaults, the TELLER x12 lands her in about 1 BONUS in 3: most of its return sits in the
#     1,000x+ tail. Raw 3 x 20,000 (design/logs/probe_grand_vault_1202.log): non-cap mean
#     231.6x, per cost sd 3.2-3.5 / median 0.21 / >=cost 13.5% / >=5x cost 3.9%, against the
#     published 79x mode's 2.79 / 0.57 / 21.1% / 2.05%.
UPPER_PLUS = {k: (2 * v if k in GOOD_ITEMS else v) for k, v in UPPER_BASE.items()}
GRAND_FACTORS = {"POT": 2, "KEY": 2, "TELLER": 12}
UPPER_GRAND = {k: GRAND_FACTORS.get(k, 1) * v for k, v in UPPER_BASE.items()}
COINS_MULTS = {1: 1, 2: 1, 3: 1, 4: 1, 5: 1}            # reference 47/49/42/45/41
GOLDS_MULTS = {10: 30, 15: 20, 20: 9, 30: 2}            # reference 29/19/9/1
BULLION_MULT = 50
# [OURS-4] chance that an empty open cell under a pile is filled this round.
# 0.08 reproduces the reference's 0.646 coins per round (0.64 measured) and,
# with the reference's own rules (no teller, one-cell keys), a 47.7x mean BONUS
# (reference sample 48x, SPEC probe 46x).
DROP = {"COINS": 0.07, "GOLDS": 0.07, "BULLION": 0.07}   # math v3; 0.08 before (see UPPER_BASE)
# [OURS-3] cells one KEY unlocks (mean 1.2). Larger blasts open vaults far more
# often and the bought modes' tails with them (70/20/7/3: bonus_plus mean 265x).
UNLOCK = {1: 85, 2: 11, 3: 3, 4: 1}
# [OURS-3] which locked cell a key opens: "row" = a random locked cell of the
# top-most row that still has one (all three reference unlocks opened row 3).
# A vault therefore needs row 3 fully open plus a row-4 cell. The alternatives
# ("column": top-most locked cell of a random column; "cell": any locked cell)
# are kept for comparison probes only.
UNLOCK_RULE = "row"
# [OURS-2] a vault's column sum includes the TELLER when she sits in that column
# (the literal reading of "adds its column's sum").
VAULT_COUNTS_TELLER = True

# ---------------------------------------------------------------------------
# buy_coin (cost 30): its own strip, flip odds and ladder; the scatter table, the
# spark and the BONUS are the base game's.
# ---------------------------------------------------------------------------
BUY_COIN_COST = 30.0
BUY_COIN_MIN_PRIZE = 1          # at least this many coins flip into a prize coin
# Measured (design/logs/measure_raw_buy_coin.log): about 2.1 prize coins per spin,
# coin prize about 25x, lines about 3.4x (v2 paytable: 2.4x), BONUS about 0.3x. v2 left
# BUY_COIN_* alone: raw 28.0x = 93.3% at 30 (v1 96.9%); the optimizer lifts it to 96.04 and
# reweight_bonus.py tilts the coin spins harder (beta 3.6e-3 per x, v1 8.2e-4; min ratio 0.91).
BUY_COIN_WILD_P = (0.40, 0.45, 0.45, 0.48, 0.50)
# Prize ladder 2-30, leaning higher than the base game's (mean 11.7 vs 5.0).
BUY_COIN_MULTS = {2: 162.2, 3: 254.4, 4: 324.9, 5: 373.1, 6: 366.9, 7: 366, 8: 351.4, 9: 323.7,
                  10: 354, 11: 230.3, 12: 231.5, 13: 212.4, 14: 188.5, 15: 199.9, 16: 147.8, 17: 133.4,
                  18: 128.3, 19: 122.2, 20: 127.6, 21: 79.8, 22: 83, 23: 71.9, 24: 74.5, 25: 77.1,
                  26: 63.8, 27: 65.9, 28: 67.9, 29: 70, 30: 72}

# Max-win books: generous weights so a forced 15,000x book is found quickly.
UPPER_WINCAP = {"COINS": 5000, "GOLDS": 4000, "BULLION": 400, "POT": 100, "KEY": 400, "TELLER": 400}
DROP_WINCAP = {"COINS": 0.12, "GOLDS": 0.12, "BULLION": 0.12}
UNLOCK_WINCAP = {2: 1, 3: 1, 4: 1}


def _x100(table: dict) -> dict:
    return {sym: tuple(int(round(v * 100)) for v in pays) for sym, pays in table.items()}


class GameConfig(Config):
    """Tunnel Teller configuration."""

    _instance = None

    def __new__(cls):
        if cls._instance is None:
            cls._instance = super().__new__(cls)
        return cls._instance

    def __init__(self):
        super().__init__()
        self.game_id = "TunnelTeller"
        self.game_name = "TunnelTeller"
        self.provider_number = 0
        self.working_name = "Tunnel Teller"
        self.wincap = 15000.0
        self.win_type = "lines"
        # House band 96.00-96.10: base lowest, bonus_plus highest.
        self.rtp = 0.9603
        self.construct_paths()

        # ------------------------------------------------------------------
        # Board
        # ------------------------------------------------------------------
        self.num_reels = 5
        self.num_rows = [3] * self.num_reels
        self.set_paytable(PAYTABLE_V2)

        # 50 fixed paylines, one row index per reel (row 0 == top). Keyed from 0:
        # `winInfo.meta.lineIndex` is 0-49 like the reference books.
        with open(os.path.join(HERE, "paylines.json"), encoding="utf-8") as handle:
            lines = json.load(handle)
        assert len(lines) == 50 and all(len(line) == self.num_reels for line in lines)
        self.paylines = {index: list(line) for index, line in enumerate(lines)}

        # The reference books carry no padding row and `paddingPositions: []`.
        self.include_padding = False
        # "coin" registers C as a valid strip symbol; the game writes its own
        # reveal, so no flag is printed on it.
        self.special_symbols = {"wild": [WILD, POT], "scatter": [SCATTER], "coin": [COIN]}

        self.scatter_name, self.coin_name, self.pot_name, self.wild_name = SCATTER, COIN, POT, WILD
        self.paying = PAYING
        self.pot_reels = POT_REELS
        self.scatter_count = SCATTER_COUNT
        self.spark_p = SPARK_P
        self.coin_wild_p = COIN_WILD_P
        self.coin_mults = COIN_MULTS
        self.respins = RESPINS
        self.bonus_reels, self.bonus_rows, self.open_rows = BONUS_REELS, BONUS_ROWS, OPEN_ROWS
        self.coins_mults, self.golds_mults, self.bullion_mult = COINS_MULTS, GOLDS_MULTS, BULLION_MULT
        self.vault_counts_teller = VAULT_COUNTS_TELLER
        self.unlock_rule = UNLOCK_RULE
        # BONUS settlement levels: BIG 25 / SUPER 50 / MEGA 100 / EPIC 200x (R§1)
        self.win_levels = (25, 50, 100, 200)

        # The SDK's own helpers read these; the round logic counts scatters itself.
        self.freespin_triggers = {self.basegame_type: {3: RESPINS, 4: RESPINS, 5: RESPINS}, self.freegame_type: {}}
        self.anticipation_triggers = {self.basegame_type: 2, self.freegame_type: 99}

        # ------------------------------------------------------------------
        # Reels (H1-L3, C, POT; see reels/make_reels.py). Scatters are placed
        # by the board builder. The BONUS has no strips.
        # ------------------------------------------------------------------
        self.reels = {name: self.read_reels_csv(os.path.join(self.reels_path, f"{name}.csv")) for name in ("BR0", "BRC")}
        self.padding_reels = {
            self.basegame_type: self.reels["BR0"],
            self.freegame_type: self.reels["BR0"],
        }

        # ------------------------------------------------------------------
        # Bet modes
        # ------------------------------------------------------------------
        # Prices from the measured raw means with the 15,000x books taken out: the optimizer
        # gives every cap book together only the 0.001 wincap slice (game_optimization.py),
        # so the rest has to carry the price. No BONUS settles at 0 [OURS-9].
        #   bonus       three 20,000-round probes, zero-paying BONUS redrawn: mean 53.8x,
        #               caps 3 / 60,000 -> non-cap 53.1x -> 53.1 / 0.9595 = 55.3 (+-2 se: 54-57)
        #   bonus_plus  (POT and TELLER doubled) three 20,000-round probes: mean 77.8x,
        #               caps 9 / 60,000 -> non-cap 75.5x -> 75.5 / 0.9597 = 78.7 (+-2 se: 76-81)
        #   buy_coin    price fixed at 30 by Stone; raw mean 29.1x (96.9%), the optimizer trims it.
        #   math v3 (2026-12-02, Stone: 80 / 250): bonus takes the doubled table at 80 (non-cap
        #   75.5x -> 98.4% of the 0.9595 target, a small tilt); bonus_plus = UPPER_GRAND at 250
        #   (non-cap 231.6x raw vs 239.9 target).
        self.bonus_cost = 80.0
        self.bonus_plus_cost = 250.0
        wincap_bonus = dict(upper=UPPER_WINCAP, drop=DROP_WINCAP, unlock=UNLOCK_WINCAP,
                            force_freegame=True, force_wincap=True, win_criteria=self.wincap)
        coin_buy = dict(reels="BRC", coin_wild_p=BUY_COIN_WILD_P, coin_mults=BUY_COIN_MULTS,
                        min_prize_coins=BUY_COIN_MIN_PRIZE)
        self.bet_modes = [
            BetMode(
                name="base",
                cost=1.0,
                rtp=self.rtp,
                max_win=self.wincap,
                auto_close_disabled=False,
                is_feature=True,
                is_buybonus=False,
                distributions=[
                    self._dist("wincap", 0.001, trigger=TRIGGER_BASE, **wincap_bonus),
                    self._dist("freegame", 0.1, trigger=TRIGGER_BASE, force_freegame=True),
                    self._dist("0", 0.4, win_criteria=0.0),
                    self._dist("basegame", 0.499),
                ],
            ),
            # One base spin with a guaranteed prize coin. Every book pays (a prize
            # coin is at least 2x), so there is no "0" criteria; the BONUS share is
            # the base game's natural 1 in ~192, forced into its own criteria.
            BetMode(
                name="buy_coin",
                cost=BUY_COIN_COST,
                rtp=0.9604,
                max_win=self.wincap,
                auto_close_disabled=False,
                is_feature=False,
                is_buybonus=True,
                distributions=[
                    self._dist("wincap", 0.001, trigger=TRIGGER_BASE, **wincap_bonus, **coin_buy),
                    # 0.4: 8,000 BONUS books per 20,000, enough to resolve a 0.2% rate inside them
                    self._dist("freegame", 0.4, trigger=TRIGGER_BASE, force_freegame=True, **coin_buy),
                    self._dist("basegame", 0.599, **coin_buy),
                ],
            ),
            BetMode(
                name="bonus",
                cost=self.bonus_cost,
                rtp=0.9605,
                max_win=self.wincap,
                auto_close_disabled=False,
                is_feature=False,
                is_buybonus=True,
                distributions=[
                    self._dist("wincap", 0.001, trigger=TRIGGER_BUY, **wincap_bonus),
                    self._dist("freegame", 0.999, trigger=TRIGGER_BUY, force_freegame=True, upper=UPPER_PLUS),
                ],
            ),
            BetMode(
                name="bonus_plus",
                cost=self.bonus_plus_cost,
                rtp=0.9607,
                max_win=self.wincap,
                auto_close_disabled=False,
                is_feature=False,
                is_buybonus=True,
                distributions=[
                    self._dist("wincap", 0.001, trigger=TRIGGER_BUY, **wincap_bonus),
                    self._dist("freegame", 0.999, trigger=TRIGGER_BUY, force_freegame=True, upper=UPPER_GRAND),
                ],
            ),
        ]

    # ----------------------------------------------------------------------
    def set_paytable(self, table: dict) -> None:
        """Install a paytable {symbol: (3, 4, 5 of a kind)} in bet multiples; the
        round logic reads the x100 integer copy (`pay_x100`)."""
        self.pay_table = dict(table)
        self.pay_x100 = _x100(table)
        self.paytable = {(kind, sym): pays[kind - 3] for sym, pays in table.items()
                         for kind in (3, 4, 5) if pays[kind - 3] > 0}

    def _dist(self, criteria, quota, trigger=None, upper=UPPER_BASE, drop=DROP, unlock=UNLOCK,
              force_freegame=False, force_wincap=False, win_criteria=None, reels="BR0",
              coin_wild_p=COIN_WILD_P, coin_mults=COIN_MULTS, min_prize_coins=0):
        conditions = {
            "reel_weights": {self.basegame_type: {reels: 1}, self.freegame_type: {reels: 1}},
            # coin flips on the base board: WILD chance per reel, prize ladder, and the
            # number of prize coins a board must show (buy_coin: 1; else redrawn)
            "coin_wild_p": coin_wild_p,
            "coin_mults": coin_mults,
            "min_prize_coins": min_prize_coins,
            # forced trigger board ({"S3": w, "SPARK": w}); None = a natural base board
            "trigger": trigger,
            "upper": upper,
            "drop": drop,
            "unlock": unlock,
            "force_wincap": force_wincap,
            "force_freegame": force_freegame,
        }
        if win_criteria is not None:
            return Distribution(criteria=criteria, quota=quota, win_criteria=win_criteria, conditions=conditions)
        return Distribution(criteria=criteria, quota=quota, conditions=conditions)

    def get_win_level(self, win_amount: float, winlevel_key: str = "standard") -> int:
        """1 regular, 2 BIG 25x, 3 SUPER 50x, 4 MEGA 100x, 5 EPIC 200x (the
        reference's shared table, setWin and freeSpinEnd alike)."""
        win_amount = round(win_amount, 2)
        level = 1
        for threshold in self.win_levels:
            if win_amount >= threshold:
                level += 1
        return level
