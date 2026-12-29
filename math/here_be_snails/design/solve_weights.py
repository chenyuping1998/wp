"""Lookup-table weights for Here Be Snails, solved directly (no Rust optimizer).

    python design/solve_weights.py [mode ...]

Every criteria is the natural game conditioned on one cell of a partition (game_config._spin_mode), so the job is only to
give each cell its probability and its mean. Inside a cell every book has the same weight, times one constant below the
target mean and another above it; `tilt` = above / below, 1.0 = the natural shape. Books that reached 25,000x are one
group whatever criteria dealt them. What is left goes to the dead spins ("0"), all equal.

Natural cell rates and means: design/natural_ref.json (the C++ prototype). Output: publish_files/lookUpTable_<mode>_0.csv
and design/weights_report.json.
"""

import csv
import json
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [os.path.join(HERE, ".."), os.path.join(HERE, "..", "..", "..")]
from game_config import COST, MODES, RTP, SPIN, WINCAP  # noqa: E402

LIB = os.path.join(HERE, "..", "library")
TOTAL = 1 << 50
CAP = WINCAP * 100
CELLS = ("season", "gold", "boss", "multi", "basegame")

# Share of the mode's RTP paid by 25,000x books, close to the natural rate of the C++ prototype. Two are chosen instead:
# base (1 in 3.1 million, natural 1 in 3.6 million) and headcount (natural about 1 in 24 million, below the platform's
# 1-in-20-million floor).
CAP_RTP = {
    "base": 0.008, "salted": 0.008, "wounded": 0.0043,
    "headcount": 0.001, "gilt": 0.0453, "royalheadcount": 0.0208, "royalgilt": 0.0741,
}
# Paid spins per feature, base game only: one in 150, 70% of them HEAD COUNT. The antes keep their natural rates.
CYCLE = {"base": 150}


def natural():
    return json.load(open(os.path.join(HERE, "natural_ref.json"), encoding="utf-8"))


def fence_targets(mode, ref):
    """{criteria: (probability, mean bet multiple)} for one mode, and the common factor on the natural means."""
    cost, rtp, p_cap = COST[mode], RTP[mode], CAP_RTP[mode] * COST[mode] / WINCAP
    if mode not in SPIN:
        rest = 1 - p_cap
        return {"feature": (rest, (rtp - CAP_RTP[mode]) * cost / rest)}, None
    r = ref[mode]
    rate = {c: r[f"cell_{c}"]["p"] for c in CELLS}
    dead = r["cell_deadFeature"]["p"]  # a feature that pays nothing (1 in 170 of them) is never dealt
    features = rate["season"] + rate["gold"]
    if mode in CYCLE:
        share = SPIN[mode]["season_share"]
        rate["season"], rate["gold"] = share / CYCLE[mode], (1 - share) / CYCLE[mode]
    scale = (1 - p_cap - rate["season"] - rate["gold"]) / (1 - features - dead)
    for c in ("boss", "multi", "basegame"):
        rate[c] *= scale
    factor = (rtp - CAP_RTP[mode]) * cost / sum(rate[c] * r[f"cell_{c}"]["mean"] for c in CELLS)
    return {c: (rate[c], r[f"cell_{c}"]["mean"] * factor) for c in CELLS}, factor


def two_factor(x, prob, mean):
    """Per-book probabilities: total `prob`, mean `mean`, one constant on each side of the mean."""
    low = x < mean
    a = np.array([[low.sum(), (~low).sum()], [x[low].sum(), x[~low].sum()]], float)
    c = np.linalg.solve(a, [prob, prob * mean])
    assert (c > 0).all(), ("target mean out of reach", prob, mean, x.mean(), c)
    return np.where(low, c[0], c[1]), c[1] / c[0]


def solve(mode, ref):
    cost, rtp = COST[mode], RTP[mode]
    with open(f"{LIB}/lookup_tables/lookUpTable_{mode}.csv", encoding="utf-8") as handle:
        rows = [(int(r[0]), int(r[2])) for r in csv.reader(handle)]
    with open(f"{LIB}/lookup_tables/lookUpTableSegmented_{mode}.csv", encoding="utf-8") as handle:
        crit = np.array([r[1] for r in csv.reader(handle)])
    ids, pay = np.array([r[0] for r in rows]), np.array([r[1] for r in rows])
    assert (ids == np.arange(len(ids))).all() and len(crit) == len(ids)
    x, p, cap = pay / 100, np.zeros(len(pay)), pay >= CAP
    p[cap] = CAP_RTP[mode] * cost / WINCAP / cap.sum()
    targets, factor = fence_targets(mode, ref)
    report = {"books": len(ids), "capBooks": int(cap.sum()), "capOneIn": WINCAP / (CAP_RTP[mode] * cost),
              "commonFactor": factor, "fences": {}}
    for name, (prob, mean) in targets.items():
        i = np.flatnonzero((crit == name) & ~cap)
        p[i], tilt = two_factor(x[i], prob, mean)
        nat = ref[mode][f"cell_{name}"] if mode in SPIN else None
        report["fences"][name] = {"books": len(i), "rate": prob, "oneIn": 1 / prob, "mean": mean,
                                  "naturalRate": nat and nat["p"], "naturalMean": nat and nat["mean"],
                                  "rtpShare": prob * mean / cost, "sampleMean": float(x[i].mean()), "tilt": float(tilt)}
        print(f"  {mode:<15} {name:<8} n {len(i):>6}  1/{1 / prob:<10.2f} mean {mean:>9.3f}  sample {x[i].mean():>9.3f}  "
              f"rtp {prob * mean / cost:.4f}  tilt {tilt:.3f}{'' if 0.7 <= tilt <= 1.4 else '   <-- outside 0.7-1.4'}")
    dead = np.flatnonzero(crit == "0")
    left = 1 - p.sum()
    if len(dead):
        assert left > 0 and (pay[dead] == 0).all()
        p[dead] = left / len(dead)
        report["fences"]["0"] = {"books": len(dead), "rate": left, "naturalRate": ref[mode]["cell_0"]["p"]}
    else:
        assert abs(left) < 1e-9, left
    assert (p > 0).all()
    w = np.maximum(np.rint(p * TOTAL), 1).astype(np.int64)
    got = float((w * x).sum() / w.sum() / cost)
    assert abs(got - rtp) < 5e-7, (mode, got, rtp)
    report["rtp"] = got
    out = f"{LIB}/publish_files/lookUpTable_{mode}_0.csv"
    with open(out, "w", encoding="utf-8") as handle:
        handle.writelines(f"{a},{b},{c}\n" for a, b, c in zip(ids.tolist(), w.tolist(), pay.tolist()))
    print(f"  {mode:<15} RTP {got * 100:.6f}%  cap 1 in {report['capOneIn']:,.0f} ({report['capBooks']} books)")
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
