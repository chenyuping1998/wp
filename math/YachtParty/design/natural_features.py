"""Natural feature fences for Yacht Party (2026-12-04, after the first full run).

Why: the first full run's optimizer met every fence's rate and mean but squeezed the
FREE GAME fence to SD 81 (natural 268): base SD came out 10.7 (house rule A8: 20-50),
and a 500x+ win dropped to 1 in ~727 FREE GAMEs against the "top tier collected
1 in 26" that Stone approved with direction C. Books are fine; only the weights are.

The base-only fence had the same problem: paying base rounds under 1x went from 61%
(natural) to 89%, 1-5x from 34% to 6%, and 10x+ / 50x+ ran 2.5x / 3.4x their natural rate.

What: a deterministic step on the published lookup tables, after the optimizer and
before generate_configs / the stat sheet / execute_all_tests (run.py). In every mode,
each fence named in FENCES (criteria "freegame", "bonus", "basegame"; books paying under
the 20,000x cap; the "0" and "wincap" fences are single-payout and untouched)
gets its natural per-book distribution back: every book in the fence the same weight,
except one flat factor below the fence mean and one above it, solved so that the
fence keeps EXACTLY the probability and the mean the optimizer gave it. So the mode's
RTP, hit rate, feature rates, the wincap slice and every other book's weight do not
move; only the shape inside the fence changes (relative frequencies inside each half
are the simulation's own).

Idempotent: the fence probability and mean are read back unchanged, so a second pass
gives the same weights (up to integer rounding of a 2^50-scale weight).

    /Applications/anaconda3/envs/math-sdk/bin/python games/YachtParty/design/natural_features.py [--report-only] [publish_dir] [mode ...]

2026-12-06: run.py passes only the modes it simulated (`modes=`), so a buy-only rerun never rewrites
the base / ante tables; buy_fg_deluxe added. With no mode named on the command line, every mode.
"""
import csv
import io
import json
import sys
from collections import defaultdict
from pathlib import Path

import numpy as np
import zstandard

GAME = Path(__file__).resolve().parent.parent
MODES = ("base", "ante", "buy_fg", "buy_bonus", "buy_fg_deluxe")
FENCES = ("freegame", "bonus", "basegame")
CAP_X100 = 2_000_000
# FG flags per book: [is FG, 500/5000 F on a board, 500/5000 F collected, top level, spotlights,
#                     fireworks, has a collect, is BONUS]
NFLAG = 8


def read_lut(path):
    return np.array([[int(v) for v in r] for r in csv.reader(open(path)) if r], dtype=np.int64)


def tag_books(pub, mode, ids):
    pos = {int(i): k for k, i in enumerate(ids)}
    crit = [None] * len(ids)
    flags = np.zeros((len(ids), NFLAG), dtype=np.int64)
    with open(pub / f"books_{mode}.jsonl.zst", "rb") as fh:
        for line in io.TextIOWrapper(zstandard.ZstdDecompressor().stream_reader(fh), encoding="utf-8"):
            if not line.strip():
                continue
            b = json.loads(line)
            k = pos[b["id"]]
            crit[k] = b.get("criteria")
            ev = b["events"]
            t = [e["type"] for e in ev]
            if "balloonPick" in t:
                start = t.index("balloonPick")
                seen = got = False
                board_f = []
                for e in ev[start:]:
                    if e["type"] == "reveal":
                        board_f = [c["multiplier"] for col in e["board"] for c in col if c["name"] == "F"]
                    elif e["type"] in ("spotlight", "fireworks"):
                        board_f = board_f + [c["multiplier"] for c in e["cells"]]
                    if e["type"] in ("reveal", "spotlight", "fireworks") and any(m >= 500 for m in board_f):
                        seen = True
                    if e["type"] == "wildCollect" and any(g["multiplier"] >= 500 for g in e["guests"]):
                        got = True
                top = max((e["multiplier"] for e in ev if e["type"] == "levelUp"), default=1)
                flags[k] = [1, seen, got, top, t.count("spotlight"), t.count("fireworks"), "wildCollect" in t, 0]
            elif any(e["type"] == "freeSpinTrigger" and e.get("bonusType") == "BONUS" for e in ev):
                flags[k, 7] = 1
    assert all(c is not None for c in crit), f"{mode}: lookup ids missing from the books"
    return np.array(crit, dtype=object), flags


def reshape(lut, crit):
    """New float probabilities; feature fences natural with two flat factors."""
    w = lut[:, 1].astype(np.float64)
    p = w / w.sum()
    x = lut[:, 2] / 100.0
    new = p.copy()
    info = {}
    for fence in FENCES:
        idx = np.where((crit == fence) & (lut[:, 2] < CAP_X100))[0]
        if len(idx) == 0:
            continue
        P = p[idx].sum()
        M = float(p[idx] @ x[idx]) / P
        xi = x[idx]
        lo, hi = xi < M, xi >= M
        a = np.array([[lo.sum(), hi.sum()], [xi[lo].sum(), xi[hi].sum()]], dtype=np.float64)
        c_lo, c_hi = np.linalg.solve(a, np.array([P, P * M]))
        assert c_lo > 0 and c_hi > 0, f"{fence}: two-factor solution not positive ({c_lo}, {c_hi})"
        new[idx] = np.where(lo, c_lo, c_hi)
        info[fence] = {"books": int(len(idx)), "prob": P, "mean": M, "natural_mean": float(xi.mean()),
                       "hi_over_lo": float(c_hi / c_lo)}
    return new, info


