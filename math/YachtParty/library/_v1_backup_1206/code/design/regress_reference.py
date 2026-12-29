"""Replay the reference rounds through THIS game's round logic.

    /Applications/anaconda3/envs/math-sdk/bin/python games/YachtParty/design/regress_reference.py \
        <reference books dir (holding books_extra.jsonl)> [-v]

The reference game has one scatter kind and lets the player choose the feature.
Each reference book is mapped before the replay, and only like this (the name
tables below are the only place the reference names appear in this game):
    the scatter -> S1 if the round's feature choice is FREE, else S2 (a round
                without a feature maps to S2); with one kind on the board our
                two-kind rules reduce to the reference rules
    event types, top-level fields, collect meta keys, balloon prizes and symbol
                names are translated through the tables
    the feature-choice event is dropped (we have no choice) and `index` renumbered
    scatterRespin.moves[] get `symbol` (our contract names the kind)
Then it is reduced to its RANDOM inputs, fed to GameState.play_round() as a script:
    base   every board (`reveal` per respin), the card-hook cell (`cardHook`)
    FREE   base spin count (freeSpinTrigger.totalFs: the reference sometimes gave
           20 for three; ours is fixed 10/15/20), balloon prizes, every spin's
           board and F multipliers, the reelIn reel and its three new cells
    BONUS  per round the dropped seats in the reference's listed order, the
           champagne-tower reel
Everything the rules decide is the game's own: respin or not, which scatters
move, anticipation, lines, the trigger and its positions, retrigger, levels,
collect, RESPINS, tower success, booth collects and booths, the settlement,
every amount. A script that runs dry or has rounds left over is a failure.
Events must then equal the mapped reference events one for one, plus payout and
the base/free split.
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

from game_config import GameConfig  # noqa: E402
from game_executables import ScriptError  # noqa: E402
from gamestate import GameState  # noqa: E402

# ---------------------------------------------------------------- name tables
# reference name -> ours (EVENTS.md "回歸測試"). Test data only; nothing here ships.
REF_SCATTER = "S"
REF_CHOICE_EVENT = "featureSelect"
EVENT_NAMES = {
    "chanceRespin": "scatterRespin",
    "ngHook": "cardHook",
    "bubblePick": "balloonPick",
    "fishermanLevel": "levelUp",
    "fgHook": "reelIn",
    "fgRadar": "spotlight",
    "fgTorpedo": "fireworks",
    "fishCollect": "wildCollect",
    "bonusDrop": "seatDrop",
    "bonusQuake": "champagneTower",
    "bonusEat": "boothCollect",
}
FIELD_NAMES = {"chances": "moves", "fishermen": "wilds", "fish": "guests", "piranha": "booth"}
META_NAMES = {"fishCollect": "wildCollect", "fishermen": "wilds", "fishMultipliers": "guestMultipliers"}
PRIZE_NAMES = {"fishermanPlus": "wildPlus", "fishPlus": "guestPlus", "hook": "reelIn"}
SYMBOL_NAMES = {"FISH": "F", "PIRANHA": "BOOTH"}
# ----------------------------------------------------------------------------


def mapped(book: dict) -> list:
    """The reference events in our names (see the module docstring and the tables)."""
    choice = next((e["choice"] for e in book["events"] if e["type"] == REF_CHOICE_EVENT), None)
    kind = "S1" if choice == "FREE" else "S2"

    def name(n):
        return kind if n == REF_SCATTER else SYMBOL_NAMES.get(n, n)

    def sym(c):
        return {**c, "name": name(c["name"])}

    out = []
    for e in book["events"]:
        if e["type"] == REF_CHOICE_EVENT:
            continue
        e = json.loads(json.dumps(e))
        e = {FIELD_NAMES.get(k, k): v for k, v in e.items()}
        e["type"] = EVENT_NAMES.get(e["type"], e["type"])
        e["index"] = len(out)
        if "board" in e:
            e["board"] = [[sym(c) for c in col] for col in e["board"]]
        if e["type"] == "scatterRespin":
            e["moves"] = [{**c, "symbol": kind} for c in e["moves"]]
        if e["type"] == "cardHook":
            e["toSymbol"] = name(e["toSymbol"])
        if e["type"] == "balloonPick":
            e["prizes"] = [PRIZE_NAMES.get(p, p) for p in e["prizes"]]
        if e["type"] == "winInfo":
            for w in e["wins"]:
                w["symbol"] = name(w["symbol"])
                w["meta"] = {META_NAMES.get(k, k): v for k, v in w["meta"].items()}
        out.append(e)
    return out


def script_from(events: list) -> dict:
    """The random inputs of a (mapped) reference round."""
    base = {"boards": [], "hook": None}
    fg = bonus = None
    feature = None
    for i, e in enumerate(events):
        t = e["type"]
        if t == "freeSpinTrigger":
            feature = e["bonusType"]
            if feature == "FREE":
                fg = {"total": e["totalFs"], "prizes": None, "spins": []}
            else:
                bonus = []
        elif t == "reveal" and feature is None:
            base["boards"].append([[c["name"] for c in col] for col in e["board"]])
        elif t == "cardHook":
            base["hook"] = (e["reel"], e["row"])
        elif t == "balloonPick":
            fg["prizes"] = e["prizes"]
        elif t == "reveal" and feature == "FREE":
            fg["spins"].append({
                "board": [[c["name"] for c in col] for col in e["board"]],
                "mults": {(r, w): c["multiplier"] for r, col in enumerate(e["board"]) for w, c in enumerate(col)
                          if "multiplier" in c},
                "reel_in": None,
            })
        elif t == "reelIn":
            fg["spins"][-1]["reel_in"] = {"reel": e["reel"], "to": e["toSymbols"]}
        elif t == "reveal" and feature == "BONUS":
            bonus.append({"drops": [], "tower": None})
        elif t == "seatDrop":
            bonus[-1]["drops"] += [(f["reel"], f["row"], f["multiplier"]) for f in e["guests"]]
        elif t == "champagneTower":
            bonus[-1]["tower"] = e["reel"]
    return {"base": base, "fg": fg, "bonus": bonus}


def first_difference(ours: list, theirs: list) -> str:
    for index, (a, b) in enumerate(zip(ours, theirs)):
        if a != b:
            keys = sorted(set(a) | set(b))
            fields = [k for k in keys if a.get(k) != b.get(k)]
            detail = "; ".join(f"{k}: ours {json.dumps(a.get(k), ensure_ascii=False)[:240]} "
                               f"ref {json.dumps(b.get(k), ensure_ascii=False)[:240]}" for k in fields)
            return f"event {index} ({b.get('type')}): {detail}"
    return f"event count: ours {len(ours)} ref {len(theirs)}"


def main():
    args = [a for a in sys.argv[1:] if not a.startswith("-")]
    if not args:
        sys.exit("usage: regress_reference.py <reference books dir> [-v]")
    verbose = "-v" in sys.argv
    path = os.path.join(args[0], "books_extra.jsonl")
    config = GameConfig()
    state = GameState(config)
    state.betmode = "ante"          # the reference rounds are all extra-bet rounds
    state.criteria = "basegame"

    count = bad = 0
    tally = collections.Counter()
    first_fail = None
    with open(path, encoding="utf-8") as handle:
        for line in handle:
            book = json.loads(line)
            count += 1
            problems = []
            theirs = mapped(book)
            try:
                state.script = script_from(theirs)
                state.sim = book["id"]
                state.reset_book()
                state.play_round()
                ours = state.book.events
                if ours != theirs:
                    problems.append(first_difference(ours, theirs))
                payout = int(round(state.final_win * 100))
                if payout != book["payoutMultiplier"]:
                    problems.append(f"payout ours {payout} ref {book['payoutMultiplier']}")
                if abs(state.book.basegame_wins - book["baseGameWins"]) > 1e-9 or \
                        abs(state.book.freegame_wins - book["freeGameWins"]) > 1e-9:
                    problems.append(f"baseGameWins / freeGameWins ours {state.book.basegame_wins}/"
                                    f"{state.book.freegame_wins} ref {book['baseGameWins']}/{book['freeGameWins']}")
            except (ScriptError, AssertionError, KeyError, IndexError, TypeError) as error:
                problems.append(f"{type(error).__name__}: {error}")
            types = [e["type"] for e in theirs]
            tally["rounds with a respin"] += "scatterRespin" in types
            tally["respin boards"] += types.count("scatterRespin")
            tally["rounds with cardHook"] += "cardHook" in types
            tally["rounds with base line wins"] += any(e["type"] == "winInfo" for e in theirs[:types.index("setTotalWin")])
            tally["FREE GAMEs (S -> S1)"] += "balloonPick" in types
            tally["FREE GAME spins"] += types.count("updateFreeSpin")
            tally["reelIn"] += types.count("reelIn")
            tally["spotlight"] += types.count("spotlight")
            tally["fireworks"] += types.count("fireworks")
            tally["wildCollect"] += types.count("wildCollect")
            tally["levelUp"] += types.count("levelUp")
            tally["BONUSes (S -> S2)"] += any(e["type"] == "freeSpinTrigger" and e["bonusType"] == "BONUS" for e in theirs)
            tally["BONUS rounds"] += types.count("bonusRespins") - types.count("seatDrop")
            tally["seatDrop"] += types.count("seatDrop")
            tally["champagneTower"] += types.count("champagneTower")
            tally["boothCollect"] += types.count("boothCollect")
            tally["events compared"] += len(theirs)
            if problems:
                bad += 1
                first_fail = first_fail or (book["id"], problems)
                if verbose or bad <= 8:
                    print(f"  FAIL #{book['id']}: " + " | ".join(problems))
    state.script = None
    for k, v in tally.items():
        print(f"  {k:28s} {v}")
    print(f"{count - bad}/{count} reference rounds reproduced event for event (after the name mapping)")
    if first_fail:
        print(f"first mismatch: book {first_fail[0]}: {first_fail[1][0]}")
    sys.exit(1 if bad else 0)


if __name__ == "__main__":
    main()
