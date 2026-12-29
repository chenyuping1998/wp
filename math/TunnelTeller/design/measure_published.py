"""Figures of the PUBLISHED (optimized) math, read from library/publish_files.

    /Applications/anaconda3/envs/math-sdk/bin/python games/TunnelTeller/design/measure_published.py [publish_dir]

Per mode, weighted by the lookup table: RTP, non-zero hit rate (1 in X), mean /
median / P(>=100x, >=1,000x, >=5,000x) in base bets, max-win rows (payout ==
wincap) and their odds, how often a BONUS is played (and how often it pays 0),
the spark share, the most likely result. Books are streamed, one line at a time.
"""
import csv
import io
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
GAME = os.path.abspath(os.path.join(HERE, ".."))
CAP = 1500000


def books(path):
    import zstandard
    with open(path, "rb") as handle:
        reader = io.TextIOWrapper(zstandard.ZstdDecompressor().stream_reader(handle), encoding="utf-8")
        for line in reader:
            if line.strip():
                yield json.loads(line)


def main():
    pub = sys.argv[1] if len(sys.argv) > 1 else os.path.join(GAME, "library", "publish_files")
    index = json.load(open(os.path.join(pub, "index.json"), encoding="utf-8"))
    for mode in index["modes"]:
        name, cost = mode["name"], float(mode["cost"])
        lut = {}
        with open(os.path.join(pub, mode["weights"]), encoding="utf-8") as handle:
            for row in csv.reader(handle):
                if row:
                    lut[int(row[0])] = (int(row[1]), int(row[2]))
        total = sum(w for w, _ in lut.values())
        info = {}
        for book in books(os.path.join(pub, mode["events"])):
            types = [e["type"] for e in book["events"]]
            bonus = "freeSpinTrigger" in types
            bonus_win = next((e["amount"] for e in book["events"] if e["type"] == "freeSpinEnd"), None)
            info[book["id"]] = (bonus, bonus_win, "cloverKey" in types, "bonusCollector" in types,
                                any(e["type"] == "bonusVault" and e["action"] == "open" for e in book["events"]),
                                types.count("reveal") - 1,            # BONUS rounds
                                book["criteria"])
        assert set(info) == set(lut), f"{name}: book ids and LUT ids differ"
        ev = sum(w * p for w, p in lut.values()) / total / 100
        hit = sum(w for w, p in lut.values() if p > 0) / total
        pw = sorted(((p, w) for w, p in lut.values()))
        acc, median = 0, 0
        for p, w in pw:
            acc += w
            if acc >= total / 2:
                median = p / 100
                break
        share = lambda cond: sum(w for i, (w, p) in lut.items() if cond(i, p)) / total  # noqa: E731
        caps = [(i, w) for i, (w, p) in lut.items() if p == CAP]
        cap_p = sum(w for _, w in caps) / total
        bon = share(lambda i, p: info[i][0])
        zero_bon = share(lambda i, p: info[i][0] and info[i][1] == 0)
        spark = share(lambda i, p: info[i][2] and info[i][0])
        mlr = max(lut.values(), key=lambda t: t[0])
        print(f"{name:11s} cost {cost:6.1f}  RTP {ev / cost:8.4%}  non-zero hit 1 in {1 / hit:7.3f}  mean {ev:8.2f}x  "
              f"median {median:7.2f}x")
        print(f"{'':11s} P(>=100x) {share(lambda i, p: p >= 10000):.3e}  P(>=1,000x) {share(lambda i, p: p >= 100000):.3e}  "
              f"P(>=5,000x) {share(lambda i, p: p >= 500000):.3e}  P(win < cost) {share(lambda i, p: p < cost * 100):.4f}")
        print(f"{'':11s} max-win rows (payout == 15,000x): {len(caps)} books, P = {cap_p:.3e} "
              f"(1 in {1 / cap_p:,.0f})" if cap_p else f"{'':11s} max-win rows: NONE")
        print(f"{'':11s} BONUS played 1 in {1 / bon:,.1f}" if bon else f"{'':11s} BONUS played: never", end="")
        if bon:
            print(f"; pays 0: {zero_bon:.2e}; spark share of BONUS {spark / bon:.1%}", end="")
        print(f"; most likely result {mlr[1] / 100}x at weight share {mlr[0] / total:.4f}; books {len(lut)}")
        # the optimizer's effect on the signature beats: published weights vs the same books at
        # weight 1, forced max-win books left out of both (they always carry a teller)
        ids = [i for i in lut if info[i][0] and info[i][6] != "wincap"]
        if ids:
            def pair(cond):
                w = sum(lut[i][0] for i in ids if cond(i)) / sum(lut[i][0] for i in ids)
                u = sum(1 for i in ids if cond(i)) / len(ids)
                return f"{w:.4f} (books {u:.4f})"
            rounds_w = sum(lut[i][0] * info[i][5] for i in ids) / sum(lut[i][0] for i in ids)
            print(f"{'':11s} per BONUS excl. wincap books, published (books at weight 1): teller lands {pair(lambda i: info[i][3])}  "
                  f"vault opens {pair(lambda i: info[i][4])}  BONUS >=1,000x {pair(lambda i: info[i][1] >= 100000)}  "
                  f"rounds {rounds_w:.1f} (books {sum(info[i][5] for i in ids) / len(ids):.1f})")


if __name__ == "__main__":
    main()
