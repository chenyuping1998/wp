"""Obsidian Sun math v2 (= Dragon Tide math v4): re-draw the wasted pearls in the published books (Stone 11-16 「空丟大球的比率有點太高」).

A pearl on a spin with no tumble win multiplies nothing and, in the free game, does not join
TOTAL (game_executables.redraw_wasted_pearls), so its value is presentation only and shows in one
event: that spin's reveal. v2/v3 drew those values from a dead-pearl table that was half x100+
(a wasted x100+ pearl every ~12 base spins). game_config.py now holds the lower table (x100+ one
fifth, every ~30 spins); this script re-draws exactly the pearls the simulation re-drew, from that
table, and touches nothing else: payouts, lookup tables and every other event stay byte-equal in
meaning, so RTP and the optimiser's weights do not move and no re-simulation is needed.

A spin is wasted when its reveal shows a pearl on the visible rows and the spin has no winInfo
for a paying symbol (an S-only pay does not count: S is paid after the pearls settle). Hidden
padding rows keep their values, as in the simulation. Seeded per mode / book / spin.

  python repaint_wasted_pearls.py [mode ...]        (default: all four; writes *.v4.tmp, then
                                                      swaps them in only when every mode passed)
"""
import io
import json
import random
import sys
from pathlib import Path

import zstandard as zstd

from game_config import GameConfig

PUB = Path("library/publish_files")
C = GameConfig()


def table(mode, gametype):
    return C.dead_pearls_by_mode.get(mode, C.dead_pearls)[gametype]


def draw(rng, dist):
    values, weights = zip(*dist.items())
    return rng.choices(values, weights)[0]


def spins(events):
    """Index ranges of each spin: a reveal up to the next reveal."""
    starts = [i for i, e in enumerate(events) if e["type"] == "reveal"]
    return [(s, starts[k + 1] if k + 1 < len(starts) else len(events)) for k, s in enumerate(starts)]


def repaint(mode, book, stats):
    ev = book["events"]
    for n, (a, b) in enumerate(spins(ev)):
        reveal = ev[a]
        cells = [cell for col in reveal["board"] for cell in col[1:-1] if cell["name"] == "M"]
        if not cells:
            continue
        paid = any(e["type"] == "winInfo" and any(w["symbol"] != "S" for w in e["wins"]) for e in ev[a:b])
        if paid:
            continue
        rng = random.Random(f"{mode}:{book['id']}:{n}")
        dist = table(mode, reveal["gameType"])
        for cell in cells:
            stats["old100"] += cell["multiplier"] >= 100
            cell["multiplier"] = int(draw(rng, dist))
            stats["new100"] += cell["multiplier"] >= 100
            stats["pearls"] += 1
        stats["spins"] += 1


def run(mode):
    src, tmp = PUB / f"books_{mode}.jsonl.zst", PUB / f"books_{mode}.jsonl.zst.v4.tmp"
    stats = dict(books=0, spins=0, pearls=0, old100=0, new100=0)
    with open(src, "rb") as fin, open(tmp, "wb") as fout:
        writer = zstd.ZstdCompressor(level=12, threads=2).stream_writer(fout)
        for line in io.TextIOWrapper(zstd.ZstdDecompressor().stream_reader(fin), encoding="utf-8"):
            book = json.loads(line)
            repaint(mode, book, stats)
            writer.write((json.dumps(book) + "\n").encode())  # same spacing as the SDK writes
            stats["books"] += 1
        writer.flush(zstd.FLUSH_FRAME)
    p = max(1, stats["pearls"])
    print(f"{mode:12s} books {stats['books']:,}  wasted spins {stats['spins']:,}  pearls {stats['pearls']:,}  "
          f"x100+ {stats['old100'] / p:.1%} -> {stats['new100'] / p:.1%}", flush=True)
    return tmp


if __name__ == "__main__":
    modes = sys.argv[1:] or ["base", "ante", "bonus", "super_bonus"]
    done = [(m, run(m)) for m in modes]
    for m, tmp in done:
        tmp.replace(PUB / f"books_{m}.jsonl.zst")
    print("swapped in:", ", ".join(m for m, _ in done))
