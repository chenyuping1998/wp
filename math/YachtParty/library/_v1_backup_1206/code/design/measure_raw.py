"""Raw (pre-optimizer) numbers straight from the round logic; no books written.

    /Applications/anaconda3/envs/math-sdk/bin/python games/YachtParty/design/measure_raw.py \
        [--base N] [--mode base|ante] [--fg N] [--fgnat N] [--bonus N] [--wincap K] [--seed S]
        [--scatter JSON] [--fgset JSON] [--bonusset JSON]
        [--base-weights JSON] [--fg-weights JSON] [--fr0-wilds N] [--frw-wilds N]
        [--base-stack JSON] [--fg-stack JSON]

--base N    N natural spins of --mode: RTP split (lines / FREE GAME / BONUS), hit
            rate, respins (share of spins, by kind), card hooks, trigger rates and how
            each trigger came about, zero-paying feature rounds, standard deviation.
--fg N      N bought FREE GAMEs (buy_fg: three S1, 10 spins + balloons).
--fgnat N   N natural FREE GAMEs of --mode (base rounds redrawn until one triggers).
--bonus N   N bought BONUSes; the zero-settling ones are counted, then redrawn.
--wincap K  K forced 20,000x books per mode: repeats needed and time.
--shape S   apply the A / B / C FREE GAME shaping of design/shapes.py (game_config stays on A).
With --base, --fgnat and --bonus in base mode it also prints a rough base SD estimate.
A BONUS that settles at 0 redraws the whole round, as check_repeat does.
Overrides (calibration only; game_config is not changed): --scatter / --fgset /
--bonusset update the condition dicts of every non-wincap distribution;
--base-weights / --fg-weights / --fr0-wilds / --frw-wilds / --base-stack /
--fg-stack rebuild the strips in memory with reels/make_reels.py.
Light on memory: one float per round is kept.
"""
import argparse
import collections
import json
import math
import os
import random
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
GAME = os.path.abspath(os.path.join(HERE, ".."))
ROOT = os.path.abspath(os.path.join(GAME, "..", ".."))
sys.path.insert(0, GAME)
sys.path.insert(0, os.path.join(GAME, "reels"))
sys.path.insert(0, ROOT)
os.chdir(ROOT)

import make_reels as MR  # noqa: E402
from game_config import GameConfig  # noqa: E402
from gamestate import GameState  # noqa: E402
from game_optimization import ANTE_FACTOR, BASEGAME_HR, BONUS_MEAN, FG_MEAN  # noqa: E402
from src.wins.win_manager import WinManager  # noqa: E402


SAMPLES = collections.defaultdict(list)


def setup(state, mode, criteria):
    state.betmode = mode
    state.criteria = criteria
    state.win_manager = WinManager(state.config.basegame_type, state.config.freegame_type, state.config.wincap)
    state.library, state.recorded_events, state._recorded_book_ids, state._payout_ints = {}, {}, {}, []


def deep_update(target: dict, patch: dict) -> dict:
    """Merge one level down: {"count": {"S1": table}} replaces S1's table and keeps S2's."""
    out = dict(target)
    for k, v in patch.items():
        out[k] = {**out[k], **v} if isinstance(v, dict) and isinstance(out.get(k), dict) else v
    return out


