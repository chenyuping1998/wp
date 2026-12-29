"""Natural feature fences for Tan Lines (ported from games/YachtParty/design/natural_features.py, 2026-12-16).

Why (house-rules A8): the SDK optimizer meets every fence's rate and mean but squeezes the free-game fence into a
narrow distribution; on Aurum Tower v3 (this machine) the 100x buy came out at SD 104 against a natural ~430, and
the base game at SD 8.7. Tan Lines needs base SD 25-50, which only the natural long tail of the ladder free game
can carry.

What: a deterministic step on the published lookup tables, after the optimizer and before generate_configs / the
stat sheet / execute_all_tests (run.py). In every mode, each fence named in FENCES (books paying under the 25,000x
cap; the "0" and "wincap" fences are single-payout and untouched) gets its natural per-book distribution back: every
book in the fence the same weight, except one flat factor below the fence mean and one above it, solved so that the
fence keeps EXACTLY the probability and the mean the optimizer gave it. Mode RTP, hit rate, feature rate, the wincap
slice and every other fence do not move.

    /Applications/anaconda3/envs/math-sdk/bin/python games/tan_lines/design/natural_features.py [--report-only] [publish_dir] [mode ...]
"""
import csv
import io
import json
import sys
from pathlib import Path

import numpy as np
import zstandard

GAME = Path(__file__).resolve().parent.parent
MODES = ("base", "ante", "power", "bonus", "round16", "draw", "semifinal")
# the DRAW buy keeps one fence per drawn start step, so the draw odds and each step's mean stay what the optimizer set
FENCES = ("freegame", "basegame") + tuple(f"draw{k}" for k in range(6))
CAP_X100 = 2_500_000
LADDER = (1, 2, 3, 5, 8, 12)
# flags per book: [has a free game, top ladder multiplier, spins, base board shows a 4x4+ person block with >=3 rows]
NFLAG = 4


def read_lut(path):
    return np.array([[int(v) for v in r] for r in csv.reader(open(path)) if r], dtype=np.int64)


def spotlight(reveal):
    for bar in reveal["bars"]:
        s = bar["size"]
        if s < 4:
            continue
        for k, sym in enumerate(bar["symbols"]):
            # reveal is post-conversion: a person block the spike turned WILD keeps its person in `from`
            if sym["name"].startswith("H") or str(sym.get("from", "")).startswith("H"):
                top = k * s - bar["offset"]
                if min(top + s - 1, 5) - max(top, 0) + 1 >= 3:
                    return True
    return False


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
            first = next(e for e in ev if e["type"] == "reveal")
            flags[k, 3] = spotlight(first)
            if any(e["type"] == "freeSpinTrigger" for e in ev):
                flags[k, 0] = 1
                flags[k, 1] = max((e["globalMult"] for e in ev if e["type"] == "updateGlobalMult"), default=1)
                flags[k, 2] = sum(1 for e in ev if e["type"] == "updateFreeSpin")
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
    return np.maximum(np.rint(prob * total), 1).astype(np.int64)


def summary(lut, w, flags, cost):
    p = w / w.sum()
    x = lut[:, 2] / 100.0
    mu = float(p @ x)
    out = {"rtp": mu / cost, "mean_x": mu, "sd": float(np.sqrt(p @ (x - mu) ** 2)),
           "hit_one_in": float(1 / p[x > 0].sum()), "cap_one_in": float(1 / p[lut[:, 2] >= CAP_X100].sum())}
    for t in (100, 500, 1000, 5000, 10000):
        s = p[x >= t].sum()
        out[f"win>={t}x_one_in"] = float(1 / s) if s else None
    s = p[flags[:, 3] > 0].sum()
    out["spotlight_one_in"] = float(1 / s) if s else None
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
        out["fg_mean_spins"] = float(q @ f[:, 2])
        for m in (2, 5, 12):
            out[f"fg_reach_x{m}"] = float(q @ (f[:, 1] >= m))
        for t in (500, 1000, 5000):
            out[f"fg>={t}x_one_in_fg"] = float(1 / q[xf >= t].sum()) if q[xf >= t].sum() else None
    return out


def fmt(s):
    parts = []
    for k, v in s.items():
        if v is None:
            parts.append(f"{k} none")
        elif k == "rtp":
            parts.append(f"rtp {v * 100:.4f}%")
        elif "one_in" in k:
            parts.append(f"{k} {v:,.1f}")
        elif k.startswith("fg_reach"):
            parts.append(f"{k} {v * 100:.2f}%")
        else:
            parts.append(f"{k} {v:.3f}")
    return "\n      ".join(", ".join(parts[i:i + 5]) for i in range(0, len(parts), 5))


def apply(pub=None, write=True, modes=None):
    """`modes`: only these (run.py passes the modes it simulated), so a buy-only rerun never rewrites base / ante."""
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
