"""What the published books and weights really give, against MATH_GATE section 8. Writes design/measured.json.

    python design/check_books.py --rows <rows dir>      # the facts per book come from the verifier's own replay
    python design/measure.py <rows dir>

Every rate is weighted by the published lookup tables. The reference for the paid spin is math-proto/metrics.json (200 million
hands of the prototype). Exits 1 when a rate the brief protects is more than 5% off, or RTP / deviation is out of its band.
"""

import csv
import json
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from check_books import CAP, MODES, OLD_KEY, PRICE  # noqa: E402

PUBLISH = os.path.join(HERE, "..", "library", "publish_files")
METRICS = json.load(open("/Users/stone/stake-engine/new-games/lake-thing/math-proto/metrics.json", encoding="utf-8"))
WANT = {"base": 96.02, "tipoff": 96.03, "twologs": 96.04, "holdstill": 96.05, "thisbig": 96.06, "endtoend": 96.07, "evenbigger": 96.08}


def quantile(x, q, at):
    order = np.argsort(x)
    return [float(x[order][min(np.searchsorted(np.cumsum(q[order]), a), len(x) - 1)]) for a in at]


def one(p):
    return f"1/{1 / p:,.1f}" if p > 0 else "-"


def main(rows_dir):
    out, bad = {}, []
    for mode in MODES:
        r = np.load(os.path.join(rows_dir, f"{mode}.npy"))
        w = np.array([int(row[1]) for row in csv.reader(open(os.path.join(PUBLISH, f"lookUpTable_{mode}_0.csv"), encoding="utf-8"))], float)
        pay = np.array([int(row[2]) for row in csv.reader(open(os.path.join(PUBLISH, f"lookUpTable_{mode}_0.csv"), encoding="utf-8"))])
        assert (pay == r["pay"]).all()
        q, x, cost = w / w.sum(), r["pay"] / 100, PRICE[mode]
        mean = float((q * x).sum())
        rate = lambda test: float(q[test].sum())  # noqa: E731
        m = out[mode] = {
            "books": len(r), "price": cost, "rtp": 100 * mean / cost, "sd": float(np.sqrt((q * (x - mean) ** 2).sum()) / cost), "hit": rate(x > 0),
            "atLeastPrice": rate(x >= cost), "belowHalfPrice": rate(x < cost / 2), "maxWinOneIn": 1 / rate(r["pay"] == CAP), "maxWinBooks": int((r["pay"] == CAP).sum()),
            "min": float(x.min()), "quantiles": dict(zip(("p10", "p25", "p50", "p75", "p90", "p99", "p999"), quantile(x, q, (.1, .25, .5, .75, .9, .99, .999)))),
            "ge": {str(t): rate(x >= t) for t in (1, 2, 5, 10, 25, 50, 100, 200, 500, 1000, 5000)},
            "etl40": float((q * x)[x >= 40 * cost].sum() / cost), "maxEvents": int(r["events"].max()), "meanEvents": float((q * r["events"]).sum()),
            "distinctPays": len(np.unique(pay)),
        }
        if abs(m["rtp"] - WANT[mode]) > 0.0005:
            bad.append((mode, "rtp", m["rtp"]))
        spin = mode not in ("holdstill", "thisbig", "evenbigger")
        if spin:
            m["paid"] = {
                "ways": float((q * r["ways"]).sum() / 100), "lake": float((q * np.minimum(r["lake"], CAP)).sum() / 100), "lineHit": rate(r["ways"] > 0),
                "near": rate(r["near"] > 0), "stirred": rate(r["stirred"] > 0), "twoGaps": rate(r["gaps"] == 2), "filled": rate(r["filled"] > 0), "bridge": rate(r["bridge"] > 0),
                "jamLands": rate(r["jars"] > 0), "jamHits": rate(r["jarsHit"] > 0), "anyBread": rate(r["lake"] > 0),
                "hold": rate(r["feature"] == 1), "big": rate(r["feature"] == 2), "feature": rate(r["feature"] > 0),
                "holdMean": float((q * r["fpay"])[r["feature"] == 1].sum() / 100 / max(rate(r["feature"] == 1), 1e-30)),
                "bigMean": float((q * r["fpay"])[r["feature"] == 2].sum() / 100 / max(rate(r["feature"] == 2), 1e-30)),
                "run": {str(n): rate(r["run"] == n) for n in range(1, 7)}, "steps": {str(n): rate(r["steps"] >= n) for n in range(1, 9)},
                "filledMean": float((q * r["lake"])[r["filled"] > 0].sum() / 100 / max(rate(r["filled"] > 0), 1e-30)), "filledMin": float(r["lake"][r["filled"] > 0].min() / 100) if (r["filled"] > 0).any() else None,
                "scatters": {str(n): rate(r["scatters"] == n) for n in range(5)},
            }
            nat, p = METRICS[OLD_KEY[mode]]["x"], m["paid"]
            m["against"] = {}
            for ours, theirs, guarded in (("near", "near", 1), ("stirred", "stretch", 1), ("bridge", "bridge", 1), ("jamHits", "mus", 1), ("hold", "fa", 1), ("big", "fb", 1),
                                          ("run2", "r2", 1), ("run3", "r3", 1), ("jamLands", "mus_land", 0), ("anyBread", "any", 0), ("lineHit", "line_hit", 0), ("ways", "line", 0), ("lake", "coin", 0)):
                if nat[theirs]:
                    got = p["run"][ours[3:]] if ours.startswith("run") else p[ours]
                    off = got / nat[theirs] - 1
                    m["against"][ours] = {"published": got, "prototype": nat[theirs], "off": off}
                    # MATH_GATE counts features as 1/153.1 and 1/2,442 (measured); the drawn odds are exactly 1/153 and 1/2,450
                    if guarded and abs(off) > 0.05:
                        bad.append((mode, ours, off))
        else:
            m["feature"] = {name: float((q * r[name]).sum()) for name in ("fways", "fspins", "fstirred", "ffilled", "fjars", "fjarsHit", "fopen", "fbread")}
            m["feature"]["sixOpen"] = rate(r["fopen"] == 6)
        print(f"{mode:<11} RTP {m['rtp']:.4f}%  SD {m['sd']:.2f}  hit {100 * m['hit']:.2f}%  >=price {100 * m['atLeastPrice']:.1f}%  median {m['quantiles']['p50']:.1f}  p99 {m['quantiles']['p99']:.1f}  "
              f"25,000x 1/{m['maxWinOneIn']:,.0f} ({m['maxWinBooks']} books)  min {m['min']}  etl40 {m['etl40']:.3f}  events max {m['maxEvents']}")
        if spin:
            print("            " + "  ".join(f"{k} {one(v['published']) if k not in ('ways', 'lake') else round(v['published'], 4)} ({100 * v['off']:+.1f}%)" for k, v in m["against"].items()))
            print(f"            hold mean {p['holdMean']:.2f}  big mean {p['bigMean']:.1f}  filled mean {p['filledMean']:.1f} min {p['filledMin']}  runs " + " ".join(f"{n}:{one(v)}" for n, v in p["run"].items()))
    if not 21 <= out["base"]["sd"] <= 40:
        bad.append(("base", "sd", out["base"]["sd"]))
    rtps = [out[m]["rtp"] for m in MODES]
    if rtps != sorted(rtps):
        bad.append(("rtp order", rtps))
    with open(os.path.join(HERE, "measured.json"), "w", encoding="utf-8") as handle:
        json.dump(out, handle, indent=1)
    print("MEASURE", "FAIL" if bad else "PASS", bad or "")
    return bool(bad)


if __name__ == "__main__":
    sys.exit(main(sys.argv[1]))
