"""Try a higher-volatility Hairpin Heat without the full pipeline (Stone 2026-11-23: 「這款整體起伏要比 Bounty 大 試試看」).

    /Applications/anaconda3/envs/math-sdk/bin/python games/hairpin_heat/design/try_volatility.py <variant> [scale]

Plays rounds in memory (payout + kind only, no books, single process, a few MB), then weights them the
way design/weigh_books.py does for the published tables: every kind of round gets an agreed share of
spins, and inside a kind the simulated spread is tilted (1 + win)^-a until the mode's RTP is exact.
Prints the same volatility profile as volatility_profile.py, so the numbers compare with Bounty Blade's
published tables line for line. Results are saved to design/logs/try_<variant>.json.

Variants
    v0   the first-pass weights in game_config, Bounty Blade's frequencies (FG 1/200 @60x, SFG 1/1500 @150x)
    hv   "swings more": fatter multiplier tails, fewer-but-bigger free games, the duel's share cut so the
         car keeps its strength, FG 1/250 @75x, SFG 1/2000 @200x
`scale` multiplies the sample sizes (default 1: base 300k spins, features 12-60k rounds; about 5 minutes).
A small in-memory sample has a thin tail: the >=1,000x figures are rough until the full simulation.
"""
import json
import math
import os
import random
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
GAME = os.path.abspath(os.path.join(HERE, ".."))
ROOT = os.path.abspath(os.path.join(GAME, "..", ".."))
sys.path.insert(0, GAME); sys.path.insert(0, ROOT); sys.path.insert(0, HERE)
os.chdir(ROOT)

import game_config as gc  # noqa: E402
from measure_raw import setup  # noqa: E402

CAP = 20000.0
RTP = {"base": 0.9603, "buy_car": 0.9604, "buy_vs": 0.9605, "bonus": 0.9606, "super_bonus": 0.9608}
COST = {"base": 1, "buy_car": 30, "buy_vs": 60, "bonus": 100, "super_bonus": 200}
CAP_RTP = 0.001
BANDS = [(0, 1), (1, 5), (5, 20), (20, 100), (100, 1000), (1000, 1e9)]

TARGETS = {
    "v0": dict(car=1 / 14, duel_lands=1 / 9, duel_shown=1 / 12, duel_shown_mean=2.9, fg=(1 / 200, 60.0), sfg=(1 / 1500, 150.0)),
    "hv": dict(car=1 / 14, duel_lands=1 / 9, duel_shown=1 / 12, duel_shown_mean=2.0, fg=(1 / 250, 75.0), sfg=(1 / 2000, 200.0)),
}
# hv2 / hv3: the same rounds as hv, weighted with a U-shaped tilt: exp(-a*L + b*L^2), L = log(1 + win).
# b > 0 moves probability from the middle to both ends (more poor rounds AND more big ones) at the
# same mean; b is the volatility knob, a is still solved for the RTP.
TARGETS["hv2"] = dict(TARGETS["hv"], b=0.06)
TARGETS["hv3"] = dict(TARGETS["hv"], b=0.12)
# hv2c: hv2, but the base-game CAR keeps the plain tilt (b = 0). The U-shape pushes a car board's typical
# win down (median when it pays 2.0x -> 1.3x), and the car is the game's signature beat.
TARGETS["hv2c"] = dict(TARGETS["hv"], b=0.06, car_b=0.0)
B_KNOB = [0.0]


def scale_tail(table, factor, start=15):
    for k in list(table):
        if k >= start:
            table[k] *= factor


def apply_variant(name):
    """2026-11-23: the "hv" tables were chosen (Stone picked the middle strength) and are now the values
    in game_config.py, so there is nothing to mutate. The first-pass ("v0") tables are in the cached
    design/logs/sims_v0_1.json and its report try_v0.txt; re-simulating v0 needs the old tables."""
    assert name != "v0" or os.path.exists(os.path.join(HERE, "logs", "sims_v0_1.json")), "v0 tables are no longer in game_config"


def kind_of(events, payout):
    trig = [e for e in events if e["type"] == "freeSpinTrigger"]
    if payout >= CAP:
        return "cap"
    if trig:
        return "sfg" if trig[0]["bonusType"] == "SFG" else "fg"
    first = next(k for k, e in enumerate(events) if e["type"] == "setTotalWin")
    head = events[:first]
    if any(e["type"] == "carReel" for e in head):
        return "car"
    if any(e["type"] == "duelReel" and e["expanded"] for e in head):
        return "duel_shown"
    if any(e["type"] == "duelReel" for e in head):
        return "duel_idle"
    return "plain"


