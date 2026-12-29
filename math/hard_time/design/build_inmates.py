"""Lookup tables and final books for the digger and the bruiser.

    python design/build_inmates.py [mode ...]      (after run_inmates.py has made library/inmates_raw)

The simulated hands are the natural game cut into cells (game_config._inmate_mode).
This gives every hand its probability, directly, with no optimiser: the closest
distribution to the natural one (minimum relative entropy) that meets

    lights       how often one lands, how many, on which reel, carrying what (INMATES)
    hit rate     of lit hands, of dark hands, and of the 25x+ lights on their own (with what those pay)
    pay curve    lit hands: return per octave falls smoothly from 1x to INMATE_BASE_MAX.
                 Two numbers of that curve are solved, for the mode's return and its
                 standard deviation. (The Rust optimiser left the boss a hole between
                 1x and 50x; asking it for a mean and a deviation alone does the same.)

The feature hands are the boss's published books with the boss's published
integer weights, and the table has the boss's total weight, so every feature
probability is equal to his exactly, not approximately.
"""

import csv
import hashlib
import io
import json
import os
import pickle
import sys
from math import log

import numpy as np
import zstandard as zstd

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [os.path.join(HERE, ".."), os.path.join(HERE, "..", "..", "..")]
from game_config import INMATE_BASE_MAX, INMATE_HOT, INMATE_REELS, INMATES, GameConfig  # noqa: E402

LIB = os.path.join(HERE, "..", "library")
RTP = GameConfig().rtp
HOT_HIT = 0.5  # share of the 25x+ lights that pay, each multiplier on its own
HOT_PAY = 0.8  # and what they pay on average when they do, as a share of the multiplier


def lines(path):
    with open(path, "rb") as handle:
        yield from io.TextIOWrapper(zstd.ZstdDecompressor().stream_reader(handle), encoding="utf-8")


def table(path):
    with open(path, encoding="utf-8") as handle:
        return {int(r[0]): (int(r[1]), int(r[2])) for r in csv.reader(handle)}


def is_feature(book):
    return any(e["type"] == "bonusTier" for e in book["events"])


def closest(q, features, target):
    """min KL(p || q) with features @ p = target: Newton on the dual."""
    scale = np.abs(features).max(1)
    a, t, lam = features / scale[:, None], target / scale, np.zeros(len(target))
    dual = lambda l: (q * np.exp(np.minimum(l @ a, 700))).sum() - l @ t  # noqa: E731
    value = dual(lam)
    for _ in range(500):
        p = q * np.exp(np.minimum(lam @ a, 700))
        grad = a @ p - t
        if np.abs(grad).max() < 1e-13:
            break
        step = np.linalg.lstsq((a * p) @ a.T, -grad, rcond=1e-14)[0]
        size = 1.0
        while size > 1e-9 and not dual(lam + size * step) <= value + 1e-4 * size * (grad @ step):
            size /= 2
        lam = lam + size * step
        value = dual(lam)
    assert np.abs(features @ p - target).max() < 1e-8 * scale.max(), ("no such distribution", features @ p - target)
    return p


def pay_curve(mean, square, above):
    """Buckets (doubling) of the lit hands that pay 1x or more: total return `mean`, E[x^2] `square`, probability `above`."""
    grid = np.exp(np.linspace(0, log(INMATE_BASE_MAX), 4000))
    dx, x = np.diff(np.log(grid)), np.sqrt(grid[1:] * grid[:-1])

    def density(a, x0):
        r = x**-a * x / (x + x0) * dx
        return r * mean / r.sum()

    def slope(x0):
        lo, hi = -1.5, 2.5
        for _ in range(60):
            a = (lo + hi) / 2
            lo, hi = (a, hi) if (density(a, x0) * x).sum() > square else (lo, a)
        return a

    lo, hi = log(1e-3), log(1e4)
    for _ in range(60):
        z = (lo + hi) / 2
        lo, hi = (z, hi) if (density(slope(np.exp(z)), np.exp(z)) / x).sum() > above else (lo, z)
    r = density(slope(np.exp(z)), np.exp(z))
    assert abs((r * x).sum() / square - 1) < 1e-3 and abs((r / x).sum() / above - 1) < 1e-3, "pay curve out of reach"
    edges = [2.0**i for i in range(20) if 2.0**i < INMATE_BASE_MAX * 0.75] + [INMATE_BASE_MAX]
    which = np.digitize(x, edges) - 1
    return edges, [(r / x)[which == i].sum() for i in range(len(edges) - 1)], slope(np.exp(z)), float(np.exp(z))


