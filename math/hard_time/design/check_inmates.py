"""Measure the three inmates' modes on the published books, and fail on anything SPEC.md does not say.

    python design/check_inmates.py [publish_files folder]

  1. RTP, standard deviation and hit rate of every mode
  2. a searchlight's rate, how many land, what they carry, on which reel (INMATES)
  3. the feature hands are the boss's: same books, same probabilities, one for one
  4. no hand without a feature reaches INMATE_BASE_MAX; the cap sits in feature hands only
  5. every payout is re-added from the lines, their multipliers re-read from the lit cells
  6. no hand or band rests on a handful of books

When all of it holds, library/configs/inmates.json gets what the game's own pages
say about each inmate's lights (wp/apps/HardTime/design/sync_math_config.py).
"""

import json
import os
import sys
from collections import Counter

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [HERE, os.path.join(HERE, "..")]
from build_inmates import LIB, RTP, is_feature, lines, table  # noqa: E402
from game_config import INMATE_BASE_MAX, INMATE_REELS, INMATES, GameConfig  # noqa: E402

BANDS = (1, 5, 10, 20, 50, 100, 250, 500, 1000, 2500, 5000, 12000)


def read(folder, mode):
    lut = table(f"{folder}/lookUpTable_{mode}_0.csv")
    total = sum(w for w, _ in lut.values())
    config = GameConfig()
    pay_table, paylines = config.paytable, config.paylines
    rows, features, bad = [], [], []
    for line in lines(f"{folder}/books_{mode}.jsonl.zst"):
        book = json.loads(line)
        w, pay = lut[book["id"]]
        feature = is_feature(book)
        if pay != book["payoutMultiplier"]:
            bad.append((book["id"], "payout"))
        if feature:
            features.append((w, json.dumps(book["events"])))
            rows.append((w / total, pay / 100, 1, ()))
            continue
        lit, lights = {}, []
        for event in book["events"]:
            if event["type"] == "searchlight":
                for light in event["lights"]:
                    lights.append((light["mult"], light["reel"]))
                    for cell in light["cells"]:
                        lit[(cell["reel"], cell["row"])] = cell["mult"]
        won = sum((e["wins"] for e in book["events"] if e["type"] == "winInfo"), [])
        for win in won:
            where = [(c["reel"], c["row"]) for c in win["positions"]]
            if [c["row"] - 1 for c in win["positions"]] != paylines[win["meta"]["lineIndex"]][: win["kind"]]:
                bad.append((book["id"], "line"))
            mult = max(sum(m for m in (lit.get(c, 0) for c in where) if m > 1), 1)
            if abs(win["win"] - pay_table[(win["kind"], win["symbol"])] * mult * 100) > 0.5:
                bad.append((book["id"], "multiplier"))
        if abs(sum(w["win"] for w in won) - pay) > 0.5:
            bad.append((book["id"], "total"))
        rows.append((w / total, pay / 100, 0, tuple(lights)))
    return rows, features, bad