def simulate(state, mode, criteria, n, seed):
    random.seed(seed)
    setup(state, mode, criteria)
    layout = state.get_current_distribution_conditions()["force_layout"]
    out = {}
    for sim in range(n):
        state.sim = sim; state.reset_book(); state.play_round(layout); state.temp_wins = []
        win = round(state.final_win, 2)
        out.setdefault(kind_of(state.book.events, win), []).append(win)
    return out


def tilt(pays, target):
    """Probabilities proportional to (1 + p)^-a over `pays` with mean `target`."""
    logs = [math.log1p(p) for p in pays]
    target = min(max(target, min(pays) + 1e-9), max(pays) - 1e-9)

    b = B_KNOB[0]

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


def weigh(mode, sims, tg, notes):
    """[(payout, probability)] for one mode."""
    cost = COST[mode]; target = RTP[mode] * cost
    p_cap = CAP_RTP * cost / CAP
    rows = [(CAP, p_cap)]
    rest = target - p_cap * CAP

    def add_uniform(pays, p):
        rows.extend((x, p / len(pays)) for x in pays)

    def add_tilted(label, pays, p, mean):
        w, a = tilt(pays, mean)
        rows.extend((x, p * wi) for x, wi in zip(pays, w))
        notes.append(f"    {label:22s} 1 in {1 / p:9.1f}  mean {mean:8.2f}x  tilt a={a:+.3f}  raw mean {sum(pays) / len(pays):8.2f}x  rounds {len(pays)}")

    if mode == "base":
        base, fg, sfg = sims["base"], sims["fg"]["fg"], sims["sfg"]["sfg"]
        pf, mf = tg["fg"]; ps, ms = tg["sfg"]
        add_tilted("free game", fg, pf, mf); add_tilted("super free game", sfg, ps, ms)
        rest -= pf * mf + ps * ms
        P = {"car": tg["car"], "duel_shown": tg["duel_shown"], "duel_idle": tg["duel_lands"] - tg["duel_shown"]}
        P["plain"] = 1 - p_cap - pf - ps - sum(P.values())
        for k in ("plain", "duel_idle"):
            add_uniform(base[k], P[k])
            m = sum(base[k]) / len(base[k]); rest -= P[k] * m
            notes.append(f"    {k:22s} 1 in {1 / P[k]:9.1f}  mean {m:8.2f}x (natural)")
        keep_b = B_KNOB[0]; B_KNOB[0] = 0.0
        add_tilted("duel shown", base["duel_shown"], P["duel_shown"], tg["duel_shown_mean"])
        B_KNOB[0] = keep_b
        rest -= P["duel_shown"] * tg["duel_shown_mean"]
        car = base["car"]; paying = [x for x in car if x > 0]
        pw = P["car"] * len(paying) / len(car)
        rows.append((0.0, P["car"] - pw))
        keep_b = B_KNOB[0]; B_KNOB[0] = tg.get("car_b", keep_b)
        add_tilted("car (when it pays)", paying, pw, rest / pw)
        result_car_b = B_KNOB[0]; B_KNOB[0] = keep_b
        notes.append(f"    car pays {len(paying) / len(car):.1%} of its boards; mean over all car boards {rest / P['car']:.2f}x")
    else:
        key = {"buy_car": "buy_car", "buy_vs": "buy_vs", "bonus": "bonus", "super_bonus": "sfg"}[mode]
        pays = [x for kind, v in sims[key].items() if kind != "cap" for x in v]
        zero = sum(1 for x in pays if x == 0) / len(pays)
        paying = [x for x in pays if x > 0]
        rows.append((0.0, zero * (1 - p_cap)))
        pw = (1 - p_cap) * (1 - zero)
        add_tilted("paying rounds", paying, pw, rest / pw)
    return rows