def to_weights(prob, total):
    w = np.maximum(np.rint(prob * total), 1).astype(np.int64)
    return w


def summary(lut, w, flags, cost):
    p = w / w.sum()
    x = lut[:, 2] / 100.0
    mu = float(p @ x)
    out = {"rtp": mu / cost, "mean_x": mu, "sd": float(np.sqrt(p @ (x - mu) ** 2)),
           "hit_one_in": float(1 / p[x > 0].sum()), "cap_one_in": float(1 / p[lut[:, 2] >= CAP_X100].sum())}
    for t in (100, 500, 1000, 5000, 10000):
        s = p[x >= t].sum()
        out[f"win>={t}x_one_in"] = float(1 / s) if s else None
    fg = flags[:, 0] > 0
    if fg.any():
        q = p[fg] / p[fg].sum()
        f = flags[fg]
        xf = x[fg]
        o = np.argsort(xf)
        out["fg_one_in"] = float(1 / p[fg].sum())
        out["fg_mean_x"] = float(q @ xf)
        out["fg_sd"] = float(np.sqrt(q @ (xf - q @ xf) ** 2))
        out["fg_median_x"] = float(xf[o][np.searchsorted(np.cumsum(q[o]), 0.5)])
        out["fg_top_on_board_one_in"] = float(1 / (q @ f[:, 1]))
        out["fg_top_collected_one_in"] = float(1 / (q @ f[:, 2]))
        out["fg_level_x2"] = float(q @ (f[:, 3] >= 2))
        out["fg_level_x3"] = float(q @ (f[:, 3] >= 3))
        out["fg_level_x10"] = float(q @ (f[:, 3] >= 10))
        out["fg_spotlight_one_in"] = float(1 / (q @ f[:, 4]))
        out["fg_fireworks_one_in"] = float(1 / (q @ (f[:, 5] > 0)))
        out["fg_collect_share"] = float(q @ f[:, 6])
        for t in (500, 1000, 5000):
            out[f"fg>={t}x_one_in_fg"] = float(1 / q[xf >= t].sum()) if q[xf >= t].sum() else None
    bo = flags[:, 7] > 0
    if bo.any():
        q = p[bo] / p[bo].sum()
        out["bonus_one_in"] = float(1 / p[bo].sum())
        out["bonus_mean_x"] = float(q @ x[bo])
        out["bonus_sd"] = float(np.sqrt(q @ (x[bo] - q @ x[bo]) ** 2))
    return out


def fmt(s):
    keys = [k for k in s]
    parts = []
    for k in keys:
        v = s[k]
        if v is None:
            parts.append(f"{k} none")
        elif k == "rtp":
            parts.append(f"rtp {v * 100:.4f}%")
        elif "one_in" in k:
            parts.append(f"{k} {v:,.1f}")
        elif k.startswith("fg_level") or k == "fg_collect_share":
            parts.append(f"{k} {v * 100:.2f}%")
        else:
            parts.append(f"{k} {v:.3f}")
    return "\n      ".join(", ".join(parts[i:i + 5]) for i in range(0, len(parts), 5))


def apply(pub=None, write=True, modes=None):
    """`modes`: only these (run.py passes the modes it simulated). 12-06: a pass over a mode that was
    not re-simulated could still move its weights by integer rounding, and base / ante must stay
    byte-identical when only the buys are re-run."""
    pub = Path(pub) if pub else GAME / "library" / "publish_files"
    costs = {m["name"]: m["cost"] for m in json.load(open(pub / "index.json"))["modes"]}
    for mode in (modes or MODES):
        if mode not in costs:
            continue
        path = pub / f"lookUpTable_{mode}_0.csv"
        lut = read_lut(path)
        crit, flags = tag_books(pub, mode, lut[:, 0])
        before = summary(lut, lut[:, 1], flags, costs[mode])
        prob, info = reshape(lut, crit)
        w = to_weights(prob, int(lut[:, 1].sum()))
        after = summary(lut, w, flags, costs[mode])
        print(f"== {mode} (cost {costs[mode]})")
        for fence, d in info.items():
            print(f"   fence {fence}: {d['books']} books, prob 1 in {1 / d['prob']:,.1f}, mean {d['mean']:.3f}x "
                  f"(natural {d['natural_mean']:.3f}x), above-mean factor {d['hi_over_lo']:.4f}")
        print("   before: " + fmt(before))
        print("   after:  " + fmt(after))
        assert abs(after["rtp"] - before["rtp"]) < 2e-6, f"{mode}: RTP moved {before['rtp']} -> {after['rtp']}"
        if write:
            with open(path, "w", newline="") as fh:
                csv.writer(fh).writerows(zip(lut[:, 0].tolist(), w.tolist(), lut[:, 2].tolist()))
    print("written" if write else "report only (nothing written)")


if __name__ == "__main__":
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    only = [a for a in args if a in MODES]
    dirs = [a for a in args if a not in MODES]
    apply(dirs[0] if dirs else None, write="--report-only" not in sys.argv, modes=only or None)
