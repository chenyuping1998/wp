"""Natural-probability cross-check: our Python rules (game_calculations.py) against the C++ prototype (core.h).

    python design/natural_check.py [--scale 1] [--seed 1] [mode ...]

The reference comes from design/make_natural_ref.py (120M rounds per spin mode, 12M per buy). Same rule functions as the
books, no events kept, no criteria, no rejection. Every line prints a z score. The verdict covers the figures the brief
names (hit rate, kills, strike-out, features, their means, boss stages); |z| > 3 there fails.
Pre-decided: a |z| > 3 among this many comparisons can be chance (1 in 370 each), so a failing mode is run once more with
new seeds and twice the rounds; both runs stay in the log.
"""

import argparse
import json
import math
import os
import random
import sys
from collections import defaultdict
from multiprocessing import Pool

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [os.path.join(HERE, ".."), os.path.join(HERE, "..", "..", "..")]
import game_calculations as rules  # noqa: E402
import game_config as g  # noqa: E402

CAP10 = g.WINCAP * 10
ROUNDS = {"base": 4_000_000, "salted": 2_400_000, "wounded": 2_400_000, "headcount": 400_000, "gilt": 400_000,
          "royalheadcount": 320_000, "royalgilt": 320_000}
NAMED = {"hit", "kill1", "kill2", "kill3", "kill4", "strike", "season", "gold", "S.all", "G.all", "all", "boss1", "boss2",
         "boss3", "boss4", "S.boss1", "S.boss2", "S.boss3", "S.boss4", "round", "baseRound"}


def rounds(job):
    mode, n, seed = job
    random.seed(seed)
    m = defaultdict(lambda: [0, 0.0, 0.0])

    def add(name, value):
        row = m[name]
        row[0] += 1
        row[1] += value
        row[2] += value * value

    def feature(setup, kind, pre):
        """Same counters as watchSeason / watchGold in natural_ref.cpp. Returns the feature's win in bets."""
        tally, kills, seen = [0], [0] * 4, [0, 0]

        def settle(win, _retrigger):
            tally[0] += win
            return tally[0] >= CAP10

        def close(win):
            tally[0] += win

        def watch(spin):
            for s in range(4):
                kills[s] += spin.kills[s]
            seen[0] += spin.strikes
            seen[1] += spin.added

        if kind == "season":
            hp, mult, played = rules.play_season(setup, g.SEASON_TABLE, g.SEASON_REWARDS, g.MAX_SPINS, rules.mute,
                                                 lambda a, b: rules.HUGE, settle, close, watch)
            for s in range(4):
                add(f"{pre}kill{s}", kills[s])
            add(f"{pre}kills", sum(kills))
            add(f"{pre}spins", played)
            add(f"{pre}strike", seen[0])
            add(f"{pre}adds", seen[1])
            for s in (4, 5):
                stage = rules.boss_stage(g.FULL_HP[s] - hp[s])
                if stage:
                    add(f"{pre}boss{stage}", 1)
        else:
            pages, mult = rules.play_gold(setup, g.GOLD_TABLE, rules.mute, lambda a, b: rules.HUGE, settle, watch)
            add(f"{pre}pages", pages)
        add(f"{pre}mult", mult)
        win = min(tally[0], CAP10) / 10
        add(f"{pre}all", win)
        if win <= 0:
            add(f"{pre}zero", 0)
        if win >= g.WINCAP:
            add(f"{pre}cap", win)
        return win

    if mode in g.BUY:
        for _ in range(n):
            add("round", feature(g.BUY[mode], g.BUY[mode]["feature"], ""))
        return dict(m)
    setup = g.SPIN[mode]
    for _ in range(n):
        hp = list(setup["hp"])
        spin = rules.play_spin(g.BASE_TABLE, rules.deal_board(g.BASE_TABLE), hp, 1, rules.mute, rewards=g.BASE_REWARDS,
                               season_share=setup["season_share"])
        stages = [rules.boss_stage(g.FULL_HP[s] - hp[s]) for s in (4, 5)]
        bosses = rules.boss_prizes(hp, rules.mute) / 10
        win, kills = spin.win / 10 + bosses, sum(spin.kills)
        add("clusterWin", spin.clusters / 10)
        add("prizeWin", spin.prizes / 10)
        add("bossWin", bosses)
        add("tumbles", spin.tumbles)
        add("baseRound", win)
        for stage in stages:
            if stage:
                add(f"boss{stage}", 1)
        for s in range(4):
            if spin.kills[s]:
                add(f"beast{s}", spin.kills[s])
        for k in range(1, 5):
            if kills >= k:
                add(f"kill{k}", win)
        if win:
            add("hit", win)
        if spin.strikes:
            add("strike", win)
        if not kills and any(0 < hp[s] <= 20 for s in range(4)):
            add("nearMiss", win)
        if spin.feature:
            add(spin.feature, win)
            win += feature(g.NATURAL_FEATURE[spin.feature], spin.feature, "S." if spin.feature == "season" else "G.")
        add("round", min(win, g.WINCAP))
    return dict(m)


