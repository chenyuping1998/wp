"""Volatility profile of a published lookup table (id, weight, payout x100): the yardstick for
"Hairpin Heat swings more than Bounty Blade" (Stone 2026-11-23).

    /Applications/anaconda3/bin/python3 games/hairpin_heat/design/volatility_profile.py <game> [mode ...]

Per mode: RTP, hit rate, standard deviation (in units of the mode's cost), how often a round pays
>= 10x / 100x / 1,000x / 5,000x the BET, and where the return comes from by win band (share of RTP).
"""
import csv, os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
COSTS = {"base": 1, "buy_fire": 60, "buy_car": 30, "buy_vs": 60, "bonus": 100, "super_bonus": 200}
BANDS = [(0, 1), (1, 5), (5, 20), (20, 100), (100, 1000), (1000, 1e9)]     # in units of the mode's cost


def profile(path, cost):
    rows = [(int(w), int(p) / 100.0) for _, w, p in csv.reader(open(path))]
    tot = sum(w for w, _ in rows)
    mean = sum(w * p for w, p in rows) / tot
    var = sum(w * (p - mean) ** 2 for w, p in rows) / tot
    out = {"rtp": mean / cost, "hit": sum(w for w, p in rows if p > 0) / tot, "std": var ** 0.5 / cost}
    for x in (10, 100, 1000, 5000):
        pr = sum(w for w, p in rows if p >= x) / tot
        out[f"1in_{x}x"] = (1 / pr) if pr else float("inf")
    out["bands"] = [sum(w * p for w, p in rows if lo * cost <= p < hi * cost and p > 0) / tot / mean for lo, hi in BANDS]
    paid = sorted((p, w) for w, p in rows if p > 0); acc = 0; half = sum(w for _, w in paid) / 2
    for p, w in paid:
        acc += w
        if acc >= half:
            out["median_win"] = p; break
    return out


def main():
    game = sys.argv[1]; modes = sys.argv[2:]
    pub = os.path.join(HERE, "..", "..", game, "library", "publish_files")
    for f in sorted(os.listdir(pub)):
        if not f.startswith("lookUpTable_") or not f.endswith("_0.csv"):
            continue
        mode = f[len("lookUpTable_"):-len("_0.csv")]
        if modes and mode not in modes:
            continue
        c = COSTS[mode]; r = profile(os.path.join(pub, f), c)
        print(f"{game}/{mode:12s} RTP {r['rtp']:.4f}  hit {r['hit']:6.1%}  std {r['std']:6.2f}x cost  median win {r['median_win']:6.2f}x  "
              f">=10x 1 in {r['1in_10x']:.0f}  >=100x 1 in {r['1in_100x']:.0f}  >=1000x 1 in {r['1in_1000x']:,.0f}  >=5000x 1 in {r['1in_5000x']:,.0f}")
        print("      share of return by win (x cost)  " + "  ".join(f"{lo:g}-{hi:g}: {s:5.1%}" if hi < 1e9 else f"{lo:g}+: {s:5.1%}" for (lo, hi), s in zip(BANDS, r["bands"])))


if __name__ == "__main__":
    main()