def override(state, args):
    config = state.config
    for bm in config.bet_modes:
        for d in bm.get_distributions():
            if d._criteria == "wincap":
                continue
            c = d._conditions
            if args.scatter:
                patch = json.loads(args.scatter)
                if "count" in patch:
                    patch["count"] = {k: {int(n): w for n, w in v.items()} for k, v in patch["count"].items()}
                if "rows" in patch:
                    patch["rows"] = {int(k): v for k, v in patch["rows"].items()}
                if bm.get_name() != "ante" or args.mode == "ante":
                    c["scatter"] = deep_update(c["scatter"], patch)
            for key, arg in (("fg", args.fgset), ("bonus", args.bonusset)):
                if arg:
                    patch = json.loads(arg)
                    for name in ("mults", "fireworks_mults", "spotlight_cells", "fireworks_cells", "balloon_count",
                                 "drop_count"):
                        if name in patch:
                            patch[name] = {int(k): v for k, v in patch[name].items()}
                    c[key] = {**c[key], **patch}
    # Strips are rebuilt with reels/make_reels.build (same seeds as the CSVs: no override = the CSVs).
    stack = lambda text, default: {int(k): v for k, v in json.loads(text).items()} if text else default  # noqa: E731
    wilds = lambda text, default: tuple(int(x) for x in str(text).split(",")) * (5 if "," not in str(text) else 1) \
        if text is not None else default  # noqa: E731
    if args.base_weights or args.base_stack:
        w = {**MR.BASE_WEIGHTS, **json.loads(args.base_weights or "{}")}
        config.reels["BR0"] = MR.build("BR0", w, (0,) * 5, stack(args.base_stack, MR.BASE_STACK))
    if args.fg_weights or args.fg_stack or args.fr0_wilds is not None or args.frw_wilds is not None:
        w = {**MR.FG_WEIGHTS, **json.loads(args.fg_weights or "{}")}
        st = stack(args.fg_stack, MR.FG_STACK)
        config.reels["FR0"] = MR.build("FR0", w, wilds(args.fr0_wilds, MR.FR0_WILDS), st)
        config.reels["FRW"] = MR.build("FRW", w, wilds(args.frw_wilds, MR.FRW_WILDS), st)


def play(state, trigger=None, want=None, stats=None):
    """One round; a FREE GAME or BONUS that settles at 0 redraws the whole round (check_repeat).
    `want` = "FREE"/"BONUS": redraw until that feature triggers."""
    while True:
        state.reset_book()
        state.play_round(trigger)
        state.temp_wins = []
        if state.feature == "BONUS" and state.bonus_win_x100 == 0:
            if stats is not None:
                stats["zero BONUS redrawn"] += 1
            continue
        if state.feature == "FREE" and state.fg_win_x100 == 0:
            if stats is not None:
                stats["zero FG redrawn"] += 1
            continue
        if want is not None and state.feature != want:
            continue
        return


def tail(wins, cost, label):
    wins = sorted(wins)
    n = len(wins)
    mean = sum(wins) / n
    sd = math.sqrt(sum((w - mean) ** 2 for w in wins) / max(n - 1, 1))
    cnt = lambda x: sum(1 for w in wins if w >= x)  # noqa: E731
    print(f"{label:10s} n={n:6d} mean {mean:8.2f}x +- {sd / math.sqrt(n):6.2f} (1 se)  sd {sd:8.1f}  at cost {cost:g}: "
          f"{mean / cost:7.2%}  median {wins[n // 2]:7.1f}  zero {cnt(0) - cnt(0.01)}  p90 {wins[int(n * .9)]:7.1f}  "
          f"p99 {wins[int(n * .99)]:8.1f}  max {wins[-1]:8.1f}")
    print(f"{'':10s} >=100x {cnt(100)}  >=1,000x {cnt(1000)}  >=5,000x {cnt(5000)}  >=10,000x {cnt(10000)}  "
          f"cap {cnt(20000)}   E[win; win>=10,000x] {sum(w for w in wins if w >= 10000) / n:.4f}")
    return mean


