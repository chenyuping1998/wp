"""Raw (pre-optimizer) numbers straight from the round logic, no books written.

    /Applications/anaconda3/envs/math-sdk/bin/python games/TunnelTeller/design/measure_raw.py \
        [--base N] [--bonus N] [--wincap N] [--upper JSON] [--drop JSON] [--unlock JSON] [--seed S]

Unconditioned rounds (no criteria rejection):
  base   natural spins: base-game RTP split (lines / coin prize), hit rate, how
         often coins, sacks, two scatters, the spark and a natural BONUS show,
         and the BONUS's contribution;
  bonus / bonus_plus  the BONUS from a forced three-scatter board: mean (with its
         standard error), median, zero share, tail counts, how often the teller
         lands and a vault opens, E[win; win >= 10,000x] in base bets;
  wincap each mode's forced 15,000x criteria: repeats needed per book.
  buy_coin  natural base spins of the buy_coin mode (guaranteed prize coin).
A BONUS that would settle at 0 is redrawn, as the real criteria do [OURS-9].
--upper/--drop/--unlock override the BONUS weights of every mode (calibration).
Light on memory: one float per round is kept.
"""
import argparse
import json
import math
import os
import random
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
GAME = os.path.abspath(os.path.join(HERE, ".."))
ROOT = os.path.abspath(os.path.join(GAME, "..", ".."))
sys.path.insert(0, GAME)
sys.path.insert(0, ROOT)
os.chdir(ROOT)

import game_config as G  # noqa: E402
from game_config import GameConfig  # noqa: E402
from gamestate import GameState  # noqa: E402
from src.wins.win_manager import WinManager  # noqa: E402


def setup(state, mode, criteria):
    state.betmode = mode
    state.criteria = criteria
    state.win_manager = WinManager(state.config.basegame_type, state.config.freegame_type, state.config.wincap)
    state.library, state.recorded_events, state._recorded_book_ids, state._payout_ints = {}, {}, {}, []


def override(state, args):
    for bm in state.config.bet_modes:
        for d in bm.get_distributions():
            if d._criteria == "wincap":
                continue
            c = d._conditions
            if args.upper:
                upper = dict(c["upper"])
                upper.update(json.loads(args.upper))
                if bm.get_name() == "bonus_plus":
                    for k in G.GOOD_ITEMS:
                        if k in json.loads(args.upper):
                            upper[k] = 2 * json.loads(args.upper)[k]
                c["upper"] = upper
            if args.drop:
                c["drop"] = {**c["drop"], **json.loads(args.drop)}
            if args.unlock:
                c["unlock"] = {int(k): v for k, v in json.loads(args.unlock).items()}


def tail(wins, cost, label):
    wins.sort()
    n = len(wins)
    mean = sum(wins) / n
    sd = math.sqrt(sum((w - mean) ** 2 for w in wins) / max(n - 1, 1))
    cnt = lambda x: sum(1 for w in wins if w >= x)  # noqa: E731
    etl10k = sum(w for w in wins if w >= 10000) / n
    print(f"{label:11s} n={n:6d} mean {mean:8.2f}x +- {sd / math.sqrt(n):6.2f} (1 se)  raw RTP at cost {cost:g}: "
          f"{mean / cost:7.2%}  median {wins[n // 2]:7.1f}  zero {sum(1 for w in wins if w == 0) / n:6.2%}  "
          f"p90 {wins[int(n * .9)]:7.1f}  p99 {wins[int(n * .99)]:8.1f}  max {wins[-1]:8.1f}")
    print(f"{'':11s} >=100x {cnt(100)}/{n}  >=1,000x {cnt(1000)}/{n}  >=5,000x {cnt(5000)}/{n}  "
          f">=10,000x {cnt(10000)}/{n}  cap {cnt(15000)}/{n}  E[win; win>=10,000x] {etl10k:.4f} base bets")
    return mean


def play(state, trigger):
    """One round; a BONUS that settles at 0 is redrawn, as check_repeat does [OURS-9]."""
    while True:
        state.reset_book()
        state.play_round(trigger)
        state.temp_wins = []
        if not (state.triggered_freegame and state.bonus_win_x100 == 0):
            return


