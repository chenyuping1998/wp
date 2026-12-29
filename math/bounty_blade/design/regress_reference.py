"""Replay the reference rounds through THIS game's round logic.

    /Applications/anaconda3/envs/math-sdk/bin/python games/bounty_blade/design/regress_reference.py [books_dir] [-v]

Every reference book (research/.../stake/books/books_<mode>.jsonl, 322 rounds
in six modes) is reduced to its inputs: the board of every `reveal`, the
multiplier / throw targets of every `fireReel`, the multiplier of every
`duelReel`. Those are fed to GameState.play_round() as a script, so the lines,
the multiplier sums, `expanded`, the feature entry, retriggers, the meter and
the SLASH SPINs are all produced by the game's own code. The events it emits
must equal the reference events one for one.

Normalised before comparing (and nothing else):
  * our books carry a padding row above and below the board: it is dropped
    from `reveal.board`, and every row index goes down by one;
  * `paddingPositions` (the reference has none).

The reference `ante` mode has the same rules as `base` (only its cost
differs), so those 207 rounds are replayed too although this game has no ante.
The books are test data only: every weight is 1, they never ship.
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
POSITION_KEYS = ("positions", "wilds")


def script_from(events: list) -> list:
    """The inputs of a reference round: one entry per reveal."""
    boards = []
    for event in events:
        kind = event["type"]
        if kind == "reveal":
            boards.append(
                {"names": [[cell["name"] for cell in column] for column in event["board"]], "fires": [], "duels": []}
            )
        elif kind == "fireReel":
            boards[-1]["fires"].append(
                {"reel": event["reel"], "multiplier": event["multiplier"], "wilds": event["wilds"]}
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
        boards = specials = 0
        with open(path, encoding="utf-8") as handle:
            for line in handle:
                book = json.loads(line)
                script = script_from(book["events"])
                boards += len(script)
                specials += sum(len(b["fires"]) + len(b["duels"]) for b in script)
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
              f"{'all equal' if not bad else f'{bad} differ'}")
    print(f"{total - failed}/{total} reference rounds reproduced event for event")
    sys.exit(1 if failed else 0)


if __name__ == "__main__":
    main()