def scan_fg(ev, st):
    """FREE GAME statistics from one book's events."""
    t = [e["type"] for e in ev]
    if "balloonPick" not in t:
        return
    st["FG"] += 1
    prizes = next(e["prizes"] for e in ev if e["type"] == "balloonPick")
    for p in prizes[:-1]:
        st[f"prize {p}"] += 1
    st["FG spins"] += t.count("updateFreeSpin")
    st["FG with a collect"] += "wildCollect" in t
    st["spotlight"] += t.count("spotlight")
    st["fireworks"] += t.count("fireworks")
    st["reelIn"] += t.count("reelIn")
    st["FG with spotlight"] += "spotlight" in t
    st["FG with fireworks"] += "fireworks" in t
    st["FG with reelIn"] += "reelIn" in t
    top_seen = top_got = False
    w_total = 0
    f_total = 0
    start = t.index("balloonPick")
    board_f = []
    for i, e in enumerate(ev[start:], start):
        if e["type"] == "reveal":
            fs = [c["multiplier"] for col in e["board"] for c in col if c["name"] == "F"]
            board_f = fs
            w_total += sum(1 for col in e["board"] for c in col if c["name"] == "W")
            f_total += len(fs)
        elif e["type"] in ("spotlight", "fireworks"):
            board_f = board_f + [c["multiplier"] for c in e["cells"]]
            st["spotlight/fireworks F added"] += len(e["cells"])
        elif e["type"] == "reelIn":
            w_total += sum(1 for s in e["toSymbols"] if s == "W")
        if e["type"] in ("reveal", "spotlight", "fireworks") and any(m >= 500 for m in board_f):
            top_seen = True
        if e["type"] == "wildCollect":
            if any(f["multiplier"] >= 500 for f in e["guests"]):
                top_got = True
            st[f"collect at x{e['levelMultiplier']}"] += 1
    special, fg_total = set(), 0
    for e in ev[start:]:
        if e["type"] == "reveal":
            special = set()
        elif e["type"] in ("spotlight", "fireworks"):
            special |= {(c["reel"], c["row"]) for c in e["cells"]}
        elif e["type"] == "wildCollect":
            k = e["levelMultiplier"] * len(e["wilds"])
            for g in e["guests"]:
                src = "special" if (g["reel"], g["row"]) in special else "board"
                top = "500/5000" if g["multiplier"] >= 500 else "2-200"
                st[f"collect {src} F {top} x"] += g["multiplier"] * k
        if e["type"] == "winInfo":
            fg_total += e["totalWin"]
            for w in e["wins"]:
                if w["meta"].get("wildCollect"):
                    st["FG collect x100"] += w["win"]
                elif "lineIndex" in w["meta"]:
                    st["FG lines x100"] += w["win"]
                    st["FG line entries"] += 1
        elif e["type"] == "wildCollect":
            if any(x["multiplier"] >= 500 for x in e["guests"]):
                st["FG top-F collect x100"] += e["win"]
    for p in [x for x in prizes[:-1]] or ["(none)"]:
        st[f"by prize {p} n"] += 1
        st[f"by prize {p} x100"] += fg_total
    levels = [e["multiplier"] for e in ev if e["type"] == "levelUp"]
    top = max(levels, default=1)
    st["W seen"] += w_total
    st["F seen"] += f_total
    st["FG with a 500/5000 F on the board"] += top_seen
    st["FG collecting a 500/5000 F"] += top_got
    st["FG reaching x2+"] += top >= 2
    st["FG reaching x3+"] += top >= 3
    st["FG reaching x10"] += top >= 10
    st["FG reaching x2+ by W alone (no level2)"] += top >= 2 and "level2" not in prizes


def scan_bonus(ev, st):
    t = [e["type"] for e in ev]
    if not any(e["type"] == "freeSpinTrigger" and e["bonusType"] == "BONUS" for e in ev):
        return
    st["BONUS"] += 1
    st["BONUS rounds"] += t.count("bonusRespins") - t.count("seatDrop")
    st["BONUS with a booth collect"] += "boothCollect" in t
    st["BONUS booth collects"] += t.count("boothCollect")
    st["tower successes"] += sum(1 for e in ev if e["type"] == "champagneTower" and e["success"])
    st["drops"] += sum(len(e["guests"]) for e in ev if e["type"] == "seatDrop")


