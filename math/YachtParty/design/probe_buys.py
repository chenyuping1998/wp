"""Raw probes for the 2026-12-06 buy prices (Stone: buy FREE GAME 100x, buy BONUS 80x, new deluxe
FREE GAME 250x). No books are written; base / ante are not touched.

    /Applications/anaconda3/envs/math-sdk/bin/python games/YachtParty/design/probe_buys.py VARIANT[:N] ... [--seed S]

Each variant plays N bought rounds through the game's own round logic (GameState.play_round, the
zero-FREE-GAME / zero-BONUS redraw included, exactly as check_repeat) with the buy's conditions
patched in memory, and prints what a buyer gets at the variant's price:
    mean (x bet) +- 1 se, mean / cost, the price the mean implies at the 0.9595 fence,
    median / cost, P(win >= cost), P(win >= 5 x cost), SD / cost, natural 20,000x hits,
plus the FREE GAME / BONUS highlight figures of design/measure_raw.py.
"""
import collections
import math
import random
import sys
import time

import measure_raw as MR  # noqa: E402  (sets sys.path and the working directory)
from game_config import BONUS, FG, GameConfig  # noqa: E402
from gamestate import GameState  # noqa: E402

_BUY_BALLOONS = {1: 35, 2: 15, 3: 4, 4: 1}          # the natural count table without its 0 row

VARIANTS = {
    # v1 for reference: three S1, 10 spins, natural balloons
    "fg_v1": dict(mode="buy_fg", cost=65, trigger="S1", n=3, fg={}),
    # four S1 -> 15 spins (a natural outcome), natural balloons
    "fg4": dict(mode="buy_fg", cost=100, trigger="S1", n=4, fg={}),
    # four S1, at least one balloon prize
    "fg4_p1": dict(mode="buy_fg", cost=100, trigger="S1", n=4, fg={"balloon_count": _BUY_BALLOONS}),
    # three S1 with level2 fixed
    "fg3_l2": dict(mode="buy_fg", cost=100, trigger="S1", n=3, fg={"balloon_fixed": ["level2"]}),
    # deluxe: five S1 -> 20 spins
    "dx5": dict(mode="buy_fg", cost=250, trigger="S1", n=5, fg={}),
    "dx5_l2": dict(mode="buy_fg", cost=250, trigger="S1", n=5, fg={"balloon_fixed": ["level2"]}),
    "dx5_l2_p1": dict(mode="buy_fg", cost=250, trigger="S1", n=5,
                      fg={"balloon_fixed": ["level2"], "balloon_count": _BUY_BALLOONS}),
    "dx4_l2": dict(mode="buy_fg", cost=250, trigger="S1", n=4, fg={"balloon_fixed": ["level2"]}),
    "dx5_l2_only": dict(mode="buy_fg", cost=250, trigger="S1", n=5,
                        fg={"balloon_fixed": ["level2"], "balloon_count": {0: 1}}),
    "dx4_l2w": dict(mode="buy_fg", cost=250, trigger="S1", n=4, fg={"balloon_fixed": ["level2", "wildPlus"]}),
    "dx3_l2w": dict(mode="buy_fg", cost=250, trigger="S1", n=3, fg={"balloon_fixed": ["level2", "wildPlus"]}),
    "dx4_l2w_only": dict(mode="buy_fg", cost=250, trigger="S1", n=4,
                         fg={"balloon_fixed": ["level2", "wildPlus"], "balloon_count": {0: 1}}),
    "dx5_w": dict(mode="buy_fg", cost=250, trigger="S1", n=5, fg={"balloon_fixed": ["wildPlus"]}),
    "dx3_w": dict(mode="buy_fg", cost=250, trigger="S1", n=3, fg={"balloon_fixed": ["wildPlus"]}),
    "dx4_w": dict(mode="buy_fg", cost=250, trigger="S1", n=4, fg={"balloon_fixed": ["wildPlus"]}),
    "dx3_w_only": dict(mode="buy_fg", cost=250, trigger="S1", n=3,
                       fg={"balloon_fixed": ["wildPlus"], "balloon_count": {0: 1}}),
    "dx5_p1": dict(mode="buy_fg", cost=250, trigger="S1", n=5, fg={"balloon_count": _BUY_BALLOONS}),
    "fg3_p1": dict(mode="buy_fg", cost=100, trigger="S1", n=3, fg={"balloon_count": _BUY_BALLOONS}),
    "dx5_l2_e1": dict(mode="buy_fg", cost=250, trigger="S1", n=5,
                      fg={"balloon_fixed": ["level2"], "balloon_count": {1: 1}}),
    "dx4_l2_e1": dict(mode="buy_fg", cost=250, trigger="S1", n=4,
                      fg={"balloon_fixed": ["level2"], "balloon_count": {1: 1}}),
    "dx5_l2_nw": dict(mode="buy_fg", cost=250, trigger="S1", n=5,
                      fg={"balloon_fixed": ["level2"],
                          "balloon_weights": {"guestPlus": 28, "freeSpinsPlus2": 22, "level2": 30, "reelIn": 13}}),
    "fg3_g": dict(mode="buy_fg", cost=100, trigger="S1", n=3, fg={"balloon_fixed": ["guestPlus"]}),
    "fg3_w": dict(mode="buy_fg", cost=100, trigger="S1", n=3, fg={"balloon_fixed": ["wildPlus"]}),
    # BONUS
    "bo_v1": dict(mode="buy_bonus", cost=39, trigger="S2", bonus={}),
    "bo_s1": dict(mode="buy_bonus", cost=80, trigger="S2", bonus={"sure_drops": 1}),
    "bo_s2": dict(mode="buy_bonus", cost=80, trigger="S2", bonus={"sure_drops": 2}),
    "bo_s3": dict(mode="buy_bonus", cost=80, trigger="S2", bonus={"sure_drops": 3}),
    "bo_s4": dict(mode="buy_bonus", cost=80, trigger="S2", bonus={"sure_drops": 4}),
    "bo_s5": dict(mode="buy_bonus", cost=80, trigger="S2", bonus={"sure_drops": 5}),
    "bo_p30": dict(mode="buy_bonus", cost=80, trigger="S2", bonus={"drop_p": 0.30}),
    "bo_p33": dict(mode="buy_bonus", cost=80, trigger="S2", bonus={"drop_p": 0.33}),
    "bo_p36": dict(mode="buy_bonus", cost=80, trigger="S2", bonus={"drop_p": 0.36}),
}


