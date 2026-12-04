#!/usr/bin/env python3
"""Find and extract a real book from a PUBLISHED math folder for an X promo clip (house-rules G9).

The book must come from upload/<Game>/math (the version on the platform), have a non-zero
lookup weight, and the post must say how common a win this size is. Books are streamed with
`zstd -dc`, never loaded whole (8 GB Mac).

  # how common is a payout, and extract one book for record_clip.mjs
  pick_book.py upload/PearlStorm --mode bonus --id 7168 --out /tmp/run/book.json

  # search: every --find substring must appear in the book's JSON line; payout range in x
  pick_book.py upload/BountyBlade --mode bonus --find '"duel"' --min 50 --max 400 --limit 10

Payouts in books and lookup tables are in hundredths of the base bet (4961 = 49.61x).
"""
from __future__ import annotations

import argparse
import json
import subprocess
import sys
from pathlib import Path


def load_lut(math: Path, mode: str) -> tuple[dict[int, tuple[int, int]], str, float]:
    index = json.loads((math / "index.json").read_text())
    entry = next((m for m in index["modes"] if m["name"] == mode), None)
    if not entry:
        sys.exit(f"mode {mode!r} not in index.json: {[m['name'] for m in index['modes']]}")
    lut: dict[int, tuple[int, int]] = {}
    for line in (math / entry["weights"]).read_text().splitlines():
        if line.strip():
            i, w, p = line.split(",")
            lut[int(i)] = (int(w), int(p))
    return lut, entry["events"], float(entry["cost"])


def rarity(lut: dict[int, tuple[int, int]], payout: int) -> str:
    total = sum(w for w, _ in lut.values())
    at_least = sum(w for w, p in lut.values() if p >= payout)
    ordered = sorted(lut.values(), key=lambda wp: wp[1])
    acc, median = 0, 0
    for w, p in ordered:
        acc += w
        if acc >= total / 2:
            median = p
            break
    share = at_least / total if total else 0
    one_in = f"1 in {1 / share:,.0f}" if share else "never"
    return (f"payout >= {payout / 100:,.2f}x happens in {share * 100:.3f}% of rounds of this mode ({one_in}); "
            f"weighted median of the mode {median / 100:,.2f}x")


def stream(math: Path, events: str):
    proc = subprocess.Popen(["zstd", "-dc", str(math / events)], stdout=subprocess.PIPE, text=True, bufsize=1 << 20)
    try:
        for line in proc.stdout:
            yield line
    finally:
        proc.kill()


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("upload", type=Path, help="upload/<Game> (uses its math/)")
    ap.add_argument("--mode", required=True)
    ap.add_argument("--id", type=int)
    ap.add_argument("--find", action="append", default=[], help="substring that must appear in the book line (repeatable)")
    ap.add_argument("--min", type=float, default=0.0, help="minimum payout in x")
    ap.add_argument("--max", type=float, default=1e12, help="maximum payout in x")
    ap.add_argument("--limit", type=int, default=12)
    ap.add_argument("--out", type=Path, help="write the book as JSON for record_clip.mjs (with --id)")
    a = ap.parse_args()

    math = a.upload / "math"
    lut, events, cost = load_lut(math, a.mode)

    if a.id is not None:
        w, p = lut.get(a.id, (0, -1))
        for line in stream(math, events):
            if line.startswith(f'{{"id": {a.id},'):
                book = json.loads(line)
                break
        else:
            sys.exit(f"id {a.id} not found in {events}")
        ok = w > 0 and p == book["payoutMultiplier"]
        print(f"{a.upload.name} {a.mode} id {a.id}: payout {book['payoutMultiplier'] / 100:,.2f}x, "
              f"lookup weight {w:,} ({'OK' if ok else 'NOT USABLE: weight 0 or payout mismatch'})")
        print(rarity(lut, book["payoutMultiplier"]))
        if a.mode != "base":
            print(f"NOTE: a {a.mode} book (cost {cost:g}x) must be played through the buy menu (record_clip --steps with clicks),"
                  " not by a base spin: the balance and the round would not match what a player sees")
        if a.out:
            a.out.parent.mkdir(parents=True, exist_ok=True)
            a.out.write_text(json.dumps({"game": a.upload.name, "mode": a.mode, "cost": cost, "id": a.id,
                                         "payoutMultiplier": book["payoutMultiplier"], "events": book["events"]}))
            print(f"wrote {a.out}")
        return 0 if ok else 1

    lo, hi = round(a.min * 100), round(a.max * 100)
    hits = 0
    for line in stream(math, events):
        if not all(s in line for s in a.find):
            continue
        head = json.loads(line[: line.index(', "events"')] + "}")
        i, p = head["id"], head["payoutMultiplier"]
        if not (lo <= p <= hi) or lut.get(i, (0, 0))[0] <= 0:
            continue
        print(f"id {i:>7}  payout {p / 100:>10,.2f}x  weight {lut[i][0]:,}")
        hits += 1
        if hits >= a.limit:
            break
    print(f"{hits} hit(s)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
