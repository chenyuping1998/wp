"""Player-facing numbers from the PUBLISHED weights: verifier facts per book x lookUpTable_<mode>_0.csv.

    python design/check_books.py --rows <rows dir> ; python design/measure.py <rows dir>

Writes design/measured.json and prints the same. Nothing here comes from the game code or from the books' criteria.
"""

import csv
import json
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
PUBLISH = os.path.join(HERE, "..", "library", "publish_files")
MODES = ("base", "warm", "packed", "reserve", "glove", "grandreserve", "grandglove")


def quantile(x, p, q):
    order = np.argsort(x, kind="stable")
    c = np.cumsum(p[order])
    return float(x[order][np.searchsorted(c, q * c[-1])])


def one_in(p):
    return round(1 / p, 2) if p > 0 else None


def measure(mode, cost, rows_dir):
    r = np.load(os.path.join(rows_dir, f"{mode}.npy"))
    table = [tuple(map(int, t)) for t in csv.reader(open(os.path.join(PUBLISH, f"lookUpTable_{mode}_0.csv")))]
    w = [t[1] for t in table]
    total = sum(w)
    assert len(w) == len(r) and all(t[2] == int(a) for t, a in zip(table, r["pay"])), "rows of another generation"
    exact = sum(a * t[2] for a, t in zip(w, table)) / (100 * total * cost)
    p, x = np.array(w, dtype=float) / total, r["pay"] / 100

    def prob(mask):
        return float(p[mask].sum())

    def mean(mask, v=x):
        return float((p[mask] * v[mask]).sum() / p[mask].sum()) if mask.any() else None

    def rtp(mask):
        return round(float((p[mask] * x[mask]).sum() / cost), 5)

    avg = float((p * x).sum())
    out = {
        "books": len(r), "cost": cost, "rtp": exact, "sdBet": float(np.sqrt((p * (x - avg) ** 2).sum())),
        "hit": prob(x > 0), "mean": avg, "maxWinOneIn": round(1 / prob(x >= 25000)), "capBooks": int((x >= 25000).sum()),
        "min": float(x.min()), "breakEven": prob(x >= cost), "atLeast5xPrice": prob(x >= 5 * cost),
        "distinctPayouts": int(len(np.unique(r["pay"]))),
    }
    out["sdPrice"] = out["sdBet"] / cost
    for q in (0.01, 0.10, 0.25, 0.50, 0.75, 0.90, 0.99):
        out[f"p{round(q * 100):02d}"] = quantile(x, p, q)
    out["atLeast"] = {str(k): one_in(prob(x >= k)) for k in (10, 20, 50, 100, 250, 1000, 5000)}
    out["rtpFrom40x"] = rtp(x >= 40 * cost)
    A, B, none = r["feature"] == 1, r["feature"] == 2, r["feature"] == 0
    if mode in ("base", "warm", "packed"):
        win = r["win"] > 0
        beats = {
            "paddleUp": r["up"] > 0, "paddleNoWin": (r["up"] > 0) & ~win, "twoOrMorePaddles": r["up"] >= 2,
            "raisePlus1": r["raise1"] > 0, "digits1": win & (r["len"] == 1), "digits1_value2up": win & (r["len"] == 1) & (r["value"] > 1),
            "digits2": win & (r["len"] == 2), "digits2plus": win & (r["len"] >= 2), "digits3": win & (r["len"] == 3), "digits4plus": win & (r["len"] >= 4),
            "swanBeat": r["asleep"] == 1, "swanWakes": r["woke"] == 1, "swanStays": (r["asleep"] == 1) & (r["woke"] == 0),
            "gapAfterRead": (r["gap"] == 1) & (r["len"] >= 1), "paddleUpButNoMultiplier": win & (r["up"] > 0) & (r["len"] == 0),
            "scatterTease": r["tease"] == 1, "scatterTeaseMissed": (r["tease"] == 1) & none, "push3plus": r["pushes"] >= 3,
        }
        out["beats"] = {k: {"oneIn": one_in(prob(m)), "meanSpinWin": mean(m, r["win"] / 100)} for k, m in beats.items()}
        out["swanWakeShare"] = prob(beats["swanWakes"]) / prob(beats["swanBeat"])
        out["features"] = {"A": prob(A), "B": prob(B), "any": prob(A | B), "cycle": one_in(prob(A | B)), "Acycle": one_in(prob(A)),
                           "Bcycle": one_in(prob(B)), "meanA": mean(A), "meanB": mean(B),
                           "medianA": quantile(x[A], p[A], 0.5), "medianB": quantile(x[B], p[B], 0.5)}
        cap = x >= 25000
        out["rtpSplit"] = {"cap": rtp(cap), "A": rtp(A & ~cap), "B": rtp(B & ~cap), "noDigit": rtp(none & ~cap & (r["len"] == 0)),
                           "digits1": rtp(none & ~cap & (r["len"] == 1)), "digits2": rtp(none & ~cap & (r["len"] == 2)),
                           "digits3plus": rtp(none & ~cap & (r["len"] >= 3))}
    for name, mask in (("reserve", A), ("sale", B)):
        if not mask.any():
            continue
        q = p[mask] / p[mask].sum()
        f = {k: r[k][mask] for k in r.dtype.names}

        def m(v):
            return round(float((q * v).sum()), 4)

        if name == "reserve":
            out[name] = {
                "spins": m(f["spins"]), "anyRetrigger": m(f["retrig"] > 0), "reserveEnd": m(f["reserveEnd"]), "paddles": m(f["bids"]),
                "spinsWithPaddle": m(f["fup"]), "spinsWon": m(f["fhit"]), "swanBeats": m(f["fasleep"]), "spins2digits": m(f["f2"]),
                "spins3digits": m(f["f3"]), "roundsWith3digits": m(f["f3"] > 0), "roundsWith4digits": m(f["f4"] > 0),
                "roundsRetiringANumber": m(f["reserveEnd"] > f["reserveEnd"].min()),
                "reserveEndShare": {str(k): m(f["reserveEnd"] == k) for k in range(1, 10) if (f["reserveEnd"] == k).any()},
            }
        else:
            out[name] = {
                "pushes": m(f["fpushes"]), "wins": m(f["wins"]), "newPaddles": m(f["bids"]), "roundsWithNewPaddle": m(f["bids"] > 0),
                "stopAt18or19": m(f["late"] == 1), "paddleAt18or19": m(f["lateBid"] == 1), "digits2": m(f["flen"] == 2), "digits3": m(f["flen"] == 3),
                "digits4plus": m(f["flen"] >= 4), "stepCapOneIn": one_in(float(q[f["stepCap"] == 1].sum())), "exactly20": m(f["wins"] == 20),
            }
    return out


def main():
    rows_dir = sys.argv[1]
    cost = {m["name"]: m["cost"] for m in json.load(open(os.path.join(PUBLISH, "index.json")))["modes"]}
    out = {mode: measure(mode, cost[mode], rows_dir) for mode in MODES}
    b, warm, packed = (out[m]["features"] for m in ("base", "warm", "packed"))
    out["multiples"] = {m: {k: f[k] / b[k] for k in ("A", "B", "any")} for m, f in (("warm", warm), ("packed", packed))}
    with open(os.path.join(HERE, "measured.json"), "w", encoding="utf-8") as handle:
        json.dump(out, handle, indent=1)
    print(json.dumps(out, indent=1))


if __name__ == "__main__":
    main()
