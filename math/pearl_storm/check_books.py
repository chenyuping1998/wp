"""Walk Dragon Tide's own published books and assert what the Game Info promises.

Same replay as check_reference_regression.py, with OUR paytable: every winInfo is the board's
8+ counts x the paytable; S pays 3/5/100x on the final board, never multiplied; pearls settle
only on a spin with a tumble win (base: x their sum; free game: their sum joins TOTAL, which
starts at 0 and never resets, then x TOTAL); setWin / finalWin add up; nothing passes 20,000x.

  python check_books.py [mode ...]
"""
import io
import json
import sys

import zstandard as zstd

import check_reference_regression as ref

ref.USE_REFERENCE_PAYS = False
CAP = int(ref.C.wincap * 100)


def books(mode):
    # streamed line by line (the bonus books are ~2 GB once decompressed)
    with open(f"library/publish_files/books_{mode}.jsonl.zst", "rb") as f:
        for line in io.TextIOWrapper(zstd.ZstdDecompressor().stream_reader(f), encoding="utf-8"):
            yield json.loads(line)


def strip_padding(b):
    """Our boards carry a padding row above and below; replay works on the visible 5 rows and the
    refill rule (old top padding falls in as the lowest new symbol)."""
    ev = []
    top = {}
    for e in b["events"]:
        e = json.loads(json.dumps(e))
        if e["type"] == "reveal":
            top = {r: col[0] for r, col in enumerate(e["board"])}
            e["board"] = [col[1:-1] for col in e["board"]]
        elif e["type"] == "tumbleBoard":
            new = []
            for r, col in enumerate(e["newSymbols"]):
                if col:
                    # newSymbols[0] is the new padding; the old padding lands under the rest
                    new.append(col[1:] + [top[r]])
                    top[r] = col[0]
                else:
                    new.append([])
            e["newSymbols"] = new
            for p in e["explodingSymbols"]:
                p["row"] -= 1
        ev.append(e)
    return {**b, "events": ev}


def main(modes):
    bad = total = 0
    for mode in modes:
        n = 0
        for b in books(mode):
            n += 1
            errs = ref.check_book(strip_padding(b), mode)
            if b["payoutMultiplier"] > CAP:
                errs.append(f"payout {b['payoutMultiplier']} over the cap")
            # a capped round stops early; its last spin is clamped, so skip the per-spin sums there
            if b["payoutMultiplier"] == CAP:
                errs = [x for x in errs if "setWin" not in x and "finalWin" not in x and "tumbleWin" not in x]
            if errs:
                bad += 1
                if bad <= 8:
                    print(f"{mode} id {b['id']}:", *errs[:4], sep="\n  ")
        total += n
        print(f"{mode}: {n} books checked")
    print(f"\n{total} books, {bad} with differences")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:] or ["base", "ante", "bonus", "super_bonus"]))