def report_fg(st, label):
    n = max(st["FG"], 1)
    print(f"{'':10s} {label}: collect in {st['FG with a collect'] / n:.1%} of FGs (target ~85%); "
          f"spotlight {st['spotlight'] / n:.3f}/FG = 1 in {n / max(st['spotlight'], 1):.1f} (target 1 in 3); "
          f"fireworks 1 in {n / max(st['fireworks'], 1):.1f} FGs (target 1 in 15); reelIn {st['reelIn'] / n:.2f}/FG")
    print(f"{'':10s} 500/5000 F on the board in 1 of {n / max(st['FG with a 500/5000 F on the board'], 1):.1f} FGs "
          f"(target 1 in 6), collected in 1 of {n / max(st['FG collecting a 500/5000 F'], 1):.1f} (SPEC ~15); "
          f"level x2 {st['FG reaching x2+'] / n:.1%} (30%; by W alone {st['FG reaching x2+ by W alone (no level2)'] / n:.1%}) "
          f"x3 {st['FG reaching x3+'] / n:.1%} (8%) x10 {st['FG reaching x10'] / n:.2%} (1%)")
    spins = max(st["FG spins"], 1)
    print(f"{'':10s} per spin: W {st['W seen'] / spins:.3f} (stopped boards + reelIn), F {st['F seen'] / spins:.2f} "
          f"(stopped boards; spotlight/fireworks add {st['spotlight/fireworks F added'] / spins:.3f}); spins/FG {st['FG spins'] / n:.2f}; "
          "prizes/FG " + " ".join(f"{p} {st['prize ' + p] / n:.2f}" for p in
                                  ("wildPlus", "guestPlus", "freeSpinsPlus2", "level2", "reelIn")))
    print(f"{'':10s} collect by F source: " + "  ".join(
        f"{src} {top} {st[f'collect {src} F {top} x'] / n:.2f}x" for src in ("board", "special") for top in ("2-200", "500/5000")))
    print(f"{'':10s} FG mean by prize (FGs holding it): " + "  ".join(
        f"{p} {st[f'by prize {p} x100'] / 100 / max(st[f'by prize {p} n'], 1):.1f}x ({st[f'by prize {p} n'] / n:.0%})"
        for p in ("(none)", "wildPlus", "guestPlus", "freeSpinsPlus2", "level2", "reelIn")))
    print(f"{'':10s} FG mean split: lines {st['FG lines x100'] / 100 / n:.2f}x  collect {st['FG collect x100'] / 100 / n:.2f}x "
          f"(of which spins collecting a 500/5000 F {st['FG top-F collect x100'] / 100 / n:.2f}x)")


def report_bonus(st, label):
    n = max(st["BONUS"], 1)
    z = st["zero BONUS redrawn"]
    print(f"{'':10s} {label}: raw (before the zero redraw) {n + z} BONUSes, {z} settled at 0 -> at least one booth collect in "
          f"{n / (n + z):.1%} raw (delivered: 100% by construction); tower successes {st['tower successes'] / n:.2f}/BONUS "
          f"(target ~2); rounds {st['BONUS rounds'] / n:.1f}; booth collects {st['BONUS booth collects'] / n:.2f}; seats dropped {st['drops'] / n:.1f}")