def main(folder):
    problems, facts = [], {}

    def need(ok, what):
        if not ok:
            problems.append(what)

    seen = {m: read(folder, m) for m in ("base", *INMATES)}
    for mode, (rows, features, bad) in seen.items():
        p, x = np.array([r[0] for r in rows]), np.array([r[1] for r in rows])
        feat, count = np.array([r[2] for r in rows]) == 1, np.array([len(r[3]) for r in rows])
        lit = count > 0
        sd = np.sqrt(p @ x**2 - (p @ x) ** 2)
        print(f"\n{mode}: {len(rows)} books  RTP {100 * (p @ x):.4f}%  sd {sd:.2f}  hit {100 * p[x > 0].sum():.2f}%  "
              f"feature 1 in {1 / p[feat].sum():.1f} ({100 * (p * x)[feat].sum():.2f}%)  12,000x 1 in {1 / p[x >= 12000].sum():,.0f}")
        print(f"  light on 1 hand in {1 / p[lit].sum():.2f}; pays {100 * p[lit & (x > 0)].sum() / p[lit].sum():.1f}% of the time; "
              f"{100 * (p * x)[lit].sum():.2f}% of the return.  best without a feature {x[~feat].max():,.1f}x")
        print("  hands per win of at least:", "  ".join(f"{b}x {1 / p[x >= b].sum():,.0f}" for b in BANDS))
        v = p * x * x
        print("  variance from", "  ".join(f"{a}-{b}x {100 * v[(x >= a) & (x < b) & ~feat].sum() / v.sum():.0f}%" for a, b in ((0, 100), (100, 500), (500, 1000), (1000, 2500), (2500, 6000))),
              f" feature {100 * v[feat].sum() / v.sum():.0f}%")
        ladder, reels, solo, per = Counter(), Counter(), {}, Counter()
        for prob, win, _, lights in rows:
            per[len(lights)] += prob * bool(lights)
            for mult, reel in lights:
                ladder[mult] += prob
                reels[reel] += prob
            if len(lights) == 1:
                s = solo.setdefault(lights[0][0], [0.0, 0.0, 0.0])
                s[0] += prob; s[1] += prob * (win > 0); s[2] += prob * win  # noqa: E702
        all_lights = sum(ladder.values())
        print("  one light:", "  ".join(f"x{k} 1/{1 / s[0]:,.0f} pays {100 * s[1] / s[0]:.0f}% avg {s[2] / s[1]:.1f}x" for k, s in sorted(solo.items())))
        facts[mode] = {"lightMax": int(max(ladder)), "lightOneIn": round(float(1 / p[lit].sum()), 2)}
        need(not bad, f"{mode}: {len(bad)} hands do not re-add, first {bad[:3]}")
        need(abs(p @ x - RTP) < 5e-7, f"{mode}: RTP")
        if mode == "base":
            continue
        spec = INMATES[mode]
        need(abs(sd - spec["sd"]) < 0.05, f"{mode}: sd {sd}")
        need(abs(p[lit].sum() - spec["lit"]) < 1e-5, f"{mode}: light rate")
        for k, v in spec["lights"].items():
            need(abs(per[k] / p[lit].sum() - v) < 1e-4, f"{mode}: {k} lights")
        for k, v in spec["ladder"].items():
            need(abs(ladder[k] / all_lights - v / sum(spec["ladder"].values())) < 1e-4, f"{mode}: ladder x{k}")
        need(set(ladder) == set(spec["ladder"]), f"{mode}: a multiplier outside the ladder")
        for r, v in INMATE_REELS.items():
            need(abs(reels[r] / all_lights - v / sum(INMATE_REELS.values())) < 1e-4, f"{mode}: reel {r}")
        need(x[~feat].max() < INMATE_BASE_MAX, f"{mode}: {x[~feat].max()}x without a feature")
        need(features == seen["base"][1], f"{mode}: feature hands differ from the boss's")
        big = [(b, int(((x >= b) & ~feat).sum()), float((p * (x >= b) * ~feat).max() / p[(x >= b) & ~feat].sum())) for b in (100, 1000, 2500, 5000)]
        print("  books without a feature at", "  ".join(f"{b}x+: {n} (largest {100 * s:.1f}%)" for b, n, s in big), f" likeliest paying hand 1 in {1 / p[x > 0].max():,.0f}")
        need(all(n >= 40 and s < 0.1 for _, n, s in big), f"{mode}: thin tail {big}")
    print("\nFAIL\n  " + "\n  ".join(problems) if problems else "\nOK")
    if not problems and os.path.samefile(folder, f"{LIB}/publish_files"):
        with open(f"{LIB}/configs/inmates.json", "w", encoding="utf-8") as handle:
            json.dump(facts, handle, indent=2)
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1] if len(sys.argv) > 1 else f"{LIB}/publish_files"))
