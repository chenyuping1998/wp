"""How often a base board shows a PRIZE ore (a coin flipping into a multiplier), in the
PUBLISHED math: books weighted by their lookup table, next to the books' own (weight 1) rate.

    /Applications/anaconda3/envs/math-sdk/bin/python games/TunnelTeller/design/measure_prize_ore.py [publish_dir] [modes]

Per mode (default base,buy_coin): share of rounds whose coinReveal holds at least one
"multiplier" coin ("one prize ore every N spins"), prize coins per round, their mean
multiplier, WILD flips per round, and the base board's return split into lines and coin
prize (the first winInfo of the base board; BONUS settlement excluded), all in base bets.
Books are streamed one line at a time.
"""
import csv
import io
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
GAME = os.path.abspath(os.path.join(HERE, ".."))


def books(path):
    import zstandard
    with open(path, "rb") as handle:
        for line in io.TextIOWrapper(zstandard.ZstdDecompressor().stream_reader(handle), encoding="utf-8"):
            if line.strip():
                yield json.loads(line)


def measure(pub, mode):
    weights = {}
    for row in csv.reader(open(os.path.join(pub, f"lookUpTable_{mode}_0.csv"))):
        if row:
            weights[int(row[0])] = int(row[1])
    acc = {k: [0.0, 0.0] for k in ("rounds", "any", "prize", "mult", "wild", "lines", "coin", "bonus")}
    for b in books(os.path.join(pub, f"books_{mode}.jsonl.zst")):
        w = weights[b["id"]]
        prize = wild = mult = lines = coin = 0
        bonus = 0
        for e in b["events"]:
            if e["type"] == "coinReveal":
                for c in e["coins"]:
                    if c["type"] == "multiplier":
                        prize += 1
                        mult += c["multiplier"]
                    else:
                        wild += 1
            elif e["type"] == "freeSpinTrigger":
                bonus = 1
        for e in b["events"]:
            if e["type"] == "winInfo" and e["wins"] and "bonusCell" not in e["wins"][0]["meta"]:
                for x in e["wins"]:
                    if x["symbol"] == "C":
                        coin += x["win"]
                    else:
                        lines += x["win"]
                break
        for key, val in (("rounds", 1), ("any", prize > 0), ("prize", prize), ("mult", mult), ("wild", wild),
                         ("lines", lines / 100), ("coin", coin / 100), ("bonus", bonus)):
            acc[key][0] += w * val
            acc[key][1] += val
    out = {}
    for i, label in ((0, "published"), (1, "books")):
        n = acc["rounds"][i]
        out[label] = {
            "any": acc["any"][i] / n, "prize": acc["prize"][i] / n, "mean_mult": acc["mult"][i] / max(acc["prize"][i], 1e-12),
            "wild": acc["wild"][i] / n, "lines": acc["lines"][i] / n, "coin": acc["coin"][i] / n, "bonus": acc["bonus"][i] / n,
        }
    return out


def main():
    pub = sys.argv[1] if len(sys.argv) > 1 else os.path.join(GAME, "library", "publish_files")
    modes = sys.argv[2].split(",") if len(sys.argv) > 2 else ["base", "buy_coin"]
    print(f"# {pub}")
    for mode in modes:
        res = measure(pub, mode)
        for label in ("published", "books"):
            r = res[label]
            print(f"{mode:9s} {label:9s} prize ore on {r['any']:.4%} of rounds (1 in {1 / max(r['any'], 1e-12):.2f})  "
                  f"prize coins/round {r['prize']:.4f}  mean multiplier {r['mean_mult']:.3f}  WILD flips/round {r['wild']:.4f}  "
                  f"base board lines {r['lines']:.4f}x  coin prize {r['coin']:.4f}x  BONUS rounds 1 in {1 / max(r['bonus'], 1e-12):.1f}")


if __name__ == "__main__":
    main()
