"""Generate dist/playtest/stub-data.js from a published math bundle.

    python design/build_playtest_stub_data.py [bundle] [out.js]
    (defaults: upload/HairpinHeat/math -> dist/hairpinheat-playtest/stub-data.js)

The play shell (design/playtest_stub.js) answers /wallet/play out of
`window.__STUB_DATA__`, which is a weighted sample of the REAL published books.
That file is ~12MB of generated data and so is not in the repo — but until now
neither was the thing that generates it, which meant every re-run of the maths
silently left the shell playing the previous bundle. A stale shell is worse than
no shell: it looks like the game and disagrees with what ships.

Shape (matching what the stub reads):

    window.__STUB_DATA__ = {MODE: {cost, pool: [id...], books: {id: book}}}
    window.__STUB_CATALOGUE__ = {MODE: {maxWin, trigger, transfer, block3,
                                        ladderStep, superStart, dead}}

`pool` is drawn WITH the lookup table's weights, so sitting and spinning the
shell feels like the real game rather than like a uniform walk through the book
file. `books` holds exactly the ids the pool can produce (plus the catalogue's),
so the file stays around 12MB instead of carrying all 100,000 rounds.

Deterministic: same bundle in, same file out.
"""

import csv
import json
import os
import random
import sys

import zstandard as zstd

HERE = os.path.dirname(os.path.abspath(__file__))
# design -> HairpinHeat -> apps -> wp-bounty -> repo root
ROOT = os.path.abspath(os.path.join(HERE, "..", "..", "..", ".."))
BUNDLE = sys.argv[1] if len(sys.argv) > 1 else os.path.join(ROOT, "upload", "HairpinHeat", "math")
OUT = sys.argv[2] if len(sys.argv) > 2 else os.path.join(ROOT, "dist", "hairpinheat-playtest", "stub-data.js")

# Enough spins that the pool does not repeat itself in a sitting, small enough
# that the file stays loadable. The base game gets ten times as many because it
# is where a player actually spends the session.
POOL_SIZE = {"base": 2500, "buy_car": 250, "buy_vs": 250, "bonus": 250, "super_bonus": 250}
SEED = 20260822


def iter_books(path):
    """Stream the book file one line at a time. The old reader decompressed the
    whole file and built a dict of every round (the SUPER file is ~130 MB of zstd,
    several GB as Python objects) — the 10-03 swap stall. Only the pool and the
    catalogue's books are ever kept now; the output is byte-for-byte the same."""
    import io

    with open(path, "rb") as handle:
        with zstd.ZstdDecompressor().stream_reader(handle) as reader:
            for line in io.TextIOWrapper(reader, encoding="utf-8"):
                if line.strip():
                    yield json.loads(line)


def read_weights(path):
    ids, weights = [], []
    with open(path, newline="", encoding="utf-8") as handle:
        for row in csv.reader(handle):
            if not row:
                continue
            ids.append(int(row[0]))
            weights.append(float(row[1]))
    return ids, weights


def catalogue_and_keep(path, pool_ids):
    """Named book ids the play shell can force (?book=<name> in the stub), one per
    presentation shape of THIS game: the cap, a free-game and a super-free-game
    trigger, a car reel (`carReel`), a duel that plays and one that does not, a
    retrigger, an extra-lap board (`duelSpin`), a 25x+ base win and a dead spin.
    One streaming pass; returns (catalogue, {id: book} for the pool + catalogue)."""
    found = {"maxWin": None, "trigger": None, "superTrigger": None, "car": None, "duel": None,
             "duelIdle": None, "retrigger": None, "slashSpin": None, "bigWin": None, "dead": None}
    kept, named = {}, {}
    best = -1
    for book in iter_books(path):
        book_id = book["id"]
        payout = book["payoutMultiplier"]
        if book_id in pool_ids:
            kept[book_id] = book
        if payout > best:
            best, found["maxWin"] = payout, book_id
            named["maxWin"] = book
        types = [e["type"] for e in book["events"]]
        first = book["events"][0]
        trig = [e for e in book["events"] if e["type"] == "freeSpinTrigger"]
        duels = [e for e in book["events"] if e["type"] == "duelReel" and e.get("symbol") == "VS"]
        checks = {
            "trigger": bool(trig) and trig[0].get("bonusType") == "FG",
            "superTrigger": bool(trig) and trig[0].get("bonusType") == "SFG",
            "car": "carReel" in types and first.get("gameType") == "basegame" and not trig,
            "duel": any(e.get("expanded") for e in duels) and not trig,
            "duelIdle": bool(duels) and not any(e.get("expanded") for e in duels) and not trig,
            "retrigger": "freeSpinRetrigger" in types and "duelSpin" not in types,
            "slashSpin": "duelSpin" in types,
            "bigWin": 2500 <= payout < 20000 and not trig,
            "dead": payout == 0 and "carReel" not in types and not duels,
        }
        for key, hit in checks.items():
            if found[key] is None and hit:
                found[key] = book_id
                named[key] = book
    for book in named.values():
        kept[book["id"]] = book
    return found, kept


def main():
    index = json.load(open(os.path.join(BUNDLE, "index.json"), encoding="utf-8"))
    rng = random.Random(SEED)
    data, catalogue = {}, {}
    for mode in index["modes"]:
        name = mode["name"]
        ids, weights = read_weights(os.path.join(BUNDLE, mode["weights"]))
        pool = rng.choices(ids, weights=weights, k=POOL_SIZE.get(name, 250))
        cat, books = catalogue_and_keep(os.path.join(BUNDLE, mode["events"]), set(pool))
        keep = set(pool) | {book_id for book_id in cat.values() if book_id is not None}
        key = name.upper()
        data[key] = {
            "cost": mode["cost"],
            "pool": pool,
            "books": {str(book_id): books[book_id] for book_id in sorted(keep)},
        }
        catalogue[key] = cat
        print(f"  {name:<11} pool={len(pool):<5} books={len(keep):<5} maxWin id={cat['maxWin']}")

    with open(OUT, "w", encoding="utf-8") as handle:
        handle.write("window.__STUB_DATA__=" + json.dumps(data, separators=(",", ":")) + "\n")
        handle.write("window.__STUB_CATALOGUE__=" + json.dumps(catalogue) + "\n")
    print(f"wrote {OUT} ({os.path.getsize(OUT) / 1e6:.1f} MB)")


if __name__ == "__main__":
    main()
