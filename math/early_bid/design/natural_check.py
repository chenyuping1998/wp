"""Natural-probability cross-check: our Python rules (game_calculations.py) against the prototype swan.cpp.

    python design/natural_check.py [--spins 2000000] [--features 100000] [--ref design/natural_ref.json]

The reference file comes from design/natural_ref.cpp (the prototype's own spin/fa/fb, 200M spins). Every line prints a
z score; |z| > 4 fails. Same rule functions as the books, no events kept, no criteria, no rejection.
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


def watch_spin(m, z, win10, scatters):
    """Same counters as spinRow() in natural_ref.cpp. m[name] = [n, sum, sum of squares]."""
    w = win10 / 10

    def add(name, value):
        row = m[name]
        row[0] += 1
        row[1] += value
        row[2] += value * value

    up = any(z["digits"])
    if up:
        add("paddle", w)
        if not win10:
            add("paddleNoWin", 0)
        if not z["line"] and scatters < 3:
            add("paddleDead", 0)
    if win10:
        add(f"len{z['length']}", w)
        if any(z["digits"][z["length"]:]):
            add("voidGap", w)
    if z["asleep"]:
        add("swan", w)
    if z["woke"]:
        add("woke", w)
    add("bids", z["bids"])
    add("push", z["pushes"])
    add("line", z["line"] / 10)
    return add


def spins(job):
    mode, n, seed = job
    random.seed(seed)
    m, table = defaultdict(lambda: [0, 0.0, 0.0]), g.SPIN[mode]
    for _ in range(n):
        grid, cells = rules.draw_board(table)
        z = rules.play_spin(table, 1, grid, rules.mute)
        win10, sc = min(z["win"], CAP10), len(cells)
        add = watch_spin(m, z, win10, sc)
        add("all", win10 / 10)
        if win10:
            add("hit", win10 / 10)
        cell = ("cell_A" if sc == 3 else "cell_B" if sc > 3 else "cell_0" if not win10 else
                "cell_bid3" if z["length"] >= 3 else "cell_bid2" if z["length"] == 2 else "cell_line")
        add(cell, win10 / 10)
        if sc == 2:
            add("sc2", win10 / 10)
    return dict(m), []


def features(job):
    name, n, seed = job
    random.seed(seed)
    m, values = defaultdict(lambda: [0, 0.0, 0.0]), []
    kind, mode = name.split("_")
    setup = (g.FEATURE_A if kind == "A" else g.FEATURE_B)[mode]

    def add(key, value):
        row = m[key]
        row[0] += 1
        row[1] += value
        row[2] += value * value

    for _ in range(n):
        if kind == "A":
            tally, info = [0], defaultdict(int)

            def settle(win10):
                tally[0] += win10
                return tally[0] >= CAP10

            def watch(z, scatters, _reserve):
                watch_spin(m, z, z["win"], len(scatters))
                info["bids"] += z["bids"]
                info["retrig"] += len(scatters) >= 2

            out = rules.play_reserve(setup["table"], setup["start"], rules.mute, lambda total: None, settle, watch)
            win = min(tally[0], CAP10) / 10
            add("spins", out["spins"])
            add("bidsTotal", info["bids"])
            add("reserveEnd", out["reserve"])
            add("retrig", info["retrig"])
            if info["retrig"]:
                add("anyRetrig", win)
        else:
            z = rules.play_sale(setup["table"], setup["start"], rules.mute, "freegame")
            win = min(z["win"], CAP10) / 10
            add(f"len{z['length']}", win)
            for key, value in (("pushes", z["pushes"]), ("line", z["line"] / 10), ("bidsTotal", z["bids"]),
                               ("wins", z["count"])):
                add(key, value)
            if z["pushes"] >= g.SALE_MAX_STEPS:
                add("stepCap", win)
        add("all", win)
        if not win:
            add("zero", 0)
        if win >= g.WINCAP:
            add("cap", win)
        values.append(win)
    return dict(m), values


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--spins", type=int, default=2_000_000)
    ap.add_argument("--features", type=int, default=100_000)
    ap.add_argument("--ref", default=os.path.join(HERE, "natural_ref.json"))
    args = ap.parse_args()
    g.check_params()
    ref = json.load(open(args.ref, encoding="utf-8"))
    worst, failed = [], 0
    with Pool(4) as pool:
        for name in ("base", "warm", "packed", "A_natural", "A_reserve", "A_grandreserve", "B_glove", "B_grandglove"):
            func, total = (spins, args.spins) if name in g.SPIN else (features, args.features)
            if name in ("warm", "packed"):
                total //= 2
            parts = pool.map(func, [(name, total // 16, 9_000_000 + 1000 * len(name) + i) for i in range(16)])
            n = total // 16 * 16
            m, values = defaultdict(lambda: [0, 0.0, 0.0]), []
            for part, vals in parts:
                values += vals
                for key, row in part.items():
                    for i in range(3):
                        m[key][i] += row[i]
            values.sort()
            r = ref[name]
            print(f"\n== {name}: python {n:,} vs swan.cpp {r['n']:,}")
            for key in sorted(set(m) | {k for k, v in r.items() if isinstance(v, dict)}):
                a, b = m.get(key, [0, 0, 0]), r.get(key, {"p": 0, "mean": 0, "sd": 0, "n": 0})
                scale = 10.5 if name.startswith("A_") else 1  # counters per spin, book count n
                pa, pb = a[0] / n, b["p"]
                per_unit = b["n"] >= b["p"] * r["n"] * 0.5
                se_p = math.sqrt(max(pb * max(1 - pb / scale, 1e-9), 1e-12) * (1 / n + 1 / r["n"])) if per_unit else 1
                if name.startswith("A_") and key not in ("all", "cap", "zero", "anyRetrig"):
                    se_p = math.sqrt(max(pb, 1e-12) * (1 / n + 1 / r["n"])) * 1.3  # several per round, clustered
                zp = (pa - pb) / se_p if se_p else 0
                ma = a[1] / a[0] if a[0] else 0
                se_m = b["sd"] * math.sqrt(1 / max(a[0], 1) + 1 / max(b["n"], 1))
                zm = (ma - b["mean"]) / se_m if se_m and a[0] >= 30 else 0
                if pb in (0, 1) and pa == pb:
                    zp = 0
                flag = ""
                if max(abs(zp), abs(zm)) > 4:
                    flag, failed = "  <-- FAIL", failed + 1
                worst.append((max(abs(zp), abs(zm)), name, key))
                rate = f"1/{1 / pa:.1f}" if 0 < pa < 0.5 else f"{pa:.4f}"
                rate_ref = f"1/{1 / pb:.1f}" if 0 < pb < 0.5 else f"{pb:.4f}"
                print(f"  {key:<12} rate {rate:>10} ref {rate_ref:>10} z {zp:+5.2f} | mean {ma:>10.4f} ref {b['mean']:>10.4f} z {zm:+5.2f}{flag}")
            for q in ("q01", "q05", "q10", "q25", "q50", "q75", "q90", "q95", "q99"):
                if q in r and values:
                    p = int(q[1:]) / 100
                    at = values[int(p * (len(values) - 1))]
                    below = sum(v < r[q] for v in values) / n
                    upto = sum(v <= r[q] for v in values) / n
                    gap = max(0, below - p, p - upto) / math.sqrt(p * (1 - p) / n)
                    failed += gap > 4
                    worst.append((gap, name, q))
                    print(f"  {q}: {at:.1f} ref {r[q]:.1f} z {gap:.2f}")
    worst.sort(reverse=True)
    print("\nlargest |z|:", [(round(z, 2), n, k) for z, n, k in worst[:6]], "of", len(worst), "comparisons")
    print("RESULT:", "FAIL" if failed else "PASS")
    sys.exit(bool(failed))


if __name__ == "__main__":
    main()