def base(state, n, mode):
    setup(state, mode, "basegame")
    st = collections.Counter()
    wins, lines, fgw, bw = [], 0, 0, 0
    fg_wins, bonus_wins = [], []
    for sim in range(n):
        state.sim = sim
        play(state, None, None, st)
        ev = state.book.events
        t = [e["type"] for e in ev]
        wins.append(state.final_win)
        lines += state.base_x100
        st["hit"] += state.final_win > 0
        if not state.feature:
            st["base-only rounds"] += 1
            st["base-only paying"] += state.final_win > 0
            st["base-only win x100"] += state.base_x100
            st["base-only >=10x"] += state.base_x100 >= 1000
            if state.base_x100:
                SAMPLES["base-only paying"].append(state.base_x100 / 100)
        if "scatterRespin" in t:
            st["respin spins"] += 1
            kinds = {c["symbol"] for e in ev if e["type"] == "scatterRespin" for c in e["moves"]}
            for k in kinds:
                st[f"respin {k}"] += 1
        st["respin boards"] += t.count("scatterRespin")
        if "cardHook" in t:
            h = next(e for e in ev if e["type"] == "cardHook")
            st[f"cardHook {h['toSymbol']}"] += 1
        if state.feature:
            how = "card hook" if "cardHook" in t and next(e for e in ev if e["type"] == "cardHook")["toSymbol"] == \
                ("S1" if state.feature == "FREE" else "S2") else "respin" if "scatterRespin" in t else "first board"
            st[f"{state.feature} via {how}"] += 1
            if state.feature == "FREE":
                st["FREE"] += 1
                st[f"FREE {len(state.trigger_cells)} S1"] += 1
                fgw += state.fg_win_x100
                fg_wins.append(state.fg_win_x100 / 100)
                scan_fg(ev, st)
            else:
                st["BONUS trig"] += 1
                bw += state.bonus_win_x100
                bonus_wins.append(state.bonus_win_x100 / 100)
                scan_bonus(ev, st)
            st["feature rounds paying 0"] += state.final_win == 0
    cost = state.get_current_betmode().get_cost()
    mean = sum(wins) / n
    sd = math.sqrt(sum((w - mean) ** 2 for w in wins) / (n - 1))
    print(f"{mode:10s} n={n}  lines {lines / 100 / n:6.2%}  FREE GAME {fgw / 100 / n:6.2%}  BONUS {bw / 100 / n:6.2%}  "
          f"total {mean:6.2%} of 1x bet = {mean / cost:6.2%} RTP at cost {cost:g}  hit rate 1 in {n / max(st['hit'], 1):.3f}  "
          f"sd {sd:.1f}")
    print(f"{'':10s} respins on {st['respin spins'] / n:.2%} of spins (target 6-8%; S1 {st['respin S1'] / n:.2%}, "
          f"S2 {st['respin S2'] / n:.2%}), {st['respin boards'] / max(st['respin spins'], 1):.2f} boards each; "
          f"cardHook S1 1 in {n / max(st['cardHook S1'], 1):.0f}, S2 1 in {n / max(st['cardHook S2'], 1):.0f}")
    print(f"{'':10s} FREE GAME 1 in {n / max(st['FREE'], 1):.1f} (target 120{f'/{ANTE_FACTOR}' if mode == 'ante' else ''}; "
          f"3/4/5 S1 = {st['FREE 3 S1']}/{st['FREE 4 S1']}/{st['FREE 5 S1']}; first board {st['FREE via first board']}, "
          f"respin {st['FREE via respin']}, card hook {st['FREE via card hook']})  BONUS 1 in {n / max(st['BONUS trig'], 1):.1f} "
          f"(target 220{f'/{ANTE_FACTOR}' if mode == 'ante' else ''}; first board {st['BONUS via first board']}, respin "
          f"{st['BONUS via respin']}, card hook {st['BONUS via card hook']}); zero BONUS redrawn {st['zero BONUS redrawn']}, "
          f"zero FG redrawn {st['zero FG redrawn']}; "
          f"feature rounds paying 0: {st['feature rounds paying 0']}")
    bo = max(st["base-only rounds"], 1)
    print(f"{'':10s} base-only rounds (the basegame/0 fences): hit rate 1 in {bo / max(st['base-only paying'], 1):.2f}, "
          f"mean of a paying one {st['base-only win x100'] / 100 / max(st['base-only paying'], 1):.3f}x "
          f"(draft fence ~{(0.9602 - 0.0015 - FG_MEAN / 120 - BONUS_MEAN / 220) * BASEGAME_HR:.2f}x at 1 in {BASEGAME_HR}), >=10x 1 in {bo / max(st['base-only >=10x'], 1):.0f}")
    SAMPLES["FG 1 in"] = n / max(st["FREE"], 1)
    if fg_wins:
        print(f"{'':10s} natural FG mean {sum(fg_wins) / len(fg_wins):.1f}x over {len(fg_wins)}; "
              f"natural BONUS mean {sum(bonus_wins) / max(len(bonus_wins), 1):.1f}x over {len(bonus_wins)}")
        report_fg(st, "natural FGs in this run")
    return st


def feature(state, mode, criteria, n, label, trigger=None, want=None):
    setup(state, mode, criteria)
    if trigger is None:
        trigger = state.get_current_distribution_conditions()["trigger"]
    st = collections.Counter()
    wins = []
    t0 = time.time()
    for sim in range(n):
        state.sim = sim
        play(state, trigger, want, st)
        wins.append(state.final_win)
        scan_fg(state.book.events, st)
        scan_bonus(state.book.events, st)
        own = state.fg_win_x100 if want == "FREE" or criteria == "freegame" else state.bonus_win_x100
        st["feature paying 0"] += own == 0
        st["feature paying < 5x"] += own < 500
    cost = state.get_current_betmode().get_cost()
    mean = tail(wins, cost, label)
    SAMPLES[label] = wins
    print(f"{'':10s} ({time.time() - t0:.0f}s) feature itself paying 0: {st['feature paying 0']}  "
          f"paying < 5x: {st['feature paying < 5x'] / n:.1%}  zero redrawn: FG {st['zero FG redrawn']} "
          f"BONUS {st['zero BONUS redrawn']}  price at 0.96: {mean / 0.96:.1f}x")
    if st["FG"]:
        report_fg(st, label)
    if st["BONUS"]:
        report_bonus(st, label)


