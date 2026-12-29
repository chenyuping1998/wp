"""Synthetic lookup table for a buy mode from natural free-game samples, checked by stakecli (Tan Lines, 12-16).

    python3 games/tan_lines/design/buy_estimate.py --out <dir> --mode bonus --cost 100 --rtp 0.9605 \
        --fence <payouts file>:<odds> [--fence ...] [--wincap 0.002]
    STAKE_NO_UPDATE_CHECK=1 stakecli compliance <dir>

One fence per opening ladder step (one for a plain buy, six for DRAW), each the natural sample of that step
(fg_tail_experiment.py --start k --dump) with the two flat factors of natural_features.py. Every fence's mean is
its natural mean x one common factor, so the buy keeps the natural value ratio between steps and pays rtp x cost
in total; the odds are the fence rates (they are what the optimizer must be told: quota only sets book counts).
"""
import argparse
import json
import math
import os
import statistics


def two_factor(xs, mean):
    lo = [x for x in xs if x < mean]
    hi = [x for x in xs if x >= mean]
    L, H, SL, SH = len(lo), len(hi), sum(lo), sum(hi)
    det = L * SH - H * SL
    a = (SH - mean * H) / det
    b = (mean * L - SL) / det
    if a < 0 or b < 0:
        raise SystemExit(f"fence mean {mean} is outside what two flat factors can reach")
    return [a if x < mean else b for x in xs]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", required=True)
    ap.add_argument("--mode", required=True)
    ap.add_argument("--cost", type=float, required=True)
    ap.add_argument("--rtp", type=float, required=True)
    ap.add_argument("--fence", action="append", required=True)
    ap.add_argument("--wincap", type=float, default=0.003)
    ap.add_argument("--cap", type=float, default=25000)
    a = ap.parse_args()
    fences = []
    for f in a.fence:
        path, odds = f.rsplit(":", 1)
        xs = [min(float(v), a.cap - 1) for v in open(path) if v.strip()]
        fences.append((path, float(odds), xs))
    tot = sum(o for _, o, _ in fences)
    p_cap = a.wincap * a.cost / a.cap
    budget = (a.rtp - a.wincap) * a.cost       # paid by the fences, per buy
    natural = sum(o / tot * statistics.mean(xs) for _, o, xs in fences)
    factor = budget / ((1 - p_cap) * natural)
    rows = [(a.cap, p_cap)]
    print(f"{a.mode} cost {a.cost:g}: natural average {natural:.0f}x, every fence mean x {factor:.3f}")
    for path, o, xs in fences:
        p = (1 - p_cap) * o / tot
        mean = factor * statistics.mean(xs)
        w = two_factor(xs, mean)
        rows += [(x, p * wi) for x, wi in zip(xs, w)]
        below = sum(wi for x, wi in zip(xs, w) if x < a.cost)
        print(f"   {os.path.basename(path)}: rate {p:.4f} (rtp share {p * mean / a.cost:.5f})  natural {statistics.mean(xs):.0f}x"
              f" -> mean {mean:.0f}x ({mean / a.cost:.2f} of cost)  under the price {below:.0%}")
    scale = 1e13
    os.makedirs(a.out, exist_ok=True)
    with open(os.path.join(a.out, f"lookUpTable_{a.mode}_0.csv"), "w") as fh:
        for i, (x, p) in enumerate(rows):
            fh.write(f"{i},{max(1, round(p * scale))},{round(x * 100)}\n")
    json.dump({"modes": [{"name": a.mode, "cost": a.cost, "events": f"books_{a.mode}.jsonl.zst",
                          "weights": f"lookUpTable_{a.mode}_0.csv"}]}, open(os.path.join(a.out, "index.json"), "w"))
    mu = sum(x * p for x, p in rows)
    sd = math.sqrt(sum(p * (x - mu) ** 2 for x, p in rows))
    print(f"   rtp {mu / a.cost:.4f}  sd {sd / a.cost:.2f} per cost  cap 1 in {1 / p_cap:,.0f} buys")


if __name__ == "__main__":
    main()
