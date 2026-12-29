"""Guard: replay the source game's reference rounds that have NO volley.

    /Applications/anaconda3/envs/math-sdk/bin/python games/hairpin_heat/design/regress_reference.py [books_dir] [-v]

Hairpin Heat is a fork of bounty_blade with the VOLLEY (`fireReel`) replaced by
the car. Everything else (lines, HEAD TO HEAD reels and `expanded`, scatters,
free-game retriggers, win levels) must still behave exactly like the source,
so every reference round WITHOUT a `fireReel` is replayed through this game's
round logic and must come out event for event the same. Rounds that contain a
volley are skipped and counted (the car has its own checks: check_car.py).

Normalised before comparing: the padding row and `paddingPositions`, as in the
source game's script. The books are test data only; they never ship.
"""
import glob
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
GAME = os.path.abspath(os.path.join(HERE, ".."))
ROOT = os.path.abspath(os.path.join(GAME, "..", ".."))
sys.path.insert(0, GAME)
sys.path.insert(0, ROOT)
os.chdir(ROOT)

from game_config import GameConfig  # noqa: E402
from gamestate import GameState  # noqa: E402

DEFAULT_BOOKS = os.path.normpath(
    os.path.join(ROOT, "..", "research", "xinstar-angelodin", "周處除三害", "stake", "books")
)
POSITION_KEYS = ("positions", "cells")


def script_from(events: list) -> list:
    """The inputs of a reference round: one entry per reveal."""
    boards = []
    for event in events:
        kind = event["type"]
        if kind == "reveal":
            boards.append(
                {"names": [[cell["name"] for cell in column] for column in event["board"]], "cars": [], "duels": []}
            )
        elif kind == "duelReel":
            boards[-1]["duels"].append(
                {"reel": event["reel"], "symbol": event["symbol"], "multiplier": event["multiplier"]}
            )
    return boards


def unpad(events: list, padded: bool) -> list:
    """Our events in the reference's shape (see the module docstring)."""
    out = json.loads(json.dumps(events))
    for event in out:
        if event["type"] == "reveal":
            if padded:
                event["board"] = [column[1:-1] for column in event["board"]]
            event["paddingPositions"] = []
        if not padded:
            continue
        for key in POSITION_KEYS:
            for cell in event.get(key, []):
                cell["row"] -= 1
        for win in event.get("wins", []):
            for cell in win["positions"]:
                cell["row"] -= 1
    return out


def first_difference(ours: list, theirs: list) -> str:
    for index, (a, b) in enumerate(zip(ours, theirs)):
        if a != b:
            keys = sorted(set(a) | set(b))
            fields = [k for k in keys if a.get(k) != b.get(k)]
            detail = "; ".join(f"{k}: ours {json.dumps(a.get(k), ensure_ascii=False)[:160]} "
                               f"ref {json.dumps(b.get(k), ensure_ascii=False)[:160]}" for k in fields)
            return f"event {index} ({b.get('type')}): {detail}"
    return f"event count: ours {len(ours)} ref {len(theirs)}"


def main():
    args = [a for a in sys.argv[1:] if not a.startswith("-")]
    verbose = "-v" in sys.argv
    books_dir = args[0] if args else DEFAULT_BOOKS
    config = GameConfig()
    state = GameState(config)
    state.betmode = "base"
    state.criteria = "basegame"

    total = failed = 0
    for path in sorted(glob.glob(os.path.join(books_dir, "books_*.jsonl"))):
        mode = os.path.basename(path)[len("books_"):-len(".jsonl")]
        count = bad = 0
        boards = specials = skipped = 0
        with open(path, encoding="utf-8") as handle:
            for line in handle:
                book = json.loads(line)
                if any(e["type"] == "fireReel" for e in book["events"]):
                    skipped += 1
                    continue
                script = script_from(book["events"])
                boards += len(script)
                specials += sum(len(b["duels"]) for b in script)
                state.script = script
                state.sim = book["id"]
                state.reset_book()
                state.play_round()
                ours = unpad(state.book.events, config.include_padding)
                problems = []
                if state.script:
                    problems.append(f"{len(state.script)} reference boards were not played")
                if ours != book["events"]:
                    problems.append(first_difference(ours, book["events"]))
                payout = int(round(state.final_win * 100))
                if payout != book["payoutMultiplier"]:
                    problems.append(f"payout ours {payout} ref {book['payoutMultiplier']}")
                count += 1
                if problems:
                    bad += 1
                    if verbose or bad <= 3:
                        print(f"  FAIL {mode} #{book['id']}: " + " | ".join(problems))
        state.script = None
        total += count
        failed += bad
        print(f"{mode:12s} rounds {count:3d}  boards {boards:4d}  special reels {specials:3d}  "
              f"{'all equal' if not bad else f'{bad} differ'}  (skipped {skipped} with a volley)")
    print(f"{total - failed}/{total} volley-free reference rounds reproduced event for event")
    sys.exit(1 if failed else 0)


if __name__ == "__main__":
    main()
