"""A closer look at the paid spin of `salted`, after one natural_check run went over 3 on kill4 (seed 3, z 3.74).

    python design/paid_spin_check.py draws                 # every random draw on its own, against params.json
    python design/paid_spin_check.py spins REF.json ...    # 40M paid spins with new seeds against pooled C++ references

Decided before running: `spins` fails when any of its figures is more than 3 standard errors from the pooled reference.
"""
import json
import math
import os
import random
import sys
from collections import Counter
from multiprocessing import Pool

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [os.path.join(HERE, ".."), os.path.join(HERE, "..", "..", "..")]
import game_calculations as rules  # noqa: E402
import game_config as g  # noqa: E402

PARAMS = json.load(open("/Users/stone/stake-engine/new-games/marginalia/math-proto/params.json", encoding="utf-8"))
MODE = "salted"


def score(name, seen, n, p):
    z = (seen - n * p) / math.sqrt(n * p * (1 - p))
    print(f"  {name:<34} {seen / n:.5f} should be {p:.5f}  z {z:+.2f}{'  <-- over 3' if abs(z) > 3 else ''}")
    return abs(z)


def job(args):
    n, seed = args
    random.seed(seed)
    table, rewards, start, share = g.BASE_TABLE, g.BASE_REWARDS, g.SPIN[MODE]["hp"], g.SPIN[MODE]["season_share"]
    c = Counter()
    for _ in range(n):
        hp = list(start)
        spin = rules.play_spin(table, rules.deal_board(table), hp, 1, rules.mute, rewards=rewards, season_share=share)
        kills = sum(spin.kills)
        c["tumbles"] += spin.tumbles
        c["tumbles2"] += spin.tumbles ** 2
        c["strike"] += spin.strikes > 0
        for k in range(1, 5):
            c[f"kill{k}"] += kills >= k
        for s in range(4):
            c[f"beast{s}"] += spin.kills[s] > 0
    return c


def spins(refs, n=40_000_000, parts=80):
    refs = [json.load(open(p, encoding="utf-8")) for p in refs]
    refs = [r.get(MODE, r) for r in refs]
    big = sum(r["n"] for r in refs)
    c = Counter()
    with Pool(4) as pool:
        for part in pool.imap_unordered(job, [(n // parts, 7_000_000_003 + 104_729 * i) for i in range(parts)]):
            c.update(part)
    print(f"{MODE}: {n:,} paid spins, new seeds; C++ {big:,} rounds in {len(refs)} runs")
    worst = 0
    for name in ["kill1", "kill2", "kill3", "kill4", "beast0", "beast1", "beast2", "beast3", "strike"]:
        a, b = c[name] / n, sum(r[name]["n"] for r in refs) / big
        z = (a - b) / math.sqrt(b * (1 - b) * (1 / n + 1 / big))
        worst = max(worst, abs(z))
        print(f"  {name:<8} python {a:.7f}  C++ {b:.7f}  {a / b - 1:+.3%}  z {z:+.2f}")
    a, b = c["tumbles"] / n, sum(r["tumbles"]["mean"] * r["n"] for r in refs) / big
    z = (a - b) / math.sqrt((c["tumbles2"] / n - a * a) * (1 / n + 1 / big))
    worst = max(worst, abs(z))
    print(f"  tumbles  python {a:.7f}  C++ {b:.7f}  {a / b - 1:+.3%}  z {z:+.2f}")
    print("RESULT:", "PASS" if worst <= 3 else "FAIL", f"largest |z| {worst:.2f}")
    return worst <= 3


def draws():
    random.seed(20261224)
    b, worst = PARAMS["base"], []
    n = 400_000
    first, right = Counter(), 0
    for _ in range(n):
        grid = rules.deal_board(g.BASE_TABLE)
        first.update(grid)
        right += sum(grid[i] == grid[i + 5] for i in range(30))
    p0 = [w / sum(b["weights_initial"]) for w in b["weights_initial"]]
    print("opening board")
    # copying keeps the symbol shares and makes neighbours a little more alike, so cells are not quite independent:
    # the shares use the variance of whole boards
    for s in range(6):
        worst.append(score(f"share of {g.NAMES[s]}", first[s], n * 35, p0[s]))
    even = sum(p * p for p in p0)
    print(f"  same as the reel on the left       {right / n / 30:.5f} against {even:.5f} without copying")
    print("refill (whole board cleared again and again)")
    fill, m = Counter(), 0
    p1 = [w / sum(b["weights_fill"]) for w in b["weights_fill"]]
    for _ in range(6_000_000):
        fill[rules.bisect_right(g.BASE_TABLE["refill"], random.random() * g.BASE_TABLE["refill_total"])] += 1
        m += 1
    for s in range(6):
        worst.append(score(f"share of {g.NAMES[s]}", fill[s], m, p1[s]))
    print("STRUCK OUT")
    struck, m, hare = 0, 1_000_000, g.SLOT_SYMBOL[1]
    for _ in range(m):
        struck += rules.damage([(hare, 5, 0)], [60, 80, 100, 110, 200, 200], [], g.BASE_TABLE["strike"], rules.mute, random.random) is not None
    worst.append(score("chance with one beast on 30", struck, m, PARAMS["strike_out"]["chance_base"]))
    print("rewards")
    kinds = ["wild", "big", "sym", "prize", "feature"]
    for slot in range(3):
        q, seen, size, cell, prize, m = b["rewards"][str(slot)], Counter(), Counter(), Counter(), Counter(), 300_000
        for _ in range(m):
            grid = [i % 6 for i in range(35)]
            got = {}
            rules.give_reward(slot, g.BASE_REWARDS[slot], grid, 1, rules.Spin(1),
                              lambda kind, **f: got.update(f) if kind == "beastReward" else None, rules.HUGE, 0.86, 0, random.random)
            seen[got["reward"]] += 1
            if got["reward"] in ("wild", "symbols"):
                size[got["reward"], len(got["positions"])] += 1
                if got["reward"] == "wild":
                    cell.update(p["reel"] * 5 + p["row"] for p in got["positions"])
            elif got["reward"] == "prize":
                prize[got["prize"] // 100] += 1
        total = sum(q[k] for k in kinds)
        for kind, name in (("wild", "wild"), ("big", "bigWild"), ("sym", "symbols"), ("prize", "prize")):
            if q[kind]:
                worst.append(score(f"slot {slot}: {name}", seen[name], m, q[kind] / total))
        for key, name in (("wild_n", "wild"), ("sym_n", "symbols")):
            low, high = q[key]
            for k in range(low, high + 1):
                worst.append(score(f"slot {slot}: {name} x{k}", size[name, k], seen[name], 1 / (high - low + 1)))
        low, high = q["prize_x"]
        for k in (low, high):
            worst.append(score(f"slot {slot}: prize {k}x", prize[k], seen["prize"], 1 / (high - low + 1)))
        put = sum(cell.values())
        chi = sum((cell[i] - put / 35) ** 2 / (put / 35) for i in range(35))
        print(f"  slot {slot}: WILD cells chi-square {chi:.1f} on 34")
    print(f"RESULT: {sum(w > 3 for w in worst)} of {len(worst)} over 3, largest {max(worst):.2f}")


if __name__ == "__main__":
    if sys.argv[1] == "draws":
        draws()
    else:
        sys.exit(not spins(sys.argv[2:]))
