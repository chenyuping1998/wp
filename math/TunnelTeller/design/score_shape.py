"""Score lookup tables against Stone's 2026-11-27 shape targets (and the gates).

    /Applications/anaconda3/envs/math-sdk/bin/python games/TunnelTeller/design/score_shape.py [--candidates] [LUT_DIR ...]

Targets, per BONUS, 15,000x books left out (they belong to the wincap fence whatever their
criteria), in every mode with a BONUS: the TELLER lands, and the BONUS round pays >= 1,000x,
at the game's own (raw) rate. The raw rate is the books' own rate at weight 1. Tolerance,
fixed before any table was looked at: +-2 counting errors of the books behind the rate
(sqrt(count) / pool). The mode's mean must stay (RTP to 4 decimals). Gates: RTP in the house
band, base non-zero hit rate 1 in 3-8, payout == 15,000x rows present in every mode.

LUT_DIR defaults to library/publish_files; --candidates also scores the optimizer's ten
solutions per mode in library/optimization_files. Prints, per mode and table, the weighted
rates next to the target, the book count behind each, and PASS/FAIL.
"""
import csv
import glob
import io
import json
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
GAME = os.path.abspath(os.path.join(HERE, ".."))
LIB = os.path.join(GAME, "library")
CAP = 1500000
RTP = {"base": 0.9603, "buy_coin": 0.9604, "bonus": 0.9605, "bonus_plus": 0.9607}
COST = {}


def books(path):
    import zstandard
    with open(path, "rb") as handle:
        for line in io.TextIOWrapper(zstandard.ZstdDecompressor().stream_reader(handle), encoding="utf-8"):
            if line.strip():
                yield json.loads(line)


def features(mode):
    out = {}
    for b in books(os.path.join(LIB, "publish_files", f"books_{mode}.jsonl.zst")):
        t = [e["type"] for e in b["events"]]
        out[b["id"]] = (b["payoutMultiplier"], "freeSpinTrigger" in t, "bonusCollector" in t)
    return out


def read_lut(path):
    """Plain LUT (id,weight,payout) or an optimizer candidate file (Distribution section)."""
    rows = {}
    with open(path, encoding="utf-8") as handle:
        lines = handle.read().splitlines()
    if lines and lines[0].startswith("Name,"):
        lines = lines[lines.index("Distribution") + 1:]
    for line in lines:
        parts = line.split(",")
        if len(parts) == 3:
            rows[int(parts[0])] = (int(parts[1]), int(round(float(parts[2]) * (1 if "." not in parts[2] else 100))))
    return rows


def rates(lut, feat, uniform=False):
    ids = [i for i, (p, bon, _) in feat.items() if bon and p != CAP]
    w = (lambda i: 1.0) if uniform else (lambda i: lut[i][0])
    tot = sum(w(i) for i in ids)
    teller = sum(w(i) for i in ids if feat[i][2]) / tot
    top = sum(w(i) for i in ids if feat[i][0] >= 100000) / tot
    mean = sum(w(i) * feat[i][0] for i in ids) / tot / 100
    return teller, top, mean, len(ids), sum(1 for i in ids if feat[i][2]), sum(1 for i in ids if feat[i][0] >= 100000)


def score(mode, lut, feat, label):
    total = sum(w for w, _ in lut.values())
    rtp = sum(w * p for w, p in lut.values()) / total / 100 / COST[mode]
    hit = total / max(sum(w for w, p in lut.values() if p > 0), 1)
    caps = sum(1 for w, p in lut.values() if p == CAP and w > 0)
    t_raw, top_raw, mean_raw, pool, n_t, n_top = rates(lut, feat, uniform=True)
    t, top, mean, _, _, _ = rates(lut, feat)
    tol_t = 2 * math.sqrt(max(n_t, 1)) / pool
    tol_top = 2 * math.sqrt(max(n_top, 1)) / pool
    ok_t, ok_top = abs(t - t_raw) <= tol_t, abs(top - top_raw) <= tol_top
    gates = abs(rtp - RTP[mode]) < 5e-5 and caps > 0 and (mode != "base" or 3 <= hit <= 8)
    verdict = "PASS" if ok_t and ok_top and gates else "FAIL"
    print(f"  {label:26s} RTP {rtp:.4%}  hit 1 in {hit:6.3f}  cap rows {caps:3d} | teller {t:.4f} (target {t_raw:.4f} +-{tol_t:.4f}, "
          f"{n_t} books) | >=1,000x {top:.5f} (target {top_raw:.5f} +-{tol_top:.5f}, {n_top} books) | "
          f"BONUS mean {mean:6.2f} (books {mean_raw:6.2f}, pool {pool}) -> {verdict}")
    return verdict == "PASS"


def main():
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    dirs = args or [os.path.join(LIB, "publish_files")]
    index = json.load(open(os.path.join(LIB, "publish_files", "index.json"), encoding="utf-8"))
    for m in index["modes"]:
        COST[m["name"]] = float(m["cost"])
    for m in index["modes"]:
        mode = m["name"]
        feat = features(mode)
        print(f"{mode} (cost {COST[mode]:g})")
        for d in dirs:
            score(mode, read_lut(os.path.join(d, f"lookUpTable_{mode}_0.csv")), feat, os.path.basename(d.rstrip("/")))
        if "--candidates" in sys.argv:
            files = sorted(glob.glob(os.path.join(LIB, "optimization_files", f"{mode}_0_*.csv")),
                           key=lambda f: int(f.rsplit("_", 1)[1][:-4]))
            passed = sum(score(mode, read_lut(f), feat, os.path.basename(f)) for f in files)
            print(f"  candidates passing: {passed}/{len(files)}")


if __name__ == "__main__":
    main()
