"""Synthetic lookup table for a paid-spin mode, from natural samples, checked by stakecli (Tan Lines, 12-16).

    python3 games/tan_lines/design/table_estimate.py --out <dir> --fg <fg payouts> --bg <base-only win payouts>
        [--cost 1] [--rtp 0.9602] [--fg-share 0.60] [--fg-cycle 150] [--bg-hr 2.5] [--wincap 0.003] [--cap 25000]
    STAKE_NO_UPDATE_CHECK=1 stakecli compliance <dir>

Builds the table the full run should end at, before any full run: the free-game fence (rate 1/cycle, mean
fg_share x cost x cycle) and the base-only win fence (rate 1/bg_hr) each get the natural sample back with the two
flat factors natural_features.py applies after the optimizer, the wincap slice is one 25,000x row, the rest is dead
spins. Samples (x the 1x bet): fg_tail_experiment.py --dump (criteria freegame for the FG, basegame for base-only
wins; the latter only holds winning spins because game_override.check_repeat rejects zero wins).
"""
import argparse
import json
import math
import os


def two_factor(xs, mean):
    lo = [x for x in xs if x < mean]
    hi = [x for x in xs if x >= mean]
    L, H, SL, SH = len(lo), len(hi), sum(lo), sum(hi)
    det = L * SH - H * SL
    a = (SH - mean * H) / det
    b = (mean * L - SL) / det
    if a < 0 or b < 0:
        raise SystemExit(f"fence mean {mean} is outside what two flat factors can reach")
    return [a if x < mean else b for x in xs]   # per-book weight; sum = 1


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", required=True)
    ap.add_argument("--fg", required=True)
    ap.add_argument("--bg", required=True)
    ap.add_argument("--mode", default="base")
    ap.add_argument("--cost", type=float, default=1.0)
    ap.add_argument("--rtp", type=float, default=0.9602)
    ap.add_argument("--fg-share", type=float, default=0.60)
    ap.add_argument("--fg-cycle", type=float, default=150)
    ap.add_argument("--bg-hr", type=float, default=2.5)
    ap.add_argument("--wincap", type=float, default=0.003)
    ap.add_argument("--cap", type=float, default=25000)
    a = ap.parse_args()
    fg = [min(float(v), a.cap - 1) for v in open(a.fg) if v.strip()]
    bg = [float(v) for v in open(a.bg) if v.strip()]
    p_cap = a.wincap * a.cost / a.cap
    p_fg = 1 / a.fg_cycle
    p_bg = 1 / a.bg_hr
    fg_mean = a.fg_share * a.cost / p_fg
    bg_mean = (a.rtp - a.fg_share - a.wincap) * a.cost / p_bg
    rows = [(0.0, 1 - p_cap - p_fg - p_bg), (a.cap, p_cap)]
    rows += [(x, p_fg * w) for x, w in zip(fg, two_factor(fg, fg_mean))]
    rows += [(x, p_bg * w) for x, w in zip(bg, two_factor(bg, bg_mean))]
    scale = 1e13
    os.makedirs(a.out, exist_ok=True)
    with open(os.path.join(a.out, f"lookUpTable_{a.mode}_0.csv"), "w") as fh:
        for i, (x, p) in enumerate(rows):
            fh.write(f"{i},{max(1, round(p * scale))},{round(x * 100)}\n")
    json.dump({"modes": [{"name": a.mode, "cost": a.cost, "events": f"books_{a.mode}.jsonl.zst",
                          "weights": f"lookUpTable_{a.mode}_0.csv"}]}, open(os.path.join(a.out, "index.json"), "w"))
    mu = sum(x * p for x, p in rows)
    sd = math.sqrt(sum(p * (x - mu) ** 2 for x, p in rows))
    print(f"{a.mode} cost {a.cost:g}: rtp {mu / a.cost:.4f}  sd {sd:.1f}x ({sd / a.cost:.1f} per cost)  FG 1 in {a.fg_cycle:g} "
          f"mean {fg_mean:.0f}x  base-only wins 1 in {a.bg_hr:g} mean {bg_mean:.2f}x  cap 1 in {1 / p_cap:,.0f}")


if __name__ == "__main__":
    main()
