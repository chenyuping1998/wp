"""Lift real Tan Lines books into src/dev/devBooks.json for the mock RGS (?mock=1).

    /Applications/anaconda3/bin/python3 design/lift_dev_books.py [--out path]

Nothing is synthesised: every book is read from the PUBLISHED books
(math-sdk/games/tan_lines/library/publish_files/books_<mode>.jsonl.zst), so the
client is exercised on shapes the RGS can really serve. Keys:

  base shapes   baseWin baseTransfer baseBlock baseBlockWild baseNoWin baseTrigger
  per mode      mode_<mode>: what the mock serves when a round is played in that
                mode (mockRgs.ts) — ante / power / bonus / round16 / draw /
                semifinal; mode_draw holds one book per opening step, x1 first
  draw steps    draw0 … draw5 (the same books, one key each, for ?book=draw3)
  QA tiers      qaWinBig qaWinSuper qaWinMega qaWinEpic qaWinMax (banner levels
                2-5 and the 25,000x cap, game/winLevelMap.ts)

The pick is deterministic (first matching book in file order), so a re-run on
the same math gives the same file.
"""

import io
import json
import os
import sys

import zstandard

HERE = os.path.dirname(os.path.abspath(__file__))
APP = os.path.abspath(os.path.join(HERE, ".."))
GAME = os.path.abspath(os.path.join(APP, "..", "..", "..", "math-sdk", "games", "tan_lines"))
PUB = os.path.join(GAME, "library", "publish_files")
CAP = 25000 * 100  # payoutMultiplier is in hundredths of the bet


def books(mode):
    with open(os.path.join(PUB, f"books_{mode}.jsonl.zst"), "rb") as handle:
        for line in io.TextIOWrapper(zstandard.ZstdDecompressor().stream_reader(handle), encoding="utf-8"):
            yield json.loads(line)


def types(book):
    return [e["type"] for e in book["events"]]


def transfers(book):
    return [p for e in book["events"] if e["type"] == "wildTransfer" for p in e["positions"]]


def max_bar(book):
    return max((b["size"] for e in book["events"] if e["type"] == "reveal" for b in e["bars"]), default=1)


def steps_climbed(book):
    return sum(1 for e in book["events"] if e["type"] == "freeSpinRetrigger")


def first(mode, test, label):
    for book in books(mode):
        if test(book):
            return book
    raise SystemExit(f"no {mode} book for {label}")


def pick_many(mode, tests):
    """One pass over a mode's books for several labelled tests."""
    found = {}
    for book in books(mode):
        for label, test in tests.items():
            # one book per label: two shapes on the same book would test one path twice
            if label not in found and test(book):
                found[label] = book
                break
        if len(found) == len(tests):
            break
    missing = set(tests) - set(found)
    if missing:
        raise SystemExit(f"no {mode} book for {sorted(missing)}")
    return found


def dev(book):
    return {"id": book["id"], "payoutMultiplier": book["payoutMultiplier"], "state": book["events"]}


def main():
    out = os.path.join(APP, "src", "dev", "devBooks.json")
    if "--out" in sys.argv:
        out = sys.argv[sys.argv.index("--out") + 1]

    trig = lambda b: "freeSpinTrigger" in types(b)
    pay = lambda b: b["payoutMultiplier"]
    base = pick_many(
        "base",
        {
            "baseWin": lambda b: 200 <= pay(b) <= 1000 and not transfers(b) and not trig(b),
            "baseTransfer": lambda b: 100 <= pay(b) <= 2000 and any(p["success"] for p in transfers(b)) and not trig(b),
            "baseBlock": lambda b: max_bar(b) >= 4 and pay(b) > 0 and not trig(b),
            "baseBlockWild": lambda b: any(p["success"] and p["size"] >= 3 for p in transfers(b)) and not trig(b),
            "baseNoWin": lambda b: pay(b) == 0 and not transfers(b),
            "baseTrigger": lambda b: trig(b) and 2000 <= pay(b) <= 8000 and steps_climbed(b) >= 1,
            "qaWinBig": lambda b: 2500 <= pay(b) < 5000 and not trig(b),
            "qaWinSuper": lambda b: 5000 <= pay(b) < 10000 and not trig(b),
            "qaWinMega": lambda b: 10000 <= pay(b) < 20000,
            "qaWinEpic": lambda b: 20000 <= pay(b) < 100000,
        },
    )
    out_books = {k: [dev(v)] for k, v in base.items()}

    ante = pick_many("ante", {"trigger": lambda b: trig(b) and 1000 <= pay(b) <= 6000, "win": lambda b: 100 <= pay(b) <= 800 and not trig(b)})
    out_books["mode_ante"] = [dev(ante["win"]), dev(ante["trigger"])]

    power = pick_many(
        "power",
        {
            "small": lambda b: 0 < pay(b) <= 300 and transfers(b) and not trig(b),
            "dead": lambda b: pay(b) == 0 and transfers(b),
            "big": lambda b: 1000 <= pay(b) <= 5000 and len([p for p in transfers(b) if p["success"]]) >= 2 and not trig(b),
        },
    )
    out_books["mode_power"] = [dev(power[k]) for k in ("small", "dead", "big")]

    # buys: a feature that climbs at least one step, paying around its price
    for mode, lo, hi in (("bonus", 8000, 30000), ("round16", 20000, 60000), ("semifinal", 80000, 250000)):
        out_books[f"mode_{mode}"] = [dev(first(mode, lambda b, lo=lo, hi=hi: lo <= pay(b) <= hi and steps_climbed(b) >= 1, mode))]

    # DRAW: one book per opening step (recorded draw_step, force_record_draw.json)
    step_of = {}
    for rec in json.load(open(os.path.join(GAME, "library", "forces", "force_record_draw.json"))):
        for cond in rec["search"]:
            if cond["name"] == "draw_step":
                for book_id in rec["bookIds"]:
                    step_of[book_id] = int(cond["value"])
    draw = pick_many(
        "draw",
        {f"draw{s}": (lambda b, s=s: step_of.get(b["id"]) == s and 0 < pay(b) <= 200000 and steps_climbed(b) >= (1 if s < 5 else 0)) for s in range(6)},
    )
    out_books["mode_draw"] = [dev(draw[f"draw{s}"]) for s in range(6)]
    for s in range(6):
        out_books[f"draw{s}"] = [dev(draw[f"draw{s}"])]

    cap = None
    for mode in ("semifinal", "draw", "round16", "bonus", "base"):
        for book in books(mode):
            if pay(book) >= CAP:
                cap = book
                break
        if cap:
            break
    if not cap:
        raise SystemExit("no capped book in any mode")
    out_books["qaWinMax"] = [dev(cap)]

    with open(out, "w", encoding="utf-8") as handle:
        json.dump(out_books, handle, separators=(",", ":"))
    size = os.path.getsize(out)
    print(f"wrote {out} ({size // 1024} KB)")
    for key, value in out_books.items():
        print(f"  {key:14s} " + ", ".join(f"id {b['id']} {b['payoutMultiplier'] / 100:g}x" for b in value))


if __name__ == "__main__":
    main()