def base(state, n, mode="base"):
    setup(state, mode, "basegame")
    prize_coins = 0
    wins_all = []
    lines = coins = bonus = hits = 0
    seen = {"coin": 0, "pot": 0, "two scatters at the stop": 0, "spark": 0, "natural BONUS": 0, "BONUS": 0}
    bonus_wins = []
    for sim in range(n):
        state.sim = sim
        play(state, None)
        ev = state.book.events
        wins_all.append(state.final_win)
        prize_coins += sum(1 for f in state.flips.values() if f["type"] == "multiplier")
        for e in ev:
            if e["type"] == "winInfo" and e["wins"] and "bonusCell" not in e["wins"][0]["meta"]:
                for w in e["wins"]:
                    if w["symbol"] == "C":
                        coins += w["win"]
                    else:
                        lines += w["win"]
                break
        hits += state.final_win > 0
        types = [e["type"] for e in ev]
        seen["coin"] += "coinReveal" in types
        seen["pot"] += "potMultiplier" in types
        reveal = ev[0]["board"]
        two = sum(1 for col in reveal for s in col if s["name"] == "S") == 2
        seen["two scatters at the stop"] += two
        seen["spark"] += "cloverKey" in types
        if "freeSpinTrigger" in types:
            seen["BONUS"] += 1
            seen["natural BONUS"] += "cloverKey" not in types
            bonus += state.bonus_win_x100
            bonus_wins.append(state.bonus_win_x100 / 100)
    cost = state.get_current_betmode().get_cost()
    if mode != "base":
        tail(wins_all, cost, mode)
        print(f"{'':11s} prize coins per spin {prize_coins / n:.2f}  coins (any) 1 in {n / max(seen['coin'], 1):.2f} spins")
    print(f"{mode:11s} n={n}  lines {lines / 100 / n:6.2%}  coin prize {coins / 100 / n:6.2%}  "
          f"base game {(lines + coins) / 100 / n:6.2%}  BONUS {bonus / 100 / n:6.2%}  total {(lines + coins + bonus) / 100 / n:6.2%}"
          f"  hit rate 1 in {n / max(hits, 1):.3f}")
    print("            " + "  ".join(f"{k} 1 in {n / v:.1f}" if v else f"{k} 0" for k, v in seen.items()))
    if bonus_wins:
        print(f"            natural BONUS mean {sum(bonus_wins) / len(bonus_wins):.1f}x over {len(bonus_wins)}")


def feature(state, mode, n):
    setup(state, mode, "freegame")
    trigger = state.get_current_distribution_conditions()["trigger"]
    wins, teller, vault, rounds, teller_wins = [], 0, 0, 0, []
    drops = pots = keys = cells = 0
    for sim in range(n):
        state.sim = sim
        play(state, trigger)
        wins.append(state.final_win)
        types = [e["type"] for e in state.book.events]
        t = "bonusCollector" in types
        teller += t
        if t:
            teller_wins.append(state.final_win)
        vault += any(e["type"] == "bonusVault" and e["action"] == "open" for e in state.book.events)
        rounds += state.bonus_rounds
        for e in state.book.events:
            if e["type"] == "bonusDrop":
                drops += len(e["coins"])
            elif e["type"] == "bonusCollect":
                pots += 1
            elif e["type"] == "bonusUnlock":
                keys += 1
                cells += len(e["positions"])
    cost = state.get_current_betmode().get_cost()
    tail(wins, cost, mode)
    print(f"{'':11s} teller lands in 1 of {n / max(teller, 1):.1f} BONUS ({teller}), "
          f"mean when she lands {sum(teller_wins) / max(len(teller_wins), 1):.0f}x; "
          f"a vault opens in 1 of {n / max(vault, 1):.1f} ({vault}); rounds/BONUS {rounds / n:.1f}")
    print(f"{'':11s} per round: coins dropped {drops / rounds:.3f} (reference 31/48 = 0.646), pot 1 in {rounds / max(pots, 1):.1f} "
          f"(ref 1 in 24), key 1 in {rounds / max(keys, 1):.1f} (ref 1 in 16), cells per key {cells / max(keys, 1):.2f}")


def wincap(state, mode, tries):
    setup(state, mode, "wincap")
    start = time.time()
    reps = []
    for sim in range(tries):
        state.run_spin(sim)
        assert state.final_win == state.config.wincap, state.final_win
        reps.append(state.repeat_count)
        state.library = {}
    print(f"{mode:11s} wincap reached {tries}/{tries} in {time.time() - start:.1f}s, repeats per book {reps}")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--base", type=int, default=50000)
    ap.add_argument("--bonus", type=int, default=5000)
    ap.add_argument("--wincap", type=int, default=0)
    ap.add_argument("--modes", default="bonus,bonus_plus")
    ap.add_argument("--coin", type=int, default=0, help="buy_coin spins")
    ap.add_argument("--upper")
    ap.add_argument("--drop")
    ap.add_argument("--unlock")
    ap.add_argument("--seed", type=int, default=20261127)
    ap.add_argument("--vault-no-teller", action="store_true")
    ap.add_argument("--unlock-rule")
    args = ap.parse_args()
    config = GameConfig()
    state = GameState(config)
    override(state, args)
    if args.vault_no_teller:
        config.vault_counts_teller = False
    if args.unlock_rule:
        config.unlock_rule = args.unlock_rule
    random.seed(args.seed)
    if args.base:
        base(state, args.base)
    if args.coin:
        random.seed(args.seed + 2)
        base(state, args.coin, "buy_coin")
    for mode in args.modes.split(","):
        if args.bonus and mode:
            random.seed(args.seed + 1)
            feature(state, mode, args.bonus)
    if args.wincap:
        for mode in ("base", "buy_coin", "bonus", "bonus_plus"):
            wincap(state, mode, args.wincap)


if __name__ == "__main__":
    main()
