"""Player-facing numbers from the PUBLISHED weights: verifier facts per book x lookUpTable_<mode>_0.csv.

    python design/check_books.py --rows <rows dir> ; python design/measure.py <rows dir>

Writes design/measured.json and prints a short table. Nothing here comes from the game code. The rules page is written
from this file. All money in bets (1x), all frequencies "one in N" rounds unless a name says share.
"""

import csv
import json
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
PUBLISH = os.path.join(HERE, "..", "library", "publish_files")
MODES = ("base", "salted", "wounded", "headcount", "gilt", "royalheadcount", "royalgilt")
SPINS = ("base", "salted", "wounded")
BEASTS = ("DRAGON", "HARE", "CAT", "SNAIL")
LEVELS = {"2": (25, 50), "3": (50, 100), "4": (100, 200), "5": (200, 1e9)}


def quantile(x, p, q):
    order = np.argsort(x, kind="stable")
    c = np.cumsum(p[order])
    return float(x[order][np.searchsorted(c, q * c[-1])])


def spread(values, p, cap=None):
    """Median, p95, p99 and the largest of a count, weighted. cap: which books are 25,000x books - they were found with
    heavier odds and are the longest rounds there are, so the largest without them is shown too."""
    more = {} if cap is None else {"maxNotMaxWin": int(values[~cap].max())}
    return {**more, "mean": round(float((p * values).sum() / p.sum()), 4), "median": quantile(values, p, 0.5), "p95": quantile(values, p, 0.95),
            "p99": quantile(values, p, 0.99), "max": int(values.max())}


