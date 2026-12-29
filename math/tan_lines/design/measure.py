"""Measure the published Wild Alchemy tables the way the platform does.

    /Applications/anaconda3/envs/math-sdk/bin/python games/tan_lines/design/measure.py [publish_dir]

Per mode: RTP from the lookup table, hit rate, mean/median win, share of
weight above the mode's own mean (高均率), the max-win odds, p(>=5000x) and
p(>=10000x) raw and scaled, etl10k / etl40b (references/math-retarget.md), and
the free-game shape from the books (spins, points, ladder steps). Reads the
compressed books only for the FG shape, so it is cheap to re-run after a
re-weight.
"""
import csv
import json
import os
import statistics
import sys
from collections import Counter

HERE = os.path.dirname(os.path.abspath(__file__))
GAME = os.path.abspath(os.path.join(HERE, ".."))
ROOT = os.path.abspath(os.path.join(GAME, "..", ".."))
sys.path.insert(0, ROOT)

from utils.analysis.distribution_functions import (  # noqa: E402
    make_win_distribution,
    get_etl_cvar_p5k_10k_vales,
    get_prob_scale,
)

PUB = sys.argv[1] if len(sys.argv) > 1 else os.path.join(GAME, "library", "publish_files")
MODES = {"base": 1.0, "ante": 3.0, "power": 6.0, "bonus": 100.0, "round16": 250.0, "draw": 500.0, "semifinal": 1000.0}


def lut_rows(mode):
    with open(os.path.join(PUB, f"lookUpTable_{mode}_0.csv"), encoding="utf-8") as f:
        for row in csv.reader(f):
            if len(row) == 3:
                yield int(row[0]), float(row[1]), float(row[2]) / 100.0


def books(mode):
    import zstandard as zstd
    path = os.path.join(PUB, f"books_{mode}.jsonl.zst")
    if not os.path.exists(path):
        return
    raw = zstd.ZstdDecompressor().stream_reader(open(path, "rb")).read().decode()
    for line in raw.splitlines():
        if line.strip():
            yield json.loads(line)


def fg_shape(mode):
    spins, points, steps = [], [], []
    for b in books(mode):
        ev = b["events"]
        n = max([e["amount"] for e in ev if e["type"] == "updateFreeSpin"], default=0)
        if n == 0:
            continue
        spins.append(n)
        points.append(max([e["points"] for e in ev if e["type"] == "rallyPoints"], default=0))
        steps.append(sum(1 for e in ev if e["type"] == "freeSpinRetrigger"))
    if not spins:
        return "no feature books"
    q = lambda a: [round(sorted(a)[min(len(a) - 1, int(len(a) * x))], 1) for x in (0.25, 0.5, 0.75, 0.9)]
    return f"features {len(spins)}: spins q25/50/75/90 {q(spins)} mean {statistics.mean(spins):.1f} | points {q(points)} | steps {dict(sorted(Counter(steps).items()))}"


def main():
    for mode, cost in MODES.items():
        rows = list(lut_rows(mode))
        total_w = sum(w for _, w, _ in rows)
        rtp = sum(w * p for _, w, p in rows) / total_w / cost
        hit = sum(w for _, w, p in rows if p > 0) / total_w
        mean = sum(w * p for _, w, p in rows) / total_w
        above_mean = sum(w for _, w, p in rows if p > mean) / total_w
        cap = max(p for _, _, p in rows)
        cap_w = sum(w for _, w, p in rows if p >= cap)
        dist = make_win_distribution(os.path.join(PUB, f"lookUpTable_{mode}_0.csv"))
        total = sum(dist.values())
        p5k, p10k, etl10k, etl40, cvar = get_etl_cvar_p5k_10k_vales(dist, cost, total)
        scale = get_prob_scale(cost)
        print(f"== {mode} (cost {cost:g})")
        print(f"   RTP {rtp*100:.3f}%   hit {hit*100:.2f}%   mean win {mean:.3f}x   above-mean share {above_mean*100:.1f}%")
        print(f"   max {cap:g}x  odds 1 in {total_w / cap_w:,.0f}   p5k {p5k:.5f} (raw {p5k/scale:.5f})  p10k {p10k:.5f} (raw {p10k/scale:.5f})  etl10k {etl10k:.4f} (<=0.8)  etl40b {etl40:.4f} (<=0.9)")
        print(f"   {fg_shape(mode)}")


if __name__ == "__main__":
    main()