def sd_estimate(fg_label: str, bonus_label: str) -> None:
    """Rough base-mode SD as the optimizer would publish it (house rule A8 wants 20-50):
    FG at its measured raw rate, BONUS at 1 in 220, the basegame fence at 1 in BASEGAME_HR with
    the raw paying base-only rounds scaled to the lines return left over, the 20,000x slice at
    0.0015 of the bet. Second moments from the samples, so the FG tail makes it noisy."""
    fg, bon, bg = SAMPLES.get(fg_label), SAMPLES.get(bonus_label), SAMPLES.get("base-only paying")
    if not (fg and bon and bg and "FG 1 in" in SAMPLES):
        return
    n_fg = SAMPLES["FG 1 in"]
    mfg, mb, mbg = sum(fg) / len(fg), sum(bon) / len(bon), sum(bg) / len(bg)
    lines = 0.9602 - 0.0015 - mfg / n_fg - mb / 220
    scale = lines * BASEGAME_HR / mbg
    parts = {"FG": sum(x * x for x in fg) / len(fg) / n_fg, "BONUS": sum(x * x for x in bon) / len(bon) / 220,
             "basegame": scale ** 2 * sum(x * x for x in bg) / len(bg) / BASEGAME_HR, "20,000x slice": 0.0015 * 20000}
    sd = math.sqrt(sum(parts.values()) - 0.9602 ** 2)
    print(f"{'':10s} base SD estimate {sd:.1f} (FG 1 in {n_fg:.0f} at {mfg:.1f}x, BONUS 1 in 220 at {mb:.1f}x, "
          f"lines {lines:.3f} = basegame fence {lines * BASEGAME_HR:.2f}x at 1 in {BASEGAME_HR}; E[X^2] parts "
          + ", ".join(f"{k} {v:.0f}" for k, v in parts.items()) + ")")


def wincap(state, k):
    for bm in state.config.bet_modes:
        setup(state, bm.get_name(), "wincap")
        t0 = time.time()
        reps = []
        for sim in range(k):
            state.run_spin(sim)
            assert state.final_win == state.config.wincap
            reps.append(state.repeat_count)
            state.library = {}
        print(f"{bm.get_name():10s} wincap {k}/{k} books in {time.time() - t0:.1f}s, repeats per book {reps}")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--base", type=int, default=0)
    ap.add_argument("--mode", default="base")
    ap.add_argument("--fg", type=int, default=0)
    ap.add_argument("--fgnat", type=int, default=0)
    ap.add_argument("--bonus", type=int, default=0)
    ap.add_argument("--wincap", type=int, default=0)
    ap.add_argument("--seed", type=int, default=20261204)
    ap.add_argument("--scatter")
    ap.add_argument("--fgset")
    ap.add_argument("--bonusset")
    ap.add_argument("--base-weights")
    ap.add_argument("--fg-weights")
    ap.add_argument("--fr0-wilds", help="W per reel: N or a,b,c,d,e")
    ap.add_argument("--frw-wilds", help="W per reel: N or a,b,c,d,e")
    ap.add_argument("--shape", help="A / B / C from design/shapes.py (explicit flags win)")
    ap.add_argument("--base-stack")
    ap.add_argument("--fg-stack")
    args = ap.parse_args()
    if args.shape:
        from shapes import SHAPES
        for key, value in SHAPES[args.shape].items():
            if getattr(args, key) is None:
                setattr(args, key, json.dumps(value) if isinstance(value, dict) else value)
    config = GameConfig()
    state = GameState(config)
    override(state, args)
    random.seed(args.seed)
    print(f"# {time.strftime('%Y-%m-%d %H:%M')} measure_raw {' '.join(sys.argv[1:])}")
    if args.base:
        base(state, args.base, args.mode)
    if args.fg:
        feature(state, "buy_fg", "freegame", args.fg, "buy_fg")
    if args.fgnat:
        feature(state, args.mode, "freegame", args.fgnat, f"{args.mode} FG", None, "FREE")
    if args.bonus:
        feature(state, "buy_bonus", "bonus", args.bonus, "buy_bonus")
    if args.base and args.fgnat and args.bonus and args.mode == "base":
        sd_estimate(f"{args.mode} FG", "buy_bonus")
    if args.wincap:
        wincap(state, args.wincap)


if __name__ == "__main__":
    main()
