"""Blocks and casts as the player sees them: books x lookup weights.

    /Applications/anaconda3/envs/math-sdk/bin/python games/tan_lines/design/block_shares.py [library_or_publish_dir] [mode ...]

Streams books_<mode>.jsonl.zst line by line (constant memory) and joins every
book with its weight in lookUpTable_<mode>_0.csv (falls back to the raw
lookUpTable_<mode>.csv, i.e. unweighted, for a smoke-run library). Per mode
and game type, weighted:
  * boards with any block, and boards / share of the mode's return by the
    board's largest block (1 = all 1x1) and by bar layout. A board's pay is the
    winInfo after its reveal (ladder multiplier included), scaled pro rata in
    books cut by the 20,000x cap;
  * casts: base boards with a visible conversion (a wildTransfer event, which
    the base game only sends with at least one success), successful units and
    WILD cells per cast, and the share of base boards that win;
  * free game: WILD cells (= points) per spin against the 4-per-spin
    break-even of "+3 spins per 12 points", and spins per feature.
"""
import csv
import io
import json
import os
import sys
from collections import defaultdict

HERE = os.path.dirname(os.path.abspath(__file__))
GAME = os.path.abspath(os.path.join(HERE, ".."))
COST = {"base": 1.0, "ante": 3.0, "power": 6.0, "bonus": 100.0, "round16": 250.0, "draw": 500.0, "semifinal": 1000.0}


def search_dirs(pub, sub):
    """The folder itself, or a library folder's publish_files / <sub>."""
    return [pub, os.path.join(pub, "publish_files"), os.path.join(pub, sub)]


def weights(pub, mode):
    for folder in search_dirs(pub, "lookup_tables"):
        for name in (f"lookUpTable_{mode}_0.csv", f"lookUpTable_{mode}.csv"):
            path = os.path.join(folder, name)
            if os.path.exists(path):
                out = {}
                with open(path, encoding="utf-8") as handle:
                    for row in csv.reader(handle):
                        if len(row) == 3:
                            out[int(row[0])] = (float(row[1]), float(row[2]) / 100.0)
                return out, os.path.relpath(path, pub)
    return None, None


def book_lines(pub, mode):
    for folder in search_dirs(pub, "books"):
        zst = os.path.join(folder, f"books_{mode}.jsonl.zst")
        plain = os.path.join(folder, f"books_{mode}.jsonl")
        if os.path.exists(zst):
            import zstandard as zstd

            with open(zst, "rb") as raw:
                reader = zstd.ZstdDecompressor().stream_reader(raw)
                for line in io.TextIOWrapper(reader, encoding="utf-8"):
                    if line.strip():
                        yield line
            return
        if os.path.exists(plain):
            with open(plain, encoding="utf-8") as handle:
                for line in handle:
                    if line.strip():
                        yield line
            return


def analyse(pub, mode):
    table, table_name = weights(pub, mode)
    if table is None:
        print(f"== {mode}: no lookup table under {pub}")
        return None
    gts = ("basegame", "freegame")
    boards = {gt: defaultdict(float) for gt in gts}
    pays = {gt: defaultdict(float) for gt in gts}
    lay_boards = {gt: defaultdict(float) for gt in gts}
    lay_pays = {gt: defaultdict(float) for gt in gts}
    cast = defaultdict(float)
    total_w = total_pay = fg_w = fg_spins = fg_points = 0.0
    spins_hist = defaultdict(float)
    seen = 0
    for line in book_lines(pub, mode):
        book = json.loads(line)
        w, payout = table.get(book["id"], (None, None))
        if w is None:
            continue
        seen += 1
        total_w += w
        total_pay += w * payout
        per_board = []
        current = None
        spins = 0
        points = 0
        for ev in book["events"]:
            if ev["type"] == "reveal":
                sizes = [bar["size"] for bar in ev["bars"]]
                wild_cells = sum(1 for col in ev["board"] for c in col if c["name"] == "W")
                current = [ev["gameType"], max(sizes), ",".join(str(s) for s in sizes), 0.0, wild_cells]
                per_board.append(current)
                if ev["gameType"] == "freegame":
                    spins += 1
                    points += wild_cells
            elif ev["type"] == "winInfo" and current is not None:
                current[3] += ev["totalWin"] / 100.0
            elif ev["type"] == "wildTransfer" and current is not None and current[0] == "basegame":
                succ = sum(1 for p in ev["positions"] if p["success"])
                if succ:
                    cast["casts"] += w
                    cast["units"] += w * succ
                    cast["cells"] += w * current[4]
        if spins:
            fg_w += w
            fg_spins += w * spins
            fg_points += w * points
            spins_hist[spins] += w
        raw = sum(b[3] for b in per_board)
        scale = payout / raw if raw > 0 and raw > payout + 1e-9 else 1.0
        for gametype, largest, layout, pay, _ in per_board:
            boards[gametype][largest] += w
            pays[gametype][largest] += w * pay * scale
            lay_boards[gametype][layout] += w
            lay_pays[gametype][layout] += w * pay * scale
            if gametype == "basegame" and pay > 0:
                cast["base_board_wins"] += w
    if not seen:
        print(f"== {mode}: no books under {pub}")
        return None
    cost = COST[mode]
    rtp = total_pay / total_w / cost
    print(f"== {mode}  ({seen} books, {table_name})  RTP {rtp * 100:.3f}%   "
          f"feature rounds {fg_w / total_w * 100:.3f}%")
    base_boards = sum(boards["basegame"].values())
    if base_boards:
        casts = cast["casts"]
        print(f"   casts: {casts / base_boards * 100:.2f}% of base boards show a conversion; per cast "
              f"{cast['units'] / casts if casts else 0:.2f} successful units, {cast['cells'] / casts if casts else 0:.2f} WILD cells; "
              f"base boards that pay {cast['base_board_wins'] / base_boards * 100:.2f}%")
    if fg_w:
        print(f"   free game: mean spins {fg_spins / fg_w:.2f}, points per spin {fg_points / fg_spins:.3f} "
              f"(break-even 4.000), P(spins>=30) {sum(v for k, v in spins_hist.items() if k >= 30) / fg_w * 100:.3f}%, "
              f"P(spins>=60) {sum(v for k, v in spins_hist.items() if k >= 60) / fg_w * 100:.4f}%")
    for gametype in gts:
        n = sum(boards[gametype].values())
        if n == 0:
            continue
        print(f"   {gametype}: any block {(1 - boards[gametype][1] / n) * 100:.1f}% of boards")
        print("     largest  boards%   return% (of the mode's total return)")
        for size in range(1, 7):
            b = boards[gametype][size] / n * 100
            r = pays[gametype][size] / total_pay * 100 if total_pay else 0
            print(f"     {size}x{size}    {b:8.3f}  {r:8.2f}")
        for layout in sorted(lay_boards[gametype], key=lambda k: -lay_boards[gametype][k]):
            b = lay_boards[gametype][layout] / n * 100
            r = lay_pays[gametype][layout] / total_pay * 100 if total_pay else 0
            print(f"       {layout:13} {b:8.3f}  {r:8.2f}")
    return rtp


def main():
    pub = os.path.join(GAME, "library", "publish_files")
    modes = list(COST)
    args = sys.argv[1:]
    if args and os.path.isdir(args[0]):
        pub = args.pop(0)
    if args:
        modes = args
    for mode in modes:
        analyse(pub, mode)


if __name__ == "__main__":
    main()