def compare(mode, n, seed, ref, pool):
    """Runs one mode and prints it. Returns [(|z|, name)] of the named figures and of all."""
    parts = pool.map(rounds, [(mode, n // 16, seed * 1_000_003 + 7919 * i + sum(map(ord, mode))) for i in range(16)])
    n, m, r = n // 16 * 16, defaultdict(lambda: [0, 0.0, 0.0]), ref[mode]
    for part in parts:
        for key, row in part.items():
            for i in range(3):
                m[key][i] += row[i]
    print(f"\n== {mode}: python {n:,} rounds, C++ {r['n']:,}, seed {seed}")
    scores = []
    for key in sorted(k for k, v in r.items() if isinstance(v, dict) and not k.startswith("cell_") and k != "cap"):
        a, b = m.get(key, [0, 0, 0]), r[key]
        pa, pb = a[0] / n, b["p"]
        both = 2 if "boss" in key and key != "bossWin" else 1  # two bosses, one counter
        se_p = math.sqrt(pb * max(both - pb, 0) / both * (1 / n + 1 / r["n"]))
        zp = (pa - pb) / se_p if se_p else 0
        ma = a[1] / a[0] if a[0] else 0
        se_m = b["sd"] * math.sqrt(1 / max(a[0], 1) + 1 / max(b["n"], 1))
        zm = (ma - b["mean"]) / se_m if se_m and a[0] >= 100 else 0
        z = max(abs(zp), abs(zm))
        scores.append((z, key))
        rate = f"1/{1 / pa:.1f}" if 0 < pa < 0.5 else f"{pa:.4f}"
        rate_ref = f"1/{1 / pb:.1f}" if 0 < pb < 0.5 else f"{pb:.4f}"
        flag = "" if z <= 3 else "  <-- over 3" + ("" if key in NAMED else " (not a named figure)")
        print(f"  {'*' if key in NAMED else ' '} {key:<11} rate {rate:>10} ref {rate_ref:>10} z {zp:+5.2f} | "
              f"mean {ma:>10.4f} ref {b['mean']:>10.4f} z {zm:+5.2f}{flag}")
    return scores


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("modes", nargs="*")
    ap.add_argument("--scale", type=float, default=1)
    ap.add_argument("--seed", type=int, default=1)
    args = ap.parse_args()
    g.check_params()
    ref = json.load(open(os.path.join(HERE, "natural_ref.json"), encoding="utf-8"))
    everything, failed = [], []
    with Pool(4) as pool:
        for mode in args.modes or g.MODES:
            n = int(ROUNDS[mode] * args.scale)
            scores = compare(mode, n, args.seed, ref, pool)
            everything += [(z, mode, k) for z, k in scores]
            if any(z > 3 and k in NAMED for z, k in scores):
                over = [k for z, k in scores if z > 3 and k in NAMED]
                print(f"  {mode}: over 3 on {over}; second run, new seeds, twice the rounds")
                again = {k: z for z, k in compare(mode, 2 * n, args.seed + 100, ref, pool)}
                if any(z > 3 and k in NAMED for k, z in again.items()):
                    failed.append(mode)
    everything.sort(reverse=True)
    named = [e for e in everything if e[2] in NAMED]
    print("\n* = figures named in the brief;", len(named), "of", len(everything), "comparisons")
    print("largest |z|, named:", [(round(z, 2), n, k) for z, n, k in named[:5]])
    print("largest |z|, all:  ", [(round(z, 2), n, k) for z, n, k in everything[:5]])
    print("RESULT:", f"FAIL {failed}" if failed else "PASS")
    sys.exit(bool(failed))


if __name__ == "__main__":
    main()
