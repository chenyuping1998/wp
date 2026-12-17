"""Playtest data from the published Tanuki Tally maths.

    python design/build_playtest_stub_data.py [bundle] [out.js]
    (defaults: math-sdk/games/TanukiTally*/library/publish_files
               -> D:/stake-tmp/tanukitally-playtest/stub-data.js)

Writes two things from the REAL published books (nothing synthesised):

  1. stub-data.js for the offline play shell (design/playtest_stub.js):
         window.__STUB_DATA__      = {MODE: {cost, pool: [id...], books: {id: book}}}
         window.__STUB_CATALOGUE__ = {MODE: {name: id}}
     `pool` is drawn WITH the lookup table's weights, so spinning the shell feels
     like the real game; `books` holds the pool plus the catalogue.

  2. src/dev/devBooks.json for the dev server's fake RGS (src/dev/mockRgs.ts,
     ?mock=1&book=<name>): {name: book} for every catalogue entry, so a rare
     outcome can be summoned by name instead of ground for.

Catalogue (first match in book-id order unless noted):
    deadSpin        base, pays nothing, no ore, no dynamite
    lineWin         base, line wins only (no ore prize), no BONUS
    orePrize        base, an ore prize and a line win, no BONUS
    sackLines       base, a sack WILD x3 or more on a winning line
    twoDynamite     base, the reels teased after two dynamite, no BONUS
    spark           base, two dynamite topped up by the spark (cloverKey) -> BONUS
    scatter3        base, a natural three-dynamite BONUS (no spark)
    baseBigWin      base, >= 25x with no BONUS (big win from the base game)
    keyFlip         base, an ore flips into a KEY with a sack on the board (Tanuki Tally)
    collector       base, the teller lands in the BONUS
    tellerWalk      base, the teller walks to the far end and turns back (Tanuki Tally)
    vault           base, a vault opens in the BONUS
    wincap          base, the 15,000x cap
    assaySpin       buy_coin, a spin (no BONUS) nearest the mode's median payout, with a line win too
    vaultBonus      bonus, the book nearest its mode's mean round count
    grandVault      bonus_plus, a BONUS where the teller lands
    longBonus       bonus_plus, the most BONUS rounds of any book
    maxWin          per mode, the highest payout (in the stub catalogue only)

Deterministic: same bundle in, same files out.
"""

import csv
import io
import json
import os
import random
import statistics
import sys

import zstandard as zstd

HERE = os.path.dirname(os.path.abspath(__file__))
APP = os.path.abspath(os.path.join(HERE, ".."))
ROOT = os.path.abspath(os.path.join(APP, "..", "..", ".."))
GAMES = os.path.join(ROOT, "math-sdk", "games")
# the math folder carries a readable suffix after the id (wp/tools/math_game_dir.mjs rule)
MATH = next(os.path.join(GAMES, d) for d in sorted(os.listdir(GAMES)) if d.startswith("TanukiTally"))
BUNDLE = sys.argv[1] if len(sys.argv) > 1 else os.path.join(MATH, "library", "publish_files")
OUT = sys.argv[2] if len(sys.argv) > 2 else os.path.join("D:/stake-tmp", "tanukitally-playtest", "stub-data.js")
DEV_BOOKS = os.path.join(APP, "src", "dev", "devBooks.json")

POOL_SIZE = {"base": 2500, "buy_coin": 300, "bonus": 200, "bonus_plus": 200}
SEED = 20261127


def stream(path):
    with open(path, "rb") as handle, zstd.ZstdDecompressor().stream_reader(handle) as reader:
        for line in io.TextIOWrapper(reader, encoding="utf-8"):
            if line.strip():
                yield json.loads(line)


def read_weights(path):
    ids, weights = [], []
    with open(path, newline="", encoding="utf-8") as handle:
        for row in csv.reader(handle):
            if row:
                ids.append(int(row[0]))
                weights.append(float(row[1]))
    return ids, weights


def facts(book):
    ev = book["events"]
    types = [e["type"] for e in ev]
    base_wins = []
    for e in ev:
        if e["type"] == "freeSpinTrigger":
            break
        if e["type"] == "winInfo":
            base_wins = e["wins"]
    lines = [w for w in base_wins if "lineIndex" in w.get("meta", {})]
    ore = [w for w in base_wins if w.get("meta", {}).get("coinPrize")]
    pots = [e for e in ev if e["type"] == "potMultiplier"]
    base_reveal = next(e for e in ev if e["type"] == "reveal")
    return {
        "payout": book["payoutMultiplier"],
        "bonus": "freeSpinTrigger" in types,
        "rounds": sum(1 for e in ev if e["type"] == "reveal" and e["gameType"] == "freegame"),
        "spark": "cloverKey" in types,
        "lines": lines,
        "ore": ore,
        "coins": "coinReveal" in types,
        "dynamite": sum(1 for col in base_reveal["board"] for s in col if s["name"] == "S"),
        "tease": any(a > 0 for a in base_reveal.get("anticipation", [])),
        "sackLine": any(w["meta"].get("multiplier", 1) >= 3 for w in lines) and bool(pots),
        "collector": any(e["type"] == "bonusCollector" and e.get("action") == "land" for e in ev),
        "key": any(e["type"] == "coinReveal" and any(c["type"] == "key" for c in e["coins"]) for e in ev) and bool(pots),
        "turns": turns(ev),
        "vault": any(e["type"] == "bonusVault" and e.get("action") == "open" for e in ev),
        "wincap": "wincap" in types,
    }


