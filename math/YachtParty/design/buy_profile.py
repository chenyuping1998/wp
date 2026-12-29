"""Shape of every buy mode from the published lookup tables (2026-12-06 buy-price round).

    /Applications/anaconda3/envs/math-sdk/bin/python games/YachtParty/design/buy_profile.py [publish_dir ...]

Per buy mode, weighted by the lookup table (what a player who buys gets):
    mean (x bet), RTP, median / cost, P(win >= cost), P(win >= 5 x cost), SD / cost,
    20,000x one in N, plus the p10 / p25 / p75 / p90 quantiles over cost.
Reads only index.json + lookUpTable_<mode>_0.csv, so it works on any publish folder (the v1 backup too).
"""
import csv
import json
import sys
from pathlib import Path

import numpy as np

GAME = Path(__file__).resolve().parent.parent
CAP = 2_000_000


def profile(pub: Path):
    index = json.load(open(pub / "index.json"))
    rows = []
    for m in index["modes"]:
        name, cost = m["name"], float(m["cost"])
        lut = np.array([[int(v) for v in r] for r in csv.reader(open(pub / m["weights"])) if r], dtype=np.int64)
        w = lut[:, 1].astype(np.float64)
        p = w / w.sum()
        x = lut[:, 2] / 100.0
        o = np.argsort(x, kind="stable")
        cdf = np.cumsum(p[o])
        q = lambda f: float(x[o][np.searchsorted(cdf, f)])  # noqa: E731
        mean = float(p @ x)
        sd = float(np.sqrt(p @ (x - mean) ** 2))
        cap = p[lut[:, 2] >= CAP].sum()
        rows.append({
            "mode": name, "cost": cost, "books": len(lut), "mean": mean, "rtp": mean / cost,
            "median/cost": q(0.5) / cost, "P>=cost": float(p[x >= cost].sum()),
            "P>=5cost": float(p[x >= 5 * cost].sum()), "sd/cost": sd / cost,
            "cap 1 in": (1 / cap) if cap else float("inf"),
            "p10/cost": q(0.10) / cost, "p25/cost": q(0.25) / cost, "p75/cost": q(0.75) / cost,
            "p90/cost": q(0.90) / cost, "P<0.2cost": float(p[x < 0.2 * cost].sum()),
        })
    return rows


def main():
    dirs = [Path(a) for a in sys.argv[1:]] or [GAME / "library" / "publish_files"]
    for pub in dirs:
        print(f"== {pub}")
        print(f"{'mode':14s} {'cost':>6s} {'books':>7s} {'mean x':>9s} {'RTP':>8s} {'med/c':>6s} {'P>=c':>7s} "
              f"{'P>=5c':>7s} {'SD/c':>6s} {'20000x 1 in':>12s} {'p10/c':>6s} {'p25/c':>6s} {'p75/c':>6s} "
              f"{'p90/c':>6s} {'P<0.2c':>7s}")
        for r in profile(pub):
            print(f"{r['mode']:14s} {r['cost']:6g} {r['books']:7d} {r['mean']:9.3f} {r['rtp'] * 100:7.4f}% "
                  f"{r['median/cost']:6.3f} {r['P>=cost'] * 100:6.2f}% {r['P>=5cost'] * 100:6.3f}% {r['sd/cost']:6.2f} "
                  f"{r['cap 1 in']:12,.0f} {r['p10/cost']:6.3f} {r['p25/cost']:6.3f} {r['p75/cost']:6.3f} "
                  f"{r['p90/cost']:6.3f} {r['P<0.2cost'] * 100:6.2f}%")


if __name__ == "__main__":
    main()
