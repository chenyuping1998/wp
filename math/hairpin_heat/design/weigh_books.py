"""Weights for the published lookup tables, set directly instead of by the search optimizer.

    /Applications/anaconda3/envs/math-sdk/bin/python games/hairpin_heat/design/weigh_books.py [--write]

Same method as the source game (bounty_blade/design/weigh_books.py), with this game's kinds and the
volatility knob agreed on 2026-11-23 (design/targets.py):

  * every simulated book sits in a cell: the kind of round (plain, car, duel shown, duel not shown,
    free game, super free game, max win) and whether it paid;
  * each cell gets the share of spins in targets.BASE (natural pay shares from design/natural_base.json);
  * inside a cell the simulated spread is weighted exp(-a*L + b*L^2), L = log(1 + win): `a` is solved so
    the mode's RTP is exact, `b` > 0 moves probability from the middle to both ends (B_FEATURES for the
    free game, the super free game and the bought modes; 0 for the base-game car and the duel).

Without --write it only prints what it would install. With --write the uniform tables written by
run.py are first copied to design/logs/lut_uniform/ and the new ones replace library/publish_files.
"""
import collections
import csv
import json
import math
import os
import shutil
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import targets as T  # noqa: E402

PUB = os.path.join(HERE, "..", "library", "publish_files")
TOTAL = 2 ** 50
CAP = 20000.0
NAT = json.load(open(os.path.join(HERE, "natural_base.json")))
RTP, COST, CAP_RTP, BASE = T.RTP, T.COST, T.CAP_RTP, T.BASE


def books(mode):
    p = subprocess.Popen(["zstd", "-dc", os.path.join(PUB, f"books_{mode}.jsonl.zst")], stdout=subprocess.PIPE)
    for line in p.stdout:
        yield json.loads(line)


def kind_of(b):
    ev = b["events"]
    trig = [e for e in ev if e["type"] == "freeSpinTrigger"]
    if b["payoutMultiplier"] >= CAP * 100:
        return "cap"
    if trig:
        return "sfg" if trig[0]["bonusType"] == "SFG" else "fg"
    first = next(k for k, e in enumerate(ev) if e["type"] == "setTotalWin")
    head = ev[:first]
    if any(e["type"] == "carReel" for e in head):
        return "car"
    if any(e["type"] == "duelReel" and e["expanded"] for e in head):
        return "duel_shown"
    if any(e["type"] == "duelReel" for e in head):
        return "duel_idle"
    return "plain"


def tilt(pays, target, b=0.0):
    """Probabilities proportional to exp(-a*L + b*L^2) over `pays` with mean `target`; returns (weights, a)."""
    logs = [math.log1p(p) for p in pays]
    assert min(pays) <= target <= max(pays), (min(pays), target, max(pays))

    def build(a):
        e = [-a * l + b * l * l for l in logs]
        m = max(e)
        w = [math.exp(x - m) for x in e]
        s = sum(w)
        return [x / s for x in w]
    lo, hi = -8.0, 40.0
    for _ in range(90):
        mid = (lo + hi) / 2
        w = build(mid)
        if sum(x * p for x, p in zip(w, pays)) > target:
            lo = mid
        else:
            hi = mid
    a = (lo + hi) / 2
    return build(a), a