def apply_variant(state, v):
    """Patch the buy mode's non-wincap distribution in memory."""
    for bm in state.config.bet_modes:
        if bm.get_name() != v["mode"]:
            continue
        for d in bm.get_distributions():
            if d._criteria == "wincap":
                continue
            c = d._conditions
            c["trigger"] = v["trigger"]
            c["trigger_count"] = v.get("n", 3)
            if "fg" in v:
                c["fg"] = {**FG, **v["fg"]}
            if "bonus" in v:
                c["bonus"] = {**BONUS, **v["bonus"]}
            return d._criteria
    raise KeyError(v["mode"])


def run(state, name, v, n):
    criteria = apply_variant(state, v)
    MR.setup(state, v["mode"], criteria)
    st = collections.Counter()
    wins = []
    t0 = time.time()
    for sim in range(n):
        state.sim = sim
        MR.play(state, v["trigger"], None, st)
        wins.append(state.final_win)
        MR.scan_fg(state.book.events, st)
        MR.scan_bonus(state.book.events, st)
    cost = v["cost"]
    wins.sort()
    mean = sum(wins) / n
    sd = math.sqrt(sum((w - mean) ** 2 for w in wins) / (n - 1))
    ge = lambda x: sum(1 for w in wins if w >= x) / n  # noqa: E731
    cap = sum(1 for w in wins if w >= 20000)
    nc = [w for w in wins if w < 20000]
    print(f"{name} n={n} ({time.time() - t0:.0f}s) cost {cost}: mean {mean:.2f}x +- {sd / math.sqrt(n):.2f} "
          f"= {mean / cost:.2%} of cost; non-cap mean {sum(nc) / len(nc):.2f}x; price at the 0.9595 fence "
          f"{mean / 0.9595:.1f}x")
    print(f"{'':10s} median/cost {wins[n // 2] / cost:.3f} (median {wins[n // 2]:.1f}x)  P>=cost {ge(cost):.2%}  "
          f"P>=5cost {ge(5 * cost):.3%}  SD/cost {sd / cost:.2f}  natural 20,000x {cap} (1 in {n / cap if cap else float('inf'):,.0f})"
          f"  p10/p25/p75/p90 over cost {wins[n // 10] / cost:.3f}/{wins[n // 4] / cost:.3f}/{wins[3 * n // 4] / cost:.3f}/"
          f"{wins[9 * n // 10] / cost:.3f}  P<0.2cost {1 - ge(0.2 * cost):.2%}")
    print(f"{'':10s} price-free: SD/mean {sd / mean:.2f}  median/mean {wins[n // 2] / mean:.3f}  "
          f"P(win >= mean) {ge(mean):.2%}  P(win >= 5 x mean) {ge(5 * mean):.3%}")
    print(f"{'':10s} zero redrawn: FG {st['zero FG redrawn']} BONUS {st['zero BONUS redrawn']};  >=1,000x {ge(1000):.3%}  "
          f">=5,000x {ge(5000):.4%}  >=10,000x {ge(10000):.4%}")
    if st["FG"]:
        MR.report_fg(st, name)
    if st["BONUS"]:
        MR.report_bonus(st, name)
    sys.stdout.flush()


def main():
    seed = 20261206
    args = [a for a in sys.argv[1:]]
    if "--seed" in args:
        i = args.index("--seed")
        seed = int(args[i + 1])
        del args[i:i + 2]
    print(f"# {time.strftime('%Y-%m-%d %H:%M')} probe_buys {' '.join(sys.argv[1:])} (seed {seed})")
    for spec in args:
        if spec.startswith("fg/"):
            # fg/<spins S1 3|4|5>/<fixed prizes, comma-separated or ->/<count: u usual | 0 none | 1 exactly one
            #   | p1 at least one>/<pool: all | nw (no wildPlus)>/<cost>[:N]
            body, _, count = spec.partition(":")
            _, n, fixed, cnt, pool, cost = body.split("/")
            fg = {}
            if fixed != "-":
                fg["balloon_fixed"] = fixed.split(",")
            fg["balloon_count"] = {"u": FG["balloon_count"], "0": {0: 1}, "1": {1: 1}, "p1": _BUY_BALLOONS}[cnt]
            if pool == "nw":
                fg["balloon_weights"] = {k: v for k, v in FG["balloon_weights"].items() if k != "wildPlus"}
            v = dict(mode="buy_fg", cost=float(cost), trigger="S1", n=int(n), fg=fg)
            name = body
        else:
            name, _, count = spec.partition(":")
            v = VARIANTS[name]
        config = GameConfig()
        state = GameState(config)
        random.seed(seed)
        run(state, name, v, int(count or 20000))


if __name__ == "__main__":
    main()
