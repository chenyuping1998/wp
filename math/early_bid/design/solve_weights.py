"""Lookup-table weights for Sold to the Swan, solved directly (no Rust optimizer).

    python design/solve_weights.py [mode ...]

Every criteria is the natural game conditioned on one cell of a partition (game_config._spin_mode), so the job is only to
give each cell its probability and its mean. Inside a cell every book has the same weight, times one constant below the
target mean and another above it; `tilt` = above / below, 1.0 = the natural shape. Books that reached 25,000x are one
group whatever criteria dealt them. What is left goes to the dead spins ("0"), all equal.

Natural cell rates and means: design/natural_ref.json (swan.cpp, 200M spins). Output: publish_files/lookUpTable_<mode>_0.csv
and design/weights_report.json.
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

# Share of the mode's RTP paid by 25,000x books. Spin modes: chosen (the natural rate is far below the platform's
# 1-in-20M floor). Buys: close to the natural rate measured on swan.cpp.
CAP_RTP = {
    "base": 0.008, "warm": 0.003, "packed": 0.003,
    "reserve": 0.003, "glove": 0.0186, "grandreserve": 0.007, "grandglove": 0.109,
}
# Free-game rates of the spin modes. fgA/fgB: (rate, mean of the whole round, None = natural mean x the common factor).
FEATURES = {
    "base": {"fgA": (0.00645, 0.364 / 0.00645), "fgB": (0.000333, 0.077 / 0.000333)},
    "warm": {"fgA": (0.0326, None), "fgB": (0.0020, None)},
    "packed": {"fgA": (None, None), "fgB": (None, None)},
}
NON_FEATURE = {"line": "cell_line", "bid2": "cell_bid2", "bid3": "cell_bid3"}


def natural():
    return json.load(open(os.path.join(HERE, "natural_ref.json"), encoding="utf-8"))


def fence_targets(mode, ref):
    """{criteria: (probability, mean bet multiple)} for one mode, and the common factor on the free means."""
    cost, rtp, p_cap = COST[mode], RTP[mode], CAP_RTP[mode] * COST[mode] / WINCAP
    if mode not in FEATURES:
        rest = 1 - p_cap
        return {"feature": (rest, (rtp - CAP_RTP[mode]) * cost / rest)}, None
    r, feats = ref[mode], FEATURES[mode]
    # natural mean of a triggered round: its paid spin + the feature, rounds paying nothing are never dealt
    nat = {
        "fgA": (r["cell_A"]["p"], (r["cell_A"]["mean"] + ref["A_natural"]["all"]["mean"]) / (1 - ref["A_natural"]["zero"]["p"])),
        "fgB": (r["cell_B"]["p"], r["cell_B"]["mean"] + ref["B_glove"]["all"]["mean"]),
    }
    rates = {f: feats[f][0] or nat[f][0] for f in feats}
    scale = (1 - p_cap - sum(rates.values())) / (1 - nat["fgA"][0] - nat["fgB"][0])
    fixed, free = {}, {}
    for f in feats:
        (fixed if feats[f][1] else free)[f] = (rates[f], feats[f][1] or nat[f][1])
    for f, cell in NON_FEATURE.items():
        free[f] = (r[cell]["p"] * scale, r[cell]["mean"])
    need = (rtp - CAP_RTP[mode]) * cost - sum(p * m for p, m in fixed.values())
    factor = need / sum(p * m for p, m in free.values())
    return {**fixed, **{f: (p, m * factor) for f, (p, m) in free.items()}}, factor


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
        report["fences"][name] = {"books": len(i), "rate": prob, "oneIn": 1 / prob, "mean": mean,
                                  "rtpShare": prob * mean / cost, "sampleMean": float(x[i].mean()), "tilt": float(tilt)}
        print(f"  {mode:<12} {name:<8} n {len(i):>6}  1/{1 / prob:<10.2f} mean {mean:>9.3f}  sample {x[i].mean():>9.3f}  "
              f"rtp {prob * mean / cost:.4f}  tilt {tilt:.3f}{'' if 0.7 <= tilt <= 1.4 else '   <-- outside 0.7-1.4'}")
    dead = np.flatnonzero(crit == "0")
    left = 1 - p.sum()
    if len(dead):
        assert left > 0 and (pay[dead] == 0).all()
        p[dead] = left / len(dead)
        report["fences"]["0"] = {"books": len(dead), "rate": left}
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
    print(f"  {mode:<12} RTP {got * 100:.6f}%  cap 1 in {report['capOneIn']:,.0f} ({report['capBooks']} books)")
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