def natural(n, top, x, crit, spec):
    """How likely each lit hand is in the natural game (sums to 1).

    Every criteria dealt from the natural game limited to one set of hands, so a
    hand in several sets is over-supplied. Per number of lights: likelihood =
    1 / sum over its sets of (books dealt from the set / natural size of the set),
    the sizes being what those likelihoods add up to - iterated until they agree.
    """
    out = np.zeros(len(x))
    for k, share in spec["lights"].items():
        i = np.flatnonzero(n == k)
        sets = {f"lit_{k}": np.ones(len(i), bool), "lit_hot": top[i] >= INMATE_HOT, "lit_big": x[i] >= 500, "lit_top": x[i] >= 2500}
        dealt = {c: int((crit[i] == c).sum()) for c in sets}
        sets = {c: m for c, m in sets.items() if dealt[c]}
        assert all(m[crit[i] == c].all() for c, m in sets.items()) and sum(dealt.values()) == len(i)
        size = {c: 1.0 for c in sets}
        for _ in range(400):
            q = 1 / sum(m * (dealt[c] / size[c]) for c, m in sets.items())
            q /= q.sum()
            size = {c: q[m].sum() for c, m in sets.items()}
        out[i] = share * q
    return out / out.sum()


def solve(mode, feat, hands):
    """Probabilities of the simulated hands. `feat` = (p, x) of the feature hands, `hands` = arrays read from the raw books."""
    spec, (fp, fx) = INMATES[mode], feat
    x, n, mults, reels, dark = hands["x"], hands["n"], hands["mults"], hands["reels"], hands["n"] == 0
    boss = hands["boss_dark"]  # (probability, return) of the boss's own hands without a light
    p, rate = np.zeros(len(x)), spec["lit"]
    rest = 1 - fp.sum() - rate

    # Hands without a light: same total return as the boss's.
    win, dead = np.flatnonzero(dark & (x > 0)), np.flatnonzero(dark & (x == 0))
    p_win = rest * spec["dark_hit"]
    p[win] = p_win * closest(np.full(len(win), 1 / len(win)), np.array([np.ones(len(win)), x[win]]), np.array([1, boss[1] / p_win]))
    p[dead] = (rest - p_win) / len(dead)

    # Hands with a light.
    i = np.flatnonzero(~dark)
    lx, ln, lm, lr = x[i], n[i], mults[i], reels[i]
    q = natural(ln, hands["top"][i], lx, hands["crit"][i], spec)
    ladder, per_hand = spec["ladder"], sum(k * v for k, v in spec["lights"].items())
    small = (lx > 0) & (lx < 1)
    mean = (RTP - fp @ fx - p @ x) / rate
    square = (spec["sd"] ** 2 + RTP**2 - fp @ fx**2 - p @ x**2) / rate
    p_small = spec["hit"] * spec["small"]
    m_small, s_small = (q * lx)[small].sum() / q[small].sum(), (q * lx**2)[small].sum() / q[small].sum()
    edges, probs, slope, knee = pay_curve(mean - p_small * m_small, square - p_small * s_small, spec["hit"] - p_small)
    rows = [(np.ones(len(i)), 1.0)]
    rows += [(ln == k, v) for k, v in spec["lights"].items() if k > 1]
    rows += [((lm == k).sum(1), per_hand * v / sum(ladder.values())) for k, v in ladder.items() if k > 1]
    rows += [((lr == r).sum(1), per_hand * v / sum(INMATE_REELS.values())) for r, v in INMATE_REELS.items() if r > 0]
    rows += [(small, p_small)] + [((lx >= a) & (lx < b), v) for a, b, v in zip(edges, edges[1:], probs)]
    rows += [(lx, mean), (lx**2, square)]
    top = hands["top"][i]
    solo = {k: (top == k) & (ln == 1) for k in ladder if k >= INMATE_HOT}
    rows += [(s & (lx > 0), HOT_HIT * spec["lights"][1] * ladder[k] / sum(ladder.values())) for k, s in solo.items()]
    rows += [(s * lx, HOT_PAY * k * HOT_HIT * spec["lights"][1] * ladder[k] / sum(ladder.values())) for k, s in solo.items()]
    # a light on its own carries the ladder too; without this the multi-light hands could soak up the small ones
    rows += [(s, spec["lights"][1] * ladder[k] / sum(ladder.values())) for k, s in solo.items()]
    lit = closest(q, np.array([r[0] for r in rows], float), np.array([r[1] for r in rows], float))
    p[i] = rate * lit
    info = {"slope": slope, "knee": knee, "kl": float((lit * np.log(lit / q)).sum()),
            "effectiveLitBooks": float(1 / (lit**2).sum())}
    return p, info


