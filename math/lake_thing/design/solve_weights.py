"""Lookup-table weights for lake_thing, solved directly (no Rust optimizer).

    python design/solve_weights.py [mode ...]

Every criteria is the natural game conditioned on one cell of a partition (game_config.GameConfig.QUOTAS), and every cell's
probability is exact, because the cells are defined by what is DRAWN (deck, number of SCATTERs). So the cycle of the
features, how often the lake stirs and is filled and how often JAM lands are the prototype's, up to sampling noise.

Money is closed as MATH_GATE section 7 asks: only HOLD STILL moves (its mean, by `tilt`), never the stir, the fill, the JAM or
the ways. Inside a cell all books weigh the same, times one constant below a payout and another from it up;
`tilt` = above / below, 1.0 = the natural shape. The other cells are put on their own natural mean (natural_ref.json), which
only takes the sampling noise of their books out. That noise sits in a few big books, so the payout is far up the tail (SPLIT):
splitting at the mean instead pushed every pair of touching logs in base down by 13%. Modes with a single cell split at the mean.
Books that reached 25,000x are one group whatever criteria dealt them. What the cap takes comes from the plainest cell.

Output: publish_files/lookUpTable_<mode>_0.csv and design/weights_report.json.
"""

import csv
import json
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [os.path.join(HERE, ".."), os.path.join(HERE, "..", "..", "..")]
from game_config import COST, MODES, RTP, WINCAP  # noqa: E402

LIB = os.path.join(HERE, "..", "library")
TOTAL = 1 << 50
CAP = WINCAP * 100
# Share of the mode's RTP paid by 25,000x books. base: MATH_GATE section 6 (0.004-0.005, it carries the deviation). The others
# keep their natural rate (`None`), with 1 in 15 million hands as the floor (the platform's is 1 in 20 million).
CAP_RTP = {"base": 0.005}
CAP_FLOOR = 1 / 15e6
SPLIT = {"cold": 10, "warm": 25, "gap": 25, "logs": 25, "hold": 50, "big": 200}  # x bet; other cells: their mean
CLOSES = "hold"  # the cell that closes the RTP of a mode with more than one


def natural():
    return json.load(open(os.path.join(HERE, "natural_ref.json"), encoding="utf-8"))


def two_factor(x, prob, mean, split):
    """Per-book probabilities: total `prob`, mean `mean`, one constant on each side of `split`."""
    low = x < split
    a = np.array([[low.sum(), (~low).sum()], [x[low].sum(), x[~low].sum()]], float)
    c = np.linalg.solve(a, [prob, prob * mean])
    assert (c > 0).all(), ("target mean out of reach", prob, mean, x.mean(), c)
    return np.where(low, c[0], c[1]), c[1] / c[0]


def solve(mode, ref):
    cost, rtp, ref = COST[mode], RTP[mode], ref[mode]
    with open(f"{LIB}/lookup_tables/lookUpTable_{mode}.csv", encoding="utf-8") as handle:
        rows = [(int(r[0]), int(r[2])) for r in csv.reader(handle)]
    with open(f"{LIB}/lookup_tables/lookUpTableSegmented_{mode}.csv", encoding="utf-8") as handle:
        crit = np.array([r[1] for r in csv.reader(handle)])
    ids, pay = np.array([r[0] for r in rows]), np.array([r[1] for r in rows])
    assert (ids == np.arange(len(ids))).all() and len(crit) == len(ids)
    x, p, cap = pay / 100, np.zeros(len(pay)), pay >= CAP
    natural_cap = sum(c["p"] * c["cap"] for c in ref.values())
    p_cap = CAP_RTP[mode] * cost / WINCAP if mode in CAP_RTP else max(natural_cap, CAP_FLOOR)
    p[cap] = p_cap / cap.sum()
    plainest = max(ref, key=lambda c: ref[c]["p"])
    rate = {c: r["p"] * (1 - r["cap"]) for c, r in ref.items()}
    rate[plainest] -= p_cap - natural_cap
    mean = {c: r["meanBelowCap"] for c, r in ref.items()}
    closes = CLOSES if CLOSES in ref else plainest
    paid = p_cap * WINCAP + sum(rate[c] * mean[c] for c in ref if c != closes)
    mean[closes] = (rtp * cost - paid) / rate[closes]
    report = {"books": len(ids), "capBooks": int(cap.sum()), "capOneIn": 1 / p_cap, "capOneInNatural": 1 / natural_cap,
              "capRtp": p_cap * WINCAP / cost, "closes": closes, "closingFactor": mean[closes] / ref[closes]["meanBelowCap"], "cells": {}}
    for name in ref:
        i = np.flatnonzero((crit == name) & ~cap)
        p[i], tilt = two_factor(x[i], rate[name], mean[name], SPLIT.get(name, mean[name]))
        nat = ref[name]
        report["cells"][name] = {"books": len(i), "rate": rate[name], "oneIn": 1 / rate[name], "mean": mean[name], "naturalMean": nat["meanBelowCap"],
                                 "sampleMean": float(x[i].mean()), "rtpShare": rate[name] * mean[name] / cost, "tilt": float(tilt)}
        print(f"  {mode:<11} {name:<8} n {len(i):>6}  1/{1 / rate[name]:<10.2f} mean {mean[name]:>9.3f}  natural {nat['meanBelowCap']:>9.3f}  sample {x[i].mean():>9.3f}  "
              f"rtp {rate[name] * mean[name] / cost:.4f}  tilt {tilt:.3f}{'' if 0.67 <= tilt <= 1.5 else '   <-- outside 0.67-1.5'}")
    assert abs(p.sum() - 1) < 1e-9 and (p > 0).all(), p.sum()
    w = np.maximum(np.rint(p * TOTAL), 1).astype(np.int64)
    got = float((w * x).sum() / w.sum() / cost)
    assert abs(got - rtp) < 5e-7, (mode, got, rtp)
    q = w / w.sum()
    report["rtp"], report["sd"] = got, float(np.sqrt((q * (x - (q * x).sum()) ** 2).sum()) / cost)
    with open(f"{LIB}/publish_files/lookUpTable_{mode}_0.csv", "w", encoding="utf-8") as handle:
        handle.writelines(f"{a},{b},{c}\n" for a, b, c in zip(ids.tolist(), w.tolist(), pay.tolist()))
    print(f"  {mode:<11} RTP {got * 100:.5f}%  SD {report['sd']:.2f} x price  cap 1 in {1 / p_cap:,.0f} (natural {1 / natural_cap:,.0f}, {cap.sum()} books)  "
          f"closing factor on {closes}: {report['closingFactor']:.4f}")
    return report


def main(modes=None):
    ref, path = natural(), os.path.join(HERE, "weights_report.json")
    report = json.load(open(path, encoding="utf-8")) if os.path.exists(path) else {}
    for mode in modes or MODES:
        report[mode] = solve(mode, ref)
    with open(path, "w", encoding="utf-8") as handle:
        json.dump({m: report[m] for m in MODES if m in report}, handle, indent=1)
    return report


if __name__ == "__main__":
    main(sys.argv[1:])
