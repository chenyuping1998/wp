"""Replay the reference rounds through THIS game's round logic.

    /Applications/anaconda3/envs/math-sdk/bin/python games/TunnelTeller/design/regress_reference.py [books_dir] [-v]

Every reference book (research/.../彩虹寶庫/stake/books/books_base.jsonl, 1,000
rounds, weight 1, test data only) is reduced to its RANDOM inputs:
    base   the board of the base `reveal`, every coin's flip (`coinReveal`),
           the spark cell (`cloverKey`) if any;
    BONUS  per round the upper row (row 0 of the 6x5 `reveal`), the cells each
           key unlocked (`bonusUnlock`), the cells coins dropped into (`bonusDrop`).
Those are fed to GameState.play_round() as a script. Everything the rules decide
is the game's own: sack multipliers, the 50 lines and their multipliers, the
coin prize, the trigger and its positions, anticipation, each round's lower grid,
the multiplier a dropped coin takes, where a pot lands and what it collects,
RESPINS (-1 / reset to 3), the end of the BONUS, the settlement and every amount.
The script running dry or rounds left over is a failure.

The reference paytable (0.35 / 1.05 / 10.5 ...) is swapped in for the replay;
the game ships option A. The events must equal the reference events one for one
with no normalisation at all (both sides have no padding and `paddingPositions: []`).
"""
import collections
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
GAME = os.path.abspath(os.path.join(HERE, ".."))
ROOT = os.path.abspath(os.path.join(GAME, "..", ".."))
sys.path.insert(0, GAME)
sys.path.insert(0, ROOT)
os.chdir(ROOT)

from game_config import REFERENCE_PAYTABLE, GameConfig  # noqa: E402
from game_executables import ScriptError  # noqa: E402
from gamestate import GameState  # noqa: E402

DEFAULT_BOOKS = os.path.normpath(
    os.path.join(ROOT, "..", "research", "xinstar-angelodin", "彩虹寶庫", "stake", "books")
)


def script_from(events: list) -> dict:
    """The random inputs of a reference round."""
    base = {"names": None, "coins": [], "clover": None}
    bonus = None
    for event in events:
        kind = event["type"]
        if kind == "reveal" and event["gameType"] == "basegame":
            base["names"] = [[cell["name"] for cell in column] for column in event["board"]]
        elif kind == "coinReveal":
            base["coins"] = event["coins"]
        elif kind == "cloverKey":
            base["clover"] = (event["reel"], event["row"])
        elif kind == "freeSpinTrigger":
            bonus = []
        elif kind == "reveal":
            bonus.append({"upper": [column[0] for column in event["board"]], "unlocks": [], "drops": []})
        elif kind == "bonusUnlock":
            if len(event["keys"]) != 1:
                raise ScriptError("a reference bonusUnlock with several keys cannot be split per key")
            bonus[-1]["unlocks"].append(event["positions"])
        elif kind == "bonusDrop":
            bonus[-1]["drops"] += [{"reel": c["reel"], "row": c["row"]} for c in event["coins"]]
    return {"base": base, "bonus": bonus}


def first_difference(ours: list, theirs: list) -> str:
    for index, (a, b) in enumerate(zip(ours, theirs)):
        if a != b:
            keys = sorted(set(a) | set(b))
            fields = [k for k in keys if a.get(k) != b.get(k)]
            detail = "; ".join(f"{k}: ours {json.dumps(a.get(k), ensure_ascii=False)[:200]} "
                               f"ref {json.dumps(b.get(k), ensure_ascii=False)[:200]}" for k in fields)
            return f"event {index} ({b.get('type')}): {detail}"
    return f"event count: ours {len(ours)} ref {len(theirs)}"


def main():
    args = [a for a in sys.argv[1:] if not a.startswith("-")]
    verbose = "-v" in sys.argv
    books_dir = args[0] if args else DEFAULT_BOOKS
    config = GameConfig()
    config.set_paytable(REFERENCE_PAYTABLE)
    state = GameState(config)
    state.betmode = "base"
    state.criteria = "basegame"

    path = os.path.join(books_dir, "books_base.jsonl")
    count = bad = 0
    tally = collections.Counter()
    first_fail = None
    with open(path, encoding="utf-8") as handle:
        for line in handle:
            book = json.loads(line)
            count += 1
            problems = []
            try:
                state.script = script_from(book["events"])
                rounds = len(state.script["bonus"] or [])
                state.sim = book["id"]
                state.reset_book()
                state.play_round()
                ours = state.book.events
                if ours != book["events"]:
                    problems.append(first_difference(ours, book["events"]))
                payout = int(round(state.final_win * 100))
                if payout != book["payoutMultiplier"]:
                    problems.append(f"payout ours {payout} ref {book['payoutMultiplier']}")
                if abs(state.book.basegame_wins - book["baseGameWins"]) > 1e-9 or \
                        abs(state.book.freegame_wins - book["freeGameWins"]) > 1e-9:
                    problems.append("baseGameWins / freeGameWins differ")
            except (ScriptError, AssertionError, KeyError, IndexError) as error:
                problems.append(f"{type(error).__name__}: {error}")
                rounds = 0
            types = [e["type"] for e in book["events"]]
            tally["rounds with a coin flip"] += "coinReveal" in types
            tally["rounds with a sack"] += "potMultiplier" in types
            tally["rounds with a spark"] += "cloverKey" in types
            tally["rounds with line or coin wins"] += any(e["type"] == "winInfo" for e in book["events"][:types.index("setTotalWin")])
            tally["BONUS rounds played"] += rounds
            tally["pot collections"] += types.count("bonusCollect")
            tally["key unlocks"] += types.count("bonusUnlock")
            tally["events compared"] += len(book["events"])
            if problems:
                bad += 1
                first_fail = first_fail or (book["id"], problems)
                if verbose or bad <= 5:
                    print(f"  FAIL #{book['id']}: " + " | ".join(problems))
    state.script = None
    for k, v in tally.items():
        print(f"  {k:32s} {v}")
    print(f"{count - bad}/{count} reference rounds reproduced event for event (reference paytable)")
    if first_fail:
        print(f"first mismatch: book {first_fail[0]}: {first_fail[1][0]}")
    sys.exit(1 if bad else 0)


if __name__ == "__main__":
    main()