def turns(ev):
    """how many times the walking teller turned back at an end"""
    moves = [(e["from"], e["to"]) for e in ev if e["type"] == "bonusCollector" and e.get("action") == "move"]
    return sum(1 for a, b in zip(moves, moves[1:]) if (a[1] - a[0]) != (b[1] - b[0]))


RULES = {
    "base": {
        "deadSpin": lambda f: f["payout"] == 0 and not f["coins"] and f["dynamite"] == 0,
        "lineWin": lambda f: f["lines"] and not f["ore"] and not f["bonus"],
        "orePrize": lambda f: f["ore"] and f["lines"] and not f["bonus"],
        "sackLines": lambda f: f["sackLine"] and not f["bonus"],
        "twoDynamite": lambda f: f["tease"] and not f["bonus"],
        "spark": lambda f: f["spark"] and f["bonus"],
        "scatter3": lambda f: f["bonus"] and not f["spark"] and f["rounds"] <= 20,
        "baseBigWin": lambda f: not f["bonus"] and f["payout"] >= 2500,
        "keyFlip": lambda f: f["key"] and not f["bonus"],
        "collector": lambda f: f["collector"] and not f["wincap"],
        "tellerWalk": lambda f: f["turns"] >= 1 and not f["wincap"],
        "vault": lambda f: f["vault"] and not f["wincap"],
        "wincap": lambda f: f["wincap"],
    },
    "buy_coin": {},
    "bonus": {},
    "bonus_plus": {
        "grandVault": lambda f: f["collector"] and not f["wincap"] and f["rounds"] <= 40,
    },
}


def main():
    index = json.load(open(os.path.join(BUNDLE, "index.json"), encoding="utf-8"))
    rng = random.Random(SEED)
    data, catalogue, dev = {}, {}, {}
    for mode in index["modes"]:
        name = mode["name"]
        ids, weights = read_weights(os.path.join(BUNDLE, mode["weights"]))
        pool = rng.choices(ids, weights=weights, k=POOL_SIZE.get(name, 250))
        wanted = set(pool)
        found, best = {}, (-1, None)
        summary = {}
        kept = {}
        for book in stream(os.path.join(BUNDLE, mode["events"])):
            f = facts(book)
            bid = book["id"]
            summary[bid] = (f["payout"], f["rounds"], bool(f["lines"]))
            for key, rule in RULES.get(name, {}).items():
                if key not in found and rule(f):
                    found[key] = bid
                    kept[bid] = book
            if f["payout"] > best[0]:
                best = (f["payout"], bid)
            if bid in wanted:
                kept[bid] = book
        found["maxWin"] = best[1]
        # mode-wide picks that need the whole file first
        if name == "buy_coin":
            med = statistics.median(p for p, _, _ in summary.values())
            found["assaySpin"] = min((abs(p - med), bid) for bid, (p, r, ln) in summary.items() if ln and r == 0)[1]
        if name == "bonus":
            mean_rounds = statistics.mean(r for _, r, _ in summary.values())
            found["vaultBonus"] = min((abs(r - mean_rounds), bid) for bid, (_, r, _) in summary.items())[1]
        if name == "bonus_plus":
            found["longBonus"] = max((r, -bid) for bid, (_, r, _) in summary.items())[1] * -1
        need = set(found.values()) - set(kept)
        if need:  # second pass for the whole-file picks
            for book in stream(os.path.join(BUNDLE, mode["events"])):
                if book["id"] in need:
                    kept[book["id"]] = book
        key = name.upper()
        data[key] = {"cost": mode["cost"], "pool": pool, "books": {str(b): kept[b] for b in sorted(set(pool) | set(found.values()))}}
        catalogue[key] = found
        for label, bid in found.items():
            if label == "maxWin":
                continue
            dev[label] = {"id": bid, "mode": name, "payoutMultiplier": kept[bid]["payoutMultiplier"], "events": kept[bid]["events"]}
        print(f"  {name:<11} pool={len(pool):<5} catalogue={json.dumps(found)}")

    os.makedirs(os.path.dirname(os.path.abspath(OUT)), exist_ok=True)
    with open(OUT, "w", encoding="utf-8") as handle:
        handle.write("window.__STUB_DATA__=" + json.dumps(data, separators=(",", ":")) + "\n")
        handle.write("window.__STUB_CATALOGUE__=" + json.dumps(catalogue) + "\n")
    print(f"wrote {OUT} ({os.path.getsize(OUT) / 1e6:.1f} MB)")
    with open(DEV_BOOKS, "w", encoding="utf-8") as handle:
        json.dump(dev, handle, separators=(",", ":"))
    print(f"wrote {DEV_BOOKS} ({os.path.getsize(DEV_BOOKS) / 1e6:.2f} MB, {len(dev)} books: {', '.join(dev)})")


if __name__ == "__main__":
    main()