def plan(mode):
    """{book id: probability} for one mode, the payouts, and a report."""
    ids = collections.defaultdict(list); pay = {}
    for b in books(mode):
        k = kind_of(b); p = b["payoutMultiplier"] / 100
        ids[(k, p > 0)].append(b["id"]); pay[b["id"]] = p
    cost = COST[mode]; target = RTP[mode] * cost
    prob = {}; rep = []
    p_cap = CAP_RTP * cost / CAP
    cap_ids = ids[("cap", True)]
    assert cap_ids, f"{mode}: no max-win book"
    for i in cap_ids:
        prob[i] = p_cap / len(cap_ids)
    rest = target - p_cap * CAP

    def uniform(cell, p):
        for i in ids[cell]:
            prob[i] = p / len(ids[cell])

    def tilted(cell, p, mean, b):
        w, a = tilt([pay[i] for i in ids[cell]], mean, b)
        for i, wi in zip(ids[cell], w):
            prob[i] = p * wi
        raw = sum(pay[i] for i in ids[cell]) / len(ids[cell])
        rep.append(f"    {cell[0]:16s} 1 in {1 / p:9.1f}  mean {mean:8.2f}x  a={a:+.3f} b={b:.2f}  simulated mean {raw:8.2f}x  books {len(ids[cell])}")

    nat_mean = lambda cell: sum(pay[i] for i in ids[cell]) / len(ids[cell])
    if mode == "base":
        nat = NAT["base"]
        pf, mf = BASE["fg"]; ps, ms = BASE["sfg"]
        tilted(("fg", True), pf, mf, T.B_FEATURES); tilted(("sfg", True), ps, ms, T.B_FEATURES)
        rest -= pf * mf + ps * ms
        P = {"car": BASE["car"], "duel_shown": BASE["duel_shown"], "duel_idle": BASE["duel_lands"] - BASE["duel_shown"]}
        P["plain"] = 1 - p_cap - pf - ps - sum(P.values())
        for k in ("plain", "duel_idle"):                       # natural spread, natural pay share
            pw = P[k] * nat[k]["pays"]
            uniform((k, True), pw); uniform((k, False), P[k] - pw)
            rest -= pw * nat_mean((k, True))
            rep.append(f"    {k:16s} 1 in {1 / P[k]:9.1f}  pays {nat[k]['pays']:.1%}  mean when it pays {nat_mean((k, True)):.2f}x (natural)")
        tilted(("duel_shown", True), P["duel_shown"], BASE["duel_shown_mean"], T.B_DUEL)
        rest -= P["duel_shown"] * BASE["duel_shown_mean"]
        pw = P["car"] * nat["car"]["pays"]
        uniform(("car", False), P["car"] - pw)
        tilted(("car", True), pw, rest / pw, T.B_CAR)
        rep.append(f"    (a car board pays {nat['car']['pays']:.1%} of the time; mean over all car boards {rest / P['car']:.2f}x)")
    else:
        zero = [c for c in ids if not c[1]]
        win = [c for c in ids if c[1] and c[0] != "cap"]
        n_zero = sum(len(ids[c]) for c in zero)
        if mode in NAT:
            p_zero = sum(v["share"] * (1 - v["pays"]) for v in NAT[mode].values())
        else:
            p_zero = 0.0
            assert n_zero == 0, f"{mode}: {n_zero} zero-win books but no share for them"
        for c in zero:
            uniform(c, p_zero * len(ids[c]) / n_zero)
        merged = ("paying", True); ids[merged] = [i for c in win for i in ids[c]]
        pw = 1 - p_cap - p_zero
        tilted(merged, pw, rest / pw, T.B_FEATURES)
        # The SDK's upload verification (utils/rgs_verification.py, "3-star volatility limits") caps the
        # return carried by wins of 40x the mode's cost or more at 0.9 BET units (`etl40b`; the max-win
        # books count). The U-shaped tilt overshoots that on the bought modes, so the tail keeps its
        # shape but is scaled down to ETL_MAX and the body is re-tilted to carry the rest.
        thr = 40 * cost
        tail = [i for i in ids[merged] if pay[i] >= thr]
        etl = p_cap * CAP + sum(prob[i] * pay[i] for i in tail)
        if etl > T.ETL_MAX and tail:
            pt_now = sum(prob[i] for i in tail); mt = sum(prob[i] * pay[i] for i in tail) / pt_now
            pt = max(0.0, (T.ETL_MAX - p_cap * CAP) / mt)
            for i in tail:
                prob[i] *= pt / pt_now
            body = ("body", True); ids[body] = [i for i in ids[merged] if pay[i] < thr]
            rep.pop()
            tilted(body, pw - pt, (rest - pt * mt) / (pw - pt), T.B_FEATURES)
            rep.append(f"    tail >= {thr:g}x     1 in {1 / pt:9.1f}  mean {mt:8.1f}x  (scaled from {etl:.3f} to {T.ETL_MAX} bet units of return; SDK limit 0.9)")
        if p_zero:
            rep.append(f"    pays nothing     {p_zero:.2%} of the time (natural share)")
    assert abs(sum(prob.values()) - 1) < 1e-9, sum(prob.values())
    assert len(prob) == len(pay), (len(prob), len(pay))
    return prob, pay, rep


def main():
    for mode in COST:
        prob, pay, rep = plan(mode)
        src = os.path.join(PUB, f"lookUpTable_{mode}_0.csv")
        rows = [(int(i), int(w), int(p)) for i, w, p in csv.reader(open(src))]
        assert all(abs(pay[i] * 100 - p) < 0.5 for i, _, p in rows), "table payouts differ from the books"
        new = [(i, max(1, round(prob[i] * TOTAL)), p) for i, _, p in rows]
        W = sum(w for _, w, _ in new)
        rtp = sum(w * p for _, w, p in new) / (W * COST[mode] * 100)
        print(f"{mode:12s} RTP {rtp:.6%}  hit {sum(w for _, w, p in new if p > 0) / W:.2%}  total weight {W}")
        for line in rep:
            print(line)
        if "--write" in sys.argv:
            keep = os.path.join(HERE, "logs", "lut_uniform"); os.makedirs(keep, exist_ok=True)
            if not os.path.exists(os.path.join(keep, os.path.basename(src))):
                shutil.copy(src, keep)
            with open(src, "w", newline="") as fh:
                for i, w, p in new:
                    fh.write(f"{i},{w},{p}\n")
    if "--write" in sys.argv:
        print("written to library/publish_files (uniform tables kept in design/logs/lut_uniform)")


if __name__ == "__main__":
    main()
