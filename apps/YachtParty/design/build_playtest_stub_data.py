"""Playtest data from the published Yacht Party maths.

    /Applications/anaconda3/bin/python3 design/build_playtest_stub_data.py [bundle] [out.js]
    /Applications/anaconda3/bin/python3 design/build_playtest_stub_data.py --dev-only [bundle]
    (defaults: math-sdk/games/YachtParty/library/publish_files
               -> dist/yachtparty-playtest/stub-data.js)

Writes two things from the REAL published books (nothing synthesised):

  1. stub-data.js for the offline play shell (design/playtest_stub.js):
         window.__STUB_DATA__      = {MODE: {cost, pool: [id...], books: {id: book}}}
         window.__STUB_CATALOGUE__ = {MODE: {name: id}}
     `pool` is drawn WITH the lookup table's weights, so spinning the shell feels
     like the real game; `books` holds the pool plus the catalogue.
     --dev-only skips this file (it holds thousands of books; the dev server
     does not need it).

  2. src/dev/devBooks.json for the dev server's fake RGS (src/dev/mockRgs.ts,
     ?mock=1&book=<name>): {name: book} for every catalogue entry, so a rare
     outcome can be summoned by name instead of ground for. Each entry keeps its
     source mode, id and the books file's mtime (`source`).

Catalogue: one book per beat (EVENTS.md). Among the books that match a rule the
SHORTEST (fewest events) is kept, so a QA run plays each beat quickly; ties go
to the lower book id. A rule nothing matches is reported, never faked.
    deadSpin      base, pays nothing, no scatter on the board
    lineWin       base, line wins only, no respin, no feature
    anteLine      ante, line win, no feature (the 1.5x mode)
    tease         base, slow stop after two scatters of a kind, no feature
    respin1       base, exactly one scatter respin, no feature
    respin2       base, two or more scatter respins
    respinPairs   base, one respin moves an S1 pair and an S2 pair together
    cardHook      base, the card hook turns a cell into a scatter
    fg3/fg4/fg5   base, FREE GAME from 3 / 4 / 5 love letters (S1)
    fgRetrigger   any mode, a balloon gives +2 FREE GAMEs (freeSpinRetrigger)
    reelIn        any mode, a FREE GAME spin with the reel-in
    spotlight     any mode, the spotlight
    fireworks     any mode, the fireworks show
    level2/3/10   any mode, the host ladder reaches x2 / x3 / x10
    guest500/5000 any mode, a 500x / 5000x guest collected
    plaqueMiss3/4 any mode, a FREE GAME spin ending with a tier-3 (50-200x) / tier-4 (500x+) guest on the board
                  and no collect (the reply card that got away, 2026-12-07); plaqueMiss3 has no tier-4 one with it
    fgWincap      any mode, a FREE GAME that hits the 20,000x cap
    bonusTrigger  base, BONUS from the VIP cards (S2)
    bonusTower    any mode, a BONUS with a champagne tower success and a booth collect
    towerFail     any mode, a champagne tower that fails
    bonusWincap   any mode, a BONUS that hits the cap
    bigWin2..5    base / ante, a base-game win at win level 2 / 3 / 4 / 5 (before any feature)
    buyFg/buyBonus/buyFgDeluxe  buy_fg / buy_bonus / buy_fg_deluxe, the book nearest the mode's median event count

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
DEV_ONLY = "--dev-only" in sys.argv
ARGS = [a for a in sys.argv[1:] if a != "--dev-only"]
BUNDLE = ARGS[0] if ARGS else os.path.join(ROOT, "math-sdk", "games", "YachtParty", "library", "publish_files")
OUT = ARGS[1] if len(ARGS) > 1 else os.path.join(ROOT, "dist", "yachtparty-playtest", "stub-data.js")
DEV_BOOKS = os.path.join(APP, "src", "dev", "devBooks.json")

POOL_SIZE = {"base": 2500, "ante": 1500, "buy_fg": 300, "buy_bonus": 300, "buy_fg_deluxe": 300}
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
    trig = next((e for e in ev if e["type"] == "freeSpinTrigger"), None)
    base_reveal = next(e for e in ev if e["type"] == "reveal")
    base_wins = []
    for e in ev:
        if e["type"] == "freeSpinTrigger":
            break
        if e["type"] == "winInfo":
            base_wins += e["wins"]
    respins = [e for e in ev if e["type"] == "scatterRespin"]
    collected = [g["multiplier"] for e in ev if e["type"] == "wildCollect" for g in e["guests"]]
    levels = [e["multiplier"] for e in ev if e["type"] == "levelUp"]
    towers = [e for e in ev if e["type"] == "champagneTower"]
    # FREE GAME spins with no collect: the highest guest tier left on the board (EVENTS.md FG tiers)
    miss_tiers = []
    if trig and trig["bonusType"] == "FREE":
        spin = None
        for e in ev + [{"type": "updateFreeSpin"}]:
            if e["type"] in ("updateFreeSpin", "freeSpinEnd"):
                if spin and spin["reveal"] and not spin["collect"]:
                    mults = [c.get("multiplier", 0) for reel in spin["reveal"]["board"] for c in reel if c.get("name") == "F"]
                    top = max([4 if m >= 500 else 3 if m >= 50 else 0 for m in mults] or [0])
                    if top:
                        miss_tiers.append(top)
                spin = {"reveal": None, "collect": False} if e["type"] == "updateFreeSpin" else None
            elif spin is not None:
                if e["type"] == "reveal" and spin["reveal"] is None:
                    spin["reveal"] = e
                if e["type"] == "wildCollect":
                    spin["collect"] = True
    # the base game's own setWin (before any trigger): FREE GAME / BONUS ends never play a big win
    base_level = 0
    for e in ev:
        if e["type"] == "freeSpinTrigger":
            break
        if e["type"] == "setWin":
            base_level = e["winLevel"]
    return {
        "payout": book["payoutMultiplier"],
        "events": len(ev),
        "feature": trig["bonusType"] if trig else None,
        "triggerCount": len(trig["positions"]) if trig else 0,
        "lines": [w for w in base_wins if "lineIndex" in w.get("meta", {})],
        "scatters": sum(1 for col in base_reveal["board"] for s in col if s["name"] in ("S1", "S2")),
        "tease": any(a > 0 for a in base_reveal.get("anticipation", [])),
        "respins": len(respins),
        "pairs": any({m["symbol"] for m in e["moves"]} == {"S1", "S2"} for e in respins),
        "cardHook": "cardHook" in types,
        "retrigger": "freeSpinRetrigger" in types,
        "reelIn": "reelIn" in types,
        "spotlight": "spotlight" in types,
        "fireworks": "fireworks" in types,
        "levels": levels,
        "collected": collected,
        "towerSuccess": any(t["success"] for t in towers),
        "towerFail": any(not t["success"] for t in towers),
        "boothCollect": "boothCollect" in types,
        "baseLevel": base_level,
        "wincap": "wincap" in types,
        "missTiers": miss_tiers,
    }


ANY = {
    "fgRetrigger": lambda f: f["retrigger"] and not f["wincap"],
    "reelIn": lambda f: f["reelIn"] and not f["wincap"],
    "spotlight": lambda f: f["spotlight"] and not f["wincap"],
    "fireworks": lambda f: f["fireworks"] and not f["wincap"],
    "level2": lambda f: 2 in f["levels"] and not f["wincap"],
    "level3": lambda f: 3 in f["levels"] and not f["wincap"],
    "level10": lambda f: 10 in f["levels"],
    "guest500": lambda f: 500 in f["collected"] and not f["wincap"],
    "guest5000": lambda f: 5000 in f["collected"],
    "plaqueMiss3": lambda f: 3 in f["missTiers"] and 4 not in f["missTiers"] and not f["wincap"],
    "plaqueMiss4": lambda f: 4 in f["missTiers"] and not f["wincap"],
    "fgWincap": lambda f: f["wincap"] and f["feature"] == "FREE",
    "bonusTower": lambda f: f["towerSuccess"] and f["boothCollect"] and not f["wincap"],
    "towerFail": lambda f: f["towerFail"] and not f["wincap"],
    "bonusWincap": lambda f: f["wincap"] and f["feature"] == "BONUS",
}
RULES = {
    "base": {
        "deadSpin": lambda f: f["payout"] == 0 and f["scatters"] == 0,
        "lineWin": lambda f: f["lines"] and not f["respins"] and not f["feature"] and f["baseLevel"] == 1,
        "tease": lambda f: f["tease"] and not f["feature"] and not f["respins"],
        "respin1": lambda f: f["respins"] == 1 and not f["feature"],
        "respin2": lambda f: f["respins"] >= 2,
        "respinPairs": lambda f: f["pairs"],
        "cardHook": lambda f: f["cardHook"],
        "fg3": lambda f: f["feature"] == "FREE" and f["triggerCount"] == 3 and not f["respins"] and not f["cardHook"] and not f["wincap"],
        "fg4": lambda f: f["feature"] == "FREE" and f["triggerCount"] == 4,
        "fg5": lambda f: f["feature"] == "FREE" and f["triggerCount"] == 5,
        "bonusTrigger": lambda f: f["feature"] == "BONUS" and not f["wincap"],
        "bigWin2": lambda f: f["baseLevel"] == 2,
        "bigWin3": lambda f: f["baseLevel"] == 3,
        "bigWin4": lambda f: f["baseLevel"] == 4,
        "bigWin5": lambda f: f["baseLevel"] == 5,
        **ANY,
    },
    "ante": {
        "anteLine": lambda f: f["lines"] and not f["feature"] and not f["respins"],
        **{f"bigWin{n}": (lambda n: lambda f: f["baseLevel"] == n)(n) for n in (2, 3, 4, 5)},
        **ANY,
    },
    "buy_fg": dict(ANY),
    "buy_bonus": dict(ANY),
    "buy_fg_deluxe": dict(ANY),
}


BUY_LABELS = {"buy_fg": "buyFg", "buy_bonus": "buyBonus", "buy_fg_deluxe": "buyFgDeluxe"}


def main():
    index = json.load(open(os.path.join(BUNDLE, "index.json"), encoding="utf-8"))
    rng = random.Random(SEED)
    data, catalogue, dev = {}, {}, {}
    picks = {}  # label -> (events, id, mode, book): the shortest match over every mode
    for mode in index["modes"]:
        name = mode["name"]
        path = os.path.join(BUNDLE, mode["events"])
        mtime = os.path.getmtime(path)
        ids, weights = read_weights(os.path.join(BUNDLE, mode["weights"]))
        pool = [] if DEV_ONLY else rng.choices(ids, weights=weights, k=POOL_SIZE.get(name, 250))
        wanted = set(pool)
        found, best, kept, counts = {}, (-1, None), {}, {}
        for book in stream(path):
            f = facts(book)
            bid = book["id"]
            counts[bid] = f["events"]
            for key, rule in RULES.get(name, {}).items():
                if rule(f):
                    held = picks.get(key)
                    if held is None or (f["events"], bid) < (held[0], held[1]):
                        picks[key] = (f["events"], bid, name, book, mtime)
            if f["payout"] > best[0]:
                best = (f["payout"], bid)
            if bid in wanted:
                kept[bid] = book
        found["maxWin"] = best[1]
        if name in BUY_LABELS:
            med = statistics.median(counts.values())
            bid = min((abs(n - med), b) for b, n in counts.items())[1]
            label = BUY_LABELS[name]
            for book in stream(path):
                if book["id"] == bid:
                    picks[label] = (counts[bid], bid, name, book, mtime)
                    break
        for label, (_, bid, m, book, _t) in picks.items():
            if m == name:
                found[label] = bid
                kept[bid] = book
        key = name.upper()
        data[key] = {"cost": mode["cost"], "pool": pool, "books": {str(b): kept[b] for b in sorted(set(pool) | set(found.values())) if b in kept}}
        catalogue[key] = found
    for label, (n, bid, m, book, mtime) in sorted(picks.items()):
        dev[label] = {"id": bid, "mode": m, "payoutMultiplier": book["payoutMultiplier"], "events": book["events"],
                      "source": {"mode": m, "id": bid, "mtime": round(mtime)}}
        print(f"  {label:<13} {m:<10} id {bid:<5} {n:>4} events  {book['payoutMultiplier'] / 100:g}x")
    wanted_labels = set().union(*[set(r) for r in RULES.values()]) | set(BUY_LABELS.values())
    absent = sorted(wanted_labels - set(dev))
    print(f"  absent from these books: {', '.join(absent) if absent else 'none'}")

    if not DEV_ONLY:
        os.makedirs(os.path.dirname(os.path.abspath(OUT)), exist_ok=True)
        with open(OUT, "w", encoding="utf-8") as handle:
            handle.write("window.__STUB_DATA__=" + json.dumps(data, separators=(",", ":")) + "\n")
            handle.write("window.__STUB_CATALOGUE__=" + json.dumps(catalogue) + "\n")
        print(f"wrote {OUT} ({os.path.getsize(OUT) / 1e6:.1f} MB)")
    with open(DEV_BOOKS, "w", encoding="utf-8") as handle:
        json.dump(dev, handle, separators=(",", ":"))
    print(f"wrote {DEV_BOOKS} ({os.path.getsize(DEV_BOOKS) / 1e6:.2f} MB, {len(dev)} books)")


if __name__ == "__main__":
    main()