def build(mode, mini=False):
    raw = f"{LIB}/inmates_raw/books_{mode}.jsonl.zst"
    # The boss: feature hands (kept) and the return of his hands without a light.
    boss = table(f"{LIB}/publish_files/lookUpTable_base_0.csv")
    total = sum(w for w, _ in boss.values())
    keep, dark_p, dark_r = [], 0.0, 0.0
    for line in lines(f"{LIB}/publish_files/books_base.jsonl.zst"):
        book = json.loads(line)
        w, pay = boss[book["id"]]
        assert pay == book["payoutMultiplier"]
        if is_feature(book):
            keep.append(book["id"])
        elif not any(e["type"] == "searchlight" for e in book["events"]):
            dark_p, dark_r = dark_p + w / total, dark_r + w / total * pay / 100
    fw = np.array([boss[k][0] for k in keep], np.int64)
    feat = (fw / total, np.array([boss[k][1] for k in keep]) / 100)

    pays, n, tops, mults, reels, crit = [], [], [], [], [], []
    for line in lines(raw):
        book = json.loads(line)
        assert book["id"] == len(pays) and not is_feature(book)
        lights = [l for e in book["events"] if e["type"] == "searchlight" for l in e["lights"]]
        pays.append(book["payoutMultiplier"])
        crit.append(book["criteria"])
        n.append(len(lights))
        tops.append(max((l["mult"] for l in lights), default=0))
        mults.append([l["mult"] for l in lights] + [0] * (3 - len(lights)))
        reels.append([l["reel"] for l in lights] + [-1] * (3 - len(lights)))
    pays = np.array(pays)
    hands = {"x": pays / 100, "n": np.array(n), "top": np.array(tops), "mults": np.array(mults), "reels": np.array(reels), "crit": np.array(crit),
             "boss_dark": (dark_p, dark_r)}
    p, info = solve(mode, feat, hands)

    # Integer weights: the features' are the boss's own, the total is the boss's own.
    own = total - int(fw.sum())
    w = np.maximum(np.rint(p / p.sum() * own), 1).astype(np.int64)
    dead = np.flatnonzero((hands["n"] == 0) & (pays == 0))
    w[dead[0]] += own - int(w.sum())
    assert w.min() > 0 and int(w.sum()) + int(fw.sum()) == total
    weights, payouts = np.r_[w, fw], np.r_[pays, [boss[k][1] for k in keep]]
    rtp = float((weights / total) @ (payouts / 100))
    assert abs(rtp - RTP) < 1e-7, rtp

    # Books: the simulated hands, then the feature hands renumbered behind them.
    out, renumber = f"{LIB}/publish_files/books_{mode}.jsonl.zst", {k: len(pays) + i for i, k in enumerate(keep)}
    with open(out, "wb") as handle, zstd.ZstdCompressor(level=10).stream_writer(handle) as writer:
        for line in lines(raw):
            writer.write((line.rstrip("\n") + "\n").encode())
        for line in lines(f"{LIB}/publish_files/books_base.jsonl.zst"):
            book = json.loads(line)
            if book["id"] in renumber:
                book["id"] = renumber[book["id"]]
                writer.write((json.dumps(book) + "\n").encode())
    for path, column in ((f"{LIB}/publish_files/lookUpTable_{mode}_0.csv", weights), (f"{LIB}/lookup_tables/lookUpTable_{mode}.csv", np.ones(len(weights), int))):
        with open(path, "w", encoding="utf-8") as handle:
            handle.writelines(f"{i},{a},{b}\n" for i, (a, b) in enumerate(zip(column.tolist(), payouts.tolist())))
    with open(out, "rb") as handle:
        file_hash = hashlib.file_digest(handle, "sha256").hexdigest()
    with open(f"{LIB}/configs/books_{mode}.verification.json", "w", encoding="utf-8") as handle:
        json.dump({"payout_hash": hashlib.md5(pickle.dumps([int(v) for v in payouts])).hexdigest(), "file_hash": file_hash,
                   "num_entries": len(payouts)}, handle, indent=2)
    marker = f"{LIB}/publish_files/MINI_{mode}.txt"
    if mini:
        with open(marker, "w", encoding="utf-8") as handle:
            handle.write("run_inmates.py --mini: small counts, not for release\n")
    elif os.path.exists(marker):
        os.remove(marker)
    print(f"{mode}: {len(pays)} hands + {len(keep)} feature books, RTP {rtp:.8f}", {k: round(v, 4) for k, v in info.items()})


if __name__ == "__main__":
    for name in sys.argv[1:] or INMATES:
        build(name)
