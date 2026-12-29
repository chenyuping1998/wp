"""Give every BONUS fence, and buy_coin's coin spins, the game's own (raw) shape; leave every other
fence (wincap, base dead spins and base wins) as the optimizer made it.

    /Applications/anaconda3/envs/math-sdk/bin/python games/TunnelTeller/design/reweight_bonus.py SOURCE_DIR [OUT_DIR] [--base-fence]

Stone 2026-11-27: keep the BONUS top beats (TELLER landing, BONUS >= 1,000x) at the rates the
game's own rules produce, the mean unchanged. The Rust optimizer cannot do that: its fence
weights are a function of the win amount only, and it keeps the solution with the best chance
of a short session ending at break-even, which thins every long tail (design/logs/
score_shape_levers_1127.log: 0 of 40 candidates within the targets, levers included).

SOURCE_DIR holds the optimizer's own tables (library/optimizer_tables_<tag>/), never an
already reweighted table. OUT_DIR defaults to library/publish_files. Per mode:

  fences    mirror the optimizer's: a 15,000x payout belongs to the wincap fence whatever its
            criteria (kept as is); every other book that played a BONUS is the BONUS fence;
            in buy_coin every other book (its coin spins) is reshaped the same way; the rest
            (base dead spins and base wins) is kept as is.
  BONUS     its total weight W and its return R are kept exactly. Books paying >= 1,000x get
            W / n each (n = BONUS books), i.e. their raw share. Books under 1,000x share the
            rest with a linear tilt w = (W / n) * (1 + beta * (x - mean)), beta solved so the
            fence returns R. So the >= 1,000x rate is the books' own, the TELLER rate moves only
            by the tilt, and the fence mean stays the optimizer's (the mode's RTP does not move).
  integers  weights are rounded; the mode RTP is printed to 6 decimals before and after.

The size of beta is the price check: it is the gap between the books' own BONUS mean and the
fence mean the price implies.
"""
import csv
import io
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
GAME = os.path.abspath(os.path.join(HERE, ".."))
LIB = os.path.join(GAME, "library")
CAP = 1500000
TOP = 100000          # 1,000x in x100 units
# Coordinator 2026-11-27 (Stone's principle extended): buy_coin's coin spins (its books that
# play no BONUS) keep their raw shape too.
COIN_SPIN_MODES = ("buy_coin",)


def books(path):
    import zstandard
    with open(path, "rb") as handle:
        for line in io.TextIOWrapper(zstandard.ZstdDecompressor().stream_reader(handle), encoding="utf-8"):
            if line.strip():
                yield json.loads(line)


def reshape(fence):
    """Raw shape for one fence [(id, weight, payout)], keeping its total weight W and return R:
    books >= 1,000x get W / n each, the rest W / n * (1 + beta * (x - mean)) with beta solving R."""
    W = sum(w for _, w, _ in fence)
    R = sum(w * p for _, w, p in fence)
    n = len(fence)
    top = [(i, p) for i, _, p in fence if p >= TOP]
    low = [(i, p) for i, _, p in fence if p < TOP]
    k = W / n
    R_low = R - k * sum(p for _, p in top)
    mean_low = sum(p for _, p in low) / len(low)
    var_low = sum((p - mean_low) ** 2 for _, p in low)
    beta = (R_low / k - sum(p for _, p in low)) / var_low
    new = {i: k for i, _ in top}
    for i, p in low:
        new[i] = k * (1 + beta * (p - mean_low))
    lo = min(new.values())
    assert lo > 0, f"tilt makes a weight negative ({lo})"
    info = {"n": n, "W": W, "R": R, "top": len(top), "beta": beta, "lo": lo / k,
            "mean": R / W / 100, "books_mean": sum(p for _, _, p in fence) / n / 100}
    return new, info


def reweight(src, out=None, base_fence=False):
    """base_fence (default off; `--base-fence`): also give base's paying non-BONUS spins (payout
    > 0, no BONUS, not 15,000x: the basegame fence) their raw shape, weight and return kept, so the
    base hit rate and RTP do not move. Candidate for Stone's 2026-12-02 "a prize ore every 12
    spins": the optimizer thins the 2-30x prize-ore spins (design/logs/prize_ore_*_1202.log)."""
    out = out or os.path.join(LIB, "publish_files")
    index = json.load(open(os.path.join(LIB, "publish_files", "index.json"), encoding="utf-8"))
    for m in index["modes"]:
        mode, cost = m["name"], float(m["cost"])
        rows = [tuple(int(x) for x in r) for r in csv.reader(open(os.path.join(src, f"lookUpTable_{mode}_0.csv"))) if r]
        bonus, coin = set(), set()
        for b in books(os.path.join(LIB, "publish_files", f"books_{mode}.jsonl.zst")):
            if b["payoutMultiplier"] == CAP:
                continue
            if any(e["type"] == "freeSpinTrigger" for e in b["events"]):
                bonus.add(b["id"])
            elif mode in COIN_SPIN_MODES:
                coin.add(b["id"])
            elif base_fence and mode == "base" and b["payoutMultiplier"] > 0:
                coin.add(b["id"])          # base paying spins (dead spins stay as the optimizer made them)
        total = sum(w for _, w, _ in rows)
        rtp_before = sum(w * p for _, w, p in rows) / total / 100 / cost
        new = {}
        hit_before = sum(w for _, w, p in rows if p > 0) / total
        for label, members in (("BONUS fence", bonus), ("coin-spin fence" if mode in COIN_SPIN_MODES else "base paying fence", coin)):
            if not members:
                continue
            fence = [(i, w, p) for i, w, p in rows if i in members]
            weights, info = reshape(fence)
            new.update(weights)
            print(f"{mode:11s} {label} {info['n']} books: weight share {info['W'] / total:.6f}, mean {info['mean']:.3f}x "
                  f"(books' own {info['books_mean']:.3f}x, tilt beta {info['beta'] * 100:+.3e} per x); "
                  f">=1,000x books {info['top']}; min weight ratio {info['lo']:.3f}")
        out_rows = [(i, (max(1, int(round(new[i]))) if i in new else w), p) for i, w, p in rows]
        total_after = sum(w for _, w, _ in out_rows)
        rtp_after = sum(w * p for _, w, p in out_rows) / total_after / 100 / cost
        for members in (bonus, coin):
            if members:
                W = sum(w for i, w, _ in rows if i in members)
                R = sum(w * p for i, w, p in rows if i in members)
                W2 = sum(w for i, w, _ in out_rows if i in members)
                R2 = sum(w * p for i, w, p in out_rows if i in members)
                assert abs(W2 - W) / W < 1e-6 and abs(R2 - R) / R < 1e-6, f"{mode}: fence weight or return moved"
        assert abs(rtp_after - rtp_before) < 2e-6, f"{mode}: RTP moved"
        hit_after = sum(w for _, w, p in out_rows if p > 0) / total_after
        assert abs(hit_after - hit_before) < 1e-6, f"{mode}: hit rate moved"
        print(f"{mode:11s} RTP {rtp_before:.6%} -> {rtp_after:.6%}  hit 1 in {1 / hit_before:.4f} -> {1 / hit_after:.4f}")
        with open(os.path.join(out, f"lookUpTable_{mode}_0.csv"), "w", newline="", encoding="utf-8") as handle:
            writer = csv.writer(handle, lineterminator="\n")
            for row in out_rows:
                writer.writerow(row)
    print(f"wrote {out}")


def main():
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    reweight(args[0], args[1] if len(args) > 1 else None, base_fence="--base-fence" in sys.argv)


if __name__ == "__main__":
    main()
