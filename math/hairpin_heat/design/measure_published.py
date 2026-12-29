"""Assert the car rules on the PUBLISHED books and report how the car pays under the published weights.

    /Applications/anaconda3/envs/math-sdk/bin/python games/hairpin_heat/design/measure_published.py

Every book of every mode goes through check_car.check_round (cells covered, no shared boards, line
multiplier sums, meter and extra boards, the bought board's two cars). Then, with the lookup-table
weights: how often a car board comes, how often it pays, its median, and the natural feature rates.
"""
import csv, json, os, subprocess, sys
HERE = os.path.dirname(os.path.abspath(__file__)); GAME = os.path.abspath(os.path.join(HERE, "..")); ROOT = os.path.abspath(os.path.join(GAME, "..", ".."))
sys.path.insert(0, GAME); sys.path.insert(0, ROOT); sys.path.insert(0, HERE); os.chdir(ROOT)
from game_config import GameConfig  # noqa: E402
import check_car  # noqa: E402
from weigh_books import kind_of, PUB  # noqa: E402

config = GameConfig()
for mode in ("base", "buy_car", "buy_vs", "bonus", "super_bonus"):
    w = {int(i): int(x) for i, x, _ in csv.reader(open(os.path.join(PUB, f"lookUpTable_{mode}_0.csv")))}
    tot = sum(w.values())
    stats = {"cars": 0, "cells": {}, "lines": 0, "lines_with_car": 0, "extra": {}}
    kinds = {}; n = 0
    p = subprocess.Popen(["zstd", "-dc", os.path.join(PUB, f"books_{mode}.jsonl.zst")], stdout=subprocess.PIPE)
    for line in p.stdout:
        b = json.loads(line); n += 1
        check_car.check_round(config, b["events"], mode, stats)
        assert sum(x["win"] for e in b["events"] if e["type"] == "winInfo" for x in e["wins"]) == b["payoutMultiplier"] or b["payoutMultiplier"] == 2000000, b["id"]
        k = kind_of(b); kinds.setdefault(k, []).append((b["payoutMultiplier"] / 100, w[b["id"]] / tot))
    line = f"{mode:12s} books {n:6d}  cars {stats['cars']:6d}  line wins {stats['lines']:7d}  rules OK"
    print(line)
    if mode == "base":
        for k in ("car", "duel_shown", "fg", "sfg"):
            rows = kinds[k]; pk = sum(p_ for _, p_ in rows)
            paid = sorted((x, p_) for x, p_ in rows if x > 0); half = sum(p_ for _, p_ in paid) / 2; acc = 0; med = 0
            for x, p_ in paid:
                acc += p_
                if acc >= half:
                    med = x; break
            ge10 = sum(p_ for x, p_ in rows if x >= 10) / pk
            print(f"    {k:11s} 1 in {1 / pk:8.1f}  pays {sum(p_ for x, p_ in rows if x > 0) / pk:6.1%}  mean {sum(x * p_ for x, p_ in rows) / pk:7.2f}x  median when it pays {med:6.1f}x  >=10x {ge10:5.1%}")
print("published books obey the car rules")