def spread_hist(counts, p, cap):
    """The same from per-book histograms (counts[book][value])."""
    h = (counts * p[:, None]).sum(axis=0)
    if not h.sum():
        return None
    seen = np.flatnonzero(counts.sum(axis=0))
    out = spread(np.arange(len(h))[seen], h[seen])
    out["maxNotMaxWin"] = int(np.flatnonzero(counts[~cap].sum(axis=0)).max())
    out["share"] = {str(v): round(float(h[v] / h.sum()), 6) for v in seen[:8]}
    return out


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
        return round(float((p[mask] * v[mask]).sum() / p[mask].sum()), 4) if mask.any() else None

    def rtp(mask):
        return round(float((p[mask] * x[mask]).sum() / cost), 5)

    avg, cap = float((p * x).sum()), x >= 25000
    sd = float(np.sqrt((p * (x - avg) ** 2).sum()))
    out = {
        "books": len(r), "cost": cost, "rtp": exact, "sdBet": round(sd, 3), "sdPrice": round(sd / cost, 3), "hit": prob(x > 0),
        "mean": avg, "median": quantile(x, p, 0.5), "returnsPriceShare": prob(x >= cost),
        "atLeast5xPriceShare": prob(x >= 5 * cost), "min": float(x.min()),
        "maxWinOneIn": round(1 / prob(cap)), "capBooks": int(cap.sum()), "distinctPayouts": int(len(np.unique(r["pay"]))),
        "percentiles": {f"p{q}": quantile(x, p, q / 100) for q in (1, 10, 25, 50, 75, 90, 95, 99)},
        "atLeastOneIn": {str(k): one_in(prob(x >= k)) for k in (5, 10, 25, 50, 100, 200, 500, 1000, 5000, 10000)},
        "bigWinLevels": {lv: {"roundTotalOneIn": one_in(prob((x >= a) & (x < b)))} for lv, (a, b) in LEVELS.items()},
        "rtpFrom40xPrice": rtp(x >= 40 * cost),
        "events": {"p50": quantile(r["events"], p, 0.5), "p99": quantile(r["events"], p, 0.99), "max": int(r["events"].max())},
    }
    season, gold, none = r["feature"] == 1, r["feature"] == 2, r["feature"] == 0
    if mode in ("base", "salted", "wounded"):
        spin = r["base"] / 100  # what the paid spin itself won, without the feature
        for lv, (a, b) in LEVELS.items():
            out["bigWinLevels"][lv]["paidSpinOneIn"] = one_in(prob((spin >= a) & (spin < b)))
        beats = {
            "anyBeast": r["kills"] >= 1, **{f"beast_{n}": r[f"k{s}"] >= 1 for s, n in enumerate(BEASTS)},
            "kills2plus": r["kills"] >= 2, "kills3plus": r["kills"] >= 3, "kills4plus": r["kills"] >= 4,
            "kills2": r["kills"] == 2, "kills3": r["kills"] == 3, "kills4": r["kills"] == 4,
            "chain2plus": r["settles"] >= 2, "chain3plus": r["settles"] >= 3, "chain4plus": r["settles"] >= 4,
            "dragonHareCatSnail": r["climb"] == 1, "strikeOut": r["strikes"] >= 1, "nearMiss": r["near"] == 1,
            "snailTwice": r["k3"] >= 2,
            **{f"boss_stage{s}": (r["lion"] == s) | (r["owl"] == s) for s in (1, 2, 3, 4)},
            "boss_any": (r["lion"] > 0) | (r["owl"] > 0),
            "wildReward": r["rWild"] >= 1, "bigWildReward": r["rBig"] >= 1, "symbolsReward": r["rSym"] >= 1, "prizeReward": r["rPrize"] >= 1,
            "twoKillsInOneTumble": r["together"] >= 1, "snailDirectPrize": r["snailprize"] >= 1, "quillPeeks": r["peek"] >= 1,
            "twoClustersAtOnce": r["clusters"] >= 2, "tumbles3plus": r["tumbles"] >= 3, "tumbles5plus": r["tumbles"] >= 5,
        }
        out["beats"] = {k: {"oneIn": one_in(prob(m)), "meanSpinWin": mean(m, spin)} for k, m in beats.items()}
        peeks, strikes = float((p * r["peek"]).sum()), float((p * r["strikes"]).sum())
        out["quillPaidSpin"] = {
            "tumblesLeaving1to30Hp_perSpin": round(peeks, 6), "oneInSpins_peek": one_in(prob(r["peek"] >= 1)),
            "oneInSpins_strikeOut": one_in(prob(r["strikes"] >= 1)), "strikeOutPerPeek": round(strikes / peeks, 4),
        }
        out["features"] = {
            "cycle": one_in(prob(~none)), "seasonOneIn": one_in(prob(season)), "goldOneIn": one_in(prob(gold)),
            "seasonShare": prob(season) / prob(~none), "meanSeason": mean(season, r["fpay"] / 100), "meanGold": mean(gold, r["fpay"] / 100),
            "medianSeason": quantile(r["fpay"][season] / 100, p[season], 0.5), "medianGold": quantile(r["fpay"][gold] / 100, p[gold], 0.5),
            "meanWholeRoundSeason": mean(season), "meanWholeRoundGold": mean(gold),
        }
        out["rtpSplit"] = {"cap": rtp(cap), "seasonRounds": rtp(season & ~cap), "goldRounds": rtp(gold & ~cap), "noFeature": rtp(none & ~cap)}
        split = float((p * r["fpay"] / 100).sum() / cost)
        out["rtpSplit"]["wonInsideFeatures"] = round(split, 5)
        out["rtpSplit"]["wonInPaidSpins"] = round(exact - split, 5)
    # how long a round is: weighted like real play
    whole = r["tumbles"] + r["ftumbles"]
    out["length"] = {
        "tumblesPerRound": spread(whole, p, cap), "killsPerRound": spread(r["kills"] + r["fkills"], p, cap), "spinsPerRound": spread(r["fspins"] + (mode in SPINS), p, cap),
        "clustersPerTumble": spread_hist(r["hclusters"].astype(int) + r["hfclusters"], p, cap),
    }
    if mode in SPINS:
        out["length"]["paidSpin"] = {"tumbles": spread(r["tumbles"], p), "kills": spread(r["kills"], p), "rewardSettles": spread(r["settles"], p)}
    for name, mask in (("season", season), ("gold", gold)):
        if not mask.any():
            continue
        q, f = p[mask] / p[mask].sum(), {k: r[k][mask] for k in r.dtype.names}

        def m(v):
            return round(float((q * v).sum()), 4)

        won = f["fpay"] / 100
        s = {"meanWin": m(won), "medianWin": quantile(won, q, 0.5), "spins": m(f["fspins"]), "winningSpins": m(f["fwins"]),
             "finalMult": m(f["fmult"]), "finalMultMedian": quantile(f["fmult"], q, 0.5), "finalMultMax": int(f["fmult"].max())}
        if name == "season":
            s.update({
                "kills": m(f["fkills"]), "killsMedian": quantile(f["fkills"], q, 0.5), "killsMax": int(f["fkills"].max()),
                "killsByBeast": {n: m(f[f"fk{i}"]) for i, n in enumerate(BEASTS)}, "shareNoKill": m(f["fkills"] == 0),
                "shareKills5plus": m(f["fkills"] >= 5), "shareKills10plus": m(f["fkills"] >= 10), "strikeOuts": m(f["fstrikes"]),
                "shareAddedSpins": m(f["fadds"] > 0), "addedSpins": m(f["fadds"]), "spinsMax": int(f["fspins"].max()),
                "shareBossStage": {str(k): m((f["flion"] == k) | (f["fowl"] == k)) for k in (1, 2, 3, 4)},
                "shareAnyBossPrize": m((f["flion"] > 0) | (f["fowl"] > 0)), "bossPrizeMean": m(f["fbosspay"] / 100),
            })
        else:
            s.update({"winningPages": m(f["fwins"]), "winningPagesShare": {str(k): m(f["fwins"] == k) for k in range(0, 13) if (f["fwins"] == k).any()},
                      "longestRunMean": m(f["maxrun"])})
        spins, fcap = float((q * f["fspins"]).sum()), f["capped"] == 1
        s["length"] = {"tumblesPerRound": spread(f["ftumbles"], q, fcap), "tumblesPerSpin": spread_hist(f["hftumbles"], q, fcap),
                       "clustersPerTumble": spread_hist(f["hfclusters"], q, fcap)}
        if name == "season":
            s["length"].update(killsPerRound=spread(f["fkills"], q, fcap), killsPerSpin=spread_hist(f["hfkills"], q, fcap))
            peeks, strikes = float((q * f["fpeek"]).sum()), float((q * f["fstrikes"]).sum())
            s["quill"] = {
                "perSpin": {"shareWithPeek": round(float((q * f["fpeekspins"]).sum()) / spins, 5), "shareWithStrikeOut": round(float((q * f["fstrikespins"]).sum()) / spins, 5),
                            "tumblesLeaving1to30Hp": round(peeks / spins, 5)},
                "perRound": {"shareWithPeek": m(f["fpeek"] > 0), "shareWithStrikeOut": m(f["fstrikes"] > 0), "peeks": round(peeks, 4), "strikeOuts": round(strikes, 4)},
                "strikeOutPerPeek": round(strikes / peeks, 4),
            }
            s["beats"] = {
                "twoKillsInOneTumble_shareOfRounds": m(f["ftogether"] > 0), "twoKillsInOneTumble_shareOfSpins": round(float((q * f["ftogether"]).sum()) / spins, 6),
                "anyKill_shareOfSpins": round(1 - float((q * f["hfkills"][:, 0]).sum()) / spins, 5),
                "snailDirectPrize_shareOfRounds": m(f["fsnailprize"] > 0), "addSpinsReward_shareOfRounds": m(f["faddrewards"] > 0),
                "addSpinsRewardsPerRound": m(f["faddrewards"]),
            }
        out[name] = s
    return out


def main():
    rows_dir = sys.argv[1]
    cost = {m["name"]: m["cost"] for m in json.load(open(os.path.join(PUBLISH, "index.json")))["modes"]}
    out = {mode: measure(mode, cost[mode], rows_dir) for mode in MODES}
    base = out["base"]["features"]["cycle"]
    out["featureMultiples"] = {m: round(base / out[m]["features"]["cycle"], 3) for m in ("salted", "wounded")}
    with open(os.path.join(HERE, "measured.json"), "w", encoding="utf-8") as handle:
        json.dump(out, handle, indent=1)
    for mode in MODES:
        o = out[mode]
        print(f"{mode:<15} RTP {o['rtp'] * 100:.4f}%  SD {o['sdBet']:>9.2f} (/price {o['sdPrice']:.2f})  hit {o['hit'] * 100:6.2f}%  mean {o['mean']:>8.2f}"
              f"  median {o['median']:>7.1f}  >=price {o['returnsPriceShare'] * 100:5.2f}%  max 1/{o['maxWinOneIn']:,}  min {o['min']}"
              + (f"  cycle {o['features']['cycle']}" if "features" in o else ""))


if __name__ == "__main__":
    main()