def profile(rows, cost):
    tot = sum(p for _, p in rows)
    mean = sum(x * p for x, p in rows) / tot
    var = sum(p * (x - mean) ** 2 for x, p in rows) / tot
    out = {"rtp": mean / cost, "hit": sum(p for x, p in rows if x > 0) / tot, "std": var ** 0.5 / cost}
    for t in (10, 100, 1000, 5000):
        pr = sum(p for x, p in rows if x >= t) / tot
        out[f"1in_{t}x"] = (1 / pr) if pr else float("inf")
    out["bands"] = [sum(x * p for x, p in rows if lo * cost <= x < hi * cost and x > 0) / tot / mean for lo, hi in BANDS]
    paid = sorted((x, p) for x, p in rows if x > 0); half = sum(p for _, p in paid) / 2; acc = 0
    for x, p in paid:
        acc += p
        if acc >= half:
            out["median_win"] = x; break
    return out


def car_stats(rows_base, sims, tg):
    """After weighting: how a car board pays (share that pays, median, >=10x)."""
    return None


def main():
    variant = sys.argv[1]
    scale = float(sys.argv[2]) if len(sys.argv) > 2 else 1.0
    apply_variant(variant)
    from gamestate import GameState
    config = gc.GameConfig(); state = GameState(config)
    t0 = time.time()
    plan = [("base", "base", "basegame", 300000), ("fg", "base", "freegame", 12000), ("sfg", "base", "superfreegame", 12000),
            ("buy_car", "buy_car", "basegame", 60000), ("buy_vs", "buy_vs", "basegame", 60000), ("bonus", "bonus", "freegame", 12000)]
    raw = "v0" if variant == "v0" else "hv"
    cache = os.path.join(HERE, "logs", f"sims_{raw}_{scale:g}.json")
    if os.path.exists(cache):
        sims = json.load(open(cache)); print("  reusing", os.path.basename(cache))
    else:
        sims = {}
        for i, (key, mode, criteria, n) in enumerate(plan):
            sims[key] = simulate(state, mode, criteria, int(n * scale), 20261123 + i)
            print(f"  simulated {key:8s} {sum(len(v) for v in sims[key].values()):7d} rounds  {time.time() - t0:5.0f}s", flush=True)
        os.makedirs(os.path.dirname(cache), exist_ok=True); json.dump(sims, open(cache, "w"))
    tg = TARGETS[variant]
    B_KNOB[0] = tg.get("b", 0.0)
    result = {}
    for mode in ("base", "buy_car", "buy_vs", "bonus", "super_bonus"):
        notes = []
        rows = weigh(mode, sims, tg, notes)
        r = profile(rows, COST[mode]); result[mode] = r
        print(f"hairpin_heat[{variant}]/{mode:12s} RTP {r['rtp']:.4f}  hit {r['hit']:6.1%}  std {r['std']:6.2f}x cost  median win {r['median_win']:6.2f}x  "
              f">=10x 1 in {r['1in_10x']:.0f}  >=100x 1 in {r['1in_100x']:.0f}  >=1000x 1 in {r['1in_1000x']:,.0f}  >=5000x 1 in {r['1in_5000x']:,.0f}")
        print("      share of return by win (x cost)  " + "  ".join(f"{lo:g}-{hi:g}: {s:5.1%}" if hi < 1e9 else f"{lo:g}+: {s:5.1%}" for (lo, hi), s in zip(BANDS, r["bands"])))
        for line in notes:
            print(line)
        if mode == "base":
            # the car after weighting: probabilities of the car rows are the last len(paying)+1 rows added
            car = sims["base"]["car"]; paying = [x for x in car if x > 0]
            keep_b = B_KNOB[0]; B_KNOB[0] = tg.get("car_b", keep_b)
            w, _ = tilt(paying, (sum(x * p for x, p in rows[-len(paying):]) / sum(p for _, p in rows[-len(paying):])))
            B_KNOB[0] = keep_b
            order = sorted(zip(paying, w)); acc = 0; med = None
            for x, wi in order:
                acc += wi
                if acc >= 0.5 and med is None:
                    med = x
            ge10 = sum(wi for x, wi in zip(paying, w) if x >= 10) * len(paying) / len(car)
            result["car"] = {"pays": len(paying) / len(car), "median_when_pays": med, "ge10_share_of_car_boards": ge10}
            print(f"    car after weighting: pays {len(paying) / len(car):.1%}, median when it pays {med:.1f}x, >=10x on {ge10:.1%} of car boards")
    os.makedirs(os.path.join(HERE, "logs"), exist_ok=True)
    json.dump(result, open(os.path.join(HERE, "logs", f"try_{variant}.json"), "w"), indent=1)
    print(f"done in {time.time() - t0:.0f}s")


if __name__ == "__main__":
    main()
